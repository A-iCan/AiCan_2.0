#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

TS="$(date -Iseconds)"
SNAPSHOT_DIR=".truth"
SNAPSHOT_FILE="${SNAPSHOT_DIR}/truth_snapshot_${TS}.json"
mkdir -p "${SNAPSHOT_DIR}"

echo "=== AiCan Truth Gate v1 ==="
echo "Timestamp: ${TS}"
echo "Snapshot:  ${SNAPSHOT_FILE}"

# Clear caches to avoid stale imports
find aican -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
find aican -type f -name '*.pyc' -delete 2>/dev/null || true

# Ensure truth_probe.py is executable
if [ -f "tools/truth_probe.py" ] && [ ! -x "tools/truth_probe.py" ]; then
	chmod +x tools/truth_probe.py
fi

if [ ! -f "tools/truth_probe.py" ]; then
	echo "ERROR: tools/truth_probe.py missing. Truth gate cannot run."
	exit 1
fi

# Run truth probe -> JSON snapshot
python3 tools/truth_probe.py > "${SNAPSHOT_FILE}"

# Basic pytest collection check (no full test run)
if command -v pytest >/dev/null 2>&1; then
	echo "--- pytest collection health ---"
	if pytest tests/ --collect-only >/dev/null 2>&1; then
		echo "pytest_collect_status: PASS"
	else
		echo "pytest_collect_status: FAIL"
	fi
else
	echo "pytest not installed or not on PATH"
fi

echo "TRUTH_SNAPSHOT_FILE=${SNAPSHOT_FILE}"


