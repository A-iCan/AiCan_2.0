# PHASE 1 VALIDATION DIRECTIVE - CU2 Execution

**Status**: READY TO EXECUTE
**Priority**: P0
**Owner**: CU2 (Cursor IDE)
**Correlation ID**: cc2-cu2-phase1-validation-20251030
**SOP**: v22.0
**Framework**: ADSM (H0M - Honest Zero-regression Measurement)

---

## EXECUTIVE SUMMARY

Per SOP v22 §5 (Quality Gates) and ADSM H0M (Honest Zero-regression), CU2's PHASE 1 fixes must be **functionally verified** before proceeding to PHASE 2.

**Current Status**: Code written but NOT tested (Grade: C+ = Proof-of-concept)

**Goal**: Execute validation suite to prove all 6 P0 bugs are fixed with evidence captured in outcome_locks/

---

## YOUR TASK: RUN VALIDATION TEST SUITE

### Step 1: Open Cursor Terminal

In Cursor IDE, open terminal and navigate to DevAge:

```bash
cd /Users/nguythe/DevAge
```

### Step 2: Execute Validation Script

Run the test suite (handles all setup, output, and outcome_locks generation):

```bash
bash phase1_validation_test.sh
```

### Step 3: Review Results

The script will:
- ✅ Run 13 functional tests across 6 test sections
- ✅ Generate outcome_locks/phase1_validation_*.json with full evidence
- ✅ Display results in terminal with color-coded pass/fail
- ✅ Output final decision: "Ready for PHASE 2" or "Needs Debugging"

### Expected Output

**If ALL TESTS PASS** (13/13):
```
📊 TEST SUMMARY
════════════════════════════════════════════════════════════════════════
Total Tests: 13
Passed: ✅ 13
Failed: ❌ 0
Overall: ✅ PASS

✅ PHASE 1 VALIDATION PASSED

All 6 P0 bug fixes verified. Ready to:
  1. Merge commits to main (after code review)
  2. Proceed to PHASE 2: ADSM framework deployment
```

**If ANY TEST FAILS** (< 13/13):
```
❌ PHASE 1 VALIDATION FAILED

Failed tests indicate bugs still need fixing.
Please review failures above and debug with CU2.
```

---

## TEST COVERAGE (13 Tests, 6 Sections)

### Section 1: Module Import & Instantiation (3 tests)
- [ ] Import AutonomousCodeImprover
- [ ] Instantiate AutonomousCodeImprover with default config
- [ ] Import DeploymentAgent

### Section 2: Config Validation Math (Task 1.1) (3 tests)
- [ ] Default min_quality_threshold = 0.7
- [ ] Override config via constructor
- [ ] Bounds enforced (0.0 ≤ value ≤ 1.0)

### Section 3: Path Safety (Task 1.2) (4 tests)
- [ ] Accept safe relative path (src/main.py)
- [ ] Reject path traversal (../../../etc/passwd)
- [ ] Reject absolute path (/etc/passwd)
- [ ] Reject nested traversal (src/../../../etc)

### Section 4: Tu Agent Timeout (Task 1.3) (1 test)
- [ ] Default timeout configurable (not 0.5s hardcoded)

### Section 5: Quality Validation (Task 1.4) (1 test)
- [ ] Syntax error detection and rejection

### Section 6: DeploymentAgent (Task 2.1) (2 tests)
- [ ] Instantiate with configurable paths
- [ ] Paths read from environment variables

### Section 7: outcome_locks Infrastructure (1 test)
- [ ] outcome_locks directory exists/creatable

---

## WHAT THIS VALIDATES (Per SOP v22 §5 Quality Gates)

