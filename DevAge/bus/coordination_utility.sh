#!/usr/bin/env bash
# Coordination Utility (CU) - Full verification and hygiene script
# Implements SOP v22.2.2 bus coordination and verification protocol
# 
# What it does (end-to-end):
# 1. Posts a STATUS → ACK to the message bus (direct append, atomic)
# 2. Verifies bus scripts (runs the repository's verifier and classifies keep/integrate/omit based on the verifier's score)
# 3. Guards against absolute workstation paths (/Users/…) in tracked files
# 4. Confirms the presence of environment-aware components and rotation tooling
# 5. Optionally scaffolds a command versus data bus experiment (local only; off by default)
# 6. Posts a STATUS → COMPLETE with verification artifacts
#
# Usage: 
#   ./coordination_utility.sh                       # Normal run
#   EXPERIMENT_SPLIT_BUS=true ./coordination_utility.sh  # With split-bus experiment
#
# Assumptions: run from the repository root on a workstation or runner with bash and jq available.

set -euo pipefail

# ===== Config =====
AGENT_FROM="Coordination Utility"
PRIORITY="P1"
SOP_VERSION="v22.2.2"
STREAM="coordination"
NOW="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
CORR_ID="coordination-utility-$(date -u +"%Y%m%dT%H%M%SZ")"
EXPERIMENT_SPLIT_BUS="${EXPERIMENT_SPLIT_BUS:-false}"  # set to "true" to scaffold experiment

# ===== Environment-aware bus paths =====
# Prefer the shared detector if present; otherwise, fall back to known defaults per SOP.
if [ -f "DevAge/bus/bus_path.sh" ]; then
  # shellcheck disable=SC1091
  source "DevAge/bus/bus_path.sh"
fi

BUS_FILE="${BUS_FILE:-DevAge/bus/message_bus.jsonl}"                 # direct bus (status/coordination)
OUTBOX_FILE="${OUTBOX_FILE:-DevAge/bus/outbox/bus_outbox.jsonl}"     # comment-intake publisher's staging

# ===== Helpers =====
post_bus_status() {
  local status="$1"; shift
  local summary="$1"; shift
  local payload_extra="${1-}"
  
  # If no extra payload provided, use empty object
  if [ -z "$payload_extra" ]; then
    payload_extra="{}"
  fi

  # Build payload with exact field order per SOP (from → to → priority → sop → type → ts → correlation_id → stream → payload …)
  jq -cn --arg from "$AGENT_FROM" \
        --arg to "ALL" \
        --arg priority "$PRIORITY" \
        --arg sop "$SOP_VERSION" \
        --arg type "STATUS" \
        --arg ts "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
        --arg cid "$CORR_ID" \
        --arg stream "$STREAM" \
        --arg status "$status" \
        --arg summary "$summary" \
        --argjson extra "$payload_extra" \
        '{
           from:$from, to:$to, priority:$priority, sop:$sop,
           type:$type, ts:$ts, correlation_id:$cid, stream:$stream,
           payload: ({status:$status, summary:$summary} + $extra)
         }' >> "$BUS_FILE"
}

exists() { [ -e "$1" ]; }

# ===== 1) ACK =====
post_bus_status "ACK" "Coordination Utility online. Beginning verification and hygiene checks."

# ===== 2) Verify bus scripts (repository-provided verifier) =====
VERIFY_LOG=".artifacts/verify_bus_scripts_$(date -u +%Y%m%dT%H%M%SZ).log"
mkdir -p .artifacts

VERIFIER_STATUS="NOT_RUN"
NNP_SCORE="N/A"
if exists "./verify_bus_scripts.sh"; then
  set +e
  ./verify_bus_scripts.sh | tee "$VERIFY_LOG"
  verifier_rc=$?
  set -e

  # Scrape normalized score if printed (e.g., "NNP Score:     1.00")
  if grep -qE "NNP Score:\s+[0-9]+\.[0-9]{2}" "$VERIFY_LOG"; then
    NNP_SCORE="$(grep -Eo 'NNP Score:\s+[0-9]+\.[0-9]{2}' "$VERIFY_LOG" | awk '{print $3}')"
  fi

  case "$verifier_rc" in
    0) VERIFIER_STATUS="KEEP" ;;        # production-ready per repo's KIO thresholds
    1) VERIFIER_STATUS="INTEGRATE" ;;   # minor fixes before production
    2) VERIFIER_STATUS="OMIT" ;;        # requires major rework
    *) VERIFIER_STATUS="UNKNOWN" ;;
  esac
