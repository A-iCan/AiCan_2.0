# Credential Management Guide

**SOP v25.1 Compliant**  
**Framework:** NNP, F2S2, H0M

## Overview

This guide ensures all agents have secure, prompt-free access to credentials across all environments (local dev, Cloud Run, GitHub Actions, AIS).

## 1. Local Dev & Cursor IDE

### GitHub Token (One-Time Setup)

```bash
# Store token in macOS Keychain/Windows Credential Manager
gh auth login

# Make GH_TOKEN available to scripts
echo 'export GH_TOKEN=$(gh auth token)' >> .env.local
```

### Project Env Loader (direnv)

```bash
# Install direnv
brew install direnv  # or your package manager

# Create .envrc (already created)
echo 'use dotenv .env.local' > .envrc

# Allow direnv
direnv allow
```

Now when you `cd` into the repo (including in Cursor), env vars are auto-injected.

### Standard Environment Variables

```bash
GH_TOKEN=...            # from gh auth token
OWNER=A-iCan
REPO=AiCan_2.0
BUS_REPO=A-iCan/AiCan_2.0
BUS_ISSUE=525
```

## 2. GitHub Actions (CI)

### Built-in Token

- Use `secrets.GITHUB_TOKEN` (built-in, no PAT needed)
- Available after Actions re-enabled

### Third-Party API Creds

Store in **Repo/Org Secrets**:
- `ANTHROPIC_API_KEY`
- `GEMINI_API_KEY`
- `JULES_API_KEY` (if needed)

Reference as `secrets.FOO` in workflows.

**Set secrets:**
```bash
gh secret set ANTHROPIC_API_KEY -R A-iCan/AiCan_2.0 -b"$ANTHROPIC_API_KEY"
gh secret set GEMINI_API_KEY -R A-iCan/AiCan_2.0 -b"$GEMINI_API_KEY"
```

## 3. Google Cloud Run + AIS

### Secret Manager (Not Hardcoded)

1. Create secrets in **Google Secret Manager**
2. Attach to Cloud Run as env vars
3. No credentials in code/images

### Jules Authentication (OAuth2/Service Account)

**Jules does NOT support API keys** - use OAuth2/service accounts.

#### Local/Dev:
```bash
gcloud auth application-default login

# In scripts:
Authorization: Bearer $(gcloud auth application-default print-access-token)
```

#### CI/Cloud Run:
- Attach **service account** to Cloud Run service
- Use ADC (Application Default Credentials) to mint token at runtime
- No prompts, no hardcoded creds

## 4. Browser Relay / Actions-DOWN Fallback

If Actions are disabled, relay expects:

```bash
ACTIONS_DISABLED=true
GH_BUS_TOKEN=<fine-scoped PAT from A-iCan org>
BUS_REPO=A-iCan/AiCan_2.0
BUS_ISSUE=525
RELAY_HMAC_SECRET=<random 32 bytes>
```

**Storage:** Only in hosting platform's secret store (e.g., Cloud Run env from Secret Manager)

## 5. Security Checklist

- ✅ **No hardcoded tokens in code**
- ✅ **Revoke old tokens** when rotating
- ✅ **Minimal scopes** (least privilege)
- ✅ **Verify scopes** before use
- ✅ **Use Secret Manager** for Cloud Run
- ✅ **Use service accounts** for server-to-server Google APIs

## 6. "Never Ask Again" Checklist

### Cursor / Local Scripts
- ✅ Load via `.env.local` + `direnv`
- ✅ Verify: `gh auth status && gh auth status --show-token-scopes`

### GitHub Actions
- ✅ Read from `secrets.*`
- ✅ Don't prompt

### Cloud Run/AIS
- ✅ Bind **service account**
- ✅ No prompts
- ✅ App reads secrets from environment

### Jules Automation
- ✅ Use `Authorization: Bearer <ADC token>`
- ✅ NOT `X-Goog-Api-Key` (API keys not supported)

## Quick Start

### 1. Create `.env.local` (not checked in)

```bash
cat > .env.local <<'EOF'
OWNER=A-iCan
REPO=AiCan_2.0
BUS_REPO=A-iCan/AiCan_2.0
BUS_ISSUE=525
GH_TOKEN=$(gh auth token)
EOF
chmod 600 .env.local
```

### 2. Enable Auto-Load

```bash
echo 'use dotenv .env.local' > .envrc
direnv allow
```

### 3. Cloud Run Setup

- Put third-party secrets in **Secret Manager**
- Mount into Cloud Run as env vars
- Use **service account** on the service

### 4. Jules Setup

**Local/dev:**
```bash
gcloud auth application-default login
# In scripts: Authorization: Bearer $(gcloud auth application-default print-access-token)
```

**CI/Cloud Run:**
- Attach service account
- Use ADC to mint token at runtime

## Verification Commands

```bash
# Verify GitHub auth
gh auth status
gh auth status --show-token-scopes

# Verify direnv
direnv status

# Verify env vars loaded
echo $GH_TOKEN
echo $BUS_REPO

# Verify Google auth (for Jules)
gcloud auth application-default print-access-token
```

## Files Created

- `.env.local` - Local environment variables (NOT committed)
- `.envrc` - direnv configuration (committed)
- `.gitignore` - Should include `.env.local`

## Related Documentation

- `docs/ENV_VARIABLES_SETUP.md` - Environment variable setup guide
- `docs/SECURITY_TOKEN_REVOCATION.md` - Token revocation guide
- `docs/GIT_HISTORY_TOKEN_CLEANUP.md` - Git history cleanup

---

**Last Updated:** 2025-11-09T08:30:00Z  
**Agent:** Cursor User 2  
**SOP Version:** v25.1

