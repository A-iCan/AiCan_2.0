# CU4: Add MergeProof Monetization Autopilot orchestrator

## Summary

This PR adds the **MergeProof Monetization Autopilot** layer to the [A]iCan Dev Scientific Method framework. It is intentionally thin glue on top of existing scripts and does **not** change any core monetization math or CI logic.

The goal is to enable rapid, AI-speed experimentation on monetization with strong guardrails: we can run more experiments per day, while keeping regressions at ~0 by reusing the existing MergeProof stack.

## What this PR does

### 1. `scripts/monetization_autopilot.py`

A high-level orchestrator that turns the existing monetization tools into a daily, repeatable scientific loop. It runs in stages:

1. **CONFIG** – `scripts/check_monetization_config.py` (critical stage)  
   - If config is broken, the pipeline stops; everything else is considered suspect.

2. **PLAN** – `scripts/monetization_sprint.py`  
   - Generates a Monetization Sprint plan (high-EV experiments).  
   - Writes `DevAge/monetization/_generated/PLAN_YYYYMMDD.md` containing
     the raw sprint output and exit code.

3. **MEASURE & COMPILE**  
   - `scripts/measure_monetization_experiments.py`  
   - `scripts/compile_monetization_results.py`  
   - `scripts/verify_monetization_metrics.py`  
   - These are run as subprocesses (CLI-style), with stdout/stderr captured
     for auditability. Failures are logged stage-by-stage.

4. **DASHBOARD** – `scripts/monetization_dashboard.py`  
   - Refreshes monetization dashboards using already-implemented logic.

Finally, the autopilot writes a consolidated  
`DevAge/monetization/_generated/DAILY_SUMMARY_YYYYMMDD.md` that includes:

- Stage status (exit code, critical vs non-critical).  
- Commands run for each stage.  
- stdout/stderr blocks to support forensics and regression analysis.

This makes each day of monetization work into a **reproducible experiment**.

### 2. `scripts/run_daily_systems.sh`

A single shell entrypoint to run the daily system from macOS launchd/cron or any scheduler:

1. (Optional) Offline Scientific Gate  
   - If `scripts/offline_scientific_gate.py` exists, it is run first to enforce
     the CI+pruner gate locally while GitHub Actions is disabled.

2. Monetization Autopilot  
   - Runs `scripts/monetization_autopilot.py`.

This is intentionally conservative: if either stage fails, the script logs and exits with a non-zero status so schedulers can alert on failure.

## Why this is safe (0-regression by design)

- **No core logic changes** – This PR does not touch the internals of:  
  - `monetization_sprint.py`  
  - `measure_monetization_experiments.py`  
  - `compile_monetization_results.py`  
  - `monetization_dashboard.py`  
  - `verify_monetization_metrics.py`  
  - `check_monetization_config.py`  
  - `scientific_pruner*.py`

- **CLI-only integration** – The orchestrator uses `subprocess.run` to call the existing scripts as CLIs, capturing their stdout/stderr and exit codes. There is no new tight coupling or hidden import-time side effects.

- **Critical vs non-critical stages** – The CONFIG stage is marked critical: if it fails, we stop the pipeline and still write a daily summary so we can debug. Other stages fail-soft: we still get a summary with precise failure locations.

- **Append-only generated artifacts** – Output is written under `DevAge/monetization/_generated/` as Markdown, mirroring existing patterns. This is easy to diff, archive, and feed into dashboards or LLM tooling.

## How this implements the [A]iCan Dev Scientific Method

This PR concretely wires the MergeProof monetization stack into a daily **Scientific Method loop**:

1. **Hypotheses** – `EXPERIMENTS_MERGEPROOF.yaml` + `monetization_sprint.py` define and score experiments by expected value per hour.  
2. **Experiments** – The top experiments are executed manually (outreach, offers, etc.).  
3. **Measurement** – Results are logged via the existing logging scripts, then aggregated by `measure_monetization_experiments.py` and `compile_monetization_results.py`.  
4. **Evaluation** – `verify_monetization_metrics.py` and `monetization_dashboard.py` turn data into metrics and visual feedback.  
5. **Refinement** – The next day, `monetization_autopilot.py` runs again, producing a new PLAN + SUMMARY that incorporate the latest evidence.

In other words: generate many hypotheses, test rapidly, keep what works, prune what doesn't — exactly like training a neural network with loss functions defined over both CI and monetization metrics.

## Follow-ups (separate PRs)

To keep this PR tightly scoped and low-risk, the following are explicitly deferred to follow-up PRs:

1. `scripts/offline_scientific_gate.py`  
   - Wraps `github_access_guard.py`, tests, and the hardened scientific pruner into a local CI+merge gate, especially useful while GitHub Actions is disabled.

2. Deeper integration with `agent_health_and_monetization_orchestrator_v2.py`  
   - Once we have a few weeks of autopilot usage, we can consolidate orchestrators or promote this pattern into the agent orchestrator.

3. Optional: GitHub Actions integration once Actions are re-enabled  
   - Wire `monetization_autopilot.py` into a scheduled GA workflow so the plan/summary are generated automatically in the cloud.

## Manual QA checklist

- [ ] `python3 scripts/monetization_autopilot.py` from repo root completes without error on a local dev machine.  
- [ ] `./scripts/run_daily_systems.sh` (with no offline gate present) logs a clean run and exits 0.  
- [ ] `DevAge/monetization/_generated/PLAN_YYYYMMDD.md` and `DAILY_SUMMARY_YYYYMMDD.md` are created and look sane.

Once merged, this gives us a **single daily command** (or scheduled job) to:

- Run the MergeProof monetization loop  
- Capture and summarize results  
- Enable AI-speed iteration with guardrails, with zero changes to the underlying math.
