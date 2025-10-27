# Canary Rollout SOP v17.2

> **📋 Referenced by SOP v22 (Canonical)**  
> This protocol remains **active and authoritative** for safe rollout strategy.  
> See [SOP v22 Unified AgentOps Protocol](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md) for integration with Orchestrator deployment lifecycle.

## Overview

This document describes the canary rollout strategy for bridge-ops deployment to ensure safe, incremental releases with minimal risk.

## Canary Guard

**Policy:** All bridge-ops changes must pass through a staged rollout process before reaching production.

### Stages

1. **Development** - Feature branch testing
2. **Canary** - Limited production traffic (labeled PRs only)
3. **Production** - Full rollout after validation

### Guard Criteria

- ✅ All tests pass
- ✅ Code review approved
- ✅ Security scan (CodeQL) clean
- ✅ Performance metrics within SLA (latency < 200ms, error rate < 1%)

## Label Policy

### Required Labels

- `canary-safe` - PR is approved for canary deployment
- `docs-only` - Documentation changes (fast-track)
- `blocked` - PR should not be merged (security/quality issues)

### Label Assignment

- **Auto-applied:** `docs-only` for changes in `docs/**` directory
- **Manual:** `canary-safe` requires maintainer review
- **Auto-applied:** `blocked` if CodeQL alerts found

## Allowlist

### Fast-Track (No Canary Required)

Files in the following paths can be deployed without canary stage:

- `docs/**` - Documentation
- `README.md` - Root documentation
- `.github/workflows/**` - CI/CD workflows (reviewed separately)

### Canary Required

All other paths require canary deployment:

- `serverless/**` - API endpoints
- `scripts/**` - Orchestration scripts
- `chrome-extension/**` - Extension code

## Rollback Plan

### Automatic Rollback Triggers

1. **Error Rate Spike** - Error rate > 5% for 5 minutes
2. **Latency Degradation** - P95 latency > 500ms for 5 minutes
3. **Security Alert** - Critical CVE detected
4. **Failed Health Check** - `/api/health` returns non-200 for 3 consecutive checks

### Manual Rollback Procedure

```bash
# 1. Revert the deployment
git revert <commit-sha>
git push origin main

# 2. Verify rollback
curl https://devage-api.vercel.app/api/health
# Expected: {"service":"bridge-ops","health":"ok","timestamp":"..."}

# 3. Post-incident
# - Document root cause in .artifacts/incidents/
# - Update this SOP if process failed
```

### Rollback SLA

- **Detection:** < 5 minutes (automated monitoring)
- **Decision:** < 10 minutes (on-call engineer)
- **Execution:** < 15 minutes (automated deployment)
- **Verification:** < 20 minutes (health checks)

**Total:** < 20 minutes from detection to verified rollback

## Monitoring

### Golden Signals

Track these metrics for all deployments:

1. **Latency** - P50, P95, P99 response times
2. **Traffic** - Requests per minute
3. **Errors** - 4xx and 5xx rate
4. **Saturation** - CPU, memory, disk usage

### Alerting Thresholds

- **Warning:** Error rate > 1%
- **Critical:** Error rate > 5%
- **Warning:** P95 latency > 200ms
- **Critical:** P95 latency > 500ms

## References

- Red Team Audit (CU3 Blocker #3)
- SOP v13 §7.2 Golden Signals
- Bridge-Ops Implementation: PR #[TBD]

## Version History

- **v17.2** - 2025-10-26 - Initial canary rollout policy for bridge-ops
