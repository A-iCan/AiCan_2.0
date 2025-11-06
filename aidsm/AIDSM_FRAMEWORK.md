# AiCan Dev Scientific Method (AiDSM) Framework

**Version:** 1.0
**Created:** 2025-11-04
**Author:** Claude Code Agent 1
**Status:** Production-ready infrastructure deployed

---

## Overview

The **AiCan Dev Scientific Method (AiDSM)** framework enables parallel hypothesis testing with zero-regression guarantees. It implements the H0M (Hypothesis-Outcome-Measurement) methodology with automated NNP (Net New Performance) scoring and KIO (Keep/Integrate/Omit) decision logic.

### Key Features

- **Parallel Execution:** Test 3-5 hypotheses simultaneously (n=30 samples each)
- **Statistical Validation:** Automated p-value calculation (p < 0.05)
- **NNP Scoring:** Quantitative ranking of competing hypotheses
- **Regression Gates:** Zero-regression deployment guardrails
- **Auto-Revert:** Automatic rollback on validation failures

---

## Architecture

```
/Users/nguythe/DevAge/aidsm/
├── slots/                          # Hypothesis test implementations
│   ├── slot_1_hypothesis_a.py      # Example: Caching optimization
│   ├── slot_2_hypothesis_b.py      # Example: Async processing
│   ├── slot_3_hypothesis_c.py      # Example: Connection pooling
│   └── slot_config.json            # Slot configuration
├── automation/                     # Framework automation scripts
│   ├── parallel_executor.sh        # Main orchestrator (spawns parallel tests)
│   ├── gate_1_dev_validation/      # Gate 1: Developer-centric checks
│   │   └── gate_1_dev_validation.sh
│   ├── gate_2_production_readiness/ # Gate 2: Production-readiness checks
│   │   └── gate_2_production_readiness.sh
│   ├── test_harness.py             # H0M methodology implementation
│   ├── npp_scorer.py               # NNP calculation and KIO logic
├── results/                        # Test results and audit trail
│   └── outcome_locks.jsonl         # Outcome locks for regression detection
└── AIDSM_FRAMEWORK.md              # This documentation
```

---

## Methodology

### 1. H0M (Hypothesis-Outcome-Measurement)

**Hypothesis:** State testable prediction
**Outcome:** Collect n=30 samples with statistical validation
**Measurement:** Calculate mean, std dev, p-value

**Statistical Criteria:**
- Sample size: n ≥ 30
- Significance level: α = 0.05 (p < 0.05)
- One-sample t-test: H0: μ = baseline, H1: μ > baseline

### 2. NNP (Net New Performance)

**Formula:**
```
NNP = (new_performance - baseline) / (1 - baseline)
```

**Interpretation:**
- NNP = 1.0: Perfect improvement (new = 1.0)
- NNP = 0.0: No improvement (new = baseline)
- NNP < 0.0: Regression (new < baseline)

**Example:**
- Baseline: 0.25
- New: 0.80
- NNP = (0.80 - 0.25) / (1 - 0.25) = 0.73

### 3. KIO (Keep/Integrate/Omit)

**Decision Thresholds:**
- **NNP ≥ 0.70:** KEEP (deploy immediately, strong improvement)
- **NNP ≥ 0.40:** INTEGRATE (deploy with monitoring, moderate improvement)
- **NNP < 0.40:** OMIT (reject, insufficient improvement)

---

## Usage

### Quick Start

```bash
# 1. Navigate to AiDSM directory
cd /Users/nguythe/DevAge/aidsm

# 2. Make scripts executable
chmod +x automation/*.sh

# 3. Configure hypotheses (edit slot_config.json)
vim slots/slot_config.json

# 4. Run parallel hypothesis tests
./automation/parallel_executor.sh
```

### Output

```json
{
  "run_id": "run_1730716800",
  "timestamp": "2025-11-04T12:00:00Z",
  "framework": "AiDSM_v1.0",
  "total_slots": 3,
  "rankings": [
    {
      "slot_id": "slot_1",
      "nnp": 0.7333,
      "hypothesis": "Optimized caching strategy improves response time",
      "decision": "KEEP"
    },
    {
      "slot_id": "slot_2",
      "nnp": 0.4000,
      "hypothesis": "Async processing reduces latency",
      "decision": "INTEGRATE"
    },
    {
      "slot_id": "slot_3",
      "nnp": 0.0667,
      "hypothesis": "Database connection pooling improves throughput",
      "decision": "OMIT"
    }
  ],
  "winner": {
    "slot_id": "slot_1",
    "nnp": 0.7333,
    "hypothesis": "Optimized caching strategy improves response time",
    "decision": "KEEP"
  },
  "deployment_decision": "approved",
  "methodology": {
    "hypothesis_count": 3,
    "samples_per_hypothesis": 30,
    "statistical_threshold": "p < 0.05",
    "nnp_threshold": 0.40
  }
}
```

