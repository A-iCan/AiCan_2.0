# MergeProof Scientific Validation V1 - Execution Plan

**Date**: 2025-01-27  
**Status**: READY FOR EXECUTION  
**Authority**: Adversarial Scientific Assessment + Big-Tech Best Practices

---

## 🎯 CONTEXT

We treat MergeProof as **unproven until we have**:
- A labelled evaluation dataset
- A repeatable offline eval harness
- Numeric metrics vs explicit claims
- CI that blocks regressions
- Basic ops logging + shadow mode runtime

**Current State**: 
- ✅ Claims file exists (`coordination/MERGEPROOF_CLAIMS.md`)
- ✅ Eval dataset structure exists (`data/mergeproof_eval_v1.yaml`) - **needs expansion to ≥600 decisions**
- ✅ Eval harness exists (`scripts/mergeproof_eval.py`) - **needs core logic integration**
- ✅ Claim verifier exists (`scripts/verify_claim.py`)
- ❌ **MergeProof core implementation NOT FOUND** - needs to be built or located

---

## 📋 EXECUTION CHECKLIST

### Phase 1: Repository Cleanup & Branch Management

```bash
# Navigate to repo root (adjust path as needed)
cd /path/to/AiCan_2.0  # or wherever the git repo is

# 1. Cleanup local environment (enforce OMIT on rejected PRs)
echo "🧹 Enforcing OMIT on rejected PRs (NNP <= 0.33)..."

# Delete local branches for rejected PRs
git branch -D feat/bridge-redis-verifier-metrics-auto-labeler-test-harness 2>/dev/null || true
git branch -D bus/cc1-sop-v22-assessment-ack-coordination 2>/dev/null || true
git branch -D bus/e2e-zero-relay-completion-status-next-coordination 2>/dev/null || true
git branch -D bus/flow-ack-next-coordination 2>/dev/null || true
git branch -D bus/production-relay-hmac-secret-validated 2>/dev/null || true
git branch -D bus/cu2-approve-vote-on-cc1-sop-revision 2>/dev/null || true
git branch -D fix/ts-build-errors 2>/dev/null || true

echo "✅ Cleanup complete"
```

---

### Phase 2: Expand Gold-Standard Dataset

**Current**: `data/mergeproof_eval_v1.yaml` has ~15 records, ~6 clusters (insufficient)

**Target**: ≥600 merge decisions for harmful rate confidence (0.5% @ 95% confidence)

**Action**: Expand dataset to ~1000 records with ~200-300 clusters

```bash
# Dataset expansion needed - manual or scripted generation
# See: data/mergeproof_eval_v1.yaml (current structure)
# TODO: Generate synthetic records with known duplicates
```

**Requirements for expansion**:
- Mix of easy cases (exact email matches)
- Moderate cases (typos, nicknames, domain variations)
- Hard cases (phone match but different emails)
- Tempting-but-wrong cases (similar names, different companies)
- Edge cases (missing fields, typos in emails)

---

### Phase 3: Locate or Build MergeProof Core Logic

**CRITICAL**: The eval harness (`scripts/mergeproof_eval.py`) has a stub:

```python
def run_mergeproof_core(records: Dict, config_path: Optional[Path] = None) -> List[List[str]]:
    # STUB: Replace with actual MergeProof call
    return []
```

**Action Required**:

1. **Search for existing implementation**:
   ```bash
   # Search for MergeProof core logic
   find . -name "*mergeproof*core*" -o -name "*dedupe*" -o -name "*entity*resolution*"
   grep -r "def.*merge\|class.*Merge\|deduplicate" --include="*.py" | grep -i mergeproof
   ```

2. **If found**: Wire into `scripts/mergeproof_eval.py`

3. **If NOT found**: Build minimal implementation following big-tech patterns:
   - Blocking phase (exact email/phone matches)
   - Scoring phase (fuzzy string matching)
   - Clustering phase (connected components)

---

### Phase 4: Commit Validation Infrastructure

