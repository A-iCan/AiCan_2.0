# Auto-Merge Safe Workflow - Usage Guide

## Overview

The **Auto-Merge Safe** workflow (`auto-merge-safe.yml`) provides a secure, auditable auto-merge system for GitHub Actions with strict safety filters and operator-visible audit trails.

## Key Features

✅ **Minimal Permissions** (Least Privilege)
- `contents: write` - For merge operations only
- `pull-requests: write` - To merge PRs and manage labels
- `checks: read` - To validate CI status
- `issues: read` - To read PR metadata
- `actions: read` - To check workflow runs

✅ **Multiple Trigger Modes**
- **workflow_dispatch**: Manual operator triggering (primary)
- **repository_dispatch**: Integration with intake pipelines
- **schedule**: Periodic evaluation (commented out by default)

✅ **Safety Filters**
1. **Label Requirement**: PR must have `auto-merge-safe` or `canary-test` label
2. **Draft/WIP Check**: Rejects draft PRs or those with WIP indicators
3. **Path Restrictions**: Uses `autonomy_policy.py` whitelist/forbidden paths
4. **CI/Checks Validation**: All checks must pass
5. **Confidence & Size Thresholds**: From AGENT_META (confidence ≥0.95, lines ≤200)

✅ **Audit Trail**
- Structured logs written to `.github/workflow-logs/auto-merge-{timestamp}-run{number}.log`
- JSON results file with full evaluation details
- Uploaded as GitHub Actions artifacts (90-day retention)
- Summary displayed in GitHub Actions UI

## Usage

### 1. Manual Triggering (Recommended)

Navigate to **Actions** → **Auto-Merge Safe** → **Run workflow**

**Parameters:**
- **dry_run**: `true` (default) - Safe evaluation without merging
  - Set to `false` for live merges (operator approval required)
- **pr_number**: Optional - Target specific PR number (leave empty for all)
- **merge_method**: `squash` (default), `merge`, or `rebase`

**Example: Dry Run All PRs**
```
dry_run: true
pr_number: (empty)
merge_method: squash
```

**Example: Live Merge Specific PR**
```
dry_run: false
pr_number: 225
merge_method: squash
```

### 2. Repository Dispatch (Automation)

Trigger from external systems or intake pipelines:

```bash
curl -X POST \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/OWNER/REPO/dispatches \
  -d '{"event_type":"auto_merge_request"}'
```

Replace `OWNER/REPO` with your repository path (e.g., `teano-uTTu-9788/AiCan_2.0`).

### 3. Scheduled Evaluation (Optional)

Uncomment the schedule block in the workflow:

```yaml
schedule:
  - cron: '0 */6 * * *'  # Every 6 hours
```

**⚠️ Warning**: Scheduled runs should use dry_run mode by default for safety.

## PR Requirements

For a PR to be eligible for auto-merge, it **MUST**:

1. ✅ Have label: `auto-merge-safe` OR `canary-test`
2. ✅ Not be a draft or WIP
3. ✅ All changed files in allowed paths (see below)
4. ✅ All CI checks passing
5. ✅ Pass autonomy policy thresholds

### Allowed Paths (Whitelist)

From `aican/policies/autonomy_policy.py`:

- `docs/`
- `tests/`
- `ci/`
- `scripts/`
- `examples/`
- `formatter/`
- `lints/`
- `generated/`
- `third_party/minor_updates/`

### Forbidden Paths (Never Auto-Merge)

- `.github/` (workflows, actions)
- `secrets/`
- `infrastructure/`
- `deploy/`
- `k8s/`
- `terraform/`
- `ci/secrets/`
- `bridge/`

### Confidence & Size Thresholds

PRs must include `<!--AGENT_META-->` block:

```html
<!--AGENT_META-->
{
  "confidence": 0.98,
  "lines_changed": 50,
  "agent": "GH-Copilot",
  "correlation_id": "abc123"
}
<!--/AGENT_META-->
```

**Thresholds:**
- Confidence: ≥ 0.95 (≥ 95%)
- Lines changed: ≤ 200

## Audit Trail

### Log Files

**Location**: `.github/workflow-logs/`

**Format**: `auto-merge-{YYYYMMDD_HHMMSS}-run{number}.log`

**Contents:**
```
========================================
Auto-Merge Safe Workflow - Run Metadata
========================================
Run ID: 12345678
Run Number: 42
Timestamp: 2025-10-28T06:40:00Z
Actor: operator-username
Repository: teano-uTTu-9788/AiCan_2.0
...

Evaluating PR #225: Fix documentation typo
  Author: github-actions[bot]
  ✅ All checks passed - eligible for auto-merge
  ✅ Successfully merged (SHA: abc123...)
```

### JSON Results

**Location**: Same as log file, with `.json` extension

