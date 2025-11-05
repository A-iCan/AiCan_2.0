# n8n Integration for Zero-Touch Automation

**Version**: 1.0 (Standard Operating Procedure v24.1)  
**Purpose**: Event-driven orchestration (removes human from coordination loop)  
**Authority**: User directive (zero-touch automation)

---

## Quick Start

### 1. Start n8n Docker Container

```bash
docker run -d \
  --name n8n-aican \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  --restart always \
  n8nio/n8n
```

**Access**: http://localhost:5678

---

## Three Core Flows

### Flow A: GitHub Pull Request → Jules → Claude Review → Status

**Trigger**: GitHub webhook (pull_request events)

**Steps**:
1. **Webhook Trigger** (GitHub Pull Request opened/synchronized)
2. **Parse PR** (extract files changed, description)
3. **Route to Jules** (if code changes detected)
4. **Jules Execution** (tests, lint fixes, docs)
5. **Claude Review Gate** (quality check)
6. **Post STATUS to Bus** (with verification block)

**Credentials Needed**:
- GitHub token (for API access)
- Jules API key (or use Gemini as substitute)
- Claude API key (for review gate)

**Configuration**:
```json
{
  "nodes": [
    {"type": "n8n-nodes-base.webhook", "name": "GitHub PR Webhook"},
    {"type": "n8n-nodes-base.httpRequest", "name": "Call Jules API"},
    {"type": "n8n-nodes-base.httpRequest", "name": "Claude Review"},
    {"type": "n8n-nodes-base.executeCommand", "name": "Post to Bus"}
  ]
}
```

---

### Flow B: Daily Research (Gemini Deep Research)

**Trigger**: Cron (daily at 09:00 UTC)

**Steps**:
1. **Cron Trigger** (09:00 UTC daily)
2. **Read Research Backlog** (automation/research/backlog.json)
3. **Fan-Out** (8-12 parallel Gemini Deep Research tasks)
4. **Collect Results** (wait for all parallel tasks)
5. **Summarize** (single STATUS message with multiple artifacts)
6. **Post to Bus** (structured status)

**Credentials Needed**:
- Gemini API key (Deep Research mode)

**Configuration**:
```json
{
  "nodes": [
    {"type": "n8n-nodes-base.cron", "name": "Daily Trigger", "parameters": {"cronExpression": "0 9 * * *"}},
    {"type": "n8n-nodes-base.readFile", "name": "Read Backlog"},
    {"type": "n8n-nodes-base.splitInBatches", "name": "Fan-Out", "parameters": {"batchSize": 12}},
    {"type": "n8n-nodes-base.httpRequest", "name": "Gemini Deep Research"},
    {"type": "n8n-nodes-base.aggregate", "name": "Collect Results"},
    {"type": "n8n-nodes-base.executeCommand", "name": "Post Summary"}
  ]
}
```

---

### Flow C: Bus Webhook → GitHub Actions Dispatch

**Trigger**: Webhook from bus autopilot (automation/bus/bus_autopilot.py)

**Steps**:
1. **Webhook Trigger** (bus autopilot POST)
2. **Parse Task** (extract type, priority, correlation_id)
3. **Route Decision** (subscription_router.py logic)
4. **Dispatch** (GitHub Actions workflow_dispatch)
5. **Monitor** (wait for workflow completion)
6. **Post STATUS** (with workflow results)

**Credentials Needed**:
- GitHub token (workflow_dispatch permission)

**Configuration**:
```json
{
  "nodes": [
    {"type": "n8n-nodes-base.webhook", "name": "Bus Webhook"},
    {"type": "n8n-nodes-base.code", "name": "Route Task"},
    {"type": "n8n-nodes-base.httpRequest", "name": "GitHub Actions Dispatch"},
    {"type": "n8n-nodes-base.wait", "name": "Monitor Completion"},
    {"type": "n8n-nodes-base.executeCommand", "name": "Post to Bus"}
  ]
}
```

---

## Integration Points

### Bus Autopilot → n8n

**Method 1: n8n Webhook** (recommended)
```python
# In bus_autopilot.py execute() function
import requests
response = requests.post(
    "http://localhost:5678/webhook/bus-task",
    json=task
)
```

**Method 2: File Watch**
```javascript
// n8n node: Watch bus outbox
{
  "type": "n8n-nodes-base.fileWatch",
  "parameters": {
    "path": "/Users/nguythe/DevAge/bus/outbox/"
  }
}
```

---

### n8n → GitHub Actions

**Workflow Dispatch** (recommended):
```javascript
// n8n HTTP Request node
{
  "method": "POST",
  "url": "https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/actions/workflows/agent-executor.yml/dispatches",
  "authentication": "headerAuth",
  "headers": {
    "Authorization": "Bearer {{$credentials.githubToken}}",
    "Accept": "application/vnd.github+json"
  },
  "body": {
    "ref": "main",
    "inputs": {
      "task_description": "{{$json.task}}",
      "bash_commands": "{{$json.commands}}",
      "issue_number": "{{$json.issue}}"
    }
  }
}
```

---

## Monitoring and Alerts

### Dashboard (n8n Built-In)

- Workflow execution history
- Success/failure rates
- Execution times
- Active workflow count

### Telemetry Integration

n8n can write to telemetry file:
```javascript
// Execute Command node
const fs = require('fs');
const event = {
  event: "n8n_workflow_complete",
  timestamp: new Date().toISOString(),
  workflow: "{{$workflow.name}}",
  status: "{{$json.status}}",
  duration_ms: {{$json.duration}}
};
fs.appendFileSync('/Users/nguythe/DevAge/bus/telemetry.jsonl', JSON.stringify(event) + '\n');
```

---

## Stop Point (User Directive Override)

**Previous Stop Point**: 1 week validation  
**User Directive**: Implement zero-touch automation now  
**Status**: Proceeding per user override

**Validation Plan**:
- Run bus autopilot for 24 hours
- Monitor n8n workflow execution
- Verify structured STATUS messages
- Check capacity usage

**Re-evaluate**: After 24-48 hours of zero-touch operation

---

**Authority**: User Directive (zero-touch automation)  
**Compliance**: Standard Operating Procedure v24.1 (subscription-first, blocking gates)  
**Status**: SKELETON READY (replace stubs with actual implementations)