---

## Creating Custom Hypothesis Slots

### 1. Create Hypothesis Script

File: `slots/slot_N_my_hypothesis.py`

```python
#!/usr/bin/env python3
"""
Hypothesis: [Your hypothesis description]
"""

import random
import time


def run_hypothesis_test(sample_id: int) -> dict:
    """Execute single test sample

    Args:
        sample_id: Unique identifier for this sample (1 to n)

    Returns:
        dict: {'outcome': float} where outcome is in [0.0, 1.0]
              1.0 = perfect performance, 0.0 = complete failure
    """
    # YOUR TEST LOGIC HERE
    # Example: Test your actual hypothesis with real data

    # Placeholder: Replace with your test
    outcome = 0.75  # Your measured outcome

    return {
        'outcome': outcome,
        'sample_id': sample_id,
        'metadata': {
            'hypothesis': 'Your hypothesis description',
            'test_type': 'your_test_type'
        }
    }


if __name__ == '__main__':
    # Standalone testing
    print("Testing hypothesis...")
    for i in range(1, 6):
        result = run_hypothesis_test(i)
        print(f"Sample {i}: {result['outcome']:.4f}")
```

### 2. Add to Configuration

Edit `slots/slot_config.json`:

```json
{
  "slots": [
    {
      "id": "slot_4",
      "enabled": true,
      "hypothesis": "Your hypothesis description",
      "script": "slot_4_my_hypothesis.py",
      "expected_nnp_range": [0.40, 1.0],
      "priority": "high"
    }
  ]
}
```

### 3. Run Tests

```bash
./automation/parallel_executor.sh
```

---

## Two-Gate System

The framework validates winner hypotheses through a two-gate system for robust, zero-regression deployments.

### Gate 1: Development Validation (TAA1co Compliant)

This gate focuses on developer-centric validation, ensuring code quality and correctness.

- **Pytest Suite:** Runs the full `pytest` suite. All tests must pass (100% pass rate). Skips if no `tests` directory is found.
- **Outcome Locks:** Validates predefined outcome locks from `results/outcome_locks.jsonl` to check for system invariants (e.g., no uncommitted changes).

### Gate 2: Production Readiness

This gate ensures the system is healthy and meets performance criteria before deployment.

- **Golden Signals:**
    - **P95 Latency:** Must be ≤ 5 seconds.
    - **Error Rate:** Must be < 1%.
    - Skips if no metrics are collected.
- **System Health:**
    - **Disk Space:** Must have > 1GB free.
    - **Memory:** Must have > 100MB available.
    - **Python:** Must be available in `PATH`.

**Auto-Revert:** If any gate fails, changes are automatically stashed with the tag `aidsm-revert-YYYYMMDD-HHMMSS`.

---

## Advanced Usage

### Standalone NNP Scoring

```bash
# Single score
python3 automation/npp_scorer.py --baseline 0.25 --new 0.80

# Batch scoring
python3 automation/npp_scorer.py --baseline 0.25 --batch results.json

# Team Bus format
python3 automation/npp_scorer.py --baseline 0.25 --new 0.80 --team-bus
```

### Custom Test Harness

```bash
python3 automation/test_harness.py \
  --slot-id custom_test \
  --hypothesis "My custom hypothesis" \
  --script slots/slot_custom.py \
  --output results/custom_result.json \
  --samples 50 \
  --baseline 0.30
```

### Manual Gate Execution

```bash
# Execute Gate 1 (Dev Validation)
./automation/gate_1_dev_validation/gate_1_dev_validation.sh slot_1

# Execute Gate 2 (Production Readiness)
./automation/gate_2_production_readiness/gate_2_production_readiness.sh slot_1
```

---

## Integration with Cursor IDE

### 1. Add to Cursor Tasks

File: `.cursor/tasks.json`

```json
{
  "tasks": [
    {
      "label": "AiDSM: Run Parallel Tests",
      "type": "shell",
      "command": "./aidsm/automation/parallel_executor.sh",
      "problemMatcher": []
    }
  ]
}
```

### 2. Keyboard Shortcut

File: `.cursor/keybindings.json`

```json
{
  "key": "cmd+shift+t",
  "command": "workbench.action.tasks.runTask",
  "args": "AiDSM: Run Parallel Tests"
}
```

### 3. Team Bus Posting

```bash
# Extract winner and post to Team Bus
REPORT=$(./automation/parallel_executor.sh | tail -1)
WINNER=$(jq -r '.winner.hypothesis' "$REPORT")
NNP=$(jq -r '.winner.nnp' "$REPORT")

gh issue comment 216 -R nguythe/DevAge --body "$(cat <<EOF
**AiDSM Test Complete**

Winner: $WINNER
NNP Score: $NNP
Decision: $(jq -r '.winner.decision' "$REPORT")

Full report: $REPORT
EOF
)"
```

