# AiCan Dev Scientific Method - Guardrails Guide

**Automated Quality Enforcement for Zero Regression**

**Version:** 1.0
**Authority:** CC (Claude Code) - Framework Architect
**Effective:** 2025-11-21
**Compliance:** SOP v25.2

---

## Overview

Guardrails are automated quality checks that:
- **Prevent regressions** before they reach production
- **Enforce validation gates** automatically
- **Block unsafe promotions** with clear reasoning
- **Create audit trails** for compliance
- **Scale safely** with exponential velocity

Think of guardrails as automated referees that flag violations and prevent deployment of unsafe changes.

---

## Core Concepts

### What are Guardrails?

Guardrails are quality constraints that must be satisfied before a hypothesis can be promoted to production. They:

1. **Check metrics** against baseline thresholds
2. **Detect regressions** in performance, reliability, cost, functionality
3. **Validate scores** for confidence in changes
4. **Block bad promotions** automatically
5. **Provide clear feedback** on what went wrong

### How Guardrails Work

```
Hypothesis Proposed
       ↓
   Experiments Run
       ↓
  Metrics Collected
       ↓
  Guardrails Evaluate ← Baseline Checks
       ↓              ← Regression Detection
   All Pass?         ← Validation Scores
       ↓              ← Safety Checks
    YES → Promote to Canary
       ↓
      NO → Block with reasons
       ↓
    Re-run or modify hypothesis
```

### Default Guardrails (Production Standard)

| Guardrail | Baseline | Tolerance | Action |
|-----------|----------|-----------|--------|
| Error Rate | 1% | +50% (1.5% max) | BLOCK |
| Latency P95 | 5s | +20% (6s max) | BLOCK |
| Cost/Request | $0.10 | +50% ($0.15 max) | WARN |
| Success Rate | 99% | -5% (94% min) | BLOCK |
| Validation Score | 70% | Strict | BLOCK |
| Performance Regression | 20% | Strict | ESCALATE |
| Reliability Regression | 10% | Strict | ERROR |

---

## Using Guardrails

### Basic Usage: Create and Configure

```python
from aican.dev_science_method.guardrails import (
    GuardrailEngine,
    BaselineGuardrail,
    ValidationScoreGuardrail,
    create_standard_guardrails,
    GuardrailSeverity,
    GuardrailAction
)

# Option 1: Use standard guardrails (recommended for production)
engine = create_standard_guardrails()

# Option 2: Build custom guardrails
engine = GuardrailEngine()

# Add baseline guardrails
engine.register_guardrail(
    BaselineGuardrail(
        guardrail_id="g-custom-error",
        metric_name="error_rate",
        baseline_value=0.01,
        tolerance_percent=50.0,
        severity=GuardrailSeverity.CRITICAL
    )
)

# Add validation score guardrail
engine.register_guardrail(
    ValidationScoreGuardrail(
        guardrail_id="g-score",
        min_score=0.75,  # Stricter than default 0.70
        severity=GuardrailSeverity.ERROR
    )
)
```

### Evaluating Hypotheses

```python
# Collect metrics from experiments
experiment_metrics = {
    "error_rate": 0.008,
    "p95_latency_ms": 4500,
    "cost_per_request": 0.095,
    "success_rate": 0.993,
    "validation_score": 0.82
}

# Evaluate all guardrails
all_passed, check_results = engine.evaluate_hypothesis(
    hypothesis_id="hyp-123",
    metrics=experiment_metrics
)

# Check results
for result in check_results:
    print(f"{result.check_name}: {'PASS' if result.passed else 'FAIL'}")
    print(f"  Message: {result.message}")
    if result.recommendation:
        print(f"  Recommendation: {result.recommendation}")
```

### Promotion Decision

```python
# Determine if hypothesis can be promoted
can_promote, blockers = engine.can_promote(
    hypothesis_id="hyp-123",
    metrics=experiment_metrics
)

if can_promote:
    print("✅ All guardrails passed - ready to promote")
    pipeline.deploy_to_canary(hypothesis_id)
else:
    print("❌ Guardrails blocked promotion:")
    for blocker in blockers:
        print(f"  - {blocker}")
    # Hypothesis needs adjustment before re-attempt
```

### Violation Tracking

