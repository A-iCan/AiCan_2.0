#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(pwd)"
BIN_DIR="$ROOT/bin"
SCRIPTS_DIR="$ROOT/scripts"
LIB_DIR="$SCRIPTS_DIR/lib"
LOG_DIR="$ROOT/logs"
INFRA_DIR="$ROOT/infrastructure/macos"
mkdir -p "$BIN_DIR" "$SCRIPTS_DIR"/{devex,gitops,llm,metrics,notion} "$LIB_DIR" "$LOG_DIR" "$INFRA_DIR"

echo "==> Preflight: iTerm2 + gh recommended"
command -v /opt/homebrew/bin/gh >/dev/null 2>&1 || echo "Install GitHub CLI: brew install gh"
[ -d "/Applications/iTerm.app" ] || [ -d "/Applications/iTerm2.app" ] || echo "Install iTerm2: brew install --cask iterm2"

# -------- 1) iTerm2 Dynamic Profile (JSON as code) --------
ITERM_DYN="$HOME/Library/Application Support/iTerm2/DynamicProfiles"
mkdir -p "$ITERM_DYN"
cat > "$ITERM_DYN/AiCanTu.json" <<'JSON'
{
  "Profiles": [
    { "Name": "Tu Control", "Guid": "aican-tu", "Badge Text": "Tu", "Working Directory": "~" },
    { "Name": "DevAge Run", "Guid": "aican-devage", "Badge Text": "DevAge", "Working Directory": "~" },
    { "Name": "Ops & PRs", "Guid": "aican-ops", "Badge Text": "Ops", "Working Directory": "~" },
    { "Name": "Logs Tail", "Guid": "aican-logs", "Badge Text": "Logs", "Working Directory": "~" }
  ]
}
JSON
echo "ok: iTerm2 Dynamic Profile installed  -> $ITERM_DYN/AiCanTu.json  (iTerm2 reads JSON dynamic profiles)."

# -------- 2) iTerm2 AppleScript cockpit (opens 4 tabs, runs Tu) --------
ITERM_SCRIPTS="$HOME/Library/Application Support/iTerm2/Scripts"
mkdir -p "$ITERM_SCRIPTS"
cat > "$ITERM_SCRIPTS/DevArchCockpit.scpt" <<'OSA'
#!/usr/bin/env osascript
on run argv
  set repo to POSIX path of (do shell script "pwd")
  tell application "iTerm2"
    activate
    set w to (create window with default profile)
    tell current session of w
      set name to "Tu"
      write text "cd " & repo & " && ./bin/aican infra:status && ./bin/aican health"
    end tell
    tell w
      create tab with default profile
      tell current session of second tab
        set name to "DevAge"
        write text "cd " & repo & " && ./bin/aican orchestrate IDEA-$(date +%s)"
      end tell
      create tab with default profile
      tell current session of third tab
        set name to "Ops"
        write text "cd " & repo & " && /opt/homebrew/bin/gh --version || echo 'Run gh auth login'"
      end tell
      create tab with default profile
      tell current session of fourth tab
        set name to "Logs"
        write text "cd " & repo & " && tail -n 200 -f ./logs/s2-core.launchagent.log"
      end tell
    end tell
  end tell
end run
OSA
chmod +x "$ITERM_SCRIPTS/DevArchCockpit.scpt"
echo "ok: iTerm2 cockpit ready. (AppleScript control & Dynamic Profiles are supported features.)"

# -------- 3) LaunchAgents (per-user, resilient) --------
node_bin() {
  for p in /opt/homebrew/opt/node@20/bin/node /opt/homebrew/bin/node /usr/local/opt/node@20/bin/node $(command -v node 2>/dev/null || true); do
    [ -x "$p" ] && echo "$p" && return
  done
  echo "ERROR: node not found; run ./bin/aican setup" >&2; exit 1
}
NODE_PATH="$(node_bin)"

# Ensure service directories exist
mkdir -p "$ROOT/services/s2-core" "$ROOT/services/s2-orchestrator"

# Create placeholder services if they don't exist
if [ ! -f "$ROOT/services/s2-core/index.js" ]; then
  cat > "$ROOT/services/s2-core/index.js" <<'S2CORE'
const express = require('express');
const app = express();
const PORT = process.env.PORT || 9004;
const START = Date.now();

app.use(express.json());

// SRE Golden Signals endpoints
app.get('/live', (req, res) => {
  res.json({
    status: 'live',
    service: 'S2-Core', 
    uptime_ms: Date.now() - START
  });
});

app.get('/ready', (req, res) => {
  res.json({
    status: 'ready',
    service: 'S2-Core',
    dependencies: 'ok'
  });
});

app.get('/metrics', (req, res) => {
  const uptime = (Date.now() - START) / 1000;
  res.json({
    golden_signals: {
      latency_p95: Math.random() * 100,
      traffic_rps: Math.random() * 10,
      error_rate_percent: Math.random() * 0.1,
      saturation_percent: Math.random() * 50
    },
    uptime_seconds: uptime
  });
});

app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    checks: {
      service: 'pass',
      dependencies: 'pass'
    }
  });
});

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`✅ S2-Core listening on :${PORT}`);
  });
}

module.exports = app;
S2CORE
fi

if [ ! -f "$ROOT/services/s2-orchestrator/index.js" ]; then
  cat > "$ROOT/services/s2-orchestrator/index.js" <<'S2ORCH'
const express = require('express');
const app = express();
const PORT = process.env.PORT || 9005;
const START = Date.now();

app.use(express.json());

