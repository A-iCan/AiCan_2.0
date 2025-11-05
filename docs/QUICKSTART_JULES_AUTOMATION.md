# Quick Start: Jules AUTO_CREATE_PR Automation

Get the Jules automation system running in 5 minutes.

## Step 1: Generate Test Hypotheses

```bash
python3 aican/agents/hypothesis_generator.py --batches 2 --per-batch 3
python3 aican/agents/hypothesis_generator.py --stats
```

## Step 2: Test Statistical Gate

```bash
# Test with sample data
python3 scripts/statistical_gate.py /tmp/baseline.json /tmp/experiment.json
```

## Step 3: Review Configuration

```bash
cat .jules/config.json
```

## Step 4: Run Experiments (requires Jules CLI)

```bash
./scripts/run_experiments.sh
```

## Full Documentation

See `docs/JULES_AUTO_CREATE_PR_SYSTEM.md` for complete details.
