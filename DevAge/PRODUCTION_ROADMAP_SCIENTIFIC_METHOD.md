# Production Roadmap: [A]iCan Scientific Method Framework
**Status**: Pivoting from prototype to production
**Gmail API**: Already configured in subagent ✅
**Critical Path**: 5 priority fixes for production readiness
**Timeline**: Parallel execution across work streams

---

## CRITICAL PATH: 5 PRIORITY FIXES

### Priority 1: Metric Normalization (IMMEDIATE - 2 hours)
**Location**: `aican_scientific_method.py:90-107` (HypothesisResult.get_score)

**Current Code**:
```python
# ❌ BROKEN: Assumes all metrics 0-100
score = min(metric.value, 100.0)  # Works for %, fails for costs
score = max(0, 100 - metric.value)  # Inverts without understanding scale
```

**Fix Required**:
```python
# ✅ PRODUCTION: Per-metric normalization
def normalize_metric(value, metric_type):
    if metric_type == "open_rate":
        return value  # Already 0-100
    elif metric_type == "cost_per_lead":
        # Normalize to 0-100 scale (assumes $0.50-$5.00 range)
        return max(0, min(100, 100 * (5.0 - value) / 4.5))
    elif metric_type == "time_to_reply":
        # Normalize seconds to 0-100 (assumes 0-86400s range)
        return max(0, min(100, 100 * (1 - value / 86400)))
```

**Acceptance Criteria**:
- [ ] Each metric has defined min/max bounds
- [ ] Scoring produces 0-100 range for all metric types
- [ ] Can handle real Gmail metrics (open_rate, reply_rate, time_to_open, etc.)

---

### Priority 2: Statistical Hypothesis Testing (2 hours)
**Location**: `aican_scientific_method.py:305-360` (apply_guardrails)

**Current Code**:
```python
# ❌ BROKEN: Just percentage comparison, no significance
if improvement_pct < -self.regression_threshold_pct:
    regression_detected = True
```

**Fix Required**:
```python
# ✅ PRODUCTION: Statistical significance testing
from scipy import stats

def apply_guardrails_statistical(results, baseline):
    for result in results:
        for metric_name, metric in result.metrics.items():
            baseline_metric = baseline_metrics.get(metric_name)

            # T-test for significance (requires sample_size)
            if result.sample_size >= 30:
                t_stat, p_value = stats.ttest_ind(
                    [metric.value] * result.sample_size,  # This is simplified
                    [baseline_metric.value] * baseline_sample_size,
                    equal_var=False
                )

                # Only flag regression if statistically significant AND practical
                if p_value < 0.05 and improvement_pct < -5:
                    regression_detected = True
```

**Acceptance Criteria**:
- [ ] Uses scipy.stats for t-tests
- [ ] Checks p-value < 0.05 for significance
- [ ] Requires minimum sample sizes (n≥30)
- [ ] Applies Bonferroni correction for 3+ metrics
- [ ] Confidence intervals calculated and logged

---

### Priority 3: Gmail Subagent Integration (Parallel - Owner: Gmail Subagent)
**Status**: Already configured ✅
**Our Role**: Consume metrics from subagent

**Integration Points**:
```python
# In aican_scientific_method.py
async def execute_tests(...) -> List[HypothesisResult]:
    # Instead of simulated metrics:

    # Call Gmail subagent to send batch
    gmail_metrics = await gmail_subagent.batch_send_with_tracking(
        leads=leads,
        variants=hypotheses,
        campaign_id=f"experiment_{self.iteration}"
    )

    # Collect real metrics after waiting period
    # (24h for open rate, 48h for reply rate)
    await asyncio.sleep(86400)  # 24 hours
    real_metrics = await gmail_subagent.get_campaign_metrics(campaign_id)
```

**Acceptance Criteria**:
- [ ] Removes all simulated metrics from scientific method
- [ ] Waits appropriate time for email engagement (24-48h)
- [ ] Consumes real metrics from Gmail subagent
- [ ] Handles async/await for background tracking

---

### Priority 4: Pattern Extraction (Semantic) (3 hours)
**Location**: `aican_ml_optimization_engine.py:118-168`

**Current Code**:
```python
# ❌ BROKEN: Hashes full text, loses semantic meaning
subject_key = self._hash_text(subject)
patterns[f"subject_{subject_key}"]["success"] += 1
```

