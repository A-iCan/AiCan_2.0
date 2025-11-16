#!/usr/bin/env bash
#
# Truth Probe v2.0 - Enhanced with Anti-Hallucination Guardrails
#
# This script implements systematic verification with environment fingerprinting,
# multi-context testing, and temporal tracking to prevent false claims about
# system state.
#
# Usage: ./truth_probe_v2.sh [--clean-cache] [--verbose]
#

set -euo pipefail

# Configuration
ROOT_DIR="$(pwd)"
TIMESTAMP="$(date -Iseconds)"
OUT_DIR="${ROOT_DIR}/.truth"
OUT_FILE="${OUT_DIR}/truth_snapshot_${TIMESTAMP}.json"
VERBOSE=false
CLEAN_CACHE=false

# Parse arguments
for arg in "$@"; do
  case $arg in
    --clean-cache)
      CLEAN_CACHE=true
      ;;
    --verbose)
      VERBOSE=true
      ;;
    --help)
      echo "Usage: $0 [--clean-cache] [--verbose]"
      echo ""
      echo "Options:"
      echo "  --clean-cache  Clear Python __pycache__ before testing"
      echo "  --verbose      Show detailed output"
      echo "  --help         Show this message"
      exit 0
      ;;
  esac
done

mkdir -p "${OUT_DIR}"

log() {
  if [ "$VERBOSE" = true ]; then
    echo "$@"
  fi
}

echo ">>> [Truth Probe v2.0] Starting comprehensive verification..."
echo ">>> Timestamp: ${TIMESTAMP}"

# ============================================================================
# PHASE 0: Environment Fingerprinting
# ============================================================================

echo ""
echo "=== PHASE 0: Environment Fingerprinting ==="

# Capture comprehensive environment state
ENV_FILE="${OUT_DIR}/environment_${TIMESTAMP}.json"

python3 - << 'PYTHON_ENV_FINGERPRINT' > "${ENV_FILE}"
import json
import sys
import os
import platform
import subprocess
from datetime import datetime, timezone

env_data = {
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "git": {
        "branch": subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True, text=True
        ).stdout.strip(),
        "commit_sha": subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True
        ).stdout.strip(),
        "commit_short": subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True
        ).stdout.strip(),
        "status": subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True, text=True
        ).stdout.strip(),
        "remote_url": subprocess.run(
            ["git", "remote", "get-url", "origin"],
            capture_output=True, text=True
        ).stdout.strip() if subprocess.run(
            ["git", "remote"], capture_output=True
        ).returncode == 0 else None,
    },
    "python": {
        "version": sys.version,
        "version_info": {
            "major": sys.version_info.major,
            "minor": sys.version_info.minor,
            "micro": sys.version_info.micro,
        },
        "executable": sys.executable,
        "path": sys.path,
        "prefix": sys.prefix,
    },
    "system": {
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python_implementation": platform.python_implementation(),
    },
    "environment": {
        "cwd": os.getcwd(),
        "user": os.environ.get("USER", "unknown"),
        "home": os.environ.get("HOME", "unknown"),
        "pythonpath": os.environ.get("PYTHONPATH", None),
        "virtual_env": os.environ.get("VIRTUAL_ENV", None),
    },
}

print(json.dumps(env_data, indent=2))
PYTHON_ENV_FINGERPRINT

echo "✅ Environment fingerprint saved to: ${ENV_FILE}"

# Extract key info for display
GIT_BRANCH=$(git branch --show-current)
GIT_COMMIT=$(git rev-parse --short HEAD)
GIT_STATUS=$(git status --porcelain | wc -l)

echo "   Branch: ${GIT_BRANCH}"
echo "   Commit: ${GIT_COMMIT}"
echo "   Uncommitted changes: ${GIT_STATUS} files"

# ============================================================================
# PHASE 1: Cache Cleaning (Optional)
# ============================================================================

if [ "$CLEAN_CACHE" = true ]; then
  echo ""
  echo "=== PHASE 1: Cleaning Python Cache ==="

  # Count cache dirs before cleaning
  CACHE_COUNT_BEFORE=$(find aican -type d -name '__pycache__' 2>/dev/null | wc -l)
  PYC_COUNT_BEFORE=$(find aican -type f -name '*.pyc' 2>/dev/null | wc -l)

  echo "   Found ${CACHE_COUNT_BEFORE} __pycache__ directories"
  echo "   Found ${PYC_COUNT_BEFORE} .pyc files"

  # Clean cache
  find aican -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
  find aican -type f -name '*.pyc' -delete 2>/dev/null || true

  echo "✅ Cache cleaned"
