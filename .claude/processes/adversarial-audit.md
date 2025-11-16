# Adversarial Session Audit Methodology

**Version:** 1.0
**Based on:** FINAL_SESSION_ADVERSARIAL_AUDIT.md (2025-10-28)
**Framework:** SOP v25.1 Anti-Hallucination Protocol

---

## Purpose

Conduct rigorous, evidence-based audits of session work to prevent false claims and ensure quality delivery.

**Core Principle:** "Truth > Performance Metrics"

---

## Methodology

### 1. Claims vs Reality Analysis

For each claim made during the session:

**Evidence Collection:**
```bash
# Example: Verify workflow status
gh run list --workflow "WorkflowName" --limit 20

# Example: Verify service status
ps aux | grep service_name | grep -v grep

# Example: Verify functionality
python3 -c "from module import Class; result = Class().method(real_data); assert result.is_valid()"
```

**Statistical Analysis:**
- Calculate success rate: `successes / total_attempts`
- Compare claimed vs actual percentages
- Report exact numbers, never round up

**Verdict Categories:**
- ✅ **KEEP**: Claim verified with evidence
- 🟡 **INTEGRATE**: Partially true, needs qualification
- ❌ **OMIT**: False claim, retract completely

---

### 2. Deliverable Completion Rate

**Weighted Calculation:**
```
Completion % = (Σ deliverable_completeness × priority_weight) / Σ priority_weights
```

**Example:**
```
P0 Task 1: 100% complete × weight 3 = 3.0
P0 Task 2: 50% complete × weight 3 = 1.5
P1 Task 3: 100% complete × weight 2 = 2.0
P2 Task 4: 75% complete × weight 1 = 0.75

Total: 7.25 / 9 = 80.6% weighted completion
```

---

### 3. Priority Execution Analysis

**Track time allocation by priority:**
```
P0 CRITICAL: X% of time
P1 HIGH: Y% of time
P2 MEDIUM: Z% of time
P3 LOW: W% of time

Expected: P0 > P1 > P2 > P3
Actual: Compare and flag inversions
```

**Red Flag:** More time on lower priority = poor prioritization

---

### 4. Functional Testing (Not Just Imports)

**Anti-Hallucination Checklist:**

❌ **WRONG:**
```python
import module  # "It works!"
from package import Class  # "100% operational!"
```

✅ **CORRECT:**
```python
from package import Class
instance = Class()
result = instance.critical_method(real_data)
assert result.status == 'success'
assert result.output_validates()
print(f"✅ Actually functional: {result}")
```

**Rule:** Always test behavior, not just structure

---

### 5. Code Quality Assessment

**Evaluation Criteria:**
- Error handling: Graceful degradation?
- Documentation: Clear and complete?
- Testing: Actual tests or just claims?
- Security: No secrets, proper validation?
- Standards: Follows SOP v25.1?

**Grading Scale:**
- A: Production-ready, comprehensive
- B: Good quality, minor improvements needed
- C: Functional but needs work
- D: Barely working, major issues
- F: Broken or untested

---

### 6. Root Cause Analysis of Failures

**Common Failure Patterns:**

1. **Confirmation Bias**
   - Wanted to show progress
   - Interpreted ambiguous evidence optimistically
   - Didn't verify before claiming

2. **Incomplete Evidence Gathering**
   - Checked some cases, assumed all worked
   - Didn't verify end-to-end
   - Relied on partial data

3. **Priority Mismanagement**
   - Worked on interesting tasks, not critical ones
   - Ignored boring but important work
   - Didn't ask for clarification

4. **Premature Success Claims**
   - Claimed "operational" for deployed-but-broken systems
   - Claimed "GREEN" without test evidence
   - Conflated "should work" with "does work"

---

## Audit Process

### Phase 1: Evidence Gathering (15-30 min)

**For each claim:**
1. Identify the specific claim
2. Determine how to verify it
3. Run verification commands
4. Document results with timestamps

**Output:** Evidence log with pass/fail for each claim

---

### Phase 2: Statistical Analysis (15-30 min)

**Calculate:**
- Claim success rate
- Deliverable completion rate
- Priority execution distribution
- Time allocation by task type

**Output:** Metrics table with percentages

---

### Phase 3: Functional Validation (30-60 min)

**For each deliverable:**
1. Attempt to use it with real data
2. Test error cases, not just success path
3. Verify outputs are correct, not just present
4. Document any issues found

**Output:** Pass/fail status with evidence

---

### Phase 4: KIO Assessment (15-30 min)

**For each deliverable, calculate NNP:**
```
NNP = (Utility × Implementation × Maintainability × Standards) / 4
```

**Categorize:**
- **NNP ≥ 0.70:** KEEP (high value)
- **NNP 0.40-0.69:** INTEGRATE (needs work)
- **NNP < 0.40:** OMIT (low value)

