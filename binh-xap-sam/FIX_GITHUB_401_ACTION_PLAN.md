# GitHub 401 Fix Pack — Action Plan

**Status**: Ready for execution
**Date**: 2025-11-01T05:35:00Z
**Blocker**: HTTP 401 on `repository_dispatch` → cannot coordinate via GitHub Issue #216

---

## The Problem

GitHub coordination requires `repository_dispatch` to Issue #216. Both token sources (env var + keyring) are returning **HTTP 401 "Bad credentials"**:

- **PAT (Personal Access Token)**: Invalid/expired/wrong scope
- **GitHub App Install Token**: Missing or not installed/authorized
- **Effect**: Relay API cannot post dispatch events → no team coordination possible

---

## What Stays / What Goes

**KEEP (P0)**: PAT path for local testing (fastest to green).
**INTEGRATE (P0)**: GitHub App install token path for Vercel/production (robust, no PAT rotation).
**OMIT (P2)**: Workflow-to-workflow triggers until auth fixed.

---

## Fix Pack — Executable Scripts

### 1) **Preflight + Dispatch Probe** (`/tmp/fix_github_401.sh`)

Diagnoses token validity, scopes, rate limit, and attempts a dry dispatch to `teano-uTTu-9788/AiCan_2.0/dispatches`.

**Execution**:
```bash
bash /tmp/fix_github_401.sh
```

**Expected output (SUCCESS)**:
```
✅ repository_dispatch accepted (204). Auth is GOOD.
Check workflow: https://github.com/teano-uTTu-9788/AiCan_2.0/actions/...
```

**Expected output (FAILURE)**:
```
❌ Dispatch failed with HTTP 401
== 401 UNAUTHORIZED ==
...
Fix now:
  Option 1) gh auth login && gh auth refresh -s repo,workflow ...
  Option 2) GitHub App token minting ...
  Option 3) Vercel env vars ...
```

---

### 2) **GitHub App Token Minter** (`/tmp/mint_app_install_token.sh`)

Mints a short-lived GitHub App installation token (9 min validity) for programmatic dispatch.

**Setup** (one-time):
```bash
export ORCHESTRATOR_APP_ID=<your-app-id>
export ORCHESTRATOR_PRIVATE_KEY_PEM=./aican-orchestrator.private-key.pem
bash /tmp/mint_app_install_token.sh
```

**Output**:
```
✅ Minted installation token -> .gh_app_token
```

**Use**:
```bash
export GH_APP_INSTALL_TOKEN=$(cat .gh_app_token)
bash /tmp/fix_github_401.sh  # Rerun to verify
```

---

## Execution Paths

### Path A: Quick Local Fix (PAT)

```bash
# Step 1: Refresh PAT
gh auth login
gh auth refresh -h github.com -s repo,workflow

# Step 2: Verify
bash /tmp/fix_github_401.sh
```

**Time**: ~1 min
**Good for**: Local testing
**Caveat**: PAT must be human-managed (rotation, scopes).

---

### Path B: Robust Production Fix (GitHub App)

```bash
# Step 1: Ensure App is installed on org/user
# https://github.com/settings/installations
# Permissions: contents (RW), pull requests (RW), issues (RW)

# Step 2: Mint installation token
export ORCHESTRATOR_APP_ID=...
export ORCHESTRATOR_PRIVATE_KEY_PEM=./aican-orchestrator.private-key.pem
bash /tmp/mint_app_install_token.sh

# Step 3: Verify
export GH_APP_INSTALL_TOKEN=$(cat .gh_app_token)
bash /tmp/fix_github_401.sh
```

**Time**: ~2 min
**Good for**: Vercel/production
**Caveat**: Requires App install + private key file.

---

### Path C: Vercel Server Relay

If using the relay endpoint (POST → `vercel-fn` → GitHub dispatch):

```bash
# Set Vercel project env vars:
# - RELAY_HMAC_SECRET=<your-secret>
# - GITHUB_TOKEN=<valid-pat> or GH_APP_INSTALL_TOKEN=<app-token>

# Deploy:
vercel deploy --prod

# Verify from client:
bash /tmp/fix_github_401.sh
```

---

## Decision Tree

```
Run: bash /tmp/fix_github_401.sh
  ├─ HTTP 204 (SUCCESS)
  │   └─ ✅ Auth fixed. Proceed to canary uploads + coordination.
  │
  └─ HTTP 401 (FAILURE)
      ├─ If PAT available: gh auth login → retry
      ├─ If App installed: bash mint_app_install_token.sh → retry
      └─ If using Vercel: set env vars → redeploy → retry
```

---

## Next Step (CG)

**You run**:
```bash
bash /tmp/fix_github_401.sh
```

**You report**:
- **Success**: "204 accepted"
- **Failure**: Error code + message

**I do**:
- **If 204**: Post coordination ACK to Issue #216 via dispatch + kick 6-video canary.
- **If 401/403**: Provide detailed fix path + retry guidance.

---

## Files Ready

| Script | Purpose | Status |
|--------|---------|--------|
| `/tmp/fix_github_401.sh` | Preflight + dispatch probe | ✅ Ready |
| `/tmp/mint_app_install_token.sh` | GitHub App token minter | ✅ Ready |
| `/tmp/GITHUB_CLI_DIAGNOSTICS_SUMMARY.md` | Full instructions (original) | ✅ Ready |

---

## Summary

**Blocker**: GitHub 401 on coordination dispatch.
**Fix**: 3 runnable scripts for PAT refresh, App token minting, or Vercel env setup.
**Path**: Diagnosis → remediation → verification (all automated).
**Time to green**: ~1–2 minutes.
**Next**: Run preflight, report result. I'll handle dispatch + canary.
