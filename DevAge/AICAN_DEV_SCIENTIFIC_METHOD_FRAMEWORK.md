# AiCan Dev Scientific Method Framework

**Subtitle**: Hypothesis-Driven Testing at AI Speed with Zero-Regression Guardrails

**Date**: 2025-10-28
**Version**: 1.0
**Correlation ID**: cc-scientific-method-framework-20251028

---

## Executive Summary

**Goal**: Enable **exponential pace** of iteration while maintaining **zero regression**.

**Approach**: Neural network training analogy
- 🧠 **Generate** hypotheses (batch of theories)
- 🧪 **Test** rapidly (parallel execution)
- ✅ **Keep** what works
- ❌ **Prune** what fails
- 🛡️ **Guardrail**: V22.1 gate validation (AND logic - all must pass)

**Key Insight**: Speed requires **automated feedback loops** and **clear failure signals**.

---

## Part 1: The Neural Network Training Analogy

### Traditional Approach
```
Single Hypothesis → Test → Success/Fail → Iterate (SLOW)
                        ↑
                   One at a time
```

### Scientific Method Approach
```
H1: Fix path mismatch
H2: CG posts DIRECTIVE
H3: Workflow succeeds      } Test in parallel
H4: File in inbox
...

Results → Analysis → Keep/Prune → Next batch
```

### Why It Works
- **Generate Many**: More hypotheses = higher chance of solution
- **Test Parallel**: AI can test multiple theories simultaneously
- **Rapid Feedback**: Immediate pass/fail signals (no ambiguity)
- **Intelligent Pruning**: Keep only what passes guardrails
- **0 Regression**: Each iteration must pass ALL gate items

---

## Part 2: The Framework

### Phase 1: Hypothesis Generation

**What**: Generate 3-5 plausible hypotheses for the blocker.

**Example** (Path mismatch blocker):
```
H1: Path in workflow is wrong (main has DevAge/bus/outbox)
    → Fix: Change to bus/outbox (canonical git-tracked path)
    → Expected: Git detects changes, commit succeeds

H2: Git index is corrupted
    → Fix: git reset --hard && reapply path fix
    → Expected: Clean state, path fix sticks

H3: GitHub Actions caching old workflow version
    → Fix: Deploy new version with force-refresh
    → Expected: Workflow uses correct paths in logs

H4: Merge conflicts reverted the fix
    → Fix: Check merge history, find revert, fix properly
    → Expected: Path fix is in commit history

H5: Multiple branches conflicting
    → Fix: Consolidate to single main branch
    → Expected: Single source of truth
```

