# Auto-PR Automation - Usage Guide

**Created:** 2025-11-05 (CPP #62)  
**Purpose:** Enable autonomous PR creation for agent tasks  
**Pattern:** Enterprise automation (inspired by provided config)

---

## Overview

The Auto-PR system enables agents to automatically create pull requests for completed tasks, implementing the "80% AI Grind" pattern from the 10/80/10 model.

**Components:**
1. **Workflow:** `.github/workflows/auto-create-pr.yml`
2. **Dispatcher:** `orchestrator/services/auto_pr_dispatcher.py`
3. **Integration:** Agent Proxy webhook handler

---

## How It Works

```
Agent Task → Dispatcher → repository_dispatch → Workflow → Branch/PR → Team Bus
```

**Two Modes:**

1. **Manual Mode (Default):** `automation_mode` not set
   - Creates feature branch
   - Commits changes
   - Pushes branch
   - **Does NOT create PR** (manual PR creation)

2. **Auto-PR Mode:** `automation_mode: "AUTO_CREATE_PR"`
   - Creates feature branch
   - Commits changes
   - Pushes branch
   - **Automatically creates PR** (full automation)

**Flow:**
1. Agent completes task (e.g., code generation, bug fix)
2. Agent Proxy dispatches `agent-pr-request` event
3. GitHub Actions workflow creates feature branch
4. Workflow commits changes and creates PR
5. Status posted to Team Bus (Issue #216)
6. Human reviews PR (10% H0M expertise gate)

---

## Usage Examples

### Example 1: Python Dispatcher

**Auto-PR Mode (Explicit Opt-In):**
```python
from orchestrator.services.auto_pr_dispatcher import dispatch_auto_pr

# Dispatch with AUTO_CREATE_PR (creates PR automatically)
result = dispatch_auto_pr(
    correlation_id="cursor-user-1-fix-routing",
    pr_title="fix: Correct Gemini API routing logic",
    pr_body="This PR fixes the routing issue where Jules CLI was referenced instead of Gemini API",
    task_script="sed -i 's/jules_cli/gemini_api/g' orchestrator/services/subscription_router.py",
    automation_mode="AUTO_CREATE_PR"  # REQUIRED for auto-PR
)

print(f"✅ PR auto-created: {result['correlation_id']}")
```

**Manual Mode (Default - Branch Only):**
```python
# Default: Only pushes branch, no PR
result = dispatch_auto_pr(
    correlation_id="cursor-user-1-branch-only",
    pr_title="fix: Update config",
    pr_body="Configuration update",
    # automation_mode NOT set - only creates branch
)

print(f"✅ Branch pushed (PR manual): {result['correlation_id']}")
```

### Example 2: Command Line

```bash
# Using Python script
python orchestrator/services/auto_pr_dispatcher.py \
  "agent-task-$(date +%s)" \
  "feat: Add new utility function" \
  "Detailed description of changes"

# Using GitHub CLI (manual dispatch)
gh workflow run auto-create-pr.yml \
  -f correlation_id="manual-task-123" \
  -f pr_title="docs: Update README" \
  -f pr_body="Improved documentation" \
  -f source_branch="main"
```

### Example 3: Agent Proxy Integration

```python
# In orchestrator/server/webhook.py
from orchestrator.services.auto_pr_dispatcher import dispatch_auto_pr

def handle_agent_task_complete(task_data):
    """Handle agent task completion with auto-PR"""
    
    # Agent completed task
    correlation_id = task_data['correlation_id']
    changes_script = task_data['changes_script']
    
    # Dispatch auto-PR
    dispatch_auto_pr(
        correlation_id=correlation_id,
        pr_title=f"feat: {task_data['task_summary']}",
        pr_body=task_data['task_details'],
        task_script=changes_script
    )
```

---

## Configuration

### Required Secrets

**GitHub Repository Secrets:**
- `GITHUB_TOKEN` (automatically provided by Actions)

**Optional Environment Variables:**
- `AUTO_PR_ENABLED` - Enable/disable auto-PR (default: true)
- `AUTO_PR_BASE_BRANCH` - Default base branch (default: main)

### Workflow Inputs

**Manual Dispatch Inputs:**
- `source_branch` - Starting branch (default: main)
- `target_branch` - Auto-generated feature branch
- `pr_title` - Pull request title (required)
- `pr_body` - Pull request description
- `correlation_id` - Tracking ID (required)

**Repository Dispatch Payload:**
```json
{
  "event_type": "agent-pr-request",
  "client_payload": {
    "correlation_id": "unique-task-id",
    "pr_title": "PR title",
    "pr_body": "PR description",
    "source_branch": "main",
    "task_script": "bash script to execute",
    "automation_mode": "AUTO_CREATE_PR",
    "sourceContext": {
      "source": "sources/github/teano-uTTu-9788/AiCan_2.0",
      "githubRepoContext": {
        "startingBranch": "main"
      }
    }
  }
}
```

---

## Integration Points

### Agent Proxy Webhook

The Agent Proxy (`orchestrator/server/webhook.py`) can trigger auto-PRs:

```python
# When agent completes task
if task_status == "completed" and task_has_changes:
    dispatch_auto_pr(
        correlation_id=task['correlation_id'],
        pr_title=generate_pr_title(task),
        pr_body=generate_pr_body(task),
        task_script=task['changes_script']
    )
```

### Team Bus Coordination

All auto-PR events are logged to Team Bus (Issue #216):

```markdown
## ✅ AUTO-PR CREATED

**Correlation ID:** agent-task-123
**PR:** https://github.com/teano-uTTu-9788/AiCan_2.0/pull/XXX
**Branch:** agent-automation/task-123-20251105
**Timestamp:** 2025-11-05T12:34:56Z
**Automation:** AUTO_CREATE_PR
```

---

## Testing

### Test Workflow (Manual)

```bash
# 1. Test dispatcher locally
python orchestrator/services/auto_pr_dispatcher.py \
  "test-$(date +%s)" \
  "test: Auto-PR system verification" \
  "Testing the auto-PR automation system"

# 2. Check workflow run
gh run list --workflow=auto-create-pr.yml

# 3. Verify PR created
gh pr list --author "github-actions[bot]"

# 4. Check Team Bus
gh issue view 216 --json comments | jq '.comments[-1]'
```

### Test with Task Script

```bash
# Create test script
cat > /tmp/test_task.sh <<'EOF'
#!/bin/bash
echo "# Test File" > test_auto_pr.md
echo "Auto-PR test at $(date)" >> test_auto_pr.md
EOF

# Dispatch with script
python -c "
from orchestrator.services.auto_pr_dispatcher import dispatch_auto_pr
import sys

with open('/tmp/test_task.sh') as f:
    script = f.read()

result = dispatch_auto_pr(
    correlation_id='test-with-script-' + str(int(__import__('time').time())),
    pr_title='test: Auto-PR with task script',
    pr_body='Testing auto-PR with file creation',
    task_script=script
)
print(f'Dispatched: {result}')
"
```

---

## Security Considerations

**Permissions:**
- Workflow runs with `contents: write` and `pull-requests: write`
- Uses `GITHUB_TOKEN` (scoped to repository)
- No external API calls (except GitHub API)

**Validation:**
- Correlation IDs must be unique
- Task scripts executed in sandbox (GitHub Actions runner)
- All PRs require human review (H0M protocol)

**Rate Limits:**
- GitHub API: 1000 requests/hour (authenticated)
- Repository dispatch: 100 events/hour per repo
- Monitor usage to avoid hitting limits

---

## Troubleshooting

### PR Not Created

**Check:**
1. Workflow run status: `gh run list --workflow=auto-create-pr.yml`
2. Workflow logs: `gh run view <run-id> --log`
3. Dispatcher output: Check correlation ID in Team Bus

**Common Issues:**
- No changes committed → No PR created (expected)
- Branch already exists → Use unique correlation ID
- Permission denied → Check GITHUB_TOKEN permissions

### Workflow Failed

**Debug:**
```bash
# Get latest failed run
RUN_ID=$(gh run list --workflow=auto-create-pr.yml --status=failure --limit=1 --json databaseId --jq '.[0].databaseId')

# View logs
gh run view $RUN_ID --log
```

---

## Roadmap

**Current (v1.0):**
- ✅ Basic auto-PR creation
- ✅ Correlation ID tracking
- ✅ Team Bus integration
- ✅ Task script execution

**Future (v1.1):**
- [ ] Auto-merge for passing tests
- [ ] Draft PR support
- [ ] Label automation
- [ ] Reviewer assignment
- [ ] Multi-repository support

---

## Related Documentation

- **Agent Proxy:** `orchestrator/server/webhook.py`
- **Subscription Router:** `orchestrator/services/subscription_router.py`
- **Team Bus:** GitHub Issue #216
- **SOP v24.1:** `docs/sop/SOP_CURRENT.md`

---

**Created:** CPP #62  
**Pattern:** Enterprise automation (based on provided config)  
**Status:** ✅ READY FOR USE

