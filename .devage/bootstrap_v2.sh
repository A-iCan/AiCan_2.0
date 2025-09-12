#!/usr/bin/env bash
# bootstrap_v2.sh — hardened Tu + tmux + launchd + S2 Core with OTel

set -Eeuo pipefail
umask 022

export REPO_ROOT="${REPO_ROOT:-$PWD}"
cd "$REPO_ROOT"

echo "==> S² bootstrap_v2 in $REPO_ROOT"

# 0) Directories
mkdir -p .prompt logs receipts scripts/lib bin services/s2-core .tmux-sockets
chmod 700 .tmux-sockets
export TMUX_TMPDIR="$REPO_ROOT/.tmux-sockets"

# 1) Brewfile (reproducible tools)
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
HOMEBREW_NO_AUTO_UPDATE=1 brew bundle --file=./Brewfile || true  # idempotent
eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || true)"

# 2) Shared shell libs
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

# Structured routing: write OK/ERR marker; capture-pane as pragmatic fallback
route() {
  local lane="$1"; shift
  local cmd="$*"
  local token="TOK-$(date +%s)-${RANDOM}"
  local marker_ok="__${token}__OK"; local marker_err="__${token}__ERR"
  need tmux
  tmux send-keys -t "$lane:main" "({ ${cmd} ; } && echo $marker_ok ) || echo $marker_err" C-m
  sleep 0.6
  local out; out="$(tmux capture-pane -pt "$lane:main" -S -50 || true)"
  if echo "$out" | grep -q "$marker_ok"; then
    log "verified $lane $token"
    printf '{"lane":"%s","token":"%s","status":"OK","cmd":%q,"ts":%q}\n' \
      "$lane" "$token" "$cmd" "$(date -Iseconds)" >> receipts/exec.jsonl
    return 0
  fi
  if echo "$out" | grep -q "$marker_err"; then
    warn "error in $lane ($token) — see pane/logs"
    printf '{"lane":"%s","token":"%s","status":"ERR","cmd":%q,"ts":%q}\n' \
      "$lane" "$token" "$cmd" "$(date -Iseconds)" >> receipts/exec.jsonl
    return 2
  fi
  warn "unverified delivery to $lane ($token)"
  return 3
}
SH
chmod +x scripts/lib/tmux.sh

# 3) Unified CLI
cat > bin/tu <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
source scripts/lib/utils.sh
source scripts/lib/tmux.sh

case "${1:-help}" in
  setup)   ensure_sessions; log "sessions ready";;
  assess)  if assess; then log "all lanes UP"; else fail "one or more lanes DOWN"; fi ;;
  route)   [[ $# -ge 3 ]] || fail "usage: bin/tu route <Lane> \"<cmd>\""; route "$2" "$3" ;;
  *)       echo "Usage: bin/tu {setup|assess|route <Lane> \"<cmd>\"}";;
esac
SH
chmod +x bin/tu

# 4) S² Core (Node + Express + OTel)
mkdir -p services/s2-core
cat > services/s2-core/package.json <<'JSON'
{ "name":"s2-core","version":"1.0.0","type":"module",
  "scripts":{ "start":"node index.js" },
  "dependencies":{
    "express":"^4.19.2",
    "@opentelemetry/api":"^1.9.0",
    "@opentelemetry/sdk-node":"^0.54.0",
    "@opentelemetry/auto-instrumentations-node":"^0.54.0"
  }
}
JSON

cat > services/s2-core/otel.js <<'JS'
import { NodeSDK } from "@opentelemetry/sdk-node";
import { getNodeAutoInstrumentations } from "@opentelemetry/auto-instrumentations-node";
const sdk = new NodeSDK({ instrumentations: [getNodeAutoInstrumentations()] });
sdk.start();
JS

cat > services/s2-core/index.js <<'JS'
import "./otel.js";
import express from "express";
const app = express();
const START = Date.now();

app.get("/live",  (_,res)=>res.status(200).json({status:"live"}));
app.get("/ready", (_,res)=>res.status(200).json({status:"ready"})); // extend with deps checks
app.get("/metrics",(_,res)=>res.status(200).json({
  uptime_ms: Date.now()-START,
  golden:{latency_ms:0, traffic_rps:0, errors_per_min:0, saturation_pct:0}
}));

const PORT = process.env.PORT || 9004;
app.listen(PORT, ()=>console.log(`[S2-Core] listening ${PORT}`));
JS

( cd services/s2-core && npm i >/dev/null 2>&1 || true )

# 5) launchd agent (WorkingDirectory, PATH, KeepAlive)
mkdir -p "$HOME/Library/LaunchAgents"
NODE_BIN="$(command -v node)"
cat > "$HOME/Library/LaunchAgents/com.aican.s2-core.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
 "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.aican.s2-core</string>
  <key>ProgramArguments</key>
  <array>
    <string>${NODE_BIN}</string>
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

# 6) Spin up lanes + sanity checks
bin/tu setup || true
sleep 1
curl -fsS http://localhost:9004/live | jq . || true
echo "==> Done. Try: bin/tu assess && bin/tu route '9.Fly' 'ls -la'"