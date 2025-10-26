# Zero-Relay Core-Agent Communication - Reviewer Checklist

## Overview
This PR implements zero-relay core-agent communication with dual authentication (JWT RS256 + HMAC) lanes and activates usage-based monetization via Stripe.

**Correlation ID:** zero-relay-comms-20251026  
**SOP:** v14.0  
**Priority:** P0

---

## 🔒 Security Review

### Authentication & Authorization
- [ ] JWT RS256 public key properly configured in secrets (`SERVICE_JWT_PUBLIC_KEY`)
- [ ] Agent allowlist enforced (`AGENT_ALLOWLIST` contains only: CG, GG, CC, CD)
- [ ] HMAC secret properly configured and never exposed to browser (`BRIDGE_HMAC_SECRET`)
- [ ] Private keys never committed to repository (check git history)
- [ ] Lane separation enforced: JWT for server agents, HMAC for browser agents only

### Path Restrictions
- [ ] File writes restricted to `DevAge/coordination/*` only
- [ ] Forbidden paths enforced: `.github/`, `workflows/`, `secrets/`, `scripts/`
- [ ] No workflow injection possible via PR creation
- [ ] No secrets exposure possible via file writes

### Secrets Management
- [ ] All secrets configured via GitHub Secrets (not environment files)
- [ ] No secrets in source code or comments
- [ ] No secrets in test files or examples
- [ ] Private key generation instructions secure (2048-bit RSA minimum)

---

## ⚙️ Functionality Review

### Dual-Auth Workflow
- [ ] `.github/workflows/bridge_inbox.yml` created with both JWT and HMAC support
- [ ] Workflow triggers on `repository_dispatch` events
- [ ] Workflow has correct permissions (contents: write, pull-requests: write)
- [ ] Error handling present for authentication failures

### Inbox Processor
- [ ] `scripts/process_inbox.js` implements dual authentication correctly
- [ ] JWT verification uses RS256 algorithm only
- [ ] HMAC verification uses constant-time comparison
- [ ] Agent allowlist check enforced for JWT lane
- [ ] Path validation implemented correctly
- [ ] PR creation via GitHub API works
- [ ] AGENT_META gating logic present (dry-run mode enforced)

### JWT Mint Helper
- [ ] `scripts/mint_agent_jwt_dev.py` mints RS256 tokens
- [ ] Token expiration configurable
- [ ] Token payload includes required fields (agent_id, iss, iat, exp, nbf, jti)
- [ ] Public key verification optional but available
- [ ] Development-only (clearly marked)

### Usage Events
- [ ] `scripts/usage_events.py` emits Stripe billing meter events
- [ ] Test mode enforced (uses `STRIPE_TEST_KEY`)
- [ ] Event types properly mapped to meters
- [ ] Customer ID handling correct
- [ ] Metadata extraction from directives works
- [ ] Error handling prevents workflow failure on Stripe errors

### Outbox Writer
- [ ] `scripts/outbox_writer.py` validates message structure
- [ ] Atomic append implemented correctly
- [ ] Event ID generation unique
- [ ] Convenience functions (write_status, write_coordination) work
- [ ] Environment variable support for custom outbox path

### Bridge Daemon
- [ ] `DevAge/bus/bridge_outbox_to_bus.sh` updated with proper paths
- [ ] Uses environment variables with fallbacks
- [ ] Continuous polling with 2-second interval
- [ ] Offset tracking prevents duplicate bridging
- [ ] Metadata annotation (`bridged_from_outbox`, `bridge_ts`) added
- [ ] `scripts/bridge_daemon.service` systemd unit file correct
- [ ] Security hardening options present (NoNewPrivileges, PrivateTmp, etc.)

---

## 📝 Documentation Review

### Setup Documentation
- [ ] `docs/ZERO_RELAY_SETUP.md` created and comprehensive
- [ ] All 6 required secrets documented with examples
- [ ] Key generation instructions correct and secure
- [ ] Setup instructions clear and complete
- [ ] Verification checklist present
- [ ] Security notes prominent and accurate
- [ ] Troubleshooting section helpful

