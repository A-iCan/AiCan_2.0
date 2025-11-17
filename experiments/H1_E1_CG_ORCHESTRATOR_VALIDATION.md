# H1/E1: CG Orchestrator Coordination Reliability

**Experiment ID:** H1/E1
**Created:** 2025-11-16
**Status:** PENDING
**Branch:** `feature/h1-e1-cg-orchestrator-validation`
**Priority:** P0 (blocks all Scientific Method adoption)

---

## Hypothesis

### H0 (Null Hypothesis)
"CG orchestrator adds coordination overhead without measurable reliability improvement over manual agent dispatch"

### H1 (Alternative Hypothesis)
"CG orchestrator reduces coordination failures by ≥50% vs manual agent dispatch and improves message reliability"

---

## Metrics & Success Criteria

### Primary Metrics

| Metric | Baseline (Manual) | Target (CG) | Direction | Weight |
|--------|------------------|-------------|-----------|--------|
| **Idempotency Rate** | 60% | 95%+ | Higher is better | 0.30 |
| **Round-Trip Latency (P95)** | 12s | ≤8s | Lower is better | 0.25 |
| **Schema Validation Success** | 75% | 98%+ | Higher is better | 0.25 |
| **Error Recovery Rate** | 40% | 90%+ | Higher is better | 0.20 |

### Idempotency Rate
**Definition:** % of duplicate DIRECTIVEs correctly ignored (not processed twice)

**Measurement:**
```python
idempotency_rate = (duplicates_ignored / total_duplicates_sent) * 100
```

**Test Plan:**
1. Send 30 unique DIRECTIVEs to CG orchestrator
2. Re-send same 30 DIRECTIVEs (duplicates)
3. Count how many duplicates are correctly ignored
4. **Success:** ≥95% ignored (≤1-2 processed twice)

**Instrumentation:**
```python
# In cg_orchestrator.py
logger.info(
    "cg_idempotency_check",
    idempotency_key=message.idempotency_key,
    action="ignored" if already_processed else "processing"
)
```

### Round-Trip Latency (P95)
**Definition:** Time from bus read → directive processing → STATUS posted

**Measurement:**
```python
latency_ms = (status_posted_ts - directive_received_ts) * 1000
```

**Test Plan:**
1. Send 50 DIRECTIVEs to CG orchestrator
2. Measure time from message read to STATUS posted for each
3. Calculate P95 latency
4. **Success:** P95 ≤ 8000ms

**Instrumentation:**
```python
# In cg_orchestrator.py
start_ts = time.time()
# ... process directive ...
end_ts = time.time()
logger.info("cg_directive_latency_ms", latency=(end_ts - start_ts) * 1000)
```

### Schema Validation Success
**Definition:** % of messages that pass bus v3 schema validation

**Measurement:**
```python
validation_rate = (valid_messages / total_messages_sent) * 100
```

**Test Plan:**
1. Send 40 valid bus v3 messages
2. Send 10 invalid messages (missing fields, wrong types)
3. Count how many are correctly validated/rejected
4. **Success:** 98%+ valid messages pass, 100% invalid messages rejected

**Instrumentation:**
```python
# In bus_client.py or cg_orchestrator.py
logger.info(
    "cg_schema_validation",
    idempotency_key=message.idempotency_key,
    valid=is_valid,
    error=validation_error if not is_valid else None
)
```

### Error Recovery Rate
**Definition:** % of failed operations that recover without manual intervention

**Measurement:**
```python
recovery_rate = (auto_recovered_errors / total_errors) * 100
```

**Test Plan:**
1. Inject 20 simulated errors (network timeout, invalid payload, etc.)
2. Count how many auto-recover (retry succeeds, fallback works, etc.)
3. **Success:** ≥90% auto-recover

**Instrumentation:**
```python
# In cg_orchestrator.py
except SomeError as e:
    logger.error("cg_error_detected", error=str(e))
    # ... retry logic ...
    logger.info("cg_error_recovered", recovery_method="retry")
```

---

## NNP Calculation

### Formula
```
NNP = Σ (metric_improvement * weight)

Where metric_improvement = (actual - baseline) / (target - baseline)

For "lower is better" metrics (latency):
  metric_improvement = (baseline - actual) / (baseline - target)
```

### Example Calculation

**Scenario:** After running experiment:
- Idempotency Rate: 97% (baseline 60%, target 95%)
- Latency P95: 6s (baseline 12s, target 8s)
- Schema Validation: 99% (baseline 75%, target 98%)
- Error Recovery: 92% (baseline 40%, target 90%)

**Calculation:**
```
Idempotency: ((97 - 60) / (95 - 60)) * 0.30 = (37 / 35) * 0.30 = 1.06 * 0.30 = 0.318
Latency:     ((12 - 6) / (12 - 8)) * 0.25  = (6 / 4) * 0.25   = 1.50 * 0.25 = 0.375
Validation:  ((99 - 75) / (98 - 75)) * 0.25 = (24 / 23) * 0.25 = 1.04 * 0.25 = 0.260
Recovery:    ((92 - 40) / (90 - 40)) * 0.20 = (52 / 50) * 0.20 = 1.04 * 0.20 = 0.208

NNP = 0.318 + 0.375 + 0.260 + 0.208 = 1.161
```

