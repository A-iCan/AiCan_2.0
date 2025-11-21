# [A]iCan Dev Scientific Method Framework - Usage Guide

**Version:** 1.0
**Date:** 2025-11-13
**Author:** CC (Claude Code)
**SOP:** v22.2.3

> **⚠️  DEPRECATION NOTICE (2025-11-17):**
>
> This document describes the legacy `framework.aican_scientific_method` API.
>
> **Please use the canonical implementation instead:**
> - **Module:** [`aican.science.scientific_method`](../aican/science/scientific_method.py)
> - **Documentation:** [Scientific Method Framework](../docs/SCIENTIFIC_METHOD_FRAMEWORK.md)
> - **Examples:**
>   - [H1/E1: CG Orchestrator](../tests/test_h1_e1_cg_orchestrator.py)
>   - [H2/E1: Tier-1 Agent Pack](../tests/test_h2_e1_tier1_agent_pack.py)
>   - [H3/E1: Email Agents](../tests/test_h3_e1_email_agents.py)
>
> **Migration Guide:**
> ```python
> # Old (deprecated):
> from framework.aican_scientific_method import ExperimentationHarness
>
> # New (canonical):
> from aican.science.scientific_method import (
>     ScientificMethod,
>     Hypothesis,
>     Experiment,
>     MetricSpec,
>     evaluate_experiment_simple,
>     record_experiment_simple,
> )
> ```

---

## Overview

The [A]iCan Dev Scientific Method Framework enables **rapid experimentation with AI-speed iteration** while maintaining **zero-regression guardrails**. Think of it like neural network training: generate many hypotheses, test rapidly, keep what works, prune what doesn't.

## Core Components

### 1. H0M Framework (Hypothesis-Outcome-Measurement)

**Purpose:** Statistical validation of changes before deployment

**Process:**
```python
from framework.aican_scientific_method import ExperimentationHarness

harness = ExperimentationHarness()

# Step 1: Define hypothesis
h = harness.create_hypothesis(
    h_id='optimize-startup-time',
    statement='If we lazy-load modules, then startup time decreases by >20%',
    success_criteria={'startup_time_ms': '< 100'}
)

# Step 2: Measure baseline (n ≥ 30 for statistical significance)
baseline = harness.measure_baseline(
    metric_name='startup_time_ms',
    command=['python3', '-c', 'import aican; print("OK")'],
    n=30
)

# Step 3: Make your change
# ... apply optimization ...

# Step 4: Measure outcome
outcome = harness.measure_outcome(
    hypothesis_id=h.id,
    metric_name='startup_time_ms',
    command=['python3', '-c', 'import aican; print("OK")'],
    n=30
)

# Step 5: Statistical validation (p < 0.05)
decision = harness.validate_hypothesis(h.id, outcome, baseline)

if decision['recommendation'] == 'ACCEPT_AND_DEPLOY':
    print(f"✅ Hypothesis confirmed (p={decision['p_value']:.3f})")
else:
    print(f"❌ Hypothesis rejected - revert changes")
```

**Criteria:**
- **Statistical Significance:** p < 0.05 (95% confidence)
- **Sample Size:** n ≥ 30
- **NNP Threshold:** ≥ 0.70 for deployment

---

### 2. KIO Framework (Keep/Integrate/Omit)

**Purpose:** Prune low-value components based on statistical evidence

**Decision Matrix:**
| NNP Score | Decision | Action |
|-----------|----------|--------|
| ≥ 0.70 | **KEEP** | Deploy, strengthen, invest |
| 0.40-0.69 | **INTEGRATE** | Adapt, refactor, test more |
| < 0.40 | **OMIT** | Prune, archive, remove |

**Example:**
```python
harness = ExperimentationHarness()

# Assess a component with functional tests
assessment = harness.assess_component(
    component_name='MyAgent',
    component_path='aican/agents/my_agent.py',
    test_commands=[
        ['python3', '-c', 'from aican.agents.my_agent import MyAgent; agent = MyAgent()'],
        ['python3', '-c', 'from aican.agents.my_agent import MyAgent; agent = MyAgent(); agent.process({})'],
    ],
    n_samples=30
)

print(f"NNP Score: {assessment.nnp_score:.3f}")
print(f"Decision: {assessment.decision}")  # KEEP / INTEGRATE / OMIT
print(f"Rationale: {assessment.rationale}")
```

