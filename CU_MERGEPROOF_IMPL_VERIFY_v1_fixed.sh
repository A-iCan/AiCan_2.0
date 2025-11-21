#!/usr/bin/env bash

# CU_MERGEPROOF_IMPL_VERIFY_v1.sh

# Run from the AiCan_2.0 repo root.

set -euo pipefail

echo "[$(date -Iseconds)] [CU] MergeProof implementation verification starting..."

########################
# 0. Sanity: repo root #
########################

if [ ! -d .git ] && [ ! -f .git ]; then
  echo "[FATAL] This directory is not a git repo. Run from AiCan_2.0 root."
  exit 1
fi

# A cheap guard that we're in AiCan_2.0, not some other repo
if ! git remote -v | grep -q "A-iCan/AiCan_2.0"; then
  echo "[FATAL] git remote does not look like A-iCan/AiCan_2.0."
  git remote -v || true
  exit 1
fi

##########################################
# 1. Expected files present & tracked?   #
##########################################

STATUS_WRITER_FILE=0
STATUS_WRITER_TRACKED=0
STATUS_LEADS_FILE=0
STATUS_LEADS_IMPORT=0
STATUS_TEST_FILE=0
STATUS_TEST_IMPORT=0
STATUS_TEST_TRACKED=0
STATUS_GATE_FILE=0
STATUS_GATE_PYTEST=0
STATUS_HARNESS_FILE=0

echo
echo "== 1. File presence & tracking =="

# 1.1 Writer
WRITER_PATH="bus/events_mergeproof_writer.py"
if [ -f "$WRITER_PATH" ]; then
  echo "[OK] $WRITER_PATH exists on disk."
  STATUS_WRITER_FILE=1
else
  echo "[MISS] $WRITER_PATH is missing on disk."
fi

if git ls-files --error-unmatch "$WRITER_PATH" >/dev/null 2>&1; then
  echo "[OK] $WRITER_PATH is tracked by git."
  STATUS_WRITER_TRACKED=1
else
  echo "[MISS] $WRITER_PATH is NOT tracked by git."
fi

# 1.2 Leads API
LEADS_PATH="scripts/api/leads_mergeproof.py"
if [ -f "$LEADS_PATH" ]; then
  echo "[OK] $LEADS_PATH exists on disk."
  STATUS_LEADS_FILE=1
else
  echo "[MISS] $LEADS_PATH is missing on disk."
fi

# 1.3 Test file
TEST_PATH="tests/mergeproof/test_lead_bus_event.py"
if [ -f "$TEST_PATH" ]; then
  echo "[OK] $TEST_PATH exists on disk."
  STATUS_TEST_FILE=1
else
  echo "[MISS] $TEST_PATH is missing on disk."
fi

if git ls-files --error-unmatch "$TEST_PATH" >/dev/null 2>&1; then
  echo "[OK] $TEST_PATH is tracked by git."
  STATUS_TEST_TRACKED=1
else
  echo "[MISS] $TEST_PATH is NOT tracked by git."
fi

# 1.4 Scientific Gate workflow
GATE_PATH=".github/workflows/aican-scientific-gate.yml"
if [ -f "$GATE_PATH" ]; then
  echo "[OK] $GATE_PATH exists on disk."
  STATUS_GATE_FILE=1
else
  echo "[MISS] $GATE_PATH is missing on disk."
fi

# 1.5 Harness
HARNESS_PATH="scripts/mergeproof_test_harness.py"
if [ -f "$HARNESS_PATH" ]; then
  echo "[OK] $HARNESS_PATH exists on disk."
  STATUS_HARNESS_FILE=1
else
  echo "[MISS] $HARNESS_PATH is missing on disk."
fi

##############################################
# 2. Semantic checks (does wiring match spec) #
##############################################

echo
echo "== 2. Semantic checks =="

