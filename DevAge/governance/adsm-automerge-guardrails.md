# ADSM Automerge Guardrails & Labeling System

**Purpose:** Prevent regressions and ensure scientific rigor by automating promotion gates for ADSM phases.

**Enforcement:** GitHub Actions workflow `adsm-automerge-promotion.yml` automatically evaluates PRs against these criteria.

---

## Label-Based Promotion System

### Phase Progression Labels

| Label | Meaning | Automerge? | Requirements |
|-------|---------|-----------|--------------|
| `ADSM-H-COMPLETE` | Hypothesis (H) phase complete | ✅ **YES** | PR not draft, no conflicts, reviewers assigned |
| `ADSM-X-READY` | Execution (X) phase ready | ✅ **YES** | PR not draft, no conflicts, ≥1 commit |
| `ADSM-V-VALIDATED` | Validation (V) approved | ✅ **YES** | PR approved + no conflicts, statistical proof attached |
| No ADSM label | Development only | ❌ **MANUAL** | Must merge manually or add ADSM label |

---

## How to Trigger Automerge (By Phase)

### For Hypothesis (H) Phase PRs

**When:** PR introduces agent spec, experiment config, and research foundation

**Add label:** `ADSM-H-COMPLETE`

**Automerge conditions:**
- [ ] PR title contains "ADSM Hypothesis" or similar
- [ ] Not a draft
- [ ] No merge conflicts
- [ ] Reviewers assigned (default: `@teano-uTTu-9788`)
- [ ] Contains hypothesis statement with quantified success criteria
- [ ] Research foundation document included (≥500 lines for monetization agents)
- [ ] Experiment configuration file (YAML) with metrics and guardrails

**Example:**
```bash
# Label the PR for automerge
gh pr edit 2067 --add-label ADSM-H-COMPLETE
# → Workflow automatically enables automerge
```

### For Execution (X) Phase PRs

**When:** PR implements core tools/features required by hypothesis

**Add label:** `ADSM-X-READY`

**Automerge conditions:**
- [ ] PR title contains "Execution" or "Tool" or "/X"
- [ ] Not a draft
- [ ] No merge conflicts
- [ ] ≥ 1 commit with meaningful changes
- [ ] Code follows SOP (no hallucinations, real behavior tests)
- [ ] Guardrails are code-enforced (e.g., margin floor check in pricing calculator)

**Example:**
```bash
# Label the PR for automerge
gh pr edit 2075 --add-label ADSM-X-READY
# → Workflow automatically enables automerge
```

### For Validation (V) Phase PRs

**When:** PR contains statistical analysis proving hypothesis

**Add label:** `ADSM-V-VALIDATED`

**Automerge conditions (STRICT):**
- [ ] PR approved (≥1 review approval required)
- [ ] No merge conflicts
- [ ] Statistical proof attached (t-test, z-test, p-value < 0.05)
- [ ] Minimum sample size met (n ≥ 30)
- [ ] All success criteria quantified with actual numbers (not approximations)
- [ ] Evidence report included with exact metrics

**Example:**
```bash
# Label ONLY after manual approval
gh pr review 2100 --approve
gh pr edit 2100 --add-label ADSM-V-VALIDATED
# → Workflow automatically enables automerge
```

---

## Guardrails (Hard Failures Block Automerge)

### Structural Guardrails

✅ **MUST PASS** before automerge can trigger:

| Guardrail | Check | Action |
|-----------|-------|--------|
| **Not Draft** | `pr.draft == false` | If draft: Block automerge, request PR be marked ready |
| **No Conflicts** | `pr.mergeable == true && pr.mergeable_state == 'clean'` | If conflicts: Block until resolved |
| **Has Reviewers** | For H phase: `assigned_reviewers > 0` | If missing: Block until assigned |
| **Has Commits** | For X phase: `commit_count ≥ 1` | If no commits: Block (likely mistake) |

### Code Quality Guardrails

✅ **MUST PASS** before automerge (enforced by CI/CD):

| Guardrail | For Phases | Failure Action |
|-----------|-----------|----------------|
| **No Secrets in Code** | All | Reject commit (pre-commit hook) |
| **Real Tests Only** | X, V | Reject if mock data detected |
| **Behavior Tests** | X, V | Reject if only structure checks |
| **Minimum n=30** | V | Block V-phase merge |
| **p < 0.05** | V | Block V-phase merge |
| **Quantified Metrics** | V | Block if approximations used |

---

## Failsafe Mechanisms

### Mechanism 1: Dual-Gate Approval

**For critical phases (V):**
- Automerge label requires BOTH:
  1. Manual code review approval (`gh pr review --approve`)
  2. ADSM label addition (`--add-label ADSM-V-VALIDATED`)
- Prevents accidental merges

### Mechanism 2: Audit Trail Logging

**All automerge decisions logged with:**
- Timestamp (ISO 8601)
- PR number and title
- Author and labels
- Mergeable state
- Automerge decision (yes/no/pending)
- Reason code

