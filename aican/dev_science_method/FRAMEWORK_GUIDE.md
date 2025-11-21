# AiCan Dev Scientific Method Framework

**Neural Network-Inspired Rapid Experimentation with Zero Regression**

**Version:** 1.0
**Authority:** CC (Claude Code) - Framework Architect
**Effective:** 2025-11-21
**Principle:** Generate hypotheses → Test rapidly → Keep what works → Prune what doesn't

---

## Overview

The AiCan Dev Scientific Method transforms how we develop AI agents by applying neural network training principles to code:

- **Generate**: Create many testable hypotheses
- **Test**: Experiment at AI-speed with full metrics
- **Validate**: Measure against baselines (H0M framework)
- **Keep**: Promote validated hypotheses to production
- **Prune**: Automatically remove failing experiments (zero regression)

Result: Exponential progress with guaranteed safety.

---

## Core Components

### 1. Hypothesis System (`hypothesis_system.py`)

**Purpose:** Generate and track testable hypotheses using H0M framework

```python
from aican.dev_science_method import HypothesisGenerator, HypothesisValidator

# Create hypothesis generator
gen = HypothesisGenerator()

# Create a hypothesis
hypothesis = gen.create_hypothesis(
    name="Agent Response Caching",
    description="Cache agent responses to reduce latency by 50%",
    h0m_statement="If we cache responses for 30 seconds, then P95 latency will drop from 5s to 2.5s",
    success_criteria={
        "p95_latency_ms": 2500,
        "cache_hit_rate": 0.4,
        "error_rate": 0.01
    },
    measurement_plan={
        "method": "real-time metrics",
        "frequency": "per_request",
        "duration": "24_hours"
    },
    domain="optimization",
    priority="P1",
    tags=["performance", "latency"]
)

# Propose for testing
gen.propose_hypothesis(hypothesis.hypothesis_id)

# Approve for execution
gen.approve_hypothesis(hypothesis.hypothesis_id)
```

**Workflow:**
1. DRAFT → Create hypothesis
2. PROPOSED → Submit for review
3. APPROVED → Ready for testing
4. TESTING → Experiments running
5. VALIDATED/REJECTED → Results recorded
6. INTEGRATED → Promoted to production
7. ARCHIVED → Completed or obsolete

---

### 2. Experimentation Infrastructure (`experimentation.py`)

**Purpose:** Run experiments at AI-speed with automated metrics collection

```python
from aican.dev_science_method import ExperimentRunner, ExperimentTracker

# Create runners
runner = ExperimentRunner(timeout_seconds=300)
tracker = ExperimentTracker()

# Define test function
def test_agent_caching():
    # Your experiment code here
    return {
        "metrics": {
            "p95_latency_ms": 2100,  # 50% improvement!
            "cache_hit_rate": 0.45,
            "success_rate": 0.99
        },
        "success": True
    }

# Run experiment
result = runner.run_experiment(
    hypothesis_id="hyp-123",
    test_func=test_agent_caching,
    test_args={}
)

# Track result
tracker.track_experiment(
    result.experiment_id,
    "hyp-123",
    result
)

# Analyze
aggregated = tracker.aggregate_metrics_by_hypothesis("hyp-123")
print(f"Success rate: {aggregated['success_rate']:.1%}")
```

**Key Features:**
- Automatic timeout handling
- Exception capture and logging
- Result persistence
- Aggregation across experiments
- History tracking

---

### 3. Metrics Engine (`metrics_engine.py`)

**Purpose:** Collect RED (Request, Error, Duration) + custom metrics

```python
from aican.dev_science_method import MetricsCollector, GoldenSignals

collector = MetricsCollector()

# Record golden signals (RED metrics)
collector.record_golden_signals(
    requests=1000,
    errors=5,  # 0.5% error rate
    durations_ms=[100, 150, 200, 250, 300, ...]  # 1000 samples
)

# Record custom metrics
collector.record_metric("hyp-123", "cache_hit_rate", 0.45)
collector.record_metric("hyp-123", "cost_per_request", 0.05)

# Get summary
summary = collector.get_golden_signals_summary()
# {
#   "error_rate": 0.005,
#   "p95_duration_ms": 275,
#   "p99_duration_ms": 300,
#   "health": "healthy"
# }
```

**Golden Signals (RED):**
- **Request Rate**: How many requests processed
- **Error Rate**: Percentage of failed requests (target: <1%)
- **Duration**: Latency P50, P95, P99 (target: P95 ≤ 5s)

---

### 4. Pruning System (`pruning_system.py`)

**Purpose:** Automatically prune failing hypotheses (zero regression enforcement)

