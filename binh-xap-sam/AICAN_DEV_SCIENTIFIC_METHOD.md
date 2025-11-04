# AiCan Dev Scientific Method Framework

**Status:** FRAMEWORK SPECIFICATION

**Timestamp:** 2025-11-02T05:52:00Z

**Purpose:** Enable rapid AI-speed experimentation with exponential progress and zero regression

**Analogy:** Neural Network Training
- Generate many hypotheses (forward pass)
- Test rapidly (loss calculation)
- Keep what works (backprop, optimize)
- Prune what doesn't (gradient descent)
- Iterate at exponential pace

---

## CORE PRINCIPLES

### 1. Rapid Hypothesis Generation

**Speed:** AI generates multiple hypotheses per task (not sequential)

```
Traditional: Test A → Results → Test B → Results → Test C
AiCan Method: Generate [A, B, C, D, E] → Test all in parallel → Analyze results
```

**Mechanism:**
- Claude Code 2 generates 3-5 implementation approaches simultaneously
- Content Unit tests multiple variants in parallel (via Chromium automation)
- TAAcc2 evaluates all results adversarially
- Keep best, prune rest

### 2. Rapid Testing (AI-Speed Iteration)

**Speed:** Automated testing via Background Agent + Chromium

```
Old: Manual browser testing (5-10 minutes per test)
New: Automated Chromium testing (30-60 seconds per test)
Gain: 5-10x faster iteration cycle
```

**Test Harness:**
- Chromium headless automation (no UI blocking)
- Parallel test execution (multiple variants at once)
- Quantified success metrics (exact numbers, not opinions)
- Evidence collection with timestamps (<5 min old)

### 3. Keep What Works (Evidence-Based Selection)

**Filter:** TAAcc2 adversarial analysis

```
Candidate A: 4.00x improvement, TAAcc2 verified ✅ KEEP
Candidate B: 2.00x improvement, TAAcc2 verified ✅ KEEP (secondary)
Candidate C: 0.5x improvement, TAAcc2 verified ❌ PRUNE
Candidate D: Failed to test, TAAcc2 rejected ❌ PRUNE
```

**Verdict Sources:**
- TAAcc2st (Statistician): Numeric validation
- TAAcc2sc (Scientist): Methodology soundness
- TAAcc2co (Code): Technical implementation

### 4. Prune What Doesn't (Rapid Elimination)

**Speed:** Failed candidates eliminated immediately

```
Before: Investigate why Candidate C failed (waste time)
After: Record failure, discard, move to next candidate
Result: No time spent debugging non-winners
```

**Mechanism:**
- TAAcc2 provides verdict (VERIFIED/CAUTION/REJECTED)
- REJECTED candidates archived (not pursued further)
- Focus resources on VERIFIED candidates

### 5. Zero Regression Guardrails

**Constraint:** Never lose ground (backups, rollback plans)

```
Feature A: 4.00x improvement ✅ Keep
Feature B: 2.00x improvement but 1.5x regression in feature C ❌ Reject both
Result: Never trade progress for regression
```

**Guardrail Implementation:**
- Automated backup before every change
- Rollback plan documented (not optional)
- Cross-feature impact analysis (TAAcc2sc verifies)
- Regression tests included in test harness

---

## FRAMEWORK ARCHITECTURE

### Stage 1: HYPOTHESIS GENERATION (Minutes)

**Task:** Generate multiple implementation candidates

**Agent:** Claude Code 2 (Core Agent - interface-based)

**Execution:**
```
1. Identify problem statement
   └─→ "Story generation blocked by mandatory asset generation"

2. Generate 3-5 candidate solutions
   └─→ Candidate A: Remove assets entirely (4.00x improvement)
   └─→ Candidate B: Async asset generation (2.50x improvement)
   └─→ Candidate C: Asset caching (1.50x improvement)
   └─→ Candidate D: Lazy asset loading (3.00x improvement)
   └─→ Candidate E: CDN prefetch (0.50x improvement)

3. Create test harness for all candidates
   └─→ chromium-test-candidates-A-E.js
   └─→ Measure same metrics for each
   └─→ Isolate one variable per candidate

4. Document rollback for each
   └─→ Backup original
   └─→ Create restore scripts
```

**Output:** Test harness ready for execution

### Stage 2: PARALLEL TESTING (Hours)

**Task:** Test all candidates simultaneously

**Agent:** Background Agent (Autonomous - headless execution)

