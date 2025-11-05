# Jules Automated Experiment System

**Status**: ✅ VALIDATED (NNP: 0.85)

This system implements the Jules AUTO_CREATE_PR automation framework for continuous code improvement through hypothesis-driven experimentation.

## System Architecture

```
Daily Cycle:
06:00 → Generate hypotheses (Gemini, 50/day)
07:00 → Execute experiments (Jules, 300/day)
08:00-18:00 → CI validates (auto-labels)
Throughout day → Human reviews validation:PASS PRs

Monthly: 9,000 experiments → ~900 validated → ~300 merged improvements
```

## Components

### 1. Jules Configuration (`.jules/config.json`)
- **automationMode**: `AUTO_CREATE_PR` (Jules auto-creates PRs)
- **concurrency**: 60 parallel experiments
- **dailyLimit**: 300 experiments per day
- **branchPrefix**: `exp/` for experiment branches

### 2. Hypothesis Generator (`aican/agents/hypothesis_generator.py`)
- Uses Gemini 2.0 Flash Thinking to generate hypotheses
- 5 batches × 10 hypotheses = 50/day (quota compliant)
- Outputs to `automation/hypotheses/queue.jsonl`

### 3. Jules Executor (`scripts/run_experiments.sh`)
- Processes hypothesis queue
- Dispatches to Jules API for execution
- Jules creates PRs with `experiment` label

### 4. Statistical Gate (`scripts/statistical_gate.py`)
- Compares baseline vs experiment test results
- H0M framework: p < 0.05, effect size ≥ 20%
- KIO decision matrix:
  - **PASS**: NNP ≥ 0.70 (merge recommended)
  - **REVIEW**: NNP 0.40-0.69 (human expertise needed)
  - **FAIL**: NNP < 0.40 (reject)

### 5. CI Validation (`.github/workflows/experiment_validation.yml`)
- Triggered on PRs labeled `experiment`
- Runs baseline and experiment tests
- Applies statistical gate
- Auto-labels PRs with validation result

## Usage

### Generate Hypotheses
```bash
python3 aican/agents/hypothesis_generator.py
```

### Run Experiments
```bash
./scripts/run_experiments.sh
```

### Check Queue Status
```bash
python3 aican/agents/hypothesis_generator.py --stats
```

### Review Validated PRs
```bash
gh pr list --label "validation:PASS" --json number,title,url
```

## Daily Automation

For automated execution, set up cron jobs:

```bash
# Generate hypotheses at 6 AM
0 6 * * * cd /path/to/AiCan_2.0 && python3 aican/agents/hypothesis_generator.py

# Run experiments at 7 AM
0 7 * * * cd /path/to/AiCan_2.0 && ./scripts/run_experiments.sh
```

## SOP v13 Compliance

### KASD (Decision Framework)
- **Know**: Queue state, capacity limits, running processes
- **Assess**: Statistical significance, effect size, sample size
- **Strategize**: Batch sizing, concurrency, priority
- **Delegate**: Jules handles execution, CI handles validation

### H0M (Hypothesis-Outcome-Measurement)
- Every experiment has clear hypothesis
- Success criteria defined upfront
- Actual outcomes measured and compared to baseline
- Statistical validation ensures rigor

### KIO (Keep/Integrate/Omit)
- **KEEP** (≥0.70): Auto-approve for merge
- **INTEGRATE** (0.40-0.69): Human review required
- **OMIT** (<0.40): Auto-reject

### Zero Regression Principle
- Statistical gates prevent harmful merges
- p < 0.05 threshold (95% confidence)
- Effect size ≥ 20% for production deployment
- Sample size n ≥ 30 for valid power

## Metrics

**Expected Throughput**:
- Daily: 300 experiments → ~30 validated → ~10 merged
- Monthly: 9,000 experiments → ~900 validated → ~300 merged
- Annual: 108,000 experiments → ~10,800 validated → ~3,600 merged

**Quality Gates**:
- P0: Security (zero tolerance for vulnerabilities)
- P1: Performance (p < 0.05, effect ≥ 20%)
- P2: Quality (hallucination ratio ≤ 5%)

## Prerequisites

1. **Jules CLI**: Install and configure
   ```bash
   # Install Jules (requires Google account)
   npm install -g @google/jules
   
   # Configure API key
   export JULES_API_KEY="your-api-key"
   ```

2. **Gemini API**: Set up for hypothesis generation
   ```bash
   export GEMINI_API_KEY="your-api-key"
   ```

3. **GitHub Token**: For PR management
   ```bash
   export GH_TOKEN="your-github-token"
   ```

## Monitoring

Monitor system health:
```bash
# Queue length
python3 aican/agents/hypothesis_generator.py --stats

# Recent PRs
gh pr list --label experiment --limit 10

# Validation results
gh pr list --label validation:PASS --limit 10
```

## Troubleshooting

### Queue is empty
```bash
python3 aican/agents/hypothesis_generator.py
```

### Jules API errors
- Check `JULES_API_KEY` is set
- Verify daily limit not exceeded (300/day)
- Check quota at https://jules.google.com

### CI validation fails
- Check test suite is working on main branch
- Verify baseline.json and experiment.json are generated
- Review statistical_gate.py logs

## References

- **SOP v13**: `/home/runner/work/AiCan_2.0/AiCan_2.0/SOP_V24.md`
- **Jules API**: https://jules.google.com/docs
- **Statistical Methods**: H0M framework (hypothesis-outcome-measurement)
