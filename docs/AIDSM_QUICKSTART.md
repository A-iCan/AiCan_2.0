# AiDSM Rapid Experimentation Framework - Quick Start Guide

## Overview

The AiDSM (AI Development Scientific Method) framework enables rapid, high-throughput experimentation with zero-regression guarantees through automated hypothesis generation, parallel execution, and statistical validation.

## Architecture

```
┌─────────────────────┐
│ Hypothesis Generator│  Gemini CLI: 50 hypotheses/day
│  (Gemini Deep AI)  │  Output: backlog.jsonl
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Experiment Executor │  Jules CLI: 300/day, 60 concurrent
│   (Jules Parallel)  │  Output: PRs with exp/* branches
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Statistical Gate    │  SOP v24.1: p<0.01, n≥300
│  (Auto Validation)  │  Decisions: KEEP/PRUNE/MANUAL
└──────────┬──────────┘
           │
           ▼
    ┌──────┴──────┐
    │             │
   KEEP         PRUNE
Auto-merge    Auto-close
```

## Prerequisites

### Required
- Python 3.11+ with scipy, numpy, pandas
- Git
- GitHub CLI (`gh`) for PR automation

### Optional (for full functionality)
- Google Gemini CLI (hypothesis generation)
- Jules CLI (experiment execution)

## Installation

### Quick Deploy
```bash
./scripts/deploy_aidsm.sh
```

### Manual Setup
```bash
# 1. Install Python dependencies
pip install scipy numpy pandas

# 2. Create directory structure
mkdir -p automation/experiments/results

# 3. Verify installation
python3 scripts/statistical_gate.py --help
```

## Usage

### 1. Generate Hypotheses (50/day)

```bash
python3 aican/agents/rapid_hypothesis_generator.py
```

**Output**: `automation/experiments/backlog.jsonl`

**Example hypothesis**:
```json
{
  "id": "EXP-20251105-001",
  "hypothesis": "Replacing sync calls with async will improve response time by 30%",
  "test_spec": "Modify api/client.py, measure response times, compare baseline",
  "baseline_metric": "avg_response_time_ms: 250",
  "success_criteria": "p<0.01 AND effect>0.20",
  "estimated_impact": "high"
}
```

### 2. Execute Experiments (300/day, 60 concurrent)

```bash
python3 aican/agents/experiment_executor.py
```

**Process**:
- Reads hypotheses from `backlog.jsonl`
- Creates isolated `exp/*` branches
- Auto-creates PRs
- Triggers validation workflow

**Output**: `automation/experiments/results/batch_YYYYMMDD_HHMMSS.json`

### 3. Automatic Validation

GitHub Actions workflow `.github/workflows/experiment_validation.yml` runs on every `exp/*` PR:

1. Runs baseline tests
2. Runs experiment tests
3. Performs statistical analysis
4. Auto-decision:
   - **KEEP** (exit 0): Auto-merge if p<0.01 AND effect>0.50
   - **PRUNE** (exit 1): Auto-close if regression or not significant
   - **MANUAL** (exit 2): Flag for review if ambiguous

### 4. Manual Statistical Analysis

```bash
python3 scripts/statistical_gate.py \
  --baseline baseline_results.json \
  --experiment experiment_results.json \
  --alpha 0.01 \
  --min_effect 0.20
```

**Test data format**:
```json
{
  "tests": [
    {"duration": 1.0},
    {"duration": 1.1},
    ...
  ]
}
```

## Statistical Thresholds (SOP v24.1)

### Zero Regression Gate (Priority 1)
- **Purpose**: Prevent harm
- **Threshold**: p<0.01 AND effect≥0
- **Action**: BLOCK if regression detected

### Quality Gate (Priority 2)
- **Purpose**: Material improvement
- **Threshold**: p<0.01 AND effect>0.50
- **Action**: Auto-merge if met

### Sample Size Requirement
- **Minimum**: n≥300 per arm
- **Action**: MANUAL review if insufficient

## Example Workflow

### Day 1 Morning (09:00)
```bash
# Generate 50 hypotheses
python3 aican/agents/rapid_hypothesis_generator.py

# Review backlog (optional)
cat automation/experiments/backlog.jsonl | jq .
```

### Day 1 Afternoon (14:00)
```bash
# Execute 300 experiments in parallel
python3 aican/agents/experiment_executor.py

# Monitor PRs
gh pr list --state all | grep "exp/"
```

### Continuous (GitHub Actions)
```bash
# Auto-validation runs on each PR
# Results: KEEP (merge), PRUNE (close), or MANUAL (review)

# Check auto-merged experiments
gh pr list --state merged | grep "exp/"

# Check auto-closed experiments
gh pr list --state closed | grep "exp/"
```

## Monitoring

### List Experiment PRs
```bash
gh pr list --state all | grep "exp/"
```

### Check Validation Results
```bash
gh run list --workflow=experiment_validation.yml
```

### View Execution Results
```bash
cat automation/experiments/results/batch_*.json | jq .
```

## Throughput Metrics

| Metric | Value | Notes |
|--------|-------|-------|
| Hypotheses/day | 50 | Gemini quota limit |
| Experiments/day | 300 | Jules concurrent limit |
| Concurrent workers | 60 | ThreadPoolExecutor max |
| Cycle time | ~2 hours | Full generation → execution |
| Monthly capacity | 9,000 | 300/day × 30 days |
| Auto-decisions/PR | <1 min | Statistical gate + GitHub |

## Troubleshooting

### "Gemini CLI not found"
```bash
# Install Gemini CLI
# See: https://ai.google.dev/gemini-api/docs/cli
```

### "Jules CLI not found"
```bash
# Install Jules CLI
npm install -g @anthropic/jules-cli
jules auth login
```

### "Insufficient sample size"
- Ensure test runs generate ≥300 observations
- Check test data format matches expected structure
- Review `automation/experiments/*.example.json` for format

### "Statistical gate failed"
```bash
# Debug with verbose output
python3 scripts/statistical_gate.py \
  --baseline baseline.json \
  --experiment experiment.json
```

## Best Practices

1. **Hypothesis Quality**: Each hypothesis should be independently testable in <5 minutes
2. **Sample Size**: Always collect n≥300 observations for valid statistics
3. **Baseline Stability**: Establish stable baseline before experimentation
4. **Branch Naming**: Use `exp/` prefix for experiment branches
5. **Result Review**: Periodically review MANUAL-flagged experiments

## Integration with Existing Workflows

The framework integrates with:
- **SOP v24.1**: Subscription-first architecture, statistical gates
- **Message Bus**: Post correlation IDs for experiments
- **GitHub Actions**: Auto-validation on PR creation
- **Telemetry**: All experiments logged to bus

## References

- **SOP v24.1**: `/SOP_V24.md`
- **Framework README**: `/automation/experiments/README.md`
- **Example Data**: `/automation/experiments/*.example.*`
- **Deployment Script**: `/scripts/deploy_aidsm.sh`

## Support

For issues or questions:
1. Check this guide and examples
2. Review workflow logs: `gh run view <run-id>`
3. Inspect statistical gate output
4. Review SOP v24.1 requirements
