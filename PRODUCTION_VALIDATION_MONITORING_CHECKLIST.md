# Production Validation Monitoring Checklist

**Date**: 2025-11-06
**Authority**: Standard Operating Procedure v24.1
**Purpose**: Real-world validation of hyp_hit_14 strategy from laboratory predictions
**Principle**: Let Science Lead - Data-Driven Decisions Only

---

## Overview

This checklist defines the operational procedures for monitoring hyp_hit_14 (Always Hit 14 vs Dealer 10) during Phase 1 soft launch. The goal is to validate laboratory predictions (+9.94% win rate improvement) against real player data.

---

## Pre-Launch Validation (Week 1)

### Code Quality Checks

**Unit Tests - Strategy Logic**
```python
Test Case 1: Player 14 vs Dealer 10
  Input: Hand with value 14, dealer upcard 10
  Expected: "H" (Hit)
  Verify: Strategy returns "H" consistently

Test Case 2: Player 14 vs Other Dealer Cards
  Input: Hand with value 14, dealer cards 2-9, Ace
  Expected: Use basic strategy (not "H")
  Verify: Strategy delegates to BasicStrategy for non-10 cases

Test Case 3: Soft 14 (Ace + 3)
  Input: Soft 14 hand, dealer 10
  Expected: Use basic strategy (soft hands different rules)
  Verify: Strategy correctly identifies hard vs soft

Test Case 4: Registry Metadata
  Input: STRATEGY_REGISTRY["hit_14_vs_10"]
  Expected: All fields present and correct
  Verify: hypothesis_id, effect_size, p_value, etc. match Week 3 results
```

**Integration Tests - Game Engine**
```python
Test Case 1: Strategy Registered
  Verify: OptimizedStrategies.create_strategy_func("hit_14_vs_10") returns callable
  Verify: Callable matches hit_14_vs_10 function

Test Case 2: Strategy Execution
  Simulate: 100+ hands using hyp_hit_14 strategy
  Verify: No unhandled exceptions
  Verify: Win rate calculates correctly
  Verify: Strategy decisions logged

Test Case 3: Rollback Capability
  Simulate: Switch between basic and hit_14_vs_10 strategies
  Verify: Feature flag switching works correctly
  Verify: Game state consistent after switch

Test Case 4: Decision Logging
  Simulate: 50 hands with 14 vs 10 decisions
  Verify: All decisions logged with timestamp
  Verify: Log format consistent and parseable
```

**Staging Validation**
- [ ] Deploy to staging environment
- [ ] Run 500+ hand simulation with monitoring
- [ ] Verify win rate in expected range (40-60% acceptable)
- [ ] Check error logs for any exceptions
- [ ] Validate database logging (decision_log.db)
- [ ] Test rollback procedure (disable feature flag)
- [ ] Confirm data pipeline captures all decisions

### Infrastructure Verification

**Monitoring Dashboard Setup**
- [ ] Real-time win rate display (current %, target +9.94%)
- [ ] Hand count counter (cumulative)
- [ ] Decision frequency (% of hands with 14 vs 10)
- [ ] Error rate indicator (expect 0)
- [ ] System health metrics (response time, latency)

**Alert Configuration**
- [ ] Alert: Win rate drops below 42% with n ≥ 100 (major regression)
- [ ] Alert: Error rate exceeds 0.1% (system issues)
- [ ] Alert: No hands processed in last 1 hour (pipeline issue)
- [ ] Alert: Database connection fails (logging issue)
- [ ] Alert: Feature flag state change (manual verification)

**Data Collection Pipeline**
- [ ] Each hand creates log entry: timestamp, player hand, dealer card, strategy decision, outcome
- [ ] Logs written to decision_log.db atomically (no data loss)
- [ ] Query to count total hands: `SELECT COUNT(*) FROM hands_14_vs_10_with_hit_14`
- [ ] Query to calculate win rate: `SELECT COUNT(CASE WHEN outcome='WIN' THEN 1 END) / COUNT(*) * 100 FROM decision_log`
- [ ] Logs readable by analytics pipeline

**Feature Flag System**
- [ ] Feature flag "hyp_hit_14" created in flag management system
- [ ] Default state: DISABLED
- [ ] Can enable for percentage of users (1%, 10%, 50%, 100%)
- [ ] Can disable instantly (instant rollback)
- [ ] Rollout history logged for audit trail

### Team Preparation

**Documentation**
- [ ] Deployment procedure documented (step-by-step)
- [ ] Monitoring dashboard walkthrough recorded
- [ ] Rollback procedure documented and tested
- [ ] Escalation contacts: Engineering, DevOps, Analytics, Product leads
- [ ] Decision gate criteria clearly written and agreed upon

