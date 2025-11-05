# AiDSM - AiCan Dev Scientific Method Framework

**Quick Start Guide**

## Installation Complete ✅

The AiDSM framework is now installed and ready to use:

```
/Users/nguythe/DevAge/aidsm/
├── slots/                          # 3 example hypotheses ready to test
├── automation/                     # 4 automation scripts (executable)
├── results/                        # Test results storage
├── AIDSM_FRAMEWORK.md              # Full documentation
└── README.md                       # This file
```

---

## Run Your First Test (30 seconds)

```bash
# Navigate to AiDSM directory
cd /Users/nguythe/DevAge/aidsm

# Run parallel hypothesis tests
./automation/parallel_executor.sh
```

**Expected Output:**
```
[PARALLEL_EXEC] Starting AiDSM Parallel Hypothesis Executor
[PARALLEL_EXEC] Executing 3 slots in parallel...
[SUCCESS] Slot slot_1 completed successfully
[SUCCESS] Slot slot_2 completed successfully
[SUCCESS] Slot slot_3 completed successfully
[SUCCESS] All slots completed (3/3 successful)
[PARALLEL_EXEC] Winner: Slot slot_1 (NNP: 0.7333)
[PASS] All gates passed - deployment approved

======================================
  AiDSM Parallel Execution Complete
======================================
{
  "run_id": "run_1730716800",
  "winner": {
    "slot_id": "slot_1",
    "nnp": 0.7333,
    "hypothesis": "Optimized caching strategy improves response time",
    "decision": "KEEP"
  },
  "deployment_decision": "approved"
}
======================================
```

---

## What Just Happened?

1. **Parallel Execution:** 3 hypotheses tested simultaneously with 30 samples each
2. **Statistical Validation:** Each hypothesis validated with p < 0.05 threshold
3. **NNP Ranking:** Hypotheses ranked by Net New Performance score
4. **Regression Gates:** Winner validated through 4 zero-regression gates
5. **Decision:** Winner approved for deployment (NNP = 0.7333 = KEEP)

---

## Framework Components

### 1. Hypothesis Slots (Python)
- `slot_1_hypothesis_a.py` - Caching optimization (NNP ~0.73 = KEEP)
- `slot_2_hypothesis_b.py` - Async processing (NNP ~0.40 = INTEGRATE)
- `slot_3_hypothesis_c.py` - Connection pooling (NNP ~0.07 = OMIT)

**Each slot implements:** `run_hypothesis_test(sample_id) -> dict`

### 2. Automation Scripts (Bash/Python)

| Script | Purpose | Usage |
|--------|---------|-------|
| `parallel_executor.sh` | Main orchestrator | `./automation/parallel_executor.sh` |
| `test_harness.py` | H0M methodology | `python3 automation/test_harness.py --slot-id X --hypothesis "..." --script Y --output Z` |
| `npp_scorer.py` | NNP calculation | `python3 automation/npp_scorer.py --baseline 0.25 --new 0.80` |
| `regression_gates.sh` | Zero-regression validation | `./automation/regression_gates.sh slot_1 /path/to/aidsm` |

### 3. Configuration
- `slots/slot_config.json` - Hypothesis configuration
- `results/outcome_locks.jsonl` - Regression detection locks

---

## Create Your Own Hypothesis

### Step 1: Create Hypothesis Script

```bash
cd /Users/nguythe/DevAge/aidsm/slots
cp slot_1_hypothesis_a.py slot_4_my_hypothesis.py
vim slot_4_my_hypothesis.py
```

**Template:**
```python
#!/usr/bin/env python3
"""
Hypothesis: [Your hypothesis description]
"""

def run_hypothesis_test(sample_id: int) -> dict:
    # YOUR TEST LOGIC HERE
    outcome = 0.75  # Your measured outcome (0.0 to 1.0)

    return {'outcome': outcome, 'sample_id': sample_id}
```

### Step 2: Add to Configuration

```bash
vim slots/slot_config.json
```

Add:
```json
{
  "id": "slot_4",
  "enabled": true,
  "hypothesis": "Your hypothesis description",
  "script": "slot_4_my_hypothesis.py",
  "priority": "high"
}
```

