# [A]iCan Dev Scientific Method (ADSM) Framework

## Executive Summary

The **ADSM framework** enables **rapid, hypothesis-driven experimentation** with **AI-speed iteration** while maintaining **zero regression guarantees** through statistical validation and automated guardrails.

**Key Benefits:**
- **Exponential pace**: Test multiple hypotheses in parallel (Neural Network Parallel - NNP)
- **Zero regression**: Automated guardrails prevent degradations
- **Statistical rigor**: Industry-standard validation (p < 0.05, n ≥ 30)
- **Production-ready**: Based on best practices from Google, Meta, AWS, Microsoft

---

## Framework Overview

### Core Principles

1. **Hypothesis-Driven Development**
   Every change starts with a testable hypothesis:
   > "If [CHANGE], then [OUTCOME], because [MECHANISM]"

2. **Statistical Validation**
   All results validated using industry-standard statistical tests (t-tests, confidence intervals)

3. **Zero-Regression Guardrails**
   Automated checks prevent performance degradation

4. **Neural Network Parallel (NNP) Testing**
   Run multiple experiments concurrently, keep what works, prune what doesn't

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     ADSM Framework                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐     │
│  │ Experiment   │───▶│ Statistical  │───▶│ Guardrails   │     │
│  │ Execution    │    │ Validation   │    │ Framework    │     │
│  └──────────────┘    └──────────────┘    └──────────────┘     │
│         │                    │                     │            │
│         └────────────────────┼─────────────────────┘            │
│                              ▼                                  │
│                      ┌───────────────┐                          │
│                      │ Experiment    │                          │
│                      │ Registry      │                          │
│                      └───────────────┘                          │
│                              │                                  │
│                              ▼                                  │
│                      ┌───────────────┐                          │
│                      │ Metrics       │                          │
│                      │ Collector     │                          │
│                      └───────────────┘                          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Installation

```bash
pip install -e .
```

### Basic Example

```python
import asyncio
from src.aican_core import Experiment, Hypothesis

# 1. Define hypothesis
hypothesis = Hypothesis(
    change="Switch from GPT-4 to Claude Sonnet",
    expected_outcome="API latency decreases by 20%",
    mechanism="Claude has faster inference time",
    target_metric="p95_latency_ms",
    target_delta=0.20,
    direction="decrease"
)

# 2. Create experiment
experiment = Experiment(
    experiment_id="exp-llm-switch-001",
    hypothesis=hypothesis
)

# 3. Define control and treatment functions
def control_fn():
    # Current implementation (GPT-4)
    result = call_gpt4_api()
    return {"p95_latency_ms": result.latency}

def treatment_fn():
    # New implementation (Claude)
    result = call_claude_api()
    return {"p95_latency_ms": result.latency}

# 4. Run experiment
result = await experiment.run(
    control_fn=control_fn,
    treatment_fn=treatment_fn,
    n_samples=30  # Minimum for Central Limit Theorem
)

# 5. Check result
if result.decision == "accept":
    print(f"✅ Hypothesis validated!")
    print(f"Effect size: {result.statistical_validation.effect_size:.2%}")
    print(f"p-value: {result.statistical_validation.p_value:.4f}")
    print(f"Confidence: {result.confidence:.2%}")
elif result.decision == "reject":
    print(f"❌ Hypothesis rejected")
else:
    print(f"⚠️ Need more data")
```

---

## Components

### 1. Hypothesis

Structured representation of what you're testing.

**Format:**
```python
Hypothesis(
    change="What we're changing",
    expected_outcome="What we expect to happen",
    mechanism="Why we expect it",
    target_metric="metric_name",
    target_delta=0.20,  # 20% improvement
    direction="increase" | "decrease"
)
```

**Example:**
```python
hypothesis = Hypothesis(
    change="Add Redis caching layer",
    expected_outcome="Database query time improves by 50%",
    mechanism="Avoid repeated queries with in-memory cache",
    target_metric="db_query_time_ms",
    target_delta=0.50,
    direction="decrease"
)
```

---

### 2. Experiment

Executes control vs treatment comparison with statistical validation.

**Workflow:**
```
1. PREFLIGHT    → Run guardrails
2. COLLECT      → Run control/treatment n times
3. VALIDATE     → Statistical testing
4. DECIDE       → Accept/reject/needs_more_data
```

**Example:**
```python
experiment = Experiment(
    experiment_id="unique-id",
    hypothesis=hypothesis
)

# Add guardrails (optional)
experiment.add_guardrail(
    lambda: check_error_rate_acceptable(),
    name="error_rate_guardrail"
)

result = await experiment.run(
    control_fn=baseline_implementation,
    treatment_fn=new_implementation,
    n_samples=50
)
```

---

### 3. Statistical Validation

Validates results using industry-standard tests.

**Supported Tests:**
- **T-test**: For normally distributed metrics (most common)
- **Welch's T-test**: T-test without equal variance assumption
- **Mann-Whitney U**: For non-normal distributions

