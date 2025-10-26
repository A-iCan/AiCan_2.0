# Autonomy Sandbox - Core-Agent Communications Infrastructure

This directory contains the minimal, audited infrastructure for enabling immediate, safe local core-agent communications without user relay, plus monetization tracking capabilities.

## 🎯 Overview

The autonomy sandbox implements SOP v17.3.1 dual-lane secure relay architecture:

- **HMAC Lane**: For browser/sandbox agents (secrets server-side only)
- **JWT Lane**: For authenticated server agents (with allowlist validation)
- **Auto-Merge Worker**: Safe automation with dry-run default
- **Monetization**: Gumroad webhook for revenue tracking

## 📦 Components

### 1. Outbox Writer (`aican/agents/io/outbox_writer.py`)

Minimal append-only JSONL writer for safe agent-to-bus communication.

**Features:**
- ✅ Append-only operations (write-only, no read/modify)
- ✅ File locking (fcntl) for concurrent safety
- ✅ Environment variable configuration
- ✅ Graceful error handling
- ✅ Built-in smoke test

**Usage:**
```python
from aican.agents.io import write_to_outbox

# Write a message
success = write_to_outbox(
    message_type="STATUS",
    content={"status": "deployed", "service": "api"},
    agent_id="deploy_agent_v1",
    correlation_id="deploy-20251026"
)
```

**Environment Variables:**
- `AICAN_OUTBOX_PATH`: Override default outbox path (default: `/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl`)

**Testing:**
```bash
# Run smoke test
python3 aican/agents/io/outbox_writer.py

# Run full test suite
python3 tests/test_outbox_writer_standalone.py
```

### 2. Installer Script (`scripts/add_outbox_writer.sh`)

Idempotent script to inject outbox writer into agent entrypoints.

**Features:**
- ✅ Dry-run mode (safe preview)
- ✅ Syntax validation after edits
- ✅ Automatic backup and rollback
- ✅ Safe to run multiple times

**Usage:**
```bash
# Preview changes (dry-run)
./scripts/add_outbox_writer.sh --dry-run

# Install on all top agents
./scripts/add_outbox_writer.sh

# Install on specific agent
./scripts/add_outbox_writer.sh --agent execution_agent.py
```

**Target Agents:**
- `execution_agent.py`
- `deployment_agent.py`
- `ceo_task_handler.py`
- `master_orchestrator_tu.py`

### 3. Auto-Merge Worker (`.github/workflows/auto_merge_worker.yml`)

Safe automation workflow with dry-run default.

**Trigger Modes:**
- `pull_request`: Evaluate single PR on open/sync
- `schedule`: Sweep all open PRs every 2 hours
- `workflow_dispatch`: Manual trigger with dry-run option

**Safety Features:**
- ✅ Defaults to DRY-RUN mode
- ✅ Security gate validates secrets
- ✅ SVC compliance checks
- ✅ Audit artifact generation
- ✅ Telemetry to coordination bus

**Manual Trigger:**
```bash
# Via GitHub UI: Actions → Auto-Merge Worker → Run workflow
# Select dry_run: true/false
# Optionally specify PR number
```

### 4. Gumroad Webhook (`serverless/monetization/gumroad_webhook.py`)

Serverless function for monetization tracking.

**Features:**
- ✅ HMAC signature validation
- ✅ Email hashing for privacy (no PII)
- ✅ Fallback writer if import fails
- ✅ Local testing support

**Deployment:**
```bash
# Vercel deployment
vercel deploy serverless/monetization

# Local testing with ngrok
python3 serverless/monetization/gumroad_webhook.py
# In another terminal:
ngrok http 3000
```

**Environment Variables:**
- `GUMROAD_WEBHOOK_SECRET`: Optional webhook signature validation
- `AICAN_OUTBOX_PATH`: Path to outbox (inherited from system)

**Gumroad Setup:**
1. Log in to Gumroad dashboard
2. Navigate to product settings
3. Add webhook URL: `https://your-domain.vercel.app/api/gumroad-webhook`
4. Configure webhook secret in environment

### 5. SOP v17.3.1 (`DevAge/coordination/SOP_V17.3.1_UPDATE.json`)

Complete specification document for dual-lane secure relay.

**Contents:**
- Architecture overview
- Security model (HMAC + JWT)
- Message envelope specifications
- Deployment requirements
- Phased rollout plan
- Monitoring specifications

**Key Sections:**
- `security_model`: HMAC and JWT lane specifications
- `deployment_requirements`: Required repository secrets
- `rollout_plan`: 4-phase deployment strategy
- `monitoring_and_alerts`: Metrics and alert conditions

## 🔒 Security Configuration

### Required Repository Secrets

Configure these in GitHub repo settings (Settings → Secrets and variables → Actions):

```
SERVICE_JWT_PUBLIC_KEY       # RSA public key (PEM) for JWT validation
AGENT_ALLOWLIST              # Comma-separated agent IDs
ORCHESTRATOR_PRIVATE_KEY     # GitHub App private key
ORCHESTRATOR_APP_ID          # GitHub App ID
HMAC_SECRET_KEY             # Base64-encoded secret (min 32 bytes)
```

### Secret Generation

```bash
# Generate HMAC secret
openssl rand -base64 32

# Generate JWT key pair
openssl genrsa -out private_key.pem 2048
openssl rsa -in private_key.pem -pubout -out public_key.pem

# Format for GitHub Secrets (single line)
cat public_key.pem | tr -d '\n'
```

