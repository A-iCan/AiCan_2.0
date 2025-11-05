# Zero-Relay ACK → EXECUTE → STATUS Pattern

## Overview

This document describes the **Zero-Relay Pattern** for coordinating agent execution using GitHub's native APIs, eliminating the need for intermediate relay endpoints like `/api/cg-relay`.

## Architecture

```
┌──────────────┐
│  Local CLI   │ (GitHub CLI)
└──────┬───────┘
       │
       ├─── ACK ────────────► Issue #216 (Bus comment)
       │
       ├─── EXECUTE ────────► repository_dispatch → coordination-dispatch.yml
       │                      workflow_dispatch → coordination-dispatch.yml
       │                      workflow_dispatch → agent-executor.yml
       │
       └─── STATUS ─────────► Issue #216 (Bus comment)
```

## Components

### 1. GitHub Workflows

#### coordination-dispatch.yml
- **Triggers**: 
  - `repository_dispatch` with event types: `cg-relay`, `coordination-loop`, `first_customer`, `merge_sequence`, `validation`
  - `workflow_dispatch` with inputs: `correlation_id`, `mode`
- **Purpose**: Coordinate multi-agent activities with HMAC verification
- **SOP Compliance**: v24.1

#### agent-executor.yml
- **Triggers**: `workflow_dispatch` with inputs: `correlation_id`, `task_description`, `bash_commands`, `issue_number`, `branch_name`
- **Purpose**: Execute autonomous tasks in ephemeral sandbox
- **Features**: Subscription-first (Gemini API), zero marginal cost

### 2. Bash Scripts

Located in `/scripts/`:

#### zero_relay_ack_execute_status.sh
Complete ACK → EXECUTE → STATUS cycle with full bus protocol compliance.

**Usage:**
```bash
export CORRELATION_ID="cg-$(date -u +%Y%m%dT%H%M%SZ)-custom"
./scripts/zero_relay_ack_execute_status.sh
```

**Environment Variables:**
- `OWNER`: GitHub repository owner (default: teano-uTTu-9788)
- `REPO`: GitHub repository name (default: AiCan_2.0)
- `ISSUE`: Issue number for bus messages (default: 216)
- `BRANCH`: Branch to execute on (default: main)
- `CORRELATION_ID`: Unique identifier for tracking

#### burst_task_launcher.sh
Execute multiple tasks from a file with ACK/STATUS for each.

**Usage:**
```bash
# Create tasks file
cat > tasks.txt <<EOF
{"task_description":"Task 1","bash_commands":"echo hello"}
{"task_description":"Task 2","bash_commands":"pytest tests/"}
EOF

# Launch burst
./scripts/burst_task_launcher.sh tasks.txt
```

**Task File Format:**
One JSON object per line with fields:
- `task_description`: Human-readable task description
- `bash_commands`: Non-interactive bash commands to execute
- `issue_number`: (optional) Issue to report to (default: 216)

#### quick_relay.sh
One-liner for immediate execution.

**Usage:**
```bash
./scripts/quick_relay.sh "Test task" "echo hello"
```

## Bus Protocol (SOP v24.1)

All bus messages are posted as fenced code blocks in Issue #216 comments:

### ACK Message
```json
{
  "timestamp": "2025-11-05T12:00:00Z",
  "from": "chatgpt_creative_lead",
  "to": ["master_orchestrator", "all_agents"],
  "priority": "P1",
  "sop": "v24.1",
  "type": "ACK",
  "correlation_id": "cg-20251105T120000Z-12345",
  "intent": {
    "action": "begin_execution_cycle",
    "protocol": "communicate-coordinate-collaborate"
  },
  "verification": {
    "mvg_timestamp": "2025-11-05T12:00:00Z",
    "freshness_seconds": 0
  }
}
```

### STATUS Message
```json
{
  "timestamp": "2025-11-05T12:00:05Z",
  "from": "chatgpt_creative_lead",
  "to": ["master_orchestrator", "all_agents"],
  "priority": "P1",
  "sop": "v24.1",
  "type": "STATUS",
  "correlation_id": "cg-20251105T120000Z-12345",
  "status": {
    "coordination_dispatch": "triggered",
    "agent_executor": "queued"
  },
  "verification": {
    "mvg_timestamp": "2025-11-05T12:00:05Z",
    "freshness_seconds": 0
  }
}
```

## GitHub API Endpoints Used

All scripts use official GitHub REST API endpoints via `gh` CLI:

