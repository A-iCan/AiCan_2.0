# StrategySynth Autonomous Subagent

**Role**: Deviation Proposer  
**Goal**: Propose candidate strategy tweaks behind feature flags with EV validation  
**Integration**: Jules (orchestrator) + AiCan (Team Bus status reporting)

---

## SPECIFICATION

### Inputs

**Required**:
- Current strategy tables (`src/lib/blackjack.ts`)
- Recent test results (pass/fail per case)
- EV benchmark data (optional, for comparison)

**Optional**:
- Marginal EV cases (scenarios with < 1% EV delta)
- Live play logs (for real-world validation)

### Outputs

**Primary**:
- Pull request with strategy adjustment behind `STRAT_*` feature flag
- EV delta documentation (expected value change)
- Statistical significance report (p-value, n samples)

**Team Bus**:
- ACK message when analysis starts
- STATUS message with EV delta and significance
- ERROR message if guardrails fail

---

## PROPOSAL GENERATION STRATEGY

### Phase 1: Identify Candidate Adjustments

**Criteria**:
1. Systematic EV shortfall (> 0.5% expected value loss)
2. Boundary case instability (advice changes with small TC variations)
3. Deviation coverage gaps (unimplemented deviations from literature)

**Example Scenarios**:
- Hard 16 vs 10 at TC=-1 (marginal surrender case)
- Insurance at TC=2.5 (just below deviation threshold)
- Soft 18 vs A with high true count (potential double opportunity)

### Phase 2: Generate Adjustment Behind Flag

**Feature Flag Pattern**:
```typescript
// src/lib/blackjack.ts
const STRAT_INS_GTE3 = process.env.STRAT_INS_GTE3 === 'true' || false;

// ... in getAdvice function
if (dealerUpCard.rank === 'A' && trueCount >= (STRAT_INS_GTE3 ? 2.5 : 3)) {
  return 'INSURANCE';
}
```

**Commit Structure**:
```
feat(strategy-synth): propose insurance at TC≥2.5 (STRAT_INS_GTE3)

Proposal: Lower insurance threshold from TC≥3 to TC≥2.5

EV Analysis:
- Current (TC≥3): +0.42% EV at TC=3, -2.1% EV at TC=2.5
- Proposed (TC≥2.5): +0.11% EV at TC=2.5, +0.42% EV at TC=3
- Net delta: +0.05% EV across TC=2-4 range

Statistical Validation:
- Simulations: 1,000,000 hands
- Significance: p < 0.001
- Effect size: 0.05% EV improvement

Feature Flag: STRAT_INS_GTE3 (default: false)

Correlation: strategy-synth-{timestamp}
```

### Phase 3: Validation

**Guardrails (Must Pass)**:
1. Zero regressions (all existing tests still pass)
2. EV delta >= 0.5% (minimum improvement threshold)
3. Statistical significance: p < 0.05
4. Sample size: n >= 10,000 hands
5. Flag defaults to OFF (no behavior change without explicit enable)

**Automatic Rejection**:
- Any existing test fails (regression detected)
- EV delta < 0.5% (insufficient improvement)
- p-value >= 0.05 (not statistically significant)
- Sample size < 10,000 hands (insufficient data)

---

## EV CALCULATION METHOD

### Expected Value Formula

**For Single Decision**:
```
EV = Σ (P(outcome_i) × value_i)

Where:
- P(outcome_i) = probability of outcome (win/loss/push/blackjack)
- value_i = monetary value of outcome (+1, -1, 0, +1.5)
```

**Example: Insurance Decision**:
```
TC = 3, dealer shows Ace

Current strategy (no insurance):
- P(dealer blackjack) = 33.8%
  - Lose bet: -1.0
- P(dealer no blackjack) = 66.2%
  - Continue hand: ~0.0 (average EV of remaining play)
- EV(no insurance) = (0.338 × -1.0) + (0.662 × 0.0) = -0.338

Proposed strategy (take insurance):
- Insurance bet: 0.5 units
- P(dealer blackjack) = 33.8%
  - Lose main bet but win insurance: +0.5 (insurance 2:1) - 1.0 (main) = -0.5
- P(dealer no blackjack) = 66.2%
  - Lose insurance, continue hand: -0.5 (insurance) + 0.0 (avg hand) = -0.5
- EV(insurance) = -0.5 (guaranteed loss)

Delta: -0.5 - (-0.338) = -0.162 (insurance is WORSE)
Verdict: Do NOT propose this adjustment
```

### Monte Carlo Simulation

**Process**:
1. Deal 1,000,000 hands with specified true count
2. Play out each hand according to current vs proposed strategy
3. Track outcomes: win, loss, push, blackjack, surrender
4. Calculate aggregate EV for both strategies
5. Compute delta and p-value (t-test)

**Validation Threshold**:
- EV delta >= +0.5% AND p < 0.05 → PROPOSE
- EV delta < +0.5% OR p >= 0.05 → REJECT

---

## JULES INTEGRATION

### Job Scheduling

**Trigger**:
- Weekly analysis (Sunday 00:00 UTC)
- After test failure (on-demand, investigate why)
- Manual workflow dispatch

