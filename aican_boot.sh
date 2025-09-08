#!/usr/bin/env bash
set -euo pipefail

PROJECT="${1:-AiCanApp}"
SESSION="aican_${PROJECT}"
ROOT="$(pwd)"
LOGDIR="${ROOT}/.aican_logs/${PROJECT}"
mkdir -p "${LOGDIR}" .claude/{scripts,hooks,templates}

# --- 0) Preflight: core tools ---
need() { command -v "$1" >/dev/null 2>&1 || { echo "Missing $1"; exit 1; }; }

echo "🚀 AiCan Fly Bootstrap - Project: $PROJECT"
echo "📁 Root: $ROOT"
echo "📊 Logs: $LOGDIR"

# Check tmux first (critical for orchestration)
if ! command -v tmux >/dev/null 2>&1; then
    echo "❌ Install tmux first:"
    echo "   macOS: brew install tmux"
    echo "   Ubuntu: apt install tmux"
    exit 1
fi

# Check Node.js ecosystem
for b in node npm jq; do need "$b"; done

# Install Claude Code if missing
if ! command -v claude >/dev/null 2>&1; then
    echo "📦 Installing Claude Code CLI..."
    npm i -g @anthropic-ai/claude-code
fi

# Check for Auto-Responder integration
APPROVE_CMD=""
if [ -f "tools/commands/approve.sh" ] && [ -x "tools/commands/approve.sh" ]; then
    APPROVE_CMD="./dev approve "
    echo "✅ Auto-Responder found - will use for interactive commands"
else
    echo "⚠️  Auto-Responder not found - manual confirmations required"
fi

# --- 1) Claude config (phases) ---
echo "🔧 Setting up Claude Code phase configuration..."

cat > .claude/config.json <<EOF
{
  "projectName": "${PROJECT}",
  "workflows": {
    "capture":  {"script": "scripts/capture.js"},
    "enrich":   {"script": "scripts/enrich.js"},
    "research": {"script": "scripts/research.js"},
    "build":    {"script": "scripts/build.js"},
    "deploy":   {"script": "scripts/deploy.js"}
  },
  "integrations": {
    "notion": {
      "enabled": true,
      "webhookUrl": "${N8N_URL:-}",
      "projectId": "${NOTION_PROJECT_ID:-}"
    },
    "autoResponder": {
      "enabled": $([ -n "$APPROVE_CMD" ] && echo "true" || echo "false"),
      "command": "${APPROVE_CMD}"
    }
  }
}
EOF