1. **Issue Comments**: `/repos/{owner}/{repo}/issues/{issue}/comments`
   - Creates ACK and STATUS messages on the bus
   - [API Docs](https://docs.github.com/en/rest/issues/comments)

2. **Repository Dispatch**: `/repos/{owner}/{repo}/dispatches`
   - Triggers workflows via custom event types
   - [API Docs](https://docs.github.com/en/rest/repos/repos#create-a-repository-dispatch-event)

3. **Workflow Dispatch**: `gh workflow run {workflow_file}`
   - Triggers workflows directly with inputs
   - [CLI Docs](https://cli.github.com/manual/gh_workflow_run)

## Prerequisites

1. **GitHub CLI** must be installed and authenticated:
   ```bash
   # Install (macOS)
   brew install gh
   
   # Authenticate
   gh auth login
   ```

2. **jq** for JSON processing:
   ```bash
   brew install jq  # macOS
   apt-get install jq  # Ubuntu
   ```

3. **Repository Secrets** (for workflows):
   - `RELAY_HMAC_SECRET`: For HMAC verification in coordination-dispatch.yml
   - `GOOGLE_SERVICE_ACCOUNT_KEY`: For Gemini API in agent-executor.yml
   - `GITHUB_TOKEN`: Automatically provided by GitHub Actions

## KIO Analysis (Keep / Integrate / Omit)

### KEEP (NNP ≥ 0.70)
- **Zero-relay path** via repository_dispatch + workflow_dispatch
- **Issue #216 bus comments** for auditable ACK/STATUS
- **Correlation ID propagation** through all layers
- **Subscription-first execution** (Gemini API)

### INTEGRATE (0.40-0.69)
- **Bursting via GitHub CLI** to consume subscription capacity
- **HMAC verification** (currently may bypass if secret missing - needs hardening)
- **Batch launcher** for multiple tasks

### OMIT (<0.40)
- **n8n routing**: Infrastructure exists but not required for zero-relay
- **Custom relay endpoints**: `/api/cg-relay` no longer needed for core flow

## Guardrails

1. **Always include correlation_id** in both bus messages and workflow inputs
2. **Pin to default branch** for workflow_dispatch (GitHub requirement)
3. **Use gh CLI built-in auth** (no raw token juggling)
4. **Validate bus message format** (must be fenced JSON in code block)
5. **Rate limiting**: Add 1-second delays between burst tasks

## Monitoring

### View Workflow Runs
```bash
# List recent runs
gh run list --limit 10

# Watch latest run
gh run watch

# View specific run
gh run view <run_id>
```

### View Bus Messages
```bash
# Via web
open https://github.com/teano-uTTu-9788/AiCan_2.0/issues/216

# Via CLI
gh issue view 216
```

### Check Workflow Status
```bash
# List all workflows
gh workflow list

# View workflow runs
gh workflow view coordination-dispatch.yml
```

## Troubleshooting

### "GitHub CLI not authenticated"
```bash
gh auth login
# Follow prompts to authenticate
```

### "Workflow not found"
Ensure workflow files exist:
- `.github/workflows/coordination-dispatch.yml`
- `.github/workflows/agent-executor.yml`

### "jq: command not found"
Install jq:
```bash
brew install jq  # macOS
apt-get install jq  # Ubuntu/Debian
```

### Workflow doesn't trigger
1. Check workflow is enabled: `gh workflow list`
2. Enable if needed: `gh workflow enable coordination-dispatch.yml`
3. Verify branch exists: `git branch -a | grep main`

## Examples

### Single Coordination Cycle
```bash
# Use default settings
./scripts/zero_relay_ack_execute_status.sh

# Custom correlation ID
export CORRELATION_ID="cg-urgent-20251105-001"
./scripts/zero_relay_ack_execute_status.sh
```

### Burst Task Execution
```bash
# Create tasks file
cat > my_tasks.txt <<EOF
{"task_description":"Lint codebase","bash_commands":"npm run lint"}
{"task_description":"Run tests","bash_commands":"npm test"}
{"task_description":"Build project","bash_commands":"npm run build"}
EOF

# Execute all tasks
./scripts/burst_task_launcher.sh my_tasks.txt
```

### Quick One-Off Task
```bash
./scripts/quick_relay.sh "Health check" "uptime && df -h"
```

## Security Considerations

1. **HMAC Verification**: coordination-dispatch.yml validates HMAC signatures
2. **Minimal Permissions**: Workflows use least-privilege permissions
3. **No Secrets in Logs**: All scripts avoid echoing sensitive data
4. **Ephemeral Branches**: agent-executor creates task-specific branches

## References

- [SOP v24.1](../SOP_V24.md)
- [GitHub REST API - Repository Dispatch](https://docs.github.com/en/rest/repos/repos#create-a-repository-dispatch-event)
- [GitHub REST API - Workflow Dispatch](https://docs.github.com/en/rest/actions/workflows)
- [GitHub CLI Manual](https://cli.github.com/manual/)
- [Issue #216 (Bus)](https://github.com/teano-uTTu-9788/AiCan_2.0/issues/216)