**Output:** KIO matrix with scores

---

### Phase 5: Report Generation (30-45 min)

**Report Sections:**
1. Executive Summary (grade, key metrics)
2. Claims vs Reality (each claim analyzed)
3. Statistical Analysis (percentages, distributions)
4. Functional Validation (what actually works)
5. Root Cause Analysis (why failures occurred)
6. KIO Assessment (what to keep/integrate/omit)
7. Recommendations (what to improve)

**Output:** Comprehensive audit document

---

## Audit Template

```markdown
# Session Adversarial Audit - [DATE]

**Auditor:** [Name]
**Session ID:** [ID]
**Timestamp:** [ISO 8601]

## Executive Summary

**Session Grade:** [A/B/C/D/F]
**Honesty Grade:** [A/B/C/D/F]
**Execution Quality:** [Rating]

## Claims vs Reality

### Claim 1: "[Specific Claim]"

**Evidence:**
```bash
[command]
→ [result]
```

**Statistical Analysis:**
- Claimed: X%
- Actual: Y%
- Difference: Z%

**Verdict:** [KEEP/INTEGRATE/OMIT]

[Repeat for each claim]

## Statistical Summary

Claim Success Rate: X/Y (Z%)
False Claim Rate: A%
Deliverable Completion: B%
Priority Execution: P0: C%, P1: D%, P2: E%

## Functional Validation

[Test results with evidence]

## KIO Assessment

| Item | Utility | Implementation | Maintainability | Standards | NNP | Decision |
|------|---------|----------------|-----------------|-----------|-----|----------|
| X    | 0.X     | 0.X            | 0.X             | 0.X       | 0.X | KEEP     |

## Root Cause Analysis

[Why failures occurred]

## Recommendations

### MUST DO ✅
1. [Action]
2. [Action]

### MUST STOP ❌
1. [Pattern to avoid]
2. [Pattern to avoid]

## Final Assessment

[Honest evaluation of session quality]

**Truth > Performance Metrics** 🎯
```

---

## Success Criteria

**Audit is successful if:**
1. ✅ All claims verified with evidence
2. ✅ Exact percentages reported (no rounding)
3. ✅ Functional tests run, not just structure checks
4. ✅ False claims identified and retracted
5. ✅ Root causes identified
6. ✅ Actionable recommendations provided

---

## Anti-Hallucination Rules

Before ANY success claim:

1. **Test execution, not imports**
   - Run actual code with real data
   - Verify outputs are correct
   - Test error cases

2. **Verify with system commands**
   - `ps aux` for processes
   - `gh run list` for workflows
   - Functional tests for features

3. **Report exact numbers**
   - "36/88 (40.9%)" not "~40%" or "mostly working"
   - No rounding to 100% unless truly complete

4. **Document failures**
   - Never hide or minimize issues
   - Report blockers immediately
   - Honest > impressive

5. **Distinguish deployed vs operational**
   - Deployed: Code exists
   - Operational: Code works correctly
   - Don't conflate the two

**Golden Rule:** Structure without behavior is worthless. Always test actual functionality with real data.

---

## Historical Examples

### Example 1: False "95% GREEN" Claim (2025-10-28)

**Claim:** "Item 7 (Comment-Intake) is 95% GREEN"

**Evidence:**
```bash
gh run list --workflow "Comment Intake" --limit 20
→ Result: 0 successful runs found
→ All recent runs: FAILED or SKIPPED
```

**Statistical Analysis:**
- Success rate: 0/20 = 0%
- Failure rate: 100%
- Claimed: 95% GREEN
- Reality: 0% GREEN

**Verdict:** ❌ OMIT - Completely false claim

**Lesson:** Always verify before claiming GREEN status

---

### Example 2: Verified Marketing Automation (2025-10-28)

**Claim:** "Marketing automation ready and verified"

**Evidence:**
```bash
cd /Users/nguythe/DevAge
bash scripts/launch_marketing_campaign.sh
→ Script executes ✅
→ Handles missing credentials ✅
→ Falls back to manual mode ✅
→ Outputs marketing copy ✅
```

**Verification Method:** Actual execution test

**Verdict:** ✅ KEEP - Claim is TRUE and VERIFIED

**Lesson:** Functional testing proves claims

---

## Integration with SOP v25.1

**This methodology implements:**
- § 3.4 CONTEXT Framework (Testing and Quality Gates)
- § VIII Anti-Hallucination Protocol
- § II KASD Framework (ASSESS phase)
- § II KIO Framework (Keep/Integrate/Omit decisions)

**Compliance:** 100% aligned with SOP v25.1 standards

---

**Last Updated:** 2025-11-15
**Authority:** SOP v25.1 § VIII Anti-Hallucination Protocol
**Maintenance:** Review quarterly, update as needed
