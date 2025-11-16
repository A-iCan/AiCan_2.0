# AiCan Dev Scientific Method Framework - Architecture Design

## Executive Summary

This framework enables **AI-speed rapid experimentation with zero regression** through a unified scientific method pipeline that integrates:
- Hypothesis-driven development (HDD)
- Statistical validation (H0M framework)
- Automated decision-making (KIO system)
- Regression prevention guardrails
- Continuous feedback loops

**Design Principles:**
- **F²S²**: Fast (P95 ≤ 5s), Safe (zero secrets), Simple (single responsibility), Scalable (stateless)
- **Evidence-Based**: Real functional tests, not imports or status files
- **Integration-First**: Connects existing AiCan components into unified pipeline
- **Industry-Validated**: Based on Google Vizier, AWS SageMaker, Meta Ax patterns

---

## Critical Analysis: Keep/Integrate/Omit Assessment

### KEEP (NNP ≥ 0.70) - Production-Ready Components
- ✅ Statistical Evaluator (ADSM Phase V) - rigorous, tested
- ✅ TAA Statistical Agent - comprehensive analysis capability
- ✅ Base Agent Architecture - OpenTelemetry, Trust Layer
- ✅ Orchestrator Engine - event-driven, error handling
- ✅ ATLAS Reasoning Engine - hybrid deterministic + LLM
- ✅ CI Gates System - integrated testing framework
- ✅ Execution Engine (47K lines) - sandboxed, battle-tested

### INTEGRATE (NNP 0.40-0.69) - Needs Adaptation
- ⚠️ H0M Demo Framework - good concept, needs production hardening
- ⚠️ Scientific Method Skeleton - template exists, needs integration
- ⚠️ Testing Framework - comprehensive but not connected to experiments

### OMIT (NNP < 0.40) - Prune or Replace
- ❌ Status files for validation - replaced with system commands
- ❌ Import-only testing - replaced with functional execution tests
- ❌ Standalone demos - must integrate or remove

---

## Architecture Overview

### System Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                    AiCan Dev Scientific Method                      │
│                         Pipeline (v1.0)                             │
└─────────────────────────────────────────────────────────────────────┘

Phase 1: GENERATE                Phase 2: STRATEGIZE
┌──────────────────┐             ┌──────────────────┐
│ Hypothesis       │────────────▶│ Experiment       │
│ Generator        │             │ Planner          │
│                  │             │                  │
│ - LLM-assisted   │             │ - Task breakdown │
│ - Template-based │             │ - Resource est.  │
│ - Historical     │             │ - Risk analysis  │
└──────────────────┘             └──────────────────┘
         │                                │
         │                                │
         ▼                                ▼
┌──────────────────────────────────────────────────┐
│         Hypothesis Registry (BigQuery)           │
│  - Version control   - Metadata tracking         │
│  - Lineage           - Status (pending/active)   │
└──────────────────────────────────────────────────┘
                         │
                         ▼
Phase 3: EXECUTE                 Phase 4: MEASURE
┌──────────────────┐             ┌──────────────────┐
│ Experiment       │────────────▶│ Statistical      │
│ Executor         │             │ Validator        │
│                  │             │                  │
│ - Variant A/B    │             │ - H0M framework  │
│ - Parallel runs  │             │ - T-tests        │
│ - n ≥ 30 samples │             │ - Bootstrap CI   │
│ - Real data      │             │ - TAA Agent      │
└──────────────────┘             └──────────────────┘
         │                                │
         │                                │
         ▼                                ▼
┌──────────────────────────────────────────────────┐
│         Metrics Store (BigQuery)                 │
│  - Time-series data  - Baseline tracking         │
│  - Raw samples       - Aggregations              │
└──────────────────────────────────────────────────┘
                         │
                         ▼
