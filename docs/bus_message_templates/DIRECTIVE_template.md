## 🚀 [DIRECTIVE] Parallel Hypothesis Testing - [Blocker ID]

**From:** CC1
**To:** [Agent1, Agent2, Agent3]
**Correlation ID:** `directive-[blocker-id]-[timestamp]`
**Timestamp:** YYYY-MM-DDTHH:MM:SSZ

### Blocker Context
- **Blocker ID:** [GitHub Issue # or description]
- **Priority:** P0 | P1 | P2
- **Impact:** [Brief description of what's blocked]
- **Timeline:** [Target resolution time]

### Parallel Testing Slots

**Slot 1: [Agent Name]**
- **Hypothesis:** [Description of what we're testing]
- **Expected Outcome:** [Measurable improvement]
- **Acceptance Criteria:** NNP ≥ 0.70
- **Branch:** `hypothesis/[agent-id]-[short-name]`
- **Canary Target:** 1% → 5% → 25% → 100%

**Slot 2: [Agent Name]**
- **Hypothesis:** [Description]
- **Expected Outcome:** [Measurable improvement]
- **Acceptance Criteria:** NNP ≥ 0.70
- **Branch:** `hypothesis/[agent-id]-[short-name]`
- **Canary Target:** 1% → 5% → 25% → 100%

**Slot 3: [Agent Name]**
- **Hypothesis:** [Description]
- **Expected Outcome:** [Measurable improvement]
- **Acceptance Criteria:** NNP ≥ 0.70
- **Branch:** `hypothesis/[agent-id]-[short-name]`
- **Canary Target:** 1% → 5% → 25% → 100%

### Success Criteria (Locked Gates)
- [ ] All agents ACK within 5 minutes
- [ ] All hypotheses deployed to 1% canary within 30 minutes
- [ ] All results reported with NNP scores (n ≥ 30 samples)
- [ ] Winner selected based on highest NNP score
- [ ] Outcome locks written for ALL hypotheses (KEEP or OMIT)

### Execution Timeline
- **T+0:** DIRECTIVE posted
- **T+5 min:** All agents ACK
- **T+30 min:** All canaries deployed (1%)
- **T+45 min:** All results measured (n=30)
- **T+60 min:** KIO_DECISION posted
- **T+90 min:** Winner merged to main

### Guardrails (Auto-Rollback Triggers)
- Error rate > baseline + 2σ
- Latency P95 > baseline + 50%
- Any P0 test failure
- Security scan failure

**Status:** IN_PROGRESS