**Fix Required**:
```python
# ✅ PRODUCTION: Extract semantic features
def extract_patterns_semantic(successful_variants):
    patterns = defaultdict(lambda: {"success": 0, "total": 0})

    for variant in successful_variants:
        # Extract discrete features, not hashes
        subject = variant.get("variant", {}).get("subject", "")

        # Feature extraction instead of hashing
        if "urgent" in subject.lower():
            patterns["subject_urgency_high"]["success"] += 1
            patterns["subject_urgency_high"]["total"] += 1

        if "question" in subject.lower():
            patterns["subject_question_explicit"]["success"] += 1
            patterns["subject_question_explicit"]["total"] += 1

        # Tone features
        tone = variant.get("variant", {}).get("tone", "")
        patterns[f"tone_{tone}"]["success"] += 1
        patterns[f"tone_{tone}"]["total"] += 1

        # Personalization features
        if variant.get("variant", {}).get("personalization"):
            patterns["personalization_enabled"]["success"] += 1
            patterns["personalization_enabled"]["total"] += 1
```

**Acceptance Criteria**:
- [ ] Extracts semantic features (urgency, questions, tone, personalization)
- [ ] Minimum 10 trials before pattern promotion (not 2)
- [ ] Pattern interactions tracked (urgency × personalization)
- [ ] Hashes removed entirely

---

### Priority 5: Honest Projections (1 hour)
**Location**: All documentation and marketing language

**Remove These**:
- ❌ "5-15% daily improvement guaranteed"
- ❌ "Exponential acceleration curve"
- ❌ "50%+ open rate in month 1"
- ❌ "Zero regression guarantee"

**Replace With**:
- ✅ "Expected improvement: 2-5% per iteration (data-dependent)"
- ✅ "Realistic timeline: 50%+ open rate in 6-8 weeks"
- ✅ "Regression protection: 95% confidence guardrail"
- ✅ "Improvement curve depends on initial baseline and data quality"

**Acceptance Criteria**:
- [ ] All marketing claims removed from code comments
- [ ] Honest projections documented
- [ ] Realistic timelines communicated

---

## EXECUTION PLAN

### Week 1: Statistical Foundation
```
Monday: Priority 1 (Metric Normalization) - 2h
Tuesday: Priority 2 (Statistical Testing) - 2h
Wednesday: Priority 4 (Pattern Extraction) - 3h
Thursday: Priority 5 (Honest Projections) - 1h
Friday: Testing & Validation - 4h
```

### Week 2: Gmail Integration & Testing
```
Monday-Wednesday: Work with Gmail subagent team on real metrics
Thursday-Friday: End-to-end testing with real lead batch
```

### Week 3: Pilot Execution
```
Launch Phase 6 with 45-lead batch
Real metrics collection (24-48h window)
First iteration results analysis
```

---

## PARALLEL WORKSTREAMS

**Stream A (You): Framework Fixes**
- Metric normalization
- Statistical testing
- Pattern extraction
- Honest projections
- Testing & validation

**Stream B (Gmail Subagent): Real Metrics**
- OAuth 2.0 configuration
- Batch send integration
- Pixel tracking setup
- Webhook listeners
- Metrics aggregation

**Both Streams**: Integration points at week 2

---

## DEFINITION OF "PRODUCTION READY"

Framework is production-ready when:

✅ **Metrics**: All metrics normalized and tested
✅ **Statistics**: T-tests, p-values, confidence intervals working
✅ **Integration**: Consuming real Gmail metrics (not simulated)
✅ **Patterns**: Semantic features, minimum 10 trials
✅ **Honesty**: All marketing claims removed, realistic projections
✅ **Testing**: Pilot with 45 leads, actual engagement measured
✅ **Documentation**: Clear limitations and assumptions

---

## SUCCESS CRITERIA

When complete, framework will:
1. Calculate meaningful performance scores across different metric types
2. Use statistical significance (p<0.05) for regression detection
3. Consume real email engagement metrics from Gmail subagent
4. Extract generalizable patterns from successful variants
5. Make honest projections about improvement potential
6. Demonstrate measurable improvement on real 45-lead batch

---

## TIMELINE TO PRODUCTION

- **Today**: Complete adversarial assessment ✅
- **This week**: Implement 5 critical fixes
- **Next week**: Integrate with Gmail subagent, end-to-end testing
- **Week 3**: Launch real pilot with 45-lead batch
- **Week 4**: Analyze results, iterate with real data

**Total time to production**: 3 weeks
**Current maturity**: 30% (alpha/prototype)
**After fixes**: 85%+ (production-ready)