**Team Training**
- [ ] Deployment engineer trained on procedure (dry run completed)
- [ ] On-call support trained on monitoring alerts (alert tests passed)
- [ ] Analytics team trained on data extraction and analysis
- [ ] Product team trained on decision gate process and criteria
- [ ] Executive team briefed on timeline and decision points

**Contingency Planning**
- [ ] What if strategy causes win rate to drop? (Rollback immediately)
- [ ] What if data pipeline fails? (Disable flag, investigate, re-enable after fix)
- [ ] What if decision frequency too low to get n=100? (Extend monitoring period)
- [ ] What if team unavailable during critical decision point? (Delegation plan)

---

## Soft Launch Execution (Week 2)

### Days 1-2: Deployment

**Pre-Deployment Checklist**
- [ ] All code review approvals received
- [ ] All unit and integration tests passing (100%)
- [ ] Staging validation complete and successful
- [ ] Monitoring dashboards live and tested
- [ ] Team on-call and prepared
- [ ] Communication plan executed (notify stakeholders)

**Deployment Steps**
1. [ ] Enable feature flag for 1% of users
2. [ ] Monitor error logs for 5 minutes (expect 0 errors)
3. [ ] Check monitoring dashboard (displaying real data)
4. [ ] Verify data logging to decision_log.db
5. [ ] Record baseline metrics: Current win rate, hand count = 0
6. [ ] Notify team: "Deployment complete, soft launch live"

**First Hour Monitoring**
- [ ] Error logs reviewed every 10 minutes (expect 0)
- [ ] Dashboard refreshing and showing data (expect n=10-20 hands)
- [ ] No user complaints or issues reported
- [ ] Decision logging working (verify 1-2 actual decisions logged)
- [ ] Decision: Continue monitoring or rollback (almost always continue)

### Days 3-7: Data Collection

**Daily Monitoring Report** (Each morning, by 9 AM)

**Report Template**:
```
DATE: [Date]
SAMPLE SIZE: n = [Count of hands with 14 vs 10 decisions using hit_14_vs_10]
WIN RATE: [Wins / Total] = [%]
HANDS PLAYED: [Total hands across all users]
ERRORS: [Count of logged errors since launch]
ALERTS TRIGGERED: [Any alerts since last report?]

DECISION FREQUENCY:
  Expected: 3-5% of hands
  Actual: [Count] / [Total hands] = [%]

COMPARISON TO PREDICTION:
  Laboratory Prediction: +9.94% win rate improvement
  Baseline: 45.0%
  Expected with strategy: 54.94%
  Actual: [%]
  Gap: [Actual - Baseline] = [%]

OBSERVATIONS:
  - [Any patterns, anomalies, or issues noted?]
  - [Are win rates trending up, down, or stable?]
  - [Any correlation with time of day or user segments?]

ACTION ITEMS:
  - [Continue monitoring? Extend period? Investigate?]
```

**Daily Verification Queries**

Run these SQL queries each morning to verify data integrity:

```sql
-- Total hands with 14 vs 10 decision and hit_14_vs_10 strategy
SELECT COUNT(*) as hands_with_strategy
FROM decision_log
WHERE strategy = 'hit_14_vs_10'
  AND player_hand = 14
  AND dealer_upcard = 10;

-- Win rate calculation
SELECT
  ROUND(COUNT(CASE WHEN outcome='WIN' THEN 1 END) * 100.0 / COUNT(*), 2) as win_rate_pct
FROM decision_log
WHERE strategy = 'hit_14_vs_10';

-- Error count (should be 0)
SELECT COUNT(*) as error_count
FROM error_logs
WHERE created_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR);

-- Feature flag state verification
SELECT flag_name, enabled, enabled_percentage
FROM feature_flags
WHERE flag_name = 'hyp_hit_14';
```

**Decision Frequency Check**

Expected: 14 vs 10 scenario appears in 3-5% of hands (approximately)

```sql
-- Calculate decision frequency
SELECT
  COUNT(CASE WHEN player_hand=14 AND dealer_upcard=10 THEN 1 END) as hands_14_vs_10,
  COUNT(*) as total_hands,
  ROUND(COUNT(CASE WHEN player_hand=14 AND dealer_upcard=10 THEN 1 END) * 100.0 / COUNT(*), 2) as pct
FROM decision_log
WHERE created_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR);
```

If frequency is very low (< 0.5%), note that reaching n=100 may take longer than 1 week.

