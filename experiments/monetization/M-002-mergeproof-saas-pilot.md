# M-002: MergeProof CI Telemetry Pilot – warm GitHub CI teams

**Experiment ID:** M-002-mergeproof-saas-pilot  
**Product:** MergeProof CI Telemetry Pilot  
**Status:** READY_FOR_AGENT  
**Priority:** P0  
**Channel:** Warm email / DM  

## Hypothesis

If we offer a low-friction **CI telemetry + hardening pilot** to small teams that already have GitHub Actions,
then adding a single `collect_ci_metrics_for_mergeproof.py` step will:

- be easy enough to say "yes" to,
- generate measurable CI reliability data,
- and convert into at least one paid pilot at ≥ $500 within the first 30–40 warm messages.

## Who we target

- 3–20 engineer teams,
- actively maintained repos with GitHub Actions,
- visible frustration with flaky tests / red CI (e.g., public PRs with retries, CI complaints).

## What we deliver

1. **Instrumentation** – a drop-in CI step using `scripts/collect_ci_metrics_for_mergeproof.py`.
2. **Baseline report** – current CI pass/fail / flakiness snapshot.
3. **Recommendations** – prioritized issues for test-hardening.
4. (Optional) **Extended engagement** – ongoing MergeProof CI bot monitoring.

## Success metrics

- ≥ 20 warm messages sent
- ≥ 4 replies
- ≥ 1 qualified call
- ≥ 1 paid pilot at ≥ $500

Outcomes must be logged via `scripts/log_outcome.py` under `experiment-id=M-002-mergeproof-saas-pilot`.

