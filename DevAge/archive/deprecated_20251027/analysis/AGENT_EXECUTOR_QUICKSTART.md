# Agent Executor — Quick Start

## 🚀 One-Line Deploy

```bash
cd /Users/nguythe/DevAge && ./scripts/deploy_agent_executor.sh
```

## 📋 What Was Created

### Core Files
- `.github/workflows/agent_executor.yml` — GitHub Actions workflow (scheduled + manual)
- `scripts/agent_runner.py` — JWT-based repository dispatcher
- `scripts/agent_loop_local.py` — Local persistent agent loop

### Operations Scripts (All Executable)
- `scripts/deploy_agent_executor.sh` — **One-shot deployment** ⭐
- `scripts/install_agent_service.sh` — Install local agent service (launchd)
- `scripts/agent_monitor.sh` — Health checks & monitoring
- `scripts/rollback_agent_executor.sh` — Emergency rollback

### Documentation
- `docs/AGENT_EXECUTOR_GUIDE.md` — Comprehensive guide

## 🔑 Prerequisites Checklist

Before running deploy script:

```bash
# 1. Verify tools installed
gh --version          # GitHub CLI
git --version         # Git
python3 --version     # Python 3.11+

# 2. Authenticate GitHub CLI
gh auth status

# 3. Verify repo access
gh repo view teano-uTTu-9788/AiCan_2.0

# 4. Check GitHub App installation
gh api repos/teano-uTTu-9788/AiCan_2.0/installation

# 5. Generate JWT keys (if not exists)
ssh-keygen -t rsa -b 4096 -m PEM -f ~/service_key.pem -N ""
ssh-keygen -f ~/service_key.pem -e -m PEM > ~/service_key_pub.pem
```

## 🎯 Step-by-Step Execution

### Step 1: Deploy

```bash
cd /Users/nguythe/DevAge
./scripts/deploy_agent_executor.sh
```

The script will:
1. ✅ Check prerequisites
2. ✅ Verify GitHub App installation
3. ✅ Create branch `copilot/enable-agent-executor`
4. ✅ Commit files
5. ✅ Push & create PR
6. ✅ Prompt for merge
7. ✅ Check/set secrets
8. ✅ Trigger test workflow run
9. ✅ Monitor first execution

### Step 2: Set Secrets (If Prompted)

```bash
# SERVICE_JWT_PRIVATE_KEY
gh secret set SERVICE_JWT_PRIVATE_KEY \
  --repo teano-uTTu-9788/AiCan_2.0 \
  --body "$(cat ~/service_key.pem)"

# AGENT_ALLOWLIST
gh secret set AGENT_ALLOWLIST \
  --repo teano-uTTu-9788/AiCan_2.0 \
  --body "AutonomousCodeImprover"

# Verify
gh secret list --repo teano-uTTu-9788/AiCan_2.0
```

### Step 3: Monitor First Run

```bash
# Health check
./scripts/agent_monitor.sh

# Watch workflow runs
gh run list --repo teano-uTTu-9788/AiCan_2.0 --workflow agent_executor.yml --limit 5

# Tail message bus
tail -f /Users/nguythe/DevAge/bus/message_bus.jsonl | grep agent-exec
```

### Step 4: Install Local Agent (Optional)

```bash
export AGENT_ID=AutonomousCodeImprover
export SLEEP_INTERVAL=60
./scripts/install_agent_service.sh

# Verify
launchctl list | grep com.devage.agent
tail -f /Users/nguythe/DevAge/logs/agent_AutonomousCodeImprover.log
```

## 🔍 Verification

### Workflow Success

```bash
# List runs
gh run list --repo teano-uTTu-9788/AiCan_2.0 --workflow agent_executor.yml --limit 5

# Expected: ✓ completed (HTTP 204 dispatch)

# Get latest run ID
RUN_ID=$(gh run list \
  --repo teano-uTTu-9788/AiCan_2.0 \
  --workflow agent_executor.yml \
  --limit 1 \
  --json databaseId \
  --jq '.[0].databaseId')

# Watch run
gh run watch $RUN_ID --repo teano-uTTu-9788/AiCan_2.0

# View logs
gh run view $RUN_ID --repo teano-uTTu-9788/AiCan_2.0 --log
```

### Bus Activity

```bash
# Check for agent-exec messages
tail -n 100 /Users/nguythe/DevAge/bus/message_bus.jsonl | grep agent-exec

# Expected: JSON with correlation_id like "AutonomousCodeImprover-<timestamp>"
```

### Local Agent Service

```bash
# Status
launchctl list | grep com.devage.agent.AutonomousCodeImprover

# Expected: PID (not -)

# Logs
tail -n 50 /Users/nguythe/DevAge/logs/agent_AutonomousCodeImprover.log

# Outbox
tail -n 20 /Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl
```

## 🛑 Rollback (If Needed)

```bash
./scripts/rollback_agent_executor.sh
```

Or manually:

```bash
# Disable workflow
gh api repos/teano-uTTu-9788/AiCan_2.0/actions/workflows/agent_executor.yml \
  --method PATCH -f state=disabled

# Stop local services
launchctl unload ~/Library/LaunchAgents/com.devage.agent.*.plist
```

## 📊 SVC Gating (Before Live Auto-Merge)

**CRITICAL:** Do NOT enable live auto-merge until:

1. ✅ **SVC ≥ 0.90** across N ≥ 10 cycles
2. ✅ Lower 95% Wilson bound ≥ 0.85
3. ✅ GG explicit sign-off

Keep auto-merge in **dry_run mode** until threshold met.

## 🔧 Manual Operations

### Trigger Manual Run

```bash
gh workflow run agent_executor.yml \
  --repo teano-uTTu-9788/AiCan_2.0 \
  --ref main \
  -f agent_id=AutonomousCodeImprover
```

### Disable Workflow (Emergency)

```bash
gh api repos/teano-uTTu-9788/AiCan_2.0/actions/workflows/agent_executor.yml \
  --method PATCH -f state=disabled
```

### Re-enable Workflow

```bash
gh api repos/teano-uTTu-9788/AiCan_2.0/actions/workflows/agent_executor.yml \
  --method PATCH -f state=active
```

## 📚 Full Documentation

See `docs/AGENT_EXECUTOR_GUIDE.md` for:
- Complete architecture
- Security controls
- Monitoring & alerts
- Troubleshooting
- Operations guide

## ✅ Success Criteria

System is operational when:
- ✅ Workflow runs successfully (HTTP 204 dispatch)
- ✅ JWT-signed directives appear in bus
- ✅ Bridge validates and processes
- ✅ No errors in agent logs
- ✅ Scheduled runs every 15 minutes
- ✅ Local agents posting to outbox (if installed)

## 🎯 What You Accomplished

This system enables:
- **Zero-relay coordination**: Agents communicate directly via bus
- **Secure authentication**: JWT-based identity verification
- **Full auditability**: Every action logged with verification
- **High availability**: Scheduled + persistent options
- **Safe rollback**: One-command emergency stop

Now agents can coordinate autonomously while maintaining security, observability, and governance. 🚀

