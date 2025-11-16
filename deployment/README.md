# AiCan Agent Persistence Layer - Production Deployment

**Purpose:** Enable persistent, autonomous execution of the Master TAA Agent using production-grade process management.

**Author:** CC (Claude Code)
**Date:** 2025-11-16
**SOP:** v25.1 Anti-Hallucination Protocol Compliant
**Framework:** H0M + KIO + F²S²

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Deployment Options](#deployment-options)
3. [systemd Deployment (Linux Servers)](#systemd-deployment-linux-servers)
4. [Docker + Supervisor Deployment](#docker--supervisor-deployment)
5. [Cloud Run + Scheduler Deployment](#cloud-run--scheduler-deployment-gcp)
6. [Validation & Testing](#validation--testing)
7. [Monitoring & Operations](#monitoring--operations)
8. [Troubleshooting](#troubleshooting)

---

## Overview

### What This Solves

**Problem:** Agents are stateless and don't persist between invocations. Manual restarts required.

**Solution:** Production-grade persistence layer with:
- Automatic restart on crash
- Health monitoring
- Resource limits
- Security hardening
- Cloud-native integration

### Architecture Patterns

```
┌─────────────────────────────────────────────────┐
│         Deployment Option Matrix                │
├─────────────┬────────────────┬──────────────────┤
│ Environment │ Solution       │ Process Manager  │
├─────────────┼────────────────┼──────────────────┤
│ Linux VM    │ systemd        │ systemd          │
│ Docker      │ Supervisor     │ Supervisor       │
│ GCP         │ Cloud Scheduler│ Cloud Run Jobs   │
│ Kubernetes  │ DaemonSet      │ kubelet          │
└─────────────┴────────────────┴──────────────────┘
```

---

## Deployment Options

### Decision Matrix

| Use Case | Deployment Method | Files |
|----------|-------------------|-------|
| Production Linux server (VM, bare metal) | systemd | `deployment/systemd/` |
| Docker containers | Supervisor | `deployment/supervisor/` |
| GCP Cloud Run (serverless) | Cloud Scheduler + Run Jobs | `services/orchestrator/` |
| Local development | Bash script | `START_AGENTS_PERSISTENT.sh` |

---

## systemd Deployment (Linux Servers)

### Prerequisites

- Linux with systemd (Ubuntu 18.04+, Debian 10+, RHEL 7+)
- Python 3.10+
- sudo access

### Quick Install

```bash
# Clone repository
cd /opt
sudo git clone https://github.com/A-iCan/AiCan_2.0.git aican
cd aican

# Run installation script
sudo chmod +x deployment/scripts/install_systemd_service.sh
sudo ./deployment/scripts/install_systemd_service.sh
```

### Service Management

```bash
# Start service
sudo systemctl start aican-master-taa-agent

# Stop service
sudo systemctl stop aican-master-taa-agent

# Restart service
sudo systemctl restart aican-master-taa-agent

# View status
sudo systemctl status aican-master-taa-agent

# View logs (follow)
sudo journalctl -u aican-master-taa-agent -f

# View logs (last 100 lines)
sudo journalctl -u aican-master-taa-agent -n 100
```

---

## Docker + Supervisor Deployment

### Build and Run

```bash
# Build image
docker build -f deployment/docker/Dockerfile.persistence -t aican-taa-agent:latest .

# Run container
docker run -d \
  --name aican-taa-agent \
  --restart unless-stopped \
  -p 8080:8080 \
  -v $(pwd)/logs:/app/logs \
  -v $(pwd)/.aican:/app/.aican \
  -e ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY} \
  aican-taa-agent:latest

# Check status
docker ps | grep aican-taa-agent

# View logs
docker logs -f aican-taa-agent
```

---

## Cloud Run + Scheduler Deployment (GCP)

### Deploy

```bash
# 1. Build and push container
gcloud builds submit --tag gcr.io/PROJECT_ID/aican-taa-agent:latest

# 2. Create Cloud Run Job
gcloud run jobs create aican-taa-agent \
  --image gcr.io/PROJECT_ID/aican-taa-agent:latest \
  --region us-central1 \
  --memory 2Gi

# 3. Create Cloud Scheduler trigger (hourly)
gcloud scheduler jobs create http aican-taa-agent-hourly \
  --location us-central1 \
  --schedule "0 */1 * * *" \
  --uri "https://us-central1-run.googleapis.com/..."
```

---

## Validation & Testing

### Health Check Validation

```bash
# Liveness probe
curl http://localhost:8080/health/live

# Readiness probe
curl http://localhost:8080/health/ready

# Metrics (Prometheus format)
curl http://localhost:8080/metrics
```

---

## Monitoring & Operations

### Key Metrics

| Metric | Threshold | Action |
|--------|-----------|--------|
| `aican_taa_agent_up` | = 1 | Alert if 0 for > 5 min |
| `aican_taa_heartbeat_age_seconds` | < 60 | Alert if > 120 |
| Restart rate | < 5/hour | Investigate if > 10/hour |

---

## Troubleshooting

### Service Won't Start

```bash
# Check systemd logs
sudo journalctl -u aican-master-taa-agent -n 100 --no-pager

# Check permissions
ls -la /opt/aican/.aican
```

### Restart Loop

```bash
# Check restart count
systemctl show aican-master-taa-agent | grep NRestarts

# View recent crashes
sudo journalctl -u aican-master-taa-agent --since "1 hour ago" | grep -i error
```

---

## Hypothesis & Success Criteria (H0M Framework)

**H0:** Implementing systemd/Supervisor persistence will achieve:
- Agent uptime ≥ 99.9% (< 43 minutes downtime/month)
- Auto-recovery from crashes in < 30 seconds
- Zero manual interventions for restarts

**Validation Period:** 7 days
**Sample Size:** n ≥ 30 uptime measurements
**Statistical Test:** t-test for uptime mean ≥ 99.9%
**Significance:** p < 0.05

**KIO Decision:**
- NNP ≥ 0.70: **KEEP** - Promote to production
- NNP 0.40-0.69: **INTEGRATE** - Hybrid approach
- NNP < 0.40: **OMIT** - Revert to manual

---

## References

- **systemd Documentation:** https://www.freedesktop.org/software/systemd/man/
- **Google SRE Book:** https://sre.google/sre-book/
- **Supervisor Documentation:** http://supervisord.org/
- **H62 Persistence Blueprint:** `DevAge/architecture/persistence_blueprint.md`

---

**Previous deployment information:** See `README.old.md`
