# MergeProof Pilot — Results Abstract (Template)

> **NOTE:** This is a template. Fill in only with real numbers from
> `DevAge/monetization/mergeproof_pilot_results.json` and keep all caveats.

## Summary

We ran a **MergeProof CI Hardening pilot** with a small engineering team using GitHub for source control and CI.

Over a **baseline window** of N₁ pull requests and a **treatment window** of N₂ pull requests, we:

- Introduced targeted changes to CI and tests.
- Instrumented CI to capture test behavior more reliably.
- Measured changes in:
  - CI pass rate at merge,
  - Time-to-green (TTG),
  - Flake/retry rate.

## Key Observations (Example Template)

- **CI Pass Rate at Merge**
  - Baseline:    XX.X%
  - Treatment:   YY.Y%
  - Δ (absolute): (YY.Y − XX.X) percentage points

- **Median Time-to-Green (TTG)**
  - Baseline:    AAA seconds
  - Treatment:   BBB seconds
  - Δ:           (AAA − BBB) seconds faster

- **Flake/Retry Rate**
  - Baseline:    F₁% of runs
  - Treatment:   F₂% of runs
  - Δ:           (F₁ − F₂) percentage points

These results are **specific to this team and pipeline** and should be interpreted as indicative, not universal.

## Methodology (High-Level)

1. **Baseline Window**
   - We collected CI data from recent pull requests without MergeProof changes.
   - We computed aggregate metrics (pass rate, TTG, flake rate).

2. **Intervention**
   - We introduced specific CI/test configs:
     - Example: quarantining known flaky tests, tuning required checks, adjusting retry logic.
   - We logged all changes in a machine-readable changelog.

3. **Treatment Window**
   - We collected CI data from pull requests after the intervention.
   - We compared metrics to the baseline.

## Limitations

- Single-team, single-repo pilot; results may not generalize.
- Traffic and PR size distributions may differ between baseline and treatment windows.
- No formal hypothesis test / p-values; we use these pilots to inform future experiments, not as statistical proof.

## How We Use These Results

- To refine **MergeProof's heuristics** for future pilots.
- To tune our **pricing and value hypotheses** (EV-based).
- To decide when/if MergeProof is ready to evolve from a **guided pilot** into a **self-serve product**.

