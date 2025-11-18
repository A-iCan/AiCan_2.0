# AiCan Scientific Method Framework - Implementation Guide

**Version:** 1.0
**Date:** 2025-11-16
**Status:** Production-Ready
**Compliance:** SOP v25.1, H₀M Methodology, Zero Regression

> **📦 Canonical Implementation:** [`aican.science.scientific_method`](../aican/science/scientific_method.py)
>
> **Quick Start:**
> ```python
> from aican.science.scientific_method import (
>     ScientificMethod,
>     MetricSpec,
>     Hypothesis,
>     Experiment,
>     evaluate_experiment_simple,
>     record_experiment_simple,
> )
> ```
>
> **Example Tests:**
> - H1/E1: [CG Orchestrator](../tests/test_h1_e1_cg_orchestrator.py)
> - H2/E1: [Tier-1 Agent Pack](../tests/test_h2_e1_tier1_agent_pack.py)
> - H3/E1: [Email Agents](../tests/test_h3_e1_email_agents.py)

---

## Executive Summary

Implemented a production-grade scientific experimentation framework combining:

- **Meta AI Lab** pattern: Rapid iteration (<1 hour) with automatic regression prevention
- **Salesforce Agentforce** pattern: Batch testing with multi-dimensional quality assessment
- **AWS SageMaker** pattern: Rigorous statistical validation (p<0.01, n≥300)
- **Google Vertex AI** pattern: Comprehensive experiment tracking and registry

**Key Achievement:** Enables AI-speed experimentation with **ZERO regression tolerance**.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                  Scientific Method Workflow                 │
└─────────────────────────────────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
┌─────────────────┐  ┌──────────────┐  ┌────────────────┐
│ 1. PROPOSE      │  │ 2. IMPLEMENT │  │ 3. EVALUATE    │
│                 │  │              │  │                │
│ - Define H₀/H₁  │  │ - Branch     │  │ - Collect n≥300│
│ - Power analysis│  │ - Delegate   │  │ - H₀M validate │
│ - Capacity check│  │ - Measure    │  │ - KIO verdict  │
└─────────────────┘  └──────────────┘  └────────────────┘
         │                   │                   │
         └───────────────────┴───────────────────┘
                             │
                             ▼
                  ┌────────────────────┐
                  │ 4. DECISION        │
                  │                    │
                  │ KEEP   (NNP≥0.70)  │
                  │ INTEGRATE (0.40+)  │
                  │ OMIT   (NNP<0.40)  │
                  └────────────────────┘
```

---

## Components

### 1. Experiment Registry (`aican/science/experiment_registry.py`)

Central truth source for all experiments.

**Key Classes:**
- `ExperimentMetadata`: Complete experiment tracking
- `StatisticalDesign`: H₀M methodology (n≥300, p<0.01, power≥0.80)
- `RegressionCheck`: Zero-tolerance regression gates
- `ExperimentRegistry`: Persistent storage with atomic writes

**Example Usage:**
```python
from aican.science.experiment_registry import create_registry, StatisticalDesign, ExperimentMetadata

# Create registry
registry = create_registry()

# Define statistical design
stat_design = StatisticalDesign(
    null_hypothesis="Mean setup time before = Mean setup time after",
    alternative_hypothesis="Mean setup time after < Mean setup time before",
    alpha=0.01,  # p-value threshold
    power=0.80,  # Statistical power
    effect_size_min=0.50,  # Minimum detectable effect (Cohen's d)
    n_required=312  # Required sample size from power analysis
)

# Create experiment
experiment = ExperimentMetadata(
    experiment_id="H1-E-20250116T120000Z",
    hypothesis_id="H1",
    correlation_id="exp-h1-001",
    title="DevApp Scaffolding Reduces Setup Time by ≥50%",
    description="Test if DevApp CLI scaffolding reduces Chrome Extension setup time",
    hypothesis="DevApp scaffolding reduces setup time from 45min to ≤22.5min",
    statistical_design=stat_design
)

