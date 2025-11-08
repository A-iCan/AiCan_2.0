# Phase Zero Execution Kit
## Jules AUTO_CREATE_PR with Scientific Validation

**Authority:** SOP v24.1 (Subscription-First, Zero-Regression)  
**Timestamp:** 2025-11-05T09:15:00Z  
**Correlation:** cursor-user-1-jules-execution-1762333703  
**Status:** ✅ READY TO EXECUTE

---

## Executive Summary

**Adversarial Review Verdict:** ✅ **GO** with Phase Zero guardrails

**What Changed:**
- ✅ Added `permissions:` blocks to GitHub workflows (GITHUB_TOKEN write access)
- ✅ Created Phase Zero dry-run script (30 experiments, not 300)
- ✅ Integrated statistical validation with auto-labeling
- ✅ Established 24-hour measurement period before scaling

**What This Enables:**
- Jules creates 30 PRs automatically (AUTO_CREATE_PR mode)
- Statistical validation workflow triggers on `experiment` label
- Automated labeling: `validation:PASS` or `validation:FAIL`
- Human reviews only the PASS PRs (10% expertise gate)

---

## Prerequisites (REQUIRED)

### 1. API Keys

**Check if keys are set:**
```bash
echo "GEMINI_API_KEY: ${GEMINI_API_KEY:0:20}..."
echo "JULES_API_KEY: ${JULES_API_KEY:0:20}..."
```

**If not set:**
```bash
export GEMINI_API_KEY="your-gemini-api-key"
export JULES_API_KEY="your-jules-api-key"

# Or set as GitHub secrets (for workflows)
gh secret set GEMINI_API_KEY --body "$GEMINI_API_KEY"
gh secret set JULES_API_KEY --body "$JULES_API_KEY"
```

### 2. GitHub CLI Authentication

```bash
# Verify authentication
gh auth status

# If not authenticated
gh auth login
```

### 3. Repository Permissions

**Verify you have push access:**
```bash
gh repo view A-iCan/AiCan_2.0 --json viewerPermission --jq .viewerPermission
# Expected: ADMIN or WRITE
```

---

## Execution: Phase Zero Dry-Run

### Option A: Automated Script (RECOMMENDED)

**Single command to run everything:**
```bash
cd /Users/nguythe/DevAge
bash scripts/phase_zero_dry_run.sh
```

**What it does:**
1. Validates API keys are set
2. Generates 30 hypotheses (Gemini, 3 batches × 10)
3. Dispatches 30 experiments to Jules
4. Waits 5 minutes for PR creation
5. Checks for created PRs
6. Provides next-step instructions

**Duration:** ~20 minutes (including 5-minute wait)

---

### Option B: Manual Step-by-Step

#### Step 1: Generate Hypotheses (5 minutes)

```bash
cd /Users/nguythe/DevAge

# Generate 30 hypotheses
python3 <<'GENERATE'
import sys
sys.path.insert(0, '.')
from aican.agents.hypothesis_generator import HypothesisGenerator

generator = HypothesisGenerator(num_batches=3)  # 3×10=30
summary = generator.generate_daily_hypotheses()
print(f"\n✅ Generated {summary['total_hypotheses']} hypotheses")
GENERATE

# Verify hypotheses created
wc -l automation/hypotheses/queue.jsonl
head -3 automation/hypotheses/queue.jsonl | jq .
```

#### Step 2: Dispatch to Jules (10 minutes)

```bash
# Dispatch 30 experiments
python3 <<'DISPATCH'
import sys
import json
from pathlib import Path
sys.path.insert(0, '.')
from aican.agents.jules_integration import JulesClient

# Read hypotheses
with open("automation/hypotheses/queue.jsonl") as f:
    hypotheses = [json.loads(line) for line in f if line.strip()]

batch = hypotheses[:30]  # Limit to 30

client = JulesClient()
status = client.get_capacity_status()
print(f"Jules capacity: {status['remaining_today']} remaining")

if not status['has_capacity'] or status['remaining_today'] < 30:
    print("❌ Insufficient capacity")
    sys.exit(1)

print(f"\nDispatching {len(batch)} experiments...")
success = 0
for i, h in enumerate(batch, 1):
    result = client.dispatch_task(
        prompt=f"Experiment: {h['change']}. Target: {h['file']}. Test: {h['test_cmd']}",
        title=f"[Phase Zero] {h['id']}: {h['change'][:50]}"
    )
    if result.status == "success":
        print(f"✅ [{i}/30] {h['id']}")
        success += 1
    else:
        print(f"❌ [{i}/30] {h['id']}")
    
    import time
    time.sleep(0.5)

print(f"\n✅ Dispatched: {success}/30")
DISPATCH
```

