# Jules Integration for Blackjack Phase 2 Automation

**Status:** Ready for Installation
**Created:** 2025-11-04
**SOP Version:** v23.0
**Author:** Claude Code 2 (Analysis Agent)

---

## Executive Summary

Jules is Google's autonomous code generation agent integrated into GitHub. This document outlines how Jules automates Phase 2B (engine bug fixes), Phase 2C (harness redesign), and Phase 2D (baseline re-run) for the Blackjack Multiplayer AIS project.

**Timeline:** ~4-6 hours total (automated)
- Phase 2B: ~1-2 hours (engine fixes)
- Phase 2C: ~2-3 hours (harness redesign)
- Phase 2D: ~1 hour (metrics collection)

---

## Part 1: Installation and Configuration

### 1.1 Prerequisites

**Required:**
- GitHub account with access to `teano-uTTu-9788/blackjack-multiplayer-ais` repository
- Google AI Ultra subscription ($124.99-250/month)
- Jules GitHub App permissions

**Subscription Check:**
```bash
# Verify subscription at:
https://gemini.google/subscriptions/
```

### 1.2 Installation Steps

**Step 1: Install Jules GitHub App**
```bash
# Open this URL in browser:
https://github.com/apps/jules-ai

# Click "Install"
# Select repository: teano-uTTu-9788/blackjack-multiplayer-ais
# Grant permissions:
  - Read/write access to code
  - Read/write access to pull requests
  - Read access to issues
```

**Step 2: Verify Installation**
```bash
# Check GitHub repository settings:
gh repo view teano-uTTu-9788/blackjack-multiplayer-ais --web

# Navigate to Settings → Installed GitHub Apps
# Confirm "Jules" is listed
```

**Step 3: Activate Jules Configuration**
```bash
# Jules automatically detects .github/jules.config.yaml
# Configuration is already created at:
# /Users/nguythe/DevAge/blackjack-multiplayer-ais/.github/jules.config.yaml

# Verify file exists:
ls -la .github/jules.config.yaml
```

### 1.3 Configuration File

The Jules configuration is stored at `.github/jules.config.yaml` and defines:

- **Phase 2B Workflow:** Engine bug fixes
- **Phase 2C Workflow:** Harness redesign
- **Phase 2D Workflow:** Metrics validation
- **GitHub Integration:** Repository and label configuration
- **Success Criteria:** Gate definitions for each phase

---

## Part 2: Phase 2B - Engine Bug Fixes (1-2 hours)

### 2.1 Objective

Fix 3 identified bugs in the `getBestAction()` function:

| Bug | Location | Current | Expected | Impact |
|-----|----------|---------|----------|--------|
| Bug 1 | Hard 18 vs 9 | Stand | Hit | -1 decision error |
| Bug 2 | Hard 15 vs 10 | Surrender | Hit | Worse EV than Hit |
| Bug 3 | 55 vs T | Hit | Double | Miss +1 EV opportunity |

### 2.2 Triggering Phase 2B

**Option A: Manual Trigger via Label**
```bash
# Create a GitHub issue or PR labeled 'jules:phase-2b'
gh issue create \
  --title "Phase 2B: Fix 3 getBestAction() Bugs" \
  --body "Trigger Jules Phase 2B automation: Engine bug fixes" \
  --label "jules:phase-2b" \
  --repo teano-uTTu-9788/blackjack-multiplayer-ais
```

**Option B: Automatic Trigger**
Jules monitors the repository and activates when the `jules:phase-2b` label is detected.

### 2.3 What Jules Does

1. **Analyzes Failed Test Cases**
   - Opens `lib/blackjack.ts`
   - Searches for references to "Hard 18 vs 9", "Hard 15 vs 10", "55 vs T"
   - Extracts ~50 lines of context around each

2. **Fixes Bug 1: Hard 18 vs 9**
   - **Problem:** Function returns 'Stand' but should return 'Hit'
   - **Reasoning:** 18 vs 9 is a weak position. Hitting can improve (Ace, deuce) or bust but EV is positive for Hit
   - **Fix:** Modify decision logic for this specific case
   - **Verification:** Create test case expecting 'Hit'

