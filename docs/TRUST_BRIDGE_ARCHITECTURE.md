# Trust Bridge Architecture

## Overview

The GitHub-native Trusted Bridge replaces the deprecated Vercel-hosted bridge with a secure, minimal infrastructure leveraging GitHub's native features. This architecture implements GG's final recommendations for secure agent coordination through the AiCan-Orchestrator GitHub App.

## Components

### 1. GitHub-Native Bridge

**Purpose:** Centralized, secure communication hub for multi-agent coordination.

**Implementation:**
- **GitHub App:** AiCan-Orchestrator acts as the bridge authority
- **Repository Dispatch Events:** Trigger workflows for agent coordination
- **GitHub Actions Workflows:** Process and route agent messages
- **Secrets Management:** GitHub Secrets stores all sensitive credentials
- **Access Control:** Fine-grained permissions through GitHub App installation

**Benefits:**
- No external infrastructure required
- Built-in authentication and authorization
- Audit logs via GitHub event stream
- Zero-cost hosting for open source

### 2. Dual-Lane Protocol

**Purpose:** Separate authentication mechanisms for different trust levels.

#### Lane 1: Browser Ingests (HMAC)

**Use Case:** Client-side extensions, web interfaces, untrusted sources

**Mechanism:**
- HMAC-SHA256 signatures with shared secret (`BRIDGE_HMAC_SECRET`)
- Payload includes timestamp to prevent replay attacks
- Signature verification before processing any browser-originated request

**Example Flow:**
```
Browser → HMAC(payload + timestamp) → GitHub Actions → Verify → Process
```

**Helper:** `scripts/hmac_helper.py`

#### Lane 2: Server-to-Server (JWT)

**Use Case:** Agent-to-orchestrator, orchestrator-to-agent, trusted components

**Mechanism:**
- JWT tokens signed with private key
- GitHub App authenticates via installation tokens
- Short-lived tokens (configurable expiration)
- Public key verification using `ORCHESTRATOR_PRIVATE_KEY`

**Example Flow:**
```
Agent → Generate JWT → GitHub Actions → Verify JWT → Route to destination
```

**Helper:** `scripts/jwt_helper.py`

## Security Notes

### Authentication Layers

1. **GitHub App Installation:** First layer - only installed repositories can interact
2. **HMAC/JWT Verification:** Second layer - cryptographic proof of authenticity
3. **Permission Scoping:** Third layer - GitHub App permissions limit blast radius

### Secret Management

**Required Environment Variables:**

- `BRIDGE_HMAC_SECRET`: Shared secret for HMAC signatures (browser lane)
- `ORCHESTRATOR_PRIVATE_KEY`: Private key for JWT signing/verification (server lane)
- `GITHUB_APP_ID`: AiCan-Orchestrator GitHub App identifier
- `GITHUB_APP_INSTALLATION_ID`: Installation ID for target repository

**Storage:**
- GitHub Secrets (production)
- Local `.env` file (development, not committed)

### Threat Model

**Mitigated Risks:**
- ✅ Unauthorized agent messages (HMAC/JWT verification)
- ✅ Replay attacks (timestamp validation, JWT expiration)
- ✅ Man-in-the-middle (HTTPS enforced by GitHub)
- ✅ Credential exposure (GitHub Secrets, no hardcoded keys)

**Remaining Risks:**
- ⚠️ Compromised GitHub App credentials (rotate immediately if detected)
- ⚠️ Side-channel timing attacks (use constant-time comparison for HMAC)

## Integration Checklist

### Phase 1: Setup (Current)
- [x] Document architecture in `docs/TRUST_BRIDGE_ARCHITECTURE.md`
- [x] Create HMAC helper in `scripts/hmac_helper.py`
- [x] Create JWT helper in `scripts/jwt_helper.py`
- [ ] Add PyJWT to `requirements.txt`
- [ ] Create tests for HMAC/JWT helpers

### Phase 2: GitHub App Configuration
- [ ] Register AiCan-Orchestrator GitHub App
- [ ] Configure permissions (contents: read, actions: write, metadata: read)
- [ ] Install app on target repositories
- [ ] Generate and securely store private key
- [ ] Set up GitHub Secrets for all repositories

### Phase 3: Workflow Implementation
- [ ] Create `.github/workflows/bridge-ingest-browser.yml` (HMAC lane)
- [ ] Create `.github/workflows/bridge-ingest-server.yml` (JWT lane)
- [ ] Implement message routing logic
- [ ] Add audit logging for all bridge transactions
- [ ] Set up monitoring and alerting

### Phase 4: Migration
- [ ] Run dual-stack (GitHub + Vercel) for validation period
- [ ] Migrate browser clients to HMAC authentication
- [ ] Migrate server agents to JWT authentication
- [ ] Verify zero regressions in production
- [ ] Decommission Vercel bridge (see `serverless/vercel_bridge_deprecated.md`)

### Phase 5: Hardening
- [ ] Implement rate limiting per source
- [ ] Add automated secret rotation
- [ ] Set up anomaly detection for usage patterns
- [ ] Document incident response procedures
- [ ] Conduct security review and penetration testing

## Rollout Steps

### Pre-Rollout
1. Review architecture with security team
2. Set up monitoring dashboards
3. Prepare rollback procedures
4. Communicate timeline to stakeholders

### Rollout
1. **Week 1:** Deploy GitHub App, configure secrets
2. **Week 2:** Deploy workflows to staging, validate with test traffic
3. **Week 3:** Enable dual-stack in production, route 10% traffic to GitHub bridge
4. **Week 4:** Ramp to 50% traffic, monitor error rates
5. **Week 5:** Ramp to 100% traffic
6. **Week 6:** Decommission Vercel bridge after 7-day observation period

### Post-Rollout
1. Monitor metrics (latency, error rate, throughput) for 30 days
2. Collect feedback from agent developers
3. Document lessons learned
4. Plan next iteration (e.g., multi-region support, caching)

## References

- [GitHub Apps Documentation](https://docs.github.com/en/apps)
- [Repository Dispatch Events](https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#repository_dispatch)
- [GitHub Actions Security Best Practices](https://docs.github.com/en/actions/security-guides/security-hardening-for-github-actions)
- HMAC Helper: `scripts/hmac_helper.py`
- JWT Helper: `scripts/jwt_helper.py`
- Deprecation Notice: `serverless/vercel_bridge_deprecated.md`

## Support

For questions or issues:
1. Check GitHub Actions workflow logs
2. Verify secrets are configured correctly
3. Test helpers locally with `pytest scripts/`
4. Consult this architecture document
5. Escalate to security team if authentication failures persist

---

**Last Updated:** 2025-10-26  
**Status:** Implementation Phase 1 (Setup)  
**Owner:** Operations Team (Track B Monetization Priority)