**Structure:**
```json
{
  "run_id": "12345678",
  "timestamp": "2025-10-28T06:40:00Z",
  "actor": "operator-username",
  "dry_run": false,
  "total_prs": 5,
  "eligible_count": 2,
  "merged_count": 1,
  "results": [
    {
      "pr_number": 225,
      "title": "Fix documentation typo",
      "eligible": true,
      "action": "MERGED",
      "merge_result": {"success": true, "sha": "abc123..."}
    }
  ]
}
```

### Artifacts

Artifacts are uploaded to GitHub Actions with **90-day retention**:
- Name: `auto-merge-logs-{timestamp}`
- Contains: `.log` and `.json` files

**Download**: Actions → Auto-Merge Safe → Run → Artifacts

## Safety Mechanisms

### 1. Dry-Run Default

All workflow_dispatch runs default to `dry_run: true`. This prevents accidental merges.

### 2. Operator Visibility

Every run creates:
- GitHub Actions summary (visible in UI)
- Downloadable artifact logs
- Detailed evaluation output

### 3. Concurrency Control

Only one auto-merge run per ref at a time (prevents race conditions).

### 4. Timeout Protection

Workflow timeout: 10 minutes (prevents hung jobs).

### 5. Policy-Based Evaluation

Uses centralized `autonomy_policy.py` - updates affect all auto-merge systems.

## Integration with GH Agent Mode

The workflow is designed for **GH Agent Mode** intake pipelines:

1. **Intake pipeline** creates PR with proper labels
2. **Comment intake** triggers `repository_dispatch`
3. **Auto-merge-safe** evaluates PR
4. **Audit logs** provide operator visibility
5. **Merge** (if eligible and not dry-run)

## Monitoring & Observability

### Success Metrics

Track in workflow runs:
- Total PRs evaluated
- Eligible count
- Merged count
- Failure reasons (in logs)

### Common Rejection Reasons

1. "Missing required label" → Add `auto-merge-safe` label
2. "PR is draft or WIP" → Remove draft status
3. "Files not in allowed paths" → Review path restrictions
4. "CI checks not passing" → Wait for green checks
5. "Failed autonomy policy" → Check confidence/size thresholds

### Troubleshooting

**No PRs evaluated?**
- Check label filters (`auto-merge-safe` or `canary-test`)
- Verify PRs are open (not closed/merged)

**PR eligible but not merged?**
- Verify `dry_run: false` was set
- Check GitHub Actions summary for merge result
- Review audit logs for errors

**Permission errors?**
- Ensure `GITHUB_TOKEN` has required permissions
- Check branch protection rules

## Security Considerations

✅ **Minimal Token Scope**: Uses `GITHUB_TOKEN` with least privileges  
✅ **No Secrets in Logs**: Audit logs contain no sensitive data  
✅ **Path Restrictions**: Prevents auto-merge of critical infrastructure  
✅ **Operator Approval**: Dry-run default requires explicit override  
✅ **Audit Trail**: 90-day retention for compliance  

## SOP Conformance

**Version**: v22.x  
**Correlation**: PR #220 finalization  
**Zero-Regression Policy**: Dry-run default ensures safety  

## Examples

### Example 1: Safe Documentation Update

**PR #230**:
- Files: `docs/README.md`, `docs/GUIDE.md`
- Label: `auto-merge-safe`
- Checks: ✅ All passing
- AGENT_META: `{"confidence": 0.98, "lines_changed": 35}`

**Result**: ✅ Eligible for auto-merge

### Example 2: Rejected Infrastructure Change

**PR #231**:
- Files: `.github/workflows/deploy.yml`
- Label: `auto-merge-safe`
- Checks: ✅ All passing

**Result**: ❌ Rejected (forbidden path: `.github/`)

### Example 3: Low Confidence

**PR #232**:
- Files: `docs/test.md`
- Label: `canary-test`
- Checks: ✅ All passing
- AGENT_META: `{"confidence": 0.85, "lines_changed": 10}`

**Result**: ❌ Rejected (confidence < 0.95)

## Maintenance

### Updating Path Policy

Edit `aican/policies/autonomy_policy.py`:

```python
DEFAULT_WHITELIST = [
    "docs/",
    "tests/",
    # Add new paths here
]

FORBIDDEN_PREFIXES = [
    ".github/",
    # Add forbidden paths here
]
```

### Adjusting Thresholds

```python
DEFAULT_CONFIDENCE_THRESHOLD = 0.95  # Adjust as needed
DEFAULT_MAX_LINES_CHANGED = 200      # Adjust as needed
```

### Log Retention

Current: 90 days (GitHub Actions artifact retention)

To adjust, edit workflow:
```yaml
retention-days: 90  # Change as needed
```

## Support

For issues or questions:
1. Check audit logs in `.github/workflow-logs/`
2. Review GitHub Actions run summary
3. Consult this guide
4. Reference SOP v22.x documentation

---

**Last Updated**: 2025-10-28  
**Workflow Version**: 1.0.0  
**Maintainer**: GH Agent Mode Team