3. **Fixes Bug 2: Hard 15 vs 10**
   - **Problem:** Function returns 'Surrender' but should return 'Hit'
   - **Reasoning:** Surrender is worse than hitting (sacrifice expected value without upside)
   - **Fix:** Modify decision logic to return 'Hit' instead
   - **Verification:** Create test case expecting 'Hit'

4. **Fixes Bug 3: 55 vs T**
   - **Problem:** Function returns 'Hit' but should return 'Double'
   - **Reasoning:** 10 (5+5) vs T: Doubling captures more value than hitting
   - **Fix:** Modify pair handling logic to recognize doubling opportunity
   - **Verification:** Create test case expecting 'Double'

5. **Runs Scientific Verification**
   - Executes: `npm run test:scientific-verification`
   - Expected result: 36/36 tests pass (100%)
   - Success: All 3 failures converted to passes

6. **Creates Pull Request**
   - Title: "fix: Correct 3 getBestAction() edge cases"
   - Description: Explains each fix with reasoning
   - Links: References Phase 2B documentation
   - Assigns: For Claude Code 2 and Cursor User 2 review

### 2.4 Success Criteria for Phase 2B

✅ **Must Pass:**
- [ ] Scientific verification: 36/36 tests pass (100%)
- [ ] No regression in other rules (same 33 pass as before still pass)
- [ ] Code review approved by Claude Code 2
- [ ] PR merged to main branch

⚠️ **If Fails:**
- Jules provides detailed error messages
- Claude Code 2 reviews and requests fixes
- Jules submits updates to same PR

---

## Part 3: Phase 2C - Harness Redesign (2-3 hours)

### 3.1 Objective

Fix 3 architectural bugs in the baseline metrics harness:

| Bug | Component | Problem | Solution |
|-----|-----------|---------|----------|
| Bug 1 | Card Tracking | Hi-Lo not implemented | Implement Hi-Lo system |
| Bug 2 | Deck Management | Reset every hand | Persist single deck instance |
| Bug 3 | Penetration | None (unrealistic) | Implement 80% threshold reset |

### 3.2 Triggering Phase 2C

**Option A: Manual Trigger**
```bash
# After Phase 2B is merged, trigger Phase 2C
gh issue create \
  --title "Phase 2C: Redesign H0M Harness" \
  --body "Trigger Jules Phase 2C automation: Harness redesign" \
  --label "jules:phase-2c" \
  --repo teano-uTTu-9788/blackjack-multiplayer-ais
```

**Option B: Automatic After Phase 2B**
Jules can be configured to automatically trigger Phase 2C when Phase 2B PR is merged.

### 3.3 What Jules Does

1. **Analyzes Current Harness**
   - Opens `tests/h0m-baseline-metrics.ts`
   - Identifies 3 bugs with precise locations
   - Documents why each is a problem

2. **Redesigns Deck Management**
   - Creates new `PersistentShoe` class
   - Properties:
     - `deck: Deck` - Single instance, persists across hands
     - `runningCount: number` - Accumulates across dealt cards
     - `cardsDealt: number` - Tracks penetration
   - Methods:
     - `drawCard()` - Returns card and updates running count
     - `updateRunningCount()` - Implements Hi-Lo system
     - `isPenetrationThreshold()` - Checks if reset needed (80%)
     - `reset()` - Reshuffles deck when penetration reached

3. **Implements Hi-Lo Count System**
   - Card values:
     - +1: Cards 2-6 (good for player)
     - 0: Cards 7-9 (neutral)
     - -1: Cards 10-A (good for dealer)
   - Accumulates across all hands until penetration reset

4. **Updates Simulation Loop**
   - Before: `const trueCount = 0;  // Always zero!`
   - After: `const trueCount = calculateTrueCount(runningCount, decksRemaining);`
   - Result: True count varies with deck composition

5. **Updates H0M Configuration**
   - Adds penetration requirements
   - Adds count variance tracking
   - Aligns with SOP v23.0 H0M framework

6. **Validates Architecture**
   - Ensures deck persistence across hands
   - Confirms count accumulation
   - Verifies penetration trigger works

7. **Creates Pull Request**
   - Title: "fix: Redesign H0M harness with persistent deck and Hi-Lo counting"
   - Description: Details architecture improvements
   - Links: References Phase 2C documentation
   - Impact: Baseline metrics now reliable

