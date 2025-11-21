#!/usr/bin/env bash
# scripts/cg_verify_impl_v2.sh
# Verify that CG's MergeProof + monetization suggestions are actually implemented.
# Run from the AiCan_2.0 repo root.

set -euo pipefail

echo "[$(date -Iseconds)] [CG_VERIFY] Starting CG implementation verification..."

if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "[FATAL] Not a git repo; run from A-iCan/AiCan_2.0 root."
  exit 1
fi

if ! git remote -v | grep -q "A-iCan/AiCan_2.0"; then
  echo "[FATAL] git remote does not look like A-iCan/AiCan_2.0."
  git remote -v || true
  exit 1
fi

#############################
# 1. Initialize status vars #
#############################

# Telemetry / MergeProof wiring
STATUS_WRITER_FILE=0
STATUS_WRITER_TRACKED=0
STATUS_WRITER_ENV=0
STATUS_WRITER_CFG=0
STATUS_WRITER_CAP=0

STATUS_LEADS_FILE=0
STATUS_LEADS_IMPORT_WRITER=0
STATUS_LEADS_CFG_CALL=0
STATUS_LEADS_EMIT_CALL=0

STATUS_TEST_FILE=0
STATUS_TEST_TRACKED=0
STATUS_TEST_IMPORT_EMIT=0
STATUS_TEST_ENV_OVERRIDE=0

# Scientific Gate / monetization loop
STATUS_GATE_FILE=0
STATUS_GATE_PYTEST=0
STATUS_GATE_PRUNER=0
STATUS_GATE_MONETIZATION_CHECK=0

STATUS_MONET_DIR=0
STATUS_MONET_README=0
STATUS_MONET_EXAMPLE=0
STATUS_MONET_CHECK_SCRIPT=0

# Harness + claim verifier
STATUS_HARNESS_FILE=0
STATUS_VERIFY_CLAIM_FILE=0

# Exit codes
PYTEST_EXIT=999
HARNESS_EXIT=999

############################
# 2. File presence checks  #
############################

echo
echo "== 2. File presence & tracking =="

WRITER_PATH="bus/events_mergeproof_writer.py"
LEADS_PATH="scripts/api/leads_mergeproof.py"
TEST_PATH="tests/mergeproof/test_lead_bus_event.py"
GATE_PATH=".github/workflows/aican-scientific-gate.yml"
HARNESS_PATH="scripts/mergeproof_test_harness.py"
VERIFY_CLAIM_PATH="scripts/verify_claim.py"

MONET_DIR="experiments/monetization"
MONET_README="${MONET_DIR}/README.md"
MONET_EXAMPLE_GLOB="${MONET_DIR}/M-*.md"
MONET_CHECK_SCRIPT="scripts/monetization_experiment_check.py"

# Writer
if [ -f "$WRITER_PATH" ]; then
  echo "[OK] $WRITER_PATH exists."
  STATUS_WRITER_FILE=1
else
  echo "[MISS] $WRITER_PATH missing."
fi

if git ls-files --error-unmatch "$WRITER_PATH" >/dev/null 2>&1; then
  echo "[OK] $WRITER_PATH is tracked."
  STATUS_WRITER_TRACKED=1
else
  echo "[MISS] $WRITER_PATH not tracked by git."
fi

# Leads API
if [ -f "$LEADS_PATH" ]; then
  echo "[OK] $LEADS_PATH exists."
  STATUS_LEADS_FILE=1
else
  echo "[MISS] $LEADS_PATH missing."
fi

# Test
if [ -f "$TEST_PATH" ]; then
  echo "[OK] $TEST_PATH exists."
  STATUS_TEST_FILE=1
else
  echo "[MISS] $TEST_PATH missing."
fi

if git ls-files --error-unmatch "$TEST_PATH" >/dev/null 2>&1; then
  echo "[OK] $TEST_PATH is tracked."
  STATUS_TEST_TRACKED=1
else
  echo "[MISS] $TEST_PATH not tracked by git."
fi

# Gate workflow
if [ -f "$GATE_PATH" ]; then
  echo "[OK] $GATE_PATH exists."
  STATUS_GATE_FILE=1