### Code Comments
- [ ] Correlation IDs present in file headers
- [ ] SOP version referenced (v14.0)
- [ ] Security-critical sections well-commented
- [ ] Usage examples in script help text

---

## 🧪 Testing Review

### Acceptance Tests
- [ ] `tests/test_zero_relay_comms.py` created
- [ ] Outbox writer tests present and passing
- [ ] JWT minting/verification tests present
- [ ] Path validation tests present (allowed and forbidden paths)
- [ ] AGENT_META gating tests present
- [ ] Bridge daemon logic tests present
- [ ] Usage event tests present (with mocking)

### Manual Testing Checklist
- [ ] JWT tokens can be minted locally
- [ ] Outbox writer writes messages successfully
- [ ] Bridge daemon picks up messages (if running)
- [ ] Workflow can be triggered manually (`workflow_dispatch`)
- [ ] Path validation rejects forbidden paths
- [ ] Stripe test events can be emitted

---

## 🎯 Acceptance Criteria Verification

From issue requirements:

- [ ] Bridge daemon service file created (`scripts/bridge_daemon.service`)
- [ ] Outbox writer helper created and functional
- [ ] Dual-auth workflow created (`.github/workflows/bridge_inbox.yml`)
- [ ] JWT mint helper created (`scripts/mint_agent_jwt_dev.py`)
- [ ] Usage events emitter created (`scripts/usage_events.py`)
- [ ] Inbox processor created (`scripts/process_inbox.js`)
- [ ] Bridge script updated with correct paths
- [ ] AGENT_META gating logic implemented (dry-run mode)
- [ ] All 6 required secrets documented
- [ ] Acceptance tests created
- [ ] Reviewer checklist created (this document)

### Key Features
- [ ] No user-relay required (messages via outbox → bridge → bus)
- [ ] JWT RS256 lane for server-side agents with allowlist
- [ ] HMAC SHA256 lane for browser/sandbox agents
- [ ] PRs created via `repository_dispatch` with JWT auth
- [ ] Stripe usage events emitted on directive acceptance
- [ ] Browser agents continue using HMAC only

---

## 🚀 Deployment Readiness

### Pre-Deployment
- [ ] All GitHub secrets configured
- [ ] Test mode verified (Stripe test keys only)
- [ ] Auto-merge in dry-run mode (not enabled)
- [ ] Documentation reviewed and accurate

### Post-Deployment Verification
- [ ] Bridge daemon can be started successfully
- [ ] Messages flow from outbox to bus
- [ ] Workflow triggers on repository_dispatch
- [ ] JWT authentication works
- [ ] HMAC authentication works
- [ ] Stripe events appear in dashboard
- [ ] No security violations detected

### Monitoring
- [ ] Plan to monitor bridge daemon uptime
- [ ] Plan to monitor authentication failures
- [ ] Plan to monitor path validation violations
- [ ] Plan to track Stripe usage events

---

## ⚠️ Known Limitations & Future Work

- [ ] Auto-merge kept in dry-run mode (governance approval needed for activation)
- [ ] Stripe in test mode (upgrade to production after Track B validation)
- [ ] Cloud Run deployment omitted (can be added later)
- [ ] Rate limiting not implemented (consider for production)
- [ ] Redis replay protection not implemented (consider for production)

---

## 📋 Final Approval

### Required Sign-offs
- [ ] Security review approved
- [ ] Functionality review approved
- [ ] Documentation review approved
- [ ] Testing review approved
- [ ] SOP compliance verified (v14.0)

### Reviewer Notes
```
[Add any additional comments, concerns, or recommendations here]
```

---

**Reviewer:** ___________________  
**Date:** ___________________  
**Status:** [ ] Approved [ ] Changes Requested [ ] Rejected

---

## References

- Issue: #XXX (Enable zero-relay core-agent comms and activate monetization)
- SOP: v14.0
- Bus Architecture: `DevAge/bus/BUS_ARCHITECTURE_FIX.md`
- Bridge Service: `bridge/README.md`
- Setup Guide: `docs/ZERO_RELAY_SETUP.md`