### Days 7-14: Weekly Analysis & Decision Gate

**Week 2 Decision Gate** (End of Day 14)

**Prerequisites for Decision**:
- [ ] Sample size: n ≥ 100 hands with hit_14_vs_10 strategy ✓
- [ ] Data quality: No data pipeline failures or major gaps ✓
- [ ] System stability: Error rate = 0 or < 0.1% ✓
- [ ] Team readiness: All systems operational and monitored ✓

**Data Analysis Required**

1. **Descriptive Statistics**
   ```
   Total hands with hit_14_vs_10: [n]
   Win rate: [%]
   Confidence interval (95%): [lower] to [upper]
   ```

2. **Hypothesis Test**
   ```
   H0: Improvement = 0 (no difference from baseline)
   H1: Improvement > 0 (positive improvement)

   Test: Binomial test
   Baseline win rate: p0 = 45% (0.45)
   Observed win rate: p = [actual %]
   Sample size: n = [count]
   P-value: [calculated]

   Decision:
     If p-value < 0.05: Significant improvement (reject H0)
     If p-value ≥ 0.05: No significant improvement (fail to reject H0)
   ```

3. **Comparison to Prediction**
   ```
   Laboratory prediction: +9.94% improvement
   Expected win rate: 54.94%

   Actual win rate: [%]
   Difference from prediction: [%]

   Assessment:
     Within 50% of prediction? ([actual - 45%] ≥ 4.97%?)
     Acceptable? YES / NO / INCONCLUSIVE
   ```

**Decision Logic**

```
IF sample_size < 100:
  DECISION: EXTEND MONITORING
  Duration: Continue for 1-2 more days
  Next check: When n >= 100

ELSE IF actual_win_rate >= 45% AND no_critical_errors:
  DECISION: PROCEED WITH FULL ROLLOUT
  Reasoning: No regression, system stable
  Next action: Expand to 10% of users on Day 15

ELSE IF actual_win_rate < 40% AND sample_size >= 100:
  DECISION: IMMEDIATE ROLLBACK
  Reasoning: Catastrophic regression detected
  Next action: Disable feature flag, notify team, post-mortem

ELSE IF actual_win_rate 40-45% AND sample_size >= 100:
  DECISION: CONTINUE MONITORING
  Duration: Extend to 200+ hands
  Reasoning: Marginal result, need more data
  Next check: Day 21 after 200 hands
```

**Approval Authority**: Product Manager (with input from Analytics and Engineering)

---

## Continued Monitoring (Weeks 2-3+)

### Weekly Reporting (Every Sunday)

**Report Contents**:

1. **Executive Summary**
   - Current status (deployment percentage)
   - Key metric: win rate vs prediction
   - Go/no-go decision or status update

2. **Detailed Metrics**
   - Sample size (cumulative hands with hit_14_vs_10)
   - Win rate (point estimate + 95% CI)
   - Comparison to baseline (45%)
   - Comparison to prediction (+9.94%)
   - Error rate and system health
   - Decision frequency (% of hands)

3. **Statistical Analysis**
   - Hypothesis test result (p-value if applicable)
   - Effect size calculation
   - Confidence level assessment
   - Sample size adequacy check

4. **Visual Dashboard**
   - Win rate trend line (daily or weekly)
   - Sample size accumulation curve
   - Confidence interval narrowing over time
   - Comparison band (±50% of prediction)

5. **Anomalies or Concerns**
   - Any unusual patterns?
   - Correlation with external factors?
   - Users or segments behaving differently?
   - System performance issues?

6. **Next Week Outlook**
   - Expected sample size by next Sunday
   - Confidence in measurement accuracy
   - Any blockers or risks?
   - Decision point timeline

### Rollout Progression (Week 2-3+)

**Stage 1: Soft Launch (Days 6-14)**
- Deployment: 1% of users
- Target sample size: n ≥ 100 hands
- Decision: Continue to full rollout? YES / NO / EXTEND

**Stage 2: Initial Rollout (Days 15-21)** - *Only if Stage 1 approved*
- Deployment: 10% of users
- Target sample size: n ≥ 500 hands
- Monitoring: Daily win rate tracking, alert system active
- Decision: Increase to 50%? YES / NO / INVESTIGATE

**Stage 3: Expanded Rollout (Days 22-28)** - *Only if Stage 2 approved*
- Deployment: 50% of users
- Target sample size: n ≥ 1,000 hands
- Monitoring: Weekly statistical analysis
- Decision: Full rollout to 100%? YES / NO / INVESTIGATE

