# MergeProof Dogfood Execution Guide

**Date:** 2025-11-22  
**Status:** Ready for execution  
**Purpose:** Complete guide for executing first dogfood PR and metrics collection

## ✅ What's Ready

1. ✅ Test branch created: `test/mergeproof-dogfood-first`
2. ✅ Test file committed: `DevAge/mergeproof_notebook/test/first_dogfood_test.md`
3. ✅ PR creation script: `scripts/create_first_dogfood_pr.sh`
4. ✅ Collector execution script: `scripts/run_dogfood_collector.sh`
5. ✅ Infrastructure verified: Scripts compile, dependencies available

## 📋 Execution Steps

### Step 1: Push Branch and Create PR

```bash
# Option A: Use automated script
bash scripts/create_first_dogfood_pr.sh

# Option B: Manual steps
git push -u origin test/mergeproof-dogfood-first
gh pr create \
  --title "test(mergeproof): first dogfood PR for metrics collection" \
  --body "$(cat DevAge/coordination/MERGEPROOF_FIRST_DOGFOOD_PR_TEMPLATE.md)" \
  --label mergeproof-internal \
  --base main
```

### Step 2: Add Metrics Comment to PR

After PR is created, add a comment with:

```
[MERGEPROOF_DOGFOOD_METRICS]

total_decisions=5
harmful_decisions=0
notes=Test PR for metrics collection. All suggestions were helpful.
```

### Step 3: Run Metrics Collector

```bash
# Option A: Use automated script
export GH_TOKEN=your_token
bash scripts/run_dogfood_collector.sh

# Option B: Manual execution
python3 scripts/mergeproof_collect_dogfood_metrics.py \
  --repo A-iCan/AiCan_2.0 \
  --label mergeproof-internal \
  --state all \
  --experiment-id mergeproof_dogfood_aican2_repo_v1 \
  --output DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json
```

### Step 4: Verify Metrics

```bash
# View metrics
cat DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json | python3 -m json.tool

# Check thresholds
python3 -c "
import json
with open('DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json') as f:
    m = json.load(f)
    print(f\"Total decisions: {m.get('total_decisions', 0)}\")
    print(f\"Harmful decisions: {m.get('harmful_decisions', 0)}\")
    print(f\"Harmful rate: {m.get('harmful_rate', 0):.4f}\")
    print(f\"Alpha threshold (≥200): {'✅' if m.get('total_decisions', 0) >= 200 else '⚠️'}\")
    print(f\"Harmful rate threshold (≤0.05): {'✅' if m.get('harmful_rate', 0) <= 0.05 else '⚠️'}\")
"
```

## 🎯 Success Criteria

- [ ] PR created with `mergeproof-internal` label
- [ ] Metrics comment block added to PR
- [ ] Collector script runs successfully
- [ ] `metrics.json` generated with correct format
- [ ] Metrics show `total_decisions` and `harmful_decisions`
- [ ] Ready for readiness gate validation

## ⚠️ Notes

- First PR will have small sample size (need ≥200 decisions for alpha)
- Multiple PRs needed to reach statistical thresholds
- Each PR should have metrics comment block
- Metrics are aggregated across all PRs with blocks

## 📊 Expected Output

After running collector, `metrics.json` should contain:

```json
{
  "experiment_id": "mergeproof_dogfood_aican2_repo_v1",
  "repo": "A-iCan/AiCan_2.0",
  "n_prs": 1,
  "total_decisions": 5,
  "harmful_decisions": 0,
  "harmful_rate": 0.0,
  "pr_numbers": [PR_NUMBER]
}
```

## 🔄 Next Steps After First PR

1. Create additional dogfood PRs (need ≥200 total decisions)
2. Add metrics blocks to each PR
3. Run collector periodically to aggregate metrics
4. Once ≥200 decisions: Run readiness gate
5. Wire into Scientific Pruner for lifecycle updates

## 📄 References

- Protocol: `DevAge/coordination/MERGEPROOF_DOGFOOD_METRICS_PROTOCOL.md`
- PR Template: `DevAge/coordination/MERGEPROOF_FIRST_DOGFOOD_PR_TEMPLATE.md`
- Execution Plan: `DevAge/coordination/MERGEPROOF_DOGFOOD_EXECUTION_PLAN.md`