#### Step 3: Monitor PR Creation (5-30 minutes)

```bash
# Wait 5 minutes for Jules to create PRs
sleep 300

# Check for PRs
gh pr list --label "experiment" --json number,title,url | jq .

# Count PRs
PR_COUNT=$(gh pr list --label "experiment" --json number --jq 'length')
echo "Experiment PRs opened: $PR_COUNT"
```

#### Step 4: Monitor Validation (15-60 minutes)

```bash
# Check validation workflow runs
gh run list --workflow experiment_validation.yml --limit 10

# Check validation results (after workflows complete)
echo "PASS PRs:"
gh pr list --label "validation:PASS" --json number,title | jq .

echo "FAIL PRs:"
gh pr list --label "validation:FAIL" --json number,title | jq .
```

---

## Monitoring Commands

### Real-Time Monitoring

```bash
# Watch PRs being created (refresh every 30 seconds)
watch -n 30 'gh pr list --label "experiment" --json number,title --jq "length"'

# Watch validation workflows
watch -n 30 'gh run list --workflow experiment_validation.yml --limit 5 --json status,conclusion'
```

### After 24 Hours: Collect Metrics

```bash
# Completion rate
TOTAL_DISPATCHED=30
PRS_CREATED=$(gh pr list --label "experiment" --json number --jq 'length')
COMPLETION_RATE=$(echo "scale=2; $PRS_CREATED / $TOTAL_DISPATCHED * 100" | bc)
echo "Completion Rate: ${COMPLETION_RATE}% (${PRS_CREATED}/${TOTAL_DISPATCHED})"

# Pass rate
PASS_COUNT=$(gh pr list --label "validation:PASS" --json number --jq 'length')
FAIL_COUNT=$(gh pr list --label "validation:FAIL" --json number --jq 'length')
VALIDATED_TOTAL=$((PASS_COUNT + FAIL_COUNT))
if [ $VALIDATED_TOTAL -gt 0 ]; then
    PASS_RATE=$(echo "scale=2; $PASS_COUNT / $VALIDATED_TOTAL * 100" | bc)
    echo "Pass Rate: ${PASS_RATE}% (${PASS_COUNT}/${VALIDATED_TOTAL})"
else
    echo "Pass Rate: N/A (validation pending)"
fi

# Time per experiment (avg PR creation time)
gh pr list --label "experiment" --json number,createdAt --jq \
  '[.[] | .createdAt] | sort | [first, last] | @text' | \
  xargs -I {} echo "First PR to Last PR: {}"
```

---

## Statistical Analysis (After 24 Hours)

### Binomial Test for Pass Rate

```python
# Run after collecting 24-hour data
import scipy.stats as stats

# Measured data
n = 30  # experiments
k = 5   # PASS count (example, replace with actual)
p0 = 0.10  # hypothesized pass rate

# Binomial test
result = stats.binomtest(k, n, p0, alternative='greater')

print(f"Observed pass rate: {k/n:.2%}")
print(f"p-value: {result.pvalue:.4f}")

if result.pvalue < 0.05:
    print("✅ Reject null: pass rate > 10% (statistically significant)")
else:
    print("❌ Fail to reject: pass rate not significantly > 10%")
```

### Cost Analysis

```bash
# Check billing (Google Cloud Console or API)
# https://console.cloud.google.com/billing

# Expected costs:
# - Gemini: $0 (subscription)
# - Jules: $0 (subscription, first 300/day)
# - GitHub Actions: $0 (public repo) or minutes consumed

# Measure actual cost and update projections
```

---

## Decision Gate (After 24-Hour Measurement)

### Success Criteria

| Metric | Target | Pass/Fail |
|--------|--------|-----------|
| **Completion Rate** | ≥80% (24+/30 PRs) | ? |
| **Pass Rate** | ≥10% (3+/30 PRs) | ? |
| **Time Per Experiment** | <30 min avg | ? |
| **Cost** | ≤$50 total | ? |

### Decision Matrix

**✅ SCALE (All targets met):**
```bash
# Update configuration for full capacity
# Run daily cycle with 300 experiments/day
bash scripts/daily_experiment_cycle.sh
```

**⚠️ REVISE (Some targets missed):**
- If completion_rate < 80%: Debug Jules integration
- If pass_rate < 10%: Improve hypothesis quality
- If time > 30 min: Optimize experiment complexity
- If cost > $50: Review pricing or reduce batch size

**❌ ABORT (Major issues):**
- If completion_rate < 50%: Stop, investigate Jules API
- If cost > $100: Stop, verify subscription coverage