else
  echo ""
  echo "=== PHASE 1: Cache Cleaning (SKIPPED) ==="
  echo "   Use --clean-cache to enable"
fi

# ============================================================================
# PHASE 2: Verification Checks
# ============================================================================

echo ""
echo "=== PHASE 2: Running Verification Checks ==="

# Initialize raw checks log
RAW_LOG="${OUT_DIR}/raw_checks_${TIMESTAMP}.jsonl"
> "${RAW_LOG}"  # Truncate file

# Helper function to run a check and capture results
run_check() {
  local check_name="$1"
  local check_type="$2"  # import, functional, file_check, test
  shift 2
  local cmd=("$@")

  log ">>> [Check: ${check_name}] Running: ${cmd[*]}"

  local stdout_file stderr_file
  stdout_file="$(mktemp)"
  stderr_file="$(mktemp)"

  local exit_code=0
  if "${cmd[@]}" >"${stdout_file}" 2>"${stderr_file}"; then
    local status="PASS"
    exit_code=0
  else
    local status="FAIL"
    exit_code=$?
  fi

  local stdout stderr
  stdout="$(cat "${stdout_file}")"
  stderr="$(cat "${stderr_file}")"
  rm -f "${stdout_file}" "${stderr_file}"

  # Build JSON record
  python3 - << PYTHON_LOG_ENTRY "$check_name" "$check_type" "$status" "$exit_code" "$stdout" "$stderr" "${cmd[*]}"
import json
import sys

check_name = sys.argv[1]
check_type = sys.argv[2]
status = sys.argv[3]
exit_code = int(sys.argv[4])
stdout = sys.argv[5]
stderr = sys.argv[6]
command = sys.argv[7]

record = {
    "timestamp": "${TIMESTAMP}",
    "check_name": check_name,
    "check_type": check_type,
    "command": command,
    "status": status,
    "exit_code": exit_code,
    "stdout": stdout,
    "stderr": stderr,
}

with open("${RAW_LOG}", "a") as f:
    f.write(json.dumps(record) + "\n")

# Also print summary
icon = "✅" if status == "PASS" else "❌"
print(f"{icon} {check_name}: {status}")
PYTHON_LOG_ENTRY

}

# ============================================================================
# CHECK CATEGORY 1: Domain Models
# ============================================================================

echo ""
echo "--- Domain Models Verification ---"

# Check 1a: Import test
run_check "domain_models_import" "import" \
  python3 -c "from aican.domain.models import LeadRecord, OpportunityRecord; print('import_ok')"

# Check 1b: Directory structure
run_check "domain_dir_exists" "file_check" \
  ls -la aican/domain/

# Check 1c: File size verification (ensures files aren't empty)
run_check "domain_models_file_size" "file_check" \
  bash -c "[ -f aican/domain/models.py ] && [ \$(wc -l < aican/domain/models.py) -gt 100 ]"

# Check 1d: Functional test - Lead creation
run_check "domain_lead_functional" "functional" \
  python3 -c "
from aican.domain.models import new_lead
lead = new_lead(email='truthprobe@test.com', name='Truth Probe', source='verification')
assert lead.email == 'truthprobe@test.com', 'Email mismatch'
assert lead.id is not None, 'No ID generated'
assert 'truthprobe@test.com' in str(lead), 'String repr broken'
print(f'lead_created:{lead.id}')
"

# Check 1e: Functional test - Opportunity creation
run_check "domain_opportunity_functional" "functional" \
  python3 -c "
from aican.domain.models import new_lead, new_opportunity
lead = new_lead(email='test@probe.com')
opp = new_opportunity(lead_id=lead.id, stage='qualified', estimated_value_usd=99.99)
assert opp.lead_id == lead.id, 'Lead ID mismatch'
assert opp.stage == 'qualified', 'Stage mismatch'
print(f'opportunity_created:{opp.id}')
"

# Check 1f: Functional test - Immutability
run_check "domain_immutability" "functional" \
  python3 -c "
from aican.domain.models import new_lead
lead = new_lead(email='test@immutable.com', tags=['tag1'])
lead2 = lead.with_tag('tag2')
assert lead.tags == ('tag1',), 'Original mutated!'
assert lead2.tags == ('tag1', 'tag2'), 'Update failed'
print('immutability_verified')
"

# Check 1g: Functional test - Serialization
run_check "domain_serialization" "functional" \
  python3 -c "
from aican.domain.models import new_lead, LeadRecord
lead = new_lead(email='test@serialize.com', name='Serialization Test')
lead_dict = lead.to_dict()
lead_restored = LeadRecord.from_dict(lead_dict)
assert lead_restored.email == lead.email, 'Serialization broken'
assert lead_restored.name == lead.name, 'Name lost in serialization'
print('serialization_roundtrip_ok')
"