**Stage 4: Full Deployment (Day 28+)** - *Only if Stage 3 approved*
- Deployment: 100% of users
- Long-term monitoring: Monthly reports
- Decision: Permanent strategy? YES / DISABLE / PHASE 2

---

## Critical Thresholds & Alerts

### Auto-Rollback Triggers (Immediate Action)

**Trigger 1: Catastrophic Error Rate**
- Condition: Error rate > 0.1% with n ≥ 50
- Action: Disable feature flag immediately
- Reason: System stability compromised
- Recovery: Investigate root cause, fix, re-deploy

**Trigger 2: Extreme Regression**
- Condition: Win rate < 40% with n ≥ 100
- Action: Disable feature flag immediately
- Reason: Strategy causing major player loss
- Recovery: Analysis required before re-deployment

**Trigger 3: Data Pipeline Failure**
- Condition: No hands logged in last 2 hours (or >10% missing)
- Action: Disable feature flag immediately
- Reason: Can't measure impact without logging
- Recovery: Fix logging infrastructure, clear flag, retry

**Trigger 4: Feature Flag Malfunction**
- Condition: Unable to enable/disable flag or verify state
- Action: Disable manually, escalate to DevOps
- Reason: Can't control deployment
- Recovery: Investigate flag system, test, retry

### Manual Review Triggers (Investigation Required)

**Trigger 1: Marginal Regression**
- Condition: Win rate 40-45% with n ≥ 100
- Action: Continue monitoring, extend to n ≥ 200
- Reason: Result inconclusive, more data needed
- Timeline: Re-evaluate in 3-5 days

**Trigger 2: Slow Decision Frequency**
- Condition: 14 vs 10 appears in < 1% of hands (slow accumulation)
- Action: Continue monitoring with longer timeline
- Reason: May need 2-3 weeks to reach n=100
- Timeline: Extend monitoring but don't rollback

**Trigger 3: Unusual Pattern**
- Condition: Win rate trending negative over time (even if above 40%)
- Action: Investigate segment or time correlation
- Reason: May be confounding factor, not strategy failure
- Timeline: Analyze before rollout expansion

---

## Data Integrity & Verification

### Hand Decision Log Structure

Each logged hand should have:
```json
{
  "timestamp": "2025-11-06T14:23:45Z",
  "player_hand": {
    "cards": ["14"],
    "value": 14,
    "is_soft": false
  },
  "dealer_upcard": {
    "rank": "10",
    "value": 10
  },
  "strategy": "hit_14_vs_10",
  "decision": "H",
  "outcome": "WIN",
  "user_id": "user_123",
  "session_id": "session_456"
}
```

### Data Quality Checks (Daily)

```python
# Check 1: No null values in critical fields
SELECT COUNT(*)
FROM decision_log
WHERE timestamp IS NULL
   OR player_hand IS NULL
   OR dealer_upcard IS NULL
   OR strategy IS NULL
   OR decision IS NULL
   OR outcome IS NULL;
# Expected: 0

# Check 2: Timestamp ordering (no time travel)
SELECT COUNT(*)
FROM decision_log
WHERE timestamp > NOW();
# Expected: 0

# Check 3: Valid decisions (H, S, D, P, B)
SELECT DISTINCT decision
FROM decision_log
WHERE strategy = 'hit_14_vs_10';
# Expected: Only "H" (or "H" + expected alternatives if player has split pairs)

# Check 4: Valid outcomes (WIN, LOSE, PUSH)
SELECT DISTINCT outcome
FROM decision_log
WHERE strategy = 'hit_14_vs_10';
# Expected: Only "WIN", "LOSE", "PUSH"

# Check 5: Referential integrity
SELECT COUNT(*)
FROM decision_log
WHERE strategy = 'hit_14_vs_10'
  AND (player_hand != 14 OR dealer_upcard != 10);
# Expected: 0 (all records should have 14 vs 10)
```

### Win Rate Validation

**Calculate using multiple methods** (all should agree):