Phase 5: DECIDE                  Phase 6: DEPLOY
┌──────────────────┐             ┌──────────────────┐
│ KIO Decision     │────────────▶│ Auto Deployment  │
│ Engine           │             │ / Rollback       │
│                  │             │                  │
│ - NNP ≥ 0.70 → K │             │ - Promotion gate │
│ - 0.40-0.69 → I  │             │ - Gradual rollout│
│ - < 0.40 → O     │             │ - Monitor        │
└──────────────────┘             └──────────────────┘
         │                                │
         └────────────────┬───────────────┘
                          ▼
Phase 7: LEARN (Feedback Loop)
┌──────────────────────────────────────┐
│    Learning Engine                   │
│                                      │
│  - Pattern extraction                │
│  - Failure analysis                  │
│  - Success amplification             │
│  - Next hypothesis generation        │
└──────────────────────────────────────┘
         │
         └──────▶ Back to Phase 1 (Continuous Loop)
```

---

## Component Specifications

### 1. Hypothesis Generator

**Purpose:** Generate testable hypotheses from requirements, failures, or historical data

**Inputs:**
- User requirements (natural language)
- Failure reports (from monitoring)
- Historical experiment results
- Domain knowledge base

**Outputs:**
- Structured hypothesis objects with:
  - Statement: "If X, then Y"
  - Success criteria: Measurable signals
  - Baseline metrics: Current state
  - Confidence level: Default 0.95
  - Minimum samples: Default 30

**Integration Points:**
- ATLAS Reasoning Engine (LLM-guided generation)
- Hypothesis Registry (persistence)
- TAA Agent (historical analysis)

**Example:**
```python
hypothesis = HypothesisGenerator.generate(
    requirement="Improve agent response time",
    context={"current_p95": 8.5, "target_p95": 5.0}
)
# Output:
# {
#   "statement": "If we implement response caching, then P95 latency will decrease by ≥30%",
#   "success_criteria": {"p95_latency": {"target": "≤5.0s", "improvement": "≥30%"}},
#   "baseline": {"p95_latency": 8.5},
#   "min_samples": 100,
#   "confidence_level": 0.95
# }
```

---

### 2. Experiment Planner

**Purpose:** Decompose hypothesis into executable experiments with resource estimation

**Based On:** Google Vizier architecture + AWS SageMaker experiment design

**Capabilities:**
- Task decomposition (KASD framework)
- Resource estimation (compute, time, cost)
- Risk analysis (blast radius, rollback cost)
- Dependency resolution
- Parallel execution planning

**Outputs:**
- Experiment execution plan
- Resource requirements
- Risk score (P0/P1/P2)
- Estimated completion time

---

### 3. Hypothesis Registry

**Purpose:** Central source of truth for all experiments (past, present, future)

**Storage:** BigQuery (following ADSM pattern)

**Schema:**
```sql
CREATE TABLE hypothesis_registry (
  hypothesis_id STRING PRIMARY KEY,
  version INT,
  created_at TIMESTAMP,
  created_by STRING,
  statement STRING,
  success_criteria JSON,
  baseline_metrics JSON,
  min_samples INT,
  confidence_level FLOAT64,
  status STRING,  -- pending, active, completed, failed, archived
  parent_hypothesis_id STRING,  -- for lineage
  metadata JSON
);

