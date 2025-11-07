# Retroactive PR Creation for Jules Sessions

**Purpose:** Create PRs for existing Jules sessions that were completed before AUTO_CREATE_PR was enabled.

**Date:** 2025-11-07  
**Correlation ID:** `cursor-1-jules-retroactive-pr-guide-20251107T133000Z`  
**SOP:** v24.1

---

## Problem

Many Jules sessions were created **before** `AUTO_CREATE_PR` mode was enabled. These sessions:
- ✅ Completed successfully
- ❌ Don't have PRs created automatically
- ❌ Require manual PR creation

---

## Solution Options

### Option 1: Manual PR Creation (Recommended)

**If Jules created a branch:**
1. Check Jules UI: https://jules.google.com
2. Find completed session
3. Check if branch was created
4. Create PR manually from branch

**Steps:**
```bash
# List branches created by Jules
gh pr list --repo A-iCan/AiCan_2.0 --author app/google-labs-jules

# Or check all branches
gh api repos/A-iCan/AiCan_2.0/branches | jq '.[] | select(.name | contains("jules"))'

# Create PR from branch
gh pr create --repo A-iCan/AiCan_2.0 \
  --head jules/session-12345 \
  --base main \
  --title "Jules Session 12345" \
  --label jules --label jules-bot
```

---

### Option 2: Automated Branch Detection (Recommended for Many Branches)

**Script:** `scripts/create_prs_from_jules_branches.py`

**Features:**
- Automatically finds all Jules branches in repository
- Checks if PRs already exist
- Creates PRs for branches without PRs
- Supports auto-merge

**Usage:**
```bash
# Dry run (see what would be created)
python3 scripts/create_prs_from_jules_branches.py \
  --repo A-iCan/AiCan_2.0 \
  --dry-run

# Create PRs for all Jules branches
python3 scripts/create_prs_from_jules_branches.py \
  --repo A-iCan/AiCan_2.0 \
  --auto-merge
```

**What it does:**
1. Fetches all branches from GitHub
2. Identifies Jules branches (contains "jules", "session-", etc.)
3. Checks if each branch has a PR
4. Creates PRs for branches without PRs
5. Optionally enables auto-merge

---

### Option 3: Automated Script (Limited Support)

**Script:** `scripts/create_prs_from_jules_sessions.py`

**Limitations:**
- Jules API might not expose branch information for completed sessions
- PR creation depends on Jules creating branches (not guaranteed)
- Some sessions might not have actionable code changes

**Usage:**
```bash
# Create file with session IDs (one per line)
cat > jules_session_ids.txt << 'EOF'
1234567890123456789
9876543210987654321
EOF

# Run script
python3 scripts/create_prs_from_jules_sessions.py \
  --sessions jules_session_ids.txt \
  --repo A-iCan/AiCan_2.0 \
  --auto-merge
```

---

### Option 3: Jules API Check (Future)

**If Jules API supports it:**
- Check if session has PR: `GET /sessions/{id}`
- Create PR retroactively: `POST /sessions/{id}/create-pr`
- Enable auto-merge: `PATCH /sessions/{id}/pr/{pr_number}`

**Current Status:** ⚠️ **NOT SUPPORTED** - Jules API doesn't expose these endpoints yet

---

## Finding Completed Sessions

### Method 1: Jules UI

1. Go to https://jules.google.com
2. Filter by repository: `A-iCan/AiCan_2.0`
3. Look for sessions with state: `COMPLETED` or `DONE`
4. Check if PR exists (might show in UI)

### Method 2: GitHub PRs

```bash
# List all Jules PRs
gh pr list --repo A-iCan/AiCan_2.0 --author app/google-labs-jules --state all

# Check for sessions without PRs
# (Compare Jules session IDs with PR titles/bodies)
```

### Method 3: Session History

If you have session IDs saved:
```bash
# Check session status
python3 << 'PYTHON'
from aican.agents.jules_integration import JulesClient
import os

client = JulesClient(api_key=os.getenv('JULES_API_KEY'))
session_data = client.get_session_status('SESSION_ID_HERE')
print(json.dumps(session_data, indent=2))
PYTHON
```

---

## Recommended Workflow

### For Future Sessions

✅ **Use AUTO_CREATE_PR mode** (now enabled by default):
- All new Jules tasks will auto-create PRs
- No manual intervention needed

### For Existing Sessions

1. **Check Jules UI** for completed sessions
2. **Identify sessions without PRs**:
   - State: `COMPLETED`
   - No PR link in UI
   - No branch created (or branch exists but no PR)
3. **Create PRs manually**:
   - If branch exists: Create PR from branch
   - If no branch: Check session results, create PR with changes
4. **Enable auto-merge** if CI/CD passes:
   ```bash
   gh pr merge PR_NUMBER --auto --squash --repo A-iCan/AiCan_2.0
   ```

---

## Batch Processing

**If you have many sessions:**

```bash
# 1. Export session IDs from Jules UI (manual)
# Save to: jules_completed_sessions.txt

# 2. Check each session
python3 scripts/create_prs_from_jules_sessions.py \
  --sessions jules_completed_sessions.txt \
  --repo A-iCan/AiCan_2.0

# 3. Review results
cat jules_retroactive_prs_*.json | jq '.summary'
```

---

## Limitations

⚠️ **Known Limitations:**

1. **Jules API doesn't support retroactive PR creation**
   - No API endpoint to create PRs from completed sessions
   - Must rely on branches created by Jules

2. **Not all sessions create branches**
   - Some sessions might only analyze code
   - Some sessions might fail before creating branches

3. **Session data might not include PR info**
   - Jules API response might not expose branch/PR information
   - Need to check GitHub directly

---

## Alternative: Re-dispatch Critical Tasks

**If session is important but has no PR:**

1. **Re-dispatch with AUTO_CREATE_PR**:
   ```bash
   python3 scripts/dispatch_jules_auto_pr.py \
     --repo A-iCan/AiCan_2.0 \
     --branch main \
     --tasks critical_tasks.json
   ```

2. **This will create new session with auto-PR enabled**

---

## Summary

**For Previous Sessions:**
- ⚠️ **Limited automation** - Jules API doesn't support retroactive PR creation
- ✅ **Manual PR creation** - Check Jules UI, create PRs from branches
- ✅ **Script available** - `scripts/create_prs_from_jules_sessions.py` (limited support)

**For Future Sessions:**
- ✅ **AUTO_CREATE_PR enabled** - All new tasks will auto-create PRs
- ✅ **No manual intervention** - PRs created automatically when sessions complete

---

**Document Created:** 2025-11-07T13:30:00Z  
**Correlation ID:** `cursor-1-jules-retroactive-pr-guide-20251107T133000Z`  
**SOP Version:** v24.1

