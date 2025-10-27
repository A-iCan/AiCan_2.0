# Post-merge: Cost & Guardrail Monitor

This small automation appends a JSONL status line to `.github/message_bus.jsonl` after merges to `main` and on a daily schedule. It estimates recent workflow minutes and an approximate cost to help validate v22 cost optimizations.

Configuration:
- Adjust the per-minute cost by setting the `COST_PER_MIN_USD` environment variable in the workflow or repository secrets.
- The workflow uses the default `GITHUB_TOKEN` to commit; if branch protection prevents pushes, the action will not block merges.

Runbook:
1. After the v22 rollout merge, watch `.github/message_bus.jsonl` for a line with the correlation_id `cg-guardrails-20251027T110921Z`.
2. If costs spike, revert or quarantine suspect workflows and file an incident.

Disable:
- Remove or rename `.github/workflows/post-merge-monitor.yml` or set the workflow to `if: false`.
