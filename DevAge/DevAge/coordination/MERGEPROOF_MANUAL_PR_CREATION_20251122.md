# MergeProof First Dogfood PR - Manual Creation Guide

**Date:** 2025-11-22  
**Status:** Branch pushed, PR creation needed  
**Branch:** `test/mergeproof-dogfood-first`

## ✅ What's Complete

1. ✅ Branch created: `test/mergeproof-dogfood-first`
2. ✅ Branch pushed to remote
3. ✅ Test file committed
4. ✅ Execution scripts ready

## 📋 Manual PR Creation Steps

### Option 1: GitHub Web UI (Recommended)

1. **Navigate to repository:**
   - Go to: https://github.com/A-iCan/AiCan_2.0

2. **Create PR:**
   - You should see a banner: "test/mergeproof-dogfood-first had recent pushes"
   - Click "Compare & pull request"
   - OR go to: https://github.com/A-iCan/AiCan_2.0/compare/main...test/mergeproof-dogfood-first

3. **PR Details:**
   - **Title:** `test(mergeproof): first dogfood PR for metrics collection`
   - **Description:** Copy from `DevAge/coordination/MERGEPROOF_FIRST_DOGFOOD_PR_TEMPLATE.md`
   - **Base:** `main`
   - **Head:** `test/mergeproof-dogfood-first`

4. **After PR Created:**
   - Add label: `mergeproof-internal` (if label exists)
   - Add metrics comment block (see below)

### Option 2: GitHub CLI (If Repository Access Fixed)

```bash
gh pr create \
  --repo A-iCan/AiCan_2.0 \
  --title "test(mergeproof): first dogfood PR for metrics collection" \
  --body "$(cat DevAge/coordination/MERGEPROOF_FIRST_DOGFOOD_PR_TEMPLATE.md)" \
  --base main \
  --head test/mergeproof-dogfood-first
```

## 📝 Metrics Comment Block

After PR is created, add this comment:

```
[MERGEPROOF_DOGFOOD_METRICS]

total_decisions=5
harmful_decisions=0
notes=Test PR for metrics collection. All suggestions were helpful.
```

## 🔄 After PR Created

1. **Run Collector:**
   ```bash
   export GH_TOKEN=your_token
   bash scripts/run_dogfood_collector.sh
   ```

2. **Verify Metrics:**
   ```bash
   cat DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json | python3 -m json.tool
   ```

## 🎯 Success Criteria

- [ ] PR created on GitHub
- [ ] Label `mergeproof-internal` added (if exists)
- [ ] Metrics comment block added
- [ ] Collector script executed
- [ ] `metrics.json` generated

## ⚠️ Notes

- Branch is pushed and ready
- PR creation via CLI failed due to repository mismatch
- Manual PR creation via GitHub UI is recommended
- All scripts and documentation are ready
