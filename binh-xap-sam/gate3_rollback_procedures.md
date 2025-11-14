# Gate 3 Rollback Procedures

## Quick Rollback (< 5 minutes)

If Gate 3 fails at any point:

```bash
# 1. Stop all operations
trap "kill %%; exit" INT TERM

# 2. Remove production worktree
cd /Users/nguythe/DevAge/projects/AiCan_2.0
git worktree remove prod-e3-gate3 2>/dev/null || true

# 3. Reset to main branch
git reset --hard
git checkout main

# 4. Restart baseline service (if applicable)
# systemctl restart [service_name]

# 5. Verify baseline restored
curl -s https://aican.production.com/api/health

# 6. Post rollback status to Team Bus
gh issue comment 216 --body "Gate 3 Rollback Complete

Worktree removed
Branch reset to main
Production reverted to baseline
Status: Ready for retry or R&D continuation"
```

## Verification After Rollback

```bash
# Confirm baseline is operational
curl -v https://aican.production.com/api/pipeline
# Expected: 200 OK, baseline latency restored

# Confirm no E3 changes remain
git diff | grep -i "connection\|pool\|keepalive"
# Expected: No output (no E3 changes)

# Check git status
git status
# Expected: "nothing to commit, working tree clean"
```

## If Rollback Fails

Contact user immediately via Team Bus:
- Specify what failed
- Provide error messages
- Request manual intervention if needed
- Do NOT attempt automated recovery beyond scope
