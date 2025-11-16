# AiCan Dev Scientific Method Framework

**AI-speed experimentation with zero-regression guardrails**

Think neural network training: generate hypotheses, test rapidly, keep what works, prune what doesn't!

## Overview

The AiCan Dev Scientific Method enables rapid, data-driven experimentation with automatic regression prevention. It's designed for exponential-pace innovation with zero tolerance for breaking existing functionality.

### Core Components

1. **KASD Workflow**: Know → Assess → Strategize → Delegate
2. **H0M Validation**: Hypothesis → Outcome → Measurement (p < 0.05, n ≥ 30)
3. **KIO Decisions**: Keep / Integrate / Omit based on NNP scores
4. **Guardrails**: Real-time monitoring with automatic rollback
5. **Bus Integration**: Multi-agent experiment coordination via v3 protocol

## Installation

### Dependencies

The Scientific Method framework requires statistical libraries:

```bash
pip install numpy scipy
```

Optional (for advanced power analysis):
```bash
pip install statsmodels
```

## Quick Start

### Basic Usage

```python
from aican.science import ScientificMethod, Experiment

# Initialize framework
method = ScientificMethod()

# Create experiment
experiment = method.create_experiment(
    experiment_id="E1",
    title="Feature X improves metric Y",
    description="Test if new feature increases engagement",
    hypothesis="Feature X increases Y by 30%",
    primary_metrics=["engagement_rate"],
    guardrail_metrics=["error_rate", "latency"]
)

# Collect baseline metrics
method.collect_baseline(experiment, {
    "engagement_rate": 0.15,
    "error_rate": 0.01,
    "latency": 100.0
})

# Deploy treatment and collect metrics
method.collect_treatment(experiment, {
    "engagement_rate": 0.20,  # 33% improvement!
    "error_rate": 0.01,        # No regression
    "latency": 95.0            # Improved
})

# Evaluate with H0M + KIO
outcome = method.evaluate_experiment(
    experiment,
    value=0.8,        # Business value (0-1)
    feasibility=0.9,  # Implementation feasibility (0-1)
    alignment=0.9,    # Strategic alignment (0-1)
    risk=1.2          # Risk score (1-5)
)

# Check verdict
if outcome.verdict == "KEEP":
    print(f"✅ Success! NNP: {outcome.nnp_score:.3f}")
    print("Deploying to production...")
elif outcome.verdict == "INTEGRATE":
    print("⚙️ Needs optimization. Creating follow-up experiments...")
else:
    print("❌ Failed. Rolling back...")
```

### Run Demo

```bash
python3 examples/scientific_method/rapid_experimentation_demo.py
```

## Architecture

### KASD Workflow

Structured thinking for experiments:

- **Know**: Context, constraints, current state
- **Assess**: Risks, dependencies, impact analysis
- **Strategize**: Tasks, priorities, sequence
- **Delegate**: Agent assignments, success criteria

### H0M Validation

Statistical rigor following industry standards:

- **Sample size**: n ≥ 300 (power analysis driven)
- **Significance**: p < 0.01 (Bonferroni corrected)
- **Power**: ≥ 0.80 (Type II error protection)
- **Effect size**: |d| ≥ 0.20 (Cohen's d, practical significance)

### KIO Decisions

Automatic verdict based on NNP score:

- **NNP ≥ 0.70**: **KEEP** → Deploy to production
- **0.40 ≤ NNP < 0.70**: **INTEGRATE** → Adapt and iterate
- **NNP < 0.40**: **OMIT** → Prune and archive

**NNP Formula**: `(Value × Feasibility × Alignment) / Risk`

### Guardrails

Zero-tolerance regression prevention:

- **Real-time monitoring**: Check metrics during experiments
- **Violation detection**: P0/P1/P2 severity levels
- **Automatic rollback**: Instant git revert on violations
- **Debounce**: Configurable tolerance duration

## Industry Patterns

This framework incorporates best practices from:

- **Meta Gatekeeper**: Staged rollout with metrics-driven decisions
- **AWS SageMaker**: Experiment tracking with statistical validation
- **Salesforce Agentforce**: Guardrails as operational boundaries
- **Microsoft Azure MLOps**: Model registry with metadata tracking
- **Google Firebase**: Frequentist inference for A/B testing

## Module Reference

### `framework.py`

Main orchestration layer:
- `ScientificMethod`: High-level experiment runner
- `KASDWorkflow`: Structured planning
- `Experiment`: Simplified experiment interface
- `ExperimentOutcome`: Results with verdict

### `experiments.py`

Experiment management (from `experiment_registry.py`):
- `ExperimentMetadata`: Full experiment tracking
- `ExperimentRegistry`: Centralized registry
- `ExperimentStatus`: Lifecycle states
- `ExperimentVerdict`: KIO decisions

### `guardrails.py`

Real-time safety:
- `GuardrailSystem`: Monitoring and rollback
- `GuardrailMetric`: Threshold definitions
- `GuardrailViolation`: Violation records
- `ViolationSeverity`: P0/P1/P2 levels

### `measurements.py`

Statistical validation (from `h0m_validator.py`):
- `H0MMeasurement`: Hypothesis testing
- `StatisticalValidator`: Power analysis
- `SampleStatistics`: Descriptive stats

### `decisions.py`

KIO automation:
- `KIODecision`: Verdict enum
- `NNPCalculator`: Score calculation
- `DecisionEngine`: High-level API

### `bus_integration.py`

Multi-agent coordination:
- `BusExperimentCoordinator`: v3 bus integration
- `post_experiment_directive()`: Trigger experiments
- `post_experiment_result()`: Share outcomes

## Examples

See `examples/scientific_method/` for:

1. **rapid_experimentation_demo.py**: Full framework demo
   - E1: Successful experiment (KEEP verdict)
   - E2: Guardrail violation with rollback
   - E3: Multi-agent bus coordination

## Testing

Run framework tests:

```bash
pytest tests/test_science_framework.py -v
pytest tests/test_dev_scientific_method.py -v
```

## Integration

### With v3 Bus

```python
from aican.science.bus_integration import create_bus_coordinator

coordinator = create_bus_coordinator()

# Post experiment DIRECTIVE
coordinator.post_experiment_directive(
    experiment_id="E1",
    title="Test experiment",
    description="Hypothesis testing",
    correlation_id="exp-e1-001"
)

# Post experiment result
coordinator.post_experiment_result(
    outcome=outcome,
    correlation_id="exp-e1-001"
)
```

### With Experiment Registry

```python
from aican.science.experiment_registry import create_registry

registry = create_registry()

# Register experiment
registry.register(experiment_metadata)

# Update status
registry.update(experiment_id, status=ExperimentStatus.COMPLETED)

# Query experiments
keep_experiments = registry.list_by_verdict(ExperimentVerdict.KEEP)
```

## Philosophy

**"Think neural network training for your development process"**

- **Generate hypotheses aggressively** - Don't hold back ideas
- **Test rapidly** - AI-speed iteration, not human-speed
- **Keep what works** - Automatic KEEP decisions (NNP ≥ 0.70)
- **Prune what doesn't** - Automatic OMIT with rollback
- **Zero regression** - Guardrails enforce strict thresholds

**Result**: Exponential innovation pace with production stability.

## References

- `CLAUDE.md` § Anti-Hallucination Protocol
- `DevAge/notes/cg-research-monetization-2025-11-16.md` (CG blueprint)
- SOP v25.1 § H0M + KIO Decision Framework
- `aican/science/dev_method.py` (core primitives)

---

**Version**: 1.0.0  
**Status**: Production-ready  
**License**: AiCan Internal
