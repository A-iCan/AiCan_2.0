# AiCan Dev Scientific Method (ADSM) Framework

**Version:** 1.0.0
**Last Updated:** 2025-11-16

> Rapid, AI-speed experimentation with **zero regression** through hypothesis-driven development and statistical validation.

---

## Overview

The ADSM framework enforces scientific rigor in platform evolution by requiring every meaningful change to be:

1. **Hypothesis-driven** (HXX) - Clear problem statement and expected outcome
2. **Experimentally validated** (EXX) - Controlled testing with real data
3. **Statistically measured** (MXX) - Rigorous metrics (n ≥ 30, p < 0.05)
4. **Guardrail-protected** (GXX) - Zero regression on protected metrics

---

## Design Principles

Inspired by industry best practices:

### Google Kubeflow
- **Reproducible pipelines**: Version all artifacts, deterministic execution
- **CI/CD integration**: Automated testing and deployment gates
- **Model governance**: Track all experiments and their outcomes

### AWS SageMaker
- **Deployment guardrails**: Auto-rollback on metric degradation
- **Experiment tracking**: Comprehensive logging of all runs
- **Security**: Least-privilege access, encrypted artifacts

### Meta/Statsig
- **Statistical rigor**: n ≥ 30, p < 0.05, CUPED variance reduction
- **Sequential testing**: Continuous monitoring with early stopping
- **Multiple comparison correction**: Benjamini-Hochberg for family-wise error control

---

## Directory Structure

```
aican/adsm/
├── __init__.py                     # Package init with exports
├── run.py                          # CLI runner entrypoint
├── README.md                       # This file
│
├── config/                         # Configuration and state
│   ├── manifest.json              # Experiment registry and thresholds
│   ├── baselines.json             # Baseline metrics for regression detection
│   └── last_run_results.json      # Last execution results (generated)
│
├── experiments/                    # Experiment implementations
│   ├── h59/                       # H59: Product Agent
│   │   ├── __init__.py
│   │   └── exp_product_agent_baseline.py
│   ├── h60/                       # H60: Sales Pricing Agent
│   │   ├── __init__.py
│   │   └── exp_sales_pricing_baseline.py
│   ├── h61/                       # H61: Lead Scoring & Subscription
│   │   ├── __init__.py
│   │   └── exp_lead_scoring_baseline.py
│   ├── h62/                       # H62: Autonomy Blueprint & Pruner
│   │   ├── __init__.py
│   │   └── exp_autonomy_pruner_baseline.py
│   └── h63/                       # H63: Cost Monitoring Agent
│       ├── __init__.py
│       └── exp_cost_monitoring_baseline.py
│
├── evals/                          # Evaluation and validation
│   ├── __init__.py
│   └── harness.py                 # Experiment orchestration & validation
│
├── statistical_evaluator.py       # Statistical testing (t-test, Mann-Whitney U)
├── bigquery_artifact_store.py     # BigQuery artifact persistence
├── evaluator_tests.py             # Unit tests for evaluator
└── test_e2e_integration.py        # E2E integration tests
```

---

## Quick Start

### 1. Run All Experiments

```bash
python -m aican.adsm.run
```

Exit codes:
- **0**: All experiments passed (✅ safe to merge)
- **1**: One or more experiments failed (❌ BLOCK merge)

### 2. Run Specific Hypothesis

```bash
python -m aican.adsm.run H59   # Run only H59 experiments
python -m aican.adsm.run H60   # Run only H60 experiments
```

### 3. Verbose Output

```bash
python -m aican.adsm.run --verbose
```

---

## Writing Experiments

All experiments must implement the `ExperimentResult` interface:

```python
from typing import Dict, Any
from aican.adsm.evals.harness import ExperimentResult


def run_experiment(context: Dict[str, Any]) -> ExperimentResult:
    """
    Run experiment and return metrics.

    Args:
        context: Configuration from manifest (test_data_path, etc.)

    Returns:
        ExperimentResult with metrics and validation status
    """
    # 1. Load test data
    test_cases = load_test_data(context["test_data_path"])

    # 2. Run agent/system under test
    results = []
    for case in test_cases:
        output = run_agent(case)
        results.append(score_output(output, case.expected))

    # 3. Compute metrics
    metrics = {
        "accuracy": compute_accuracy(results),
        "latency_ms_p95": compute_p95_latency(results),
        "cost_per_request": compute_cost(results),
    }

    # 4. Validate against thresholds
    passed = (
        metrics["accuracy"] >= 0.80 and
        metrics["latency_ms_p95"] <= 2000.0 and
        len(test_cases) >= 30  # Statistical validity
    )

    return ExperimentResult(
        name="my_experiment",
        hypothesis_id="H99",
        metrics=metrics,
        passed=passed,
        sample_size=len(test_cases),
        notes="Description of what was tested"
    )
```