---

## Troubleshooting

### Issue: No PRs Created After 30 Minutes

**Diagnosis:**
```bash
# Check Jules sessions
# Visit: https://jules.google.com

# Check API key
python3 -c "import os; print('JULES_API_KEY set:', 'JULES_API_KEY' in os.environ)"

# Check dispatch results
cat automation/phase_zero_dispatch_results.json | jq .
```

**Solution:**
- Verify JULES_API_KEY is valid
- Check Jules dashboard for errors
- Retry with smaller batch (10 experiments)

### Issue: Validation Workflows Not Triggering

**Diagnosis:**
```bash
# Check if PRs have "experiment" label
gh pr view <number> --json labels --jq .labels

# Check workflow syntax
gh workflow list
gh workflow view experiment_validation.yml
```

**Solution:**
- Manually add "experiment" label to PRs
- Verify workflow file syntax
- Check GitHub Actions logs for errors

### Issue: Labeling Fails

**Diagnosis:**
```bash
# Check workflow permissions
gh run view <run-id> --log | grep -i "permission denied"
```

**Solution:**
- Verify `permissions:` block in workflow
- Check GITHUB_TOKEN has write access
- Manually run: `gh pr edit <number> --add-label "validation:PASS"`

---

## Expected Timeline

| Time | Event | Verification |
|------|-------|--------------|
| T+0 | Execute dry-run script | Script runs without errors |
| T+5 min | Hypotheses generated | `wc -l automation/hypotheses/queue.jsonl` = 30 |
| T+15 min | Experiments dispatched | 30 Jules sessions created |
| T+20 min | First PRs appear | `gh pr list --label experiment` shows PRs |
| T+30 min | Validation workflows running | `gh run list` shows active runs |
| T+60 min | First validations complete | Labels appear: validation:PASS/FAIL |
| T+24 hours | Full measurement | All 30 experiments measurable |

---

## Post-Execution Reporting

### Update Projections with Measured Data

**Replace assumptions with evidence:**

1. **Cost Model:** Update from "$0 marginal cost" to "Measured: $X.XX/30 experiments = $Y.YY per experiment"
2. **Throughput:** Update from "300/day projection" to "Measured: Z experiments/hour = A experiments/day capacity"
3. **Pass Rate:** Update from "10% assumption" to "Measured: B% (95% CI: [C%, D%])"
4. **Time Per Experiment:** Update from "assumption" to "Measured: E minutes average"

**Document in:** `ADVERSARIAL_KIO_ANALYSIS.md` (update NNP scores with evidence)

### Post to Team Bus

```bash
# After 24 hours, post STATUS with measured data
gh issue comment 216 --body "## [KEYPOINT] Phase Zero Results

**From:** Cursor User 1
**Correlation:** cursor-user-1-jules-execution-1762333703
**Timestamp:** $(date -u +%Y-%m-%dT%H:%M:%SZ)

**Measured Results (24-hour observation):**
- Completion Rate: X%
- Pass Rate: Y%
- Time Per Experiment: Z minutes
- Cost: $A.AA total

**Decision:** [SCALE / REVISE / ABORT]
**Evidence:** automation/phase_zero_dispatch_results.json

**Next:** [Describe next action based on decision]"
```

---

## Final Checklist

Before executing Phase Zero:

- [ ] GEMINI_API_KEY environment variable set
- [ ] JULES_API_KEY environment variable set
- [ ] GitHub CLI authenticated (`gh auth status`)
- [ ] Repository permissions verified (WRITE access)
- [ ] Workflows updated with `permissions:` blocks
- [ ] Phase Zero script executable (`chmod +x scripts/phase_zero_dry_run.sh`)
- [ ] Team Bus coordination posted (Issue #216)
- [ ] Calendar reminder: Check results in 24 hours

After execution:

- [ ] PRs created (verify count)
- [ ] Validation workflows triggered
- [ ] Labels applied (validation:PASS/FAIL)
- [ ] 24-hour metrics collected
- [ ] Statistical analysis complete
- [ ] Decision made (SCALE/REVISE/ABORT)
- [ ] Projections updated with measured data
- [ ] Team Bus STATUS posted with evidence

---

**Status:** ✅ READY TO EXECUTE  
**Command:** `bash scripts/phase_zero_dry_run.sh`  
**Authority:** Human-Orchestrated Model (H0M) - Execute at your discretion  
**SOP Compliance:** v24.1 (Subscription-First, Zero-Regression, Evidence-Based)

**Remember:** Structure without behavior is worthless. Measure it. Then claim it.

