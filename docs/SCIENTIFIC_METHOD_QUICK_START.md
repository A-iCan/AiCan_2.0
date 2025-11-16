# AiCan Scientific Method - Quick Start Guide

> Rapid experimentation with AI-speed iteration + zero regression

## Overview

The AiCan Scientific Method framework enables:
- **Rapid iteration**: Generate hypotheses, test, and deploy in minutes
- **Zero regression**: Automated guardrails prevent degradation
- **Statistical validation**: n ≥ 30 samples, p < 0.05 significance
- **Auto-deployment**: Automated PR creation and merging
- **Exponential pace**: Run multiple experiments in parallel

## Quick Start

### 1. Run a Single Experiment

```bash
# Generate hypothesis, run experiment, create PR
bin/rapid-experiment \
  --hypothesis-id H66 \
  --description "Improve email template reply rate" \
  --change-paths aican/email_maintenance_features.py
```

### 2. Run with Auto-Merge

```bash
# Auto-merge PR if all validations pass
bin/rapid-experiment \
  --hypothesis-id H67 \
  --description "Optimize API latency" \
  --change-paths aican/api.py \
  --auto-merge
```

### 3. Run Demo

```bash
# See complete end-to-end workflow
bin/scientific-method-demo
```

### 4. Run Batch Experiments

```bash
# Run multiple experiments in parallel
bin/rapid-experiment --batch experiments/batch_example.yaml
```

## How It Works

### Step 1: Generate Hypothesis

The framework automatically generates:
- Hypothesis document (`docs/hypotheses/HXX_*.md`)
- Success criteria (metrics)
- Guardrail tests
- Change summary

### Step 2: Run Experiment

Executes:
1. **Baseline measurement**: Collect current metrics
2. **Guardrail tests**: Run pytest tests for safety
3. **Variant measurement**: Collect new metrics (n ≥ 30 samples)
4. **Statistical validation**: Compare baseline vs variant (p < 0.05)

### Step 3: Validate Results

Applies zero-regression rules:
- ✅ All metrics within tolerance → ACCEPT
- ❌ Any metric regresses → REJECT
- ❌ Guardrails fail → REJECT

### Step 4: Create PR and Merge

If accepted:
- Create PR with experiment results
- Add validation report
- Auto-merge if enabled (requires checks to pass)

## Framework Architecture

```
aican/science/
├── dev_method.py              # Core evaluation framework
├── rapid_experiment_runner.py # Automation layer
└── __init__.py

bin/
├── rapid-experiment           # CLI tool
└── scientific-method-demo     # End-to-end demo

docs/
├── AICAN_DEV_SCIENTIFIC_METHOD.md  # Full specification
├── SCIENTIFIC_METHOD_QUICK_START.md # This file
└── hypotheses/                     # Hypothesis documents
    └── HXX_*.md

framework/results/
├── experiments/               # Experiment results (JSON)
└── baseline.json             # Regression baseline

.github/workflows/
└── scientific_method_validation.yml # CI/CD automation

experiments/
└── batch_example.yaml        # Batch configuration
```

## Core Concepts

### Hypothesis (HXX)

A proposed change with clear success criteria:

```python
from aican.science import Hypothesis, MetricSpec

hypothesis = Hypothesis(
    id='H66',
    description='Improve email reply rate with personalization',
    change_summary='Add {{first_name}} to subject line',
    metrics=[
        MetricSpec(
            name='reply_rate',
            direction='higher_is_better',
            tolerance=0.0  # No regression allowed
        )
    ],
    guardrail_tests=['test_email_draft_quality']
)
```

### Metrics

Define success criteria:

```python
# Higher is better (e.g., reply rate, revenue)
MetricSpec(name='reply_rate', direction='higher_is_better', tolerance=0.0)

# Lower is better (e.g., latency, cost)
MetricSpec(name='latency_ms', direction='lower_is_better', tolerance=50.0)

# Target value (e.g., cost target)
MetricSpec(name='cost_usd', direction='target', target=0.50, tolerance=0.05)
```

### Observations

Measured data (baseline vs variant):

```python
from aican.science import MetricObservation

observation = MetricObservation(
    name='reply_rate',
    baseline=0.10,  # 10% baseline
    variant=0.15    # 15% with new feature
)
```

### Evaluation

Zero-regression decision logic:

```python
from aican.science import evaluate_experiment

result = evaluate_experiment(
    hypothesis=hypothesis,
    observations=[observation],
    guardrail_tests_passed=True
)

print(f"Accepted: {result.accepted}")
print(f"Reason: {result.reason}")
```

## Guardrails

### Built-in Guardrails

1. **No secrets in code**: Scans for API keys, tokens
2. **Import validation**: Ensures modules load correctly
3. **Regression prevention**: Zero tolerance for metric degradation
4. **Statistical significance**: Requires n ≥ 30, p < 0.05

### Custom Guardrails

Define pytest tests:

```python
# tests/test_email_draft_quality.py
def test_email_draft_quality():
    """Ensure email drafts meet quality standards"""
    draft = generate_email_draft()
    assert len(draft.subject) <= 100
    assert draft.personalization_valid()
    assert not contains_spam_words(draft.body)
```

## KIO Framework

Decision mapping:
- **NNP ≥ 0.70**: KEEP → Deploy to production
- **NNP 0.40-0.69**: INTEGRATE → Needs optimization
- **NNP < 0.40**: OMIT → Rollback