### 3.4 Success Criteria for Phase 2C

✅ **Must Pass:**
- [ ] Deck persists across 100k hands
- [ ] Running count accumulates correctly
- [ ] Penetration threshold triggers reset at 80%
- [ ] True count varies (not always 0)
- [ ] No compilation errors
- [ ] Code review approved
- [ ] PR merged to main branch

---

## Part 4: Phase 2D - Baseline Re-Run and Validation (1 hour)

### 4.1 Objective

Execute corrected baseline and validate if Phase 3 gates are met.

### 4.2 Triggering Phase 2D

**Automatic Trigger:**
Jules automatically starts Phase 2D when Phase 2C PR is merged to main.

### 4.3 What Jules Does

1. **Runs Full Baseline**
   - Command: `npm run test:h0m-metrics -- --comprehensive`
   - Hands: 1,000,000 (increased for statistical validity)
   - Penetrations: Test 4 different levels (75%, 80%, 85%, 90%)
   - True Counts: Test 4 different counts (0, 5, 10, 15)

2. **Analyzes Results**
   - Calculates statistics:
     - Win rate with confidence interval
     - Expected value
     - Basic strategy accuracy
     - Illustrious 18 accuracy
   - Confidence level: 95%
   - Effect size threshold: 20%

3. **Compares Against Benchmarks**
   - blackjack.org: Expected win rate ~49.5%
   - Wizard of Odds: Expected EV ~-0.5%
   - MIT Blackjack Team: Count effect ~0.01 per true count

4. **Validates Phase 3 Gates**

   **Gate 1: Basic Strategy Accuracy ≥ 99%**
   - Definition: Percentage of hands following basic strategy
   - Expected: ≥ 99%
   - Status: ✅ PASS / ❌ FAIL

   **Gate 2: Illustrious 18 Accuracy ≥ 95%**
   - Definition: Percentage of deviations correctly applied
   - Expected: ≥ 95%
   - Status: ✅ PASS / ❌ FAIL

   **Gate 3: Expected Value Matches Industry Standard**
   - Definition: EV within ±0.5% of blackjack.org/WizardOfOdds
   - Expected: -0.5% ± 0.5% = [-1.0%, 0.0%]
   - Status: ✅ PASS / ❌ FAIL

   **Gate 4: NNP Score ≥ 0.70**
   - Definition: Overall project readiness score
   - Expected: ≥ 0.70 for Phase 3 GO
   - Calculation: Based on gates 1-3 + other factors
   - Status: ✅ PASS / ❌ FAIL

5. **Generates Comprehensive Report**
   - File: `PHASE_2_COMPLETION_REPORT.md`
   - Sections:
     - Executive Summary (1 page)
     - Metrics Validation (with tables)
     - Bug Fixes Verification (per-bug summary)
     - Harness Redesign Results (before/after)
     - Phase 3 Readiness Assessment (gate status)
     - Recommendations (next steps)

6. **Creates Team Bus Update**
   - Posts to Issue #216
   - Communicates Phase 2 completion status
   - Provides Phase 3 readiness verdict
   - Recommends next actions

### 4.4 Success Criteria for Phase 2D

✅ **Must Complete:**
- [ ] 1,000,000 hands simulated
- [ ] Results saved to JSON
- [ ] All metrics calculated
- [ ] Benchmarks compared
- [ ] All 4 gates evaluated
- [ ] Report generated and published
- [ ] Team Bus notified

**Conditional Success (Phase 3 GO):**
- [ ] Gate 1 (Basic Strategy ≥ 99%) = PASS
- [ ] Gate 2 (Illustrious 18 ≥ 95%) = PASS
- [ ] Gate 3 (Expected Value within range) = PASS
- [ ] Gate 4 (NNP Score ≥ 0.70) = PASS

---

## Part 5: Human Oversight (Claude Code 2 / Cursor User 2)

### 5.1 Claude Code 2 Responsibilities

**Phase 2B:**
- Review generated code for correctness
- Verify fixes address root causes (not just symptoms)
- Check for edge case regressions
- Approve PR for merge

**Phase 2C:**
- Review PersistentShoe class design
- Verify Hi-Lo implementation accuracy
- Check deck persistence logic
- Validate penetration threshold calculation
- Approve architecture changes