# Register
registry.register(experiment)
```

**Industry Pattern:** Google Vertex AI (experiment tracking + model registry)

---

### 2. H₀M Statistical Validator (`aican/science/h0m_validator.py`)

Rigorous statistical testing with fail-fast gates.

**Key Classes:**
- `H0MValidator`: Main validator with power analysis
- `HypothesisTest`: Two-sample t-test (Welch's)
- `FailFastGate`: Zero-tolerance regression detection
- `PowerAnalysis`: Sample size calculation

**Example Usage:**
```python
from aican.science.h0m_validator import H0MValidator, ValidationResult

# Create validator
validator = H0MValidator(
    experiment_id="H1-E-TEST",
    alpha=0.01,
    power=0.80,
    min_effect_size=0.20
)

# Add hypothesis test (requires n≥150 per group)
baseline_samples = [45, 42, 48, 50, 44, ...]  # 200 samples
treatment_samples = [22, 25, 20, 23, 24, ...]  # 200 samples

validator.add_hypothesis_test(baseline_samples, treatment_samples)

# Add fail-fast gates (ZERO regression tolerance)
validator.add_fail_fast_gate(
    metric_name="code_quality_score",
    baseline_value=0.85,
    treatment_value=0.87,
    direction="higher_is_better",
    tolerance=0.0  # ZERO tolerance
)

# Validate
result, reason = validator.validate()

if result == ValidationResult.PASS:
    print(f"✅ Experiment passed: {reason}")
else:
    print(f"❌ Experiment failed: {reason}")
```

**Statistical Guarantees:**
- **Type I Error (α):** p < 0.01 (99% confidence)
- **Type II Error (β):** power ≥ 0.80 (80% chance of detecting real effect)
- **Sample Size:** n ≥ 300 total (Central Limit Theorem applies)
- **Effect Size:** Cohen's d ≥ 0.20 (small-to-medium practical significance)

**Industry Pattern:** AWS SageMaker (precision-recall, statistical rigor) + Meta AI Lab (fail-fast)

---

### 3. Scientific Coordinator Agent (`aican/agents/scientific_coordinator.py`)

Event-driven orchestration of experiments.

**Architecture:**
- **Type:** CORE SUBAGENT (NOT autonomous daemon)
- **Activation:** Event-driven via Bus Protocol v3
- **Integration:** Orchestrates CU (Cursor), CC (Claude Code), GH (GitHub Copilot)

**Example Usage:**
```python
import asyncio
from aican.agents.scientific_coordinator import create_coordinator

async def main():
    coordinator = create_coordinator()

    # 1. PROPOSE EXPERIMENT
    exp_id = await coordinator.propose_experiment(
        hypothesis_id="H1",
        title="DevApp Scaffolding Reduces Setup Time by ≥50%",
        description="Test if DevApp CLI scaffolding reduces setup time",
        hypothesis="DevApp scaffolding reduces setup time from 45min to ≤22.5min",
        null_hypothesis="Mean setup time after = Mean setup time before",
        alternative_hypothesis="Mean setup time after < Mean setup time before",
        jules_tasks_estimate=60
    )

    # 2. RUN EXPERIMENT
    success, msg = await coordinator.run_experiment(
        experiment_id=exp_id,
        implementation_directive="Create DevApp CLI scaffolding command",
        target_agents=["CU", "CC"]
    )

    # 3. COLLECT MEASUREMENTS (in practice, this happens during implementation)
    baseline_samples = [45, 42, 48, ...]  # n≥150
    treatment_samples = [22, 25, 20, ...]  # n≥150

    # 4. EVALUATE
    from aican.science.experiment_registry import RegressionCheck

    regression_checks = [
        RegressionCheck(
            metric_name="code_quality_score",
            baseline_value=0.85,
            treatment_value=0.87,
            direction="higher_is_better",
            tolerance=0.0
        )
    ]

    verdict, reason = await coordinator.evaluate_experiment(
        experiment_id=exp_id,
        baseline_samples=baseline_samples,
        treatment_samples=treatment_samples,
        regression_checks=regression_checks,
        nnp_components={
            "value": 0.85,
            "feasibility": 0.70,
            "alignment": 0.90,
            "risk": 2.0
        }
    )

    print(f"Verdict: {verdict.value} - {reason}")

