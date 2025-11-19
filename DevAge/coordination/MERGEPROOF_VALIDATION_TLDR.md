# MergeProof Validation - TL;DR Execution

**Date**: 2025-01-27  
**Status**: READY - Copy-paste execution plan

---

## 🎯 What We're Doing

Building scientific validation infrastructure for **MergeProof Record Deduplication** (NOT design system audits).

**Goal**: Prove MergeProof works before selling it.

---

## ⚡️ Quick Execution (Copy-Paste)

```bash
# 1. Cleanup rejected PRs
git branch -D feat/bridge-redis-verifier-metrics-auto-labeler-test-harness 2>/dev/null || true
git branch -D bus/cc1-sop-v22-assessment-ack-coordination 2>/dev/null || true
git branch -D bus/e2e-zero-relay-completion-status-next-coordination 2>/dev/null || true
git branch -D bus/flow-ack-next-coordination 2>/dev/null || true
git branch -D bus/production-relay-hmac-secret-validated 2>/dev/null || true
git branch -D bus/cu2-approve-vote-on-cc1-sop-revision 2>/dev/null || true
git branch -D fix/ts-build-errors 2>/dev/null || true

# 2. Create branch
git checkout -b feat/mergeproof-validation-infra

# 3. Stage files
git add scripts/mergeproof_eval.py scripts/verify_claim.py
git add data/mergeproof_eval_v1.yaml
git add coordination/MERGEPROOF_CLAIMS.md
git add coordination/MERGEPROOF_PRODUCT_CLARIFICATION.md
git add monetization/EXPERIMENTS_MERGEPROOF.yaml
git add coordination/MERGEPROOF_VALIDATION_EXECUTION_PLAN.md

# 4. Commit
git commit -m "feat(MergeProof/P1): Implement V2 Validation Infrastructure

Completes infrastructure for 72-hour MergeProof Validation Sprint (H-EVAL).
Status: Infrastructure ready, core logic integration pending."

# 5. Push
git push origin feat/mergeproof-validation-infra

# 6. Create PR
gh pr create --title "feat(MergeProof/P1): Validation Infrastructure V2" --body "See: coordination/MERGEPROOF_VALIDATION_EXECUTION_PLAN.md"
```

---

## 🔴 Critical Blockers

1. **MergeProof core logic missing** - `scripts/mergeproof_eval.py` has stub
2. **Dataset too small** - Need ≥600 merge decisions (currently ~6)

---

## ✅ What Exists

- ✅ Claims file (`coordination/MERGEPROOF_CLAIMS.md`)
- ✅ Eval dataset structure (`data/mergeproof_eval_v1.yaml`)
- ✅ Eval harness (`scripts/mergeproof_eval.py`) - stub ready
- ✅ Claim verifier (`scripts/verify_claim.py`)
- ✅ Product clarification (resolves confusion)

---

## 📋 Next Steps After PR

1. Locate/build MergeProof core logic
2. Expand dataset to ≥600 decisions
3. Run local validation
4. Document metrics
5. Update claims with real numbers

---

## 📚 Full Plan

See: `coordination/MERGEPROOF_VALIDATION_EXECUTION_PLAN.md`