# Check 1h: Multi-context test - Import from different directory
run_check "domain_import_from_tmp" "import" \
  bash -c "cd /tmp && python3 -c \"import sys; sys.path.insert(0, '${ROOT_DIR}'); from aican.domain.models import LeadRecord; print('cross_directory_import_ok')\""

# ============================================================================
# CHECK CATEGORY 2: OfferSlotEngine
# ============================================================================

echo ""
echo "--- OfferSlotEngine Verification ---"

# Check 2a: Import test
run_check "offerslot_import" "import" \
  python3 -c "from aican.monetization.offer_slots import OfferSlotEngine; print('import_ok')"

# Check 2b: Instantiation test
run_check "offerslot_instantiation" "functional" \
  python3 -c "
from aican.monetization.offer_slots import OfferSlotEngine
engine = OfferSlotEngine()
assert engine is not None, 'Engine is None'
assert hasattr(engine, 'get_offer'), 'Missing get_offer method'
print(f'engine_instantiated:{type(engine).__name__}')
"

# Check 2c: Method availability
run_check "offerslot_methods" "functional" \
  python3 -c "
from aican.monetization.offer_slots import OfferSlotEngine
engine = OfferSlotEngine()
required_methods = ['get_offer', 'track_impression', 'track_click', 'track_conversion']
for method in required_methods:
    assert hasattr(engine, method), f'Missing method: {method}'
print(f'methods_verified:{len(required_methods)}')
"

# Check 2d: Directory structure
run_check "monetization_dir_exists" "file_check" \
  ls -la aican/monetization/

# ============================================================================
# CHECK CATEGORY 3: Test Suite Health
# ============================================================================

echo ""
echo "--- Test Suite Verification ---"

# Check 3a: pytest availability
run_check "pytest_available" "test" \
  bash -c "which pytest && pytest --version"

# Check 3b: Test file existence
run_check "test_files_exist" "file_check" \
  bash -c "ls tests/test_domain_models.py tests/test_monetization_*.py"

# Check 3c: Test collection (may fail due to dependencies)
run_check "pytest_collect" "test" \
  pytest tests/ --collect-only -q

# Check 3d: Domain model tests specifically (with conftest bypass attempt)
run_check "domain_tests_direct" "test" \
  python3 -m pytest tests/test_domain_models.py --collect-only -q --no-cov 2>&1 || true

# ============================================================================
# PHASE 3: Aggregate Results
# ============================================================================

echo ""
echo "=== PHASE 3: Aggregating Results ==="

python3 - << 'PYTHON_AGGREGATE' "${RAW_LOG}" "${OUT_FILE}" "${ENV_FILE}"
import json
import sys
from pathlib import Path

raw_log_path = sys.argv[1]
out_file_path = sys.argv[2]
env_file_path = sys.argv[3]

# Load environment data
with open(env_file_path) as f:
    env_data = json.load(f)

# Load all check results
checks = []
with open(raw_log_path) as f:
    for line in f:
        line = line.strip()
        if line:
            checks.append(json.loads(line))

# Categorize results
pass_count = sum(1 for c in checks if c["status"] == "PASS")
fail_count = sum(1 for c in checks if c["status"] == "FAIL")
total_count = len(checks)

# Determine overall status
if fail_count == 0 and pass_count > 0:
    overall_status = "PASS"
elif pass_count == 0:
    overall_status = "FAIL"
else:
    overall_status = "MIXED"

# Group checks by category
categories = {}
for check in checks:
    check_type = check["check_type"]
    if check_type not in categories:
        categories[check_type] = {"pass": 0, "fail": 0, "checks": []}

    categories[check_type]["checks"].append(check)
    if check["status"] == "PASS":
        categories[check_type]["pass"] += 1
    else:
        categories[check_type]["fail"] += 1

# Build summary
summary = {
    "version": "2.0",
    "timestamp": env_data["timestamp"],
    "environment": env_data,
    "overall_status": overall_status,
    "statistics": {
        "total_checks": total_count,
        "passed": pass_count,
        "failed": fail_count,
        "pass_rate": round(pass_count / total_count * 100, 1) if total_count > 0 else 0,
    },
    "categories": {
        cat: {
            "pass": data["pass"],
            "fail": data["fail"],
            "pass_rate": round(data["pass"] / (data["pass"] + data["fail"]) * 100, 1)
                if (data["pass"] + data["fail"]) > 0 else 0,
        }
        for cat, data in categories.items()
    },
    "checks": checks,
}

