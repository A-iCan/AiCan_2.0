# Autonomy Sandbox - Quick Setup Guide

This guide provides quick setup instructions for the Option C Bounded Autonomy Sandbox.

## Prerequisites

1. **GitHub App**: AiCan-Orchestrator GitHub App installed on the repository
2. **Repository Secrets**: Set the following in GitHub Settings → Secrets → Actions:
   - `ORCHESTRATOR_APP_ID`: Your GitHub App ID
   - `ORCHESTRATOR_PRIVATE_KEY`: Your GitHub App private key (PEM format)

## Quick Start

### 1. Enable the Workflow

The workflow is already configured at `.github/workflows/autonomy_sandbox.yml`. It will:
- Run on PR events (opened, synchronize, reopened)
- Run on schedule (every 30 minutes)
- Run on manual dispatch

### 2. Test with Dry-run

Test the auto-merge worker locally in dry-run mode:

```bash
# Set environment variables
export TARGET_REPO="teano-uTTu-9788/AiCan_2.0"
export INSTALLATION_TOKEN="your_github_token"
export DRY_RUN="true"

# Run the worker
python3 scripts/auto_merge_safe_prs.py
```

### 3. Run SVC Harness

Create test PRs to validate the system:

```bash
# Create 10 test PRs (docs changes)
./scripts/svc_runner.sh 10
```

Expected: ≥9/10 PRs should be auto-merged successfully.

### 4. Monitor Results

Check GitHub Actions:
- Go to Actions tab in GitHub
- Look for "Autonomy Sandbox - Auto-merge Safe PRs" workflow runs
- Review logs and artifacts

## Configuration

### Autonomy Policy

Edit `config/autonomy.yml` to adjust:
- Whitelisted paths (e.g., add `src/` for source code)
- Forbidden paths (never auto-merged)
- Confidence threshold (default: 0.95)
- Max lines changed (default: 200)
- Auto-approve threshold (default: 0.97)
- NNP weights

### Testing Locally

Run the test suite:

```bash
# Test autonomy policy
python3 tests/test_autonomy_policy.py

# Test auto-merge worker (integration test)
python3 tests/test_auto_merge_integration.py
```

## How It Works

### 1. Agent Creates PR

When an autonomous agent creates a PR, it includes metadata:

```html
<!--AGENT_META-->
{
  "confidence": 0.99,
  "lines_changed": 42,
  "agent_id": "autonomous_code_improver",
  "model_version": "production"
}
<!--/AGENT_META-->
```

### 2. Auto-merge Worker Evaluates

The worker:
1. Fetches all open PRs
2. Extracts AGENT_META from PR body
3. Computes autonomy score (0.0-1.0) based on:
   - Confidence (50% weight)
   - Lines changed (20% weight)
   - Path risk (20% weight)
   - Check run quality (10% weight)
4. Checks if score ≥ 0.97 and all CI checks pass
5. Auto-merges if both conditions are met

### 3. Safety Gates

**Hard Gates** (immediate rejection):
- Forbidden paths: `.github/`, `secrets/`, `infrastructure/`, etc.
- Too many lines: > 200 lines changed
- Low confidence: < 0.95

**Soft Gates** (score-based):
- NNP scoring with weighted dimensions
- Check run quality

**Fallback**:
- Small changes (≤40 lines) without metadata allowed if checks pass

## Troubleshooting

### Worker Not Running

1. Check GitHub Actions secrets are set
2. Verify GitHub App is installed on repository
3. Check workflow file syntax
4. Review workflow run logs

### PRs Not Merging

1. Check autonomy score in worker logs
2. Verify CI checks are passing
3. Review changed file paths (whitelist/blacklist)
4. Check AGENT_META format in PR body

### Score Too Low

Adjust configuration in `config/autonomy.yml`:
- Lower `auto_approve_threshold` (careful!)
- Adjust `nnp_weights` to prioritize different factors
- Add paths to `whitelist_prefixes`

## Security

### Secrets Management

- Never commit secrets to the repository
- Use GitHub Actions secrets for sensitive data
- Rotate GitHub App private key regularly

### Access Control

- GitHub App has minimal permissions (contents: write, pull-requests: write, checks: read)
- Installation token expires after 1 hour
- Auto-merge only affects whitelisted paths

### Audit Trail

- All auto-merge decisions logged in workflow runs
- PR metadata preserved in AGENT_META
- Git history provides full rollback capability

## Emergency Procedures

### Kill-switch

1. **Disable workflow**: Go to Actions → Workflows → Autonomy Sandbox → Disable
2. **Revoke App**: Settings → GitHub Apps → Uninstall AiCan-Orchestrator
3. **Branch protection**: Settings → Branches → Add rule for `main`

### Rollback Unwanted Merge

```bash
# Identify the merge commit
git log --oneline

# Create revert PR
git revert <commit-sha>
git push origin HEAD:revert-unwanted-merge

# Create PR for revert
gh pr create --title "Revert unwanted merge" --body "Reverting commit <commit-sha>"
```

## Next Steps

1. **Phase 1** (Hours): Run dry-run tests, validate behavior
2. **Phase 2** (Day): Run SVC harness with N=10, collect metrics
3. **Phase 3** (Days): Monitor metrics, adjust thresholds
4. **Phase 4** (Weeks): Expand whitelist, enroll subagents

## Support

For issues or questions:
1. Check `docs/AUTONOMY_PLAN.md` for detailed documentation
2. Review workflow logs in GitHub Actions
3. Run test suite locally for debugging
4. Adjust configuration as needed

## References

- Full documentation: `docs/AUTONOMY_PLAN.md`
- Policy implementation: `aican/policies/autonomy_policy.py`
- Auto-merge worker: `scripts/auto_merge_safe_prs.py`
- Test suite: `tests/test_autonomy_policy.py`, `tests/test_auto_merge_integration.py`