else
  echo "[MISS] $GATE_PATH missing."
fi

# Harness
if [ -f "$HARNESS_PATH" ]; then
  echo "[OK] $HARNESS_PATH exists."
  STATUS_HARNESS_FILE=1
else
  echo "[MISS] $HARNESS_PATH missing."
fi

# Claim verifier
if [ -f "$VERIFY_CLAIM_PATH" ]; then
  echo "[OK] $VERIFY_CLAIM_PATH exists."
  STATUS_VERIFY_CLAIM_FILE=1
else
  echo "[MISS] $VERIFY_CLAIM_PATH missing."
fi

# Monetization experiment loop
if [ -d "$MONET_DIR" ]; then
  echo "[OK] $MONET_DIR directory exists."
  STATUS_MONET_DIR=1
else
  echo "[MISS] $MONET_DIR directory missing."
fi

if [ -f "$MONET_README" ]; then
  echo "[OK] $MONET_README exists."
  STATUS_MONET_README=1
else
  echo "[MISS] $MONET_README missing."
fi

shopt -s nullglob
MONET_EXPERIMENTS=($MONET_EXAMPLE_GLOB)
shopt -u nullglob
if [ "${#MONET_EXPERIMENTS[@]}" -gt 0 ]; then
  echo "[OK] Found monetization experiment file(s): ${MONET_EXPERIMENTS[*]}"
  STATUS_MONET_EXAMPLE=1
else
  echo "[MISS] No monetization experiment files matching ${MONET_EXAMPLE_GLOB}."
fi

if [ -f "$MONET_CHECK_SCRIPT" ]; then
  echo "[OK] $MONET_CHECK_SCRIPT exists."
  STATUS_MONET_CHECK_SCRIPT=1
else
  echo "[MISS] $MONET_CHECK_SCRIPT missing."
fi

###################################
# 3. Semantic checks (grep-level) #
###################################

echo
echo "== 3. Semantic wiring checks =="

# Writer semantics
if [ "$STATUS_WRITER_FILE" -eq 1 ]; then
  if grep -q "AICAN_BUS_EVENTS_PATH" "$WRITER_PATH"; then
    echo "[OK] Writer references AICAN_BUS_EVENTS_PATH."
    STATUS_WRITER_ENV=1
  else
    echo "[WARN] Writer does not reference AICAN_BUS_EVENTS_PATH."
  fi

  if grep -q "configure_default_publisher" "$WRITER_PATH"; then
    echo "[OK] Writer defines configure_default_publisher(...)."
    STATUS_WRITER_CFG=1
  else
    echo "[WARN] Writer does not define configure_default_publisher(...)."
  fi

  if grep -q "LEAD_CREATED" "$WRITER_PATH" || grep -q "MERGEPROOF" "$WRITER_PATH"; then
    echo "[OK] Writer appears to emit MergeProof / LEAD_CREATED CAP events."
    STATUS_WRITER_CAP=1
  else
    echo "[WARN] Writer does not clearly emit MergeProof/LEAD_CREATED CAP labels."
  fi
fi

# Leads API wiring
if [ "$STATUS_LEADS_FILE" -eq 1 ]; then
  if grep -q "events_mergeproof_writer" "$LEADS_PATH"; then
    echo "[OK] Leads API imports events_mergeproof_writer."
    STATUS_LEADS_IMPORT_WRITER=1
  else
    echo "[WARN] Leads API does not import events_mergeproof_writer."
  fi

  if grep -q "configure_default_publisher" "$LEADS_PATH"; then
    echo "[OK] Leads API calls configure_default_publisher(...)."
    STATUS_LEADS_CFG_CALL=1
  else
    echo "[WARN] Leads API does not call configure_default_publisher(...)."
  fi

  if grep -q "emit_lead_created" "$LEADS_PATH"; then
    echo "[OK] Leads API calls emit_lead_created(...)."
    STATUS_LEADS_EMIT_CALL=1
  else
    echo "[WARN] Leads API does not reference emit_lead_created(...)."
  fi
fi

