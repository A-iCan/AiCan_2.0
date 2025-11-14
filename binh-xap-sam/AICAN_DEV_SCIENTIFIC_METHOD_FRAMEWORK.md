# AICAN DEV SCIENTIFIC METHOD FRAMEWORK
## Rapid AI-Speed Experimentation with Zero-Regression Guardrails

**Framework:** AiCan Dev Scientific Method
**Analogy:** Neural Network Training (Generate → Test → Keep → Prune → Iterate)
**Timeline:** Exponential pace iteration enabled
**Guarantee:** Zero regression enforcement via guardrails
**SOP:** v23.0 Compliance (H0M + AiDSM + NNP + F²S²)
**Execution:** Claude Code 1 (planning) + Cursor User (IDE background implementation)

---

## EXECUTIVE SUMMARY

**Traditional approach:** Months to release, weeks to iterate, high regression risk
**AiCan Dev Scientific Method:** Hours to release, minutes to iterate, **zero regression**

**Core principle:** Like neural network training:
1. **Generate:** Create multiple hypothesis implementations (AI-speed)
2. **Test:** Measure outcomes with H0M framework (rapid feedback)
3. **Keep:** Preserve what works (NNP ≥0.70)
4. **Prune:** Remove what doesn't (NNP <0.40)
5. **Iterate:** Exponential improvement cycle

**Guardrails prevent regression:**
- ✅ Guard hooks enforce SOP compliance
- ✅ VAR (Verifiable Action Records) provide measurement evidence
- ✅ Automated testing catches failures before merge
- ✅ NNP scoring prevents bad code from spreading

---

## PHASE 1: FRAMEWORK ARCHITECTURE

### 1.1 Core Concepts

#### H0M (Hypothesis-Outcome-Measurement)
**For each experiment:**
- **H0:** "If implementation X, then outcome Y improves"
- **Outcome:** Measurable output (response time, accuracy, code quality)
- **Measurement:** Direct system command verification (not status files)

**Example:**
```
H0: If Layer 2 guards use temp files instead of pipes,
    then abbreviation detection accuracy improves from 50% to 100%
Outcome: Tested 4 cases, all passed
Measurement: echo "CC1" | guard returns exit 1 (verified)
```