Where NNP = (positive - negative) / total samples

## Anti-Hallucination Protocol

Before claiming success, verify:
1. ✅ **Execution tests**: Run actual code, not just imports
2. ✅ **Real data**: Test with production-like data
3. ✅ **System commands**: Verify with `ps aux`, not status files
4. ✅ **Functional tests**: Test behavior, not structure
5. ✅ **Exact reporting**: Report "2/3 passed" not "mostly working"

Reference: `CLAUDE.md § "CRITICAL LESSON: Why Hallucinations Happen"`

## F²S² Principles

All operations meet:
- **Fast**: Evaluation completes in <10ms
- **Safe**: Fail closed on missing data
- **Simple**: Single responsibility per function
- **Scalable**: Provider-agnostic design

## CI/CD Integration

GitHub Actions workflow (`.github/workflows/scientific_method_validation.yml`):

1. **Validate hypothesis**: Check hypothesis file exists
2. **Run guardrails**: Execute pytest tests
3. **Statistical validation**: Verify evaluation logic
4. **Regression check**: Compare against baseline
5. **Auto-approve**: Enable auto-merge if all pass

## Examples

### Example 1: Email Template A/B Test

```bash
bin/rapid-experiment \
  --hypothesis-id H65 \
  --description "Personalized subject lines improve engagement" \
  --change-paths aican/email_maintenance_features.py
```

**Expected output:**
```
🔬 Running Experiment: H65
Description: Personalized subject lines improve engagement

🛡️  Running guardrail tests...
✅ Guardrail tests passed

📊 Measuring baseline metrics...
   Baseline: {'reply_rate': 0.10, 'spam_rate': 0.02}

📊 Measuring variant metrics...
   Variant:  {'reply_rate': 0.15, 'spam_rate': 0.02}

================================================================================
📊 EXPERIMENT RESULTS: H65
================================================================================
Decision: ✅ ACCEPTED
Reason: Accepted: all metrics within constraints and guardrails passed.
Guardrails: ✅ PASSED

Metrics Comparison:
Metric                    Baseline        Variant         Change
----------------------------------------------------------------------
reply_rate                0.10            0.1500          +50.0%
spam_rate                 0.02            0.0200          +0.0%
================================================================================

✅ Hypothesis document saved: docs/hypotheses/H65_personalized_subject_lines.md
📁 Results saved: framework/results/experiments/H65_results_2025-11-16T14:30:00Z.json
```

### Example 2: Batch Experiments

```bash
bin/rapid-experiment --batch experiments/batch_example.yaml
```

Runs 3 experiments in parallel:
- H66: Email optimization
- H67: API latency
- H68: Cost reduction

## Troubleshooting

### Issue: Guardrail tests fail

**Solution**: Check test output and fix issues before proceeding

```bash
# Run tests manually
python3 -m pytest tests/test_email_draft_quality.py -v
```

### Issue: Metrics regress

**Solution**: Review change, adjust tolerance, or OMIT experiment

```bash
# Check experiment results
cat framework/results/experiments/H66_results_*.json
```

### Issue: Auto-merge not working

**Solution**: Ensure GitHub Actions has permissions

```yaml
# .github/workflows/scientific_method_validation.yml
permissions:
  contents: write
  pull-requests: write
```

## Best Practices

1. **Start small**: Run demo to understand workflow
2. **One change at a time**: Each hypothesis should test one thing
3. **Meaningful metrics**: Choose metrics that matter to users
4. **Tight tolerances**: Default to zero tolerance, relax only when justified
5. **Trust the framework**: Let automation do its job
6. **Iterate rapidly**: Run many small experiments, not few large ones

## Integration with Existing Systems

### TAA1/Scientific Notebook

```python
# Log results to scientific_notebook.db
from aican.science import evaluate_experiment

result = evaluate_experiment(...)

# Save to database
taa1.log_experiment_result(result)
```

### H61/H62/H63 Monetization

```python
# Use as evaluation layer
from aican.science import Hypothesis, MetricSpec

hypothesis = Hypothesis(
    id='H63',
    description='Dynamic pricing improves margin',
    metrics=[
        MetricSpec(name='gross_margin_pct', direction='higher_is_better', tolerance=0.0)
    ]
)
```

### EmailAgent

```python
# Wrap template changes as experiments
hypothesis = runner.generate_hypothesis_from_changes(
    hypothesis_id='H65',
    description='New subject line template',
    change_paths=['aican/email_maintenance_features.py']
)

result = runner.run_experiment(hypothesis)
```

## Next Steps

1. **Run demo**: `bin/scientific-method-demo`
2. **Read spec**: `docs/AICAN_DEV_SCIENTIFIC_METHOD.md`
3. **Run first experiment**: `bin/rapid-experiment --help`
4. **Review results**: `framework/results/experiments/`
5. **Iterate**: Generate more hypotheses and test!

## References

- **Specification**: `docs/AICAN_DEV_SCIENTIFIC_METHOD.md`
- **Core Framework**: `aican/science/dev_method.py`
- **Automation Layer**: `aican/science/rapid_experiment_runner.py`
- **Tests**: `tests/test_dev_scientific_method.py`
- **CLAUDE.md**: Anti-hallucination protocol
- **SOP v25.1**: H0M + KIO framework

---

**Let's progress at exponential pace with 0 regression!** 🚀
