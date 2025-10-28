# GitHub App Setup for Bridge Publisher

This document explains how the Bridge Outbox Publisher workflow uses the existing **AiCan-Orchestrator** GitHub App to mint ephemeral installation tokens.

## Quick Start

**Good news!** Your project already has the GitHub App infrastructure set up! 

The workflow uses existing secrets:
- ✅ `ORCHESTRATOR_APP_ID` (already configured)
- ✅ `ORCHESTRATOR_PRIVATE_KEY` (already configured)

## How It Works

### 1. Token Minting

The workflow uses the existing `DevAge/scripts/github_app_token.js` script which:
- Creates a JWT from the App ID and private key
- Discovers the installation ID for the repository
- Mints an ephemeral installation token (expires in 1 hour)
- Exports the token to `GITHUB_APP_TOKEN` env var

### 2. Publisher Flow

```
1. GitHub Actions workflow triggered (schedule or manual)
   ↓
2. Node.js script mints App installation token
   ↓
3. Token exported as GITHUB_APP_TOKEN (ephemeral, 1 hour)
   ↓
4. Publisher runs: outbox → inbox with HMAC signing
   ↓
5. Git push to bridge-inbox using App token
   ↓
6. Token expires automatically
```

## Security Improvements vs. PAT

| Aspect | PAT (Previous) | App Token (Current) |
|--------|---------------|---------------------|
| **Lifetime** | Forever (until regenerated) | 1 hour (auto-expire) |
| **Permissions** | All user permissions | Scoped to App permissions |
| **Audit trail** | Attributed to user | Attributed to App |
| **Rotation** | Manual | Automatic (every run) |
| **Revocation** | Regenerate PAT | Revoke App install |

## Verify Configuration

Check that the AiCan-Orchestrator App is properly configured:

### 1. App Installation

```bash
# Check if App is installed on your repo
gh api /repos/teano-uTTu-9788/AiCan_2.0/installation
```

### 2. App Permissions

Ensure these are enabled:
- ✅ **Contents**: Read & Write
- ✅ **Pull requests**: Read & Write
- ✅ **Checks**: Read

### 3. Secrets Configured

```bash
# List secrets (won't show values)
gh secret list --repo teano-uTTu-9788/AiCan_2.0 | grep ORCHESTRATOR
```

Expected output:
```
ORCHESTRATOR_APP_ID       Updated YYYY-MM-DD
ORCHESTRATOR_PRIVATE_KEY  Updated YYYY-MM-DD
```

## Testing the Workflow

### Trigger Manually

```bash
# Run the App token workflow
gh workflow run "Bridge Outbox Publisher (App Token)"

# Watch the run
gh run watch

# Check recent runs
gh run list --workflow="Bridge Outbox Publisher (App Token)" --limit 3
```

### What to Look For

In the workflow logs, verify:

1. ✅ **"Generate installation token"** step succeeds
2. ✅ **"Minted GitHub App installation token"** message appears
3. ✅ **"Materialize directives"** runs
4. ✅ **"Commit & push"** succeeds
5. ✅ Commits appear on `bridge-inbox` branch

## Troubleshooting

### Error: "Missing env: ORCHESTRATOR_APP_ID / ORCHESTRATOR_PRIVATE_KEY"

**Cause**: Secrets not configured  
**Fix**: The secrets should already exist. Verify with:
```bash
gh secret list --repo teano-uTTu-9788/AiCan_2.0 | grep ORCHESTRATOR
```

### Error: "Failed to get installation id: 404"

**Cause**: App not installed on repository  
**Fix**: Go to https://github.com/settings/installations and ensure `teano-uTTu-9788/AiCan_2.0` is in the access list

### Error: "Failed to get installation id: 401"

**Cause**: Invalid App credentials  
**Fix**: Check that:
- `ORCHESTRATOR_APP_ID` matches your App ID
- `ORCHESTRATOR_PRIVATE_KEY` is the complete PEM file

### Error: "git push failed"

**Cause**: App lacks write permissions  
**Fix**: Update App permissions at https://github.com/settings/apps to include "Contents: Write"

## Comparison: Original vs. App Token Workflow

### Original (PR #206)
```yaml
name: Bridge Outbox Publisher
env:
  BRIDGE_PUSH_TOKEN: ${{ secrets.BRIDGE_PUSH_TOKEN }}
```

### App Token (This Version)
```yaml
name: Bridge Outbox Publisher (App Token)
# Uses existing AiCan-Orchestrator App
- Run: node DevAge/scripts/github_app_token.js
- Token: Ephemeral (1 hour), auto-rotates
```

## Related Documentation

- [GitHub App Installation Guide](./GITHUB_APP_INSTALLATION.md) - Full setup guide
- [GitHub App & Trusted Bridge](./GITHUB_APP_AND_TRUSTED_BRIDGE.md) - Architecture overview
- [GitHub Apps Documentation](https://docs.github.com/en/apps) - Official docs

## Migration Path

1. ✅ **Current**: Original publisher uses `BRIDGE_PUSH_TOKEN`
2. ⏳ **Testing**: App token workflow (this PR)
3. 🎯 **Production**: After validation, replace original with App token

**Recommendation**: Run both workflows in parallel for transition period, then disable original.

---

*Last Updated: October 28, 2025*  
*Workflow: `.github/workflows/publisher_with_app_token.yml`*  
*Script: `DevAge/scripts/github_app_token.js`*
