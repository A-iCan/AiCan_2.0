#!/usr/bin/env bash
#
# bootstrap_v2.sh — Hardened Tu + tmux + launchd + S2 Core with OTel
# This script establishes the foundational control plane for the AiCan S² IDP.
#

set -Eeuo pipefail
umask 022

export REPO_ROOT="${REPO_ROOT:-$PWD}"
cd "$REPO_ROOT"

echo "==> S² bootstrap_v2 initializing in $REPO_ROOT"

# --- 0. Secure Directories & Environment ---
# TMUX_TMPDIR in a private dir prevents socket hijacking/permission issues in /tmp.
mkdir -p .prompt logs receipts .tmux-sockets
chmod 700 .tmux-sockets
export TMUX_TMPDIR="$REPO_ROOT/.tmux-sockets"

# --- 1. Declarative Toolchain (Brewfile) ---
# Ensures a reproducible toolset for both local dev and CI.
cat > Brewfile <<'BREW'
brew "node@20"
brew "python@3.12"
brew "tmux"
brew "jq"
brew "coreutils"
brew "ripgrep"
brew "shellcheck"
cask "iterm2"
BREW
echo "==> Converging toolchain with Brewfile..."
HOMEBREW_NO_AUTO_UPDATE=1 brew bundle --file=./Brewfile || true
eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || true)"

# --- 2. Shared Libraries (Google Shell Style) ---
mkdir -p scripts/lib bin
cat > scripts/lib/utils.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
log()   { printf "\033[1;34m[S²]\033[0m %s\n" "$*" >&2; }
warn()  { printf "\033[1;33m[S²]\033[0m %s\n" "$*" >&2; }
fail()  { printf "\033[1;31m[S²]\033[0m %s\n" "$*" >&2; exit 1; }
need()  { command -v "$1" >/dev/null || fail "Missing command: $1"; }
SH
chmod +x scripts/lib/utils.sh

cat > scripts/lib/tmux.sh <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
source scripts/lib/utils.sh

export TMUX_TMPDIR="${TMUX_TMPDIR:-$PWD/.tmux-sockets}"
LANES=("1.Tu" "2.DevArch" "3.DevAge" "4.DevOps" "5.DevApp" "6.DevBox" "7.DevData" "8.DevHub" "9.Fly")

ensure_sessions() {
  need tmux
  for lane in "${LANES[@]}"; do
    tmux has-session -t "$lane" 2>/dev/null || \
      tmux new-session -d -s "$lane" -n main "cd '$PWD'; exec ${SHELL:-/bin/bash} -l"
  done
}

assess() {
  local ok=1
  for lane in "${LANES[@]}"; do
    if tmux has-session -t "$lane" 2>/dev/null; then log "UP   $lane"; else warn "DOWN $lane"; ok=0; fi
  done
  [[ $ok -eq 1 ]] || return 1
}

# Structured routing with token verification to prevent "fire and forget" calls.
route() {
  local lane="$1"; shift
  local cmd="$*"
  local token="TOK-$(date +%s)-${RANDOM}"
  local marker_ok="__${token}__OK"; local marker_err="__${token}__ERR"
  need tmux
  # The command is wrapped to ensure the marker is always echoed.
  tmux send-keys -t "$lane:main" "( { ${cmd} ; } && echo $marker_ok ) || echo $marker_err" C-m
  sleep 0.6
  local out; out="$(tmux capture-pane -pt "$lane:main" -S -50 || true)"
  
  if echo "$out" | grep -q "$marker_ok"; then
    log "Verified execution in '$lane' (Token: $token)"
    printf '{"lane":"%s","token":"%s","status":"OK","cmd":"%s","ts":"%s"}\n' \
      "$lane" "$token" "$cmd" "$(date -Iseconds)" >> receipts/exec.jsonl
    return 0
  fi
  
  warn "Could not verify execution in '$lane' (Token: $token). Check pane for errors."
  printf '{"lane":"%s","token":"%s","status":"UNVERIFIED","cmd":"%s","ts":"%s"}\n' \
      "$lane" "$token" "$cmd" "$(date -Iseconds)" >> receipts/exec.jsonl
  return 3
}
SH
chmod +x scripts/lib/tmux.sh

