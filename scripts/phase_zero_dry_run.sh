#!/bin/bash
#
# Phase Zero Dry-Run: 30 Experiments
# Scientific validation before scaling to 300/day
#
# SOP v24.1 Compliance:
# - Small batch (n=30) for statistical significance
# - Measure actual cost, throughput, pass rate
# - Update projections with MEASURED DATA

set -euo pipefail

REPO_ROOT="/Users/nguythe/DevAge"
cd "$REPO_ROOT"

echo "╔════════════════════════════════════════════════════════╗"
echo "║       Phase Zero Dry-Run (30 Experiments)             ║"
echo "║  Scientific Validation Before Scaling                  ║"
echo "╚════════════════════════════════════════════════════════╝"
echo
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "SOP: v24.1"
echo

# Guardrail: Check API keys are set
if [ -z "${GEMINI_API_KEY:-}" ]; then
    echo "❌ GEMINI_API_KEY not set"
    echo "   Run: export GEMINI_API_KEY='your-key'"
    exit 1
fi

if [ -z "${JULES_API_KEY:-}" ]; then
    echo "❌ JULES_API_KEY not set"
    echo "   Run: export JULES_API_KEY='your-key'"
    exit 1
fi

echo "✅ API keys verified"
echo

# Phase 1: Generate 30 hypotheses (not 50, to stay within dry-run scope)
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Phase 1: Generate 30 Hypotheses (Gemini)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

# Temporarily modify hypothesis generator for dry-run
python3 <<'GENERATE_30'
import sys
sys.path.insert(0, '.')
from aican.agents.hypothesis_generator import HypothesisGenerator

# Override to 30 hypotheses (3 batches × 10)
generator = HypothesisGenerator(num_batches=3)

try:
    summary = generator.generate_daily_hypotheses()
    print()
    print(f"✅ Generated {summary['total_hypotheses']} hypotheses")
except Exception as e:
    print(f"❌ Hypothesis generation failed: {e}")
    sys.exit(1)
GENERATE_30

if [ $? -ne 0 ]; then
    echo "❌ Hypothesis generation failed"
    exit 1
fi

echo
echo "✅ Phase 1 complete"
echo

# Phase 2: Dispatch 30 experiments to Jules
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Phase 2: Dispatch 30 Experiments (Jules)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

# Record start time for throughput measurement
START_TIME=$(date +%s)

python3 <<'DISPATCH_30'
import sys
import json
from pathlib import Path
from datetime import datetime
sys.path.insert(0, '.')
from aican.agents.jules_integration import JulesClient

# Read hypotheses
backlog_path = Path("automation/hypotheses/queue.jsonl")
with open(backlog_path) as f:
    hypotheses = [json.loads(line) for line in f if line.strip()]

# Limit to 30 for dry-run
batch = hypotheses[:30]

print(f"🧪 Dispatching {len(batch)} experiments (Phase Zero dry-run)...")
print()

# Initialize Jules client
client = JulesClient()

# Check capacity
status = client.get_capacity_status()
if not status['has_capacity']:
    print(f"❌ No Jules capacity remaining")
    sys.exit(1)

if status['remaining_today'] < 30:
    print(f"⚠️  Only {status['remaining_today']} capacity remaining")
    print(f"   Recommend waiting until tomorrow for Phase Zero")
    sys.exit(1)

print(f"✅ Jules capacity: {status['remaining_today']} tasks remaining")
print()

# Dispatch experiments
results = []
success_count = 0
error_count = 0

