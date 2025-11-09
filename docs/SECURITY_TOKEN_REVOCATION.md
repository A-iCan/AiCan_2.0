# P0-SECURITY: Token Revocation Required

## Critical Security Issue

**Multiple files contain hardcoded GitHub Personal Access Token:**

```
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
```

## Affected Files

1. `tools/bus_executor.py` (line 14)
2. `tools/post_bus_auto_pure.py` (line 12)
3. `tools/post_bus_auto.sh` (line 5)
4. `tools/post_bus_auto.js` (line 9)
5. `tools/bus_connector.py` (line 12)
6. `tools/AUTOMATION_README.md` (line 34) - documentation only

## Immediate Actions Required

### 1. Revoke Token (P0 - Do Immediately)

```bash
# Revoke via GitHub UI:
# Settings → Developer settings → Personal access tokens → Revoke

# Or via API (if you have admin access):
curl -X DELETE \
  -H "Authorization: token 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" \
  https://api.github.com/applications/grants/TOKEN_ID
```

### 2. Remove from Codebase

**Option A: Use Environment Variables (Recommended)**

Replace hardcoded tokens with:
```python
import os
GH_TOKEN = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
if not GH_TOKEN:
    raise ValueError("GH_TOKEN or GITHUB_TOKEN environment variable required")
```

**Option B: Remove Files (If Not Needed)**

If these scripts are not actively used:
```bash
git rm tools/bus_executor.py
git rm tools/post_bus_auto_pure.py
git rm tools/post_bus_auto.sh
git rm tools/post_bus_auto.js
git rm tools/bus_connector.py
git commit -m "security: remove scripts with hardcoded tokens"
```

### 3. Remove from Git History (If Token Was Committed)

```bash
# Use git-filter-repo or BFG Repo-Cleaner
# WARNING: This rewrites history - coordinate with team first
git filter-repo --replace-text <(echo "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==>REDACTED")
```

### 4. Audit All Commits

```bash
# Search entire git history for token
git log --all --full-history -p | grep -i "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"
```

## Prevention

1. **Never commit tokens** - Use GitHub Secrets or environment variables
2. **Use pre-commit hooks** to detect tokens before commit
3. **Rotate tokens regularly** (every 90 days)
4. **Use least-privilege tokens** (only required scopes)

## Status

- [ ] Token revoked in GitHub
- [ ] Files updated to use environment variables
- [ ] Git history cleaned (if needed)
- [ ] Team notified
- [ ] New token created (if needed) and stored securely

---

**Priority:** P0 - CRITICAL SECURITY ISSUE  
**Correlation ID:** `cg-actions-down-20251108T210200Z-c1a5`  
**Created:** 2025-11-09T06:30:00Z

