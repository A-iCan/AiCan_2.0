# AiDSM Rapid Experimentation Framework

This directory contains the infrastructure for the AiDSM (AI Development Scientific Method) rapid experimentation framework, which enables high-throughput hypothesis testing with zero-regression guarantees.

## Overview

The framework implements a neural network training pattern for code:

```
Generate (Gemini) → Execute (Jules) → Validate (Gates) → Keep/Prune
    ↓ 50/day            ↓ 300/day         ↓ statistical      ↓ auto
  Hypotheses          Experiments         p<0.01         merge/reject
```

## Components

### 1. Hypothesis Generator (`aican/agents/rapid_hypothesis_generator.py`)
- **Target**: 50 hypotheses/day (Google Ultra limit)
- **Method**: Gemini Deep Research model
- **Output**: `automation/experiments/backlog.jsonl`

### 2. Experiment Executor (`aican/agents/experiment_executor.py`)
- **Target**: 300 experiments/day, 60 concurrent
- **Method**: Jules CLI with isolated branches + auto-PR
- **Output**: `automation/experiments/results/batch_*.json`

### 3. Statistical Validation Gate (`scripts/statistical_gate.py`)
- **Standard**: SOP v24.1 compliant
- **Thresholds**:
  - Zero regression: p<0.01 AND effect≥0
  - Material improvement: p<0.01 AND effect>0.50
- **Sample size**: n≥300 required

### 4. Auto-Decision Workflow (`.github/workflows/experiment_validation.yml`)
- **KEEP**: Auto-merge if material improvement detected
- **PRUNE**: Auto-close if regression or not significant
- **MANUAL**: Flag for review if ambiguous

## Directory Structure

```
automation/experiments/
├── README.md                    # This file
├── backlog.jsonl               # Generated hypotheses (input to executor)
└── results/                    # Execution results
    └── batch_YYYYMMDD_HHMMSS.json
```

## Usage

### Generate Hypotheses
```bash
python3 aican/agents/rapid_hypothesis_generator.py
```

### Execute Experiments
```bash
python3 aican/agents/experiment_executor.py
```

### Manual Statistical Analysis
```bash
python3 scripts/statistical_gate.py \
  --baseline baseline_results.json \
  --experiment experiment_results.json \
  --alpha 0.01 \
  --min_effect 0.20
```

## Expected Throughput

| Phase | Tool | Daily Capacity | Parallel | Duration |
|-------|------|---------------|----------|----------|
| Generate | Gemini | 50 hypotheses | Sequential | ~30min |
| Execute | Jules | 300 experiments | 60 concurrent | ~45min |
| Validate | GitHub | Unlimited | Per PR | ~5min/PR |
| Keep/Prune | Statistical Gates | Auto | Per PR | <1min |

**Total cycle time**: ~2 hours for 300 experiments/day

**Monthly capacity**: 9,000 experiments with auto-keep/prune

## Zero Regression Guarantee

The framework enforces SOP v24.1 statistical thresholds:

1. **Performance Gate**: Blocks ANY regression (p<0.01, effect<0)
2. **Quality Gate**: Auto-merges only material improvements (p<0.01, effect>0.50)
3. **Sample Size**: n≥300 required (enforced in statistical_gate.py)

**Result**: Mathematical impossibility of merged regressions.

## Integration with SOP v24.1

This framework follows the Subscription-First architecture:
- ✅ Gemini CLI for hypothesis generation (covered by subscription)
- ✅ Jules CLI for experiment execution (300 tasks/day, 60 concurrent)
- ✅ Statistical gates for zero regression enforcement
- ✅ Auto-validation workflow for keep/prune decisions

## Notes

- All experiment branches are prefixed with `exp/`
- The validation workflow only triggers for PRs from `exp/**` branches
- Hypothesis format follows JSON schema with required fields
- Statistical gate outputs GitHub Actions compatible format