for i, hypothesis in enumerate(batch, 1):
    h_id = hypothesis.get('id', f'phase-zero-{i}')
    change = hypothesis.get('change', 'Unknown change')
    file = hypothesis.get('file', 'Unknown file')
    test_cmd = hypothesis.get('test_cmd', 'pytest')
    
    prompt = f"""Phase Zero Dry-Run Experiment: {h_id}

Target: {file}
Change: {change}

Instructions:
1. Implement the proposed change in {file}
2. Run validation: {test_cmd}
3. If tests pass, commit with message: "Phase Zero: {h_id} - {change}"
4. If tests fail, document failure reason

Expected benefit: {hypothesis.get('expected_benefit', 'Not specified')}

Requirements:
- Maintain or improve test coverage
- Preserve all existing functionality (zero regression)
- Follow existing code style
- Add/update docstrings if applicable

This is a Phase Zero dry-run for scientific validation.
"""
    
    title = f"[Phase Zero] {h_id}: {change[:50]}"
    
    result = client.dispatch_task(prompt=prompt, title=title)
    
    results.append({
        'hypothesis_id': h_id,
        'status': result.status,
        'session_id': result.session_id,
        'error': result.error
    })
    
    if result.status == "success":
        print(f"✅ [{i}/30] {h_id} → Session: {result.session_id}")
        success_count += 1
    else:
        print(f"❌ [{i}/30] {h_id} → Error: {result.error}")
        error_count += 1
    
    # Respect rate limits
    import time
    time.sleep(0.5)

print()
print(f"📊 Dispatch Summary:")
print(f"   Total: 30")
print(f"   Success: {success_count}")
print(f"   Errors: {error_count}")
print()

# Save results for analysis
results_file = Path("automation/phase_zero_dispatch_results.json")
with open(results_file, 'w') as f:
    json.dump({
        'timestamp': datetime.utcnow().isoformat(),
        'total': 30,
        'success': success_count,
        'errors': error_count,
        'results': results
    }, f, indent=2)

print(f"📁 Results saved: {results_file}")

if success_count == 0:
    sys.exit(1)
DISPATCH_30

DISPATCH_EXIT=$?
END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))

echo
if [ $DISPATCH_EXIT -eq 0 ]; then
    echo "✅ Phase 2 complete"
    echo "   Elapsed: ${ELAPSED} seconds"
else
    echo "❌ Phase 2 failed"
    exit 1
fi

echo
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Phase 3: Monitor PR Creation (5 minutes)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

echo "⏳ Waiting 5 minutes for Jules to create PRs..."
echo "   Jules typically creates PRs within 2-5 minutes"
echo

# Wait 5 minutes
sleep 300

# Check for experiment PRs
PR_COUNT=$(gh pr list --label "experiment" --json number --jq 'length' 2>/dev/null || echo "0")

echo
echo "📊 Phase Zero Results (After 5 minutes):"
echo "   Experiment PRs opened: $PR_COUNT"
echo

if [ "$PR_COUNT" -gt 0 ]; then
    echo "✅ PRs detected! Validation workflows should trigger automatically"
    echo
    echo "Monitor PRs:"
    gh pr list --label "experiment" --json number,title,url --jq '.[] | "[\(.number)] \(.title)\n  \(.url)"' | head -10
else
    echo "⚠️  No PRs detected yet. Jules may still be processing."
    echo "   Check Jules dashboard: https://jules.google.com"
fi

echo
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Phase Zero Instructions"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

cat <<'INSTRUCTIONS'
Next Steps (Human Review Required):

1. Monitor PR creation for next 30 minutes
   gh pr list --label "experiment"

2. Check validation workflow runs
   gh run list --workflow experiment_validation.yml

3. After 24 hours, measure:
   - Completion rate: X/30 PRs created
   - Validation rate: Y/X passed validation
   - Time per experiment: avg minutes
   - Actual cost: check billing

4. Statistical analysis:
   - Binomial test for pass rate
   - 95% confidence intervals
   - Compare to 10% assumption

5. Decision:
   - If pass_rate ≥ 10% AND cost ≤ $50: SCALE to 300/day
   - If pass_rate < 10% OR cost > $50: REVISE strategy
   - If completion_rate < 80%: DEBUG Jules integration

6. Update projections with MEASURED DATA
   - Replace assumptions with evidence
   - Document in ADVERSARIAL_KIO_ANALYSIS.md

INSTRUCTIONS

echo
echo "╔════════════════════════════════════════════════════════╗"
echo "║       Phase Zero Dry-Run Initiated                    ║"
echo "║  Monitor results for 24 hours before scaling          ║"
echo "╚════════════════════════════════════════════════════════╝"

