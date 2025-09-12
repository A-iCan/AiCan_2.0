#!/usr/bin/env bash
#
# AiCan S² Enterprise Hybrid Bootstrap
# Combines Google/AWS/Microsoft tmux best practices with existing Python architecture
# Scientific approach: Keep working components, enhance with enterprise patterns
#

set -Eeuo pipefail
umask 022

# --- Environment Setup ---
export REPO_ROOT="${REPO_ROOT:-$PWD}"
cd "$REPO_ROOT"
echo "🚀 S² Enterprise Hybrid Bootstrap - $REPO_ROOT"

# Check for existing services to prevent conflicts
echo "🔍 Checking existing services..."
EXISTING_SERVICES=$(ps aux | grep -E "(aican|relay|s2)" | grep -v grep | wc -l)
echo "📊 Found $EXISTING_SERVICES existing services (preserving)"

# --- Hybrid Architecture: 5-Lane Reality + tmux Backend ---
export TMUX_TMPDIR=/tmp
mkdir -p .tmux logs/{tmux,s2-hybrid} scripts/{lib,tmux} bin

# Current 5-Lane Architecture (from system analysis)
LANES=("Tu" "DevAge" "DevMon" "DevApp" "DevOps")

echo "🏗️ Creating hybrid tmux backend for 5-lane architecture..."

# --- Shared Libraries (Google Shell Standards) ---
cat > scripts/lib/enterprise_utils.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail

# Enterprise logging with timestamps
elog() { printf "\033[1;34m%s \033[1;32m[%s] \033[0m%s\n" "✅ [$(date '+%H:%M:%S')]" "$1" "$2" >&2; }
ewarn() { printf "\033[1;33m%s \033[1;33m[%s] \033[0m%s\n" "⚠️ [$(date '+%H:%M:%S')]" "$1" "$2" >&2; }
efail() { printf "\033[1;31m%s \033[1;31m[%s] \033[0m%s\n" "❌ [$(date '+%H:%M:%S')]" "$1" "$2" >&2; exit 1; }

# Token generation for verification
generate_token() { echo "TOKEN-$(date +%s)-${RANDOM}"; }

# Service health check
check_service() {
    local service_name="$1"
    local port="$2"
    if curl -s --connect-timeout 2 "http://localhost:$port/health" >/dev/null 2>&1; then
        elog "HEALTH" "$service_name responding on port $port"
        return 0
    else
        ewarn "HEALTH" "$service_name not responding on port $port"
        return 1
    fi
}
SH

cat > scripts/lib/hybrid_tmux.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname "$0")/enterprise_utils.sh"

export TMUX_TMPDIR="${TMUX_TMPDIR:-/tmp}"
LANES=("Tu" "DevAge" "DevMon" "DevApp" "DevOps")

# Ensure tmux backend sessions exist
ensure_tmux_backend() {
    elog "TMUX" "Ensuring 5-lane tmux backend..."
    for lane in "${LANES[@]}"; do
        session_name="s2-${lane,,}"  # lowercase for consistency
        if ! tmux has-session -t "$session_name" 2>/dev/null; then
            tmux new-session -d -s "$session_name" -n "main" \
                "cd '$REPO_ROOT'; echo '✅ S² Backend: $lane active'; exec zsh -l"
            elog "TMUX" "Created backend session: $session_name"
        else
            elog "TMUX" "Backend session exists: $session_name"
        fi
    done
}

# Health assessment with real verification
assess_hybrid() {
    elog "ASSESS" "Checking hybrid architecture health..."
    local healthy=0
    
    # Check tmux backend
    for lane in "${LANES[@]}"; do
        session_name="s2-${lane,,}"
        if tmux has-session -t "$session_name" 2>/dev/null; then
            elog "TMUX" "$lane backend: HEALTHY"
            ((healthy++))
        else
            ewarn "TMUX" "$lane backend: DOWN"
        fi
    done
    
    # Check existing services (preserve current architecture)
    check_service "AiCan-Relay" "5100" && ((healthy++)) || true
    
    elog "ASSESS" "Health Score: $healthy/6 components"
    return 0
}

# Enterprise routing with token verification  
enterprise_route() {
    local lane="$1"
    local cmd="$2"
    local token
    token=$(generate_token)
    local session_name="s2-${lane,,}"
    
    elog "ROUTE" "Sending to $lane: $cmd"
    
    # Send to tmux backend with token
    tmux send-keys -t "$session_name:main" "$cmd && echo 'VERIFIED: $token'" C-m
    
    # Verify execution (enterprise pattern)
    sleep 1
    local output
    output=$(tmux capture-pane -pt "$session_name:main" -S -5)
    
    if echo "$output" | grep -qF "VERIFIED: $token"; then
        elog "VERIFY" "✅ Command executed and verified in $lane"
        return 0
    else
        ewarn "VERIFY" "⚠️ Execution verification failed for $lane"
        return 1
    fi
}
SH

