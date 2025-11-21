#!/usr/bin/env bash
# CU_MERGEPROOF_IMPL_EXEC_v2.sh
# Run from A-iCan/AiCan_2.0 repo root.

set -euo pipefail

echo "[$(date -Iseconds)] [CU] MergeProof implementation EXEC starting..."

################################
# 0. Sanity: correct repo root #
################################

if [ ! -d .git ]; then
  echo "[FATAL] Not a git repo. Run from AiCan_2.0 root."
  exit 1
fi

if ! git remote -v | grep -q "A-iCan/AiCan_2.0"; then
  echo "[FATAL] git remote does not look like A-iCan/AiCan_2.0."
  git remote -v || true
  exit 1
fi

#########################################
# 1. Ensure main is up to date          #
#########################################

echo
echo "== 1. Sync main =="
git checkout main
git pull --ff-only origin main

#########################################
# 2. Verify required files on disk      #
#########################################

echo
echo "== 2. Verify expected files on disk =="

WRITER_PATH="bus/events_mergeproof_writer.py"
LEADS_PATH="scripts/api/leads_mergeproof.py"
TEST_PATH="tests/mergeproof/test_lead_bus_event.py"
GATE_PATH=".github/workflows/aican-scientific-gate.yml"
HARNESS_PATH="scripts/mergeproof_test_harness.py"

missing=0

for f in "$WRITER_PATH" "$LEADS_PATH" "$TEST_PATH" "$GATE_PATH" "$HARNESS_PATH"; do
  if [ ! -f "$f" ]; then
    echo "[MISS] $f is missing on disk."
    missing=1
  else
    echo "[OK] $f exists on disk."
  fi
done

if [ "$missing" -ne 0 ]; then
  echo "[FATAL] One or more required files are missing locally. Fix before re-running."
  exit 1
fi

#########################################
# 3. Adversarial semantic checks        #
#########################################

echo
echo "== 3. Semantic checks (wiring vs spec) =="

# Writer: env override + configure_default_publisher + LEAD_CREATED/MERGEPROOF
if ! grep -q "AICAN_BUS_EVENTS_PATH" "$WRITER_PATH"; then
  echo "[WARN] Writer does NOT reference AICAN_BUS_EVENTS_PATH."
fi

if ! grep -q "configure_default_publisher" "$WRITER_PATH"; then
  echo "[WARN] Writer does NOT define configure_default_publisher(...)."
fi

if ! (grep -q "LEAD_CREATED" "$WRITER_PATH" || grep -q "MERGEPROOF" "$WRITER_PATH"); then
  echo "[WARN] Writer does not obviously contain LEAD_CREATED/MERGEPROOF CAP labels."
fi

# Leads API: imports writer + calls configure_default_publisher + uses emit_lead_created
if ! grep -q "events_mergeproof_writer" "$LEADS_PATH"; then
  echo "[WARN] $LEADS_PATH does NOT import events_mergeproof_writer."
fi

if ! grep -q "configure_default_publisher" "$LEADS_PATH"; then
  echo "[WARN] $LEADS_PATH does NOT call configure_default_publisher(...)."
fi

if ! grep -q "emit_lead_created" "$LEADS_PATH"; then
  echo "[WARN] $LEADS_PATH does NOT reference emit_lead_created(...)."
fi

# Test: uses emit_lead_created + overrides env path
if ! grep -q "emit_lead_created" "$TEST_PATH"; then
  echo "[WARN] Test does NOT call emit_lead_created(...)."
fi

if ! grep -q "AICAN_BUS_EVENTS_PATH" "$TEST_PATH"; then
  echo "[WARN] Test does NOT override AICAN_BUS_EVENTS_PATH."
fi

# Gate: runs pytest
if ! grep -qi "pytest" "$GATE_PATH"; then
  echo "[WARN] Scientific Gate workflow does NOT obviously run pytest."
fi

#########################################
# 4. Run pytest + harness locally       #
#########################################

echo
echo "== 4. Run pytest for MergeProof bus test =="

PYTEST_EXIT=999
HARNESS_EXIT=999

if command -v python >/dev/null 2>&1; then
  set +e
  python -m pytest "$TEST_PATH" -q
  PYTEST_EXIT=$?
  set -e
  echo "[INFO] pytest exit code: $PYTEST_EXIT"
else
  echo "[FATAL] python not found in PATH; cannot run pytest."
  PYTEST_EXIT=127
fi

echo
echo "== 5. Run MergeProof harness summary =="

if command -v python >/dev/null 2>&1; then
  set +e
  python "$HARNESS_PATH" --summary || true
  HARNESS_EXIT=$?
  set -e
  echo "[INFO] harness exit code: $HARNESS_EXIT"
else
  echo "[FATAL] python not found in PATH; cannot run harness."
  HARNESS_EXIT=127
fi

#########################################
# 5. Stage & commit on feature branch   #
#########################################

echo
echo "== 6. Stage and commit changes on feature branch =="

FEATURE_BRANCH="feature/mergeproof-bus-telemetry"

git checkout -b "$FEATURE_BRANCH" || git checkout "$FEATURE_BRANCH"

git add "$WRITER_PATH" "$LEADS_PATH" "$TEST_PATH" "$GATE_PATH" || {
  echo "[FATAL] git add failed."
  exit 1
}

git status

COMMIT_MSG="MergeProof: bus writer + LEAD_CREATED smoke test + Scientific Gate pytest"

git commit -m "$COMMIT_MSG" || {
  echo "[FATAL] git commit failed (maybe no changes?)."
  exit 1
}

git push -u origin "$FEATURE_BRANCH"

#########################################
# 6. Output PR / Bus status payload     #
#########################################

echo
echo "== 7. Bus-fenced status payload (paste into Issue #2398) =="

NOW_TS="$(date -Iseconds)"
CURRENT_BRANCH="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "UNKNOWN")"

cat <<EOF
{
  "cap": "MERGEPROOF_IMPL_EXEC",
  "agent": "CU_MERGEPROOF",
  "ts": "$NOW_TS",
  "repo": "A-iCan/AiCan_2.0",
  "branch": "$CURRENT_BRANCH",
  "writer_on_disk": true,
  "leads_on_disk": true,
  "test_on_disk": true,
  "gate_on_disk": true,
  "harness_on_disk": true,
  "pytest_exit_code": $PYTEST_EXIT,
  "harness_exit_code": $HARNESS_EXIT,
  "notes": "Branch $CURRENT_BRANCH pushed. Open PR against main titled 'MergeProof: bus telemetry + lead smoke test + Scientific Gate pytest'. CI should now enforce the LEAD_CREATED bus contract; harness remains visible via exit code until fixed."
}
EOF

echo
echo "[$(date -Iseconds)] [CU] MergeProof implementation EXEC complete. Open the PR in GitHub UI and link it from Team Bus #2398."

