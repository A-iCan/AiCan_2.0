# Automation Overview — Fast Path to Core-Agent Comms & Monetization

This doc explains the automated pipelines that:
- Provision JWT verification and allowlist secrets,
- Run the coordination loop and auto-merge worker in dry-run and live modes,
- Build and deploy the Cloud Run bridge (with Secret Manager),
- Validate SVC cycles (n≥10) and gate auto-merge by policy metrics.

Key safety controls:
- HMAC lane retained for browsers.
- JWT lane require SERVICE_JWT_PUBLIC_KEY + AGENT_ALLOWLIST.
- Auto-merge only for configured allowlist prefixes; require SVC >= 90% pass.
- Audit log every action with correlation_id, agentId, pr_number, decision.

Owners:
- CU: runs/observes coordination loop and dry-runs.
- CC: verifies AGENT_META and policy integration.
- Ops: creates secrets and deploys Cloud Run service account.
- GG: governance sign-off to enable auto-merge.

Read the repo workflows to see exact automation steps.
