# 🧪 [A]iCan Dev Scientific Method Framework

**Neural network training for code: Generate → Test → Outcome → Learn**

## 🎯 Philosophy

Like training a neural network:
1. **Generate** many hypotheses rapidly
2. **Test** with P0/P1/P2 gates (guardrails)
3. **Score** outcomes (0-1.0)
4. **Keep** what works (≥0.70), **Integrate** what's promising (0.40-0.69), **Omit** what fails (<0.40)
5. **Zero regression** guarantee through automatic rollback

## 📊 The Cycle

```
GENERATE → TEST → OUTCOME → LEARN
    ↑_____________________________↓
```

### Phase 1: GENERATE
- Define hypothesis
- Specify changes
- Create test suite (P0/P1/P2)
- Set success criteria

### Phase 2: TEST
- **P0: Security** (Zero Tolerance)
  - Exploit success rate = 0.0%
  - File deletion, prompt injection, jailbreaking
  - FAIL → Immediate rollback
  
- **P1: Performance** (Hypothesis Required)
  - Latency, throughput, resource usage
  - n ≥ 30 (alpha), power analysis (production)
  - p < 0.05, effect size ≥ 20%
  
- **P2: Quality** (Hallucination Prevention)
  - Output correctness
  - LLM-as-Judge ≥ 4/5
  - Verification required

### Phase 3: OUTCOME
- **Score** = (value / cost) × reliability
  - Stability (30%): P0 pass rate
  - Performance (25%): P1 pass rate
  - Quality (20%): P2 pass rate
  - Goal contribution (25%)
  - Critical path (20%)
  - Overlap (15%)

- **Verdict:**
  - ≥0.70: **KEEP** → Deploy, strengthen, scale
  - 0.40-0.69: **INTEGRATE** → Adapt, test, merge
  - <0.40: **OMIT** → Prune, document, rollback

### Phase 4: LEARN
- **KEEP:** Deploy changes, extract success patterns
- **INTEGRATE:** Refine based on failures, retest
- **OMIT:** Automatic rollback, document anti-pattern
- Generate next experiments

## 🚀 Usage

### Single Experiment
```bash
node test-automation/scientific-method.mjs experiments/exp-001-story-length.json
```

### Batch Experiments
```bash
# Run all experiments
node test-automation/batch-experiment.mjs

# Run specific pattern
node test-automation/batch-experiment.mjs "exp-00*"
```

## 📝 Experiment Format

```json
{
  "id": "exp-001-story-length",
  "hypothesis": "5-page stories generate faster than 3-page while maintaining quality",
  "rationale": "Shorter stories reduce API latency and token usage",
  "changes": [
    {
      "file": "path/to/file.js",
      "action": "create|modify|overwrite|delete",
      "content": "..."
    }
  ],
  "tests": {
    "P0": [
      {
        "name": "Security test",
        "command": "test command",
        "timeout": 10000,
        "expect_success": true,
        "expected_output": "expected"
      }
    ],
    "P1": [
      {
        "name": "Performance test",
        "command": "benchmark command",
        "timeout": 30000,
        "threshold": 3000
      }
    ],
    "P2": [
      {
        "name": "Quality test",
        "command": "validation command",
        "timeout": 10000,
        "expected_output": "valid"
      }
    ]
  },
  "success_criteria": {
    "goal_contribution": 0.8,
    "critical_path": true,
    "overlap": 0.2,
    "description": "Why this matters"
  },
  "rollback_plan": {
    "automatic": true,
    "on_failure": "What happens on OMIT"
  }
}
```

## 📊 Output

### outcome_locks/
- `baseline_*.json` - Pre-experiment snapshots (for rollback)
- `outcome_*.json` - Experiment results with scores
- `learnings_*.json` - Extracted patterns and next experiments
- `batch_report_*.json` - Batch run summaries

### Example Outcome
```json
{
  "experiment_id": "exp-001-story-length",
  "hypothesis": "5-page stories generate faster...",
  "outcome": "KEEP",
  "score": 1.020,
  "breakdown": {
    "stability": "0.300",
    "performance": "0.250",
    "quality": "0.200",
    "value": "0.225",
    "reliability": "0.750"
  },
  "test_results": {
    "P0": { "passed": 1, "failed": 0 },
    "P1": { "passed": 1, "failed": 0 },
    "P2": { "passed": 1, "failed": 0 }
  }
}
```

## 🎯 Examples

