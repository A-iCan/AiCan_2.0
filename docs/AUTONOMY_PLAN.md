# Option C: Bounded Autonomy Sandbox - Implementation Plan

## Overview

This document describes the implementation of **Option C (Bounded Autonomy Sandbox)** for the AiCan autonomous code improvement system. This approach enables maximum safe autonomy while preserving governance and safety through policy-driven, NNP-inspired autonomy scoring, hierarchical approvals, and automated safe-merge workflows.

## Architecture

### 1. Policy & Scoring System

**Location:** `aican/policies/autonomy_policy.py`

- **Config-driven policy:** Loads runtime configuration from `config/autonomy.yml`
- **NNP-inspired scoring:** Weighted scoring engine that considers:
  - Confidence (weight: 0.5)
  - Lines changed (weight: 0.2)
  - Path risk (weight: 0.2)
  - Check run quality (weight: 0.1)
- **Auto-approval threshold:** PRs with autonomy score ≥ 0.97 are eligible for auto-merge
- **Whitelisted paths:** Docs, tests, scripts, examples, formatters, lints, generated code
- **Forbidden paths:** .github/, secrets/, infrastructure/, deployment configs

### 2. Auto-merge Worker

**Location:** `scripts/auto_merge_safe_prs.py`

The worker evaluates all open PRs and automatically merges those that meet safety criteria:

1. Fetches open PRs from the repository
2. Extracts `AGENT_META` from PR body (if present)
3. Computes autonomy score using the policy engine
4. Verifies all CI checks are passing
5. Auto-merges if score ≥ threshold AND checks are green
6. Logs all decisions for audit

### 3. GitHub Actions Workflow

**Location:** `.github/workflows/autonomy_sandbox.yml`

Triggers:
- On PR events (opened, synchronize, reopened)
- Scheduled (every 30 minutes)
- Manual dispatch with dry-run option

The workflow:
1. Mints GitHub App installation token
2. Runs the auto-merge worker
3. Uploads results as artifacts

### 4. Agent Integration

**Modified:** `aican/agents/git_pr_creator.py`

All PRs created by autonomous agents now include `AGENT_META` in the PR body:

```html
<!--AGENT_META-->
{
  "confidence": 0.95,
  "lines_changed": 42,
  "agent_id": "autonomous_code_improver",
  "model_version": "production"
}
<!--/AGENT_META-->
```

This metadata is used by the autonomy policy to make merge decisions.

### 5. Configuration

**Location:** `config/autonomy.yml`

Tunable parameters:
- `whitelist_prefixes`: Allowed paths for auto-merge
- `forbidden_prefixes`: Paths that are never auto-merged
- `confidence_threshold`: Minimum confidence (0.95)
- `max_lines_changed`: Maximum lines for auto-merge (200)
- `auto_approve_threshold`: NNP score threshold (0.97)
- `nnp_weights`: Scoring weights for each dimension

## Safety Mechanisms

### Hard Gates

1. **Path restrictions:** Forbidden paths (e.g., `.github/`, `secrets/`) are never auto-merged
2. **Size limits:** Changes exceeding 200 lines require manual review
3. **Confidence threshold:** Changes below 95% confidence require review
4. **Check requirements:** All CI checks must pass

### Soft Gates

1. **NNP scoring:** Weighted autonomy score must be ≥ 0.97
2. **Check run quality:** Ratio of successful checks affects score
3. **Path risk:** Files outside whitelist reduce score

### Fallback

For PRs without `AGENT_META`:
- If lines_changed ≤ 40, allow auto-merge if checks pass
- Otherwise, require manual review

## Operational Rollout

### Phase 1: Dev Smoke Test (Hours)

1. Deploy to `gh/autonomy-sandbox` branch
2. Set repository secrets (ORCHESTRATOR_APP_ID, ORCHESTRATOR_PRIVATE_KEY)
3. Create 3 test docs PRs manually
4. Validate auto-merge behavior

### Phase 2: SVC Test (Day)

Run SVC harness:
```bash
./scripts/svc_runner.sh 10
```

Expected: ≥9/10 PRs auto-merged successfully

### Phase 3: Gradual Expansion (Days)