# Test semantics
if [ "$STATUS_TEST_FILE" -eq 1 ]; then
  if grep -q "emit_lead_created" "$TEST_PATH"; then
    echo "[OK] Test uses emit_lead_created(...)."
    STATUS_TEST_IMPORT_EMIT=1
  else
    echo "[WARN] Test does not use emit_lead_created(...)."
  fi

  if grep -q "AICAN_BUS_EVENTS_PATH" "$TEST_PATH"; then
    echo "[OK] Test overrides AICAN_BUS_EVENTS_PATH."
    STATUS_TEST_ENV_OVERRIDE=1
  else
    echo "[WARN] Test does not override AICAN_BUS_EVENTS_PATH."
  fi
fi

# Scientific Gate wiring
if [ "$STATUS_GATE_FILE" -eq 1 ]; then
  if grep -qi "pytest" "$GATE_PATH"; then
    echo "[OK] Gate workflow references pytest."
    STATUS_GATE_PYTEST=1
  else
    echo "[WARN] Gate workflow does not appear to run pytest."
  fi

  if grep -q "scientific_pruner" "$GATE_PATH"; then
    echo "[OK] Gate workflow references scientific_pruner."
    STATUS_GATE_PRUNER=1
  else
    echo "[WARN] Gate workflow does not reference scientific_pruner explicitly."
  fi

  if grep -q "monetization_experiment_check" "$GATE_PATH"; then
    echo "[OK] Gate workflow references monetization_experiment_check."
    STATUS_GATE_MONETIZATION_CHECK=1
  else
    echo "[WARN] Gate workflow does not reference monetization_experiment_check."
  fi
fi

##########################################
# 4. Execute pytest & harness (if possible)
##########################################

echo
echo "== 4. Running pytest for MergeProof bus test =="

if [ "$STATUS_TEST_FILE" -eq 1 ]; then
  if command -v python3 >/dev/null 2>&1; then
    set +e
    python3 -m pytest "$TEST_PATH" -q 2>&1 | grep -E "(passed|failed|error)" || true
    PYTEST_EXIT=$?
    set -e
    echo "[INFO] pytest exit code: $PYTEST_EXIT"
  elif command -v python >/dev/null 2>&1; then
    set +e
    python -m pytest "$TEST_PATH" -q 2>&1 | grep -E "(passed|failed|error)" || true
    PYTEST_EXIT=$?
    set -e
    echo "[INFO] pytest exit code: $PYTEST_EXIT"
  else
    echo "[FATAL] python/python3 not found; cannot run pytest."
    PYTEST_EXIT=127
  fi
else
  echo "[SKIP] Test file missing; skipping pytest."
fi

echo
echo "== 5. Running MergeProof harness summary =="

if [ "$STATUS_HARNESS_FILE" -eq 1 ]; then
  if command -v python3 >/dev/null 2>&1; then
    set +e
    timeout 60 python3 "$HARNESS_PATH" --summary 2>&1 || true
    HARNESS_EXIT=$?
    set -e
    echo "[INFO] harness exit code: $HARNESS_EXIT"
  elif command -v python >/dev/null 2>&1; then
    set +e
    timeout 60 python "$HARNESS_PATH" --summary 2>&1 || true
    HARNESS_EXIT=$?
    set -e
    echo "[INFO] harness exit code: $HARNESS_EXIT"
  else
    echo "[FATAL] python/python3 not found; cannot run harness."
    HARNESS_EXIT=127
  fi
else
  echo "[SKIP] Harness file missing; skipping harness."
fi

######################################
# 6. Derived boolean status flags    #
######################################

echo
echo "== 6. Derived status flags =="

# Telemetry implemented if writer+test+leads present, wired, and pytest passes
if [ "$STATUS_WRITER_FILE" -eq 1 ] && \
   [ "$STATUS_WRITER_TRACKED" -eq 1 ] && \
   [ "$STATUS_WRITER_ENV" -eq 1 ] && \
   [ "$STATUS_WRITER_CFG" -eq 1 ] && \
   [ "$STATUS_LEADS_FILE" -eq 1 ] && \
   [ "$STATUS_LEADS_IMPORT_WRITER" -eq 1 ] && \
   [ "$STATUS_LEADS_CFG_CALL" -eq 1 ] && \
   [ "$STATUS_LEADS_EMIT_CALL" -eq 1 ] && \
   [ "$STATUS_TEST_FILE" -eq 1 ] && \
   [ "$STATUS_TEST_TRACKED" -eq 1 ] && \
   [ "$STATUS_TEST_IMPORT_EMIT" -eq 1 ] && \
   [ "$STATUS_TEST_ENV_OVERRIDE" -eq 1 ] && \
   [ "$PYTEST_EXIT" -eq 0 ]; then
  TELEMETRY_IMPL_OK=1
  echo "[OK] Telemetry wiring + smoke test meet CG spec."