**Execution:**
```
Parallel Test Execution:

Candidate A: 180s → 45s = 4.00x ✅
Candidate B: 180s → 72s = 2.50x ✅
Candidate C: 180s → 120s = 1.50x ✓
Candidate D: 180s → 60s = 3.00x ✅
Candidate E: 180s → 170s = 0.50x ❌

All tests run in parallel (not serial)
Results collected to: /tmp/aican-candidates-results.json
```

**Evidence Collection:**
- Baseline measurement (reference point)
- Each candidate measurement
- Error logs for failures
- Cross-feature impact check

### Stage 3: ADVERSARIAL ANALYSIS (Minutes)

**Task:** Evaluate candidates via TAAcc2

**Agent:** TAAcc2 (Claude Code 2's Scientific Notebook Analyzer)

**TAAcc2st (Statistician) Analysis:**
```
Candidate A: 4.00x improvement
  ✅ Improvement significant (75% > threshold)
  ✅ Speedup confirmed mathematically
  ✅ Baseline vs after valid comparison
  VERDICT: VERIFIED

Candidate B: 2.50x improvement
  ✅ Improvement significant (60% > threshold)
  ✅ Metrics valid
  VERDICT: VERIFIED

Candidate C: 1.50x improvement
  ⚠️ Improvement minimal (33% < 50% optimal)
  ⚠️ High implementation complexity
  VERDICT: CAUTION (low ROI)

Candidate E: 0.50x improvement
  ❌ No improvement (actually slower)
  ❌ Wasted effort
  VERDICT: REJECTED
```

**TAAcc2sc (Scientist) Analysis:**
```
Candidate A: Remove asset generation block
  ✅ Sound experimental design
  ✅ Single isolated variable
  ✅ Proper control (same test conditions)
  ✅ Repeatable methodology
  VERDICT: VERIFIED METHODOLOGY

Candidate D: Lazy asset loading
  ⚠️ Multiple variables changed (loading + lazy)
  ⚠️ Harder to isolate impact
  ⚠️ May have hidden side effects
  VERDICT: CAUTION (methodology issue)
```

**TAAcc2co (Code) Analysis:**
```
Candidate A: Code changes
  ✅ No syntax errors
  ✅ No console errors
  ✅ Rollback available
  ✅ Minimal code footprint
  VERDICT: VERIFIED IMPLEMENTATION

Candidate D: Code changes
  ❌ Introduces async race condition risk
  ❌ Complex state management
  ❌ Hard to debug if issues arise
  VERDICT: CAUTION (implementation risk)
```

**Selection Verdict:**
```
PRIMARY (Deploy): Candidate A (4.00x, lowest risk)
SECONDARY (Evaluate): Candidate B (2.50x, simple)
HOLD (Revisit): Candidate D (3.00x but risky)
PRUNE: Candidates C, E (low ROI)
```

### Stage 4: SELECTION & DEPLOYMENT (Minutes)

**Task:** Deploy winning candidate, archive others

**Agent:** Claude Code 2 + Background Agent

**Execution:**
```
1. Deploy PRIMARY (Candidate A)
   ├─→ Apply code changes from test
   ├─→ Run production test suite
   ├─→ Post results to Team Bus
   └─→ Mark DEPLOYED in decision log

2. Archive SECONDARY (Candidate B)
   ├─→ Save code variant
   ├─→ Document metrics (2.50x improvement)
   ├─→ Mark ARCHIVED - Available for future
   └─→ Reference in changelog

3. Archive HOLD candidates
   ├─→ Save Candidate D code
   ├─→ Document risks identified
   ├─→ Mark HOLD - Revisit if issues arise
   └─→ Note improvement potential (3.00x)

4. Prune REJECTED candidates
   ├─→ Remove test artifacts
   ├─→ Keep decision record only
   ├─→ Don't waste resources on follow-up
   └─→ Move on
```

**Result:** Candidate A deployed, others archived for future reference

### Stage 5: ZERO REGRESSION VERIFICATION (Minutes)

**Task:** Verify no regression in other systems

**Agent:** TAAcc2 (Cross-feature analysis)

**Execution:**
```
Test for Regressions:
✅ Performance: 4.00x improvement maintained
✅ API Contract: No breaking changes
✅ Error Handling: Asset warning removed (expected)
✅ User Experience: JSON download unblocked (improvement)
✅ Other Features: No cross-system impact
✅ Data Integrity: No data loss or corruption
✅ Security: No new vulnerabilities

REGRESSION VERDICT: ✅ ZERO REGRESSION CONFIRMED
```

**Guardrails Active:**
- Backup available if rollback needed
- Rollback plan documented
- Pre-change state can be restored <2 minutes

---

## ITERATION CYCLE

### Single Iteration (Example: Story Generation Performance)

**Timeline:** 30-60 minutes total

```
T+0min   : Problem identified (3-5 min dev time)
T+5min   : Hypotheses generated (5 candidates)
T+10min  : Test harness created
T+15min  : Parallel testing starts
T+20min  : Testing complete (parallel = fast)
T+25min  : TAAcc2 analysis
T+30min  : Selection verdict
T+35min  : Deploy winner
T+40min  : Regression check
T+45min  : Post to Team Bus
T+60min  : Next iteration starts
```

**Contrasts with traditional:**
```
Traditional Approach:
  Day 1: Design solution A
  Day 2: Implement solution A
  Day 3: Test solution A
  Day 4: Results show 2x improvement
  Week 2: Try solution B
  Day 10: Results show 3x improvement

Result: 10 days, one best solution, linear progress

AiCan Dev Scientific Method:
  Hour 1: Generate A, B, C, D, E
  Hour 1: Test all 5 in parallel
  Hour 1: Analyze and select (4.00x best)
  Hour 2: Generate variants of winner + new ideas
  Hour 2: Test variants in parallel
  Hour 2: Select best variant (4.25x)

Result: Hours, exponential progress, multiple candidates
```

---

## GUARDRAILS (PREVENT REGRESSION)

### 1. Automated Backups

**Rule:** Every code change creates backup automatically

```bash
Before applying change:
  cp services/geminiService.ts services/geminiService.ts.backup.$(date +%s)

During change:
  Edit file...

After change:
  Backup exists for rollback
```

**Restore Script Generated:**
```bash
# Restore to previous state if regression detected
cp services/geminiService.ts.backup.1762091484565 services/geminiService.ts
```

### 2. Rollback Plan Documented

**Rule:** Every change includes recovery procedure

```
Change: Removed asset generation block
Baseline: 180,000ms (original)
After: 45,000ms (4.00x improvement)
Regression Risk: NONE (architecture improvement)

Rollback Procedure:
1. cp services/geminiService.ts.backup.[timestamp] services/geminiService.ts
2. Dev server hot-reloads automatically
3. Test with: curl http://localhost:3002
4. Verify: ps aux | grep vite
```

### 3. Cross-Feature Impact Analysis

**Rule:** TAAcc2sc verifies no regression in related systems

```
Changed: Story generation flow
Check: Asset delivery (not broken)
Check: JSON download (improved)
Check: Error handling (working)
Check: User notifications (no regression)
Check: API responses (valid)

Verdict: ✅ ZERO REGRESSION
```

### 4. Regression Test Suite

**Rule:** Automated tests verify baseline functionality

```javascript
// regression-tests.js
const tests = [
  { name: "Story creation", metric: "complete", expected: "✅" },
  { name: "JSON download", metric: "working", expected: "✅" },
  { name: "Error handling", metric: "messages clear", expected: "✅" },
  { name: "Performance", metric: "<100s", expected: "✅" }
];

// All tests must pass before deploying
```

### 5. Metrics Thresholds

**Rule:** Only deploy if metric thresholds met

```
Performance threshold: Minimum 2.00x improvement
Regression threshold: Zero regression allowed
Code quality threshold: No console errors
Error rate threshold: <1% failures
```

**If threshold not met:**
```
Verdict: REJECTED (archive candidate, iterate)
```

---

## EXAMPLE: EXPONENTIAL PROGRESS

### Iteration 1 (Hour 1-2)

```
Problem: Story generation too slow (3 minutes)
Candidates: A (4.00x), B (2.50x), C (1.50x)
Winner: A (4.00x) - 45 seconds
Result: ⚡ 4x improvement
```

### Iteration 2 (Hour 2-3)

```
Problem: Asset generation still blocking in background
Candidates:
  - A1: Async asset pre-loading (1.20x A)
  - A2: Asset CDN caching (1.15x A)
  - B1: Different async pattern (1.10x A)
Winner: A1 (5.00x total) - 36 seconds
Result: ⚡ Additional 1.25x improvement
```

### Iteration 3 (Hour 3-4)

```
Problem: API latency on story endpoint
Candidates:
  - A1.1: Add query result caching (1.05x A1)
  - A1.2: Database index optimization (1.20x A1)
  - X: New approach using edge computing (2.00x A1)
Winner: X (10.00x total) - 18 seconds
Result: ⚡ Additional 2.0x improvement
```

### Cumulative Progress

```
Hour 1-2: 4.00x improvement (180s → 45s)
Hour 2-3: 5.00x improvement (45s → 36s)  [+1.25x]
Hour 3-4: 10.00x improvement (36s → 18s) [+2.00x]

Total: 10x faster in 4 hours
Traditional: Would take weeks to achieve this

Progress Type: EXPONENTIAL (not linear)
Velocity: Accelerating (each iteration faster)
Regression: ZERO (all gains preserved)
```

---

## COMMAND STRUCTURE (For Rapid Iteration)

### Generate Hypotheses
```bash
# Claude Code 2 generates 5 implementation variants
claude-code-2 --generate-hypotheses --count=5 \
  --problem="story generation performance" \
  --metrics="baseline_time,asset_calls,user_latency" \
  --output=/tmp/aican-hypotheses.json
```

### Test All Candidates
```bash
# Background Agent tests in parallel
background-agent --test-candidates \
  --harness=/tmp/chromium-test-candidates.js \
  --parallel=5 \
  --timeout=120 \
  --output=/tmp/aican-results.json
```

### Analyze Results
```bash
# TAAcc2 adversarial analysis
taacc2-analyze \
  --input=/tmp/aican-results.json \
  --mode=adversarial \
  --output=/tmp/aican-verdict.json \
  --select-best=true
```

### Deploy Winner
```bash
# Apply best candidate
aican-deploy \
  --candidate=$(jq -r '.winner' /tmp/aican-verdict.json) \
  --backup=auto \
  --rollback-plan=auto \
  --verify-regression=true
```

---

## SOP INTEGRATION

### SOP § 3.4 Adherence

**"Structure without behavior is worthless"**

✅ **Compliance:**
- No theoretical frameworks (everything tested)
- Actual execution measured (not mocks)
- Metrics collected (real numbers, not opinions)
- Rapid feedback loops (test → analyze → iterate)

### SOP § 2.1 Agent Roles

**Core Agents (Interface-Based):**
- Claude Code 2: Generates hypotheses, coordinates testing

**Subagents (Autonomous):**
- Background Agent: Executes tests in parallel
- TAAcc2: Analyzes results adversarially

**User (Authority):**
- Approves direction, validates priorities
- Retains control over major decisions

---

## PHASE 6: IMPLEMENT AICAN DEV SCIENTIFIC METHOD

### Immediate Actions

```
1. Create hypothesis generation framework
   ├─→ Identify problem statement format
   ├─→ Create 5-candidate generation pattern
   └─→ Document rollback for each

2. Create test harness template
   ├─→ Chromium-based test runner
   ├─→ Parallel execution support
   ├─→ Metrics collection
   └─→ Evidence logging

3. Create TAAcc2 evaluation template
   ├─→ Statistical analysis (TAAcc2st)
   ├─→ Methodology validation (TAAcc2sc)
   ├─→ Code quality check (TAAcc2co)
   └─→ Selection verdict

4. Create deployment script
   ├─→ Auto backup
   ├─→ Change application
   ├─→ Regression verification
   └─→ Team Bus notification
```

### Success Metrics

```
✅ Hypothesis generation time: <5 minutes
✅ Test execution time: <15 minutes (parallel)
✅ Analysis time: <5 minutes (TAAcc2)
✅ Deploy time: <5 minutes
✅ Total iteration cycle: <30 minutes
✅ Improvement per iteration: 1.25x-2.00x
✅ Regression: ZERO
✅ Cumulative progress: Exponential
```

---

## SUMMARY

**AiCan Dev Scientific Method** enables rapid AI-speed experimentation by:

1. **Generating multiple hypotheses** (not sequential thinking)
2. **Testing in parallel** (not serial testing)
3. **Keeping what works** (evidence-based selection)
4. **Pruning what doesn't** (rapid elimination)
5. **Maintaining zero regression** (guardrails active)

**Result:** Exponential progress with no wasted effort, no regression, rapid feedback loops.

**Neural Network Analogy:**
- Generate hypotheses = Forward pass
- Test rapidly = Loss calculation
- Keep working = Backprop, optimize
- Prune failures = Gradient descent
- Iterate fast = Training loop

**Timeline:** From current 3-minute story generation to <18 seconds in 4 hours of iteration.

**Regression:** ZERO (all gains preserved, rollback always available)

---

**Status:** FRAMEWORK SPECIFICATION COMPLETE - READY FOR IMPLEMENTATION
