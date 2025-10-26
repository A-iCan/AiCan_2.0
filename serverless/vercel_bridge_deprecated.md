# Vercel Bridge Deprecation Notice

**Status:** DEPRECATED  
**Effective Date:** 2025-10-26  
**Decommission Target:** 2025-12-01  
**Replacement:** GitHub-Native Trust Bridge

---

## Summary

The Vercel-hosted bridge infrastructure is being deprecated in favor of a GitHub-native Trust Bridge architecture. This change eliminates external dependencies, reduces operational costs, and improves security through GitHub's built-in authentication and authorization mechanisms.

## Why This Change?

### Problems with Vercel Bridge
- **External Dependency:** Requires maintaining separate Vercel deployment
- **Cost:** Incurs serverless function invocation costs at scale
- **Complexity:** Additional configuration, monitoring, and maintenance overhead
- **Security:** Separate authentication layer from GitHub workflows
- **Latency:** Extra network hop for agent coordination

### Benefits of GitHub-Native Bridge
- **Zero External Infrastructure:** Everything runs on GitHub
- **No Cost:** Free for open source, included in GitHub pricing for private repos
- **Built-in Auth:** GitHub App permissions and installation tokens
- **Audit Trail:** Native GitHub event logs
- **Lower Latency:** Direct workflow triggers via repository dispatch
- **Simplified Ops:** One less system to monitor and maintain

## Migration Path

### Current Vercel Endpoints

The following Vercel endpoints are deprecated:

```
https://devage-api.vercel.app/api/h0m_gate.js
https://devage-api.vercel.app/api/heartbeat.js
https://devage-api.vercel.app/api/privacy.js
https://devage-api.vercel.app/api/verify-license.js
```

### Replacement Architecture

See `docs/TRUST_BRIDGE_ARCHITECTURE.md` for complete details.

**Summary:**
- **Browser Lane (HMAC):** GitHub Actions workflows verify HMAC signatures
- **Server Lane (JWT):** GitHub App installation tokens + JWT for agent auth
- **Helpers:** `scripts/hmac_helper.py` and `scripts/jwt_helper.py`

## Shutdown Steps

### Phase 1: Dual-Stack (Current → 2025-11-15)
1. Deploy GitHub-native bridge workflows
2. Route 10% of traffic to GitHub bridge for validation
3. Monitor for errors and performance issues
4. Gradually ramp to 100% over 2 weeks

### Phase 2: Vercel Read-Only (2025-11-15 → 2025-12-01)
1. Switch Vercel endpoints to return HTTP 410 Gone with migration instructions
2. Log all incoming requests for stragglers
3. Notify remaining clients to migrate

### Phase 3: Complete Shutdown (2025-12-01)
1. Delete Vercel project
2. Remove DNS records pointing to Vercel
3. Archive `serverless/` directory (keep for reference)
4. Update all documentation to remove Vercel references

## Action Items

### For Agent Developers
- [ ] Review Trust Bridge architecture: `docs/TRUST_BRIDGE_ARCHITECTURE.md`
- [ ] Update agent code to use new authentication (HMAC or JWT)
- [ ] Test against GitHub-native bridge in staging
- [ ] Monitor for authentication errors after migration
- [ ] Remove Vercel endpoint references from code

### For Operations Team
- [ ] Set up GitHub App (AiCan-Orchestrator)
- [ ] Configure GitHub Secrets in all repositories
- [ ] Deploy bridge workflows: `.github/workflows/bridge-*.yml`
- [ ] Set up monitoring dashboards for bridge traffic
- [ ] Create rollback procedures
- [ ] Schedule Vercel project deletion

### For Security Team
- [ ] Review Trust Bridge security model
- [ ] Verify HMAC/JWT implementations
- [ ] Audit GitHub App permissions
- [ ] Set up alerts for authentication failures
- [ ] Plan secret rotation procedures

## Support During Migration

### Timeline
- **2025-10-26:** Deprecation announced, GitHub bridge available
- **2025-11-01:** Dual-stack mode enabled
- **2025-11-15:** Vercel bridge read-only (HTTP 410)
- **2025-12-01:** Vercel bridge fully decommissioned

### Getting Help
- **Documentation:** `docs/TRUST_BRIDGE_ARCHITECTURE.md`
- **GitHub Issues:** Tag with `bridge-migration` label
- **Slack:** #trust-bridge-migration channel (if applicable)
- **Email:** ops-team@example.com (replace with actual contact)

### Testing
Use the helper scripts to test authentication locally:

```bash
# Test HMAC signing
export BRIDGE_HMAC_SECRET="your-test-secret"
python scripts/hmac_helper.py

# Test JWT creation
export ORCHESTRATOR_PRIVATE_KEY="your-test-key"
python scripts/jwt_helper.py
```

## Archival

After decommission, the following will be preserved for reference:

- `serverless/` directory (archived, read-only)
- Vercel deployment logs (exported to GitHub Issues)
- Configuration documentation (moved to `docs/archive/`)
- Migration notes and lessons learned

## References

- **Architecture:** `docs/TRUST_BRIDGE_ARCHITECTURE.md`
- **HMAC Helper:** `scripts/hmac_helper.py`
- **JWT Helper:** `scripts/jwt_helper.py`
- **GitHub Apps:** https://docs.github.com/en/apps
- **Repository Dispatch:** https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#repository_dispatch

---

**Questions?** Open an issue with the `bridge-migration` label or consult the Trust Bridge architecture documentation.