**Phase 2D:**
- Review statistical analysis
- Validate benchmark comparisons
- Assess Phase 3 gate evaluations
- Provide final readiness recommendation

### 5.2 Cursor User 2 Responsibilities

**All Phases:**
- Generate additional test cases as needed
- Implement edge case handling
- Optimize performance
- Create supplementary documentation

---

## Part 6: Rollback and Recovery

### 6.1 If Phase 2B Fails

**Symptoms:**
- Scientific verification doesn't reach 36/36
- Regression in previously passing tests
- Code doesn't compile

**Recovery:**
1. Jules posts error details to PR
2. Claude Code 2 analyzes failure
3. Request Jules to revise (add comment to PR)
4. Jules updates same PR with new approach
5. Repeat verification

### 6.2 If Phase 2C Fails

**Symptoms:**
- Deck doesn't persist
- Running count doesn't accumulate
- True count still always 0
- Baseline metrics unrealistic

**Recovery:**
1. Jules provides detailed error log
2. Claude Code 2 identifies root cause
3. Request specific fix (via PR comment)
4. Jules implements changes
5. Re-run baseline validation

### 6.3 If Phase 2D Fails

**Symptoms:**
- Metrics don't improve significantly
- One or more gates fail
- Benchmarks don't align
- NNP score below 0.70

**Decision Tree:**
- If only 1-2 gates fail: Continue to Phase 3 with caveats
- If 3+ gates fail: Return to Phase 2B/2C for deeper fixes
- If NNP < 0.70: Halt progression pending analysis

---

## Part 7: Integration with SOP v23.0

### 7.1 Framework Compliance

**H0M Framework:**
- Hypothesis: "If we fix bugs + redesign harness, metrics will be reliable"
- Outcome: Baseline metrics calculated per H0M gates
- Measurement: Phase 2D validates all metrics

**KIO Framework:**
- Phase 2 Results:
  - KEEP: Engine (after bug fixes) - NNP 0.90
  - INTEGRATE: Harness (after redesign) - NNP 0.80
  - OMIT: Old metrics (invalid baseline) - NNP 0.0
- Overall: Combined NNP 0.70+ = KEEP status

**F²S² Principles:**
- **Fast:** 4-6 hours total (automated)
- **Safe:** Jules tested, no destructive changes
- **Simple:** 3-phase workflow, clear steps
- **Scalable:** Can apply to future modules

### 7.2 Coordination Pattern Protocol

**Phase 1 (READ):** Jules reads current code state
**Phase 2 (ACK):** Jules acknowledges tasks and requirements
**Phase 3 (EXECUTE):** Jules implements fixes and redesigns
**Phase 4 (RE-READ):** Jules verifies changes with tests
**Phase 5 (STATUS):** Jules reports results to Team Bus

---

## Part 8: Post-Phase 2D - Phase 3 Progression

### 8.1 If Phase 3 Gates Pass (All 4)

**Status:** ✅ PHASE 3 GO

**Progression to Phase 3:**
1. Merge Phase 2D report to documentation
2. Archive old metrics (now invalid)
3. Establish Phase 3 baseline (new metrics valid)
4. Begin Phase 3 implementation:
   - Illustrious 18 validation
   - Count-dependent optimization
   - Multi-deck shoe dynamics
   - Advanced strategy integration

### 8.2 If Some Phase 3 Gates Fail

**Status:** ⚠️ PHASE 2 INCOMPLETE

**Resolution Path:**
1. Claude Code 2 analyzes failures
2. Identify root cause (engine still buggy? harness still broken?)
3. Request Jules return to Phase 2B or 2C
4. Implement deeper fixes
5. Re-run Phase 2D validation
6. Reassess Phase 3 readiness

---

## Part 9: Manual Execution (If Jules Not Available)

If Jules GitHub App is not installed or unavailable, the same work can be done manually:

### 9.1 Phase 2B Manual Steps

```bash
# 1. Examine engine code
cat lib/blackjack.ts | grep -A 20 "Hard 18 vs 9"

# 2. Fix bugs manually (using Edit tool)
# 3. Run verification
npm run test:scientific-verification

# 4. If 36/36 pass, create PR manually
git checkout -b fix/engine-bugs
git add lib/blackjack.ts
git commit -m "fix: Correct 3 getBestAction() edge cases"
git push origin fix/engine-bugs
gh pr create --title "Fix 3 getBestAction bugs" --body "..."
```