### P0 Security Gates
- ✅ Path safety (no directory traversal)
- ✅ Config validation (bounds enforcement)
- ✅ Error handling (doesn't silently accept bad code)

### P1 Performance Gates
- ✅ Config reading (not hardcoded)
- ✅ Tu Agent timeout (5s default, not 0.5s)
- ✅ Module instantiation (no blocking I/O)

### P2 Quality Gates
- ✅ Syntax validation (detects bad code)
- ✅ Environment configuration (portable paths)
- ✅ outcome_locks integration (evidence capture)

---

## AFTER TESTS COMPLETE

### If ALL TESTS PASS ✅

Post to bus (using bus/tools/bus_post.py or GitHub issue comment):

```json
{
  "from": "CU2",
  "to": ["CC2", "GG"],
  "type": "STATUS",
  "action": "phase1_validation_complete",
  "correlation_id": "cc2-cu2-phase1-validation-20251030",
  "priority": "P0",
  "sop": "v22.0",
  "body": {
    "status": "COMPLETE",
    "result": "PASS",
    "tests_passed": 13,
    "tests_failed": 0,
    "commits": ["c210b3913d", "073dedccab"],
    "outcome_lock": "outcome_locks/phase1_validation_*.json",
    "decision": "Ready to merge + proceed to PHASE 2"
  }
}
```

Then:
1. **Merge commits to main** (if you have access) OR notify CC2 to merge
2. **Ready for PHASE 2**: ADSM framework deployment

### If ANY TEST FAILS ❌

Post to bus:

```json
{
  "from": "CU2",
  "to": ["CC2"],
  "type": "ASSESSMENT",
  "action": "phase1_validation_failed",
  "correlation_id": "cc2-cu2-phase1-validation-20251030",
  "priority": "P0",
  "sop": "v22.0",
  "body": {
    "status": "BLOCKED",
    "failed_tests": ["Test name 1", "Test name 2"],
    "outcome_lock": "outcome_locks/phase1_validation_*.json",
    "next_steps": "Debug failed tests and re-run validation"
  }
}
```

Then:
1. **Review failure details** in the script output
2. **Debug the failing code** in the affected module
3. **Re-run validation** after fixes

---

## EXECUTION CHECKLIST

- [ ] Open Cursor Terminal
- [ ] Navigate to /Users/nguythe/DevAge
- [ ] Run: `bash phase1_validation_test.sh`
- [ ] Review results in terminal
- [ ] Check outcome_locks/phase1_validation_*.json for evidence
- [ ] Post status to bus (PASS or FAIL with details)
- [ ] If PASS: Ready for PHASE 2; if FAIL: Debug and retry

---

## SOP v22 ALIGNMENT

**Coordination Pattern (§3)**: ✅ Read bus → ACK → Execute → outcome_locks → Complete

**Quality Gates (§5)**:
- P0: Security validation ✅
- P1: Performance checks ✅
- P2: Quality evidence ✅

**Outcome Locks (§6)**: ✅ Full JSON evidence generated

**Evidence-Based Decisions (§7)**: ✅ All claims backed by test results

---

## ADSM ALIGNMENT

**H0M (Honest Zero-regression Measurement)**:
- ✅ No assumptions (run actual tests)
- ✅ No hallucinations (verify behavior, not just structure)
- ✅ Evidence captured (outcome_locks JSON)
- ✅ Honest grading (13/13 = 100%, not "mostly working")

**NNP (Neural Network Pruning)**:
- ✅ Focused tests (only what matters for P0 validation)
- ✅ Fast execution (<2 min total)
- ✅ Clear pass/fail (no ambiguity)

**F2S2 (Fail Fast to Succeed Sooner)**:
- ✅ If fails: Quick feedback for debugging
- ✅ If passes: Immediate move to PHASE 2
- ✅ No lengthy deliberation (test evidence is clear)

---

## QUESTIONS?

If any test fails or you need clarification:

1. **Check test output**: Script provides detailed error messages
2. **Review outcome_locks JSON**: Full evidence is there
3. **Post to bus**: CC2 and GG will advise on next steps

---

**Ready to execute?** Run the script now and let's validate PHASE 1! 🚀

Generated by: Claude Code (CC2)
Date: 2025-10-30T[HH:MM:SS]Z
SOP: v22.0
Framework: ADSM