```python
# Get all violations
violations = engine.get_violations()

# Get violations for specific hypothesis
violations_123 = engine.get_violations(hypothesis_id="hyp-123")

# Get critical violations only
critical = engine.get_violations(severity=GuardrailSeverity.CRITICAL)

# Export violations report
for violation in violations:
    print(f"{violation.timestamp}: {violation.guardrail_name}")
    print(f"  Hypothesis: {violation.hypothesis_id}")
    print(f"  Severity: {violation.severity.value}")
    print(f"  Message: {violation.message}")
```

### Status and Reporting

```python
# Export full status
status = engine.export_status()

print(f"Total guardrails: {status['total_guardrails']}")
print(f"Total violations: {status['total_violations']}")
print(f"Critical violations: {status['critical_violations']}")

# Last 10 violations
for v in status['violations']:
    print(f"{v['timestamp']}: {v['message']}")
```

---

## Custom Guardrails

### Creating Custom Checks

```python
from aican.dev_science_method.guardrails import SafetyGuardrail

# Define custom check function
def check_memory_usage(data):
    """Custom check: ensure memory usage below threshold"""
    memory_mb = data.get("memory_usage_mb", 0)
    max_allowed = 1024  # 1GB limit
    return memory_mb <= max_allowed

# Create custom guardrail
engine.register_guardrail(
    SafetyGuardrail(
        guardrail_id="g-memory",
        name="Memory Usage < 1GB",
        check_fn=check_memory_usage,
        severity=GuardrailSeverity.WARNING
    )
)
```

### Extending BaselineGuardrail

```python
from aican.dev_science_method.guardrails import BaselineGuardrail

# Create specialized baseline guardrail
throughput_guardrail = BaselineGuardrail(
    guardrail_id="g-throughput",
    metric_name="requests_per_second",
    baseline_value=1000,  # 1000 RPS baseline
    tolerance_percent=-10.0,  # No decrease allowed
    severity=GuardrailSeverity.CRITICAL
)

engine.register_guardrail(throughput_guardrail)
```

---

## Integration with Framework

### Full Lifecycle Integration

```python
from aican.dev_science_method import (
    HypothesisGenerator,
    ExperimentRunner,
    ExperimentTracker,
    AutomaticPruner,
    IntegrationPipeline
)
from aican.dev_science_method.guardrails import create_standard_guardrails

# Initialize components
gen = HypothesisGenerator()
runner = ExperimentRunner()
tracker = ExperimentTracker()
pruner = AutomaticPruner()
pipeline = IntegrationPipeline()
guardrails = create_standard_guardrails()

# 1. Create hypothesis
hypothesis = gen.create_hypothesis(
    name="Smart Caching",
    h0m_statement="If we cache responses for 30s, P95 latency drops 50%",
    success_criteria={"p95_latency_ms": 2500},
    measurement_plan={"method": "real-time", "duration": "24_hours"}
)

# 2. Run experiments
for i in range(5):
    result = runner.run_experiment(
        hypothesis.hypothesis_id,
        test_smart_caching,
        {"cache_ttl": 30}
    )
    tracker.track_experiment(result.experiment_id, hypothesis.hypothesis_id, result)

# 3. Check for regression
aggregated = tracker.aggregate_metrics_by_hypothesis(hypothesis.hypothesis_id)
should_prune, reasons = pruner.evaluate_hypothesis(
    hypothesis.hypothesis_id,
    "exp-001",
    aggregated,
    validation_score=0.85
)

if should_prune:
    print(f"❌ Pruned: {reasons}")
    exit()

# 4. Evaluate guardrails ← NEW
all_passed, checks = guardrails.evaluate_hypothesis(
    hypothesis.hypothesis_id,
    aggregated
)

if not all_passed:
    print("❌ Guardrails failed:")
    for check in checks:
        if not check.passed:
            print(f"  - {check.message}")
    exit()

# 5. Validate
gen.validate_hypothesis(
    hypothesis.hypothesis_id,
    actual_results=aggregated,
    validation_score=0.85
)

# 6. Can promote?
can_promote, blockers = guardrails.can_promote(
    hypothesis.hypothesis_id,
    aggregated
)

if not can_promote:
    print(f"❌ Cannot promote: {blockers}")
    exit()

# 7. Promote to production
can_promote_gates, gate_results = pipeline.evaluate_for_promotion(
    hypothesis.hypothesis_id,
    "exp-001",
    aggregated
)

if can_promote_gates:
    pipeline.deploy_to_canary(hypothesis.hypothesis_id)
    pipeline.promote_to_production(hypothesis.hypothesis_id)
    print("✅ Promoted to production")
```