1. Monitor metrics and audit logs
2. Gradually expand whitelist (e.g., `src/` formatting)
3. Require `AGENT_META` for all agent PRs
4. Rotate keys and audit

### Phase 4: Full Capability (Weeks)

1. Enroll subagents with scoped keys
2. Add model gateway + RAG connectors
3. Implement TAA periodic audits
4. Scale to production workload

## Monitoring & Observability

### Metrics to Track

- `auto_merge_success_rate`: Percentage of successful auto-merges
- `autonomy_score_histogram`: Distribution of scores
- `checks_pass_latency_p95`: Time from PR open to checks green
- `bridge_error_rate_pct`: Error rate in bridge/signer
- `unapproved_proposals_age`: Age of pending proposals

### SLOs

- Auto-merge success rate ≥ 90%
- Bridge error rate < 1%
- P95 check latency < 10 minutes

### Alerts

- P0: `bridge_error_rate_pct > 1%`
- P1: `auto_merge_success_rate < 90%`
- P1: `unapproved_proposals_older_than_30m`

## Kill-switch & Emergency Rollback

### Manual Controls

1. **Disable workflow:** Disable `.github/workflows/autonomy_sandbox.yml` in GitHub UI
2. **Revoke App:** Uninstall AiCan-Orchestrator GitHub App from repository
3. **Branch protection:** Enable required reviewers on `main` branch

### Audit & Rollback

1. **Audit logs:** All auto-merge decisions logged with metadata
2. **Git revert:** Use `git revert` to undo unwanted merges
3. **Post-mortem:** Analyze logs to understand failure modes

## Tools & Scripts

### NNP Scoring CLI

```bash
# Test autonomy score for given metadata
python3 scripts/nnp_scoring.py meta.json
```

### Auto-merge Worker

```bash
# Run locally with dry-run
export TARGET_REPO="teano-uTTu-9788/AiCan_2.0"
export INSTALLATION_TOKEN="ghp_..."
export DRY_RUN="true"
python3 scripts/auto_merge_safe_prs.py
```

### SVC Runner

```bash
# Create N test PRs
./scripts/svc_runner.sh 10
```

### Token Minting

```bash
# Mint GitHub App installation token
export ORCHESTRATOR_APP_ID="123456"
export ORCHESTRATOR_PRIVATE_KEY="$(cat private-key.pem)"
export GITHUB_REPOSITORY="owner/repo"
python3 scripts/mint_installation_token.py
```

## Security Considerations

### Secrets Management

- **ORCHESTRATOR_APP_ID**: GitHub App ID (public, safe to log)
- **ORCHESTRATOR_PRIVATE_KEY**: GitHub App private key (secret, never log)
- Store secrets in GitHub Actions secrets, not in code

### Access Control

- GitHub App has minimal permissions (contents: write, pull-requests: write, checks: read)
- Installation token expires after 1 hour
- Auto-merge only affects non-protected paths

### Audit Trail

- All auto-merge decisions logged
- PR metadata preserved in AGENT_META
- Git history provides full rollback capability

## Risk Assessment

### Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Unwanted merge | Low | Medium | Hard gates, scoring thresholds, audit logs |
| Security vulnerability | Low | High | Forbidden paths, code review for sensitive areas |
| CI bypass | Low | Medium | Require checks green, check run quality scoring |
| Rate limiting | Medium | Low | Scheduled runs, backoff in worker |

### Rollback Procedure

1. Disable workflow or revoke App
2. Identify unwanted merges in audit logs
3. Create revert PRs
4. Adjust policy configuration
5. Re-enable with stricter thresholds

## Next Steps

1. **Immediate:** Set repository secrets and test dry-run mode
2. **Day 1:** Run SVC harness with N=10
3. **Week 1:** Monitor metrics, adjust weights and thresholds
4. **Month 1:** Expand whitelist, enroll subagents
5. **Ongoing:** Periodic TAA audits, key rotation, policy refinement

## References

- SOP v13: `/Users/nguythe/DevAge/SOP_v13.md`
- Bus Protocol: `/Users/nguythe/DevAge/bus/message_bus.jsonl`
- Policy implementation: `aican/policies/autonomy_policy.py`
- Auto-merge worker: `scripts/auto_merge_safe_prs.py`
