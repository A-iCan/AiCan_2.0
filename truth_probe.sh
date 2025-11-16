#!/usr/bin/env bash
set -euo pipefail

echo ">>> [Truth Probe] Starting reality check for AiCan repo..."

ROOT_DIR="$(pwd)"
TIMESTAMP="$(date -Iseconds)"
OUT_DIR="${ROOT_DIR}/.truth"
OUT_FILE="${OUT_DIR}/truth_snapshot_${TIMESTAMP}.json"

mkdir -p "${OUT_DIR}"

# Helper to run a command and capture status + output
run_check() {
  local name="$1"
  shift
  local cmd=("$@")

  echo ">>> [Check] ${name}: ${cmd[*]}"

  local stdout_file stderr_file
  stdout_file="$(mktemp)"
  stderr_file="$(mktemp)"

  if "${cmd[@]}" >"${stdout_file}" 2>"${stderr_file}"; then
    local status="PASS"
    local exit_code=0
  else
    local status="FAIL"
    local exit_code=$?
  fi

  local stdout
  local stderr
  stdout="$(cat "${stdout_file}")"
  stderr="$(cat "${stderr_file}")"
  rm -f "${stdout_file}" "${stderr_file}"

  # Append to the JSONL-style state file (we'll aggregate at the end)
  cat <<EOF >> "${OUT_DIR}/raw_checks.log"
{
  "timestamp": "${TIMESTAMP}",
  "name": "${name}",
  "command": $(printf '%q ' "${cmd[@]}" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read().strip()))'),
  "status": "${status}",
  "exit_code": ${exit_code},
  "stdout": $(python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))' <<< "${stdout}"),
  "stderr": $(python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))' <<< "${stderr}")
}
EOF

  echo "    -> ${status} (exit=${exit_code})"
}

# ============================
# 1) Domain Models Reality Check
# ============================
run_check "import_aican_domain_models" \
  python3 -c "from aican.domain.models import LeadRecord, OpportunityRecord; print('ok')"

run_check "ls_aican_domain_dir" \
  ls -la aican/domain/

run_check "search_for_domain_files" \
  bash -lc "find aican -maxdepth 4 -type f -name '*domain*'"

# ============================
# 2) OfferSlotEngine Reality Check
# ============================
run_check "import_offerslotengine" \
  python3 -c "from aican.monetization.offer_slots import OfferSlotEngine; print(OfferSlotEngine)"

run_check "list_monetization_dir" \
  ls -la aican/monetization/

# Try a broad pytest on monetization; it's okay if this fails,
# we just want the data captured.
run_check "pytest_monetization_module" \
  python3 -m pytest aican/monetization -q

# ============================
# 3) Test Suite Health (Collect-Only)
# ============================
run_check "pytest_collect_only" \
  python3 -m pytest tests/ --collect-only

# ============================
# 4) Aggregate Result into a Single JSON Snapshot
# ============================
python3 - << 'PYTHON_EOF' "${OUT_DIR}" "${OUT_FILE}" "${TIMESTAMP}"
import json, sys, os

out_dir, out_file, ts = sys.argv[1:]
log_path = os.path.join(out_dir, "raw_checks.log")

checks = []
if os.path.exists(log_path):
    with open(log_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                checks.append(json.loads(line))
            except json.JSONDecodeError:
                # Skip malformed lines
                pass

summary = {
    "timestamp": ts,
    "overall_status": "UNKNOWN",
    "checks": checks,
}

# Determine overall status: PASS only if all PASS,
# FAIL if any FAIL, UNKNOWN if none
if checks:
    if any(c.get("status") == "FAIL" for c in checks):
        summary["overall_status"] = "FAIL"
    elif all(c.get("status") == "PASS" for c in checks):
        summary["overall_status"] = "PASS"
    else:
        summary["overall_status"] = "MIXED"

with open(out_file, "w") as f:
    json.dump(summary, f, indent=2)

print(f">>> [Truth Probe] Summary written to: {out_file}")
print(f">>> [Truth Probe] Overall status: {summary['overall_status']}")
PYTHON_EOF

echo ">>> [Truth Probe] Done."