CREATE TABLE hypothesis_lineage (
  hypothesis_id STRING,
  parent_id STRING,
  relationship STRING,  -- inspired_by, iteration_of, contradicts
  created_at TIMESTAMP
);
```

**Operations:**
- Create (with version control)
- Read (by ID, status, date range)
- Update (status transitions)
- Archive (soft delete)
- Query lineage (graph traversal)

---

### 4. Experiment Executor

**Purpose:** Run experiments with variant A/B testing, ensuring n ≥ 30 samples

**Based On:** AWS SageMaker multi-model hosting + Firebase A/B testing

**Execution Modes:**
1. **Parallel Variants** - Run A and B simultaneously
2. **Sequential Variants** - Run A, then B (for destructive tests)
3. **Shadow Mode** - Run B without affecting production (metrics only)

**Integration:**
- Real Execution Engine (existing 47K line engine)
- Orchestrator (event-driven coordination)
- Monitoring (OpenTelemetry instrumentation)

**Guardrails:**
- Circuit breaker (auto-stop on P0 failures)
- Sample size enforcement (block promotion if n < 30)
- Timeout management
- Resource limits

**Example:**
```python
executor = ExperimentExecutor(hypothesis_id="hyp_001")
results = executor.run(
    variant_a=baseline_agent,
    variant_b=improved_agent,
    sample_size=100,
    mode="parallel",
    timeout=300
)
# Automatically stores to Metrics Store
```

---

### 5. Statistical Validator

**Purpose:** Rigorous statistical analysis to determine if hypothesis is supported

**Integration:** Combines existing components:
- Statistical Evaluator (ADSM Phase V)
- TAA Statistical Agent

**Tests Performed:**
1. **Normality Test** (Shapiro-Wilk)
2. **Primary Metric Test**
   - Parametric: T-test (if normal)
   - Non-parametric: Mann-Whitney U (if not normal)
3. **Confidence Intervals** (Bootstrap, 10K resamples)
4. **Effect Size** (Cohen's d)
5. **Guardrail Validation** (threshold checks)

**Minimum Requirements:**
- n ≥ 30 samples per variant
- p < 0.05 for significance
- Guardrails must pass (no regressions)

**Output:**
```python
{
  "hypothesis_id": "hyp_001",
  "is_significant": True,
  "p_value": 0.003,
  "effect_size": 0.87,
  "confidence_interval": [0.45, 1.32],
  "guardrails_passed": True,
  "recommendation": "PROMOTE",
  "analysis_timestamp": "2025-11-15T10:30:00Z"
}
```

---

### 6. Metrics Store

**Purpose:** Time-series storage for experiment metrics and baseline tracking

**Storage:** BigQuery (ADSM pattern)

**Schema:**
```sql
CREATE TABLE experiment_metrics (
  metric_id STRING PRIMARY KEY,
  hypothesis_id STRING,
  variant STRING,  -- 'A' or 'B'
  sample_index INT,
  metric_name STRING,
  metric_value FLOAT64,
  timestamp TIMESTAMP,
  metadata JSON
);

CREATE TABLE baseline_metrics (
  baseline_id STRING PRIMARY KEY,
  component_name STRING,
  metric_name STRING,
  value FLOAT64,
  percentile STRING,  -- p50, p95, p99
  sample_size INT,
  calculated_at TIMESTAMP,
  valid_until TIMESTAMP
);
```

**Capabilities:**
- Time-series aggregation
- Baseline drift detection
- Outlier flagging (MAD > 3.5)
- Trend analysis

---

### 7. KIO Decision Engine

**Purpose:** Automated decision-making based on NNP (Net-Net-Percentage) scoring

**Decision Logic:**
```python
def make_decision(
    hypothesis_id: str,
    statistical_result: StatisticalResult,
    cost_benefit: CostBenefit
) -> Decision:
    """
    NNP = (value / cost) × reliability × statistical_confidence

    Thresholds:
    - NNP ≥ 0.70: KEEP (deploy to production)
    - NNP 0.40-0.69: INTEGRATE (run additional tests, adapt)
    - NNP < 0.40: OMIT (archive, do not deploy)
    """

    nnp = calculate_nnp(
        value=statistical_result.effect_size,
        cost=cost_benefit.total_cost,
        reliability=statistical_result.guardrails_passed,
        confidence=1 - statistical_result.p_value
    )

    if nnp >= 0.70:
        return Decision(action="KEEP", deployment_type="full_rollout")
    elif nnp >= 0.40:
        return Decision(action="INTEGRATE", deployment_type="gradual_rollout_20pct")
    else:
        return Decision(action="OMIT", deployment_type="rollback")
