# Repository Migration Checklist

**Date:** 2025-11-23  
**Status:** READY TO EXECUTE

---

## Pre-Migration Verification

- [x] Migration plan created (`REPO_MIGRATION_PLAN_20251123.md`)
- [x] Migration script created (`MIGRATION_COMMANDS.sh`)
- [x] GitHub Actions workflow created (`.github/workflows/mergeproof_ci.yml`)
- [ ] **Secrets check completed** (run below)
- [ ] **Personal GitHub username confirmed**
- [ ] **New repo name decided**

### Run Secrets Check

```bash
cd /Users/nguythe/DevAge

# Check for GitHub tokens
git log --all -G 'ghp_' --oneline | head -10

# Check for GITHUB_TOKEN strings
git log --all -G 'GITHUB_TOKEN' --oneline | head -10

# If any found, review and clean before migrating
```

---

## Migration Execution Steps

### Step 1: Update Migration Script Configuration

Edit `DevAge/ops/MIGRATION_COMMANDS.sh`:

```bash
PERSONAL_USERNAME="your-github-username"  # UPDATE THIS
NEW_REPO_NAME="AiCan_2.0"                 # UPDATE IF NEEDED
```

### Step 2: Create New Repo in GitHub UI

1. Go to: https://github.com/new
2. Repository name: `AiCan_2.0` (or your choice)
3. Owner: **Your personal account** (not A-iCan org)
4. Visibility: **Private** (can open later)
5. **DO NOT** initialize with README, .gitignore, or license
6. Click "Create repository"

### Step 3: Run Migration Script

```bash
cd /Users/nguythe/DevAge
./DevAge/ops/MIGRATION_COMMANDS.sh
```

The script will:
- Verify clean state
- Check for secrets
- Add new remote
- Push code and tags

### Step 4: Enable Actions on New Repo

1. Go to new repo: `https://github.com/YOUR_USERNAME/AiCan_2.0`
2. Settings → Actions → General
3. Enable Actions (allow all actions)
4. Save

### Step 5: Test Actions Workflow

1. Go to Actions tab in new repo
2. You should see "MergeProof CI" workflow
3. It should trigger automatically (or run manually)
4. Verify it passes ✅

**Critical Test:** If Actions run successfully, confirms disablement was org-scoped!

### Step 6: Update Vercel Integration

1. Go to Vercel dashboard
2. Find project connected to `A-iCan/AiCan_2.0`
3. Settings → Git
4. Disconnect old repo
5. Connect new repo: `YOUR_USERNAME/AiCan_2.0`
6. Re-set environment variables
7. Trigger new deployment

### Step 7: Update Old Repo

1. Go to `A-iCan/AiCan_2.0` on GitHub
2. Edit `README.md`
3. Add migration notice (see `OLD_REPO_MIGRATION_NOTICE.md`)
4. Optionally: Settings → Archive repository

---

## Post-Migration Verification

- [ ] New repo exists: `https://github.com/YOUR_USERNAME/AiCan_2.0`
- [ ] Actions enabled and working
- [ ] MergeProof CI workflow runs successfully
- [ ] Vercel integration updated
- [ ] Old repo has migration notice
- [ ] Team notified of new location

---

## Rollback Plan

If migration has issues:

1. Old repo still exists at `A-iCan/AiCan_2.0`
2. Can continue using local CI workaround
3. Can retry migration after fixing issues

---

## Success Criteria

✅ **Migration is successful when:**
- New repo has full codebase
- GitHub Actions run automatically
- Deployments work from new repo
- Team can continue development

---

**Ready to execute when you are!**

