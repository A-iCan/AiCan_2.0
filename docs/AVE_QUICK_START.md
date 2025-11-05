# AVE Quick Start Guide

**Version:** 24.1  
**Date:** 2025-11-05  
**Status:** ENHANCED (Blocking gates active, effect size thresholds, confidence intervals)

---

## 🚀 What You Have

A complete **Autonomous Validation Engine (AVE)** platform for rapid experimentation with zero-regression enforcement:

1. ✅ **Statistical Validation** (Crucible 3.0)
2. ✅ **Zero-Regression Gate** (blocks significant regressions)
3. ✅ **Telemetry Tracking** (cost, latency, quota)
4. ✅ **C³ Bus Integration** (oboe.edit_file support)
5. ✅ **A/B Experimentation** (deterministic bucketing)
6. ✅ **Enterprise Monitoring** (GitHub Actions usage)
7. ✅ **Subscription-First Routing** (Gemini API preferred)
8. ✅ **Ephemeral Sandbox** (GitHub Actions runners)

---

## ⚡ Quick Start (5 Steps)

### Step 1: Configure Environment

```bash
make env
# Creates .env from template

# Edit .env and add:
# - GEMINI_API_KEY (for Google Gemini API)
# - OPENAI_API_KEY (fallback, budget-gated)
# - Other credentials as needed
```

### Step 2: Verify Tools

```bash
make detect-clis
# Checks for Google CLIs
# Note: Jules CLI is fictional, use Gemini API instead
```

### Step 3: Test Components

```bash
# Test C³ Bus integration
make test-c3

# Test A/B bucket assignment
make test-ab

# Test statistical gate
make gate
```

### Step 4: Set Repository Variables

Go to **Settings → Secrets and variables → Actions → Variables**

Add:
- `EXPERIMENT_MIN_SAMPLE` = `300`
- `ALPHA_THRESHOLD` = `0.01`

### Step 5: Run First Experiment

```bash
# Dispatch a task to ephemeral sandbox
gh api repos/A-iCan/AiCan_2.0/actions/workflows/agent-executor.yml/dispatches \
  -f ref=main \
  -f inputs[task_description]="Test autonomous execution" \
  -f inputs[bash_commands]="echo 'Hello from AVE' > test.txt" \
  -f inputs[issue_number]="216"

# Watch the magic:
# 1. Ephemeral runner executes in isolated branch
# 2. Opens PR automatically
# 3. AVE Auto-Validation runs on PR
# 4. Gate blocks if regression detected
```

---

## 📊 How the Statistical Gate Works

### Gate Logic

```
IF n_control ≥ 300 AND n_treatment ≥ 300:
  1. Test normality (Shapiro-Wilk)
  2. IF normal → Welch's t-test
     ELSE → Mann-Whitney U test
  3. IF effect < 0 (regression) AND p < 0.01:
     BLOCK MERGE
  ELSE:
     PASS
ELSE:
  SOFT SKIP (not enough data)
```

### Feed the Gate

Append results to `results/ab_metrics.csv`:

```csv
arm,metric
control,0.321
control,0.287
treatment,0.344
treatment,0.351
```

- **arm:** `control` or `treatment`
- **metric:** Numeric outcome (success rate, accuracy, etc.)

For latency/error metrics, set `EFFECT_DIRECTION=lower_is_better` in workflow.

---

## 🔄 Workflows Overview

| Workflow | Purpose | When It Runs | What It Does |
|----------|---------|--------------|--------------|
| `agent-executor.yml` | Ephemeral sandbox | Manual dispatch | Runs bash commands in isolated branch, opens PR |
| `ave_autovalidation.yml` | Zero-regression gate | On every PR | Blocks merges with significant regressions |
| `validation_engine.yml` | Statistical reporting | On every PR | Generates statistical reports (informational) |
| `enterprise_gate.yml` | Usage monitoring | Every 6 hours | Alerts on GitHub Actions quota usage |
| `mergeproof.yml` | Jules gates | On every PR | Enforces test + strategy invariants |