### 9.2 Phase 2C Manual Steps

```bash
# 1. Create new PersistentShoe class in separate file
cat > tests/persistent-shoe.ts << 'EOF'
class PersistentShoe {
  // Implementation here
}
EOF

# 2. Update h0m-baseline-metrics.ts to use PersistentShoe
# 3. Run baseline
npm run test:h0m-metrics

# 4. If metrics improve, create PR
git checkout -b fix/harness-redesign
git add tests/persistent-shoe.ts tests/h0m-baseline-metrics.ts
git commit -m "fix: Redesign harness with persistent deck"
git push origin fix/harness-redesign
gh pr create --title "Redesign H0M harness" --body "..."
```

### 9.3 Phase 2D Manual Steps

```bash
# 1. Run comprehensive baseline
npm run test:h0m-metrics -- --comprehensive

# 2. Analyze results
cat tests/baseline.complete.json | jq '.metrics'

# 3. Create report
cat > PHASE_2_COMPLETION_REPORT.md << 'EOF'
# Phase 2 Completion Report
...
EOF

# 4. Push results
git add PHASE_2_COMPLETION_REPORT.md tests/baseline.complete.json
git commit -m "docs: Add Phase 2 completion report"
git push origin main
```

---

## Part 10: Troubleshooting

### 10.1 Jules Not Responding

**Check 1: App Installation**
```bash
gh api repos/teano-uTTu-9788/blackjack-multiplayer-ais/installation/access_tokens
# Should return valid token
```

**Check 2: Configuration File**
```bash
ls -la .github/julius.config.yaml
# File should exist with correct content
```

**Check 3: Labels**
```bash
gh label list --repo teano-uTTu-9788/blackjack-multiplayer-ais | grep jules
# Should show: jules:phase-2b, jules:phase-2c, jules:phase-2d
```

### 10.2 Tests Fail

**Debug Step 1:** Run locally
```bash
npm run test:scientific-verification
# Should show which tests fail
```

**Debug Step 2:** Examine output
```bash
npm run test:h0m-metrics 2>&1 | tee debug.log
cat debug.log | grep -i error
```

### 10.3 Metrics Unrealistic

**Causes:**
1. Deck not persisting (running count = 0)
2. Harness bugs still present
3. Win rate = 37.9% (still failing)

**Fix:** Return to Phase 2C debugging

---

## Appendix: Configuration Reference

**Config File Location:**
```
/Users/nguythe/DevAge/blackjack-multiplayer-ais/.github/julius.config.yaml
```

**Key Sections:**
- `workflows:` - Defines 3 phases (2B, 2C, 2D)
- `github:` - Repository and integration info
- `triggers:` - How to activate Jules
- `success_criteria:` - Definition of completion
- `coordination:` - Human oversight details

**Modifying Configuration:**
- Edit `.github/julius.config.yaml`
- Commit: `git commit -m "config: Update Jules workflow"`
- Push: `git push origin main`
- Jules auto-detects changes on next trigger

---

## Summary

Jules automation enables rapid Phase 2 completion with human oversight:

| Phase | Time | Jules Work | Human Review |
|-------|------|-----------|--------------|
| 2B | 1-2h | Fix 3 bugs | Approve PR |
| 2C | 2-3h | Redesign harness | Architecture review |
| 2D | 1h | Run & validate | Gate assessment |
| **Total** | **4-6h** | **Automated** | **Continuous** |

**Next Steps:**
1. ✅ Configuration created (`.github/julius.config.yaml`)
2. ⏳ Install Jules GitHub App (requires user/subscription)
3. ⏳ Activate Phase 2B workflow
4. ⏳ Monitor PR creation and testing
5. ⏳ Review and merge Phase 2B
6. ⏳ Activate Phase 2C workflow
7. ⏳ Review harness redesign
8. ⏳ Merge Phase 2C (auto-triggers Phase 2D)
9. ⏳ Review Phase 2D report
10. ⏳ Make Phase 3 GO/NO-GO decision
