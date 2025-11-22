# MergeProof First Dogfood PR - Template

**Purpose:** Create the first PR to test MergeProof dogfood metrics collection

## PR Details

**Title:** `test(mergeproof): first dogfood PR for metrics collection`

**Description:**
```markdown
## Purpose
First PR to test MergeProof dogfood metrics collection infrastructure.

## Changes
- Minimal test change (e.g., update README or add comment)
- This PR is for testing metrics collection, not production code

## Metrics Collection
Reviewer: Please add the following block to a PR comment:

[MERGEPROOF_DOGFOOD_METRICS]

total_decisions=5
harmful_decisions=0
notes=Test PR for metrics collection. All suggestions were helpful.
```

**Labels:** `mergeproof-internal`

## Execution Steps

1. **Create branch:**
   ```bash
   git checkout -b test/mergeproof-dogfood-first
   ```

2. **Make minimal change:**
   ```bash
   echo "# MergeProof Dogfood Test" >> DevAge/mergeproof_notebook/README.md
   git add DevAge/mergeproof_notebook/README.md
   git commit -m "test(mergeproof): first dogfood PR for metrics collection"
   git push origin test/mergeproof-dogfood-first
   ```

3. **Open PR:**
   ```bash
   gh pr create \
     --title "test(mergeproof): first dogfood PR for metrics collection" \
     --body "$(cat DevAge/coordination/MERGEPROOF_FIRST_DOGFOOD_PR_TEMPLATE.md)" \
     --label mergeproof-internal
   ```

4. **Add metrics comment:**
   - Post comment with `[MERGEPROOF_DOGFOOD_METRICS]` block
   - Use template above

5. **Run collector:**
   ```bash
   export GH_TOKEN=your_token
   python3 scripts/mergeproof_collect_dogfood_metrics.py \
     --repo A-iCan/AiCan_2.0 \
     --label mergeproof-internal \
     --state all \
     --experiment-id mergeproof_dogfood_aican2_repo_v1 \
     --output DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json
   ```

6. **Verify output:**
   ```bash
   cat DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json | python3 -m json.tool
   ```

## Success Criteria

- [ ] PR created with `mergeproof-internal` label
- [ ] Metrics comment block added
- [ ] Collector script runs successfully
- [ ] `metrics.json` generated with correct format
- [ ] Metrics can be consumed by readiness gate