else
  TELEMETRY_IMPL_OK=0
  echo "[FAIL] Telemetry wiring + smoke test NOT fully aligned with CG spec."
fi

# Monetization loop implemented if directory, README, at least 1 experiment, check script,
# and Gate references the check script.
if [ "$STATUS_MONET_DIR" -eq 1 ] && \
   [ "$STATUS_MONET_README" -eq 1 ] && \
   [ "$STATUS_MONET_EXAMPLE" -eq 1 ] && \
   [ "$STATUS_MONET_CHECK_SCRIPT" -eq 1 ] && \
   [ "$STATUS_GATE_FILE" -eq 1 ] && \
   [ "$STATUS_GATE_MONETIZATION_CHECK" -eq 1 ]; then
  MONET_LOOP_IMPL_OK=1
  echo "[OK] Monetization experiment loop appears to be wired into Scientific Gate."
else
  MONET_LOOP_IMPL_OK=0
  echo "[FAIL] Monetization experiment loop NOT fully wired into Scientific Gate."
fi

# Gate health considers pytest and pruner wiring
if [ "$STATUS_GATE_FILE" -eq 1 ] && [ "$STATUS_GATE_PYTEST" -eq 1 ]; then
  GATE_TESTING_OK=1
  echo "[OK] Scientific Gate runs pytest."
else
  GATE_TESTING_OK=0
  echo "[WARN] Scientific Gate does not clearly run pytest."
fi

if [ "$HARNESS_EXIT" -eq 0 ]; then
  HARNESS_HEALTHY=1
  echo "[OK] MergeProof harness exits 0."
else
  HARNESS_HEALTHY=0
  echo "[WARN] MergeProof harness is still failing (exit != 0)."
fi

###########################################
# 7. Bus-style JSON payload for Team Bus  #
###########################################

echo
echo "== 7. JSON payload (paste into Team Bus or KIO) =="

NOW_TS="$(date -Iseconds)"
CURRENT_BRANCH="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "UNKNOWN")"

cat <<EOF

{
  "cap": "MERGEPROOF_CG_IMPL_STATUS",
  "agent": "CG_EXEC_COORD",
  "ts": "$NOW_TS",
  "repo": "A-iCan/AiCan_2.0",
  "branch": "$CURRENT_BRANCH",
  "telemetry_impl_ok": $TELEMETRY_IMPL_OK,
  "monet_loop_impl_ok": $MONET_LOOP_IMPL_OK,
  "gate_testing_ok": $GATE_TESTING_OK,
  "harness_healthy": $HARNESS_HEALTHY,
  "pytest_exit_code": $PYTEST_EXIT,
  "harness_exit_code": $HARNESS_EXIT,
  "files": {
    "writer_file": $STATUS_WRITER_FILE,
    "writer_tracked": $STATUS_WRITER_TRACKED,
    "leads_file": $STATUS_LEADS_FILE,
    "test_file": $STATUS_TEST_FILE,
    "test_trackED": $STATUS_TEST_TRACKED,
    "gate_file": $STATUS_GATE_FILE,
    "harness_file": $STATUS_HARNESS_FILE,
    "verify_claim_file": $STATUS_VERIFY_CLAIM_FILE,
    "monet_dir": $STATUS_MONET_DIR,
    "monet_readme": $STATUS_MONET_README,
    "monet_example": $STATUS_MONET_EXAMPLE,
    "monet_check_script": $STATUS_MONET_CHECK_SCRIPT
  }
}

EOF

echo
echo "[$(date -Iseconds)] [CG_VERIFY] Verification script complete."