---

## Validation Pipeline

Each experiment goes through a 4-stage validation pipeline:

### Stage 1: Experiment Execution
- Load context from manifest
- Run experiment implementation
- Collect metrics (n ≥ 30 required)

### Stage 2: Threshold Validation
- Check **min thresholds**: accuracy, win_rate, etc. must be ≥ threshold
- Check **max thresholds**: latency, cost, error_rate must be ≤ threshold
- Check **sample size**: n ≥ 30 for statistical validity

### Stage 3: Regression Detection
- Compare current metrics vs baseline
- Protected metrics cannot regress >0.5% (configurable tolerance)
- **Auto-rollback** if regression detected (AWS SageMaker-style)

### Stage 4: Decision
- **KEEP**: All validations passed → safe to merge
- **PRUNE**: Any validation failed → BLOCK merge

---

## Guardrails

ADSM enforces 5 core guardrails (G1-G5):

| Guardrail | Description | Enforcement |
|-----------|-------------|-------------|
| **G1** | Hypothesis discipline: PR must include hypothesis file | Hard block |
| **G2** | Experiment design: Bounded rollouts need experiment YAML | Hard block |
| **G3** | Measurement defined: PRs must update metrics docs | Hard block |
| **G4** | Bus-first logging: Experiments emit Bus v3 events | Code review |
| **G5** | Zero regression: Protected metrics cannot degrade | Hard block |

---

## Adding New Experiments

1. **Create hypothesis document**:
   ```bash
   # Create docs/hypotheses/H99_my_feature.md
   # Include: problem, proposed change, expected signal, risk
   ```

2. **Add experiment to manifest**:
   ```json
   {
     "name": "h99_my_experiment",
     "hypothesis_id": "H99",
     "module": "aican.adsm.experiments.h99.exp_my_experiment",
     "thresholds": {
       "min": {"accuracy": 0.80},
       "max": {"latency_ms": 2000.0}
     },
     "protected_metrics": ["accuracy"]
   }
   ```

3. **Implement experiment**:
   ```bash
   # Create aican/adsm/experiments/h99/exp_my_experiment.py
   # Implement run_experiment() returning ExperimentResult
   ```

4. **Add baseline metrics**:
   ```json
   // In aican/adsm/config/baselines.json
   "h99_my_experiment": {
     "accuracy": 0.82,
     "latency_ms": 1800.0,
     "sample_size": 42,
     "timestamp": "2025-11-16T00:00:00Z"
   }
   ```

5. **Run validation**:
   ```bash
   python -m aican.adsm.run H99
   ```

---

## Integration with CI/CD

### GitHub Actions (Recommended)

```yaml
# .github/workflows/adsm_validation.yml
name: ADSM Validation

on:
  pull_request:
    branches: [main]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Run ADSM validation
        run: |
          python -m aican.adsm.run
      - name: Check results
        run: |
          # Exit code 0 = pass, 1 = fail
          # GitHub Actions will auto-fail if exit code != 0
```

### Manual Pre-commit Hook

```bash
# .githooks/pre-commit
#!/bin/bash
set -e

echo "Running ADSM validation..."
python -m aican.adsm.run

if [ $? -ne 0 ]; then
    echo "❌ ADSM validation FAILED - fix experiments before committing"
    exit 1
fi

echo "✅ ADSM validation PASSED"
```

---

## Statistical Rigor

ADSM enforces statistical best practices:

### Sample Size
- **Minimum**: n ≥ 30 per variant (required for t-test validity)
- **Recommended**: n ≥ 100 for higher statistical power

### Significance Testing
- **p-value threshold**: p < 0.05 (95% confidence)
- **Normality check**: Shapiro-Wilk test for distribution assumption
- **Fallback**: Mann-Whitney U if non-normal distribution detected

