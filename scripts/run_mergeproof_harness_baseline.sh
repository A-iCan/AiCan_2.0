#!/bin/bash
# Run MergeProof test harness and generate baseline artifacts
# Purpose: Create baseline data for Phase 2 case study validation

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$SCRIPT_DIR/.."
OUTPUT_DIR="$REPO_ROOT/DevAge/monetization/_generated"

echo "=========================================="
echo "MergeProof Test Harness - Baseline Capture"
echo "=========================================="
echo ""

# Create output directory if it doesn't exist
mkdir -p "$OUTPUT_DIR"

echo "✅ Step 1: Running pytest to collect metrics..."
python3 -m pytest "$REPO_ROOT/tests" \
  --ignore="$REPO_ROOT/tests/test_jules_integration.py" \
  --ignore="$REPO_ROOT/tests/test_monetization_workflow_functional.py" \
  --ignore="$REPO_ROOT/tests/test_notion_subpage_system.py" \
  --ignore="$REPO_ROOT/tests/test_regression_guardrails.py" \
  --ignore="$REPO_ROOT/tests/test_remote_dev_workflow.py" \
  --ignore="$REPO_ROOT/tests/test_sales_agent_functional.py" \
  --ignore="$REPO_ROOT/tests/test_solid_components.py" \
  --ignore="$REPO_ROOT/tests/test_solid_system.py" \
  --ignore="$REPO_ROOT/tests/test_tu_orchestrator_optimizations.py" \
  --ignore="$REPO_ROOT/tests/test_vietnamese_video.py" \
  --ignore="$REPO_ROOT/tests/test_workflow_focused.py" \
  --ignore="$REPO_ROOT/tests/test_workflow_integration.py" \
  --ignore="$REPO_ROOT/tests/test_workflow_system_comprehensive.py" \
  --ignore="$REPO_ROOT/tests/agents/test_read_orchestrator.py" \
  --ignore="$REPO_ROOT/tests/cli/test_cloud_detector.py" \
  --ignore="$REPO_ROOT/tests/cli/test_deploy.py" \
  --ignore="$REPO_ROOT/tests/functional/test_product_agent_h59.py" \
  --ignore="$REPO_ROOT/tests/integration/test_read_integration.py" \
  -v --tb=short 2>&1 | tee /tmp/pytest_output.txt

echo ""
echo "✅ Step 2: Running harness to generate JSON metrics..."

python3 << 'PYTHON_EOF'
import json
import subprocess
import re
from datetime import datetime
from pathlib import Path

# Parse pytest output
pytest_output = Path("/tmp/pytest_output.txt").read_text()

# Extract metrics
total_tests = len(re.findall(r"PASSED|FAILED|SKIPPED", pytest_output))
passed_tests = len(re.findall(r"PASSED", pytest_output))
failed_tests = len(re.findall(r"FAILED", pytest_output))
skipped_tests = len(re.findall(r"SKIPPED", pytest_output))

# Extract import errors
import_errors = len(re.findall(r"ModuleNotFoundError|ImportError", pytest_output))

# Generate baseline JSON
baseline_data = {
    "timestamp": datetime.utcnow().isoformat() + "Z",
    "test_metrics": {
        "total_tests": total_tests,
        "passed": passed_tests,
        "failed": failed_tests,
        "skipped": skipped_tests,
        "pass_rate": round(passed_tests / max(total_tests, 1) * 100, 2)
    },
    "quality_metrics": {
        "import_errors": import_errors,
        "error_free": import_errors == 0
    },
    "case_study": {
        "description": "AiCan_2.0 repository - baseline metrics",
        "context": "Used for MergeProof case study validation"
    }
}

# Write JSON
output_path = Path("DevAge/monetization/_generated/mergeproof_test_run_baseline.json")
output_path.parent.mkdir(parents=True, exist_ok=True)

with open(output_path, "w") as f:
    json.dump(baseline_data, f, indent=2)

print(f"✅ Baseline JSON written to: {output_path}")
print("")
print("BASELINE METRICS:")
print(f"  Total tests: {total_tests}")
print(f"  Passed: {passed_tests} ({baseline_data['test_metrics']['pass_rate']}%)")
print(f"  Failed: {failed_tests}")
print(f"  Skipped: {skipped_tests}")
print(f"  Import errors: {import_errors}")
print("")

PYTHON_EOF

echo ""
echo "=========================================="
echo "✅ Baseline capture complete!"
echo ""
echo "Next steps:"
echo "  1. After improvement sprint, run: ./scripts/run_mergeproof_harness_post_sprint.sh"
echo "  2. Compare deltas to create case study"
echo "  3. Commit both baseline and post-sprint JSONs to git"
echo "=========================================="