```python
from aican.dev_science_method import AutomaticPruner, RegressionDetector

# Setup baseline metrics
detector = RegressionDetector(baseline_metrics={
    "error_rate": 0.01,
    "p95_latency_ms": 5000,
    "cost_per_request": 0.10,
    "success_rate": 0.99
})

pruner = AutomaticPruner(detector)

# Evaluate experiment results
should_prune, reasons = pruner.evaluate_hypothesis(
    hypothesis_id="hyp-123",
    experiment_id="exp-456",
    metrics={
        "error_rate": 0.015,  # 50% worse - REGRESSION!
        "p95_latency_ms": 4900,  # OK
        "cost_per_request": 0.12,  # OK
        "success_rate": 0.98  # OK
    },
    validation_score=0.65
)

if should_prune:
    print(f"PRUNING: {reasons}")
    # Hypothesis is blocked from promotion

# Check before production
can_promote, msg = pruner.can_promote_to_production("hyp-123")
# False: "Hypothesis was pruned due to regression"
```

**Regression Types:**
- **Performance**: >20% slower than baseline
- **Reliability**: >50% worse error rate
- **Cost**: >50% more expensive
- **Functional**: <80% success rate
- **Security**: Vulnerability detected

**Zero Regression Guarantee:**
- Critical regressions block promotion
- Warning regressions require acknowledgment
- All decisions logged and auditable

---

### 5. Integration Pipeline (`integration_pipeline.py`)

**Purpose:** Promote validated hypotheses through gates to production

```python
from aican.dev_science_method import IntegrationPipeline, ValidationGate

pipeline = IntegrationPipeline()

# Pipeline has 5 gates by default
# 1. Functionality (100% pass rate required)
# 2. Performance (95% pass rate)
# 3. Security (100% pass rate)
# 4. Compatibility (99% pass rate)
# 5. Documentation (90% pass rate)

# Evaluate for promotion
can_promote, gate_results = pipeline.evaluate_for_promotion(
    hypothesis_id="hyp-123",
    experiment_id="exp-456",
    metrics={"p95_latency": 2100}
)

if can_promote:
    # Deploy to canary (5% traffic)
    canary_result = pipeline.deploy_to_canary("hyp-123")

    # Monitor for 24 hours...

    # Full production rollout
    prod_result = pipeline.promote_to_production("hyp-123")
    print("✅ Successfully promoted to production")
else:
    print(f"❌ Promotion blocked by gates: {gate_results}")

    # Rollback if issues detected
    rollback_result = pipeline.rollback(
        "hyp-123",
        reason="P95 latency spike in canary"
    )
```

**Deployment Stages:**
1. **Canary** (5% traffic) - Monitor for 24 hours
2. **Progressive Rollout** (5% → 25% → 50% → 100%)
3. **Monitoring** - Track golden signals
4. **Rollback** - Automatic if guardrails breached

---

## Workflow: End-to-End Example

### Step 1: Generate Hypothesis

```python
hypothesis = gen.create_hypothesis(
    name="Smart Agent Batching",
    h0m_statement="If we batch requests in 100ms windows, then throughput increases 3x",
    success_criteria={"throughput_rps": 3000, "p95_latency_ms": 150},
    measurement_plan={"method": "load_test", "frequency": "realtime", "duration": "1_hour"},
    priority="P0"
)
```

### Step 2: Propose and Approve

```python
gen.propose_hypothesis(hypothesis.hypothesis_id)
# Review happens here
gen.approve_hypothesis(hypothesis.hypothesis_id)
```

### Step 3: Run Experiments

```python
gen.start_testing(hypothesis.hypothesis_id)

for i in range(5):  # Run 5 experiments
    result = runner.run_experiment(
        hypothesis.hypothesis_id,
        test_smart_batching,
        {"batch_size": 100 + i*50}
    )
    tracker.track_experiment(result.experiment_id, hypothesis.hypothesis_id, result)
```

### Step 4: Check for Regressions

```python
should_prune, reasons = pruner.evaluate_hypothesis(
    hypothesis.hypothesis_id,
    "exp-001",
    aggregated_metrics,
    validation_score=0.85
)

if should_prune:
    # Blocked - needs investigation
    print(f"Cannot promote: {reasons}")
else:
    # Safe to proceed
    print("✅ No regressions detected")
```

### Step 5: Validate Results

```python
aggregated = tracker.aggregate_metrics_by_hypothesis(hypothesis.hypothesis_id)
success_rate = aggregated["success_rate"]  # Average across 5 experiments

gen.validate_hypothesis(
    hypothesis.hypothesis_id,
    actual_results=aggregated,
    validation_score=success_rate
)
```

### Step 6: Promote to Production

```python
can_promote, gate_results = pipeline.evaluate_for_promotion(
    hypothesis.hypothesis_id,
    "exp-001",
    aggregated_metrics
)

if can_promote:
    pipeline.deploy_to_canary(hypothesis.hypothesis_id)
    # Monitor for 24 hours...
    pipeline.promote_to_production(hypothesis.hypothesis_id)
    print("🎉 Hypothesis promoted to production")
```

---

## Best Practices

### 1. Hypothesis Design

**Do's:**
- ✅ Use H0M format: "If X, then Y" with measurable outcomes
- ✅ Define clear success criteria (exact numbers, not vague)
- ✅ Include measurement plan (how, when, duration)
- ✅ Set realistic validation score targets (60-80% is good)

**Don'ts:**
- ❌ Vague hypotheses: "Make things faster"
- ❌ Unmeasurable outcomes: "Better performance"
- ❌ Unrealistic targets: "99.99% improvement"