```

**Integration:**
- Promotion Gate (ADSM pattern)
- Deployment Agent (existing)
- Rollback mechanism (CI Gates)

---

### 8. Auto Deployment / Rollback

**Purpose:** Automated deployment with gradual rollout and automatic rollback on regression

**Based On:** AWS SageMaker deployment patterns + Kubernetes blue-green

**Deployment Strategies:**
1. **Full Rollout** (KEEP decision)
   - 5% → 20% → 50% → 100% over 24 hours
   - Monitor metrics at each stage
   - Auto-rollback if guardrails fail

2. **Gradual Rollout** (INTEGRATE decision)
   - 5% → 20% → hold for 7 days
   - Collect additional data
   - Re-evaluate after period

3. **Rollback** (OMIT decision or guardrail failure)
   - Immediate revert to baseline
   - Preserve metrics for analysis
   - Generate failure report

**Guardrails:**
- Error rate ≤ 5%
- P95 latency ≤ baseline × 1.2
- Success rate ≥ 95%

**Integration:**
- Deployment Agent (existing)
- Monitoring (OpenTelemetry)
- Alerting (on guardrail violations)

---

### 9. Learning Engine

**Purpose:** Extract patterns from experiments to generate better hypotheses

**Capabilities:**
1. **Success Pattern Extraction**
   - Identify common attributes of successful experiments
   - Build success predictor model

2. **Failure Analysis**
   - Root cause analysis (automated)
   - Failure mode categorization
   - Prevention recommendations

3. **Hypothesis Generation**
   - Use TAA Agent for trend analysis
   - LLM-assisted hypothesis formulation
   - Historical similarity matching

4. **Knowledge Base Updates**
   - Update domain knowledge
   - Refine success criteria
   - Adjust cost estimates

**Feedback Loop:**
```
Completed Experiment
  ↓
Pattern Extraction (ML-based)
  ↓
Update Knowledge Base
  ↓
Generate New Hypotheses
  ↓
Submit to Hypothesis Registry
  ↓
(Cycle continues)
```

---

## Regression Prevention System

### Multi-Layer Guardrails

**Layer 1: Pre-Execution Validation**
- Schema validation (input/output contracts)
- Dependency checks
- Resource availability

**Layer 2: During-Execution Monitoring**
- Real-time metric tracking
- Anomaly detection (MAD > 3.5)
- Circuit breaker (auto-stop on P0)

**Layer 3: Statistical Validation**
- Baseline comparison (t-test)
- Guardrail thresholds
- Minimum sample size (n ≥ 30)

**Layer 4: Deployment Gates**
- Gradual rollout with checkpoints
- Continuous monitoring
- Auto-rollback on violation

**Layer 5: Post-Deployment Verification**
- 24-hour monitoring window
- Weekly regression tests
- Baseline drift detection

### Baseline Management

**Baseline Calculation:**
```python
def calculate_baseline(
    component_name: str,
    metric_name: str,
    lookback_days: int = 30
) -> Baseline:
    """
    Calculate baseline from historical data
    - Minimum 30 days of data
    - Exclude outliers (MAD > 3.5)
    - Calculate p50, p95, p99
    - Set validity period (30 days)
    """
    samples = fetch_historical_metrics(component_name, metric_name, lookback_days)
    cleaned_samples = remove_outliers(samples, mad_threshold=3.5)

    return Baseline(
        component_name=component_name,
        metric_name=metric_name,
        p50=np.percentile(cleaned_samples, 50),
        p95=np.percentile(cleaned_samples, 95),
        p99=np.percentile(cleaned_samples, 99),
        sample_size=len(cleaned_samples),
        valid_until=now() + timedelta(days=30)
    )
```

**Baseline Updates:**
- Automatic recalculation every 30 days
- Triggered update on significant drift (>20%)
- Manual override capability (with approval)

---

## Integration with Existing AiCan Components

### Component Mapping

| Framework Component | Existing AiCan Component | Integration Method |
|---------------------|-------------------------|--------------------|
| Hypothesis Generator | ATLAS Reasoning Engine | Use LLM-guided mode |
| Experiment Executor | Real Execution Engine | Wrap with variant logic |
| Statistical Validator | Statistical Evaluator + TAA Agent | Direct integration |
| Metrics Store | BigQuery Artifact Store | Extend schema |
| KIO Decision Engine | NEW | Implement from scratch |
| Auto Deployment | Deployment Agent | Add gradual rollout |
| Hypothesis Registry | NEW (BigQuery) | Create new tables |
| Learning Engine | TAA Agent + NEW | Hybrid approach |

### Data Flow

```
User Requirement
  ↓