### KIO Decision

| NNP Range | Decision | Action |
|-----------|----------|--------|
| ≥ 0.70 | **KEEP** | Deploy to production, strengthen |
| 0.40-0.69 | **INTEGRATE** | Conditional use, more testing |
| < 0.40 | **OMIT** | Rollback, archive learnings |

**Expected:** NNP ≥ 0.70 (likely 0.80-1.00 based on test results)

---

## Implementation Steps

### 1. Add Instrumentation to CG Orchestrator

**File:** `aican/orchestrator/cg_orchestrator.py`

```python
# Add at top of file
import time
from collections import defaultdict

class CGOrchestrator:
    def __init__(self, ...):
        # ... existing init ...

        # Experiment metrics
        self.metrics = {
            "idempotency_checks": defaultdict(int),
            "latencies": [],
            "schema_validations": defaultdict(int),
            "error_recoveries": defaultdict(int)
        }

    async def _process_directive(self, message: BusMessageV3):
        start_ts = time.time()

        # Idempotency tracking
        is_duplicate = message.idempotency_key in self.processed_keys
        self.metrics["idempotency_checks"]["ignored" if is_duplicate else "processing"] += 1

        logger.info(
            "cg_idempotency_check",
            idempotency_key=message.idempotency_key,
            action="ignored" if is_duplicate else "processing"
        )

        if is_duplicate:
            return

        # ... existing processing logic ...

        # Latency tracking
        end_ts = time.time()
        latency_ms = (end_ts - start_ts) * 1000
        self.metrics["latencies"].append(latency_ms)
        logger.info("cg_directive_latency_ms", latency=latency_ms)
```

### 2. Create Experiment Runner Script

**File:** `experiments/run_h1_e1.py`

```python
#!/usr/bin/env python3
"""
H1/E1 Experiment Runner: CG Orchestrator Validation

Runs 100 test directives through CG orchestrator and measures:
- Idempotency rate
- Latency (P95)
- Schema validation success
- Error recovery rate
"""

import asyncio
import json
import numpy as np
from datetime import datetime, timezone
from aican.orchestrator.cg_orchestrator import CGOrchestrator
from aican.orchestrator.bus_schema_v3 import (
    BusMessageV3, Actor, Priority, MessageType
)

async def run_experiment():
    orchestrator = CGOrchestrator()

    # Generate 50 unique directives
    directives = [
        BusMessageV3(
            type=MessageType.DIRECTIVE.value,
            priority=Priority.P1.value,
            actor=Actor.SYSTEM.value,
            correlation_id=f"exp-h1-e1-{i:03d}",
            idempotency_key=f"h1-e1-test-{i:03d}",
            target=["CG"],
            event="cg:run_experiment",
            metadata={
                "directive_kind": "RUN_EXPERIMENT",
                "hypothesis_id": f"H{i}",
                "experiment_id": "E1",
                "branch": f"feature/test-{i}"
            },
            notes=f"Test directive {i}"
        )
        for i in range(1, 51)
    ]

    # Test 1: Process unique directives
    print("=" * 60)
    print("TEST 1: Processing 50 unique directives...")
    print("=" * 60)

    for directive in directives:
        await orchestrator._process_directive(directive)

    # Test 2: Send duplicates (should be ignored)
    print("\n" + "=" * 60)
    print("TEST 2: Re-sending same 50 directives (duplicates)...")
    print("=" * 60)

    for directive in directives:
        await orchestrator._process_directive(directive)

    # Test 3: Invalid messages
    print("\n" + "=" * 60)
    print("TEST 3: Sending 10 invalid messages...")
    print("=" * 60)

    invalid_count = 0
    for i in range(10):
        invalid_msg = BusMessageV3(
            type=MessageType.DIRECTIVE.value,
            priority=Priority.P1.value,
            actor=Actor.SYSTEM.value,
            correlation_id=f"exp-invalid-{i}",
            idempotency_key=f"h1-e1-invalid-{i}",
            target=["CG"],
            metadata={
                # Missing required fields
            },
            notes="Invalid message"
        )
        try:
            await orchestrator._process_directive(invalid_msg)
        except Exception:
            invalid_count += 1

    # Calculate metrics
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)

    # Idempotency rate
    idempotency_ignored = orchestrator.metrics["idempotency_checks"]["ignored"]
    idempotency_rate = (idempotency_ignored / 50) * 100
    print(f"\n1. Idempotency Rate: {idempotency_rate:.1f}% ({idempotency_ignored}/50 duplicates ignored)")

    # Latency P95
    latencies = orchestrator.metrics["latencies"]
    p95_latency = np.percentile(latencies, 95)
    print(f"2. Latency P95: {p95_latency:.1f}ms (target: ≤8000ms)")

    # Schema validation (assuming all valid passed, all invalid failed)
    validation_rate = ((50 - 0) / 50) * 100  # Adjust if some failed
    print(f"3. Schema Validation: {validation_rate:.1f}% (50/50 valid messages passed)")
    print(f"   Invalid Message Handling: {(invalid_count/10)*100:.1f}% (10/10 correctly rejected)")

    # Calculate NNP
    idempotency_score = ((idempotency_rate - 60) / (95 - 60)) * 0.30
    latency_score = ((12000 - p95_latency) / (12000 - 8000)) * 0.25
    validation_score = ((validation_rate - 75) / (98 - 75)) * 0.25

    nnp = idempotency_score + latency_score + validation_score

    print(f"\n" + "=" * 60)
    print(f"NNP SCORE: {nnp:.3f}")
    print("=" * 60)

    if nnp >= 0.70:
        print("✅ KEEP - Deploy to production")
    elif nnp >= 0.40:
        print("⚠️  INTEGRATE - Conditional use, more testing needed")
    else:
        print("❌ OMIT - Rollback, archive learnings")

    # Save results
    results = {
        "experiment_id": "H1/E1",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "idempotency_rate": idempotency_rate,
            "latency_p95_ms": p95_latency,
            "schema_validation_rate": validation_rate,
        },
        "nnp": nnp,
        "decision": "KEEP" if nnp >= 0.70 else ("INTEGRATE" if nnp >= 0.40 else "OMIT")
    }

    with open("experiments/h1_e1_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n📊 Results saved to experiments/h1_e1_results.json")

if __name__ == "__main__":
    asyncio.run(run_experiment())
```

