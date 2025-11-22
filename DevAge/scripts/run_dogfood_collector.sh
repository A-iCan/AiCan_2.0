#!/bin/bash
# Execute dogfood metrics collection after PR has metrics comment

set -e

echo "=== Running MergeProof Dogfood Metrics Collector ==="
echo ""

# Check for GitHub token
if [ -z "$GH_TOKEN" ] && [ -z "$GITHUB_TOKEN" ]; then
    echo "❌ ERROR: GH_TOKEN or GITHUB_TOKEN not set"
    echo "   Set with: export GH_TOKEN=your_token"
    exit 1
fi

# Create output directory
mkdir -p DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1

# Run collector
echo "Running collector..."
python3 scripts/mergeproof_collect_dogfood_metrics.py \
  --repo A-iCan/AiCan_2.0 \
  --label mergeproof-internal \
  --state all \
  --experiment-id mergeproof_dogfood_aican2_repo_v1 \
  --output DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json

# Verify output
if [ -f "DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json" ]; then
    echo ""
    echo "✅ Metrics file generated!"
    echo ""
    echo "Metrics:"
    cat DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json | python3 -m json.tool
    
    # Check thresholds
    TOTAL=$(cat DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json | python3 -c "import sys, json; print(json.load(sys.stdin).get('total_decisions', 0))")
    HARMFUL=$(cat DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json | python3 -c "import sys, json; print(json.load(sys.stdin).get('harmful_decisions', 0))")
    RATE=$(cat DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json | python3 -c "import sys, json; m=json.load(sys.stdin); print(m.get('harmful_rate', 0) if m.get('total_decisions', 0) > 0 else 0)")
    
    echo ""
    echo "Thresholds:"
    if [ "$TOTAL" -ge 200 ]; then
        echo "✅ total_decisions ($TOTAL) ≥ 200 (alpha threshold)"
    else
        echo "⚠️  total_decisions ($TOTAL) < 200 (need more PRs)"
    fi
    
    if (( $(echo "$RATE <= 0.05" | bc -l) )); then
        echo "✅ harmful_rate ($RATE) ≤ 0.05 (alpha threshold)"
    else
        echo "⚠️  harmful_rate ($RATE) > 0.05 (needs improvement)"
    fi
else
    echo "❌ ERROR: Metrics file not generated"
    exit 1
fi