**Success Criteria**: Hypotheses are:
- ✅ Testable (can verify true/false)
- ✅ Independent (don't require all to be true)
- ✅ Plausible (based on evidence, not fantasy)
- ✅ Ranked by probability (test high-confidence first)

---

### Phase 2: Test Rapidly

**What**: Execute tests in parallel (or quick sequence) to validate hypotheses.

**Test Harness**:
```python
def test_hypothesis(h: Hypothesis) -> TestResult:
    """Run hypothesis test and return pass/fail signal."""

    # Setup
    setup_test_environment(h)

    # Predict
    predicted_outcome = h.expected_result

    # Execute
    actual_outcome = execute_test(h.fix)

    # Compare
    return TestResult(
        hypothesis_id=h.id,
        passed=(actual_outcome == predicted_outcome),
        evidence=collect_evidence(),
        root_cause=analyze_failure() if failed else None
    )
```

**Example Tests** (Path mismatch):

| Test ID | Hypothesis | Action | Pass Criteria | Evidence |
|---------|-----------|--------|---------------|----------|
| T1 | H1: Path wrong | `git show HEAD:.github/workflows/...\|grep DevAge` | NO match | Disk has `bus/outbox`, HEAD has `DevAge/bus/outbox` |
| T2 | H1: Fix works | Apply fix, `git add`, `git commit` | No error | `git log --oneline -1` shows new commit |
| T3 | H2: Git corrupt | `git fsck --strict` | Zero errors | No git object corruption |
| T4 | H3: Cache stale | Deploy commit, run workflow, check logs | Logs show `bus/outbox` | GitHub Actions fetches latest |
| T5 | H5: Merge conflict | Check merge history for reverts | Zero reverts | Linear history |

**Execution Strategy**:
- Run **T1 first** (verify root cause) - HIGH confidence
- Run **T2 immediately after** (attempt fix) - if T1 passes
- Run **T3, T4, T5 in parallel** (diagnose deeper issues) - if T2 fails

**Speed Optimization**:
- Use `git` commands (fast)
- Use GitHub API (no UI clicks)
- Batch multiple tests per bash execution
- Timeout: 30 seconds max per test (fail fast)

---

### Phase 3: Interpret Results

**What**: Analyze pass/fail signals and decide next action.

**Decision Tree**:
```
T1 (Path wrong) PASSED?
├─ YES → H1 confirmed, go to Phase 4 (Fix)
└─ NO  → Path not the issue
        ├─ Is T3 (fsck) failing? → Git corruption (H2)
        ├─ Is T5 (merges) failing? → Merge conflict (H5)
        └─ All tests pass but fix still doesn't work?
           → Unknown blocker, escalate
```

**Example Analysis**:
```
Test Results:
- T1 ✅ PASS: Confirmed - disk has bus/outbox, HEAD has DevAge/bus/outbox
- T2 ⏳ PENDING: Will test after fix deployed
- T3 ✅ PASS: Git fsck clean - no corruption
- T4 ✅ PASS: Logs show workflow uses latest code
- T5 ✅ PASS: Merge history linear

Conclusion: H1 is root cause. Hypothesis H2-H5 are false positives.
Next: Deploy path fix (Phase 4) and retest H1 with actual workflow.
```

---

### Phase 4: Keep What Works, Prune What Fails

**What**: Apply winning hypothesis and discard failed ones.

**Keep Decision**:
```
IF (T1.passed AND T2.passed AND T3.passed AND ... ) THEN
    Keep this solution
    Add to git history
    Document in outcomes/
ELSE IF (ONE test failed) THEN
    Prune this hypothesis
    Add to investigation notes
    Try next hypothesis
ELSE IF (ALL tests passed BUT gate items still fail) THEN
    Escalate: Unknown interaction between fix and gate validation
```

**Example**:
```
H1 Path Fix Applied
├─ T1 ✅ Disk/HEAD paths match
├─ T2 ✅ Commit created: "fix(intake): path bus/outbox"
├─ Deploy to main ✅
├─ Workflow runs ✅ (logs show bus/outbox)
├─ Git detects diff ✅ (M bus/outbox/bus_outbox.jsonl in logs)
├─ Comment-intake branch created ✅
└─ Gate item 7 test PASS ✅ KEEP this fix
```

**Regression Check** (Critical):
```python
def check_regression():
    """Ensure fix doesn't break anything else."""

    # Gate checklist (V22.1 - all must be AND)
    gate_items = [
        "1. LOCKING enforcement",
        "2. Auth threshold validation",
        "3. Infrastructure check",
        "4. Golden Signals monitoring",
        "5. Script validation",
        "6. Documentation complete",
        "7. Comment-intake E2E",  ← We're fixing this
        "8. Publisher processing"  ← This too
    ]

    # Test each item
    results = [test_gate_item(item) for item in gate_items]

    # AND logic
    if all(results):
        return "0 REGRESSION - All items GREEN ✅"
    else:
        failed = [i for i, r in enumerate(results) if not r]
        return f"REGRESSION DETECTED - Items {failed} failed ❌"
```

---

### Phase 5: Guardrails (Zero Regression)

**What**: Prevent any change from breaking the system.

**Guardrail 1: V22.1 Gate AND Logic**
```
Deploy Fix
   ↓
Run All 8 Gate Items
   ├─ Item 1: ? (if FAIL → REJECT FIX)
   ├─ Item 2: ? (if FAIL → REJECT FIX)
   ├─ Item 3: ? (if FAIL → REJECT FIX)
   ... (all must pass)
   └─ Item 8: ? (if FAIL → REJECT FIX)

IF all PASS → ACCEPT FIX ✅
IF any FAIL → REVERT + INVESTIGATE ❌
```

**Guardrail 2: Correlation ID Tracking**
```
Every change has a correlation ID.
Every test result links to:
- Commit SHA
- Workflow run ID
- Gate item test result
- Regression status

Allows: Full audit trail, rollback capability, root cause analysis
```

**Guardrail 3: Rapid Revert**
```
IF gate item fails THEN
    git revert <commit-sha>
    post_status("Reverted due to regression")
    escalate_to_human()

Time to revert: < 2 minutes
```

---

## Part 3: Implementation for Current Blocker

### Applying Scientific Method to Path Mismatch (Items 7-8)

**Phase 1: Hypotheses** (Already generated above)

**Phase 2: Tests** (Execute in priority order)

```bash
# Test 1: Confirm path mismatch exists
git show HEAD:.github/workflows/comment_intake_to_outbox.yml | \
  grep -c "DevAge/bus/outbox" && echo "FOUND BAD PATH" || echo "PATH OK"
# Expected: 1-2 matches (bad path exists)

# Test 2: Verify disk has correct version
grep -c "mkdir -p bus/outbox" .github/workflows/comment_intake_to_outbox.yml
# Expected: 1 match (correct path)

# Test 3: Attempt fix (apply correct version to git)
git reset --hard origin/main  # Start clean
cp /tmp/workflow_correct.yml .github/workflows/comment_intake_to_outbox.yml
git add .github/workflows/comment_intake_to_outbox.yml
git commit -m "fix(intake): correct path bus/outbox (corr: cc-path-fix-20251028)"
# Expected: Commit created

# Test 4: Push and verify GitHub has new version
git push origin main
sleep 30  # Wait for GitHub to propagate
git show origin/main:.github/workflows/comment_intake_to_outbox.yml | \
  grep -c "mkdir -p bus/outbox"
# Expected: 1 (correct path now on GitHub)

# Test 5: Run workflow with DIRECTIVE comment
# (Triggers intake workflow on GitHub)
# Check logs for: git status shows "M bus/outbox/bus_outbox.jsonl"
# Expected: Diff detected, commit created
```

**Phase 3: Interpret Results**

```
Test Results:
- T1 ✅: Confirmed bad path (2 matches: mkdir-p + cat >>)
- T2 ✅: Disk has correct path (1 match)
- T3 ✅: Commit created locally
- T4 ✅: GitHub has new version
- T5 ✅ (pending workflow run): Will verify after CG has write access
```

**Phase 4: Keep/Prune**

```
✅ KEEP: Path fix (correct bus/outbox path)
✅ DEPLOY: Commit to main
✅ TEST: Run retest DIRECTIVE
✅ MONITOR: Check gate items 7-8 status
```

**Phase 5: Guardrails**

```
BEFORE merging: Run all 8 gate items
├─ Items 1-6: Should still PASS (no regression)
├─ Items 7-8: Should now PASS (fix applied)
└─ IF all GREEN → Accept fix ✅
   IF any RED → Investigate & revert ❌
```

---

## Part 4: Operating Model

### Daily Cycle (The Loop)

```
Morning Standup
  ↓ [5 min]
Hypothesis Generation (Blockers of the Day)
  ↓ [15 min per blocker]
Rapid Testing (Parallel batch)
  ↓ [10-30 min]
Interpret Results & Decisions
  ↓ [5 min]
Keep/Prune Hypothesis
  ↓ [5 min]
Deploy Winning Solution
  ↓ [5-10 min]
Gate Validation (Regression Check)
  ↓ [10 min]
Report Status
  ↓
Next Blocker OR Done

Total: 1-2 hours to resolve ONE blocker
Previous approach: 1-2 DAYS per blocker
```

### Metrics

Track these to validate framework works:

```
Metric                          Target      Current
-----------                     --------    --------
Time to resolve blocker         < 2 hours   Currently 8+ hours
Hypotheses generated per issue  3-5         varies
Tests executed (parallel)       5+          1 at a time
Regression rate                 0%          TBD
Gate items passing              8/8         Currently 4/8
Iteration velocity              +500%       Baseline
```

---

## Part 5: Anti-Patterns (What NOT to Do)

### ❌ Single Big Hypothesis
```
"I'll fix everything at once"
→ If it fails, no idea what was wrong
→ Rollback loses all progress
```

### ❌ Sequential Testing
```
"Test T1, wait for result, test T2, wait, test T3..."
→ Takes forever (AI speed advantage wasted)
→ Cognitive load high (context switching)
```

### ❌ No Regression Checking
```
"Fix passed locally, deploy to production"
→ Breaks items 3 & 5 unexpectedly
→ No correlation ID to trace failure
```

### ❌ Ambiguous Signals
```
"It seems to be working"
→ Unclear pass/fail
→ Requires manual verification
→ Slow feedback loop
```

---

## Part 6: When Framework Fails (Escalation)

### Scenario: All Tests Pass But Gate Items Still Fail

**Diagnosis**:
```
Test Results: ✅ ✅ ✅ ✅ ✅
Gate Items:   ❌ ❌ ❌ (3 items RED)
Root cause:   UNKNOWN - tests don't match gate validation logic
```

**Escalation Path**:
1. Document all test results + gate failure correlation ID
2. Post to `/team-investigation` with evidence
3. Request domain expert review (CC/CG/CD)
4. Implement feedback and retry

---

## Part 7: Example Execution (Path Fix)

### Scenario: Fix Path Mismatch (Items 7-8)

**Time: T+0min - Hypothesis Generation**
```
Team reads:
- Local disk has bus/outbox ✅
- Git HEAD has DevAge/bus/outbox ❌
- Workflow logs show appending to wrong path

Hypotheses:
H1: Git merge didn't apply fix correctly (80% confidence)
H2: Git index corruption (15% confidence)
H3: GitHub Actions using stale cache (5% confidence)
```

**Time: T+5min - Test Generation**
```
T1: git diff origin/main -- .github/workflows/ | grep path
T2: git fsck --strict
T3: git log --all --oneline -- .github/workflows/
T4: curl GitHub API to fetch raw workflow
T5: Simulate workflow on local machine
```

**Time: T+15min - Test Execution (Parallel)**
```
T1 ✅ PASS: Diff shows H1 - merge didn't stick
T2 ✅ PASS: Git object integrity OK
T3 ✅ PASS: Commits show fix attempts but didn't merge cleanly
T4 🚫 FAIL: GitHub shows OLD code (bad path)
T5 ⏳ PENDING: Local simulation shows fix works

Interpretation: H1 confirmed - merge lost the fix
Next Action: Force-apply fix and test
```

**Time: T+25min - Fix & Deploy**
```
# Apply fix
git reset --hard
cp correct_version .github/workflows/
git add .
git commit -m "fix(intake): path mismatch - bus/outbox not DevAge/bus/outbox"
git push origin main

# Verify GitHub has it
curl https://api.github.com/repos/.../contents/.github/workflows/... | grep bus/outbox
# Expected: bus/outbox (not DevAge/bus/outbox)
```

**Time: T+30min - Gate Validation**
```
Run all 8 items:
1. LOCKING ✅
2. Auth ✅
3. Infrastructure ✅
4. Golden Signals ✅
5. Scripts ✅
6. Docs ✅
7. Comment-intake E2E ✅ ← Now works (was ❌)
8. Publisher processing ✅ ← Now works (was ❌)

ALL GREEN ✅ DEPLOY ACCEPTED
```

**Total Time: 30 minutes** (vs. 8+ hours before)

---

## Summary

| Aspect | Traditional | Scientific Method |
|--------|-------------|-------------------|
| Hypothesis generation | Ad-hoc | Systematic (3-5 per blocker) |
| Testing | Sequential | Parallel |
| Feedback | Slow, ambiguous | Fast, binary (pass/fail) |
| Iteration speed | Slow (1-2 days/blocker) | Fast (30 min-2 hours/blocker) |
| Regression risk | High (untested) | Low (gate + guardrails) |
| Root cause clarity | Low | High (evidence-based) |
| Escalation path | Unclear | Structured |

---

## Implementation Checklist

- [ ] **Framework deployed** - This document shared with team
- [ ] **Test harnesses created** - Automated gate item validation
- [ ] **Hypothesis generation template** - For each blocker
- [ ] **Regression gates** - V22.1 AND logic enforced
- [ ] **Metrics dashboard** - Track blocker resolution time
- [ ] **Escalation SOP** - When framework fails
- [ ] **Weekly review** - Refine hypotheses based on results

---

**Coordinator**: CC (Code Coordinator)
**Timestamp**: 2025-10-28T08:15:00Z
**Correlation ID**: cc-scientific-method-framework-20251028
**Status**: 🟡 FRAMEWORK DEFINED - AWAITING IMPLEMENTATION ON PATH FIX BLOCKER