```sql
-- Method 1: Simple count
SELECT
  COUNT(CASE WHEN outcome='WIN' THEN 1 END) as wins,
  COUNT(*) as total,
  ROUND(COUNT(CASE WHEN outcome='WIN' THEN 1 END) * 100.0 / COUNT(*), 4) as pct
FROM decision_log
WHERE strategy = 'hit_14_vs_10';

-- Method 2: Date range (verify daily consistency)
SELECT
  DATE(timestamp) as date,
  COUNT(CASE WHEN outcome='WIN' THEN 1 END) as wins,
  COUNT(*) as total,
  ROUND(COUNT(CASE WHEN outcome='WIN' THEN 1 END) * 100.0 / COUNT(*), 4) as pct
FROM decision_log
WHERE strategy = 'hit_14_vs_10'
GROUP BY DATE(timestamp)
ORDER BY date;

-- Method 3: By user segment (check for bias)
SELECT
  user_segment,
  COUNT(CASE WHEN outcome='WIN' THEN 1 END) as wins,
  COUNT(*) as total,
  ROUND(COUNT(CASE WHEN outcome='WIN' THEN 1 END) * 100.0 / COUNT(*), 4) as pct
FROM decision_log
WHERE strategy = 'hit_14_vs_10'
GROUP BY user_segment
ORDER BY pct DESC;
```

**All methods must produce same overall win rate** (within rounding error)

---

## Escalation Procedures

### Alert Response Times

| Alert | Response Time | Assignee | Action |
|-------|---------------|----------|--------|
| Error rate > 0.1% | 5 minutes | Engineering | Investigate, potentially rollback |
| Win rate < 40% | 5 minutes | Engineering + Product | Rollback immediately, post-mortem |
| No hands logged 2 hours | 15 minutes | DevOps + Engineering | Investigate data pipeline |
| Database connection fails | 5 minutes | DevOps | Restore connection, verify data integrity |
| Feature flag not responding | 5 minutes | DevOps | Manual disable, investigate flag system |

### Escalation Chain

1. **Level 1**: On-call engineer (5 min response)
2. **Level 2**: Engineering lead (if no response in 10 min)
3. **Level 3**: Product manager (if blocking go/no-go decision)
4. **Level 4**: Executive sponsor (if strategy requires immediate rollback)

### Rollback Authority

- **Automatic rollback**: Engineering + on-call engineer (error rate > 0.1%)
- **Manual rollback**: Product manager (win rate < 40%, data pipeline failure)
- **Override decision**: Executive sponsor (if urgent)

---

## Success Criteria: What Does "Success" Look Like?

### Week 2 Success (Soft Launch Phase)
- ✅ Sample size n ≥ 100 hands collected
- ✅ Win rate ≥ 45% (no regression)
- ✅ Error rate = 0 or < 0.1% (system stable)
- ✅ Decision logging working correctly
- ✅ Monitoring alerts functional
- ✅ Team confident in proceeding to next phase

### Week 3 Success (Expanded Rollout Phase)
- ✅ Sample size n ≥ 500 hands
- ✅ Win rate trajectory positive (trending upward or stable)
- ✅ Statistical analysis shows meaningful improvement (p < 0.05 or substantial effect)
- ✅ No regression concerns identified
- ✅ System stability maintained

### Week 4+ Success (Full Deployment Phase)
- ✅ Sample size n ≥ 1,000 hands
- ✅ Actual win rate within 50% of prediction (actual ≥ 49.97%)
- ✅ Long-term trend confirms improvement is stable
- ✅ User engagement unaffected or improved
- ✅ Strategy approved for permanent deployment

---

## Lessons Learned & Continuous Improvement

### Measurement Feedback Loop

After each decision point, capture learnings:

1. **What did theory predict?** (Laboratory n=175 results)
2. **What did we actually observe?** (Production n=100+ results)
3. **What was the gap?** (Prediction - Actual)
4. **Why did the gap occur?** (If any)
5. **What should we adjust for Phase 2?** (Hypothesis generation, thresholds, etc.)

### Documentation After Phase 1

- Final report: Theory vs Practice comparison
- Video case study: How production validation worked
- Lessons for Phase 2: Research improvements based on production insights
- Iteration cycle: Use production data to generate better hypotheses for Phase 2

---

## Next Steps (Today)

**Immediate Actions**:
1. [ ] Schedule deployment date with engineering (Week 1)
2. [ ] Finalize monitoring dashboard design
3. [ ] Confirm alert thresholds with team
4. [ ] Set up data export pipeline for analytics
5. [ ] Brief all stakeholders on Phase 1 MVP launch

**Timeline**:
- **Today (2025-11-06)**: Finalize checklist and procedures
- **Week 1**: Code review, testing, infrastructure setup
- **Week 1 (Day 5)**: Go/no-go decision for soft launch
- **Week 2 (Days 6-7)**: Soft launch deployment
- **Week 2 (Day 14)**: Weekly decision gate (continue or rollback)

---

**Authority**: Standard Operating Procedure v24.1
**Status**: Ready for Execution
**Principle**: Let Science Lead - Real-World Data Drives All Decisions