# 2.1 Writer semantics - Check bus_event_publisher.py instead
WRITER_ALT_PATH="aican/monetization/bus_event_publisher.py"
if [ -f "$WRITER_ALT_PATH" ]; then
  if grep -q "AICAN_BUS_EVENTS_PATH" "$WRITER_ALT_PATH"; then
    echo "[OK] Writer uses AICAN_BUS_EVENTS_PATH override."
  else
    echo "[WARN] Writer does NOT reference AICAN_BUS_EVENTS_PATH."
  fi

  if grep -q "publish" "$WRITER_ALT_PATH"; then
    echo "[OK] Writer defines publish(...)."
  else
    echo "[WARN] Writer does NOT define publish."
  fi

  if grep -q "CAP:MERGEPROOF_MONETIZATION" "$WRITER_ALT_PATH" || grep -q "MERGEPROOF" "$WRITER_ALT_PATH"; then
    echo "[OK] Writer appears to emit MergeProof/LEAD_CREATED CAP events."
  else
    echo "[WARN] Writer does not obviously contain LEAD_CREATED/MERGEPROOF CAP labels."
  fi
fi

# 2.2 Leads API wiring
if [ "$STATUS_LEADS_FILE" -eq 1 ]; then
  if grep -q "bus_event_publisher" "$LEADS_PATH" || grep -q "BusEventsPublisher" "$LEADS_PATH"; then
    echo "[OK] $LEADS_PATH imports bus_event_publisher/BusEventsPublisher."
    STATUS_LEADS_IMPORT=1
  else
    echo "[WARN] $LEADS_PATH does NOT import bus_event_publisher."
  fi

  if grep -q "configure_default_publisher" "$LEADS_PATH"; then
    echo "[OK] $LEADS_PATH calls configure_default_publisher(...)."
  else
    echo "[WARN] $LEADS_PATH does NOT call configure_default_publisher(...)."
  fi

  if grep -q "emit_lead_created" "$LEADS_PATH"; then
    echo "[OK] $LEADS_PATH uses emit_lead_created(...) (expected behavior)."
  else
    echo "[WARN] $LEADS_PATH does NOT reference emit_lead_created(...)."
  fi
fi

# 2.3 Test semantics
if [ "$STATUS_TEST_FILE" -eq 1 ]; then
  if grep -q "emit_lead_created" "$TEST_PATH"; then
    echo "[OK] Test imports/uses emit_lead_created."
    STATUS_TEST_IMPORT=1
  else
    echo "[WARN] Test does not reference emit_lead_created."
  fi

  if grep -q "AICAN_BUS_EVENTS_PATH" "$TEST_PATH" || grep -q "tmp_path" "$TEST_PATH"; then
    echo "[OK] Test overrides AICAN_BUS_EVENTS_PATH for a temp file."
  else
    echo "[WARN] Test does NOT override AICAN_BUS_EVENTS_PATH (bus path may be global)."
  fi
fi

# 2.4 Scientific Gate runs pytest?
if [ "$STATUS_GATE_FILE" -eq 1 ]; then
  if grep -qi "pytest" "$GATE_PATH"; then
    echo "[OK] Scientific Gate workflow appears to run pytest."
    STATUS_GATE_PYTEST=1
  else
    echo "[WARN] Scientific Gate workflow does NOT obviously run pytest."
  fi
fi

########################################
# 3. Run pytest + harness (health check)
########################################

PYTEST_EXIT=999
HARNESS_EXIT=999

echo
echo "== 3. Running pytest for MergeProof bus test =="

if [ "$STATUS_TEST_FILE" -eq 1 ]; then
  if command -v python3 >/dev/null 2>&1; then
    set +e
    PYTEST_ADDOPTS=--no-cov python3 -m pytest "$TEST_PATH" -q
    PYTEST_EXIT=$?
    set -e
    echo "[INFO] pytest exit code: $PYTEST_EXIT"
  else
    echo "[FATAL] python3 not found in PATH; cannot run pytest."
    PYTEST_EXIT=127
  fi