asyncio.run(main())
```

**Industry Pattern:** Meta AI Lab (event-driven, <1 hour turnaround)

---

### 4. GitHub Actions Integration (`.github/workflows/experiment-dispatch.yml`)

Automated experiment execution via GitHub Actions.

**Triggers:**
- `repository_dispatch` (event: `experiment-dispatch`)
- `workflow_dispatch` (manual trigger)

**Jobs:**
1. **experiment-execution**: Run experiment workflow
2. **capacity-check**: Monitor Jules 300/day limit

**Example Dispatch:**
```bash
gh api repos/A-iCan/AiCan_2.0/dispatches -X POST \
  -F event_type='experiment-dispatch' \
  -f client_payload='{
    "experiment_id": "H1-E-20250116T120000Z",
    "hypothesis_id": "H1",
    "action": "run",
    "branch": "experiment/h1-devapp-scaffold"
  }'
```

**Industry Pattern:** GitHub Actions dispatch (not polling)

---

## Monetization Hypotheses

Three production-ready hypotheses defined in `DevAge/experiments/monetization_hypotheses.json`:

### H1: DevApp Scaffolding (P0)
- **Target:** Reduce setup time from 45min to ≤22.5min (50% reduction)
- **n required:** 312
- **Jules estimate:** 60 tasks
- **Expected NNP:** 0.267 (INTEGRATE)

### H2: Gumroad Auto-Deployment (P0)
- **Target:** Increase conversion rate from 10% to ≥13% (30% relative increase)
- **n required:** 400
- **Jules estimate:** 80 tasks
- **Expected NNP:** 0.194 (INTEGRATE)

### H3: Multi-Armed Bandit Pricing (P1)
- **Target:** Increase ARPU from $5 to ≥$6 (20% increase)
- **n required:** 500
- **Jules estimate:** 120 tasks
- **Expected NNP:** 0.088 (OMIT - needs refinement)

**Capacity Planning:**
- Jules daily limit: 300 tasks
- Can run H1+H2 in parallel (140 total)
- Or H3 alone (120 tasks)
- **Recommendation:** Stagger experiments to avoid capacity overrun

---

## Statistical Validation Requirements

All experiments must meet these thresholds:

| Requirement | Threshold | Rationale |
|-------------|-----------|-----------|
| **Minimum sample size** | n ≥ 300 | Central Limit Theorem, adequate power |
| **Significance level** | p < 0.01 | Bonferroni correction, low Type I error |
| **Statistical power** | ≥ 0.80 | 80% chance of detecting real effects |
| **Minimum effect size** | \|d\| ≥ 0.20 | Cohen's d small-to-medium practical significance |
| **Regression tolerance** | 0.0 | **ZERO** regression allowed on existing metrics |

**Fail-Fast Principle:** Stop immediately on first regression, no batching delays.

---

## KIO Decision Framework

**NNP Score = (Value × Feasibility × Alignment) / Risk**

| NNP Score | Decision | Action |
|-----------|----------|--------|
| **≥ 0.70** | **KEEP** | Merge to main, deploy to production |
| **0.40 - 0.69** | **INTEGRATE** | Merge with adaptations, monitor closely |
| **< 0.40** | **OMIT** | Reject, document learnings, prune |

**Example:**
```python
NNP = (0.85 × 0.70 × 0.90) / 2.0 = 0.267 → INTEGRATE
```

---

## Capacity Tracking

**Jules Subscription Limits:**
- Daily limit: 300 tasks
- Concurrent limit: 60 tasks
- Cost: $19.99/month (overage = pay-per-token)

**Capacity Report:**
```python
coordinator = create_coordinator()
report = coordinator.get_capacity_report()