---

## 📁 File Structure

```
.github/workflows/
  ├── agent-executor.yml        # Ephemeral sandbox
  ├── ave_autovalidation.yml    # BLOCKING zero-regression gate
  ├── validation_engine.yml     # Informational statistical reports
  ├── enterprise_gate.yml       # Usage monitoring
  └── mergeproof.yml           # Jules-specific gates

platform/validation/
  ├── stat_gate.py             # Simple blocking gate (n≥300, α=0.01)
  └── statistical_analyzer.py  # Comprehensive analysis (reports)

aican/platform/validation/
  └── statistical_analyzer.py  # Original location (Crucible 3.0)

orchestrator/
  ├── services/
  │   ├── subscription_router.py  # Routes to subscription tools first
  │   └── quota_store_github.py   # Distributed quotas (CAS)
  └── adapters/
      └── gemini_code_execution.py # Gemini API integration

adapters/
  ├── oboe_writer.py           # C³ Bus write adapter
  └── c3_bus.py                # C³ Bus emit/read

experiments/
  └── registry.yaml            # Experiment definitions

results/
  ├── ab_metrics.csv           # A/B test data
  └── statistical_report.json  # Analysis outputs
```

---

## 🎯 Usage Patterns

### Pattern 1: Autonomous Task Execution

```bash
# Trigger via GitHub CLI
gh api repos/OWNER/REPO/actions/workflows/agent-executor.yml/dispatches \
  -f ref=main \
  -f inputs[task_description]="Fix type errors" \
  -f inputs[bash_commands]="npm run fix-types" \
  -f inputs[issue_number]="123"
```

### Pattern 2: A/B Experiment

```python
from orchestrator.services.subscription_router import SubscriptionRouter

router = SubscriptionRouter()

# Tasks automatically get A/B buckets
for i in range(600):
    task = {
        "type": "code",
        "description": f"Task {i}",
        "correlation_id": f"exp-route-task-{i}"
    }
    result = router.route(task)
    
    # Record metric
    # append to results/ab_metrics.csv:
    # result["ab_bucket"], success_rate_or_cost
```

### Pattern 3: Statistical Validation

```bash
# After collecting ≥300 samples per arm
make gate

# Or run validation manually
python platform/validation/stat_gate.py

# Check result
cat platform/validation/.gate_out.json
```

---

## ⚠️ Important Notes

### ~~Jules CLI~~ (REMOVED - Fictional Tool)

**Status:** ❌ Jules CLI does not exist publicly

**Use Instead**: Gemini API or Jules API directly
- **Gemini API**: Via `aican/agents/jules_integration.py` (enhanced with backoff + logging)
- **Jules API**: Direct calls to `https://jules.googleapis.com/v1alpha/sessions`

**Authentication**: Use `X-Goog-Api-Key` header with JULES_API_KEY or GEMINI_API_KEY

### Effect Direction

- **higher_is_better:** For success rates, accuracy, performance
- **lower_is_better:** For latency, error rates, costs

Set via `EFFECT_DIRECTION` environment variable in workflows.

### Gate Activation

The zero-regression gate:
- ✅ **Soft-skips** when n < 300 per arm (informational only)
- 🚫 **Blocks merges** when n ≥ 300 AND p < 0.01 AND effect < 0

This ensures you get statistical power before enforcement.

---

## 📚 References

- **Statistical Analyzer:** `aican/platform/validation/statistical_analyzer.py`
- **Blocking Gate:** `platform/validation/stat_gate.py`
- **Router:** `orchestrator/services/subscription_router.py`
- **C³ Bus:** `adapters/c3_bus.py`
- **Experiments:** `experiments/registry.yaml`

---

## 🎉 You're Ready!

1. ✅ All AVE components installed
2. ✅ Statistical gates active
3. ✅ Zero-regression enforcement ready
4. ✅ Telemetry tracking enabled
5. ✅ A/B experimentation available

**Start experimenting with AI speed and zero regression!**