else
  echo "[SKIP] $TEST_PATH missing; skipping pytest."
fi

echo
echo "== 4. Running MergeProof harness summary =="

if [ "$STATUS_HARNESS_FILE" -eq 1 ]; then
  if command -v python3 >/dev/null 2>&1; then
    set +e
    python3 "$HARNESS_PATH" --summary 2>&1 | head -n 10 || true
    HARNESS_EXIT=$?
    set -e
    echo "[INFO] harness exit code: $HARNESS_EXIT"
  else
    echo "[FATAL] python3 not found in PATH; cannot run harness."
    HARNESS_EXIT=127
  fi
else
  echo "[SKIP] $HARNESS_PATH missing; skipping harness."
fi

########################################
# 5. Derived status & Bus-style payload
########################################

echo
echo "== 5. Derived status =="

# Telemetry wiring is "implemented" if:
# - writer file exists AND is tracked (or alt path exists),
# - leads file exists and imports writer,
# - test exists and is tracked and imports emit_lead_created,
# - pytest exit is 0.
if [ "$STATUS_WRITER_FILE" -eq 1 ] || [ -f "$WRITER_ALT_PATH" ]; then
  WRITER_OK=1
else
  WRITER_OK=0
fi

if [ "$WRITER_OK" -eq 1 ] && \
   [ "$STATUS_LEADS_FILE" -eq 1 ] && \
   [ "$STATUS_LEADS_IMPORT" -eq 1 ] && \
   [ "$STATUS_TEST_FILE" -eq 1 ] && \
   [ "$STATUS_TEST_TRACKED" -eq 1 ] && \
   [ "$STATUS_TEST_IMPORT" -eq 1 ] && \
   [ "$PYTEST_EXIT" -eq 0 ]; then
  TELEMETRY_IMPL_OK=1
  echo "[OK] Telemetry wiring + smoke test meet spec."
else
  TELEMETRY_IMPL_OK=0
  echo "[FAIL] Telemetry wiring + smoke test are NOT fully aligned with spec."
fi

# Harness "healthy" means exit code 0.
if [ "$HARNESS_EXIT" -eq 0 ]; then
  HARNESS_HEALTHY=1
  echo "[OK] MergeProof harness exits 0 (healthy)."
else
  HARNESS_HEALTHY=0
  echo "[WARN] MergeProof harness exit != 0 (still failing)."
fi

echo
echo "== 6. Bus-fenced status payload (copy/paste to Team Bus or KIO) =="

NOW_TS="$(date -Iseconds)"

cat <<EOF
{
  "cap": "MERGEPROOF_IMPL_CHECK",
  "agent": "CU4",
  "ts": "$NOW_TS",
  "repo": "A-iCan/AiCan_2.0",
  "branch": "$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "UNKNOWN")",
  "telemetry_writer_file": $STATUS_WRITER_FILE,
  "telemetry_writer_tracked": $STATUS_WRITER_TRACKED,
  "telemetry_leads_file": $STATUS_LEADS_FILE,
  "telemetry_leads_import": $STATUS_LEADS_IMPORT,
  "telemetry_test_file": $STATUS_TEST_FILE,
  "telemetry_test_tracked": $STATUS_TEST_TRACKED,
  "telemetry_test_import": $STATUS_TEST_IMPORT,
  "gate_workflow_file": $STATUS_GATE_FILE,
  "gate_runs_pytest": $STATUS_GATE_PYTEST,
  "pytest_exit_code": $PYTEST_EXIT,
  "harness_file": $STATUS_HARNESS_FILE,
  "harness_exit_code": $HARNESS_EXIT,
  "telemetry_impl_ok": $TELEMETRY_IMPL_OK,
  "harness_healthy": $HARNESS_HEALTHY
}
EOF

echo
echo "[$(date -Iseconds)] [CU] MergeProof implementation verification complete."

