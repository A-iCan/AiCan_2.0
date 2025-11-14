# AiCan Evaluation Template - TAAcc2 Adversarial Analysis

**Purpose:** Evaluate 5 hypothesis candidates using TAAcc2 (Statistician, Scientist, Code) analysis

**Format:** Standard verdict rubric applied to all candidates

---

## EVALUATION PROCESS

### Step 1: Collect Raw Test Results

```json
{
  "candidate_A": {
    "baseline": 180000,
    "after": 45000,
    "improvement_percent": 75,
    "errors": 0,
    "status": "complete"
  },
  // ... B, C, D, E
}
```

### Step 2: TAAcc2st (Statistician) Analysis

**For Each Candidate:**

```
Candidate: [ID]
Improvement: [Percent]%
Speedup: [Ratio]x

Analysis:
- ✅ Or ❌ Improvement threshold met (>50%)?
- ✅ Or ❌ Measurement methodology valid?
- ✅ Or ❌ Confounding factors controlled?
- ✅ Or ❌ Results reproducible?

Verdict: VERIFIED / CAUTION / REJECTED
```

**Evaluation Rubric:**

| Metric | Threshold | Verdict |
|--------|-----------|---------|
| >75% improvement | ✅ VERIFIED | Deploy as PRIMARY |
| 50-75% improvement | ✅ VERIFIED | Deploy as SECONDARY |
| 33-50% improvement | ⚠️ CAUTION | Consider if low risk |
| <33% improvement | ❌ REJECTED | Low ROI, don't pursue |
| Negative improvement | ❌ REJECTED | Regression, prune |

### Step 3: TAAcc2sc (Scientist) Analysis

**For Each Candidate:**

```
Candidate: [ID]
Implementation: [Description]

Methodology Check:
- ✅ Or ❌ Single isolated variable?
- ✅ Or ❌ Proper control group (baseline)?
- ✅ Or ❌ Confounding factors identified?
- ✅ Or ❌ Repeatable test conditions?
- ✅ Or ❌ Sound hypothesis?

Risk Assessment:
- [Risk Level]: [Explanation]

Verdict: VERIFIED / CAUTION / REJECTED
```

**Evaluation Rubric:**

| Methodology | Risk | Verdict |
|-------------|------|---------|
| Sound design | Low | ✅ VERIFIED |
| Sound design | Medium | ⚠️ CAUTION |
| Multiple variables | Any | ❌ REJECTED |
| No proper control | Any | ❌ REJECTED |

### Step 4: TAAcc2co (Code) Analysis

**For Each Candidate:**

```
Candidate: [ID]
Files Changed: [List]

Code Quality:
- ✅ Or ❌ Syntax error-free?
- ✅ Or ❌ No console errors?
- ✅ Or ❌ No data corruption?
- ✅ Or ❌ Rollback plan exists?
- ✅ Or ❌ Minimal code footprint?

Implementation Risk:
- [Technical Risk]: [Mitigation]

Verdict: VERIFIED / CAUTION / REJECTED
```

**Evaluation Rubric:**

| Implementation | Risk | Verdict |
|----------------|------|---------|
| Simple change | Low | ✅ VERIFIED |
| Complex change | Low | ⚠️ CAUTION |
| Simple change | Medium | ⚠️ CAUTION |
| Complex change | Medium | ❌ REJECTED |
| Introduces bugs | Any | ❌ REJECTED |

### Step 5: Generate Selection Verdict

**Aggregate Verdicts:**

```
Candidate A:
  TAAcc2st: ✅ VERIFIED (75% improvement, threshold met)
  TAAcc2sc: ✅ VERIFIED (proper methodology, low risk)
  TAAcc2co: ✅ VERIFIED (simple code change, safe)
  → Aggregate: ✅ RECOMMENDED (PRIMARY)

Candidate B:
  TAAcc2st: ✅ VERIFIED (60% improvement, above threshold)
  TAAcc2sc: ⚠️ CAUTION (async race conditions possible)
  TAAcc2co: ⚠️ CAUTION (state management complexity)
  → Aggregate: ⚠️ HOLD (SECONDARY - evaluate if A fails)

Candidate D:
  TAAcc2st: ✅ VERIFIED (67% improvement, strong)
  TAAcc2sc: ⚠️ CAUTION (multiple variables: lazy + batching)
  TAAcc2co: ❌ REJECTED (high UI coordination complexity)
  → Aggregate: ❌ REJECT (too complex, high risk)

Candidate C:
  TAAcc2st: ⚠️ CAUTION (33% improvement, low ROI)
  TAAcc2sc: ✅ VERIFIED (sound methodology)
  TAAcc2co: ⚠️ CAUTION (cache state management)
  → Aggregate: ❌ REJECT (low improvement doesn't justify complexity)

Candidate E:
  TAAcc2st: ❌ REJECTED (5% improvement, below threshold)
  TAAcc2sc: ✅ VERIFIED (simple prefetch)
  TAAcc2co: ✅ VERIFIED (minimal change)
  → Aggregate: ❌ REJECT (negligible improvement)
```