---

## Troubleshooting

### Issue: Slots not running

**Check 1:** Verify slots are enabled in `slot_config.json`
```bash
jq '.slots[] | select(.enabled == true)' slots/slot_config.json
```

**Check 2:** Ensure scripts are executable
```bash
chmod +x automation/*.sh
chmod +x slots/*.py
```

### Issue: "Command not found: jq"

**Fix:** Install jq
```bash
# macOS
brew install jq

# Ubuntu/Debian
sudo apt-get install jq
```

### Issue: Pytest not found

**Fix:** Install pytest
```bash
pip3 install pytest
```

### Issue: Auto-revert failed

**Manual revert:**
```bash
# Find revert tag
git tag | grep aidsm-revert

# Restore stashed changes
git stash list
git stash pop stash@{0}
```

---

## Metrics and Monitoring

### Key Metrics Tracked

1. **NNP Score:** Net New Performance (-∞ to 1.0)
2. **P-Value:** Statistical significance (0.0 to 1.0)
3. **Mean Outcome:** Average performance across samples
4. **Std Dev:** Consistency of results
5. **Execution Time:** Test duration (seconds)

### Results Location

- **Raw results:** `/Users/nguythe/DevAge/aidsm/results/run_*_slot_*.json`
- **Rankings:** `/Users/nguythe/DevAge/aidsm/results/run_*_rankings.json`
- **Final report:** `/Users/nguythe/DevAge/aidsm/results/run_*_final_report.json`
- **Gate 1 results:** `/Users/nguythe/DevAge/aidsm/results/gate_1_*.json`
- **Gate 2 results:** `/Users/nguythe/DevAge/aidsm/results/gate_2_*.json`

### Cleanup

Old results are auto-cleaned (keeps last 10 runs). Manual cleanup:

```bash
cd /Users/nguythe/DevAge/aidsm/results
ls -t run_*_final_report.json | tail -n +11 | xargs rm
```

---

## Best Practices

### 1. Hypothesis Design

✅ **Good:** "Caching reduces API response time by 50%"
❌ **Bad:** "Make system faster"

✅ **Good:** Testable, measurable, specific
❌ **Bad:** Vague, subjective, unmeasurable

### 2. Sample Size

- **Minimum:** n = 30 (statistical validity)
- **Recommended:** n = 50-100 (higher confidence)
- **Maximum:** n = 1000 (diminishing returns)

### 3. Baseline Selection

- Use **current production performance** as baseline
- Measure baseline with same methodology as hypothesis
- Document baseline calculation method

### 4. Outcome Metrics

- **Range:** Always normalize to [0.0, 1.0]
- **1.0:** Perfect performance (100% success)
- **0.0:** Complete failure (0% success)
- **Example:** API success rate, test pass rate, user satisfaction score

### 5. Decision Thresholds

- **Default:** 0.40 (INTEGRATE), 0.70 (KEEP)
- **High risk:** 0.60 (INTEGRATE), 0.85 (KEEP)
- **Low risk:** 0.30 (INTEGRATE), 0.60 (KEEP)

---

## Changelog

### v1.1 (2025-11-06)

**Features:**
- ✅ **Two-Gate System:** Refactored regression gates into a two-gate system:
    - **Gate 1:** Development Validation (pytest, outcome locks)
    - **Gate 2:** Production Readiness (golden signals, system health)
- ✅ **TAA1co Compliant:** Gate 1 is compliant with TAA1co requirements.

### v1.0 (2025-11-04)

**Initial Release:**
- ✅ Parallel hypothesis executor (3-5 slots)
- ✅ H0M test harness (n=30, p<0.05)
- ✅ NNP scorer with KIO logic
- ✅ Single regression gate (4 checks)
- ✅ Auto-revert on failure
- ✅ Example hypotheses (3 slots)
- ✅ Configuration system
- ✅ Comprehensive documentation

---

## References

- **H0M Methodology:** Hypothesis-Outcome-Measurement scientific framework
- **NNP Formula:** `(new - baseline) / (1 - baseline)`
- **KIO Decision Logic:** Keep (≥0.70), Integrate (≥0.40), Omit (<0.40)
- **F²S² Principles:** Fast, Safe, Simple, Scalable
- **SOP v23.0:** Agent authority hierarchy

---

## Support

**Issues:** Report bugs to GitHub Issues
**Team Bus:** Post updates to Issue #216
**Author:** Claude Code Agent 1
**Framework:** AiDSM v1.0

---

## License

MIT License - Use freely in AiCan framework projects