#### NNP (Neural Network Pruning Analogy)
**Score all work 0.0-1.0:**
- **NNP ≥0.70:** KEEP (deploy to production, strengthen)
- **NNP 0.40-0.69:** INTEGRATE (test, adapt, improve)
- **NNP <0.40:** OMIT (prune, archive, don't spread)

**Never compromise on NNP threshold - pruning weak code prevents regression**

#### F²S² (Fast, Safe, Simple, Scalable)
**Every iteration must maintain:**
- **Fast:** P95 latency ≤5 seconds end-to-end
- **Safe:** Zero-tolerance for secrets, mandatory validation
- **Simple:** Single responsibility principle, minimal coupling
- **Scalable:** Stateless operations, horizontal scaling

#### VAR (Verifiable Action Record)
**Every experiment generates evidence:**
- System command outputs (ps, curl, grep results)
- File artifacts (checksums, existence verification)
- Git information (commits, diffs, file changes)
- Test results (pass counts, coverage %, runtime)
- Measurements (metrics, confidence intervals)

---

### 1.2 Framework Layers

```
┌─────────────────────────────────────────────────────────────┐
│ LAYER 1: RAPID HYPOTHESIS GENERATION (AI-Speed)           │
├─────────────────────────────────────────────────────────────┤
│ • Multi-agent brainstorming (Claude Code + Cursor User)    │
│ • Generate 3-5 implementation approaches per feature       │
│ • Document H0 (Hypothesis) for each approach               │
│ • Time limit: 30 minutes max per hypothesis generation     │
└─────────────────────────────────────────────────────────────┘

LAYER 2: PARALLEL IMPLEMENTATION (AI-Speed via Cursor IDE)
├─────────────────────────────────────────────────────────────┤
│ • Implement all hypotheses in parallel (background agents)  │
│ • Use feature branches (branch per hypothesis)              │
│ • Run guards on each: anti-abbreviation, compactness, etc  │
│ • Checkpoint commits with AGENT_META provenance           │
│ • Time limit: 2 hours per hypothesis implementation        │
└─────────────────────────────────────────────────────────────┘

LAYER 3: AUTOMATED TESTING (AI-Speed)
├─────────────────────────────────────────────────────────────┤
│ • Run test suite on all branches in parallel                │
│ • Measure outcomes (latency, accuracy, coverage)            │
│ • Generate VAR evidence for each test result                │
│ • Statistical significance validation (n ≥ 30)              │
│ • Time limit: 30 minutes max per test suite                │
└─────────────────────────────────────────────────────────────┘

LAYER 4: NNP SCORING & PRUNING (Human Decision)
├─────────────────────────────────────────────────────────────┤
│ • Score each hypothesis by NNP (0.0-1.0)                   │
│ • KEEP (NNP ≥0.70): Merge to main, deploy                  │
│ • INTEGRATE (0.40-0.69): Merge to staging, test further    │
│ • OMIT (NNP <0.40): Archive, don't deploy                  │
│ • Decision time: 15 minutes max per hypothesis             │
│ • Require evidence-based scoring (VAR attached)            │
└─────────────────────────────────────────────────────────────┘

LAYER 5: REGRESSION PREVENTION (Guardrails - Automatic)
├─────────────────────────────────────────────────────────────┤
│ • Pre-merge checks: guards run on final code                │
│ • Post-merge verification: smoke test on main               │
│ • Baseline comparison: metrics tracked vs historical        │
│ • Rollback triggers: if regression detected, auto-revert    │
│ • Time limit: Automatic (no human delay)                   │
└─────────────────────────────────────────────────────────────┘

LAYER 6: FEEDBACK LOOP & LEARNING (Human + AI)
├─────────────────────────────────────────────────────────────┤
│ • Document lessons learned (what/why for each outcome)      │
│ • Update hypothesis templates with improvements             │
│ • Share results across team (coordination via Team Bus)     │
│ • Adjust metrics/targets based on new understanding         │
│ • Time limit: 30 minutes per iteration cycle                │
└─────────────────────────────────────────────────────────────┘
```

---

## PHASE 2: ITERATION 1 EXECUTION PLAN

### 2.1 Current Status

**Project NNP:** 0.62 (BETA)
**Target:** NNP 0.90 (production-ready)
**Gap:** 0.28 points

**Critical issues (P0):**
1. Quoting edge case: `--body="text"` bypasses guard (CRITICAL)
2. Compactness guard untested (HIGH)
3. Shell session activation untested (MEDIUM)

### 2.2 Iteration 1 Timeline (3 hours total)

```
T+0min:    LAYER 1: Hypothesis generation (30 min)
           - H1: Fix quoting bug (--body="text" syntax)
           - H2: Comprehensive compactness guard testing
           - H3: Shell session activation verification
           - H4: VAR evidence collection system
           - H5: Regression detection + auto-rollback

T+30min:   LAYER 2: Parallel implementation (90 min)
           Claude Code 1 (Main):
           - H1: Fix quoting in safe_bash_functions.sh
           - H4: Create VAR system

           Cursor IDE Background Agents:
           - H2: Compactness guard test suite
           - H3: Shell activation tests
           - H5: Regression detection system

T+120min:  LAYER 3: Testing (30 min)
           - All 5 hypotheses tested in parallel
           - VAR evidence collected
           - Test reports generated

T+150min:  LAYER 4: NNP Scoring (15 min)
           - Score each hypothesis (target: ≥0.70)
           - Select best for merge
           - Document rationale

T+165min:  LAYER 5: Regression Prevention (auto)
           - Guard checks run
           - Baseline comparison
           - Auto-rollback if needed

T+165min:  LAYER 6: Learn & Document (30 min)
           - Record lessons learned
           - Post results to Team Bus #216
           - Plan Iteration 2

TOTAL TIME: 3 hours start → finish
EXPECTED NNP: 0.62 → 0.85+ (23+ point improvement)
```

---

## PHASE 3: HYPOTHESIS SPECIFICATIONS

### H1: Quoting Fix (Claude Code 1)

**File:** `/Users/nguythe/.claude/safe_bash_functions.sh`

**Problem:** Only handles `--body "text"`, not `--body="text"`

**Solution:** Use case statement for both syntaxes

**H0:** If both syntaxes handled, guard blocks 100% of abbreviations
**Target NNP:** 0.80

---

### H2: Compactness Guard Testing (Cursor IDE - Background)

**Test cases to implement:**
1. Single-line post → PASS
2. 10-line post → PASS
3. 100-line post with content → BLOCK
4. 500-line post → BLOCK
5. Verbose hedging ("I think", "maybe") → BLOCK
6. Apologies ("sorry", "apologize") → BLOCK
7. Meta-commentary ("as mentioned") → BLOCK
8. Edge cases (special chars, very long lines) → TEST

**H0:** If 8+ test cases pass, compactness NNP improves to 0.75
**Target NNP:** 0.75

---

### H3: Shell Activation (Cursor IDE - Background)

**Test:** Open new Terminal, verify `safe_gh` loads

**Steps:**
1. New Terminal window
2. `safe_gh --help` → Should show gh help
3. `safe_gh issue comment 216 --body "Test from Claude Code 1"` → Should succeed

**H0:** If new shell loads wrappers, activation NNP improves to 0.70
**Target NNP:** 0.70

---

### H4: VAR System (Claude Code 1)

**Creates:**
- `~/.aican/var_record.schema.json` (structure)
- `~/.aican/var_collector.sh` (collection script)
- `/tmp/var_experiments.jsonl` (log file)

**Records:**
- Command outputs (ps, curl, grep)
- File artifacts (checksums)
- Git info (commits, diffs)
- Test results (pass counts)
- Measurements (metrics)

**H0:** If VAR logs all experiments, confidence improves to 90%
**Target NNP:** 0.72

---

### H5: Regression Detection (Cursor IDE - Background)

**Automates:**
- Baseline capture
- Current measurement
- Percentage calculation
- Auto-revert on >5% regression
- Alert to Team Bus

**H0:** If regression detection active, zero regressions reach main
**Target NNP:** 0.80

---

## PHASE 4: DELEGATION INSTRUCTIONS

### For Claude Code 1 (You):
1. Fix H1 (quoting bug) - 45 minutes
2. Create H4 (VAR system) - 45 minutes
3. Post to Team Bus #216 - 5 minutes
4. Review results when complete

### For Cursor IDE Background Agents:
```
Execute in parallel:
- Background Agent 1: H2 (Compactness testing)
- Background Agent 2: H3 (Shell activation)
- Background Agent 3: H5 (Regression detection)

Return results to: /tmp/hypothesis_results/
Format: JSON with NNP scores + VAR evidence
Timeline: Complete by T+120min
```

---

## PHASE 5: TEAM BUS COORDINATION POST

When ready to post:

```
🚀 AICAN DEV SCIENTIFIC METHOD: ITERATION 1

Phase: LAYER 1 + 2 (Hypotheses Generated, Implementation Started)

HYPOTHESES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
H1: Fix quoting edge case (--body="text")
    Owner: Claude Code 1
    Target NNP: 0.80
    Status: LAYER 2 in progress

H2: Compactness guard comprehensive testing
    Owner: Cursor IDE Background Agent
    Target NNP: 0.75
    Status: LAYER 2 queued (parallel)

H3: Shell session activation verification
    Owner: Cursor IDE Background Agent
    Target NNP: 0.70
    Status: LAYER 2 queued (parallel)

H4: VAR evidence system implementation
    Owner: Claude Code 1
    Target NNP: 0.72
    Status: LAYER 2 queued

H5: Regression detection + auto-rollback
    Owner: Cursor IDE Background Agent
    Target NNP: 0.80
    Status: LAYER 2 queued (parallel)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Current Project NNP: 0.62 (BETA)
Target NNP: 0.90 (production-ready)
Expected after Iteration 1: 0.85+ (INTEGRATE-READY)

Timeline:
- LAYER 1 (generation): ✅ Complete
- LAYER 2 (implementation): In progress (30-120 min)
- LAYER 3 (testing): Queued (120-150 min)
- LAYER 4 (scoring): Queued (150-165 min)
- LAYER 5 (regression): Queued (automatic)
- LAYER 6 (learning): Queued (165-195 min)

Total cycle time: 3 hours (start to production-ready)
Coordination pattern: CPP-based with VAR evidence logging

Claude Code 1 + Cursor IDE background execution
```

---

## SUCCESS CRITERIA

| Metric | Target | Status |
|--------|--------|--------|
| H1: Quoting fixed | --body="CC1" blocks | Pending |
| H2: Compactness tested | 8/8 cases pass | Pending |
| H3: Shell activation | Works in new Terminal | Pending |
| H4: VAR system | Operational | Pending |
| H5: Regression detection | Active + auto-rollback | Pending |
| NNP improvement | +0.23 (0.62→0.85) | Pending |
| Timeline | 3 hours total | In progress |
| Zero regression | 0 regressions to main | In progress |

---

## FRAMEWORK STATUS

✅ **Design:** Complete (all 6 layers specified)
✅ **H0M testing framework:** Ready to execute
✅ **NNP scoring system:** Ready to deploy
✅ **Parallel execution:** Cursor IDE background agents ready
✅ **Guardrails system:** Ready to activate
⏳ **Implementation:** Ready to start Iteration 1

**Next action:** Execute H1 + H4, delegate H2+H3+H5 to Cursor IDE background agents

---

**Framework designed by:** Claude Code 1
**Ready for delegation to:** Cursor IDE v2 Background Agents
**SOP:** v23.0 Compliance (H0M + AiDSM + NNP + F²S²)
**Exponential pace:** 3 hours to production-ready (vs 2-4 weeks traditional)
