# Automated Stale PR Cleanup - Quick Reference

## 🎯 Quick Start

### Test with Dry-Run (Recommended First Step)

```bash
# Via GitHub Actions UI:
# 1. Go to: Actions → "Close Stale PRs" → "Run workflow"
# 2. Select: mode = "dry-run"
# 3. Enter: pr_range = "1:10" (or use label)
# 4. Click: "Run workflow"
```

### Close PRs by Range

```bash
# Workflow Input:
mode: production
pr_range: "100:110"

# Result: PRs #100-110 will be backed up and closed
```

### Close PRs by Label + Age

```bash
# Workflow Input:
mode: production
label: "test-pr"
age_days: 30

# Result: PRs with "test-pr" label older than 30 days will be backed up and closed
```

## 🔧 Direct Script Usage

If you need to run the script locally or in a custom workflow:

```bash
export GITHUB_TOKEN="ghp_your_token"
export GITHUB_REPOSITORY="owner/repo"

# Dry run first
.github/scripts/close_stale_prs.sh --dry-run --pr-range 1:10

# Production run
.github/scripts/close_stale_prs.sh --pr-range 1:10

# With label filter
.github/scripts/close_stale_prs.sh --label test-pr --age-days 30
```

## 📋 Common Scenarios

### Scenario 1: Clean Up Old Test PRs

```yaml
# Monthly cleanup of test PRs older than 90 days
mode: production
label: "test-pr"
age_days: 90
```

### Scenario 2: Archive Specific PR Range

```yaml
# Archive PRs from a specific range
mode: production
pr_range: "1:50"
```

### Scenario 3: Test Before Production

```yaml
# Step 1: Dry run to see what would happen
mode: dry-run
label: "test-pr"

# Step 2: Review the dry-run output
# Step 3: Run in production if satisfied
mode: production
label: "test-pr"
```

## 🔒 Safety Features

1. **Backup First**: Every PR gets a backup branch at `backup/pr-<N>-<title>`
2. **Dry-Run Mode**: Test without making changes
3. **Idempotent**: Safe to run multiple times
4. **Verified**: Ensures backup exists before closing

## 📚 Full Documentation

See [docs/STALE_PR_CLEANUP.md](../../docs/STALE_PR_CLEANUP.md) for complete documentation.