# Output:
# {
#   "date": "2025-11-16",
#   "daily_limit": 300,
#   "used": 140,
#   "available": 160,
#   "percent_used": 46.7,
#   "status": "ok"  # or "warning" (>80%), "critical" (>90%)
# }
```

**Alerts:**
- **Warning:** >80% capacity (240/300)
- **Critical:** >90% capacity (270/300)
- **Action:** Throttle new experiments, prioritize P0

---

## Zero Regression Enforcement

**Anti-Hallucination Protocol** (from CLAUDE.md):

### ❌ What NOT to Do:
1. ~~Assume imports = functionality~~
2. ~~Count trivial tests as real tests~~
3. ~~Round up percentages (40% → "mostly working")~~
4. ~~Trust status files without verification~~
5. ~~Hide failures or minimize issues~~

### ✅ What TO Do:
1. **Run actual execution tests** (not just imports)
2. **Test with real data** (not mock or trivial)
3. **Verify with system commands** (`ps aux`, not status files)
4. **Count only functional tests** (not trivial checks)
5. **Report exact numbers** ("36/88 (40.9%)" not "mostly working")
6. **Document failures** (don't hide or minimize)

**Golden Rule:**
> "Structure without behavior is worthless. Always test actual functionality with real data."

---

## Bus Protocol v3 Integration

**Verified Schema** (from `DevAge/bus/message_bus.jsonl`):

```json
{
  "correlation_id": "exp-h1-001",
  "from": "scientific_coordinator",
  "to": ["CU", "CC", "GH"],
  "type": "COORDINATION",
  "action": "EXPERIMENT_PROPOSED",
  "ts": "2025-11-16T00:00:00Z",
  "body": {
    "experiment_id": "H1-E-20250116T120000Z",
    "hypothesis_id": "H1",
    "statistical_design": {
      "n_required": 312,
      "alpha": 0.01,
      "power": 0.80
    }
  },
  "idempotency_key": "scientific_coordinator-experiment-a7b3f21c"
}
```

**Idempotency Key Pattern:**
```
{actor}-{kind}-{hash}
```

Example: `scientific_coordinator-experiment-a7b3f21c`

---

## Testing & Validation

**Test Coverage:**
- Unit tests: `tests/test_scientific_framework_integration.py`
- Integration tests: Experiment registry, H₀M validator, coordinator
- Regression tests: Verify existing `dev_method.py` unchanged

**Run Tests:**
```bash
# Install dependencies
pip install scipy numpy statsmodels anthropic pytest

# Run tests
pytest tests/test_scientific_framework_integration.py -v

# Expected output:
# ✅ test_create_registry PASSED
# ✅ test_register_experiment PASSED
# ✅ test_validator_with_valid_improvement PASSED
# ✅ test_validator_fails_on_regression PASSED
# ✅ test_propose_experiment PASSED
# ✅ test_jules_capacity_enforcement PASSED
# ✅ test_zero_regression PASSED
```

---

## Implementation Checklist

### Before Starting:
- [ ] Read SOP v25 (NOT v23)
- [ ] Verify `message_bus.jsonl` schema
- [ ] Check Jules capacity (300/day limit)
- [ ] Confirm agent architecture (CORE vs SUBAGENT)

### Phase 0: Grounding (Week 1)
- [x] Extract actual bus schema from `message_bus.jsonl`
- [x] Document existing patterns (n≥10 messages)
- [x] Identify CORE SUBAGENTS vs CORE AGENTS
- [x] Map Jules current usage (baseline)

### Phase 1: Statistical Framework (Week 2)
- [x] Implement H₀M validator (n≥300, p<0.01)
- [x] Add power analysis calculator
- [x] Create experiment registry with statistical fields
- [x] Add fail-fast architecture

### Phase 2: Minimal Viable Experiment (Week 3)
- [ ] Design H1 with proper statistical design
- [ ] Implement on feature branch
- [ ] Collect n=312 samples
- [ ] Run statistical tests
- [ ] ONLY merge if p<0.01 AND no regression

### Phase 3: Scale (Week 4+)
- [ ] Monitor Jules capacity (alert at 250/300)
- [ ] Track experiment outcomes
- [ ] Prune failed hypotheses
- [ ] Document learnings

---

## Industry Best Practices Applied

### Salesforce Agentforce Testing Center
- ✅ Batch testing at scale (n≥300)
- ✅ Multi-dimensional quality assessment (coherence, completeness, conciseness, speed)
- ✅ Sandbox isolation (feature branches)
- ✅ Post-deployment monitoring (capacity tracking)

### Meta AI Lab
- ✅ Pre-production A/B testing framework
- ✅ <1 hour measurement turnaround (fail-fast)
- ✅ **Automatic regression prevention** (ZERO tolerance)
- ✅ Continuous execution of common workflows

### AWS SageMaker
- ✅ Experiment tracking with comprehensive metadata
- ✅ Statistical validation (precision-recall, ROC, confusion matrices)
- ✅ Model registry (experiment registry)
- ✅ SageMaker Clarify integration (statistical bias detection)

### Google Vertex AI
- ✅ Autologging for experiments
- ✅ TensorBoard-style visualization (via reports)
- ✅ Metadata tracking
- ✅ Pipeline automation (GitHub Actions)

---

## Critical Lessons Learned

### From CF's Framework Analysis:

**KEEP (NNP ≥ 0.70):**
- Scientific method loop structure (0.82)
- Idempotency key pattern (0.88)
- Experiment registry concept (0.75)

**INTEGRATE (0.40 ≤ NNP < 0.70):**
- Bus Protocol v3 schema (0.62) - after MVG verification ✅
- Coordination dispatch (0.58) - after workflow verification ✅
- Resource allocation (0.42) - cut from 400 to 220 Jules ✅
- Monetization hypotheses (0.68) - added statistical design ✅

**OMIT (NNP < 0.40):**
- ❌ CG as autonomous daemon (0.12) - violates architecture
- ❌ `/api/cg-relay` assumption (0.08) - phantom endpoint
- ❌ SOP v23 references (0.05) - version drift
- ❌ Jules unlimited (0.15) - capacity violation

---

## Quick Start Example

```python
#!/usr/bin/env python3
"""Quick start: Propose and run monetization experiment"""