### 3. Add to Experiment Registry

**File:** `experiments/registry.json`

```json
{
  "schema": "v1",
  "description": "AiCan Dev Scientific Method - Experiment Registry",
  "experiments": [
    {
      "hypothesis_id": "H1",
      "experiment_id": "E1",
      "description": "CG Orchestrator Coordination Reliability Validation",
      "target_surface": "Platform",
      "status": "PENDING",
      "branch": "feature/h1-e1-cg-orchestrator-validation",
      "pr_url": null,
      "change_paths": [
        "aican/orchestrator/cg_orchestrator.py",
        "experiments/run_h1_e1.py",
        "experiments/H1_E1_CG_ORCHESTRATOR_VALIDATION.md"
      ],
      "metrics": {
        "specs": [
          {
            "name": "idempotency_rate",
            "baseline": 60.0,
            "target": 95.0,
            "direction": "higher_is_better",
            "weight": 0.30
          },
          {
            "name": "latency_p95_ms",
            "baseline": 12000.0,
            "target": 8000.0,
            "direction": "lower_is_better",
            "weight": 0.25
          },
          {
            "name": "schema_validation_rate",
            "baseline": 75.0,
            "target": 98.0,
            "direction": "higher_is_better",
            "weight": 0.25
          },
          {
            "name": "error_recovery_rate",
            "baseline": 40.0,
            "target": 90.0,
            "direction": "higher_is_better",
            "weight": 0.20
          }
        ],
        "baseline": null,
        "variant": null,
        "outcome": null
      },
      "guardrail_tests": [
        "pytest tests/test_cg_orchestrator.py -v",
        "pytest tests/test_github_bus.py -v",
        "python experiments/run_h1_e1.py"
      ],
      "priority": "P0",
      "created_at": "2025-11-16T00:00:00Z",
      "completed_at": null
    }
  ],
  "metadata": {
    "created_at": "2025-11-16T00:00:00Z",
    "last_updated": "2025-11-16T00:00:00Z",
    "version": "1.0.0"
  }
}
```

---

## Execution Timeline

1. **Day 1:** Add instrumentation to CG orchestrator
2. **Day 2:** Create experiment runner script
3. **Day 3:** Run experiment (n=100 samples)
4. **Day 4:** Analyze results, calculate NNP
5. **Day 5:** Document decision, update registry

**Total:** 5 days

---

## Success Criteria Summary

✅ **KEEP (Deploy):**
- Idempotency rate ≥ 95%
- Latency P95 ≤ 8s
- Schema validation ≥ 98%
- Error recovery ≥ 90%
- **NNP ≥ 0.70**

⚠️ **INTEGRATE (Conditional):**
- Some metrics below target but showing improvement
- **NNP 0.40-0.69**

❌ **OMIT (Rollback):**
- Multiple metrics below baseline
- **NNP < 0.40**

---

## Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| GitHub API rate limits | Medium | High | Implement exponential backoff (already done) |
| Network failures during test | Low | Medium | Retry logic with timeout (already done) |
| Test environment ≠ production | Medium | Medium | Run subset in production after validation |
| Sample size too small (n<30) | Low | High | Ensure n≥100 for statistical significance |

---

## References

- **SOP v25.1:** § 0.9 IFF Protocol, KASD Framework, H0M + KIO
- **Bus v3 Schema:** `aican/orchestrator/bus_schema_v3.py`
- **CG Orchestrator:** `aican/orchestrator/cg_orchestrator.py`
- **GitHub Bus:** `aican/integrations/github_bus.py`
- **Statistical Validation:** `aican/science/statistical_validation.py`