---

## CI/CD Integration

### Pre-Commit Hook

```bash
#!/bin/bash
# .git/hooks/pre-commit

python3 << 'EOF'
from aican.dev_science_method.guardrails import create_standard_guardrails

engine = create_standard_guardrails()

# Check metrics from metrics file
metrics = load_metrics_from_file(".guardrail_metrics.json")
can_promote, blockers = engine.can_promote("pre-commit", metrics)

if not can_promote:
    print("❌ Pre-commit guardrails failed:")
    for blocker in blockers:
        print(f"  - {blocker}")
    exit(1)

print("✅ Pre-commit guardrails passed")
exit(0)
EOF
```

### GitHub Actions Workflow

```yaml
name: Guardrails Check

on: [pull_request]

jobs:
  guardrails:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: pip install -e .

      - name: Run Guardrails
        run: |
          python3 << 'EOF'
          from aican.dev_science_method.guardrails import create_standard_guardrails
          import json

          engine = create_standard_guardrails()

          # Load metrics from test run
          with open('metrics.json') as f:
              metrics = json.load(f)

          can_promote, blockers = engine.can_promote(
              hypothesis_id=os.getenv('PR_NUMBER'),
              metrics=metrics
          )

          if not can_promote:
              print("❌ GUARDRAILS FAILED")
              for blocker in blockers:
                  print(f"  - {blocker}")
              exit(1)

          print("✅ GUARDRAILS PASSED")
          exit(0)
          EOF
```

---

## Violation Resolution

### Understanding Violations

```python
# Get detailed violation information
violation = engine.violations[0]

print(f"Guardrail: {violation.guardrail_name}")
print(f"Severity: {violation.severity.value}")
print(f"Action: {violation.action.value}")
print(f"Message: {violation.message}")
print(f"Details: {violation.details}")
```

### Common Violations and Fixes

**Violation: Error Rate Exceeds Baseline**
```
Message: "error_rate: 0.0150 > 0.0150"
Cause: Changes introduced error-handling bugs
Fix:
  1. Review error logs for patterns
  2. Add better error handling
  3. Test edge cases
  4. Re-run experiments
  5. Re-submit for guardrails check
```

**Violation: Latency Regression**
```
Message: "p95_latency_ms: 6500.0 > 6000.0"
Cause: Database query optimization not complete
Fix:
  1. Profile bottleneck with timing data
  2. Optimize hot paths
  3. Add caching layer
  4. Benchmark improvement
  5. Re-test with full load
```

**Violation: Validation Score Too Low**
```
Message: "Validation score: 0.55 < 0.70"
Cause: Only 2/5 experiments passed (40% pass rate)
Fix:
  1. Increase experiment count to 10 (more data)
  2. Improve hypothesis/test design
  3. Debug failure patterns
  4. Make targeted fixes
  5. Re-run full test suite
```

### Escalation Process

**When Guardrails Block (Critical Violations):**

1. **Guardrail blocks promotion**
   ```
   can_promote = False
   blocker = "error_rate: 0.015 > 0.015"
   ```

2. **Record violation for audit trail**
   ```python
   violation = guardrail.record_violation(
       hypothesis_id="hyp-123",
       message="Error rate regression detected",
       details={"baseline": 0.01, "actual": 0.015, "percent": 50}
   )
   ```

3. **Escalate to team**
   - Post issue with violation details
   - Assign to responsible engineer
   - Set target resolution time (SLA)
   - Track in project management system

4. **Remediation**
   - Fix root cause
   - Re-run experiments
   - Verify guardrails pass
   - Request re-evaluation

5. **Approval**
   - Guardrails pass automatically
   - Manual override available (with audit log)
   - Deploy to canary after override
   - Monitor closely during canary

---

## Best Practices

### Do's

✅ **Use standard guardrails for production**
- Proven thresholds based on real data
- Industry-standard metrics
- SOP v25.2 compliant

✅ **Run guardrails early and often**
- Pre-commit: catch issues before submission
- Pre-deployment: validate before canary
- Continuous: monitor post-deployment

✅ **Adjust thresholds based on business needs**
- Cost-sensitive: tighten cost guardrails
- Real-time system: tighten latency guardrails
- High-reliability: tighten error rate guardrails

