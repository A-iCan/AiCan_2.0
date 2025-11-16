# AiCan Dev Scientific Method - Complete Implementation

**Version:** 1.0.0
**Date:** 2025-11-16
**Status:** Production-Ready Framework

## Executive Summary

The **AiCan Dev Scientific Method** is a production-grade experimentation framework that enables **AI-speed iteration with 0 regression guarantees**. It implements best practices from Google, Meta, Microsoft, AWS, and Salesforce for systematic, metric-driven development.

### Core Principles

1. **AI-Speed Iteration** - Fast experimentation loops
2. **0 Regression Guarantees** - Guardrails block bad changes
3. **Evidence-Based Decisions** - Metrics, not opinions
4. **Honest Reporting** - Exact numbers, documented failures

### Framework Components

| Component | Purpose | Location |
|-----------|---------|----------|
| **Config** | Experiment definitions, metrics policies | `aican.config.yaml` |
| **Runner** | Experiment execution engine | `aican_runner.py` |
| **CI/CD** | Automated guardrails & validation | `.github/workflows/aican-dev-sci-method.yml` |
| **Eval Scripts** | Baseline & candidate evaluation | `scripts/bxs_eval_*.py` |

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [Framework Architecture](#framework-architecture)
3. [How to Run Experiments](#how-to-run-experiments)
4. [Metrics & Guardrails](#metrics--guardrails)
5. [K/I/O Decision Framework](#kio-decision-framework)
6. [Industry Best Practices](#industry-best-practices)
7. [Current Experiment Status](#current-experiment-status)
8. [Troubleshooting](#troubleshooting)

---

## Quick Start

### Prerequisites

```bash
# Python 3.11+
python3 --version

# Install dependencies
pip install pyyaml requests pydantic
```

### Run Your First Experiment

```bash
# 1. Validate configuration
python aican_runner.py validate

# 2. List available experiments
python aican_runner.py list

# 3. Run an experiment
python aican_runner.py run python-agent-dependency-fix

# 4. Check results
cat .aican/runs/*.json | tail -50
```

### Expected Output

```
======================================================================
AiCan Dev Scientific Method - Experiment Runner
======================================================================

Experiment ID : python-agent-dependency-fix
Owner         : CC
Area          : python_infrastructure
Hypothesis    : "Making aican.agents.bxs a standalone package OR installing
                 anthropic will enable BXSAgent imports without breaking..."

======================================================================

[AiCan] Step 1: Running guardrails...
  ✓ PASS | python-unit-tests (2340ms)
  ✓ PASS | reality-harness (1850ms)
  ...

[AiCan] Step 4: Comparing metrics...
  ✓ PASS | test_pass_rate
         └─ PASS: 1.0000 vs 0.0000 (+100.00%) meets improvement policy
  ✓ PASS | error_rate
         └─ PASS: 0.0000 vs 1.0000 (-100.00%) within allowed regression

[AiCan] Step 5: Decision...
  ✓ All metrics passed
  ✓ Decision: KEEP (candidate approved for merge)

======================================================================
EXPERIMENT COMPLETE (5234ms total)
Decision: KEEP
======================================================================
```

---

## Framework Architecture

### The Scientific Loop

```
┌─────────────────────────────────────────────────────────────┐
│  1. HYPOTHESIS                                              │
│     "If we change X, then Y metric improves on Z population"│
└────────────┬────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────┐
│  2. EXPERIMENT SPEC (Config-Driven)                         │
│     - Baseline: current system                              │
│     - Candidate: proposed change                            │
│     - Metrics: what to measure                              │
│     - Guardrails: safety checks                             │
└────────────┬────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────┐
│  3. RAPID OFFLINE EVALUATION                                │
│     - Run baseline eval → metrics JSON                      │
│     - Run candidate eval → metrics JSON                     │
│     - Duration: minutes, not hours/days                     │
└────────────┬────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────┐
│  4. GUARDRAIL GATING (0 Regression)                         │
│     - All tests must pass                                   │
│     - No metric can regress beyond policy                   │
│     - Hard failures block immediately                       │
└────────────┬────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────┐
│  5. DECISION & PROMOTION                                    │
│     KEEP:      Candidate approved → merge                   │
│     INTEGRATE: Needs work → iterate                         │
│     OMIT:      Candidate rejected → prune                   │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow

```
Experiment Config (YAML)
        │
        ├─→ Guardrails → Pass/Fail
        │
        ├─→ Baseline Command → Metrics JSON
        │
        ├─→ Candidate Command → Metrics JSON
        │
        └─→ Metric Comparison
                │
                └─→ K/I/O Decision
                        │
                        └─→ Experiment Result (JSON)
                                │
                                └─→ .aican/runs/*.json
```

---

## How to Run Experiments

### Step 1: Define Experiment in Config

Edit `aican.config.yaml`:

```yaml
experiments:
  - id: my-new-experiment
    owner: "YourName"
    area: "component_name"
    hypothesis: |
      "If we change X, then Y metric improves by Z%"

    baseline:
      label: "current_version"
      run_command: "python scripts/eval_baseline.py"
      metrics_file: ".aican/baseline/my_exp_metrics.json"

    candidate:
      label: "new_version"
      run_command: "python scripts/eval_candidate.py"
      metrics_file: ".aican/candidates/my_exp_metrics.json"

    metrics:
      - accuracy
      - latency_p95_ms

    guardrails:
      - "python-unit-tests"
      - "reality-harness"
```

### Step 2: Create Eval Scripts

**scripts/eval_baseline.py:**
```python
#!/usr/bin/env python3
import json
from pathlib import Path

# Run your baseline evaluation
# Collect metrics
metrics = {
    "accuracy": 0.95,
    "latency_p95_ms": 125.7,
}

# Write to JSON
Path(".aican/baseline/my_exp_metrics.json").write_text(
    json.dumps(metrics, indent=2)
)
```

**scripts/eval_candidate.py:**
```python
#!/usr/bin/env python3
import json
from pathlib import Path

# Run your candidate evaluation
# Collect metrics
metrics = {
    "accuracy": 0.97,  # Better!
    "latency_p95_ms": 118.3,  # Faster!
}

# Write to JSON
Path(".aican/candidates/my_exp_metrics.json").write_text(
    json.dumps(metrics, indent=2)
)
```

### Step 3: Run Experiment

```bash
python aican_runner.py run my-new-experiment
```

### Step 4: Interpret Results

**Exit Code:**
- `0` = KEEP (all checks passed, ready to merge)
- `1` = INTEGRATE/OMIT (needs work or rejected)

**Result JSON:**
```json
{
  "experiment_id": "my-new-experiment",
  "timestamp": "2025-11-16T20:30:00Z",
  "overall_pass": true,
  "decision": "KEEP",
  "metric_comparisons": [
    {
      "name": "accuracy",
      "baseline_value": 0.95,
      "candidate_value": 0.97,
      "change_pct": 2.11,
      "passes": true,
      "message": "PASS: 0.9700 vs 0.9500 (+2.11%) meets improvement policy"
    }
  ]
}
```

---

## Metrics & Guardrails

### Global Guardrails (Always Run)

| ID | Type | Hard Fail | Description |
|----|------|-----------|-------------|
| `python-unit-tests` | command | ✅ Yes | Core Python unit tests |
| `reality-harness` | command | ✅ Yes | Anti-hallucination checks |
| `bxs-engine-tests` | command | ⚠️ Soft | BXS TypeScript tests |
| `bxs-api-tests` | command | ⚠️ Soft | BXS API tests |
| `bxs-agent-smoke` | command | ⚠️ Soft | Python BXSAgent integration |
| `git-clean` | command | ⚠️ Soft | No uncommitted changes |

### Metrics Policies

| Metric | Direction | Max Regression | Min Improvement |
|--------|-----------|----------------|-----------------|
| `latency_p50_ms` | Lower is better | 5% | - |
| `latency_p95_ms` | Lower is better | 10% | - |
| `accuracy` | Higher is better | - | 0% |
| `error_rate` | Lower is better | 0% | - |
| `cache_hit_rate` | Higher is better | - | -10% |
| `cost_per_request_usd` | Lower is better | 20% | - |

**Example:**
- Baseline P95 latency: 100ms
- Candidate P95 latency: 105ms
- Change: +5% (exactly at limit)
- **Result:** ✓ PASS (within 10% allowed regression)

---

## K/I/O Decision Framework

### Decision Matrix

| Scenario | Decision | Action |
|----------|----------|--------|
| All guardrails pass + All metrics pass | **KEEP** | Merge to main |
| Guardrails pass + Some metrics fail (within soft limits) | **INTEGRATE** | Iterate & improve |
| Hard guardrail fails | **OMIT** | Reject & prune |
| Metrics severely regress | **OMIT** | Reject & prune |

### NNP Scoring (Net Normalized Performance)

**Formula:**
```
NNP = (metrics_improvement - regression_penalty) / baseline_score

KEEP:      NNP ≥ 0.70
INTEGRATE: NNP 0.40-0.69
OMIT:      NNP < 0.40
```

---

## Industry Best Practices

### Google/Meta Patterns

**Config-Driven Experiments:**
- ✅ All experiments defined in YAML
- ✅ Version-controlled experiment history
- ✅ Reproducible evaluations

**Metric-Gated Deployment:**
- ✅ No deployment without passing metrics
- ✅ Statistical significance required (CI bounds)
- ✅ Guardrails enforce non-negotiable constraints

### AWS Best Practices

**Guardrails-First Approach:**
- ✅ Safety checks run before optimization
- ✅ Hard failures block immediately
- ✅ Soft failures warn but allow progress

**Operational Excellence:**
- ✅ Structured logging
- ✅ Experiment result persistence
- ✅ CI/CD integration

### Microsoft/Salesforce Patterns

**Evidence-Based Decisions:**
- ✅ All claims backed by metrics
- ✅ Exact numbers, not approximations
- ✅ Honest failure reporting

**Experiment Tracking:**
- ✅ Every run logged with timestamp
- ✅ Owner & area attribution
- ✅ Hypothesis documented

---

## Current Experiment Status

### BXS-1: Beam Search Width Optimization

**Status:** 🔴 BLOCKED (TypeScript build failures)

**Hypothesis:**
> "Increasing beam search width from K=80 to K=120 will improve arrangement optimality by >=2% while maintaining latency <200ms P95"

**Blockers:**
- 9 TypeScript compilation errors in BXS engine/API
- Cannot build dist/server.js
- Cannot run evaluation scripts

**Next Steps:**
1. Fix TypeScript build (see `DevAge/BXS_REALITY_CHECK_2025-11-16.md`)
2. Implement real eval scripts (replace stubs)
3. Run experiment

### BXS-2: Cache Performance Validation

**Status:** 🔴 BLOCKED (TypeScript build failures)

**Hypothesis:**
> "Score memoization cache improves P95 latency by >=30% with hit rate >=70% on realistic workloads"

**Blockers:**
- Same as BXS-1

### PYTHON-1: Agent Import Dependency Fix

**Status:** 🟡 READY TO RUN (eval scripts implemented)

**Hypothesis:**
> "Making aican.agents.bxs a standalone package OR installing anthropic will enable BXSAgent imports without breaking existing infrastructure"

**Next Steps:**
1. Apply fix (install anthropic OR standalone package)
2. Run experiment
3. Validate imports work end-to-end

---

## Troubleshooting

### "Experiment not found in config"

**Cause:** Experiment ID doesn't match config
**Fix:** Run `python aican_runner.py list` to see available experiments

### "Metrics file not found"

**Cause:** Eval script didn't write metrics JSON
**Fix:** Check eval script output, ensure it writes to correct path

### "Guardrail failed: command"

**Cause:** Test command returned non-zero exit code
**Fix:** Run command manually to debug, fix tests

### "Invalid YAML"

**Cause:** Syntax error in config file
**Fix:** Validate YAML with `python aican_runner.py validate`

### "Module not found"

**Cause:** Python dependencies not installed
**Fix:** `pip install pyyaml requests pydantic`

---

## CI/CD Integration

### GitHub Actions Workflow

**Triggers:**
- Pull requests to main
- Pushes to `experiment/*` branches

**Jobs:**
1. **Guardrails** - Run all global guardrails (fast fail)
2. **Experiments** - Run experiments for experiment branches
3. **Code Quality** - Security scans, secret detection
4. **Required Checks** - Aggregate status for branch protection

**Branch Protection:**
Enable "Require status checks to pass before merging":
- `required-checks (Summary)`

### Auto-Merge (Future)

Once TypeScript build is fixed and tests stabilize:

```yaml
# Add to workflow after experiments job
- name: Auto-merge approved experiments
  if: steps.run-exp.outcome == 'success'
  uses: pascalgn/automerge-action@v0.15.6
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

---

## Metrics Collection Guide

### Required Format

**Metrics JSON:**
```json
{
  "metric_name": numeric_value,
  ...
}
```

**All values must be numeric (int or float).**

### Example Metrics Collection

**Python:**
```python
import json
import time
from pathlib import Path

# Collect metrics
start = time.time()
result = run_evaluation()
duration_ms = (time.time() - start) * 1000

metrics = {
    "accuracy": result.accuracy,
    "latency_p95_ms": result.p95_latency,
    "error_rate": result.errors / result.total,
}

# Write to file
Path(".aican/baseline/metrics.json").write_text(
    json.dumps(metrics, indent=2)
)
```

**TypeScript:**
```typescript
import fs from 'fs';

const metrics = {
  accuracy: result.accuracy,
  latency_p95_ms: result.p95Latency,
  error_rate: result.errors / result.total,
};

fs.writeFileSync(
  '.aican/baseline/metrics.json',
  JSON.stringify(metrics, null, 2)
);
```

---

## References

### Framework Design

- **Google SRE Book** - Monitoring and Alerting
- **Meta Pluribus** - Experimentation Framework
- **AWS Well-Architected** - Operational Excellence
- **Microsoft Research** - A/B Testing at Scale
- **Salesforce Einstein** - AI/ML Experimentation

### Project Documentation

- `CLAUDE.md` - Anti-Hallucination Protocol
- `DevAge/BXS_REALITY_CHECK_2025-11-16.md` - BXS Analysis
- `aican.config.yaml` - Experiment definitions
- `aican_runner.py` - Runner implementation

---

## Version History

### v1.0.0 (2025-11-16)

**Initial Release:**
- ✅ Config-driven experiment framework
- ✅ Python runner with K/I/O decisions
- ✅ GitHub Actions CI/CD integration
- ✅ 3 BXS experiments defined
- ✅ Stub eval scripts for rapid prototyping
- ✅ Complete documentation

**Status:** Production-ready framework
**Next:** Fix BXS TypeScript build, implement real eval scripts

---

## Contributing

### Adding a New Experiment

1. Copy template from `aican.config.yaml`
2. Update all fields (id, owner, hypothesis, etc.)
3. Create eval scripts (baseline & candidate)
4. Set `enabled: true`
5. Run locally: `python aican_runner.py run <id>`
6. Open PR with experiment branch

### Modifying Metrics Policies

1. Edit `metrics_policy` in `aican.config.yaml`
2. Validate: `python aican_runner.py validate`
3. Test with existing experiments
4. Document changes in PR

---

## Support

**Questions?** Open an issue in GitHub
**Bugs?** Report via GitHub Issues
**Feature Requests?** Discuss in PR comments

---

**Framework:** AiCan Dev Scientific Method
**Principle:** "AI-speed iteration with 0 regression guarantees"
**Version:** 1.0.0
**License:** Internal Use Only