### 2. Experiment Execution

**Do's:**
- ✅ Run multiple experiments per hypothesis (3-5 is optimal)
- ✅ Use real data and production-like loads
- ✅ Measure golden signals + custom metrics
- ✅ Set appropriate timeouts (avoid hangs)

**Don'ts:**
- ❌ Single experiment per hypothesis (insufficient data)
- ❌ Mock data or toy loads (misleading results)
- ❌ Skip metrics collection (no evidence)
- ❌ Infinite timeouts (breaks automation)

### 3. Regression Detection

**Do's:**
- ✅ Compare against real baselines
- ✅ Use multiple regression types (performance, reliability, cost)
- ✅ Block critical regressions automatically
- ✅ Document all pruning decisions

**Don'ts:**
- ❌ Ignore regressions ("Just ship it")
- ❌ Set baselines too low (enables decay)
- ❌ Manual regression checks (miss edge cases)
- ❌ Hide failed experiments

### 4. Production Deployment

**Do's:**
- ✅ Use canary deployment (5% traffic first)
- ✅ Monitor all gates before promotion
- ✅ Have rollback plan ready
- ✅ Track metrics post-deployment

**Don'ts:**
- ❌ 100% rollout immediately
- ❌ Skip validation gates
- ❌ Deploy without monitoring
- ❌ Ignore post-deployment alerts

---

## Baseline Metrics

```python
baseline_metrics = {
    "error_rate": 0.01,  # 1% acceptable error
    "p95_latency_ms": 5000,  # 5 second P95
    "p99_latency_ms": 10000,  # 10 second P99
    "cost_per_request": 0.10,  # $0.10 per request
    "success_rate": 0.99  # 99% success minimum
}
```

Adjust baselines based on your SLA requirements:
- **Cost-sensitive system**: Tighten cost_per_request baseline
- **Real-time system**: Tighten latency baselines
- **High-reliability system**: Tighten error_rate and success_rate

---

## Guardrails (Quality Gates)

Each hypothesis must pass all gates before production:

| Gate | Required Pass Rate | Purpose |
|------|-------------------|---------|
| Functionality | 100% | All tests pass |
| Performance | 95% | No significant slowdown |
| Security | 100% | No vulnerabilities |
| Compatibility | 99% | No breaking changes |
| Documentation | 90% | Code is documented |

Custom gates can be added:

```python
gate = ValidationGate("cost_efficiency", required_pass_rate=0.99)
gate.add_check("cost_increase < 10%", True)
gate.add_check("throughput maintained", True)
pipeline.add_gate(gate)
```

---

## Expected Outcomes

With this framework, you should see:

**Week 1:**
- 10-20 hypotheses generated
- 30-50 experiments executed
- 3-5 promoted to production
- Zero regressions (automatic pruning)

**Week 4:**
- 50+ validated hypotheses
- Measurable product improvements
- All changes tracked and auditable
- 100% confidence in deployments

**Month 3:**
- Neural network-like optimization (compound improvements)
- Culture of rapid, safe experimentation
- Data-driven decision making
- Zero regression guarantee maintained

---

## Monitoring and Alerts

Monitor framework health with:

```python
# Export reports
hyp_status = gen.export_hypotheses()
exp_history = tracker.export_history()
pruning_report = pruner.export_pruning_report()
integration_status = pipeline.export_integration_status()

# Check golden signals
signals = collector.get_golden_signals_summary()
if signals["error_rate"] > 0.05:
    alert("High error rate detected")
if signals["p95_duration_ms"] > 8000:
    alert("Latency spike detected")
```

---

## Troubleshooting

**Q: Experiments timing out**
A: Increase timeout_seconds or optimize test code

**Q: Too many regressions**
A: Tighten baseline metrics or review hypothesis design

**Q: Low validation scores**
A: Run more experiments (3+ per hypothesis)

**Q: Slow promotion to production**
A: Relax non-critical gates or improve tests

---

## Integration with SOP v25.2

This framework aligns with SOP v25.2:

- **IFF Protocol:** Experiments execute autonomously within configured gates
- **KASD Framework:** Hypothesis design includes Know/Assess/Strategize/Delegate
- **H0M Framework:** Core to hypothesis formulation
- **KIO Framework:** NNP scoring for keep/integrate/omit decisions
- **Anti-Hallucination:** All claims backed by real experiment data

---

## Summary

The AiCan Dev Scientific Method enables:

1. **Rapid Generation**: Create hypotheses at AI-speed
2. **Fast Testing**: Run experiments in parallel
3. **Automatic Validation**: H0M-based success measurement
4. **Zero Regression**: Automatic pruning of failing changes
5. **Safe Promotion**: Multi-gate validation before production
6. **Exponential Progress**: Compound improvements over time

**Result:** Move faster than traditional software development while maintaining complete safety.

---

🤖 Framework Architecture: CC (Claude Code)
**Authority:** SOP v25.2 | Evidence-Based | Zero Hallucinations
**Status:** Production Ready