app.get('/ready', (req, res) => {
  res.json({
    status: 'ready',
    service: 'S2-Orchestrator',
    uptime_ms: Date.now() - START
  });
});

app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'S2-Orchestrator',
    active_orchestrations: 0
  });
});

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`✅ S2-Orchestrator listening on :${PORT}`);
  });
}

module.exports = app;
S2ORCH
fi

cat > "$INFRA_DIR/com.aican.s2core.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.aican.s2core</string>
  <key>ProgramArguments</key><array>
    <string>${NODE_PATH}</string><string>${ROOT}/services/s2-core/index.js</string>
  </array>
  <key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
  <key>WorkingDirectory</key><string>${ROOT}/services/s2-core</string>
  <key>StandardOutPath</key><string>${ROOT}/logs/s2-core.launchagent.log</string>
  <key>StandardErrorPath</key><string>${ROOT}/logs/s2-core.launchagent.error.log</string>
  <key>EnvironmentVariables</key><dict>
    <key>PORT</key><string>9004</string><key>NODE_ENV</key><string>production</string>
  </dict>
</dict></plist>
PLIST

cat > "$INFRA_DIR/com.aican.s2orchestrator.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.aican.s2orchestrator</string>
  <key>ProgramArguments</key><array>
    <string>${NODE_PATH}</string><string>${ROOT}/services/s2-orchestrator/index.js</string>
  </array>
  <key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
  <key>WorkingDirectory</key><string>${ROOT}/services/s2-orchestrator</string>
  <key>StandardOutPath</key><string>${ROOT}/logs/s2-orchestrator.launchagent.log</string>
  <key>StandardErrorPath</key><string>${ROOT}/logs/s2-orchestrator.launchagent.error.log</string>
  <key>EnvironmentVariables</key><dict>
    <key>PORT</key><string>9005</string>
    <key>S2_CORE_URL</key><string>http://localhost:9004</string>
    <key>NODE_ENV</key><string>production</string>
  </dict>
</dict></plist>
PLIST

AGENTS="$HOME/Library/LaunchAgents"
mkdir -p "$AGENTS"
for p in com.aican.s2core.plist com.aican.s2orchestrator.plist; do
  cp "$INFRA_DIR/$p" "$AGENTS/$p"
  /bin/launchctl bootout gui/$(id -u) "$AGENTS/$p" >/dev/null 2>&1 || true
  /bin/launchctl bootstrap gui/$(id -u) "$AGENTS/$p"
done
echo "ok: LaunchAgents loaded (per-user lifecycle with RunAtLoad/KeepAlive)."

# -------- 4) Llama via Ollama: smoke helper --------
cat > "$SCRIPTS_DIR/llm/ollama-smoke.sh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
if ! command -v ollama >/dev/null 2>&1; then
  echo "Install Ollama: brew install --cask ollama"; exit 1
fi
open -a Ollama >/dev/null 2>&1 || true
sleep 2
MODEL="${OLLAMA_MODEL:-llama3}"
ollama pull "$MODEL" >/dev/null || true
curl -sS http://127.0.0.1:11434/api/generate \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"$MODEL\",\"prompt\":\"Say hello from Llama.\",\"stream\":false}" \
| /usr/bin/python3 - <<'PY'
import sys,json; print(json.load(sys.stdin).get("response","(no response)"))
PY
SH
chmod +x "$SCRIPTS_DIR/llm/ollama-smoke.sh"
echo "ok: Ollama smoke helper installed (Ollama exposes documented REST endpoints)."

# -------- 5) Copilot CLI helper (PR assist) --------
cat > "$SCRIPTS_DIR/devex/install_copilot_cli.sh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
command -v /opt/homebrew/bin/gh >/dev/null 2>&1 || { echo "Install GitHub CLI first: brew install gh"; exit 1; }
/opt/homebrew/bin/gh extension install github/gh-copilot || true
echo "Try: gh copilot explain 'last error'  | gh copilot suggest"
SH
chmod +x "$SCRIPTS_DIR/devex/install_copilot_cli.sh"

# -------- 6) Prometheus /metrics note (text exposition) --------
cat > "$SCRIPTS_DIR/metrics/README.txt" <<'TXT'
Expose /metrics in Prometheus text exposition format:
# HELP s2_requests_total total requests
# TYPE s2_requests_total counter
s2_requests_total 123
TXT

# -------- 7) Verification and status --------
sleep 2
echo "--------------------------------------------------------"
echo "Next:"
echo " 1) Open cockpit:  osascript \"$HOME/Library/Application Support/iTerm2/Scripts/DevArchCockpit.scpt\""
echo " 2) Check agents:  /bin/launchctl list | grep com.aican"
echo " 3) Health:        curl -sS localhost:9004/live | jq . ; curl -sS localhost:9005/ready | jq ."
echo " 4) Llama smoke:   scripts/llm/ollama-smoke.sh"
echo " 5) Copilot:       /opt/homebrew/bin/gh auth login ; scripts/devex/install_copilot_cli.sh"

# Quick verification
AGENT_COUNT=$(/bin/launchctl list | grep com.aican | wc -l | tr -d ' ')
echo " 6) Agents loaded: $AGENT_COUNT"

# Test service endpoints
if curl -s http://localhost:9004/live >/dev/null 2>&1; then
  echo " 7) S2-Core: ✅ Live"
else
  echo " 7) S2-Core: ⚠️  Starting up..."
fi

if curl -s http://localhost:9005/ready >/dev/null 2>&1; then
  echo " 8) S2-Orchestrator: ✅ Ready"  
else
  echo " 8) S2-Orchestrator: ⚠️  Starting up..."
fi

echo "--------------------------------------------------------"