---

### 3. F²S² Validation

All changes must meet **F²S² criteria**:

- **Fast:** P95 latency ≤ 5s (end-to-end)
- **Safe:** Zero secrets, mandatory validation
- **Simple:** Single responsibility, minimal coupling
- **Scalable:** Stateless, horizontal scaling

**Example:**
```python
# Bad: Violates F²S² (not Fast)
def slow_operation():
    time.sleep(10)  # ❌ P95 > 5s

# Good: Meets F²S² (Fast)
def fast_operation():
    return cached_result  # ✅ P95 < 1s
```

---

### 4. Zero-Regression Guardrails

**Mandatory:** Always check for regressions before deployment

**Workflow:**
```python
harness = ExperimentationHarness()

# 1. Assess all components and save baseline
for component in all_components:
    harness.assess_component(...)

harness.save_baseline('baseline.json')

# 2. Make changes...

# 3. Before deployment: regression check
regression_report = harness.regression_check('baseline.json')

if regression_report['status'] == 'FAIL':
    print(f"❌ REGRESSION DETECTED: {regression_report['regression_count']} components degraded")
    for reg in regression_report['regressions']:
        print(f"  - {reg['component']}: {reg['baseline_nnp']:.3f} → {reg['current_nnp']:.3f}")
    sys.exit(1)
else:
    print("✅ NO REGRESSIONS - safe to deploy")
```

---

## Real-World Example: Repository Analysis

See `framework/analyze_repository.py` for a complete example that:

1. **Assesses critical components** using functional tests
2. **Tests hypotheses** (e.g., requirements.txt fix impact)
3. **Validates claims** with adversarial testing
4. **Generates KIO recommendations** with statistical backing
5. **Identifies critical issues** with evidence

**Run it:**
```bash
python3 framework/analyze_repository.py
```

**Output:**
```
================================================================================
[A]iCan Repository Deep Analysis - Scientific Method Framework
================================================================================

PHASE 1: Assessing Critical Components (Functional Tests)
Testing: BaseAgent
  NNP Score: 1.000
  Decision: KEEP
  Rationale: High NNP (1.00) - Component is production-ready

...

PHASE 4: Keep/Integrate/Omit Recommendations
KEEP (3 components):
  - BaseAgent (NNP: 1.000)
  - DeploymentAgent (NNP: 1.000)
  - AiCanOrchestrator (NNP: 1.000)

INTEGRATE (2 components):
  - FastAPI_App (NNP: 0.500)
  - EightPhasePipeline (NNP: 0.500)

OMIT (0 components):

Repository Health Score: 80.0/100
```

---

## Advanced Patterns

### Pattern 1: Rapid A/B Testing

```python
# Test two approaches, keep the best
h1 = harness.create_hypothesis('approach-a', 'If we use async, then latency < 100ms', {...})
h2 = harness.create_hypothesis('approach-b', 'If we use threads, then latency < 100ms', {...})

baseline = harness.measure_baseline('latency_ms', test_cmd)

# Test approach A
apply_async_approach()
outcome_a = harness.measure_outcome(h1.id, 'latency_ms', test_cmd, n=30)
decision_a = harness.validate_hypothesis(h1.id, outcome_a, baseline)

revert_changes()

# Test approach B
apply_threaded_approach()
outcome_b = harness.measure_outcome(h2.id, 'latency_ms', test_cmd, n=30)
decision_b = harness.validate_hypothesis(h2.id, outcome_b, baseline)

# Keep the winner
if decision_a['nnp_score'] > decision_b['nnp_score']:
    print("✅ Approach A wins - deploying async version")
    apply_async_approach()
else:
    print("✅ Approach B wins - deploying threaded version")
    apply_threaded_approach()
```