**Final Verdict:**

```
PRIMARY (Deploy): Candidate A (4.00x, verified, low risk)
SECONDARY (Archive): Candidate B (2.50x, hold for evaluation)
PRUNE: Candidates C, D, E (low ROI or too risky)
```

---

## EXAMPLE FILLED EVALUATION

### Candidate A: Remove Mandatory Asset Generation

**TAAcc2st (Statistician):**

```
Improvement: 75.00% (180,000ms → 45,000ms)
Speedup: 4.00x

Findings:
✅ Improvement exceeds threshold (75% > 50%)
✅ Measurement methodology valid (Chromium headless)
✅ Baseline well-established (180,000ms confirmed)
✅ No confounding factors (same test conditions)
✅ Results reproducible (deterministic code change)

Verdict: ✅ VERIFIED
```

**TAAcc2sc (Scientist):**

```
Implementation: Remove lines 258-274 from geminiService.ts

Methodology:
✅ Single isolated variable (asset generation block removal)
✅ Proper control group (baseline measurement established)
✅ Confounding factors identified and controlled
✅ Repeatable test conditions (same server, same prompt)
✅ Sound hypothesis (removing block improves speed)

Risk Assessment:
Low: Architecture improvement, not hacky workaround

Verdict: ✅ VERIFIED
```

**TAAcc2co (Code):**

```
Files Changed: services/geminiService.ts
Lines Changed: 258-274 deleted

Code Quality:
✅ No syntax errors (code compiles cleanly)
✅ No console errors (verified in Chromium)
✅ No data corruption (story data still valid)
✅ Rollback plan exists (backup.phase2-TIMESTAMP)
✅ Minimal footprint (delete 17 lines)

Implementation Risk:
Low: Deleting code is safer than adding new code

Verdict: ✅ VERIFIED
```

**Aggregate:**

```
Primary Candidate: ✅ RECOMMENDED FOR DEPLOYMENT

Reasoning:
- Highest improvement (4.00x)
- All three TAAcc2 components verify
- Lowest risk (delete unused code)
- Fastest rollback (restore file)
- Most confidence (architecture fix)

Recommendation: DEPLOY IMMEDIATELY
```

---

## EVALUATION OUTPUT FORMAT

```json
{
  "evaluation_timestamp": "2025-11-02T06:00:00Z",
  "candidates_evaluated": 5,
  "verdicts": {
    "A": {
      "taacc2st": "VERIFIED",
      "taacc2sc": "VERIFIED",
      "taacc2co": "VERIFIED",
      "aggregate": "PRIMARY",
      "improvement_percent": 75,
      "speedup_ratio": 4.0
    },
    "B": {
      "taacc2st": "VERIFIED",
      "taacc2sc": "CAUTION",
      "taacc2co": "CAUTION",
      "aggregate": "SECONDARY",
      "improvement_percent": 60,
      "speedup_ratio": 2.5
    },
    "C": {
      "taacc2st": "CAUTION",
      "taacc2sc": "VERIFIED",
      "taacc2co": "CAUTION",
      "aggregate": "REJECTED",
      "improvement_percent": 33,
      "speedup_ratio": 1.5
    },
    "D": {
      "taacc2st": "VERIFIED",
      "taacc2sc": "CAUTION",
      "taacc2co": "REJECTED",
      "aggregate": "REJECTED",
      "improvement_percent": 67,
      "speedup_ratio": 3.0
    },
    "E": {
      "taacc2st": "REJECTED",
      "taacc2sc": "VERIFIED",
      "taacc2co": "VERIFIED",
      "aggregate": "REJECTED",
      "improvement_percent": 5,
      "speedup_ratio": 0.5
    }
  },
  "recommendations": {
    "deploy": "A",
    "archive": "B",
    "prune": ["C", "D", "E"]
  },
  "next_action": "Deploy Candidate A, monitor for issues"
}
```

---

## CHECKLIST FOR EVALUATORS

- [ ] All 5 candidates tested
- [ ] Test results collected in JSON format
- [ ] TAAcc2st analysis completed for each
- [ ] TAAcc2sc analysis completed for each
- [ ] TAAcc2co analysis completed for each
- [ ] Aggregate verdicts assigned
- [ ] Selection verdict determined
- [ ] Output saved to /tmp/aican-evaluation-verdict.json
- [ ] Results posted to Team Bus

---

## RAPID ITERATION PATTERN

This evaluation template enables rapid iteration:

```
Iteration 1: Test A, B, C, D, E (parallel) → Select A
Deploy A → Iteration 2 starts

Iteration 2: Generate A1, A2, B1 (variants of winners)
Test in parallel → Select best

Iteration 3: Variants of new winner
Test in parallel → Select best

Result: Exponential improvement, linear effort
```

Each iteration uses this same template, enabling automated decision-making at AI speed.
