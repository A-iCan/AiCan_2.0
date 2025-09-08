#!/usr/bin/env bash
set -euo pipefail

# --- Settings ---
export AAG_MODE="autonomous"               # turns on auto-approve path
export AAG_RISK_THRESHOLD="low"            # auto-approve only low/medium; gate on high
export AAA_DIR="${HOME}/.synergy_coordination/aican-fly"
export LOGDIR=".aican_logs/aican-fly"
export N8N_URL="${N8N_URL:-}"              # optional: https://n8n.example.com

mkdir -p "$AAA_DIR"/{inbox,outbox,registry} "$LOGDIR" .claude/{hooks,scripts}

say(){ printf "\033[1;32m▶ %s\033[0m\n" "$*"; }
warn(){ printf "\033[1;33m⚠ %s\033[0m\n" "$*"; }

say "AAG Autopilot Setup - Enabling Autonomous Mode"
say "AAA Bus: $AAA_DIR"
say "Risk Threshold: $AAG_RISK_THRESHOLD"

# 1) AAG policy (what we auto-approve)
cat > "$AAA_DIR/policy.json" <<'JSON'
{
  "allow": [
    {"cmd": "claude run capture",  "risk": "low"},
    {"cmd": "claude run enrich",   "risk": "low"},
    {"cmd": "claude run research", "risk": "medium"},
    {"cmd": "claude run build",    "risk": "medium"},
    {"cmd": "npx vercel --prod --yes", "risk": "medium"},
    {"cmd": "/usr/local/bin/npx vercel --prod --yes", "risk": "medium"},
    {"cmd": "npm run build", "risk": "low"},
    {"cmd": "npm ci", "risk": "low"},
    {"cmd": "python3 test_88_aican_fly.py", "risk": "low"}
  ],
  "deny": [
    {"pattern": "rm -rf /"},
    {"pattern": "echo .*SECRET.*"},
    {"pattern": "git push.*force"},
    {"pattern": "npm publish"}
  ],
  "gates": {
    "deploy": {"requires": ["tests:pass","build:ok"]},
    "build": {"requires": ["deps:installed"]},
    "research": {"requires": ["capture:complete"]}
  },
  "settings": {
    "max_concurrent": 3,
    "timeout_seconds": 300,
    "retry_count": 2
  }
}
JSON

say "✅ Policy created: $AAA_DIR/policy.json"

# 2) Lightweight Auto-Approver daemon (watches AAA inbox and approves if policy allows)
cat > "$AAA_DIR/auto_approver.sh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
AAA="${HOME}/.synergy_coordination/aican-fly"
POLICY="$AAA/policy.json"
INBOX="$AAA/inbox"
OUTBOX="$AAA/outbox"
LOG=".aican_logs/aican-fly/auto_approver.log"
mkdir -p "$(dirname "$LOG")" "$INBOX" "$OUTBOX"
touch "$LOG"

# Validate policy JSON
jq -e . "$POLICY" >/dev/null || { echo "ERROR: Invalid policy JSON" | tee -a "$LOG"; exit 1; }

echo "[$(date '+%Y-%m-%d %H:%M:%S')] AAG Autopilot starting - watching $INBOX ..." | tee -a "$LOG"

# Track running processes to respect max_concurrent
declare -A RUNNING_PIDS=()
MAX_CONCURRENT=$(jq -r '.settings.max_concurrent // 3' "$POLICY")

cleanup_finished() {
  for pid in "${!RUNNING_PIDS[@]}"; do
    if ! kill -0 "$pid" 2>/dev/null; then
      echo "[$(date '+%Y-%m-%d %H:%M:%S')] Process $pid finished: ${RUNNING_PIDS[$pid]}" | tee -a "$LOG"
      unset RUNNING_PIDS["$pid"]
    fi
  done
}

