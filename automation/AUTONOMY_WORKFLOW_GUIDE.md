# Autonomy Workflow Guide

## Overview

The Autonomy Loop workflow (`.github/workflows/autonomy.yml`) enables **zero-prompt automation** for the AiCan_2.0 repository. It supports 5 different trigger methods, allowing for both scheduled and on-demand execution without manual intervention.

## Trigger Methods

### 1. Schedule Trigger (Automated)

**Frequency:** Every 30 minutes

**Use Case:** Continuous background processing of backlog tasks

**No action required** - runs automatically on schedule

```yaml
schedule:
  - cron: "*/30 * * * *"
```

### 2. Manual Trigger (workflow_dispatch)

**Use Case:** On-demand execution via GitHub UI

**How to trigger:**
1. Go to Actions tab in GitHub
2. Select "Autonomy Loop" workflow
3. Click "Run workflow" button

### 3. Repository Dispatch (External Systems)

**Use Case:** Trigger from external systems (n8n, CLI, webhooks)

**Supported event types:**
- `autonomy-run` - General autonomy execution
- `jules-backlog-run` - Jules-specific backlog processing

**How to trigger from CLI:**

```bash
# Using GitHub CLI (for this repository)
gh api repos/A-iCan/AiCan_2.0/dispatches \
  -F event_type=autonomy-run \
  -F client_payload='{"source":"cli","priority":"P1","reason":"capacity-burn"}'

# Alternative with different event type
gh api repos/A-iCan/AiCan_2.0/dispatches \
  -F event_type=jules-backlog-run \
  -F client_payload='{"source":"manual","reason":"test"}'
```

**From n8n or other automation tools:**

```http
POST /repos/A-iCan/AiCan_2.0/dispatches
Authorization: token YOUR_GITHUB_TOKEN
Content-Type: application/json

{
  "event_type": "jules-backlog-run",
  "client_payload": {
    "source": "n8n",
    "priority": "P0",
    "reason": "scheduled-execution"
  }
}
```

### 4. Label Trigger (Issues & PRs)

**Use Case:** Trigger workflow by adding a label to an issue or PR

**Pattern:** Any label starting with `auto:`

**How to trigger:**

```bash
# Add label to an issue
gh issue edit <ISSUE_NUMBER> --add-label auto:run

# Add label to a PR
gh pr edit <PR_NUMBER> --add-label auto:run

# Examples:
gh issue edit 123 --add-label auto:run
gh issue edit 456 --add-label auto:backlog
gh pr edit 789 --add-label auto:process
```

**Via GitHub UI:**
1. Open an issue or PR
2. Click "Labels" on the right sidebar
3. Add any label starting with `auto:` (e.g., `auto:run`, `auto:process`)

### 5. Comment Trigger (Issues & PRs)

**Use Case:** Trigger workflow via comment command

**Command:** `/run` anywhere in a comment

**How to trigger:**

```bash
# Comment on an issue
gh issue comment <ISSUE_NUMBER> --body "/run"

# Comment on a PR
gh pr comment <PR_NUMBER> --body "/run"

# Examples:
gh issue comment 123 --body "/run"
gh pr comment 456 --body "/run please process this"
```

**Via GitHub UI:**
1. Open an issue or PR
2. Add a comment containing `/run`
3. Submit the comment

## Backlog Processing

The workflow automatically processes all tasks in `automation/backlog/*.jsonl` files.

### Backlog File Format

Each `.jsonl` file should contain one JSON object per line:

```jsonl
{"id":"task-001","title":"Example task","priority":"P1","created":"2025-11-05T12:00:00Z"}
{"id":"task-002","title":"Another task","priority":"P2","status":"pending"}
```

### Adding Tasks to Backlog

```bash
# Create or append to a backlog file
cat >> automation/backlog/tasks.jsonl <<'EOF'
{"id":"new-task-1","title":"Process new feature","priority":"P0","created":"2025-11-05T14:30:00Z"}
EOF

# Commit and push
git add automation/backlog/tasks.jsonl
git commit -m "chore: add new task to backlog"
git push
```

The next scheduled run (or manual trigger) will process the new tasks.

## Workflow Behavior

### Conditional Execution

The workflow runs when **any** of these conditions are met:

```yaml
if: >
  github.event_name == 'schedule' ||
  github.event_name == 'workflow_dispatch' ||
  github.event_name == 'repository_dispatch' ||
  (github.event_name == 'issues' && startsWith(github.event.label.name, 'auto:')) ||
  (github.event_name == 'pull_request' && startsWith(github.event.label.name, 'auto:')) ||
  (github.event_name == 'issue_comment' && contains(github.event.comment.body, '/run'))
```

### Concurrency Control

Only one instance of the workflow runs per branch at a time:

```yaml
concurrency: autonomy-${{ github.ref }}
```

### Debug Information

Each run logs the trigger context:
- Event name (schedule, workflow_dispatch, etc.)
- Action type
- Label name (if triggered by label)
- Comment body (if triggered by comment)
- Repository dispatch payload

## Permissions

The workflow has the following permissions:

- `contents: read` - Read repository files
- `pull-requests: write` - Comment on PRs, add labels
- `issues: write` - Comment on issues, add labels

## Testing

### Test Suite

Run the test suite to verify the workflow configuration:

```bash
# Standalone test runner
python3 tests/test_autonomy_workflow.py

# With pytest (if installed)
pytest tests/test_autonomy_workflow.py -v
```

### Test Coverage

The test suite validates:
1. ✅ Backlog directory exists
2. ✅ JSONL files are present
3. ✅ JSON format is valid
4. ✅ Task structure is correct
5. ✅ Workflow file exists
6. ✅ YAML syntax is valid
7. ✅ All trigger types are configured
8. ✅ Label and comment checks are present
9. ✅ Backlog processing logic works
10. ✅ Bad JSON is handled gracefully

## Examples

### Example 1: External System Integration

```python
# From a Python script or n8n
import requests

def trigger_autonomy():
    url = "https://api.github.com/repos/A-iCan/AiCan_2.0/dispatches"
    headers = {
        "Authorization": f"token {github_token}",
        "Accept": "application/vnd.github.v3+json"
    }
    payload = {
        "event_type": "autonomy-run",
        "client_payload": {
            "source": "automation",
            "priority": "P1"
        }
    }
    response = requests.post(url, json=payload, headers=headers)
    return response.status_code == 204
```

### Example 2: Label-Based Automation

```bash
# Process a PR automatically when labeled
gh pr create --title "New feature" --body "Adds XYZ"
gh pr edit 123 --add-label auto:process

# The workflow will trigger automatically
```

### Example 3: Comment-Based Execution

```bash
# Trigger processing via comment
gh issue comment 456 --body "Can you /run this please?"

# The workflow detects "/run" and triggers
```

## Troubleshooting

### Workflow not triggering

1. Check if the label starts with `auto:` (case-sensitive)
2. Verify the comment contains `/run` (case-sensitive)
3. Check Actions tab for workflow run logs
4. Verify repository permissions allow workflow execution

### Tasks not processing

1. Check backlog file format (must be `.jsonl`)
2. Verify JSON syntax in backlog files
3. Check workflow run logs in Actions tab
4. Ensure `automation/backlog/` directory exists

### Debugging

View workflow runs:
```bash
# List recent workflow runs
gh run list --workflow=autonomy.yml

# View specific run logs
gh run view <RUN_ID> --log
```

## Security Considerations

- Repository dispatch requires a GitHub token with appropriate permissions
- External triggers should be authenticated
- Label/comment triggers are public - anyone with write access can trigger
- Backlog files should not contain sensitive data

## Integration with SOP v24

This workflow follows SOP v24 principles:

- **Zero-prompt**: No manual intervention required
- **H0M**: Hypothesis-driven (automated task processing)
- **KIO**: Keep/Integrate/Omit decisions in backlog
- **Golden Signals**: Can be extended to track latency, errors, traffic

## Next Steps

1. **Customize processing logic**: Replace the TODO in the workflow with actual task execution (LangGraph, Jules, etc.)
2. **Add metrics**: Instrument the workflow to track processing time and success rates
3. **Extend triggers**: Add more event types as needed
4. **Integrate with external systems**: Connect n8n, Zapier, or other automation tools

## Support

For issues or questions:
- Check workflow logs in GitHub Actions
- Review test results
- Consult the main README.md
- Reference SOP v24 for operating principles
