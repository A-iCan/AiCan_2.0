# Agent Health & CI/CD Deployment Guide

**For Solo Founders - Simple, Scientific, Production-Ready**

Created: 2025-11-18
Author: CC (Claude Code)
SOP: v25.1 Anti-Hallucination Protocol Compliant

---

## 📋 Overview

This guide provides a simple, one-command deployment system for AiCan's autonomous agents with built-in health monitoring and scientific method gates (H0M).

**What You Get:**
- ✅ Automated health checks (system, agents, monetization)
- ✅ Scientific method gates (H0M: Hypothesis-Outcome-Measurement)
- ✅ Cloud Build integration (no GitHub Actions needed)
- ✅ One-command deployment (`make deploy-agents`)
- ✅ Real-time monitoring and metrics

---

## 🚀 Quick Start (3 Commands)

### 1. Check Agent Health
```bash
make agent-health-quick
```

**What it does:** Fast health check (2-5 seconds)
- ✅ System resources (CPU, memory, disk)
- ✅ Python environment and dependencies
- ✅ Critical files present

**Expected output:**
```
================================================================================
🏥 AGENT HEALTH CHECK REPORT
================================================================================
Overall Status: ✅ PASS
...
Exit Code: 0
```

### 2. Run Full Health Check
```bash
make agent-health-full
```

**What it does:** Comprehensive check (10-30 seconds)
- ✅ All quick checks PLUS:
- ✅ Agent process status
- ✅ Health endpoint validation
- ✅ Database connectivity
- ✅ Monetization experiments

### 3. Deploy to Production
```bash
make deploy-agents
```

**What it does:** Complete deployment pipeline
1. Runs full health check
2. Validates monetization experiments
3. Triggers Cloud Build deployment
4. Deploys to GCP Cloud Run

---

## 🏥 Health Check Modes

### Quick Mode (CI-Friendly)
**Use for:** Fast feedback in development, CI/CD pre-checks
```bash
python3 scripts/agent_health_check.py --mode quick
# OR
make agent-health-quick
```

**Checks:**
- System resources (CPU, RAM, disk)
- Python environment
- Critical files

**Duration:** 2-5 seconds
**Exit codes:** 0 (pass), 1 (fail), 2 (warnings)

### Full Mode (Comprehensive)
**Use for:** Pre-deployment validation, thorough testing
```bash
python3 scripts/agent_health_check.py --mode full
# OR
make agent-health-full
```

**Checks:**
- All quick checks PLUS:
- Agent processes running
- Health endpoints responding
- Database connectivity
- Full system validation

**Duration:** 10-30 seconds
**Exit codes:** 0 (pass), 1 (fail), 2 (warnings)

### Monetization Mode (MergeProof)
**Use for:** Validating revenue experiments, business logic
```bash
python3 scripts/agent_health_check.py --mode monetization
# OR
make agent-health-monetization
```

**Checks:**
- Monetization script imports
- Cost tracking validation
- Offer slot logic
- Revenue experiment gates (H0M)

**Duration:** 5-10 seconds
**Exit codes:** 0 (pass), 1 (fail), 2 (warnings)

---

## 🔬 Scientific Method Gates (H0M)

All deployments follow the **H0M (Hypothesis-Outcome-Measurement)** framework:

### What is H0M?

**H** - Hypothesis: Clear statement of expected behavior
**0** - Outcome: Measurable success criteria
**M** - Measurement: Data-driven validation

### Example: Monetization Deployment

**Hypothesis:**
> "If we deploy monetization module v2, then cost tracking accuracy will improve by 15%"

**Outcome Criteria:**
- All monetization scripts import successfully
- No critical errors in cost logger
- Offer slot validation passes

**Measurement:**
```bash
make agent-health-monetization
```

**Decision Rules:**
- Exit code 0 → Deploy (hypothesis validated)
- Exit code 1 → Block (hypothesis rejected)
- Exit code 2 → Review (warnings, human judgment needed)

---

## 🐳 Cloud Build Integration

### Pipeline Stages

