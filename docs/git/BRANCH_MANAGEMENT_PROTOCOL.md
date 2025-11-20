<!-- # Branch Management Protocol - Preventing Duplicate Work

**Version:** 1.0.0
**Last Updated:** 2025-11-16
**Status:** MANDATORY

---

## Critical Lesson Learned (2025-11-16)

### The Duplicate Work Incident

**What Happened:**
- Target branch `claude/fix-p0-bxs-integration-01Xvb17BPhbuG3VJEUXdvuXB` had commit `9abe7052f` (PR #2296) already merged
- New work was committed to a different branch (`fix/p0-bxs-integration-20251116205933`) with commit `5f5af4b36`
- When trying to create a PR, GitHub said "nothing to compare" because the target branch was already merged
- Result: Wasted effort, confusion, and need to force-push or create new branch

**Root Cause:**
1. Did not check if target branch already existed and was merged
2. Did not run pre-work verification before starting
3. Did not verify git state at session start
4. Created new branch without checking existing branch status

**Impact:**
- Time wasted on duplicate work
- Risk of overwriting previous work
- Confusion about what work was actually needed
- Need for additional verification steps

---

## MANDATORY Pre-Work Checklist

**BEFORE STARTING ANY DEVELOPMENT WORK:**

### ✅ Step 1: Run Pre-Work Guard

```bash
# ALWAYS run this first!
./scripts/pre_work_guard.sh <target-branch-name>
```

This script will:
- Check if branch exists locally and remotely
- Detect if commits are already merged
- Find associated merged PRs
- Provide specific recommendations

**Exit codes:**
- `0` - Safe to proceed
- `1` - Error, cannot proceed
- `2` - Warning (already merged), review before proceeding

### ✅ Step 2: Verify Git State

```bash
# Check current branch
git branch --show-current

# Check remote branches
git branch -r | grep <your-target-branch>

# Check recent commits
git log --oneline -10

# Check for uncommitted changes
git status
```

### ✅ Step 3: Check for Existing PRs

```bash
# Search for PRs related to your work
gh pr list --state all --search "<branch-name>" --json number,title,state,mergedAt

# Check specific PR numbers found in commit messages
git log --all --oneline --grep="<PR-number>"
```

### ✅ Step 4: Understand the Directive

**Critical Questions:**
1. Does the directive specify a branch name?
2. Has this branch been used before?
3. Is this a continuation of previous work or net-new work?
4. Should I create a new branch or use the specified one?

**If directive specifies a branch:**
- Run pre-work guard FIRST
- Check if branch exists and is merged
- If merged, create NEW branch with different name UNLESS you're explicitly adding to merged work

---

## Branch Naming Conventions

### Claude Code Branches

**Format:** `claude/<description>-<session-id>`

**Requirements:**
- Must start with `claude/`
- Description: lowercase, hyphen-separated (e.g., `fix-p0-bxs-integration`)
- Session ID: 28+ alphanumeric characters (provided by system)

**Examples:**
```
✅ CORRECT: claude/fix-p0-bxs-integration-01Xvb17BPhbuG3VJEUXdvuXB
✅ CORRECT: claude/add-deployment-docs-28abc123def456ghi789jkl
❌ WRONG: claude/fix-p0-bxs  (missing session ID)
❌ WRONG: fix-p0-bxs-integration-01Xvb17BPhbuG3VJEUXdvuXB  (missing claude/ prefix)
```

### Feature/Fix Branches

**Format:** `<type>/<description>-<timestamp>`

**Types:**
- `feature/` - New features
- `fix/` - Bug fixes
- `refactor/` - Code refactoring
- `docs/` - Documentation
- `chore/` - Maintenance tasks

**Examples:**
```
✅ feature/bxs-agent-implementation-20251116
✅ fix/p0-dependency-hardening-20251116205933
✅ docs/add-branch-management-protocol-20251116
```

---

## Handling Already-Merged Branches

### Scenario 1: Branch Already Merged, New Work Needed

**Situation:** Target branch was merged via PR #X, but you have ADDITIONAL work to add.

**Solution:**
```bash
# Create a NEW branch based on the merged branch name
NEW_BRANCH="${TARGET_BRANCH}-v2-$(date +%Y%m%d)"
git checkout -b "$NEW_BRANCH"

# Do your work...

# Push and create PR
git push -u origin "$NEW_BRANCH"
gh pr create --title "..." --body "Continuation of PR #X with additional work: ..."
```

### Scenario 2: Branch Exists, Work is Duplicate

**Situation:** Target branch exists and the work you were about to do is already done.

**Solution:**
```bash
# Verify the work is truly done
git checkout "$TARGET_BRANCH"
git pull origin "$TARGET_BRANCH"

# Check commit messages and diff
git log --oneline -10
git diff HEAD~5..HEAD

# If work is done, STOP and report
echo "Work already completed in commit $(git rev-parse HEAD)"
```

### Scenario 3: Force-Push Required (DANGEROUS)

**Situation:** You have meaningful NEW work that should replace the existing branch content.

**Requirements (ALL must be true):**
- [ ] New work is NOT duplicate of merged PR
- [ ] Coordinated with team
- [ ] Understand you're rewriting history
- [ ] Have backup of current branch state

**Solution:**
```bash
# BACKUP first!
git checkout "$TARGET_BRANCH"
git branch "${TARGET_BRANCH}-backup-$(date +%Y%m%d%H%M%S)"

# Force-push new work
git checkout "$YOUR_BRANCH"
git push --force-with-lease origin "$TARGET_BRANCH:$TARGET_BRANCH"

# Verify
git push -u origin "$TARGET_BRANCH"
```

---

## Git Push Protocol

### Standard Push

```bash
# First push of new branch
git push -u origin <branch-name>

# Subsequent pushes
git push
```

### Retry Logic for Network Failures

```bash
#!/bin/bash
# Exponential backoff retry for git push

MAX_RETRIES=4
RETRY_COUNT=0
SLEEP_TIME=2

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if git push -u origin <branch-name>; then
        echo "✅ Push successful"
        exit 0
    else
        RETRY_COUNT=$((RETRY_COUNT + 1))
        if [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
            echo "⚠ Push failed, retrying in ${SLEEP_TIME}s (attempt $((RETRY_COUNT + 1))/$MAX_RETRIES)..."
            sleep $SLEEP_TIME
            SLEEP_TIME=$((SLEEP_TIME * 2))
        fi
    fi
done

echo "❌ Push failed after $MAX_RETRIES attempts"
exit 1
```

### Force Push (Use with Extreme Caution)

```bash
# ONLY use force-with-lease (safer than --force)
git push --force-with-lease origin <branch-name>

# NEVER use --force on main/master branches
# ALWAYS coordinate with team before force-pushing shared branches
```

---

## Pull Request Creation Protocol

### Pre-PR Checklist

**Before creating a PR:**

1. **Verify Branch is Not Merged:**
   ```bash
   gh pr list --state merged --head <your-branch>
   ```
   If any PRs found, review them to ensure you're not duplicating work.

2. **Verify Commits are New:**
   ```bash
   git log --oneline <base-branch>..<your-branch>
   ```
   Should show your commits. If empty, you're trying to PR already-merged work.

3. **Verify Changes Exist:**
   ```bash
   git diff --stat <base-branch>..<your-branch>
   ```
   Should show file changes. If empty, GitHub will say "nothing to compare".

4. **Run Tests:**
   ```bash
   pytest tests/
   python scripts/verify_claim.py <relevant-test>
   ```

### Creating the PR

```bash
# Standard PR creation
gh pr create \
  --title "<type>(<scope>): <description>" \
  --body "<detailed-description>" \
  --label "<priority>" \
  --assignee "@me"

# With auto-merge (if approved)
gh pr create \
  --title "..." \
  --body "..." \
  --auto
```

### Handling "Nothing to Compare" Error

**Error Message:** "There isn't anything to compare. main is up to date with all commits from your-branch."

**Diagnosis:**
```bash
# Check if your branch is ancestor of main
git merge-base --is-ancestor <your-branch> <main-branch>

# Exit code 0 = already merged
# Exit code 1 = not merged (new commits)
```

**Solutions:**

1. **If Work is Already Merged:**
   - Stop and verify work is done
   - Create new branch if you have ADDITIONAL work

2. **If You're on Wrong Branch:**
   - Switch to correct branch with new commits
   - Verify branch with `git diff main..<your-branch>`

3. **If Branch Name is Wrong:**
   - Create new branch from your current commit
   - Push with correct name

---

## Guardrails & Automation

### 1. GitHub Actions - Branch Guard

**Location:** `.github/workflows/branch-guard.yml`

**Checks:**
- Detects already-merged branches
- Validates branch naming conventions
- Checks for conflicting PRs
- Verifies meaningful changes in PR

### 2. Pre-Work Guard Script

**Location:** `scripts/pre_work_guard.sh`

**Usage:**
```bash
./scripts/pre_work_guard.sh <target-branch-name>
```

**Checks:**
- Branch existence (local + remote)
- Merge status
- Associated PRs
- Git state (working tree, current branch)
- Provides specific recommendations

### 3. Git Hooks (Future Enhancement)

**Planned:**
- `pre-push` hook to prevent force-push to main
- `pre-commit` hook to validate commit message format
- `post-checkout` hook to run pre-work guard automatically

---

## Troubleshooting Common Issues

### Issue 1: "Nothing to Compare" on PR Creation

**Symptom:** GitHub says no changes between branches

**Diagnosis:**
```bash
git diff --stat <base>..<head>
```

**Fix:** See "Handling 'Nothing to Compare' Error" section above

### Issue 2: "Everything Up-to-Date" on Push

**Symptom:** Git says push is up-to-date but branch doesn't have your commits

**Diagnosis:**
```bash
git log --oneline origin/<branch>..<local-branch>
```

**Fix:**
```bash
# Verify you're pushing to correct branch
git push -u origin <correct-branch-name>

# Or force-push if you're certain (use with caution)
git push --force-with-lease origin <branch-name>
```

### Issue 3: Diverged Branches

**Symptom:** Local and remote branches have different commits

**Diagnosis:**
```bash
git log --oneline --graph --all --decorate | head -20
```

**Fix:**
```bash
# Rebase (preferred if no force-push needed)
git checkout <branch>
git pull --rebase origin <branch>

# OR force-push if you're certain your local is correct
git push --force-with-lease origin <branch>
```

### Issue 4: Duplicate Work Detected

**Symptom:** Pre-work guard warns of already-merged branch

**Fix:**
1. Review merged PR to see what was done
2. If work is done, stop
3. If you have NEW work, create new branch with different name
4. Document relationship to previous PR in new PR description

---

## Emergency Procedures

### Undo Force-Push

```bash
# Find the previous commit
git reflog

# Reset to it
git reset --hard <commit-before-force-push>

# Force-push again to restore
git push --force origin <branch>
```

### Recover Lost Commits

```bash
# Find lost commit in reflog
git reflog | grep <description>

# Create new branch from lost commit
git checkout -b recovery/<description> <commit-hash>
```

### Contact for Help

- Post in Team Bus (Issue #216)
- Tag @GG for strategic guidance
- Use `git status` and `git log` output in requests

---

## Appendix: Git Command Reference

### Essential Commands

```bash
# Branch management
git branch -a                    # List all branches
git checkout -b <name>           # Create and switch to new branch
git branch -d <name>             # Delete local branch
git push origin --delete <name>  # Delete remote branch

# Inspection
git status                       # Working tree status
git log --oneline -10            # Recent commits
git show <commit>                # Show commit details
git diff <branch1>..<branch2>    # Compare branches

# Remote operations
git fetch origin                 # Fetch remote updates
git pull origin <branch>         # Fetch and merge
git push -u origin <branch>      # Push and set upstream

# Danger zone
git reset --hard <commit>        # DESTRUCTIVE: Reset to commit
git push --force-with-lease      # Force push (safer)
git reflog                       # View operation history
```

### Debugging Commands

```bash
# Find merge base
git merge-base <branch1> <branch2>

# Check if commit is ancestor
git merge-base --is-ancestor <commit> <branch>

# Show branch relationships
git log --oneline --graph --all --decorate

# Find commits not in main
git log --oneline main..<branch>

# Find when file was changed
git log --oneline -- <file-path>
```

---

## Changelog

### 2025-11-16: Initial Version
- Created based on duplicate work incident
- Added pre-work guard script
- Added branch guard GitHub Action
- Documented all protocols and guardrails

---

**REMEMBER:** Always run `./scripts/pre_work_guard.sh <target-branch>` BEFORE starting work!