**Decision Logic:**
```
if p_value < 0.05 AND effect_size >= target_delta:
    decision = "accept"  # Statistically significant + meets target
elif p_value < 0.05 AND effect_size < target_delta:
    decision = "needs_more_data"  # Significant but small effect
else:
    decision = "reject"  # Not statistically significant
```

**Example:**
```python
from src.aican_core import StatisticalValidator

validator = StatisticalValidator()

result = await validator.validate(
    control_samples=[100, 105, 98, 102, ...],  # n=30+
    treatment_samples=[80, 85, 78, 82, ...],   # n=30+
    expected_direction="decrease",
    minimum_effect_size=0.15  # 15% minimum improvement
)

print(f"Significant: {result.is_significant}")
print(f"P-value: {result.p_value:.4f}")
print(f"Effect size: {result.effect_size:.2%}")
print(f"95% CI: [{result.confidence_interval[0]:.2%}, {result.confidence_interval[1]:.2%}]")
```

---

### 4. Guardrails

Prevent regressions and ensure safety.

**Pre-built Guardrails:**
```python
from src.aican_core.guardrails import (
    create_no_error_increase_guardrail,
    create_latency_guardrail,
    create_test_coverage_guardrail
)

# No error rate increase
guardrail1 = create_no_error_increase_guardrail(
    current_error_rate=0.02,
    baseline_error_rate=0.01,
    max_increase=0.0  # 0% tolerance
)

# No latency degradation
guardrail2 = create_latency_guardrail(
    current_latency_ms=150,
    baseline_latency_ms=100,
    max_degradation_pct=0.10  # 10% max degradation
)

# Maintain test coverage
guardrail3 = create_test_coverage_guardrail(
    current_coverage_pct=82.0,
    minimum_coverage_pct=80.0
)

framework = GuardrailFramework()
framework.add_guardrail(guardrail1.check_fn, "no_error_increase")
framework.add_guardrail(guardrail2.check_fn, "no_latency_degradation")
framework.add_guardrail(guardrail3.check_fn, "test_coverage")

results = await framework.run_all()
if not framework.all_passed(results):
    print("❌ Guardrails failed - blocking deployment")
```

**Custom Guardrails:**
```python
def check_memory_usage():
    import psutil
    memory_pct = psutil.virtual_memory().percent
    return memory_pct < 90.0  # Must be below 90%

experiment.add_guardrail(check_memory_usage, "memory_usage")
```

---

### 5. Metrics Collection

Real-time metrics collection with aggregation.

**Metric Types (Prometheus conventions):**
- **COUNTER**: Monotonically increasing (e.g., total_requests)
- **GAUGE**: Can go up/down (e.g., latency, temperature)
- **HISTOGRAM**: Distribution of values
- **SUMMARY**: Quantiles (p50, p95, p99)

**Example:**
```python
from src.aican_core import MetricsCollector, MetricType

collector = MetricsCollector()

# Record metrics
collector.record_simple(
    name="api_latency_ms",
    value=150.0,
    metric_type=MetricType.GAUGE,
    tags={"endpoint": "/api/users", "method": "GET"},
    unit="ms"
)

# Aggregate
mean_latency = collector.aggregate("api_latency_ms", "mean")
p95_latency = collector.aggregate("api_latency_ms", "p95")

# Get summary
summary = collector.get_summary(experiment_id="exp-001")
```

---

### 6. Experiment Registry

Tracks all experiments for reproducibility and comparison.

**Example:**
```python
from src.aican_core import ExperimentRegistry

registry = ExperimentRegistry()

# List all experiments
experiments = registry.list_experiments(
    status_filter=ExperimentStatus.COMPLETED
)

# Find similar experiments
similar = registry.find_similar(hypothesis)
if similar:
    print(f"Found {len(similar)} similar experiments")

# Get stats
stats = registry.get_stats()
print(f"Total experiments: {stats['total_experiments']}")
print(f"Completed: {stats['by_status']['COMPLETED']}")
```

---

## Configuration

Configuration via environment variables:

```bash
# Storage paths
export ADSM_EXPERIMENT_LOG="DevAge/adsm/experiments.jsonl"
export ADSM_METRICS_LOG="DevAge/adsm/metrics.jsonl"
export ADSM_GUARDRAIL_LOG="DevAge/adsm/guardrails.jsonl"

# Statistical thresholds
export ADSM_SIGNIFICANCE_LEVEL="0.05"  # p < 0.05
export ADSM_MIN_SAMPLE_SIZE="30"       # n >= 30 (CLT)
export ADSM_MIN_EFFECT_SIZE="0.05"     # 5% minimum improvement

# Guardrails
export ADSM_MAX_REGRESSION="0.0"          # 0% regression tolerance
export ADSM_GUARDRAIL_ACTION="block"      # block | warn | log

# Experiment lifecycle
export ADSM_EXPERIMENT_TIMEOUT="3600"     # 1 hour
export ADSM_AUTO_CLEANUP_DAYS="30"        # 30 days retention

# Metrics
export ADSM_REAL_TIME_METRICS="true"
export ADSM_METRICS_FLUSH_INTERVAL="60"  # seconds

# Bus integration
export BUS_FILE="DevAge/bus/message_bus.jsonl"
export ADSM_BUS_INTEGRATION="true"
```

