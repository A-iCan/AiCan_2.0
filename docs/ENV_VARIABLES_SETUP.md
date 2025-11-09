# Environment Variables Setup Guide

## Token Usage Matrix

### 1. Browser Relay (Vercel Project - Actions-DOWN Mode)

**Token:** `GH_BUS_TOKEN`  
**Type:** Personal Access Token (PAT) from an **A-iCan** org member  
**Scopes:** `repo` (includes `issues`)  
**Storage:** Vercel Project Environment Variables only  
**Usage:** Posts directly to Team Bus #525 when Actions are disabled

**Required Environment Variables:**
```bash
ACTIONS_DISABLED=true
GH_BUS_TOKEN=<fine-scoped-PAT-from-A-iCan-org-member>
BUS_REPO=A-iCan/AiCan_2.0
BUS_ISSUE=525
RELAY_HMAC_SECRET=<random-32-bytes>
```

### 2. GitHub Actions (When Re-enabled)

**Token:** `secrets.GITHUB_TOKEN`  
**Type:** Built-in GitHub Actions token  
**Scopes:** Workflow-scoped (automatically provided)  
**Storage:** GitHub Secrets (automatic)  
**Usage:** Used by workflows for repository dispatch and issue comments

**Do NOT replace with PAT** - use the built-in token in workflows.

### 3. Local Scripts / CLI (Developers, CU1/CU2)

**Token:** `GH_TOKEN` or `GITHUB_TOKEN`  
**Type:** From `gh auth token` or PAT/App install token  
**Scopes:** `repo` + `workflow` (for Actions contexts)  
**Storage:** Environment variables (local shell)  
**Usage:** Local development scripts, cursor bridge, coordination tools

**Required Environment Variables:**
```bash
export GH_TOKEN=$(gh auth token)
# OR
export GITHUB_TOKEN=<PAT-or-App-install-token>

# Ensure correct org/repo defaults
export OWNER=A-iCan
export REPO=AiCan_2.0
# OR use full repo format
export BUS_REPO=A-iCan/AiCan_2.0
export BUS_ISSUE=525
```

## Organization & Repository Context

**Organization:** `A-iCan` (owner: `A-iCan`)  
**Repository:** `A-iCan/AiCan_2.0`  
**Team Bus Issue:** `#525`

**⚠️ Important:** Always use `A-iCan/AiCan_2.0` format, not personal namespaces.

## Verification Commands

```bash
# Verify CLI authentication
gh auth status

# Verify token scopes
gh auth status --show-token-scopes

# Verify Team Bus access with PAT
gh api repos/A-iCan/AiCan_2.0/issues/525 \
  -H "Authorization: token $GH_BUS_TOKEN" >/dev/null && echo "✅ OK"

# Test posting to Team Bus (dry-run)
curl -sS -X POST \
  -H "Authorization: token $GH_BUS_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  https://api.github.com/repos/A-iCan/AiCan_2.0/issues/525/comments \
  -d '{"body":"test (will delete)"}' | jq .id
```

## Security Checklist

- [ ] All hardcoded tokens removed from codebase
- [ ] Git history cleaned (if tokens were committed)
- [ ] Old tokens revoked in GitHub Settings
- [ ] New tokens created with minimal required scopes
- [ ] Environment variables set in Vercel Dashboard
- [ ] Local scripts use environment variables only

## Files Updated (No Hardcoded Tokens)

✅ `tools/bus_connector.py` - Uses `GH_TOKEN` or `GITHUB_TOKEN` env var  
✅ `tools/post_bus_auto_pure.py` - Uses `GH_TOKEN` or `GITHUB_TOKEN` env var  
✅ `tools/post_bus_auto.js` - Uses `GH_TOKEN` or `GITHUB_TOKEN` env var  
✅ `scripts/coordination_loop_run.sh` - Defaults to `OWNER=A-iCan`  
✅ `scripts/bootstrap_llm_notion_agents.sh` - Defaults to `A-iCan/AiCan_2.0`

## Files Still Need Cleanup

⚠️ `tools/bus_executor.py` - Still has hardcoded token (needs update)  
⚠️ `tools/post_bus_auto.sh` - Still has hardcoded token (needs update)  
⚠️ `tools/AUTOMATION_README.md` - Documentation only (update examples)

---

**Priority:** P0 - Security  
**Correlation ID:** `cg-actions-down-20251108T210200Z-c1a5`  
**Last Updated:** 2025-11-09T07:00:00Z