The `cloudbuild-agent-health.yaml` pipeline has 7 stages:

```
Stage 0: Setup Environment
  └─> Install dependencies

Stage 1: Quick Health Check
  └─> Fast validation (2-5s)

Stage 2: Scientific Gate (H0M)
  └─> Monetization experiments

Stage 3: Full Health Check
  └─> Comprehensive validation

Stage 4: Unit Tests
  └─> Regression protection

Stage 5: Build Docker Images
  └─> Container packaging

Stage 6: Deploy to Cloud Run
  └─> Production deployment (main branch only)

Stage 7: Post-Deployment Validation
  └─> Smoke tests
```

### Triggering a Build

**Manual deployment:**
```bash
gcloud builds submit --config=cloudbuild-agent-health.yaml
```

**Via Makefile (recommended):**
```bash
make deploy-health-monitor
```

**Automatic triggers:**
- Push to `main` branch → Full pipeline
- Push to feature branch → Validation only (no deploy)

---

## 🤖 Autonomous Agents

### Starting Agents Locally

#### 1. Start All Autonomous Agents
```bash
make start-agents
```

**What it starts:**
- Research Agent (port 8001)
- Code Agent (port 8002)
- Data Agent (port 8003)
- Testing Agent (port 8004)
- Deployment Agent (port 8005)
- Monitoring Agent (port 8006)

**Health endpoints:**
```bash
curl http://localhost:8001/health  # Research Agent
curl http://localhost:8002/health  # Code Agent
# ... etc
```

#### 2. Start Tu Orchestrator (Autonomous Task Processor)
```bash
make start-tu-orchestrator
```

