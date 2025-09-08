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
