# Stale PR Cleanup - Automated Process

## Overview

This system provides a **safe, auditable two-step flow** for cleaning up stale SVC (source version control) and test PRs. The process ensures that no data is lost by creating backup branches before closing PRs.

## Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│ Step 1: Label                                               │
│ • Create/verify "stale-pr" label exists in repository      │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 2: Enumerate PRs                                       │
│ • By range (e.g., PR #1-10)                                 │
│ • By label + age (e.g., "test-pr" older than 30 days)      │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
        ┌──────────────────────────────┐
        │ For Each PR:                 │
        └──────────┬───────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 3: Backup                                              │
│ • Fetch PR head branch SHA                                  │
│ • Create backup branch: refs/heads/backup/pr-<N>-<title>   │
│ • Verify backup created successfully                        │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 4: Label & Close                                       │
│ • Add "stale-pr" label to PR                                │
│ • Close PR (state: closed)                                  │
│ • Log action with PR number, title, and backup branch      │
└─────────────────────────────────────────────────────────────┘
```

## Components

### 1. Core Script: `.github/scripts/close_stale_prs.sh`

A bash script that implements the safe cleanup flow with comprehensive error handling and logging.

**Key Features:**
- Dry-run mode for testing
- Multiple PR selection modes (range, label, age)
- Automatic backup branch creation
- Detailed logging with color-coded output
- Idempotent operations (safe to run multiple times)

### 2. GitHub Actions Workflow: `.github/workflows/close-stale-prs.yml`

A manually-triggered workflow that provides a safe interface for running the cleanup script.

**Security Features:**
- Least privilege permissions (only `contents: write` and `pull-requests: write`)
- Manual trigger only (no automatic execution)
- Input validation
- Concurrency control (prevents parallel runs)

## Usage

### Quick Start - Dry Run

Test the cleanup process without making any changes:

```bash
# Via GitHub Actions UI
# 1. Go to Actions → Close Stale PRs → Run workflow
# 2. Select "dry-run" mode
# 3. Enter PR range or label
# 4. Click "Run workflow"

# Via command line (requires GITHUB_TOKEN)
export GITHUB_TOKEN="ghp_your_token_here"
export GITHUB_REPOSITORY="owner/repo"

.github/scripts/close_stale_prs.sh --dry-run --pr-range 1:10
```

### Production Usage

#### Example 1: Close PRs by Range

Close PRs #100 through #110:

```bash
# Via workflow
mode: production
pr_range: "100:110"
label: (leave empty)
age_days: 0

# Via script
.github/scripts/close_stale_prs.sh --pr-range 100:110
```

#### Example 2: Close PRs by Label

Close all open PRs with label "test-pr":

```bash
# Via workflow
mode: production
pr_range: (leave empty)
label: "test-pr"
age_days: 0

# Via script
.github/scripts/close_stale_prs.sh --label test-pr
```

#### Example 3: Close Old Test PRs

Close PRs with label "test-pr" that are older than 30 days:

```bash
# Via workflow
mode: production
pr_range: (leave empty)
label: "test-pr"
age_days: 30

# Via script
.github/scripts/close_stale_prs.sh --label test-pr --age-days 30
```

## Script Reference

### Command-Line Options

| Option | Description | Example |
|--------|-------------|---------|
| `--dry-run` | Show what would be done without making changes | `--dry-run` |
| `--pr-range START:END` | Close PRs in numeric range | `--pr-range 1:50` |
| `--label LABEL` | Close PRs with specific label | `--label test-pr` |
| `--age-days DAYS` | Close PRs older than DAYS (requires --label) | `--age-days 30` |
| `--help` | Show help message | `--help` |

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GITHUB_TOKEN` | Yes | GitHub personal access token or `${{ secrets.GITHUB_TOKEN }}` |
| `GITHUB_REPOSITORY` | Yes | Repository in format `owner/repo` |

### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Invalid arguments or missing required environment |
| 2 | GitHub API error |

## Backup Branch Naming Convention

Backup branches follow this pattern:

```
refs/heads/backup/pr-<NUMBER>-<TITLE-SLUG>
```

Examples:
- `backup/pr-123-add-new-feature`
- `backup/pr-456-fix-critical-bug`
- `backup/pr-789-test-deployment-workflow`

The title slug is created by:
1. Converting to lowercase
2. Replacing non-alphanumeric characters with hyphens
3. Collapsing multiple hyphens
4. Truncating to 50 characters

## Safety Features

### 1. Backup Before Close
Every PR is backed up to a dedicated branch before closing. The backup contains the exact SHA of the PR's head commit.

### 2. Verification
The script verifies that:
- The PR exists and is open
- The backup branch was created successfully
- The backup points to the correct SHA

### 3. Idempotency
Safe to run multiple times:
- If backup branch exists with correct SHA, operation succeeds
- If backup branch exists with different SHA, PR is skipped
- If PR is already closed, it's skipped

### 4. Dry-Run Mode
Test the entire flow without making any changes:
- Shows which PRs would be processed
- Shows what backup branches would be created
- Shows which labels would be added

### 5. Comprehensive Logging
Every action is logged with:
- Timestamp and color-coded status (info/success/warning/error)
- PR number and title
- Head ref and SHA
- Backup branch name
- Success/failure status

## Workflow Permissions

The GitHub Actions workflow uses **least privilege**:

```yaml
permissions:
  contents: write        # To create backup branches
  pull-requests: write   # To close PRs and add labels
```

**Not granted:**
- `actions: write` - Cannot modify workflows
- `checks: write` - Cannot modify check runs
- `deployments: write` - Cannot trigger deployments
- `issues: write` - Limited to PR operations only

## Testing

### Unit Testing the Script

Test dry-run mode with various inputs:

```bash
# Test PR range
.github/scripts/close_stale_prs.sh --dry-run --pr-range 1:5

# Test label filtering
.github/scripts/close_stale_prs.sh --dry-run --label test-pr

# Test age filtering
.github/scripts/close_stale_prs.sh --dry-run --label test-pr --age-days 30

# Test error handling (missing required env)
unset GITHUB_TOKEN
.github/scripts/close_stale_prs.sh --dry-run --pr-range 1:5
# Expected: Error message and exit code 1
```

### Integration Testing

1. **Create test PRs** with label "cleanup-test"
2. **Run dry-run** to verify PRs are detected
3. **Run production** to close PRs
4. **Verify backups** exist in repository
5. **Verify PRs** are closed with correct label

### Validation Checklist

- [ ] Script has execute permission (`chmod +x`)
- [ ] Dry-run mode produces no side effects
- [ ] Backup branches are created with correct SHA
- [ ] PRs are labeled before closing
- [ ] Only open PRs are processed
- [ ] Error messages are clear and actionable
- [ ] Exit codes match documented behavior

## Troubleshooting

### Issue: "Failed to create label"

**Cause:** Insufficient permissions or label already exists with different settings

**Solution:**
```bash
# Check if label exists
gh label list | grep stale-pr

# Delete and recreate if needed (with proper permissions)
gh label delete stale-pr
```

### Issue: "Failed to create backup branch"

**Cause:** Branch already exists or insufficient permissions

**Solution:**
```bash
# Check if backup branch exists
gh api repos/:owner/:repo/git/refs/heads/backup/pr-123-title

# Delete if needed (CAUTION: ensure you have the commit SHA)
gh api -X DELETE repos/:owner/:repo/git/refs/heads/backup/pr-123-title
```

### Issue: "PR is already closed"

**Cause:** PR was closed before running the script

**Solution:** This is expected behavior. The script skips already-closed PRs. No action needed.

### Issue: Script fails with "date: illegal option"

**Cause:** macOS uses BSD date, which has different syntax

**Solution:** The script handles both GNU and BSD date automatically. If issues persist, install GNU coreutils:
```bash
brew install coreutils
# Use gdate instead of date
```

## Best Practices

1. **Always test with dry-run first**
   - Run `--dry-run` before production
   - Verify the list of PRs to be closed
   - Check the backup branch names

2. **Start with small batches**
   - Use small PR ranges first (e.g., 1:10)
   - Verify backups before proceeding
   - Gradually increase batch size

3. **Document the cleanup**
   - Keep records of which PRs were closed
   - Document why they were considered stale
   - Link to backup branches in documentation

4. **Regular cleanup schedule**
   - Don't let test PRs accumulate
   - Set up monthly or quarterly cleanups
   - Use labels to mark PRs for cleanup

5. **Preserve important history**
   - Review PRs before bulk closure
   - Exclude PRs with important discussions
   - Keep backup branches indefinitely

## Recovery

To restore a closed PR:

```bash
# Find the backup branch
gh api repos/:owner/:repo/git/refs/heads | jq '.[] | select(.ref | contains("backup/pr-"))'

# Create new branch from backup
gh api repos/:owner/:repo/git/refs \
  -f ref='refs/heads/restored-pr-123' \
  -f sha='<SHA-from-backup-branch>'

# Create new PR
gh pr create --base main --head restored-pr-123 --title "Restored: Original Title"
```

## Scheduled Cleanup (Optional)

To enable weekly automatic cleanup, edit `.github/workflows/close-stale-prs.yml`:

```yaml
# Uncomment these lines:
schedule:
  - cron: '0 2 * * 0'  # Every Sunday at 2 AM UTC
```

**Note:** Only enable scheduled runs after thoroughly testing in dry-run mode.

## Related Documentation

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [GitHub REST API - Pull Requests](https://docs.github.com/en/rest/pulls)
- [GitHub REST API - Git References](https://docs.github.com/en/rest/git/refs)

## Support

For issues or questions:
1. Check this documentation first
2. Review script logs for error messages
3. Test in dry-run mode to diagnose issues
4. Open an issue with full logs and reproduction steps