# Write to output file
with open(out_file_path, "w") as f:
    json.dump(summary, f, indent=2)

# Print summary
print(f"✅ Truth snapshot saved to: {out_file_path}")
print(f"")
print(f"Overall Status: {overall_status}")
print(f"Total Checks: {total_count}")
print(f"Passed: {pass_count} ({summary['statistics']['pass_rate']}%)")
print(f"Failed: {fail_count}")
print(f"")
print("Category Breakdown:")
for cat, stats in summary["categories"].items():
    icon = "✅" if stats["fail"] == 0 else "⚠️" if stats["pass"] > 0 else "❌"
    print(f"  {icon} {cat}: {stats['pass']}/{stats['pass'] + stats['fail']} ({stats['pass_rate']}%)")
PYTHON_AGGREGATE

echo ""
echo "=== PHASE 4: Truth Analysis ==="

# Generate human-readable assessment
python3 - << 'PYTHON_ASSESS' "${OUT_FILE}"
import json
import sys

with open(sys.argv[1]) as f:
    snapshot = json.load(f)

print("TRUTH ASSESSMENT SUMMARY")
print("=" * 60)
print(f"Timestamp: {snapshot['timestamp']}")
print(f"Git Branch: {snapshot['environment']['git']['branch']}")
print(f"Git Commit: {snapshot['environment']['git']['commit_short']}")
print(f"Working Dir: {snapshot['environment']['environment']['cwd']}")
print("")

# Domain Models Assessment
domain_checks = [c for c in snapshot['checks'] if 'domain' in c['check_name']]
domain_pass = sum(1 for c in domain_checks if c['status'] == 'PASS')
domain_total = len(domain_checks)

print(f"DOMAIN MODELS: ", end="")
if domain_pass == domain_total:
    print(f"✅ FULLY FUNCTIONAL ({domain_pass}/{domain_total} checks passed)")
    print(f"  - Import: Working")
    print(f"  - Functional tests: All passed")
    print(f"  - Serialization: Working")
    print(f"  - Immutability: Verified")
elif domain_pass > 0:
    print(f"⚠️  PARTIALLY FUNCTIONAL ({domain_pass}/{domain_total} checks passed)")
    failed = [c['check_name'] for c in domain_checks if c['status'] == 'FAIL']
    print(f"  - Failed checks: {', '.join(failed)}")
else:
    print(f"❌ NOT FUNCTIONAL (0/{domain_total} checks passed)")

print("")

# OfferSlotEngine Assessment
offer_checks = [c for c in snapshot['checks'] if 'offerslot' in c['check_name']]
offer_pass = sum(1 for c in offer_checks if c['status'] == 'PASS')
offer_total = len(offer_checks)

print(f"OFFERSLOTENGINE: ", end="")
if offer_pass == offer_total:
    print(f"✅ FULLY FUNCTIONAL ({offer_pass}/{offer_total} checks passed)")
elif offer_pass > 0:
    print(f"⚠️  PARTIALLY FUNCTIONAL ({offer_pass}/{offer_total} checks passed)")
else:
    print(f"❌ NOT FUNCTIONAL")

print("")

# Test Suite Assessment
test_checks = [c for c in snapshot['checks'] if c['check_type'] == 'test']
test_pass = sum(1 for c in test_checks if c['status'] == 'PASS')
test_total = len(test_checks)

print(f"TEST SUITE: ", end="")
if test_pass == test_total:
    print(f"✅ HEALTHY ({test_pass}/{test_total} checks passed)")
elif test_pass > 0:
    print(f"⚠️  PARTIALLY BLOCKED ({test_pass}/{test_total} checks passed)")
    # Check for dependency errors
    dep_errors = [c for c in test_checks if c['status'] == 'FAIL' and 'ModuleNotFoundError' in c['stderr']]
    if dep_errors:
        missing_modules = set()
        for check in dep_errors:
            if 'pydantic' in check['stderr']:
                missing_modules.add('pydantic')
            # Add other common dependencies
        if missing_modules:
            print(f"  - Missing dependencies: {', '.join(missing_modules)}")
else:
    print(f"❌ BLOCKED")

print("=" * 60)
PYTHON_ASSESS

echo ""
echo ">>> [Truth Probe v2.0] Complete!"
echo ">>> Results: ${OUT_FILE}"
echo ""
echo "Next steps:"
echo "  1. Review truth snapshot: cat ${OUT_FILE} | jq"
echo "  2. Compare with previous snapshot: diff .truth/truth_snapshot_<prev>.json ${OUT_FILE}"
echo "  3. If tests blocked by dependencies: pip install pydantic"