import asyncio
from aican.agents.scientific_coordinator import create_coordinator
from aican.science.experiment_registry import RegressionCheck

async def main():
    coordinator = create_coordinator()

    # Check capacity first
    report = coordinator.get_capacity_report()
    print(f"Jules capacity: {report['used']}/{report['daily_limit']} ({report['percent_used']:.0f}%)")

    # Propose H1: DevApp Scaffolding
    exp_id = await coordinator.propose_experiment(
        hypothesis_id="H1",
        title="DevApp Scaffolding Reduces Setup Time by ≥50%",
        description="Test if DevApp CLI scaffolding reduces Chrome Extension setup time from 45min to ≤22.5min",
        hypothesis="DevApp scaffolding reduces setup time by 50%",
        null_hypothesis="Mean setup time after = Mean setup time before",
        alternative_hypothesis="Mean setup time after < Mean setup time before",
        jules_tasks_estimate=60
    )

    print(f"✅ Experiment proposed: {exp_id}")

    # Run experiment
    success, msg = await coordinator.run_experiment(
        experiment_id=exp_id,
        implementation_directive="Create `devapp scaffold chrome-extension` command with Gumroad integration",
        target_agents=["CU", "CC"]
    )

    print(f"✅ Experiment running: {msg}")

if __name__ == "__main__":
    asyncio.run(main())
```

---

## Support & References

**Documentation:**
- This file: `docs/SCIENTIFIC_METHOD_FRAMEWORK.md`
- Monetization hypotheses: `DevAge/experiments/monetization_hypotheses.json`
- CLAUDE.md: Anti-hallucination protocol
- .claude/CLAUDE.md: Agent architecture, SOP v25

**Code:**
- Experiment registry: `aican/science/experiment_registry.py`
- H₀M validator: `aican/science/h0m_validator.py`
- Scientific coordinator: `aican/agents/scientific_coordinator.py`
- Tests: `tests/test_scientific_framework_integration.py`

**Workflows:**
- Experiment dispatch: `.github/workflows/experiment-dispatch.yml`

**Contact:**
- Questions: Post to Issue #216 (Team Bus Loop)
- Bugs: GitHub Issues
- Capacity issues: Check Jules usage with `coordinator.get_capacity_report()`

---

**Version:** 1.0
**Last Updated:** 2025-11-16
**Status:** ✅ Production-Ready