while true; do
  cleanup_finished

  # Skip if at capacity
  if [[ ${#RUNNING_PIDS[@]} -ge $MAX_CONCURRENT ]]; then
    sleep 1; continue
  fi

  for f in "$INBOX"/*.json; do
    [[ -e "$f" ]] || { sleep 0.3; continue; }

    CMD=$(jq -r '.cmd // ""' "$f" 2>/dev/null || echo "")
    RISK=$(jq -r '.risk // "low"' "$f" 2>/dev/null || echo "low")
    TESTS=$(jq -r '.signals.tests // ""' "$f" 2>/dev/null || echo "")
    BUILD=$(jq -r '.signals.build // ""' "$f" 2>/dev/null || echo "")
    PHASE=$(jq -r '.phase // ""' "$f" 2>/dev/null || echo "")

    [[ -n "$CMD" ]] || { mv "$f" "$OUTBOX/invalid-$(date +%s).json"; continue; }

    # Check deny patterns first
    DENIED=false
    while IFS= read -r pattern; do
      [[ -n "$pattern" && "$CMD" =~ $pattern ]] && { DENIED=true; break; }
    done < <(jq -r '.deny[]?.pattern // empty' "$POLICY")

    if [[ "$DENIED" == "true" ]]; then
      echo "[$(date '+%Y-%m-%d %H:%M:%S')] [DENY] Blocked command: $CMD" | tee -a "$LOG"
      mv "$f" "$OUTBOX/denied-$(date +%s).json"
      continue
    fi

    # Check allow patterns
    ALLOW=$(jq --arg c "$CMD" --arg r "$RISK" \
      '.allow[] | select(.cmd==$c and (.risk==$r or .risk=="low" or (.risk=="medium" and ($r=="low" or $r=="medium"))))' \
      "$POLICY" | wc -l | tr -d ' ')

    # Special gate for deploy - require tests and build success
    if [[ "$CMD" =~ vercel && ( "$TESTS" != "pass" || "$BUILD" != "ok" ) ]]; then
      echo "[$(date '+%Y-%m-%d %H:%M:%S')] [GATE] Deploy blocked - tests:$TESTS build:$BUILD" | tee -a "$LOG"
      mv "$f" "$OUTBOX/gated-$(date +%s).json"
      continue
    fi

    if [[ "$ALLOW" -gt 0 ]]; then
      echo "[$(date '+%Y-%m-%d %H:%M:%S')] [APPROVE] Starting: $CMD" | tee -a "$LOG"

      # Execute command in background and track PID
      (
        cd "/Users/nguythe/AiCan_2.0/apps/aican-fly" 2>/dev/null || cd "/Users/nguythe/AiCan_2.0"
        timeout 300 bash -lc "$CMD" >> ".aican_logs/aican-fly/auto_exec.log" 2>&1
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] [COMPLETE] $CMD" >> "$LOG"
      ) &

      EXEC_PID=$!
      RUNNING_PIDS["$EXEC_PID"]="$CMD"

      # Move to outbox with execution tracking
      jq --arg pid "$EXEC_PID" '. + {"execution_pid": $pid, "started_at": now}' "$f" > "$OUTBOX/approved-$(date +%s).json"
      rm "$f"

      # Post to webhook if available
      if [[ -n "${N8N_URL:-}" && -n "$PHASE" ]]; then
        curl -s -X POST "${N8N_URL%/}/webhook/aican-$PHASE" \
          -H "Content-Type: application/json" \
          -d "{\"project\":\"AiCan Fly\",\"phase\":\"$PHASE\",\"status\":\"executing\",\"pid\":\"$EXEC_PID\"}" \
          >/dev/null 2>&1 || true
      fi

    else
      echo "[$(date '+%Y-%m-%d %H:%M:%S')] [MANUAL] Requires approval: $CMD (risk:$RISK)" | tee -a "$LOG"
      mv "$f" "$OUTBOX/manual-$(date +%s).json"
    fi

    # Respect concurrency limit
    [[ ${#RUNNING_PIDS[@]} -ge $MAX_CONCURRENT ]] && break
  done

  sleep 0.5
done
SH
chmod +x "$AAA_DIR/auto_approver.sh"

say "✅ Auto-approver daemon created: $AAA_DIR/auto_approver.sh"

# 3) Claude hook: whenever a phase starts, write an approval ticket to AAA inbox
cat > .claude/hooks/PreToolUse.sh <<'HOOK'
#!/usr/bin/env bash
set -euo pipefail

# Only activate in autonomous mode
[[ "${AAG_MODE:-manual}" != "autonomous" ]] && exit 0

CMD="$(jq -r '.tool_input.command // ""' 2>/dev/null || echo "")"
[[ -z "$CMD" ]] && exit 0

# Determine phase and risk level
PHASE=""
RISK="low"
case "$CMD" in
  *"claude run capture"*)  PHASE="capture"; RISK="low" ;;
  *"claude run enrich"*)   PHASE="enrich"; RISK="low" ;;
  *"claude run research"*) PHASE="research"; RISK="medium" ;;
  *"claude run build"*)    PHASE="build"; RISK="medium" ;;
  *"vercel --prod --yes"*) PHASE="deploy"; RISK="medium" ;;
  *"npm run build"*)       PHASE="build"; RISK="low" ;;
  *"python3 test_88"*)     PHASE="test"; RISK="low" ;;
  *) exit 0 ;;
esac

AAA_DIR="${AAA_DIR:-${HOME}/.synergy_coordination/aican-fly}"
mkdir -p "$AAA_DIR/inbox"

# Create approval ticket
TICKET_FILE="$AAA_DIR/inbox/${PHASE}-$(date +%s)-$$.json"
cat > "$TICKET_FILE" <<JSON
{
  "cmd": "$CMD",
  "phase": "$PHASE",
  "risk": "$RISK",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "source": "claude_hook",
  "signals": {
    "tests": "${TESTS_STATUS:-unknown}",
    "build": "${BUILD_STATUS:-unknown}",
    "deps": "installed"
  }
}
JSON

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Ticket created: $TICKET_FILE for $CMD" >> ".aican_logs/aican-fly/hook.log"
HOOK
chmod +x .claude/hooks/PreToolUse.sh

say "✅ Claude PreToolUse hook created"

# 4) Start autopilot daemon
if pgrep -f "auto_approver.sh" >/dev/null; then
  warn "Auto-approver already running - killing existing process"
  pkill -f "auto_approver.sh" || true
  sleep 1
fi

nohup "$AAA_DIR/auto_approver.sh" >/dev/null 2>&1 &
DAEMON_PID=$!
sleep 1

if kill -0 "$DAEMON_PID" 2>/dev/null; then
  say "✅ AAG Autopilot: ACTIVE (pid $DAEMON_PID)"
  echo "$DAEMON_PID" > "$AAA_DIR/autopilot.pid"
else
  warn "❌ Failed to start autopilot daemon"
  exit 1
fi

# 5) Register this instance in AAA registry
HOSTNAME=$(hostname)
cat > "$AAA_DIR/registry/$HOSTNAME-autopilot.json" <<JSON
{
  "host": "$HOSTNAME",
  "mode": "autonomous",
  "pid": $DAEMON_PID,
  "started_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "policy_file": "$AAA_DIR/policy.json",
  "inbox": "$AAA_DIR/inbox",
  "outbox": "$AAA_DIR/outbox"
}
JSON

# 6) Update Claude config for hooks (if claude CLI is available)
if command -v claude >/dev/null 2>&1; then
  claude config set hooks.PreToolUse .claude/hooks/PreToolUse.sh >/dev/null 2>&1 || true
  say "✅ Claude hooks configured"
fi

echo ""
say "🚀 AAG AUTOPILOT SYSTEM ACTIVE"
echo "┌─ Configuration ──────────────────────────────────────"
echo "│ Mode: $AAG_MODE"
echo "│ Risk Threshold: $AAG_RISK_THRESHOLD"
echo "│ Max Concurrent: $(jq -r '.settings.max_concurrent' "$AAA_DIR/policy.json")"
echo "│ Policy: $AAA_DIR/policy.json"
echo "│ Bus Directory: $AAA_DIR"
echo "│ Daemon PID: $DAEMON_PID"
echo "└─────────────────────────────────────────────────────"
echo ""
say "🎮 OPERATIONAL CONTROLS:"
echo "• Monitor: tail -f $LOGDIR/auto_approver.log"
echo "• Manual ticket: echo '{\"cmd\":\"npm run build\",\"phase\":\"build\"}' > $AAA_DIR/inbox/manual.json"
echo "• Pause autonomy: export AAG_MODE=manual"
echo "• Resume autonomy: export AAG_MODE=autonomous"
echo "• Stop daemon: kill $DAEMON_PID"
echo ""
say "📡 TMUX COORDINATION:"
echo "• Broadcast to all panes: tmux set-window-option synchronize-panes on"
echo "• Stop broadcast: tmux set-window-option synchronize-panes off"
echo "• Scale to 8-12 terminals: Fine with I/O-bound tasks on your machine"
echo ""
say "Ready for autonomous 5-phase pipeline execution!"