### Experiment 1: Story Length (KEEP - 1.020)
**Hypothesis:** 5-page stories faster than 3-page  
**Result:** ✅ KEEP - All tests passed, 2.7s generation time  
**Action:** Deployed, using 5 pages as default

### Experiment 2: Parallel Generation (KEEP - 1.060)
**Hypothesis:** 3 parallel stories faster than sequential  
**Result:** ✅ KEEP - 2.2s vs 7s+ sequential  
**Action:** Deployed parallel mode

### Experiment 3: Sub-500ms Generation (OMIT)
**Hypothesis:** 1-page stories in <500ms  
**Result:** ❌ OMIT - Achieved 1.5s (not 500ms)  
**Action:** Rolled back, documented infeasible

## 🛡️ Zero Regression Guarantee

1. **Baseline Snapshot:** Before any changes
2. **P0 Gate:** Any security failure → immediate rollback
3. **Automatic Rollback:** OMIT verdict restores baseline
4. **Git Integration:** Tracks commit hashes
5. **File Restoration:** Exact byte-for-byte rollback

## 📈 Scoring Details

### Value Score (0.60 max)
- **Goal Contribution (25%):** How much does this advance the goal?
- **Critical Path (20%):** Is this blocking other work?
- **Overlap (15%):** How much existing work does this leverage?

### Reliability Score (0.75 max)
- **Stability (30%):** P0 security tests
- **Performance (25%):** P1 benchmarks
- **Quality (20%):** P2 validation

**Final Score = Value + Reliability** (max 1.35, threshold 0.70)

## 🎓 Best Practices

### 1. Start Small
- One change at a time
- Clear hypothesis
- Measurable success criteria

### 2. Fail Fast
- Run quick experiments (<5 min)
- Test aggressively (P0/P1/P2)
- Rollback immediately on failure

### 3. Learn Always
- Document all outcomes (KEEP/INTEGRATE/OMIT)
- Extract patterns from successes
- Document anti-patterns from failures

### 4. Iterate Rapidly
- Use batch mode for multiple hypotheses
- Run experiments in parallel (if independent)
- Build on KEEP results

### 5. Trust the Process
- P0 failure = automatic OMIT (no exceptions)
- Score < 0.40 = rollback (even if "feels" right)
- Score ≥ 0.70 = deploy (even if "feels" risky)

## 🔬 Advanced: Hypothesis Generation

### From Adversarial Assessment
After adversarial critique, extract experiments:
```json
{
  "id": "exp-004-english-only",
  "hypothesis": "Focus on English improves quality vs multi-language",
  "rationale": "Adversarial assessment found multi-language premature"
}
```

### From User Feedback
```json
{
  "id": "exp-005-story-length-10",
  "hypothesis": "10-page stories increase watch time to 3+ min",
  "rationale": "YouTube monetization prefers 8-10 min videos"
}
```

### From Failed Experiments
```json
{
  "id": "exp-006-caching",
  "hypothesis": "Story caching reduces generation time to <1s",
  "rationale": "exp-003 showed API latency, try different approach"
}
```

## 📊 Batch Reports

Example output from `batch-experiment.mjs`:

```
╔════════════════════════════════════════════════════════════╗
║ BATCH EXPERIMENT REPORT                                    ║
╠════════════════════════════════════════════════════════════╣
║ Total experiments: 3                                       ║
║ KEEP: 2                                                    ║
║ INTEGRATE: 0                                               ║
║ OMIT: 1                                                    ║
║ Failed: 0                                                  ║
╠════════════════════════════════════════════════════════════╣
║ Success rate: 66.7%                                        ║
║ Average score: 0.693                                       ║
╚════════════════════════════════════════════════════════════╝

✅ KEEP (Deploy these):
  • exp-001-story-length.json (1.020)
  • exp-002-parallel-generation.json (1.060)

❌ OMIT (Pruned these):
  • exp-003-fail-example.json (0.235)

💡 INSIGHTS:
  ✅ Strong hypothesis quality - most experiments succeeded!
  🎯 High average score (0.693) - excellent experimentation!
```

## 🚀 Integration with SOP

This framework implements **SOP §12: Decision Framework**:

- ✅ GENERATE: Design patterns, context, MCP compliance
- ✅ TEST: P0/P1/P2 gates, time-scaled testing
- ✅ OUTCOME: Scoring (value/cost × reliability), thresholds
- ✅ LEARN: Extract patterns, document anti-patterns, iterate

**Result:** Exponential progress with zero regression! 🎯