---

## Best Practices

### 1. Sample Size

**Minimum**: 30 samples per group (Central Limit Theorem)

**Recommended**: Use power analysis to calculate required sample size:

```python
from src.aican_core import StatisticalValidator

validator = StatisticalValidator()

required_n = validator.calculate_required_sample_size(
    baseline_mean=100.0,
    baseline_std=15.0,
    minimum_detectable_effect=0.10,  # 10% improvement
    alpha=0.05,
    power=0.80
)

print(f"Required sample size: {required_n} per group")
```

### 2. Effect Size

**Report both**:
- **Statistical significance** (p-value)
- **Practical significance** (effect size)

A change can be statistically significant but have negligible practical impact.

### 3. Multiple Testing

If running multiple experiments simultaneously, apply **Bonferroni correction**:

```python
# For 10 experiments, use α = 0.05 / 10 = 0.005
significance_level = 0.05 / num_experiments
```

### 4. Experiment Isolation

Always run experiments in isolation to avoid interactions:
- Use separate git worktrees
- Use containerization
- Use feature flags for A/B testing in production

### 5. Guardrail Design

**Good guardrails are**:
- **Fast**: Execute in < 1 second
- **Reliable**: Low false positive rate
- **Actionable**: Clear remediation when triggered

---

## Integration with AiCan Bus

ADSM integrates with the AiCan bus for multi-agent coordination:

```python
from aican.orchestrator.bus_schema_v3 import BusMessageV3, Actor, Priority

# Post experiment result to bus
experiment.bus_client.post_status_v3(
    correlation_id=f"exp-{experiment.experiment_id}",
    priority=Priority.P1,
    status="completed",
    pointers={
        "experiment_result": f"file://DevAge/adsm/experiments/{experiment_id}.json"
    },
    notes=f"Experiment {experiment_id}: {result.decision}"
)
```

---

## Advanced Usage

### Parallel Experiments (NNP)

Run multiple experiments concurrently:

```python
experiments = [
    Experiment("exp-1", hypothesis_1),
    Experiment("exp-2", hypothesis_2),
    Experiment("exp-3", hypothesis_3),
]

results = await asyncio.gather(*[
    exp.run(control_fn, treatment_fn, n_samples=30)
    for exp in experiments
])

# Keep experiments that were accepted
accepted = [r for r in results if r.decision == "accept"]
```

### Custom Statistical Tests

```python
from src.aican_core import StatisticalTest

result = await validator.validate(
    control_samples=control,
    treatment_samples=treatment,
    test_type=StatisticalTest.MANN_WHITNEY_U  # For non-normal data
)
```

### Bayesian A/B Testing

For production A/B testing with continuous monitoring:

```python
# TODO: Implement Bayesian approach with early stopping
# Based on Meta's Ax platform and Google's Bayesian optimization
```

---

## Comparison with Industry Tools

| Feature | ADSM | Google Exp-Platform | Meta Ax | AWS Evidently |
|---------|------|---------------------|---------|---------------|
| Hypothesis-driven | ✅ | ✅ | ✅ | ❌ |
| Statistical validation | ✅ | ✅ | ✅ | ✅ |
| Guardrails | ✅ | ✅ | ✅ | ✅ |
| Open source | ✅ | ❌ | ✅ | ❌ |
| Bus integration | ✅ | ❌ | ❌ | ❌ |
| Cost | Free | N/A | Free | Paid |

---

## Troubleshooting

### Issue: "Insufficient samples"

**Solution**: Increase `n_samples` to at least 30 (preferably 50+)

### Issue: "Not statistically significant"

**Possible reasons**:
1. Effect is too small
2. High variance in measurements
3. Insufficient sample size

**Solution**: Increase sample size or reduce measurement noise

### Issue: "Guardrail blocked experiment"

**Solution**: Investigate why guardrail failed, fix root cause

---

## References

1. **Google's A/B Testing**: [research.google/pubs/pub36500](https://research.google/pubs/pub36500/)
2. **Meta's Ax Platform**: [ax.dev](https://ax.dev/)
3. **AWS Evidently**: [docs.aws.amazon.com/cloudwatch/evidently](https://docs.aws.amazon.com/cloudwatch/)
4. **Microsoft Experimentation Platform**: [www.exp-platform.com](https://www.exp-platform.com/)
5. **Statistical Power Analysis**: Cohen, J. (1988). Statistical Power Analysis for the Behavioral Sciences

---

## License

MIT License - See LICENSE file for details

---

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass: `pytest tests/aican_core/`
5. Submit a pull request

---

## Contact

For questions or issues:
- GitHub Issues: [A-iCan/AiCan_2.0/issues](https://github.com/A-iCan/AiCan_2.0/issues)
- Documentation: [docs/adsm/](docs/adsm/)
