# Monetization Experiments (Scientific Method Loop)

This directory tracks every monetization initiative for AiCan_2.0 as a
**falsifiable experiment**. The goal is to plug monetization work into the same
Scientific Gate/KIO system that already guards the repo.

## When to add an experiment

Create a new file when either of these is true:

1. You are planning or running an outbound/monetization campaign.
2. You create or modify code/content whose primary goal is monetization.

## File naming convention

- Format: `M-YYYYMMDD-###-short-slug.md`
- Example: `M-20251120-001-outbound-founders.md`

## Required fields (CI-enforced)

Every file **must** include the following bold markdown labels:

- `**ID**`: must match `M-YYYYMMDD-###`
- `**Title**`
- `**Owner**`
- `**Status**`: one of `draft | running | completed | pruned`
- `**Hypothesis**`
- `**Expected Value (EV)**`
- `**Experiment Design**`
- `**Metrics**`
- `**Results**`

See the included example file for formatting guidance.

## CI behavior

- `scripts/monetization_experiment_check.py` validates only files inside this
  directory.
- If you do **not** touch `experiments/monetization/`, the check is a no-op.
- If you add/edit an experiment here and violate the schema, the
  `aican-scientific-gate` workflow will fail.

## Output index

The checker also writes `experiments/monetization/index.json` so dashboards or
automation can consume experiment metadata without parsing markdown directly.

