# Quick Reference: Zero-Relay Coordination

## TL;DR - One Command Start

```bash
# Quick test (single coordination cycle)
./scripts/quick_relay.sh "Test coordination" "echo hello"

# Full ACK → EXECUTE → STATUS cycle
./scripts/zero_relay_ack_execute_status.sh

# Batch execution from file
./scripts/burst_task_launcher.sh tasks.txt
```

## Prerequisites

```bash
# Install GitHub CLI
brew install gh  # macOS
# or
curl -sS https://webi.sh/gh | sh  # Linux

# Authenticate
gh auth login

# Verify
gh auth status
```

## Script Options

### 1. quick_relay.sh
**Purpose**: One-liner for immediate execution  
**Usage**: `./scripts/quick_relay.sh [task] [commands]`  
**Example**:
```bash
./scripts/quick_relay.sh "Health check" "uptime"
```

### 2. zero_relay_ack_execute_status.sh
**Purpose**: Full ACK → EXECUTE → STATUS cycle with detailed output  
**Usage**: `./scripts/zero_relay_ack_execute_status.sh`  
**Environment Variables**:
- `OWNER`: Repository owner (default: teano-uTTu-9788)
- `REPO`: Repository name (default: AiCan_2.0)
- `ISSUE`: Issue for bus messages (default: 216)
- `CORRELATION_ID`: Custom correlation ID (auto-generated if not set)

**Example**:
```bash
export CORRELATION_ID="cg-urgent-$(date +%s)"
./scripts/zero_relay_ack_execute_status.sh
```

### 3. burst_task_launcher.sh
**Purpose**: Execute multiple tasks from a file  
**Usage**: `./scripts/burst_task_launcher.sh <tasks_file>`  
**Example**:
```bash
# Create tasks file
cat > my_tasks.txt <<EOF
{"task_description":"Lint code","bash_commands":"npm run lint","issue_number":"216"}
{"task_description":"Run tests","bash_commands":"npm test","issue_number":"216"}
EOF

# Execute
./scripts/burst_task_launcher.sh my_tasks.txt
```

## Task File Format

One JSON object per line:
```json
{"task_description":"Human readable task","bash_commands":"command to run","issue_number":"216"}
{"task_description":"Another task","bash_commands":"echo test"}
```

**Fields**:
- `task_description`: Required - Description of the task
- `bash_commands`: Required - Commands to execute (non-interactive)
- `issue_number`: Optional - Defaults to 216

## Monitoring

```bash
# Watch latest workflow run
gh run watch

# List recent runs
gh run list --limit 10

# View specific run
gh run view <run_id>

# View workflow
gh workflow view coordination-dispatch.yml

# View bus (Issue #216)
gh issue view 216
# or
open https://github.com/teano-uTTu-9788/AiCan_2.0/issues/216
```

## Workflows Triggered

1. **coordination-dispatch.yml**
   - Via `repository_dispatch` (event: cg-relay)
   - Via `workflow_dispatch` (inputs: correlation_id, mode)
   
2. **agent-executor.yml** (optional, via burst launcher)
   - Via `workflow_dispatch` (inputs: correlation_id, task_description, bash_commands, issue_number, branch_name)

## Bus Message Flow

```
Issue #216 Comments:

1. ACK Message (```bus block)
   - type: "ACK"
   - correlation_id: "cg-..."
   - intent: {...}

2. [Workflows Execute]

3. STATUS Message (```bus block)
   - type: "STATUS"
   - correlation_id: "cg-..." (same)
   - status: {...}
```

## Correlation ID Format

Auto-generated: `cg-YYYYMMDDTHHMMSSZ-RANDOM`  
Example: `cg-20251105T120000Z-12345`

Custom:
```bash
export CORRELATION_ID="cg-myproject-urgent-001"
./scripts/zero_relay_ack_execute_status.sh
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "gh: command not found" | Install GitHub CLI: `brew install gh` |
| "authentication required" | Run: `gh auth login` |
| "jq: command not found" | Install jq: `brew install jq` |
| Workflow doesn't trigger | Check enabled: `gh workflow list` |
| No output | Wait 30s, workflows take time to start |

## API Endpoints Used

All official GitHub REST API v3:
- `POST /repos/{owner}/{repo}/issues/{issue}/comments` - Bus messages
- `POST /repos/{owner}/{repo}/dispatches` - Repository dispatch
- `gh workflow run {workflow}` - Workflow dispatch (via CLI)

## SOP Compliance

✅ SOP v24.1 compliant  
✅ Correlation ID tracking  
✅ ACK → EXECUTE → STATUS pattern  
✅ Bus protocol (fenced JSON in Issue comments)  
✅ Zero-relay (no intermediate endpoints)  

## Examples

### Example 1: Quick Health Check
```bash
./scripts/quick_relay.sh "System health" "date && uptime"
```

### Example 2: Custom Correlation
```bash
export CORRELATION_ID="cg-deploy-$(date +%Y%m%d)-001"
./scripts/zero_relay_ack_execute_status.sh
```

### Example 3: Batch Tasks
```bash
cat > batch.txt <<EOF
{"task_description":"Update deps","bash_commands":"npm update"}
{"task_description":"Run linter","bash_commands":"npm run lint"}
{"task_description":"Build project","bash_commands":"npm run build"}
EOF

./scripts/burst_task_launcher.sh batch.txt
gh run watch  # Monitor execution
```

## Security Notes

- Scripts use GitHub CLI's built-in auth (no token handling)
- Workflows validate HMAC signatures
- Minimal permissions (contents: write, pull-requests: write, issues: write)
- Ephemeral branches for changes
- No secrets in logs or commits

## Next Steps

1. Run a test: `./scripts/quick_relay.sh "Test" "echo hello"`
2. Check bus: `gh issue view 216`
3. Monitor: `gh run watch`
4. Read full docs: `docs/ZERO_RELAY_PATTERN.md`