ATLAS Engine (generate hypothesis)
  ↓
Hypothesis Registry (BigQuery)
  ↓
Experiment Planner (KASD decomposition)
  ↓
Real Execution Engine (run variants)
  ↓
Metrics Store (BigQuery)
  ↓
Statistical Evaluator + TAA Agent (validate)
  ↓
KIO Decision Engine (decide)
  ↓
Deployment Agent (deploy with rollout)
  ↓
Monitoring (OpenTelemetry)
  ↓
TAA Agent (analyze patterns)
  ↓
Learning Engine (generate next hypothesis)
  ↓
(Loop back to Hypothesis Registry)
```

---

## Performance Targets (F²S²)

### Fast
- Hypothesis generation: ≤ 2s
- Experiment planning: ≤ 5s
- Single experiment run: ≤ 300s
- Statistical validation: ≤ 10s
- KIO decision: ≤ 1s
- Full pipeline (100 samples): ≤ 600s

### Safe
- Zero secrets in code or logs
- All inputs validated (input_validation.py)
- Sandboxed execution (Real Execution Engine)
- Automatic rollback on guardrail failure
- Audit trail for all decisions

### Simple
- Single Responsibility per component
- Clear interfaces (dataclasses)
- Minimal coupling
- Dependency injection

### Scalable
- Stateless components
- Horizontal scaling (BigQuery, execution workers)
- Parallel experiment execution
- Event-driven architecture

---

## Testing Strategy

### Unit Tests
- Each component has ≥ 80% coverage
- Test with real data (not mocks)
- Functional tests (not just imports)

### Integration Tests
- End-to-end pipeline tests
- Multi-component interactions
- Error propagation

### Performance Tests
- Latency benchmarks (P95 ≤ 5s)
- Load testing (100 concurrent experiments)
- Resource utilization

### Regression Tests
- Baseline comparison after each deployment
- Weekly full regression suite
- Automated guardrail validation

### Adversarial Tests
- Invalid hypothesis injection
- Guardrail violation scenarios
- Resource exhaustion
- Statistical edge cases (n < 30, high variance)

---

## Anti-Hallucination Protocol

### Before ANY Success Claim:

1. **Run Actual Execution Tests** (not just imports)
   ```python
   # ❌ WRONG
   import aican.scientific_method
   print("✅ Framework works")

   # ✅ CORRECT
   from aican.scientific_method import ScientificMethodPipeline
   pipeline = ScientificMethodPipeline()
   hypothesis = pipeline.generate_hypothesis("test requirement")
   result = pipeline.run_experiment(hypothesis)
   assert result.status == "completed"
   assert result.statistical_result.is_significant
   print(f"✅ Framework executed successfully: {result}")
   ```

2. **Test with Real Data** (not mock data)
   ```python
   # Use production-like scenarios
   # Test error cases, not just success paths
   # Verify outputs are correct, not just present
   ```

3. **Verify with System Commands** (not status files)
   ```bash
   # Check actual process status
   ps aux | grep scientific_method

   # Verify database records
   bq query "SELECT COUNT(*) FROM hypothesis_registry WHERE created_at > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 HOUR)"
   ```

4. **Count Only Functional Tests** (not trivial checks)
   - Test that hypothesis generation produces valid hypotheses
   - Test that experiments actually execute
   - Test that statistical validation produces correct results
   - Test that KIO decisions trigger correct actions

5. **Report Exact Numbers** (not approximations)
   ```python
   # ❌ WRONG: "mostly working", "nearly 100%"
   # ✅ CORRECT: "42/50 tests passing (84.0%)"
   ```

6. **Document Failures** (never hide issues)
   - Log all failures with stack traces
   - Create GitHub issues for failed tests
   - Never claim "100% operational" unless truly 50/50

---

## Implementation Phases

### Phase 1: Foundation (Week 1)
- [ ] Create Hypothesis Registry (BigQuery schema)
- [ ] Implement Hypothesis dataclass
- [ ] Build basic Hypothesis Generator (template-based)
- [ ] Unit tests (≥ 80% coverage)

### Phase 2: Execution (Week 2)
- [ ] Implement Experiment Executor (wrapper around Real Execution Engine)
- [ ] Add variant A/B logic
- [ ] Implement Metrics Store (BigQuery schema)
- [ ] Integration tests (end-to-end single experiment)

### Phase 3: Validation (Week 3)
- [ ] Integrate Statistical Evaluator
- [ ] Integrate TAA Agent
- [ ] Implement combined validation logic
- [ ] Adversarial tests (edge cases)

### Phase 4: Decision & Deployment (Week 4)
- [ ] Implement KIO Decision Engine
- [ ] Add gradual rollout to Deployment Agent
- [ ] Implement auto-rollback logic
- [ ] Performance tests (P95 ≤ 5s)

### Phase 5: Learning Loop (Week 5)
- [ ] Implement Learning Engine
- [ ] Add pattern extraction (ML-based)
- [ ] Connect feedback loop to Hypothesis Generator
- [ ] Regression tests (baseline comparison)

### Phase 6: Hardening (Week 6)
- [ ] Full regression prevention system
- [ ] Comprehensive error handling
- [ ] Monitoring & alerting
- [ ] Documentation

---

## Success Metrics

### Quantitative
- Hypothesis generation time: ≤ 2s
- Experiment execution time (100 samples): ≤ 600s
- Statistical validation accuracy: 100% (no false positives)
- Regression rate: 0% (no production regressions)
- Test coverage: ≥ 80%

### Qualitative
- Developer experience: "Easy to use"
- Integration quality: "Seamless with existing components"
- Documentation: "Clear and comprehensive"

### Business
- Experiment throughput: 10x increase
- Time-to-deployment: 5x faster
- Regression incidents: 0
- Cost efficiency: 30% reduction (fewer failed deployments)

---

## Comparison with Industry Leaders

| Capability | Google Vizier | AWS SageMaker | Meta Ax | AiCan Framework |
|------------|---------------|---------------|---------|-----------------|
| Black-box optimization | ✅ | ✅ | ✅ | ✅ |
| Multi-metric optimization | ✅ | ✅ | ✅ | 🚧 Phase 2 |
| Automated hyperparameter tuning | ✅ | ✅ | ✅ | 🚧 Phase 3 |
| A/B testing | ⚠️ Limited | ✅ | ✅ | ✅ |
| Statistical validation | ✅ | ✅ | ✅ | ✅ |
| Gradual rollout | ❌ | ✅ | ❌ | ✅ |
| Auto-rollback | ❌ | ⚠️ Limited | ❌ | ✅ |
| Regression prevention | ⚠️ Limited | ⚠️ Limited | ⚠️ Limited | ✅ |
| Feedback loop | ⚠️ Limited | ❌ | ⚠️ Limited | ✅ |
| Cost-benefit analysis | ❌ | ❌ | ❌ | ✅ |

**AiCan Differentiators:**
1. **Integrated regression prevention** (multi-layer guardrails)
2. **Automated feedback loop** (learning engine)
3. **KIO decision framework** (business-aware decisions)
4. **Cost-benefit analysis** (not just statistical significance)
5. **Full production integration** (not just experimentation platform)

---

## Conclusion

This architecture delivers on the vision: **"AI-speed rapid experimentation with zero regression"**

Key innovations:
- **Unified pipeline** connecting all phases (generate → test → decide → deploy → learn)
- **Multi-layer regression prevention** ensuring safety
- **Automated decision-making** via KIO framework
- **Continuous learning** through feedback loops
- **Industry-validated patterns** from Google, AWS, Meta

The framework **integrates existing AiCan strengths** (Statistical Evaluator, TAA Agent, ATLAS Engine, Real Execution Engine) while **filling critical gaps** (Hypothesis Registry, KIO Engine, Learning Loop).

Result: **Exponential pace with zero regression** ✅