### Pattern 2: Continuous Monitoring

```python
# Periodic NNP tracking
import schedule

def monitor_components():
    harness = ExperimentationHarness()

    for component in critical_components:
        assessment = harness.assess_component(...)

        if assessment.nnp_score < 0.70:
            alert(f"⚠️ Component {component} degraded: NNP={assessment.nnp_score:.3f}")

    # Generate weekly KIO report
    report = harness.generate_kio_report()
    send_to_team(report)

schedule.every().week.do(monitor_components)
```

### Pattern 3: Automated Pruning

```python
# Automatically archive low-value components
harness = ExperimentationHarness()

# Assess all components
assessments = []
for path in Path('aican').rglob('*.py'):
    assessment = harness.assess_component(
        component_name=path.stem,
        component_path=str(path),
        test_commands=generate_tests(path)
    )
    assessments.append(assessment)

# Generate KIO report
report = harness.generate_kio_report()

# Auto-archive OMIT components
for comp in report['decisions']['OMIT']:
    archive_path = Path('archive') / comp['component']
    shutil.move(comp['path'], archive_path)
    log(f"🗑️ Pruned {comp['component']} (NNP={comp['nnp_score']:.3f})")
```

---

## Anti-Patterns to Avoid

### ❌ Anti-Pattern 1: Testing Without Baseline
```python
# BAD: No baseline comparison
outcome = harness.measure_outcome('my-hyp', 'metric', cmd, n=30)
# How do you know if it improved?

# GOOD: Always measure baseline first
baseline = harness.measure_baseline('metric', cmd, n=30)
outcome = harness.measure_outcome('my-hyp', 'metric', cmd, n=30)
decision = harness.validate_hypothesis('my-hyp', outcome, baseline)
```

### ❌ Anti-Pattern 2: Insufficient Samples
```python
# BAD: Not enough samples (n < 30)
outcome = harness.measure_outcome('hyp', 'metric', cmd, n=5)  # ❌

# GOOD: Statistical significance requires n ≥ 30
outcome = harness.measure_outcome('hyp', 'metric', cmd, n=30)  # ✅
```

### ❌ Anti-Pattern 3: Ignoring Regression Checks
```python
# BAD: Deploy without regression check
make_changes()
deploy()  # ❌ Could break existing functionality

# GOOD: Always check for regressions
make_changes()
regression_report = harness.regression_check()
if regression_report['status'] == 'PASS':
    deploy()  # ✅ Safe
else:
    revert()  # ❌ Regressions detected
```

### ❌ Anti-Pattern 4: False Metrics
```python
# BAD: Testing structure instead of behavior
test_cmd = ['ls', 'aican/agents/my_agent.py']  # ❌ File exists != works

# GOOD: Test actual functionality
test_cmd = ['python3', '-c', 'from aican.agents.my_agent import MyAgent; MyAgent().process({})']  # ✅
```

---

## Integration with SOP v22.2.3

The Scientific Method Framework fully complies with SOP v22.2.3:

- **§ 0.9 IFF Protocol:** Framework executes tests directly (no user intervention)
- **§ 1.0 KASD:** Assessment phase follows Know-Assess-Strategize-Delegate
- **H0M + KIO:** Directly implements SOP v22.2.3 decision frameworks
- **F²S²:** All operations meet Fast, Safe, Simple, Scalable criteria
- **Zero-Fake Principle:** All metrics are verifiable, evidence-based

---

## Next Steps

1. **Run Initial Assessment:**
   ```bash
   python3 framework/analyze_repository.py
   ```

2. **Review KIO Report:**
   ```bash
   cat framework/results/kio_report_*.json
   ```

3. **Fix P0 Issues:**
   - Install missing dependencies
   - Fix failing components (NNP < 0.70)

4. **Save Baseline:**
   ```python
   harness.save_baseline()
   ```

5. **Iterate with Confidence:**
   - Make changes
   - Test hypotheses
   - Check regressions
   - Deploy validated improvements

---

**Remember:** "Structure without behavior is worthless. Always test actual functionality with real data." (CLAUDE.md)
