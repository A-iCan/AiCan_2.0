# AiCan 2.0 Agent Deployment Guide

**Production-Grade Deployment with Systemd & Supervisor**

## 🎯 Overview

This guide covers deploying AiCan Master Agents using production-grade process managers:

- **Systemd** (Bare metal, VMs, AWS EC2, GCP Compute Engine)
- **Supervisor** (Docker, Kubernetes, Cloud Run, AWS ECS)

Both configurations follow SRE best practices from Google, AWS, and Meta.

## 📋 Table of Contents

1. [Architecture](#architecture)
2. [Prerequisites](#prerequisites)
3. [Systemd Deployment](#systemd-deployment)
4. [Supervisor/Docker Deployment](#supervisor-docker-deployment)
5. [Verification & Testing](#verification--testing)
6. [Operations & Monitoring](#operations--monitoring)
7. [Troubleshooting](#troubleshooting)

---

## 🏗️ Architecture

### Master Agents

| Agent | Purpose | Resource Limits |
|-------|---------|----------------|
| **Master TAA Agent** | Autonomous lead processing & monetization | 2GB RAM, 100% CPU |
| **Master Tu Orchestrator** | CEO-level strategic orchestration (KASD) | 4GB RAM, 200% CPU |

### Process Management Comparison

| Feature | Systemd | Supervisor |
|---------|---------|-----------|
| **Platform** | Linux (bare metal, VMs) | Docker, Kubernetes |
| **Auto-restart** | ✅ `Restart=always` | ✅ `autorestart=true` |
| **Resource limits** | ✅ MemoryMax, CPUQuota | ⚠️ Docker-level limits |
| **Security hardening** | ✅ 50+ directives | ⚠️ Container-level |
| **Health checks** | ⚠️ Manual | ✅ Built-in HTTP |
| **Zero-downtime** | ⚠️ Reload required | ✅ Rolling updates |

**Recommendation:**
- **Systemd**: Production VMs, dedicated servers
- **Supervisor**: Cloud-native deployments (Cloud Run, ECS, K8s)

---

## 📦 Prerequisites

### Common Requirements

```bash
# Python 3.10+
python3 --version  # Should be ≥ 3.10

# Git
git --version

# Project dependencies
cd /path/to/AiCan_2.0
pip install -r requirements.txt
```

### Systemd-Specific

```bash
# Linux with systemd (Ubuntu 20.04+, Debian 11+, RHEL 8+)
systemctl --version  # Should show systemd 245+

# Root/sudo access
sudo whoami  # Should return 'root'
```

### Docker-Specific

```bash
# Docker 20.10+
docker --version

# Docker Compose (optional)
docker-compose --version
```

---

## 🚀 Systemd Deployment

### Quick Start

```bash
# 1. Clone repository
git clone https://github.com/A-iCan/AiCan_2.0.git
cd AiCan_2.0

# 2. Run installation script
sudo ./deployment/systemd/install_systemd_services.sh install

# 3. Verify services are running
sudo systemctl status aican-agents.target
```

### Manual Installation

#### Step 1: Create User & Directories

```bash
# Create dedicated user
sudo useradd -r -s /bin/bash -d /opt/aican -m aican

# Create required directories
sudo mkdir -p /opt/aican/{logs,.aican}
sudo chown -R aican:aican /opt/aican
sudo chmod 750 /opt/aican/{logs,.aican}
```

#### Step 2: Install Project Files

```bash
# Copy project to /opt/aican
sudo rsync -a --exclude='.git' ./ /opt/aican/
sudo chown -R aican:aican /opt/aican
```

#### Step 3: Install Service Files

```bash
# Copy service definitions
sudo cp deployment/systemd/aican-master-taa-agent.service /etc/systemd/system/
sudo cp deployment/systemd/aican-master-tu-orchestrator.service /etc/systemd/system/
sudo cp deployment/systemd/aican-agents.target /etc/systemd/system/

# Set permissions
sudo chmod 644 /etc/systemd/system/aican-*.service
sudo chmod 644 /etc/systemd/system/aican-agents.target

# Reload systemd
sudo systemctl daemon-reload
```

#### Step 4: Enable & Start Services

```bash
# Enable services (start on boot)
sudo systemctl enable aican-master-taa-agent.service
sudo systemctl enable aican-master-tu-orchestrator.service
sudo systemctl enable aican-agents.target

# Start all agents
sudo systemctl start aican-agents.target

# Verify
sudo systemctl status aican-agents.target
```

### Service Management Commands

```bash
# Start all agents
sudo systemctl start aican-agents.target

# Stop all agents
sudo systemctl stop aican-agents.target

# Restart all agents
sudo systemctl restart aican-agents.target

# Status
sudo systemctl status aican-agents.target

# Individual service control
sudo systemctl restart aican-master-taa-agent.service

# View logs (real-time)
sudo journalctl -u aican-master-taa-agent.service -f

# View logs (last 100 lines)
sudo journalctl -u aican-master-taa-agent.service -n 100

# View logs (since boot)
sudo journalctl -u aican-master-taa-agent.service -b
```

### Security Analysis

```bash
# Analyze security posture (target: < 5.0)
sudo systemd-analyze security aican-master-taa-agent.service
sudo systemd-analyze security aican-master-tu-orchestrator.service

# Expected output: Overall exposure level: 3.2 (OK) 👍
```

---

## 🐳 Supervisor/Docker Deployment

### Quick Start

```bash
# 1. Navigate to project
cd /path/to/AiCan_2.0

# 2. Build and start container
./deployment/docker/deploy_supervisor.sh start

# 3. Verify agents are running
./deployment/docker/deploy_supervisor.sh status
```

### Manual Docker Deployment

#### Step 1: Build Image

```bash
# Build with Supervisor + health checks
docker build \
  -f deployment/docker/Dockerfile.persistence \
  -t aican/master-agents:latest \
  .
```

#### Step 2: Run Container

```bash
# Run with health checks
docker run -d \
  --name aican-master-agents \
  --restart unless-stopped \
  -p 8080:8080 \
  -p 8000:8000 \
  -v $(pwd)/.aican:/app/.aican \
  -v $(pwd)/logs:/app/logs \
  -e PYTHONUNBUFFERED=1 \
  -e LOG_LEVEL=INFO \
  --health-cmd="curl -f http://localhost:8080/health/ready || exit 1" \
  --health-interval=30s \
  --health-timeout=10s \
  --health-retries=3 \
  --health-start-period=40s \
  aican/master-agents:latest
```

#### Step 3: Verify Running

```bash
# Check container status
docker ps --filter "name=aican-master-agents"

# Check Supervisor status (inside container)
docker exec aican-master-agents supervisorctl status

# Expected output:
# master-taa-agent         RUNNING   pid 12, uptime 0:01:30
# master-tu-orchestrator   RUNNING   pid 13, uptime 0:01:30
# health-check-server      RUNNING   pid 14, uptime 0:01:30
```

### Docker Management Commands

```bash
# Start container
./deployment/docker/deploy_supervisor.sh start

# Stop container (graceful, 30s timeout)
./deployment/docker/deploy_supervisor.sh stop

# Restart container
./deployment/docker/deploy_supervisor.sh restart

# View status
./deployment/docker/deploy_supervisor.sh status

# Stream logs
./deployment/docker/deploy_supervisor.sh logs

# Execute Supervisor commands
docker exec aican-master-agents supervisorctl status
docker exec aican-master-agents supervisorctl restart master-taa-agent
docker exec aican-master-agents supervisorctl tail -f master-taa-agent
```

### Cloud Deployment

#### Google Cloud Run

```bash
# Build and push image
gcloud builds submit \
  --tag gcr.io/YOUR_PROJECT_ID/aican-master-agents \
  -f deployment/docker/Dockerfile.persistence

# Deploy to Cloud Run
gcloud run deploy aican-master-agents \
  --image gcr.io/YOUR_PROJECT_ID/aican-master-agents \
  --platform managed \
  --region us-central1 \
  --memory 4Gi \
  --cpu 2 \
  --port 8080 \
  --allow-unauthenticated \
  --min-instances 1 \
  --max-instances 10 \
  --set-env-vars "LOG_LEVEL=INFO,PYTHONUNBUFFERED=1"
```

#### AWS ECS (Fargate)

```yaml
# ecs-task-definition.json
{
  "family": "aican-master-agents",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "2048",
  "memory": "4096",
  "containerDefinitions": [
    {
      "name": "aican-master-agents",
      "image": "YOUR_ECR_REPO/aican-master-agents:latest",
      "portMappings": [
        {"containerPort": 8080, "protocol": "tcp"},
        {"containerPort": 8000, "protocol": "tcp"}
      ],
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:8080/health/ready || exit 1"],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 40
      },
      "environment": [
        {"name": "LOG_LEVEL", "value": "INFO"},
        {"name": "PYTHONUNBUFFERED", "value": "1"}
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/aican-master-agents",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

---

## ✅ Verification & Testing

### Health Check Endpoints

```bash
# Liveness probe (always returns 200 if server alive)
curl http://localhost:8080/health/live

# Readiness probe (checks agent state freshness)
curl http://localhost:8080/health/ready

# Metrics (Prometheus format)
curl http://localhost:8080/metrics
```

### Functional Testing

```bash
# Test TAA Agent: Process a test lead
python3 << 'EOF'
from aican.agents.master_taa_agent import MasterTAAAgent
from aican.domain.lead_record import LeadRecord

agent = MasterTAAAgent()
test_lead = LeadRecord(
    first_name="Test",
    last_name="User",
    email="test@example.com",
    phone="555-0100"
)

result = agent.process_lead(test_lead)
assert result is not None, "Agent failed to process lead"
print(f"✓ TAA Agent functional: {result}")
EOF
```

### State Verification

```bash
# Check state files (should be updated every 10-60s)
ls -lh /opt/aican/.aican/  # or $(pwd)/.aican/ for Docker

# Verify state freshness
python3 << 'EOF'
import json
from datetime import datetime

with open('.aican/taa_daemon_state.json') as f:
    state = json.load(f)

last_heartbeat = datetime.fromisoformat(state['last_heartbeat'])
age = (datetime.now() - last_heartbeat).total_seconds()

assert age < 60, f"State is stale (age: {age}s)"
print(f"✓ State is fresh (age: {age:.1f}s)")
EOF
```

---

## 📊 Operations & Monitoring

### Key Metrics

| Metric | Source | Alert Threshold |
|--------|--------|----------------|
| **Agent Uptime** | systemd/Supervisor | < 99% |
| **State Freshness** | `.aican/*_state.json` | > 60s |
| **Memory Usage** | systemd/Docker stats | > 80% limit |
| **Lead Processing Rate** | State file | < 10/min |
| **Restart Count** | systemd/Supervisor | > 3/hour |

### Systemd Monitoring

```bash
# Resource usage
systemctl show aican-master-taa-agent.service \
  --property=MemoryCurrent,CPUUsageNSec

# Restart count
systemctl show aican-master-taa-agent.service \
  --property=NRestarts

# Failed services
systemctl list-units --state=failed
```

### Docker Monitoring

```bash
# Resource usage
docker stats aican-master-agents --no-stream

# Health status
docker inspect --format='{{.State.Health.Status}}' aican-master-agents

# Restart count
docker inspect --format='{{.RestartCount}}' aican-master-agents
```

### Prometheus Metrics

```bash
# Scrape metrics endpoint
curl http://localhost:8080/metrics

# Example metrics:
# agent_leads_processed_total{agent="taa"} 1234
# agent_opportunities_created_total{agent="taa"} 456
# agent_heartbeat_age_seconds{agent="taa"} 5.2
# agent_uptime_seconds{agent="taa"} 86400
```

---

## 🔧 Troubleshooting

### Common Issues

#### Issue: Service fails to start

```bash
# Check logs
sudo journalctl -u aican-master-taa-agent.service -n 50

# Common causes:
# - Missing Python dependencies: pip install -r requirements.txt
# - Wrong permissions: sudo chown -R aican:aican /opt/aican
# - Port already in use: sudo lsof -i :8000
```

#### Issue: Agent not processing tasks

```bash
# Check state file
cat /opt/aican/.aican/taa_daemon_state.json

# Verify task queue
ls -lh /opt/aican/.aican/lead_queue.jsonl

# Manual test
sudo -u aican python3 /opt/aican/aican/agents/master_taa_daemon.py --status
```

#### Issue: High memory usage

```bash
# Check current usage
systemctl show aican-master-taa-agent.service --property=MemoryCurrent

# Adjust limit if needed
sudo systemctl edit aican-master-taa-agent.service

# Add:
# [Service]
# MemoryMax=4G
# MemoryHigh=3G

# Reload
sudo systemctl daemon-reload
sudo systemctl restart aican-master-taa-agent.service
```

#### Issue: Container unhealthy

```bash
# Check health endpoint
docker exec aican-master-agents curl -f http://localhost:8080/health/ready

# Check Supervisor status
docker exec aican-master-agents supervisorctl status

# Check logs
docker logs aican-master-agents --tail 100

# Restart specific program
docker exec aican-master-agents supervisorctl restart master-taa-agent
```

### Emergency Procedures

#### Complete System Restart (Systemd)

```bash
# Stop all agents
sudo systemctl stop aican-agents.target

# Clear stale state
sudo rm -f /opt/aican/.aican/*.pid
sudo rm -f /opt/aican/.aican/*_state.json

# Restart
sudo systemctl start aican-agents.target

# Verify
sudo systemctl status aican-agents.target
```

#### Complete System Restart (Docker)

```bash
# Stop container
docker stop -t 30 aican-master-agents

# Clear stale state
rm -f .aican/*.pid .aican/*_state.json

# Restart
docker start aican-master-agents

# Verify
docker exec aican-master-agents supervisorctl status
```

---

## 🎓 Best Practices

### Security

1. **Never run as root**: Always use dedicated `aican` user
2. **Secrets management**: Use environment variables or secret managers (not config files)
3. **Network isolation**: Use `PrivateNetwork=true` (systemd) or network policies (K8s)
4. **Regular updates**: Keep dependencies updated, scan for CVEs

### Reliability

1. **Health checks**: Always configure `/health/ready` endpoint
2. **Resource limits**: Set memory/CPU limits to prevent OOM kills
3. **Graceful shutdown**: Handle SIGTERM properly (30s timeout)
4. **State persistence**: Use volumes for `.aican/` and `logs/`

### Observability

1. **Structured logging**: Use JSON format for easy parsing
2. **Metrics export**: Enable Prometheus metrics endpoint
3. **Distributed tracing**: Add OpenTelemetry for complex workflows
4. **Alerting**: Configure alerts for restart count, memory usage, state freshness

### Cost Optimization

1. **Right-sizing**: Start with minimal resources, scale up based on metrics
2. **Auto-scaling**: Use Cloud Run min-instances=1, max-instances=10
3. **Spot instances**: Use for non-critical workloads (AWS Spot, GCP Preemptible)
4. **Resource cleanup**: Implement log rotation, state file cleanup

---

## 📚 References

- [systemd Service Hardening Guide](https://www.freedesktop.org/software/systemd/man/systemd.service.html)
- [Supervisor Documentation](http://supervisord.org/)
- [Google SRE Book - Production Environment](https://sre.google/sre-book/production-environment/)
- [AWS Best Practices for ECS](https://docs.aws.amazon.com/AmazonECS/latest/bestpracticesguide/)
- [Cloud Run Best Practices](https://cloud.google.com/run/docs/best-practices)

---

## 🤝 Support

- **GitHub Issues**: https://github.com/A-iCan/AiCan_2.0/issues
- **Team Bus**: Issue #216 (coordination)
- **Documentation**: `/docs` directory

---

**Version:** 1.0.0
**Last Updated:** 2025-11-16
**Authors:** AiCan DevAge Team (CC PersistenceSwarm)