## 📋 Deployment Checklist

Follow SOP v17.3.1 rollout plan:

### Phase 1: Infrastructure Setup (Completed ✅)
- [x] Deploy outbox_writer.py
- [x] Create installer script
- [x] Create auto-merge workflow
- [x] Write SOP v17.3.1 spec
- [x] Create Gumroad webhook
- [x] Run tests (all passing)

### Phase 2: Bridge Daemon Setup
- [ ] Configure repository secrets
- [ ] Deploy cgcu-bridge.service to dev host
- [ ] Monitor logs for 24h
- [ ] Validate message flow from outbox to bus

### Phase 3: Agent Wiring
- [ ] Run installer script in dry-run mode
- [ ] Review diffs
- [ ] Apply changes to production agents
- [ ] Monitor SVC metrics
- [ ] Collect 48h of telemetry

### Phase 4: Enable Auto-Merge
- [ ] Verify SVC >= 90% for n >= 10 cycles
- [ ] Get GG (governance) approval
- [ ] Configure path whitelist
- [ ] Enable live mode (set dry_run: false)
- [ ] Monitor audit logs

## 🧪 Testing

### Unit Tests
```bash
# Standalone tests (no pytest required)
python3 tests/test_outbox_writer_standalone.py

# Pytest (if available)
pytest tests/test_outbox_writer.py -v
```

### Integration Tests
```bash
# Test outbox writer
export AICAN_OUTBOX_PATH="./DevAge/bus/outbox/bus_outbox.jsonl"
python3 aican/agents/io/outbox_writer.py

# Test installer script
./scripts/add_outbox_writer.sh --dry-run

# Test Gumroad webhook
python3 serverless/monetization/gumroad_webhook.py
```

### Smoke Test Results
```
✅ Outbox writer basic write
✅ Multiple concurrent writes
✅ Directory creation
✅ Envelope structure
✅ Installer dry-run
✅ Gumroad webhook
```

## 📊 Monitoring

### Metrics to Track

Per SOP v17.3.1, monitor these metrics:

```
outbox_write_success_rate       # % successful writes
bridge_validation_success_rate  # % valid signatures
messages_dropped_invalid_sig    # Count of dropped messages
automerge_dry_vs_live          # Ratio of dry-run to live
svc_coefficient                # Safe Value Coefficient (target >= 90%)
```

### Alert Conditions

```
bridge_daemon_down > 5min       # CRITICAL
invalid_signature_rate > 5%     # WARNING
automerge_outside_whitelist     # CRITICAL
svc_coefficient < 70%          # WARNING
```

## 🔍 Troubleshooting

### Outbox Writer Issues

**Permission Denied:**
```bash
# Check outbox directory permissions
ls -la DevAge/bus/outbox/

# Set correct permissions
chmod 755 DevAge/bus/outbox
chmod 644 DevAge/bus/outbox/bus_outbox.jsonl
```

**Import Error:**
```bash
# Ensure project root is in PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Or use absolute imports
python3 -m aican.agents.io.outbox_writer
```

### Installer Script Issues

**Syntax Errors After Edit:**
- Script automatically reverts on syntax errors
- Check backup files: `*.bak`
- Review Python syntax in target agents

### Auto-Merge Worker Issues

**Workflow Not Triggering:**
- Check workflow file syntax: `.github/workflows/auto_merge_worker.yml`
- Verify permissions in workflow file
- Check Actions tab for errors

**Missing Secrets:**
- Navigate to Settings → Secrets and variables → Actions
- Verify all required secrets are set
- Check security gate job output

### Gumroad Webhook Issues

**Signature Validation Failing:**
```python
# Verify webhook secret matches Gumroad
import os
print(os.environ.get('GUMROAD_WEBHOOK_SECRET'))
```

**Outbox Not Written:**
- Check `AICAN_OUTBOX_PATH` is set
- Verify directory exists and is writable
- Review function logs for errors

## 📚 References

- **SOP v17.3.1**: Complete specification in `DevAge/coordination/SOP_V17.3.1_UPDATE.json`
- **Bus Schema**: `DevAge/bus/README.md` (if exists)
- **Message Examples**: `DevAge/bus/outbox/sop_v17_3_1_envelopes.jsonl`
- **Test Suite**: `tests/test_outbox_writer*.py`

## 🤝 Contributing

When modifying these components:

1. **Run tests first** to ensure current state works
2. **Make minimal changes** to reduce regression risk
3. **Test after changes** with both unit and integration tests
4. **Update this README** if adding features
5. **Follow SOP v13** KASD/H0M/KIO principles
6. **Get code review** before merging

## ⚠️ Important Notes

### DO NOT:
- ❌ Commit secrets or API keys
- ❌ Enable live auto-merge without SVC validation
- ❌ Expose HMAC secrets to browser/client
- ❌ Store customer PII in messages
- ❌ Skip dry-run validation

### DO:
- ✅ Keep auto-merge in dry-run by default
- ✅ Validate all signatures before bus ingestion
- ✅ Monitor SVC metrics continuously
- ✅ Follow phased rollout plan
- ✅ Document all changes

---

**Version**: 1.0 (SOP v17.3.1)  
**Last Updated**: 2025-10-26  
**Maintainer**: AiCan Development Team