### Multiple Comparison Correction
- Planned: Benjamini-Hochberg procedure for family-wise error control
- Current: Single primary metric per experiment (avoids need for correction)

### Variance Reduction
- Planned: CUPED (Controlled-experiment Using Pre-Experiment Data)
- Current: Baseline comparison with 0.5% regression tolerance

---

## Troubleshooting

### Experiment fails with "Insufficient sample size"

```
❌ Insufficient sample size: n = 25 (required >= 30)
```

**Solution**: Increase test data size to meet n ≥ 30 requirement.

### Regression detected on protected metric

```
🚨 REGRESSION DETECTED: accuracy decreased from 0.82 to 0.79 (-3.66%)
```

**Solution**:
1. Investigate why metric regressed
2. Fix the issue or update baseline if intentional
3. Re-run experiment

### Threshold violation

```
❌ MIN threshold violation: win_rate = 0.63 (required >= 0.65)
```

**Solution**:
1. Improve agent performance to meet threshold
2. If threshold is too aggressive, update manifest (requires team approval)

### Module import error

```
ModuleNotFoundError: No module named 'aican.adsm.experiments.h99'
```

**Solution**: Ensure `__init__.py` exists in experiment directory.

---

## API Reference

### ExperimentResult

```python
@dataclass
class ExperimentResult:
    name: str                    # Experiment identifier
    hypothesis_id: str           # HID (e.g., "H59")
    metrics: Dict[str, float]    # Measured metrics
    passed: bool                 # Internal validation status
    sample_size: int             # Number of test cases
    notes: str                   # Optional description
    timestamp: str               # ISO 8601 timestamp (auto-generated)
```

### run_all_experiments()

```python
def run_all_experiments(filter_hypothesis: Optional[str] = None) -> Dict[str, Any]:
    """
    Run all experiments in manifest.

    Args:
        filter_hypothesis: Optional HID filter (e.g., "H59")

    Returns:
        Dict with overall_pass status and all results
    """
```

### run_single_experiment()

```python
def run_single_experiment(exp_config: Dict[str, Any], baselines: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a single experiment with validation.

    Args:
        exp_config: Experiment configuration from manifest
        baselines: Baseline metrics dictionary

    Returns:
        Dict with execution results and validation status
    """
```

---

## Roadmap

### Phase 1: Foundation (✅ Current)
- [x] Experiment harness with threshold validation
- [x] Regression detection on protected metrics
- [x] CLI runner with hypothesis filtering
- [x] Baseline experiments for H59-H63

### Phase 2: Statistical Enhancement (Planned)
- [ ] CUPED variance reduction
- [ ] Sequential testing with early stopping
- [ ] Bayesian A/B testing option
- [ ] Benjamini-Hochberg multiple comparison correction

### Phase 3: Integration (Planned)
- [ ] Real agent integration (replace stubs)
- [ ] BigQuery artifact persistence (already scaffolded)
- [ ] Bus v3 event emission
- [ ] Automated baseline updates

### Phase 4: Advanced Features (Planned)
- [ ] Multi-armed bandit experiment allocation
- [ ] Heterogeneous treatment effects (HTE) analysis
- [ ] Causal inference with propensity score matching
- [ ] Real-time monitoring dashboards

---

## References

### Industry Best Practices

- **Google Kubeflow**: [Architecture for MLOps](https://cloud.google.com/architecture/architecture-for-mlops-using-tfx-kubeflow-pipelines-and-cloud-build)
- **AWS SageMaker**: [Deployment Guardrails](https://docs.aws.amazon.com/sagemaker/latest/dg/deployment-guardrails.html)
- **Meta/Statsig**: [Statistical Rigor in A/B Testing](https://www.statsig.com/blog/meta-a-b-testing)

### Internal Documentation

- [AICAN_DEV_SCIENTIFIC_METHOD.md](../../docs/AICAN_DEV_SCIENTIFIC_METHOD.md): Framework overview
- [ARCHITECTURE.md](../../docs/ARCHITECTURE.md): System architecture
- [Hypotheses](../../docs/hypotheses/): All hypothesis documents (H58-H63+)

---

## License

Copyright © 2025 AiCan Platform Team. All rights reserved.

---

**Questions or Issues?** Open an issue on GitHub or contact the DevAge Platform Team.
