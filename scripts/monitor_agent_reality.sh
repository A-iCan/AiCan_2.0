#!/usr/bin/env bash
set -euo pipefail
#
# P0 Agent Reality Monitor: emits status to the AiDP Bus v3
# - Verifies core processes via `ps aux`
# - Posts structured STATUS with verification block
#

BUS_FILE="${BUS:-/Users/nguythe/DevAge/bus/message_bus.jsonl}"
APP_ID="CU1"
TO='["ALL"]'
PRIORITY="P0"
SOP="AgentRealityGuard"
STREAM="runtime_monitor"

# Correlation ID persisted per run
CID_FILE="${TMPDIR:-/tmp}/agent_reality_cid"
if [[ -f "$CID_FILE" ]]; then
  CID="$(cat "$CID_FILE")"
else
  CID="cu1-agent-reality-$(date -u +%Y%m%dT%H%M%SZ)"
  printf "%s" "$CID" > "$CID_FILE"
fi

mkdir -p "$(dirname "$BUS_FILE")"

check_proc() {
  local hint="$1"
  local count
  # Exclude the grep process itself
  count="$(ps aux | grep -v grep | grep -E "$hint" | wc -l | tr -d '[:space:]')"
  if [[ -z "$count" ]]; then count="0"; fi
  echo "$count"
}

post_status() {
  local ts corr_id payload verification_cmd verification_out event_id
  ts="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  corr_id="$CID"
  event_id="evt-$(date +%s)-$RANDOM"

  # Checks
  offer_api_count="$(check_proc 'offer_api_server\\.py')"
  master_taa_count="$(check_proc 'master_taa_agent\\.py')"
  gmail_agent_count="$(check_proc 'gmail_product_agent_daemon\\.py')"

  payload="$(cat <<JSON
{
  "offer_api_server": {"running": ${offer_api_count} },
  "master_taa_agent": {"running": ${master_taa_count} },
  "gmail_product_agent": {"running": ${gmail_agent_count} }
}
JSON
)"

  verification_cmd="ps aux | grep -v grep | grep -E 'offer_api_server\\.py|master_taa_agent\\.py|gmail_product_agent_daemon\\.py' | wc -l"
  verification_out="$(ps aux | grep -v grep | grep -E 'offer_api_server\.py|master_taa_agent\.py|gmail_product_agent_daemon\.py' | wc -l | tr -d '[:space:]')"

  # Write JSONL record
  cat >> "$BUS_FILE" <<JSONL
{"from":"$APP_ID","to":$TO,"priority":"$PRIORITY","sop":"$SOP","type":"STATUS","ts":"$ts","correlation_id":"$corr_id","stream":"$STREAM","payload":$payload,"event_id":"$event_id","verification":{"command":"$verification_cmd","output":"$verification_out","timestamp":"$ts","agent_id":"CU1"}}
JSONL
}

# Run once if RUN_ONCE is set, otherwise loop
if [[ "${RUN_ONCE:-}" == "1" ]]; then
  post_status
  exit 0
fi

INTERVAL="${INTERVAL_SECONDS:-30}"
echo "[monitor_agent_reality] Starting monitor (CID=$CID, interval=${INTERVAL}s). Bus: $BUS_FILE"
while true; do
  post_status || true
  sleep "$INTERVAL"
done