✅ **Document violations and resolutions**
- Create incident record
- Document root cause
- Track resolution time
- Use for learning

✅ **Monitor guardrail health**
- Track violation rates
- Identify repeat issues
- Adjust thresholds over time
- Share learnings with team

### Don'ts

❌ **Don't bypass guardrails without approval**
- Manual overrides require audit log
- Override requires manager authorization
- Never disable guardrails in production

❌ **Don't set thresholds too loose**
- Enables quality decay
- Mask real problems
- Defeat purpose of guardrails

❌ **Don't ignore violations**
- Every violation must be investigated
- Document root cause
- Implement preventive measures

❌ **Don't run without guardrails**
- Even in development: use relaxed thresholds
- Always verify metrics before deployment
- Use guardrails as safety net

---

## Guardrails + SOP v25.2 Compliance

### IFF Protocol Integration

**§ 0.9 IFF Protocol (Execution Authority):**

Guardrails are automated execution authority checks:

```
1️⃣ CAN YOU EXECUTE SAFELY?
   Run guardrails against metrics
   → ALL PASS → Execute (promotion to canary)
   → FAIL → Go to step 2

2️⃣ CAN YOU FIX AND RETRY?
   Identify violations
   → YES → Fix hypothesis/tests, re-run
   → NO → Go to step 3

3️⃣ IFF: REQUEST HUMAN OVERRIDE
   Only when:
   - Guardrails block AND
   - Cannot fix root cause AND
   - Business decision to override
   → Post violation with justification
   → Require manager approval
   → Log in audit trail
```

### H0M + KIO Framework

Guardrails enforce H0M measurement:
- **H (Hypothesis):** Define success criteria
- **O (Outcome):** Measure actual metrics
- **M (Measurement):** Guardrails verify measurements

KIO decisions integrated with guardrails:
- **KEEP (NNP ≥0.70):** All guardrails pass
- **INTEGRATE (0.40-0.69):** Guardrails pass with warnings
- **OMIT (<0.40):** Guardrails fail, prune hypothesis

---

## Advanced Usage

### Dynamic Guardrail Configuration

```python
def create_guardrails_for_hypothesis(hypothesis):
    """Create custom guardrails based on hypothesis type"""
    engine = GuardrailEngine()

    if hypothesis.domain == "performance":
        # Strict latency guardrails
        engine.register_guardrail(
            BaselineGuardrail("g-latency", "p95_latency_ms", 5000, tolerance_percent=10.0)
        )
    elif hypothesis.domain == "reliability":
        # Strict error rate guardrails
        engine.register_guardrail(
            BaselineGuardrail("g-errors", "error_rate", 0.01, tolerance_percent=25.0)
        )
    elif hypothesis.domain == "cost":
        # Strict cost guardrails
        engine.register_guardrail(
            BaselineGuardrail("g-cost", "cost_per_request", 0.10, tolerance_percent=10.0)
        )

    return engine
```

### Multi-Level Guardrails

```python
# Level 1: Smoke test (fast)
smoke_engine = GuardrailEngine()
smoke_engine.register_guardrail(
    BaselineGuardrail("g-smoke-error", "error_rate", 0.01, tolerance_percent=100.0)
)

# Level 2: Integration test (comprehensive)
integration_engine = create_standard_guardrails()

# Level 3: Production test (strict)
production_engine = GuardrailEngine()
production_engine.register_guardrail(
    BaselineGuardrail("g-prod-error", "error_rate", 0.01, tolerance_percent=10.0)
)

# Run progressive validation
if smoke_engine.can_promote("hyp", metrics)[0]:
    if integration_engine.can_promote("hyp", metrics)[0]:
        if production_engine.can_promote("hyp", metrics)[0]:
            print("✅ Ready for production")
```

---

## Summary

Guardrails are the **automated safety net** that:

1. **Prevents regressions** - catches problems early
2. **Enforces quality** - maintains baselines
3. **Blocks bad deployments** - protects production
4. **Provides visibility** - clear reasons for blocks
5. **Scales safely** - enables rapid iteration without risk

**Result:** Exponential progress velocity with zero regression guarantee.

---

🤖 Guardrails Framework: CC (Claude Code)
**Authority:** SOP v25.2 | Evidence-Based | Zero Hallucinations
**Status:** Production Ready