# --- 3. Unified CLI (bin/tu) ---
echo "==> Installing Unified CLI (bin/tu)..."
cat > bin/tu <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
source scripts/lib/utils.sh
source scripts/lib/tmux.sh

case "${1:-help}" in
  setup)   ensure_sessions; log "All 9 lanes are ready.";;
  assess)  if assess; then log "All lanes UP"; else fail "One or more lanes DOWN"; fi ;;
  route)   [[ $# -ge 3 ]] || fail "Usage: bin/tu route <Lane> \"<cmd>\""; route "$2" "$3" ;;
  *)       echo "Usage: bin/tu {setup|assess|route <Lane> \"<cmd>\"}";;
esac
SH
chmod +x bin/tu

# --- 4. S² Core Service (Node + Express + OpenTelemetry) ---
echo "==> Scaffolding S² Core with OpenTelemetry..."
mkdir -p services/s2-core
cat > services/s2-core/package.json <<'JSON'
{ "name":"s2-core","version":"1.0.0","type":"module",
  "scripts":{ "start":"node --import ./otel.js index.js" },
  "dependencies":{
    "express":"^4.19.2",
    "@opentelemetry/api":"^1.9.0",
    "@opentelemetry/sdk-node":"^0.54.0",
    "@opentelemetry/auto-instrumentations-node":"^0.45.0"
  }
}
JSON

cat > services/s2-core/otel.js <<'JS'
// OpenTelemetry is the industry standard for vendor-neutral observability.
import { NodeSDK } from "@opentelemetry/sdk-node";
import { getNodeAutoInstrumentations } from "@opentelemetry/auto-instrumentations-node";
const sdk = new NodeSDK({ instrumentations: [getNodeAutoInstrumentations()] });
sdk.start();
JS

cat > services/s2-core/index.js <<'JS'
import express from "express";
const app = express();
const START = Date.now();

// Kubernetes-style liveness/readiness probes are an SRE best practice.
app.get("/live",  (_,res)=>res.status(200).json({status:"live"}));
app.get("/ready", (_,res)=>res.status(200).json({status:"ready"}));
app.get("/metrics",(_,res)=>res.status(200).json({
  uptime_ms: Date.now()-START,
  golden_signals:{latency_ms:0, traffic_rps:0, errors_per_min:0, saturation_pct:0}
}));

const PORT = process.env.PORT || 9004;
app.listen(PORT, ()=>console.log(`[S2-Core] listening on ${PORT}`));
JS

( cd services/s2-core && npm i >/dev/null 2>&1 || true )

# --- 5. Native Process Supervision (launchd) ---
# launchd is the canonical way to run persistent user-level services on macOS.
echo "==> Installing native launchd agent for S² Core..."
mkdir -p "$HOME/Library/LaunchAgents"
NODE_BIN="$(command -v node)"
cat > "$HOME/Library/LaunchAgents/com.aican.s2-core.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.aican.s2-core</string>
  <key>ProgramArguments</key>
  <array>
    <string>${NODE_BIN}</string>
    <string>--import</string>
    <string>${REPO_ROOT}/services/s2-core/otel.js</string>
    <string>${REPO_ROOT}/services/s2-core/index.js</string>
  </array>
  <key>WorkingDirectory</key><string>${REPO_ROOT}/services/s2-core</string>
  <key>EnvironmentVariables</key>
  <dict><key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>StandardOutPath</key><string>${REPO_ROOT}/logs/s2-core.out.log</string>
  <key>StandardErrorPath</key><string>${REPO_ROOT}/logs/s2-core.err.log</string>
</dict></plist>
PLIST

launchctl unload "$HOME/Library/LaunchAgents/com.aican.s2-core.plist" 2>/dev/null || true
launchctl load  "$HOME/Library/LaunchAgents/com.aican.s2-core.plist"

# --- 6. Finalization & Verification ---
echo "==> Starting lanes and running checks..."
bin/tu setup
sleep 1
bin/tu assess
curl -fsS http://localhost:9004/live | jq .

echo ""
echo "--------------------------------------------------"
echo "✅ Tu Bootstrap v2 Complete. Orchestrator is operational."
echo "   S² Core is supervised by launchd and instrumented with OpenTelemetry."
echo "   All 9 lanes are running headlessly in tmux."
echo "--------------------------------------------------"