# Create phase scripts with Auto-Responder integration
make_phase() {
    local PHASE="$1"
    local DESCRIPTION="$2"

    cat > ".claude/scripts/${PHASE}.js" <<EOF
module.exports = async (claude, args) => {
  const fs = require('fs');
  const path = require('path');
  const { exec } = require('child_process');
  const util = require('util');
  const execAsync = util.promisify(exec);

  const log = (msg) => {
    const timestamp = new Date().toISOString();
    const logMsg = \`[\${timestamp}] \${msg}\`;
    fs.appendFileSync("${LOGDIR}/${PHASE}.log", logMsg + "\\n");
    console.log(\`[${PHASE.toUpperCase()}] \${msg}\`);
  };

  const runCmd = async (cmd) => {
    log(\`Executing: \${cmd}\`);
    const fullCmd = "${APPROVE_CMD}" + cmd;
    try {
      const { stdout, stderr } = await execAsync(fullCmd, {
        cwd: "${ROOT}",
        env: { ...process.env, CLAUDE_PHASE: "${PHASE}" }
      });
      if (stdout) log(\`Output: \${stdout.trim()}\`);
      if (stderr) log(\`Error: \${stderr.trim()}\`);
      return { stdout, stderr };
    } catch (error) {
      log(\`Command failed: \${error.message}\`);
      throw error;
    }
  };

  log("=== Starting ${PHASE} phase: ${DESCRIPTION} ===");

  try {
    // Phase-specific implementation
    switch ("${PHASE}") {
      case "capture":
        log("🎯 Capturing requirements and initial setup");
        await runCmd('echo "Phase: Capture - Setting up project structure"');
        // TODO: Add requirement gathering, project initialization
        break;

      case "enrich":
        log("🎨 Enriching content and generating assets");
        await runCmd('echo "Phase: Enrich - Generating content and assets"');
        // TODO: Add content generation, asset creation
        break;

      case "research":
        log("🔍 Research and validation phase");
        await runCmd('echo "Phase: Research - Validating approach and dependencies"');
        // TODO: Add dependency analysis, tech stack validation
        break;

      case "build":
        log("🔨 Build and implementation phase");
        await runCmd('echo "Phase: Build - Core implementation"');
        // TODO: Add actual build steps, testing
        break;

      case "deploy":
        log("🚀 Deploy and launch phase");
        await runCmd('echo "Phase: Deploy - Production deployment"');
        // TODO: Add deployment steps, monitoring setup
        break;

      default:
        throw new Error(\`Unknown phase: ${PHASE}\`);
    }

    // Update pipeline log
    await runCmd(\`echo "✅ ${PHASE} complete: ${DESCRIPTION}" >> ${LOGDIR}/pipeline.log\`);

    log(\`=== ${PHASE} phase completed successfully ===\`);
    return \`${PHASE} complete: ${DESCRIPTION}\`;

  } catch (error) {
    log(\`❌ ${PHASE} phase failed: \${error.message}\`);
    await runCmd(\`echo "❌ ${PHASE} failed: \${error.message}" >> ${LOGDIR}/pipeline.log\`);
    throw error;
  }
};
EOF
}

# Create all phase scripts
make_phase "capture"  "Requirements gathering and project setup"
make_phase "enrich"   "Content generation and asset creation"
make_phase "research" "Validation and dependency analysis"
make_phase "build"    "Core implementation and testing"
make_phase "deploy"   "Production deployment and monitoring"

echo "✅ Phase scripts created"

# --- 2) Scoped PostToolUse hook (fires only on claude run <phase>) ---
echo "🔗 Setting up webhook integration..."

cat > .claude/hooks/PostToolUse.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

# Extract command from tool input
CMD="$(echo "${CLAUDE_TOOL_INPUT:-}" | jq -r '.command // ""' 2>/dev/null || echo "")"
if [ -z "$CMD" ]; then
    CMD="$*"  # Fallback to arguments
fi

# Determine phase from command
PHASE=""
case "$CMD" in
  *"claude run capture"*)  PHASE="capture"  ;;
  *"claude run enrich"*)   PHASE="enrich"   ;;
  *"claude run research"*) PHASE="research" ;;
  *"claude run build"*)    PHASE="build"    ;;
  *"claude run deploy"*)   PHASE="deploy"   ;;
  *)
    # Not a phase command, exit silently
    exit 0
    ;;
esac

PROJECT_NAME="${CLAUDE_PROJECT_NAME:-${PWD##*/}}"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%S.%3NZ")

echo "[WEBHOOK] Detected phase: $PHASE for project: $PROJECT_NAME"

# Send to n8n/Notion if configured
if [ -n "${N8N_URL:-}" ]; then
    WEBHOOK_URL="${N8N_URL%/}/webhook/aican-${PHASE}"
    PAYLOAD=$(jq -n \
        --arg project "$PROJECT_NAME" \
        --arg phase "$PHASE" \
        --arg timestamp "$TIMESTAMP" \
        --arg status "started" \
        '{project: $project, phase: $phase, timestamp: $timestamp, status: $status}')

    if curl -s -f -X POST "$WEBHOOK_URL" \
        -H "Content-Type: application/json" \
        -d "$PAYLOAD" >/dev/null 2>&1; then
        echo "[WEBHOOK] ✅ Sent to n8n: $WEBHOOK_URL"
    else
        echo "[WEBHOOK] ❌ Failed to send to n8n: $WEBHOOK_URL"
    fi
else
    echo "[WEBHOOK] ⚠️  N8N_URL not set, skipping webhook"
fi

# Log to local file
echo "[$TIMESTAMP] Phase $PHASE triggered for $PROJECT_NAME" >> ".aican_logs/${PROJECT_NAME}/webhooks.log"
EOF

chmod +x .claude/hooks/PostToolUse.sh

# Configure Claude Code to use the hook
echo "🔌 Configuring Claude Code hooks..."
claude config set hooks.settings \
'{"PostToolUse":[{"matcher":"*claude run *","hooks":[{"type":"command","command":"./.claude/hooks/PostToolUse.sh"}]}]}' 2>/dev/null || true

# --- 3) LangGraph "Tu" orchestrator for stateful flow ---
echo "🧠 Setting up LangGraph orchestrator..."

if command -v python3 >/dev/null 2>&1; then
    # Check if langgraph is available
    if python3 -c "import langgraph" 2>/dev/null; then
        cat > .claude/scripts/tu_orchestrator.py <<'EOF'
#!/usr/bin/env python3
"""
Tu Orchestrator - LangGraph-based state management for AiCan phases
"""
import json
import sys
from typing import TypedDict, Literal
from datetime import datetime

try:
    from langgraph.graph import StateGraph, END
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False

# State definition
class AiCanState(TypedDict, total=False):
    project: str
    phase: Literal["capture", "enrich", "research", "build", "deploy"]
    status: Literal["pending", "running", "completed", "failed"]
    started_at: str
    completed_at: str
    artifacts: dict
    next_phase: str

def create_phase_node(phase_name: str, next_phase: str = None):
    """Create a phase node that transitions state"""
    def node_fn(state: AiCanState) -> AiCanState:
        return {
            **state,
            "phase": phase_name,
            "status": "running",
            "started_at": datetime.now().isoformat(),
            "next_phase": next_phase or "completed"
        }
    return node_fn

def build_orchestrator():
    """Build the LangGraph orchestrator"""
    if not LANGGRAPH_AVAILABLE:
        return None

    graph = StateGraph(AiCanState)

    # Add phase nodes
    graph.add_node("capture", create_phase_node("capture", "enrich"))
    graph.add_node("enrich", create_phase_node("enrich", "research"))
    graph.add_node("research", create_phase_node("research", "build"))
    graph.add_node("build", create_phase_node("build", "deploy"))
    graph.add_node("deploy", create_phase_node("deploy", "completed"))

    # Set entry point
    graph.set_entry_point("capture")

    # Add edges
    graph.add_edge("capture", "enrich")
    graph.add_edge("enrich", "research")
    graph.add_edge("research", "build")
    graph.add_edge("build", "deploy")
    graph.add_edge("deploy", END)

    return graph.compile()

def main():
    """Main orchestrator function"""
    project = sys.argv[1] if len(sys.argv) > 1 else "AiCanApp"
    phase = sys.argv[2] if len(sys.argv) > 2 else "capture"

    print(f"🧠 Tu Orchestrator - Project: {project}, Phase: {phase}")

    if not LANGGRAPH_AVAILABLE:
        print("⚠️  LangGraph not available, using simple state tracking")
        state = {
            "project": project,
            "phase": phase,
            "status": "running",
            "started_at": datetime.now().isoformat()
        }
        print(json.dumps(state, indent=2))
        return

    # Use LangGraph orchestrator
    app = build_orchestrator()
    if app:
        initial_state = {
            "project": project,
            "phase": "capture",
            "status": "pending"
        }

        result = app.invoke(initial_state)
        print("📊 Orchestrator State:")
        print(json.dumps(result, indent=2))
    else:
        print("❌ Failed to build orchestrator")

if __name__ == "__main__":
    main()
EOF
        chmod +x .claude/scripts/tu_orchestrator.py
        echo "✅ LangGraph orchestrator created"
    else
        echo "⚠️  LangGraph not available, creating simple orchestrator"
        cat > .claude/scripts/tu_orchestrator.py <<'EOF'
#!/usr/bin/env python3
"""Simple orchestrator fallback when LangGraph is not available"""
import json
import sys
from datetime import datetime

def main():
    project = sys.argv[1] if len(sys.argv) > 1 else "AiCanApp"
    phase = sys.argv[2] if len(sys.argv) > 2 else "capture"

    state = {
        "project": project,
        "phase": phase,
        "status": "running",
        "started_at": datetime.now().isoformat(),
        "orchestrator": "simple",
        "phases": ["capture", "enrich", "research", "build", "deploy"]
    }

    print("🧠 Simple Tu Orchestrator")
    print(json.dumps(state, indent=2))

if __name__ == "__main__":
    main()
EOF
        chmod +x .claude/scripts/tu_orchestrator.py
    fi
else
    echo "⚠️  Python3 not available, skipping orchestrator"
fi

# --- 4) tmux runner: graceful project-scoped restart ---
echo "🖥️  Setting up tmux orchestration..."

# Kill existing session for this project (graceful restart)
if tmux has-session -t "${SESSION}" 2>/dev/null; then
    echo "🔄 Restarting existing session: $SESSION"
    tmux kill-session -t "${SESSION}"
fi

# Create main session with orchestrator
tmux new-session -d -s "${SESSION}" -n main \
    "bash -lc 'echo \"🚀 AiCan Orchestrator for ${PROJECT}\"; python3 .claude/scripts/tu_orchestrator.py ${PROJECT} 2>/dev/null || echo \"Tu Orchestrator not available\"; echo \"📊 Session: ${SESSION}\"; echo \"📁 Logs: ${LOGDIR}\"; echo \"🔧 Commands: claude run [capture|enrich|research|build|deploy]\"; exec bash'"

# Create phase windows
tmux new-window -t "${SESSION}" -n capture \
    "bash -lc 'echo \"🎯 Capture Phase Ready\"; echo \"Run: claude run capture\"; tail -f ${LOGDIR}/capture.log 2>/dev/null || echo \"Log will appear here\"; exec bash'"

tmux new-window -t "${SESSION}" -n enrich \
    "bash -lc 'echo \"🎨 Enrich Phase Ready\"; echo \"Run: claude run enrich\"; tail -f ${LOGDIR}/enrich.log 2>/dev/null || echo \"Log will appear here\"; exec bash'"

tmux new-window -t "${SESSION}" -n research \
    "bash -lc 'echo \"🔍 Research Phase Ready\"; echo \"Run: claude run research\"; tail -f ${LOGDIR}/research.log 2>/dev/null || echo \"Log will appear here\"; exec bash'"

tmux new-window -t "${SESSION}" -n build \
    "bash -lc 'echo \"🔨 Build Phase Ready\"; echo \"Run: claude run build\"; tail -f ${LOGDIR}/build.log 2>/dev/null || echo \"Log will appear here\"; exec bash'"

tmux new-window -t "${SESSION}" -n deploy \
    "bash -lc 'echo \"🚀 Deploy Phase Ready\"; echo \"Run: claude run deploy\"; tail -f ${LOGDIR}/deploy.log 2>/dev/null || echo \"Log will appear here\"; exec bash'"

# Create monitoring window
tmux new-window -t "${SESSION}" -n monitor \
    "bash -lc 'echo \"📊 AiCan Monitor\"; echo \"Pipeline Log:\"; tail -f ${LOGDIR}/pipeline.log 2>/dev/null || echo \"Pipeline log will appear here\"; exec bash'"

# Select main window
tmux select-window -t "${SESSION}:main"

# Create helper scripts
echo "📝 Creating helper scripts..."

cat > .claude/scripts/run_phase.sh <<EOF
#!/usr/bin/env bash
set -euo pipefail

PHASE="\$1"
PROJECT="${PROJECT}"

if [ -z "\$PHASE" ]; then
    echo "Usage: \$0 <phase>"
    echo "Phases: capture, enrich, research, build, deploy"
    exit 1
fi

echo "🚀 Running phase: \$PHASE for project: \$PROJECT"

# Switch to the phase window in tmux
if tmux has-session -t "${SESSION}" 2>/dev/null; then
    tmux select-window -t "${SESSION}:\$PHASE" 2>/dev/null || true
fi

# Run the phase
${APPROVE_CMD}claude run "\$PHASE"
EOF

chmod +x .claude/scripts/run_phase.sh

# Create quick status script
cat > .claude/scripts/status.sh <<EOF
#!/usr/bin/env bash

echo "📊 AiCan Status - Project: ${PROJECT}"
echo "🖥️  Session: ${SESSION}"
echo "📁 Logs: ${LOGDIR}"
echo

if tmux has-session -t "${SESSION}" 2>/dev/null; then
    echo "✅ tmux session active"
    echo "🪟 Windows:"
    tmux list-windows -t "${SESSION}" -F "   #{window_name}: #{window_active}"
else
    echo "❌ tmux session not found"
fi

echo
echo "📊 Recent activity:"
if [ -f "${LOGDIR}/pipeline.log" ]; then
    tail -5 "${LOGDIR}/pipeline.log" | sed 's/^/   /'
else
    echo "   No pipeline activity yet"
fi

echo
echo "🔧 Commands:"
echo "   Attach: tmux attach -t ${SESSION}"
echo "   Phase:  .claude/scripts/run_phase.sh <capture|enrich|research|build|deploy>"
echo "   Status: .claude/scripts/status.sh"
EOF

chmod +x .claude/scripts/status.sh

# Final setup
echo
echo "🎉 AiCan Fly Bootstrap Complete!"
echo
echo "📊 Project: ${PROJECT}"
echo "🖥️  Session: ${SESSION}"
echo "📁 Logs: ${LOGDIR}"
echo "🔧 Auto-Responder: $([ -n "$APPROVE_CMD" ] && echo "✅ Enabled" || echo "❌ Disabled")"
echo "🔗 Webhooks: $([ -n "${N8N_URL:-}" ] && echo "✅ Configured" || echo "❌ Not configured")"
echo
echo "🚀 Next steps:"
echo "   1. tmux attach -t ${SESSION}"
echo "   2. Run phases: claude run capture"
echo "   3. Monitor: .claude/scripts/status.sh"
echo
echo "🪟 Attaching to tmux session..."

# Attach to the session
exec tmux attach -t "${SESSION}"