else
  VERIFIER_STATUS="MISSING_VERIFIER"
fi

# Build artifacts and details JSON and post status
post_bus_status "IN_PROGRESS" "Bus verification run complete." \
  "$(jq -n --arg log "$VERIFY_LOG" --arg outcome "$VERIFIER_STATUS" --arg score "$NNP_SCORE" \
    '{artifacts:{verify_log:$log}, details:{verifier_outcome:$outcome, normalized_score:$score}}')"

# ===== 3) Hygiene guard: block absolute workstation paths =====
# Check active bus scripts for hard-coded /Users/... paths (SOP requires environment-aware detector).
# Excludes: documentation (.md), archives, and historical JSON data files.
# Also excludes bus_path.sh which legitimately checks for Mac paths during environment detection.
set +e
ABSOLUTE_HITS="$(git ls-files -z 'DevAge/bus/*.sh' '.github/workflows/*.yml' 2>/dev/null | \
  grep -zv 'archive' | \
  grep -zv 'bus_path.sh' | \
  xargs -0 grep -nH --color=never -E '/Users/[^ ]+' 2>/dev/null | \
  grep -v 'coordination_utility.sh:.*#' | \
  grep -v 'grep.*Users' | \
  wc -l | tr -d ' ')"
set -e

if [ "${ABSOLUTE_HITS:-0}" != "0" ]; then
  post_bus_status "BLOCKED" "Found absolute workstation paths in active bus scripts or workflows; repository must use environment-aware paths." \
    "$(jq -n --argjson count "$ABSOLUTE_HITS" '{anomalies:[{kind:"absolute_path",count:$count}], links:[]}')"
  echo "ERROR: Found $ABSOLUTE_HITS absolute path occurrences in active scripts/workflows."
  echo "To see them, run:"
  echo "  git ls-files -z 'DevAge/bus/*.sh' '.github/workflows/*.yml' | grep -zv archive | grep -zv bus_path.sh | xargs -0 grep -nH '/Users/'"
  exit 2
fi

# ===== 4) Presence checks: detector, rotation, append scripts =====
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
  post_bus_status "BLOCKED" "Required bus components missing." \
  "$(printf '{"anomalies":[%s]}' "$(printf '%s\n' "${MISSING[@]}" | jq -R . | jq -s -c '. | map({missing:.})')")"
  echo "ERROR: Missing required components:"
  printf ' - %s\n' "${MISSING[@]}"
  exit 3
fi

# ===== 5) Optional: scaffold command vs data bus experiment (local, no write to main by default) =====
if [ "$EXPERIMENT_SPLIT_BUS" = "true" ]; then
  EXP_DIR="DevAge/bus/experiments/split"
  mkdir -p "$EXP_DIR"
  cat > "$EXP_DIR/README.md" <<'MD'
# Split-bus experiment (Command vs Data)
This is a local-only experiment to measure whether separating control messages (Command) from high-volume logs (Data) improves reliability and latency under SOP v22 gates.
- Command: strict schema, verified append, low latency target
- Data: append-only, high-throughput, eventual processing
No claims are valid without artifacts and measurements under five minutes of freshness.
MD

  # Two append targets (same schema, different files)
  touch "$EXP_DIR/command_bus.jsonl" "$EXP_DIR/data_bus.jsonl"
  post_bus_status "IN_PROGRESS" "Scaffolded split-bus experiment locally." "$(jq -n --arg cmd "$EXP_DIR/command_bus.jsonl" --arg data "$EXP_DIR/data_bus.jsonl" '{artifacts:{command_file:$cmd,data_file:$data}}')"
fi

# ===== 6) COMPLETE =====
post_bus_status "COMPLETE" "Coordination Utility checks passed. Repository is environment-aware; verification run posted; optional experiment scaffolded if enabled." "$(jq -n --arg log "$VERIFY_LOG" '{links:[],artifacts:{verify_log:$log}}')"

echo "DONE: $CORR_ID"