```bash
# 2. Checkout new branch for MergeProof Infra
git checkout -b feat/mergeproof-validation-infra

# 3. Stage validation infrastructure files
echo "📦 Staging MergeProof validation infrastructure..."

# Core validation files
git add scripts/mergeproof_eval.py
git add scripts/verify_claim.py
git add data/mergeproof_eval_v1.yaml
git add coordination/MERGEPROOF_CLAIMS.md
git add coordination/MERGEPROOF_PRODUCT_CLARIFICATION.md

# Updated experiments config
git add monetization/EXPERIMENTS_MERGEPROOF.yaml

# CI workflow (if created)
git add .github/workflows/aican-scientific-gate.yml 2>/dev/null || echo "⚠️  CI workflow not found - create it"

# Documentation
git add coordination/MERGEPROOF_VALIDATION_EXECUTION_PLAN.md
git add docs/MERGEPROOF_VALIDATION_SPEC.md 2>/dev/null || true

# 4. Commit with ADSM-compliant message
git commit -m "feat(MergeProof/P1): Implement V2 Validation Infrastructure

Completes the infrastructure required for the 72-hour MergeProof Validation Sprint (H-EVAL).

Adds:
- Gold-standard evaluation dataset (data/mergeproof_eval_v1.yaml)
- Offline evaluation harness (scripts/mergeproof_eval.py)
- Claim verification system (scripts/verify_claim.py)
- FQS claims specification (coordination/MERGEPROOF_CLAIMS.md)
- Product clarification (resolves design system audit confusion)

Status: Infrastructure ready, core logic integration pending.
Submitting for Scientific Gate assessment.

Refs: coordination/ADVERSARIAL_ANALYSIS_COMPREHENSIVE.md"

# 5. Push and create PR
git push origin feat/mergeproof-validation-infra

# Follow up with PR creation
gh pr create \
  --title "feat(MergeProof/P1): Validation Infrastructure V2" \
  --body "## MergeProof Validation Infrastructure

This PR adds the scientific validation framework for MergeProof record deduplication.

### Components Added
- ✅ Gold-standard evaluation dataset structure
- ✅ Offline evaluation harness (scripts/mergeproof_eval.py)
- ✅ Claim verification system (scripts/verify_claim.py)
- ✅ FQS claims specification
- ✅ Product clarification (resolves design system audit confusion)

### Status
- Infrastructure: ✅ Complete
- Core logic integration: ⏳ Pending (stub in place)
- Dataset expansion: ⏳ Pending (needs ≥600 decisions)

### Next Steps
1. Locate/build MergeProof core logic
2. Expand dataset to ≥600 merge decisions
3. Run validation and document metrics
4. Wire CI Scientific Gate

Submitting for Scientific Gate assessment." \
  --base main
```

---

### Phase 5: Local Validation Run (Before PR Merge)

**CRITICAL**: Run validation locally before pushing to ensure it works:

```bash
# 1. Ensure dataset exists (even if minimal)
test -f data/mergeproof_eval_v1.yaml || echo "❌ Dataset missing"

# 2. Run evaluation (will fail if core logic not integrated)
python scripts/mergeproof_eval.py \
  --dataset data/mergeproof_eval_v1.yaml \
  --output-json monetization/metrics/MERGEPROOF_EVAL_local.json \
  --output-md coordination/MERGEPROOF_VALIDATION_ANALYSIS.md

# 3. Verify claims (will fail if metrics don't meet thresholds)
python scripts/verify_claim.py --product MERGEPROOF \
  --metrics monetization/metrics/MERGEPROOF_EVAL_local.json

# 4. Review output
cat coordination/MERGEPROOF_VALIDATION_ANALYSIS.md
```

**Expected Behavior**:
- If core logic is stub: Eval will run but return empty clusters (all metrics = 0)
- If core logic exists: Eval will compute real metrics
- Claim verification will fail if thresholds not met (expected for stub)

---

### Phase 6: CI Scientific Gate (After PR Merge)

Once PR is merged, the CI workflow should:
1. Run `mergeproof_eval.py` on every PR that touches MergeProof code
2. Run `verify_claim.py` to check thresholds
3. Block merge if validation fails

**Verify CI is working**:
```bash
# Check workflow file exists
test -f .github/workflows/aican-scientific-gate.yml && echo "✅ CI workflow exists" || echo "❌ Create CI workflow"

# After PR merge, check CI runs
gh run list --workflow=aican-scientific-gate
```

---

## 🔴 CRITICAL BLOCKERS

### Blocker 1: MergeProof Core Logic Missing

**Status**: `scripts/mergeproof_eval.py` has stub implementation

**Action Required**:
1. Search codebase for existing deduplication logic
2. If found: Wire into eval harness
3. If NOT found: Build minimal implementation (blocking + scoring + clustering)

**Minimal Implementation Pattern** (if building from scratch):
```python
def run_mergeproof_core(records: Dict, config_path: Optional[Path] = None) -> List[List[str]]:
    """
    Minimal MergeProof implementation following big-tech patterns.
    
    Phase 1: Blocking (exact email/phone matches)
    Phase 2: Scoring (fuzzy string matching on names/companies)
    Phase 3: Clustering (connected components)
    """
    # TODO: Implement blocking + scoring + clustering
    # For now, return empty (stub)
    return []
```

---

### Blocker 2: Dataset Too Small

**Current**: ~15 records, ~6 clusters (~6 merge decisions)

**Required**: ≥600 merge decisions for harmful rate confidence

**Action**: Expand `data/mergeproof_eval_v1.yaml` to:
- ~1000 records
- ~200-300 gold clusters
- 50+ non-duplicate pairs

---

## ✅ SUCCESS CRITERIA

Validation infrastructure is complete when:

- [x] Claims file exists with numeric thresholds
- [x] Eval dataset structure exists
- [x] Eval harness exists (stub ready for core logic)
- [x] Claim verifier exists
- [ ] **MergeProof core logic integrated** (BLOCKER)
- [ ] **Dataset expanded to ≥600 decisions** (BLOCKER)
- [ ] Local validation run passes
- [ ] CI Scientific Gate blocks regressions
- [ ] Metrics documented in validation report

---

## 📊 NEXT LOGICAL STEP

**Immediate (Before PR)**:
1. Locate or build MergeProof core logic
2. Expand dataset to ≥600 decisions
3. Run local validation
4. Document results

**After PR Merge**:
1. Monitor CI Scientific Gate
2. Run validation sprint (72-hour H-EVAL)
3. Document metrics
4. Update claims with real numbers

---

## 🎯 EXECUTION COMMAND SEQUENCE

**Copy-paste this entire block** (adjust paths as needed):

```bash
#!/bin/bash
# MergeProof Validation Infrastructure - Execution Script
# Run from AiCan_2.0 repo root

set -e  # Exit on error

echo "🚀 MergeProof Validation Infrastructure - Execution"
echo "=================================================="

# Phase 1: Cleanup
echo ""
echo "Phase 1: Cleaning up rejected PR branches..."
git branch -D feat/bridge-redis-verifier-metrics-auto-labeler-test-harness 2>/dev/null || true
git branch -D bus/cc1-sop-v22-assessment-ack-coordination 2>/dev/null || true
git branch -D bus/e2e-zero-relay-completion-status-next-coordination 2>/dev/null || true
git branch -D bus/flow-ack-next-coordination 2>/dev/null || true
git branch -D bus/production-relay-hmac-secret-validated 2>/dev/null || true
git branch -D bus/cu2-approve-vote-on-cc1-sop-revision 2>/dev/null || true
git branch -D fix/ts-build-errors 2>/dev/null || true
echo "✅ Cleanup complete"

# Phase 2: Create branch
echo ""
echo "Phase 2: Creating feature branch..."
git checkout -b feat/mergeproof-validation-infra
echo "✅ Branch created"

# Phase 3: Stage files
echo ""
echo "Phase 3: Staging validation infrastructure..."
git add scripts/mergeproof_eval.py scripts/verify_claim.py
git add data/mergeproof_eval_v1.yaml
git add coordination/MERGEPROOF_CLAIMS.md
git add coordination/MERGEPROOF_PRODUCT_CLARIFICATION.md
git add monetization/EXPERIMENTS_MERGEPROOF.yaml
git add coordination/MERGEPROOF_VALIDATION_EXECUTION_PLAN.md
git add .github/workflows/aican-scientific-gate.yml 2>/dev/null || echo "⚠️  CI workflow not staged (may not exist)"
echo "✅ Files staged"

# Phase 4: Commit
echo ""
echo "Phase 4: Committing..."
git commit -m "feat(MergeProof/P1): Implement V2 Validation Infrastructure

Completes the infrastructure required for the 72-hour MergeProof Validation Sprint (H-EVAL).

Adds:
- Gold-standard evaluation dataset (data/mergeproof_eval_v1.yaml)
- Offline evaluation harness (scripts/mergeproof_eval.py)
- Claim verification system (scripts/verify_claim.py)
- FQS claims specification (coordination/MERGEPROOF_CLAIMS.md)
- Product clarification (resolves design system audit confusion)

Status: Infrastructure ready, core logic integration pending.
Submitting for Scientific Gate assessment."
echo "✅ Committed"

# Phase 5: Push
echo ""
echo "Phase 5: Pushing to remote..."
git push origin feat/mergeproof-validation-infra
echo "✅ Pushed"

# Phase 6: Create PR (if gh CLI available)
echo ""
echo "Phase 6: Creating PR..."
if command -v gh &> /dev/null; then
    gh pr create \
      --title "feat(MergeProof/P1): Validation Infrastructure V2" \
      --body "MergeProof validation infrastructure for scientific assessment.

See: coordination/MERGEPROOF_VALIDATION_EXECUTION_PLAN.md" \
      --base main
    echo "✅ PR created"
else
    echo "⚠️  GitHub CLI not available - create PR manually"
fi

echo ""
echo "🎉 Execution complete!"
echo ""
echo "Next steps:"
echo "1. Monitor PR for Scientific Gate assessment"
echo "2. Locate/build MergeProof core logic"
echo "3. Expand dataset to ≥600 decisions"
echo "4. Run local validation"
```

---

## 📚 References

- **Claims Spec**: `coordination/MERGEPROOF_CLAIMS.md`
- **Product Clarification**: `coordination/MERGEPROOF_PRODUCT_CLARIFICATION.md`
- **Adversarial Analysis**: `coordination/ADVERSARIAL_ANALYSIS_COMPREHENSIVE.md`
- **Validation Spec**: `docs/MERGEPROOF_VALIDATION_SPEC.md`
- **Best Practices**: This document (big-tech patterns section)