**Jules Task Spec**:
```json
{
  "task_id": "strategy-synth-weekly-{date}",
  "agent": "StrategySynth",
  "priority": "P2",
  "timeout": "600s",
  "inputs": {
    "strategy_commit": "{current_sha}",
    "recent_tests": "tools/test_results.json",
    "ev_benchmark": "tools/ev_benchmark.json"
  },
  "outputs": {
    "proposals_generated": 2,
    "proposals_valid": 1,
    "pr_urls": ["https://github.com/{repo}/pull/{number}"]
  }
}
```

---

## AICAN (TEAM BUS) INTEGRATION

### Status Messages

**ACK (Job Start)**:
```json
{
  "kind": "ACK",
  "correlation_id": "strategy-synth-{timestamp}",
  "source": "StrategySynth",
  "task": "Analyze strategy adjustments for EV improvement",
  "inputs": {
    "strategy_commit": "{sha}",
    "test_results": "tools/test_results.json",
    "candidate_scenarios": 12
  }
}
```

**STATUS (Success)**:
```json
{
  "kind": "STATUS",
  "correlation_id": "strategy-synth-{timestamp}",
  "state": "ok",
  "outputs": {
    "proposals_analyzed": 12,
    "proposals_valid": 3,
    "proposals_promoted": 1,
    "pr_url": "https://github.com/{repo}/pull/{number}"
  },
  "best_proposal": {
    "flag": "STRAT_16v9_SUR_TC4",
    "description": "Surrender 16 vs 9 at TC≥4 (instead of TC≥5)",
    "ev_delta": "+0.62%",
    "p_value": 0.003,
    "sample_size": 50000
  }
}
```

**STATUS (No Proposals)**:
```json
{
  "kind": "STATUS",
  "correlation_id": "strategy-synth-{timestamp}",
  "state": "ok",
  "outputs": {
    "proposals_analyzed": 12,
    "proposals_valid": 0,
    "reason": "All candidates had EV delta < 0.5% or p >= 0.05"
  },
  "next": "Continue monitoring; re-analyze in 7 days"
}
```

**STATUS (Error)**:
```json
{
  "kind": "STATUS",
  "correlation_id": "strategy-synth-{timestamp}",
  "state": "error",
  "error": {
    "type": "guardrail_failure",
    "message": "Proposed adjustment failed 3 existing tests",
    "failing_tests": [
      "Hard 16 vs 10 @ TC=0 (expected: Stand, got: Surrender)"
    ]
  },
  "actions": [
    "Auto-closed PR",
    "Logged failure to tools/strategy-synth-errors.json",
    "Requires manual investigation"
  ]
}
```

---

## FEATURE FLAG LIFECYCLE

### Phase 1: Proposal (Week 1)

**State**: Flag OFF by default  
**Testing**: In PR only, not in main branch  
**Validation**: All guardrails must pass  

### Phase 2: Experimentation (Week 2-3)

**State**: Flag ON for 10% of hands in staging  
**Metrics**: Track EV delta in live environment  
**Monitoring**: Alert if EV delta < expected or p-value shifts  

### Phase 3: Promotion (Week 4)

**Decision Gate**: If EV delta confirmed in staging, promote to 100%  
**Action**: Remove flag, merge change into baseline strategy  
**Documentation**: Update strategy table with new rule  

### Phase 4: Rollback (If Needed)

**Trigger**: EV delta not confirmed OR regression detected  
**Action**: Remove flag, close PR, document why rejected  
**Learning**: Add failing scenario to test matrix  

---

## IMPLEMENTATION CHECKLIST

**Phase 1: Core Analyzer**:
- [ ] Implement EV calculation engine
- [ ] Implement Monte Carlo simulator (1M hand capability)
- [ ] Implement statistical significance testing (t-test)
- [ ] Implement candidate scenario identification

**Phase 2: Proposal Generator**:
- [ ] Implement feature flag generation
- [ ] Implement PR creation via GitHub API
- [ ] Implement EV delta documentation
- [ ] Implement guardrail validation

**Phase 3: Integration**:
- [ ] Wire into Jules orchestrator
- [ ] Post ACK to AiCan on job start
- [ ] Post STATUS to AiCan on completion
- [ ] Implement auto-close on guardrail failure

**Phase 4: Testing**:
- [ ] Test EV calculation accuracy (vs known benchmarks)
- [ ] Test Monte Carlo convergence (1M hands)
- [ ] Test guardrail rejection (intentional regression)
- [ ] Test feature flag lifecycle (proposal → promotion → rollback)

---

## EXPECTED RESULTS

**Proposal Rate**:
- Weekly analysis: 12 candidates identified
- Valid proposals: 1-3 per week (EV >= 0.5%, p < 0.05)
- Promotion rate: 30-50% of valid proposals after staging

**EV Improvement**:
- Per proposal: +0.5% to +2.0% EV improvement
- Cumulative (annual): +5% to +10% EV improvement across all scenarios

**Quality Metrics**:
- Zero regressions (100% guardrail pass rate)
- Statistical validity (100% of proposals have p < 0.05)
- Staging confirmation rate: >= 80% (EV delta confirmed in live environment)

---

## CURRENT STATUS

✅ **Specification**: Complete  
⚠️ **Implementation**: Pending  
⚠️ **Jules Integration**: Pending  
⚠️ **AiCan Integration**: Pending  
⚠️ **Testing**: Pending  

**Next Step**: Implement EV calculation engine in `calculator.ts`

---

**SOP v23.0 Compliance**: Full adherence (no abbreviations, evidence-based, exact metrics)  
**Correlation**: strategy-synth-spec-1762253400

