# Zero-Touch Automation Quick Start

**Version**: 1.0 (Standard Operating Procedure v24.1)  
**Purpose**: Remove human from coordination loop  
**Authority**: User directive (adversarial KIO verdict)  
**Correlation**: cursor-2-zero-touch-quickstart-1762315800

---

## Executive Summary

**Before**: Human drives every agent via interfaces → coordination fatigue

**After**: Events (Pull Request/cron/bus) trigger n8n → LangGraph → Bus autopilot posts ACK/STATUS → Subscription modes do heavy lifting → CI gates block regressions

**You**: Read daily STATUS digest, approve P0 escalations only

---

## Quick Start (Copy-Paste Terminal Commands)

### Step 1: Create Directories and Files

```bash
cd /Users/nguythe/DevAge/projects/AiCan_2.0

# Create directory structure
mkdir -p automation/bus automation/jules/backlog automation/jules/reports automation/telemetry aican/orchestration aican/services

# Files already created:
# - automation/bus/bus_autopilot.py
# - aican/orchestration/subscription_router_simple.py  
# - aican/services/quotas.yml
# - automation/langgraph/orchestrator_skeleton.py
# - .github/workflows/mergeproof_zero_touch.yml

echo "✅ Structure ready"
```

---

### Step 2: Start Bus Autopilot (Removes Manual ACK/STATUS)

```bash
cd /Users/nguythe/DevAge/projects/AiCan_2.0

# Set environment variables
export AICAN_BUS_IN="/Users/nguythe/DevAge/bus/message_bus.jsonl"
export AICAN_BUS_OUT="/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl"

# Start autopilot in background
nohup python3 automation/bus/bus_autopilot.py >/tmp/bus_autopilot.log 2>&1 &

# Save PID for later management
echo $! > /tmp/bus_autopilot.pid

echo "✅ Bus autopilot running (PID: $(cat /tmp/bus_autopilot.pid))"
echo "Logs: tail -f /tmp/bus_autopilot.log"
```

---

### Step 3: Start n8n Orchestration Hub (Event Layer)

```bash
# Start n8n via Docker
docker run -d \
  --name n8n-aican \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  --restart always \
  n8nio/n8n

echo "✅ n8n started: http://localhost:5678"
echo "Configure 3 flows: PR fan-out, Daily research, Bus bridge"
```

---

### Step 4: Verify Automation Active

```bash
# Check bus autopilot
ps aux | grep bus_autopilot.py | grep -v grep

# Check n8n
docker ps | grep n8n-aican

# Check bus outbox
tail -5 /Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl

echo "✅ Verification complete"
```

---

## What Happens Now (Zero-Touch Flow)

### Scenario 1: New Pull Request

1. **Event**: Pull Request opened on GitHub
2. **n8n**: Catches webhook, routes to Jules (if code changes)
3. **Jules**: Generates tests/fixes, opens nested Pull Request
4. **Claude**: Reviews changes (gate)
5. **Bus Autopilot**: Posts STATUS with verification
6. **CI Gates**: Run statistical validation
7. **Human**: Reviews Pull Request only if gates pass (10 percent expertise)

**Your Action**: Approve or reject final Pull Request (not coordination)

---

### Scenario 2: Daily Research

1. **Event**: Cron triggers at 09:00 UTC
2. **n8n**: Reads research backlog (automation/research/backlog.json)
3. **Gemini Deep Research**: 8-12 parallel tasks
4. **Bus Autopilot**: Posts single STATUS with all artifacts
5. **Human**: Reviews research summary (optional)

**Your Action**: Read daily digest, approve insights for action

---

### Scenario 3: Bus-Driven Task

1. **Event**: Message posted to bus with to: ["TU"]
2. **Bus Autopilot**: Reads message, posts COORDINATION ACK
3. **Bus Autopilot**: 30-second conflict window (Clear-Coordinate-Confirm)
4. **Bus Autopilot**: Routes to subscription service (Gemini/Jules/Claude)
5. **Bus Autopilot**: Posts STATUS with verification
6. **Human**: Only escalated to on P0 or gate failures

**Your Action**: None (unless escalated)

---

## Subscription Services Used (Zero Marginal Cost)

| Service | Use Case | Daily Limit | Cost |
|---------|----------|-------------|------|
| **Gemini Deep Think** | Planning, strategy | 150 calls | $0 (subscription) |
| **Gemini Deep Research** | Multi-source research | 80 calls | $0 (subscription) |
| **Gemini Code Execution** | Code analysis | 500 calls | $0 (subscription) |
| **Jules** | Code/tests/docs/PR | 200 tasks | $0 (subscription) |
| **Claude Sonnet** | Reviews, gates | 200 calls | $0 (subscription) |
| **Claude Opus** | P0 emergencies only | 5 calls | $0 (subscription) |

**Metered Fallback**: Only when subscription quotas exceeded (with budget protection)

---

## Monitoring

### Daily Digest (Automated)

**Posted to**: Team Bus (Issue #216)  
**Schedule**: Daily at 18:00 UTC  
**Content**:
- Tasks executed today (count by type)
- Subscription usage (Jules, Gemini, Claude)
- Pull Requests created
- Gates passed/failed
- P0 escalations (if any)

---

### Manual Checks (Weekly)

```bash
# Bus autopilot status
cat /tmp/bus_autopilot.log | grep -E "ERROR|WARN" | tail -20

# n8n workflow status
curl http://localhost:5678/rest/executions | jq '.data[] | {workflow, status, duration}'

# Quota usage
cat .github/agent_state/quotas/*.json | jq '{resource, used, remaining, usage_pct: (.used / .limit * 100)}'
```

---

## Stop Conditions (When to Intervene)

**Stop bus autopilot if**:
- Error rate > 10 percent (check logs)
- Quota consistently at 100 percent (increase limits)
- Duplicate ACKs detected (conflict window too short)

**Stop n8n workflows if**:
- Workflow failure rate > 20 percent
- Execution time > 45 minutes consistently
- Webhook delivery failures

**Escalate to human if**:
- P0 security issue detected
- Statistical gate blocks critical Pull Request
- Subscription quota exhausted and metered fallback also fails

---

## Guardrails (Maintained)

✅ **10 Percent Human Expertise**: Pull Request approval required  
✅ **Zero Regression**: Statistical gates block harmful changes  
✅ **Subscription-First**: Gemini/Jules/Claude before metered APIs  
✅ **Event-Driven**: No polling (capacity-efficient)  
✅ **Audit Trail**: All STATUS messages to bus, telemetry logged

---

## Stop Point (User Directive Override)

**Previous**: 1 week validation before new features  
**User Directive**: Implement zero-touch automation now  
**Status**: Proceeding per user override

**New Stop Point**: After 24-48 hours of zero-touch operation:
- Review daily digests
- Check error rates
- Verify subscription usage within limits
- Assess Pull Request quality from automated tasks

**Then**: Decide to scale up, adjust, or roll back

---

## Cleanup (If Needed)

```bash
# Stop bus autopilot
kill $(cat /tmp/bus_autopilot.pid)

# Stop n8n
docker stop n8n-aican
docker rm n8n-aican

# Remove logs
rm /tmp/bus_autopilot.log /tmp/bus_autopilot.pid
```

---

**Authority**: User directive (zero-touch automation)  
**Compliance**: Standard Operating Procedure v24.1 (subscription-first, gates maintained)  
**Status**: READY TO START (run commands in Step 2 and Step 3)