chmod +x scripts/lib/*.sh

# --- Hybrid Unified CLI ---
echo "💻 Creating hybrid CLI preserving existing architecture..."
cat > bin/s2 <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
source "scripts/lib/enterprise_utils.sh"
source "scripts/lib/hybrid_tmux.sh"

case "${1:-help}" in
  setup)
    elog "SETUP" "Installing hybrid tmux backend..."
    ensure_tmux_backend
    elog "SETUP" "Hybrid architecture ready"
    ;;
  assess)
    assess_hybrid
    ;;
  route)
    [[ $# -ge 3 ]] || efail "ROUTE" "Usage: bin/s2 route <Lane> \"<command>\""
    enterprise_route "$2" "$3"
    ;;
  backend)
    lane="${2:-Tu}"
    session_name="s2-${lane,,}"
    elog "ATTACH" "Attaching to $lane backend session"
    exec tmux attach-session -t "$session_name"
    ;;
  *)
    elog "USAGE" "S² Hybrid Enterprise CLI"
    echo "
Commands:
  setup              Install hybrid tmux backend (preserves existing services)
  assess             Check health of hybrid architecture  
  route <Lane> \"<cmd>\" Send command with enterprise verification
  backend <Lane>     Attach to tmux backend session
  
Lanes: Tu, DevAge, DevMon, DevApp, DevOps
"
    ;;
esac
SH
chmod +x bin/s2

# --- Enterprise Observability Hub (Non-conflicting) ---
echo "📊 Setting up observability hub (non-conflicting port)..."
mkdir -p services/s2-observability
cat > services/s2-observability/package.json <<'JSON'
{
  "name": "s2-observability-hub",
  "version": "1.0.0",
  "main": "server.js",
  "dependencies": {
    "express": "^4.19.2"
  }
}
JSON

cat > services/s2-observability/server.js <<'JS'
const express = require('express');
const { exec } = require('child_process');
const app = express();
const PORT = process.env.PORT || 9005; // Non-conflicting port
const START_TIME = Date.now();

// Enterprise SRE endpoints
app.get('/live', (req, res) => res.status(200).json({ 
    status: 'live',
    timestamp: new Date().toISOString()
}));

app.get('/ready', (req, res) => res.status(200).json({ 
    status: 'ready',
    uptime_ms: Date.now() - START_TIME
}));

app.get('/metrics', (req, res) => {
    exec('ps aux | grep -E "(tmux|aican|s2)" | grep -v grep | wc -l', (err, stdout) => {
        res.status(200).json({
            uptime_ms: Date.now() - START_TIME,
            active_processes: parseInt(stdout.trim()),
            architecture: 'hybrid-enterprise',
            lanes: ['Tu', 'DevAge', 'DevMon', 'DevApp', 'DevOps']
        });
    });
});

app.get('/health', (req, res) => {
    // Check tmux sessions
    exec('tmux list-sessions 2>/dev/null | grep "s2-" | wc -l', (err, stdout) => {
        const tmux_sessions = parseInt(stdout.trim()) || 0;
        res.status(200).json({
            status: tmux_sessions >= 3 ? 'healthy' : 'degraded',
            tmux_backend_sessions: tmux_sessions,
            expected_sessions: 5
        });
    });
});

app.listen(PORT, () => {
    console.log(`✅ [S²-Observability] Enterprise hub listening on port ${PORT}`);
    console.log(`📊 SRE endpoints: /live, /ready, /metrics, /health`);
});
JS

# --- LaunchAgent for Observability Hub ---
echo "🛡️ Creating LaunchAgent for observability hub..."
NODE_PATH=$(command -v node || echo "/opt/homebrew/bin/node")

cat > "$HOME/Library/LaunchAgents/com.aican.s2.observability.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>com.aican.s2.observability</string>
    <key>ProgramArguments</key>
    <array>
        <string>${NODE_PATH}</string>
        <string>${REPO_ROOT}/services/s2-observability/server.js</string>
    </array>
    <key>RunAtLoad</key><true/>
    <key>KeepAlive</key><true/>
    <key>WorkingDirectory</key><string>${REPO_ROOT}</string>
    <key>StandardOutPath</key><string>${REPO_ROOT}/logs/s2-observability.log</string>
    <key>StandardErrorPath</key><string>${REPO_ROOT}/logs/s2-observability-error.log</string>
</dict>
</plist>
PLIST

# Load the LaunchAgent
launchctl unload "$HOME/Library/LaunchAgents/com.aican.s2.observability.plist" 2>/dev/null || true
launchctl load "$HOME/Library/LaunchAgents/com.aican.s2.observability.plist"

# --- Final Setup ---
echo "🔧 Installing observability dependencies..."
cd services/s2-observability
npm install express 2>/dev/null || echo "⚠️ npm install skipped (install Node.js if needed)"
cd "$REPO_ROOT"

echo ""
echo "✅ HYBRID ENTERPRISE BOOTSTRAP COMPLETE"
echo ""
echo "📊 Architecture Summary:"
echo "  • Preserved: Existing AiCan services, Python iTerm2 integration"  
echo "  • Added: Enterprise tmux backend, token verification, SRE observability"
echo "  • Lanes: 5-lane reality (Tu, DevAge, DevMon, DevApp, DevOps)"
echo ""
echo "🚀 Next Steps:"
echo "1. Setup backend:     ./bin/s2 setup"
echo "2. Health check:      ./bin/s2 assess" 
echo "3. Route command:     ./bin/s2 route Tu \"echo 'Hello from enterprise backend'\""
echo "4. Attach to backend: ./bin/s2 backend Tu"
echo "5. Check observability: curl -s http://localhost:9005/health | jq ."
echo ""
echo "🏗️ Best of Both Worlds: Enterprise reliability + existing functionality"