**What it does:**
- Polls Team Bus (Issue #216) for tasks
- Executes tasks with self-healing retry logic
- Circuit breaker pattern for fault tolerance
- Real-time performance metrics

**Features:**
- ✅ Exponential backoff retry (AWS pattern)
- ✅ Circuit breaker (Google Cloud pattern)
- ✅ Saga compensation (Azure pattern)
- ✅ Distributed tracing

#### 3. Start Health Monitoring Service
```bash
make start-health-service
```

**What it monitors:**
- Agent process status
- System resource utilization
- Health endpoint responses
- Database connectivity
- External API availability

**Access dashboard:**
```bash
# Health report (JSON)
curl http://localhost:8080/health

# Latest report file
cat /app/logs/latest_health_report.json
```

---

## 📊 Monitoring & Metrics

### Real-Time Metrics

**System metrics:**
```bash
make metrics
```

**Agent health (JSON):**
```bash
make agent-health-json
```

**Sample output:**
```json
{
  "overall_status": "PASS",
  "checks": [...],
  "summary": {
    "PASS": 8,
    "WARN": 1,
    "FAIL": 0,
    "SKIP": 2
  },
  "duration_seconds": 12.45,
  "exit_code": 0
}
```

### Performance Metrics (Tu Orchestrator)

When running `start-tu-orchestrator`, you get real-time metrics:

```
Throughput:
- Tasks Received: 127
- Tasks Completed: 124
- Success Rate: 97.6%

Latency:
- P95 Latency: 234ms

Self-Healing:
- Retry Successes: 18
- Circuit Breaker Trips: 2
- Self-Healing Rate: 94.7%

Circuit Breaker: CLOSED (healthy)
```

---

## 🔧 Troubleshooting

### Health Check Fails

**Problem:** `agent-health-quick` returns exit code 1

**Solutions:**

1. **Check dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Verify critical files:**
   ```bash
   ls -la aican/api.py
   ls -la aican/deployment/autonomous_agent_system.py
   ```

3. **Check system resources:**
   ```bash
   df -h  # Disk space
   free -h  # Memory
   top  # CPU
   ```

### Cloud Build Fails

**Problem:** `gcloud builds submit` fails

**Solutions:**

1. **Check GCP credentials:**
   ```bash
   gcloud auth list
   gcloud config get-value project
   ```

2. **Verify Cloud Build API enabled:**
   ```bash
   gcloud services enable cloudbuild.googleapis.com
   ```

3. **Check logs:**
   ```bash
   gcloud builds list --limit=5
   gcloud builds log <BUILD_ID>
   ```

### Agents Not Starting

**Problem:** `make start-agents` fails

**Solutions:**

1. **Check port availability:**
   ```bash
   lsof -i :8001  # Check if port is in use
   ```

2. **Check Redis (if required):**
   ```bash
   redis-cli ping  # Should return PONG
   ```

3. **Check logs:**
   ```bash
   tail -f logs/agent.log
   ```

---

## 🎯 Best Practices for Solo Founders

### Daily Workflow

**Morning routine:**
```bash
# 1. Check agent health
make agent-health-quick

# 2. Start local agents for development
make start-agents

# 3. Monitor metrics
make metrics
```

**Before deploying:**
```bash
# 1. Full health check
make agent-health-full

# 2. Validate monetization
make agent-health-monetization

# 3. Deploy if all pass
make deploy-agents
```

**Monitoring production:**
```bash
# Check Cloud Run services
gcloud run services list

# View logs
gcloud run services logs read aican-health-monitor --limit=50

# Get health status
curl https://YOUR-SERVICE-URL/health
```

### Cost Optimization

**Development:**
- Use `make agent-health-quick` (fast, cheap)
- Start only needed agents locally
- Use Cloud Build for final validation

**Production:**
- Cloud Run scales to zero (no idle costs)
- Health checks run every 60s (minimal cost)
- Autonomous agents use exponential backoff (reduces API calls)

### Security Best Practices

1. **Never commit secrets:**
   ```bash
   # Use Secret Manager
   gcloud secrets create ANTHROPIC_API_KEY --data-file=-
   ```

2. **Use service accounts:**
   ```bash
   gcloud iam service-accounts create aican-agent
   ```

3. **Restrict Cloud Run:**
   ```bash
   # Require authentication
   --no-allow-unauthenticated
   ```

---

## 📚 Reference

### File Locations

| Component | File Path |
|-----------|-----------|
| Health check script | `scripts/agent_health_check.py` |
| Cloud Build config | `cloudbuild-agent-health.yaml` |
| Makefile commands | `Makefile` (lines 123-221) |
| Autonomous agents | `aican/deployment/autonomous_agent_system.py` |
| Tu orchestrator | `aican/agents/autonomous_tu_orchestrator.py` |
| Health monitor | `monitoring/health-check-service.py` |

### Exit Codes

| Code | Meaning | Action |
|------|---------|--------|
| 0 | All checks passed | Safe to deploy |
| 1 | Critical failures | DO NOT deploy, fix issues |
| 2 | Warnings detected | Review, may deploy with caution |

### Environment Variables

| Variable | Purpose | Required? |
|----------|---------|-----------|
| `ANTHROPIC_API_KEY` | Claude API access | Yes (production) |
| `GOOGLE_APPLICATION_CREDENTIALS` | GCP auth | Yes (local dev) |
| `PROJECT_ID` | GCP project | Yes (deployment) |
| `REGION` | Cloud Run region | No (defaults to us-central1) |

---

## 🆘 Getting Help

### Quick Reference
```bash
# Show all agent commands
make help-agents

# Check Makefile targets
make -n agent-health-full

# View Cloud Build config
cat cloudbuild-agent-health.yaml
```

### Support Resources

1. **Documentation:** `docs/` directory
2. **SOP:** `.claude/UNIFIED_SOP_V25_1.md`
3. **Team Bus:** GitHub Issue #216
4. **Health logs:** `/app/logs/health_report_*.json`

---

## 📝 Changelog

### 2025-11-18 - Initial Release
- ✅ Agent health check script (`scripts/agent_health_check.py`)
- ✅ Cloud Build integration (`cloudbuild-agent-health.yaml`)
- ✅ Makefile commands for solo founders
- ✅ H0M scientific method gates
- ✅ MergeProof monetization validation
- ✅ Comprehensive documentation

---

**End of Guide**

For questions or issues, check Team Bus (GitHub Issue #216) or run `make help-agents`.