**Logged to:**
- GitHub Actions logs (visible in workflow run)
- Audit comment on PR (CC'd to Team Bus #525)
- Future: Central audit table

### Mechanism 3: Merge Conflict Prevention

**Before automerge:**
1. Check `pr.mergeable == true`
2. Check `pr.mergeable_state == 'clean'` (not 'unstable' or 'blocked')
3. If not clean: Comment on PR with reason, disable automerge
4. Require manual intervention + sync with main

### Mechanism 4: Post-Merge Validation

**After merge completes:**
1. Verify commit was actually merged (check `main` branch commit history)
2. Post success comment to PR with:
   - Merge commit hash
   - Timestamp
   - Next phase instructions
3. Alert if merge failed unexpectedly

### Mechanism 5: Runaway Prevention (Timeout)

**If automerge gets stuck:**
1. Maximum automerge wait: 6 hours
2. After 6h: Send Slack alert to team
3. After 8h: Disable automerge, require manual review
4. Lock PR with comment explaining blockage

---

## Test Procedure: Validating Automerge

### Test 1: Hypothesis Phase Automerge

```bash
# Create test PR for H phase
git checkout -b test/h-automerge
echo "test hypothesis" > test.txt
git add test.txt
git commit -m "test(H): Hypothesis automerge test"
git push origin test/h-automerge

# Create PR
PR_NUM=$(gh pr create --base main --head test/h-automerge --title "test(H): ADSM Hypothesis test" --body "Testing H-phase automerge" --draft)

# Mark ready
gh pr ready $PR_NUM

# Add H label
gh pr edit $PR_NUM --add-label ADSM-H-COMPLETE

# Monitor workflow
gh run list --workflow adsm-automerge-promotion.yml --limit 1

# Verify automerge was enabled
gh pr view $PR_NUM --json autoMergeRequest
# Should show: "autoMergeRequest": { ... "mergeMethod": "SQUASH" ... }

# Check audit comment
gh pr view $PR_NUM --json comments | jq '.comments[] | select(.body | contains("Automerge"))'
```

### Test 2: Execution Phase Automerge

```bash
# Create test PR for X phase
git checkout -b test/x-automerge
echo "export function test() { return 42; }" > api/src/test.ts
git add api/src/test.ts
git commit -m "feat(X): Test execution phase"
git push origin test/x-automerge

# Create PR
PR_NUM=$(gh pr create --base main --head test/x-automerge --title "feat(X): ADSM Execution test" --body "Testing X-phase automerge")

# Add X label
gh pr edit $PR_NUM --add-label ADSM-X-READY

# Verify automerge
gh pr view $PR_NUM --json autoMergeRequest
```

### Test 3: Validation Phase Automerge (Strict)

```bash
# Approve first
gh pr review $PR_NUM --approve

# Add V label only after approval
gh pr edit $PR_NUM --add-label ADSM-V-VALIDATED

# Verify automerge
gh pr view $PR_NUM --json autoMergeRequest
```

---

## Debugging Automerge Failures

### If automerge is NOT enabled

**Check list:**
1. Is the PR labeled with `ADSM-H-COMPLETE`, `ADSM-X-READY`, or `ADSM-V-VALIDATED`?
   ```bash
   gh pr view <PR> --json labels
   ```

2. Is the PR a draft?
   ```bash
   gh pr view <PR> --json isDraft
   ```

3. Does the PR have merge conflicts?
   ```bash
   gh pr view <PR> --json mergeable,mergeableState
   ```

4. Did the workflow run?
   ```bash
   gh run list --workflow adsm-automerge-promotion.yml --limit 5
   gh run view <RUN_ID> --log
   ```

5. Check the audit comment on the PR:
   ```bash
   gh pr view <PR> --json comments | jq '.comments[] | select(.body | contains("Automerge"))'
   ```

### If automerge enabled but merge didn't happen

**Causes:**
- Required status checks are failing (CI, tests, etc.)
- Branch protection rules block the merge
- User doesn't have merge permissions
- Merge was blocked by manual override

**Debug:**
```bash
gh pr view <PR> --json statusCheckRollup,reviewDecision
gh pr view <PR> --json baseRefProtected
```

---

## Production Rollout Checklist

- [ ] Workflow file `.github/workflows/adsm-automerge-promotion.yml` committed and pushed
- [ ] Labels `ADSM-H-COMPLETE`, `ADSM-X-READY`, `ADSM-V-VALIDATED` created in GitHub
- [ ] All four guardrail mechanisms tested
- [ ] Audit logging verified (workflow logs appear + PR comments)
- [ ] Post-merge validation tested (commit verified in main)
- [ ] Team trained on label usage
- [ ] First real PR (H59 or H60) labeled and automerge confirmed
- [ ] Slack alerts configured (if applicable)
- [ ] Rollback plan documented (manual merge if automerge fails)

---

## Anti-Regression Measures

### Measure 1: No Automerge for Untested Code

**Rejection Criteria:**
- If code has only structure tests (e.g., import success), REJECT label application
- Only real behavior tests count
- Enforce via PR review policy

### Measure 2: Guardrail Code Commits

**Before automerge labels can be applied:**
- Guardrail enforcement must be code-committed
- Example: 40% margin floor check in `pricing-calculator-api.ts`
- Manual review confirms guardrails are actual checks, not comments

### Measure 3: Minimum Sample Size Locks V-Phase

**Validation phase automerge blocked until:**
- n ≥ 30 samples collected
- p-value < 0.05 confirmed
- Both written in PR description / evidence report

### Measure 4: Audit Trail Immutable

**All automerge decisions logged with:**
- Timestamp + timezone
- PR author + reviewer (if applicable)
- Reason code (H-COMPLETE, X-READY, V-VALIDATED)
- Decision outcome (enabled / blocked / pending)
- Merge commit hash (if merged)

Can be queried later for compliance/forensics.

---

## Next Steps

1. **Commit this guardrails document** to `DevAge/governance/`
2. **Create GitHub labels** via GitHub CLI or web interface
3. **Test the workflow** on a dummy PR
4. **Apply to H59/H60 PRs** that are already open
5. **Monitor first real automerge** and verify all safety mechanisms fire

**All of this ensures automerge never breaks the science again.**