### Step 3: Run Tests

```bash
./automation/parallel_executor.sh
```

---

## Key Concepts

### H0M Methodology
- **Hypothesis:** State testable prediction
- **Outcome:** Collect n=30 samples with statistical validation (p < 0.05)
- **Measurement:** Calculate mean, std dev, NNP score

### NNP (Net New Performance)
```
NNP = (new_performance - baseline) / (1 - baseline)
```

**Example:**
- Baseline: 0.25 (25% success rate)
- New: 0.80 (80% success rate)
- NNP = (0.80 - 0.25) / (1 - 0.25) = 0.7333

### KIO Decision Logic
- **NNP ≥ 0.70:** KEEP (deploy immediately, strong improvement)
- **NNP ≥ 0.40:** INTEGRATE (deploy with monitoring, moderate improvement)
- **NNP < 0.40:** OMIT (reject, insufficient improvement)

### Regression Gates
1. **Pytest Suite:** All tests must pass
2. **Outcome Locks:** System invariants validated
3. **Golden Signals:** P95 latency ≤ 5s, error rate < 1%
4. **System Health:** Disk, memory, Python available

**Auto-Revert:** Changes automatically stashed if any gate fails

---

## Examples

### Example 1: Standalone NNP Scoring
```bash
python3 automation/npp_scorer.py --baseline 0.25 --new 0.80

# Output:
{
  "raw_score": 0.7333,
  "decision": "KEEP",
  "improvement_percent": 220.0,
  "recommendation": "Deploy immediately..."
}
```

### Example 2: Manual Test Harness
```bash
python3 automation/test_harness.py \
  --slot-id test_1 \
  --hypothesis "My hypothesis" \
  --script slots/slot_1_hypothesis_a.py \
  --output results/test_1_result.json \
  --samples 30
```

### Example 3: Regression Gates Only
```bash
./automation/regression_gates.sh slot_1 /Users/nguythe/DevAge/aidsm

# Output:
[PASS] pytest_suite
[PASS] outcome_locks
[SKIP] golden_signal_latency
[PASS] system_health
All gates passed - deployment approved
```

---

## Troubleshooting

### "Command not found: jq"
```bash
# macOS
brew install jq

# Ubuntu/Debian
sudo apt-get install jq
```

### "Permission denied"
```bash
chmod +x automation/*.sh
chmod +x slots/*.py
```

### "Module not found: aidsm"
```bash
# This is normal - outcome lock will skip
# If you have an aidsm module, ensure it's in PYTHONPATH
```

---

## Next Steps

1. **Read Full Documentation:** `/Users/nguythe/DevAge/aidsm/AIDSM_FRAMEWORK.md`
2. **Create Custom Hypotheses:** Add slots 4-5 to `slot_config.json`
3. **Integrate with Team Bus:** Post results to Issue #216
4. **Add Outcome Locks:** Edit `results/outcome_locks.jsonl`
5. **Collect Golden Signals:** Create latency/error metric files

---

## Results Location

- **Raw results:** `results/run_*_slot_*.json`
- **Rankings:** `results/run_*_rankings.json`
- **Final reports:** `results/run_*_final_report.json`
- **Regression gates:** `results/regression_gates_*.json`

**Retention:** Last 10 runs kept automatically

---

## Support

- **Full Documentation:** `AIDSM_FRAMEWORK.md`
- **Team Bus:** Issue #216
- **Author:** Claude Code Agent 1
- **Version:** AiDSM v1.0

---

## Quick Reference

```bash
# Run all tests
./automation/parallel_executor.sh

# Test single hypothesis
python3 automation/test_harness.py --slot-id X --hypothesis "..." --script Y --output Z

# Calculate NNP score
python3 automation/npp_scorer.py --baseline 0.25 --new 0.80

# Run regression gates
./automation/regression_gates.sh slot_1 /Users/nguythe/DevAge/aidsm

# View latest results
cat results/$(ls -t results/run_*_final_report.json | head -1) | jq '.'
```

---

**Status:** ✅ Production-ready infrastructure deployed
**Framework:** AiDSM v1.0
**Date:** 2025-11-04
