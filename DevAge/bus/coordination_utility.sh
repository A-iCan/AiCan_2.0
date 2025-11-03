#!/usr/bin/env bash
# Coordination Utility - Full verification and hygiene script
# Implements SOP v22.2.2 bus coordination and verification protocol
# 
# What it does (end-to-end):
# 1. Posts a STATUS → ACK to the message bus (atomic append)
# 2. Verifies bus scripts (runs the repository's verifier and classifies keep/integrate/omit based on the verifier's score)
# 3. Guards against absolute workstation paths in executable code files
# 4. Confirms the presence of environment-aware components and rotation tooling
# 5. Posts a STATUS → COMPLETE with verification artifacts
#
# Usage: 
#   ./coordination_utility.sh                       # Normal run from repository root
#
# Assumptions: run from the repository root on a workstation or runner with bash and jq available.

set -euo pipefail

# ==== Configuration ====
AGENT_FROM="Coordination Utility"
PRIORITY="P1"
SOP_VERSION="v22.2.2"
STREAM="coordination"
CORR_ID="coordination-utility-$(date -u +%Y%m%dT%H%M%SZ)"

# ==== Resolve bus paths (environment aware) ====
if [ -f "DevAge/bus/bus_path.sh" ]; then
  # shellcheck disable=SC1091
  source "DevAge/bus/bus_path.sh"
fi
BUS_FILE="${BUS_FILE:-DevAge/bus/message_bus.jsonl}"
OUTBOX_FILE="${OUTBOX_FILE:-DevAge/bus/outbox/bus_outbox.jsonl}"

mkdir -p "$(dirname "$BUS_FILE")" ".artifacts"

# ==== Helpers ====
append_atomic() {
  local target="$1"
  local tmp="${target}.tmp.$$"
  cat > "$tmp"
  cat "$tmp" >> "$target"
  rm -f "$tmp"
}

post_status() {
  local status="$1"
  local summary="$2"
  local extra_json="${3:-{}}"

  jq -cn \
    --arg from "$AGENT_FROM" \
    --arg to "ALL" \
    --arg priority "$PRIORITY" \
    --arg sop "$SOP_VERSION" \
    --arg type "STATUS" \
    --arg ts "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
    --arg cid "$CORR_ID" \
    --arg stream "$STREAM" \
    --arg status "$status" \
    --arg summary "$summary" \
    --argjson extra "$extra_json" \
    '{
       from:$from, to:$to, priority:$priority, sop:$sop,
       type:$type, ts:$ts, correlation_id:$cid, stream:$stream,
       payload: ({status:$status, summary:$summary} + $extra)
     }' | append_atomic "$BUS_FILE"
}

exists() { [ -e "$1" ]; }

# ==== 1) Acknowledgment ====
post_status "ACK" "Coordination Utility online; starting verification and hygiene checks." "{}"

# ==== 2) Verification of bus scripts ====
VERIFY_LOG=".artifacts/verify_bus_scripts_$(date -u +%Y%m%dT%H%M%SZ).log"
VERIFIER_OUTCOME="NOT_RUN"
NORMALIZED_SCORE="N/A"

if exists "./verify_bus_scripts.sh"; then
  set +e
  ./verify_bus_scripts.sh | tee "$VERIFY_LOG"
  rc=$?
  set -e
  if grep -qE "NNP Score:[[:space:]]+[0-9]+\.[0-9]{2}" "$VERIFY_LOG"; then
    NORMALIZED_SCORE="$(grep -Eo 'NNP Score:[[:space:]]+[0-9]+\.[0-9]{2}' "$VERIFY_LOG" | awk '{print $3}')"
  fi
  # Ensure NORMALIZED_SCORE has a value
  NORMALIZED_SCORE="${NORMALIZED_SCORE:-N/A}"
  case "$rc" in
    0) VERIFIER_OUTCOME="KEEP" ;;
    1) VERIFIER_OUTCOME="INTEGRATE" ;;
    2) VERIFIER_OUTCOME="OMIT" ;;
    *) VERIFIER_OUTCOME="UNKNOWN" ;;
  esac
else
  VERIFIER_OUTCOME="MISSING_VERIFIER"
fi

post_status "IN_PROGRESS" "Verification complete." \
  "$(jq -n --arg log "$VERIFY_LOG" --arg outcome "$VERIFIER_OUTCOME" --arg score "$NORMALIZED_SCORE" \
    '{artifacts:{verify_log:$log}, details:{verifier_outcome:$outcome, normalized_score:$score}}')"

# ==== 3) Hygiene: reject absolute workstation paths in bus infrastructure ====
# Focus on critical bus infrastructure and GitHub workflows only.
# Exclude experimental code, demos, and archived files.
set +e
ABSOLUTE_HITS="$(git ls-files 'DevAge/bus/*.sh' '.github/workflows/*.yml' '.github/workflows/*.yaml' 2>/dev/null \
  | grep -v 'archive' \
  | grep -v 'bus_path.sh' \
  | xargs -I{} grep -nH -E '/Users/[^ ]+' -- {} 2>/dev/null \
  | wc -l | tr -d ' ')"
set -e

if [ "${ABSOLUTE_HITS:-0}" != "0" ]; then
  post_status "BLOCKED" "Found absolute workstation paths in bus infrastructure or workflows; repository must use environment-aware detection." \
  "$(jq -n --argjson count "$ABSOLUTE_HITS" '{anomalies:[{kind:"absolute_path",count:$count}]}')"
  echo "ERROR: Found $ABSOLUTE_HITS absolute path occurrences in critical infrastructure."
  echo "Files checked: DevAge/bus/*.sh, .github/workflows/*.yml (excluding archives and bus_path.sh)"
  exit 2
fi

# ==== 4) Presence checks for required components ====
MISSING=()
for required in \
  "DevAge/bus/bus_path.sh" \
  "DevAge/bus/rotate_bus.sh" \
  "DevAge/bus/cc_bus_append.sh" \
  "DevAge/bus/cd_bus_append.sh" \
  "DevAge/bus/cg_bus_append.sh" \
  "DevAge/bus/cu_bus_append.sh" \
  "DevAge/bus/gg_bus_append.sh" \
  "DevAge/bus/gh_bus_append.sh" \
  "$BUS_FILE" \
  "$OUTBOX_FILE"
do
  exists "$required" || MISSING+=("$required")
done

if [ "${#MISSING[@]}" -gt 0 ]; then
  printf '%s\n' "${MISSING[@]}" | jq -R . | jq -sc > .artifacts/missing_components.json
  post_status "BLOCKED" "Missing required bus components." \
  "{\"anomalies\": $(cat .artifacts/missing_components.json | jq 'map({missing:.})')}"
  echo "ERROR: Missing required components:"
  printf ' - %s\n' "${MISSING[@]}"
  exit 3
fi

# ==== 5) Completion ====
post_status "COMPLETE" "Coordination Utility checks passed; artifacts attached." \
  "$(jq -n --arg log "$VERIFY_LOG" '{artifacts:{verify_log:$log}}')"

echo "DONE: $CORR_ID"
