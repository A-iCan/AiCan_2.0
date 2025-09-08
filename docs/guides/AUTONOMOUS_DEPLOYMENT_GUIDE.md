# 🚀 AiCan Autonomous Agent Deployment Guide

## Overview

This guide provides comprehensive instructions for deploying all AiCan agents to run autonomously with service discovery, health monitoring, auto-scaling, and intelligent coordination.

## 🎯 Features

### ✅ Complete Autonomous System
- **14 Specialized Agents**: Research, Code, Data, Testing, Deployment, Monitoring, Code Generation, Code Analysis, Test Generation, Documentation, VS Code Remote, Remote Security, AI Integration, Remote Monitoring
- **Service Discovery**: Redis, Consul, and etcd support
- **Health Monitoring**: Real-time health checks with auto-restart
- **Auto-scaling**: Kubernetes HPA and custom scaling logic
- **Load Balancing**: Intelligent task distribution
- **Circuit Breakers**: Fault tolerance and resilience
- **Monitoring**: Prometheus metrics and Grafana dashboards

### 🔧 Deployment Options
1. **Docker Compose**: Complete local deployment with monitoring
2. **Kubernetes**: Production-ready orchestration with auto-scaling
3. **Local Development**: Python-based local deployment

## 📋 Quick Start

### Option 1: Docker Compose (Recommended for Development)

```bash
# Deploy all agents with monitoring
./deploy-autonomous-agents.sh docker development enabled

# Or without monitoring
./deploy-autonomous-agents.sh docker development disabled
```

### Option 2: Kubernetes (Production)

```bash
# Deploy to Kubernetes cluster
./deploy-autonomous-agents.sh kubernetes production enabled
```

### Option 3: Local Development

```bash
# Start agents locally
./deploy-autonomous-agents.sh local development

# Or use Python script directly
python scripts/start-agents.py --agents research code data testing
```

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Load Balancer (NGINX)                    │
├─────────────────────────────────────────────────────────────┤
│                  Agent Manager API (8000)                   │
├─────────────────────────────────────────────────────────────┤
│  Research  │  Code   │  Data   │ Testing │ Deploy │ Monitor │
│   (8001)   │ (8002)  │ (8003)  │ (8004)  │ (8005) │ (8006)  │
├─────────────────────────────────────────────────────────────┤
│ Code Gen │ Code Anl │ Test Gen │   Doc   │ VS Code│ AI Intg │
│  (8007)  │  (8008)  │  (8009)  │ (8010)  │ (8011) │ (8013)  │
├─────────────────────────────────────────────────────────────┤
│         Service Discovery (Redis/Consul/etcd)               │
├─────────────────────────────────────────────────────────────┤
│      Monitoring (Prometheus + Grafana + Jaeger)            │
└─────────────────────────────────────────────────────────────┘
```

## 🛠️ Components

### Core System
- **Agent Manager**: Coordinates all agents, provides unified API
- **Service Registry**: Redis-based service discovery with health checks
- **Task Queue**: Distributed task processing with Redis
- **Circuit Breakers**: Fault tolerance for inter-agent communication

### Agents
| Agent Type | Port | Purpose | Max Tasks |
|------------|------|---------|-----------|
| Research | 8001 | Information gathering & analysis | 10 |
| Code | 8002 | Code generation & refactoring | 5 |
| Data | 8003 | Data analysis & processing | 8 |
| Testing | 8004 | Quality assurance & testing | 10 |
| Deployment | 8005 | Infrastructure & deployment | 3 |
| Monitoring | 8006 | System observability | 5 |
| Code Generation | 8007 | Specialized code generation | 5 |
| Code Analysis | 8008 | Code quality analysis | 8 |
| Test Generation | 8009 | Test suite generation | 5 |
| Documentation | 8010 | Project documentation | 5 |
| VS Code Remote | 8011 | Remote development setup | 3 |
| Remote Security | 8012 | Security hardening | 3 |
| AI Integration | 8013 | AI tools integration | 3 |
| Remote Monitoring | 8014 | Remote system monitoring | 5 |

### Monitoring Stack
- **Prometheus**: Metrics collection and alerting
- **Grafana**: Visualization dashboards
- **Jaeger**: Distributed tracing (optional)
- **Alertmanager**: Alert routing and management

## 📦 Docker Compose Deployment

### Prerequisites
```bash
# Required
docker --version          # 20.10+
docker-compose --version  # 2.0+

# Optional
redis-cli --version      # For debugging
```

### Deployment Profiles

```bash
# Basic deployment (agents + Redis)
docker-compose -f docker-compose.autonomous.yml up -d

# With monitoring (adds Prometheus + Grafana)
docker-compose -f docker-compose.autonomous.yml --profile monitoring up -d

# With advanced features (adds Consul + Jaeger)
docker-compose -f docker-compose.autonomous.yml --profile advanced --profile monitoring up -d

# Production setup (adds NGINX load balancer)
docker-compose -f docker-compose.autonomous.yml --profile production --profile monitoring up -d
```

### Service URLs (Docker)
- **Agent Manager API**: http://localhost:8000
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)
- **Consul UI**: http://localhost:8500
- **Jaeger UI**: http://localhost:16686

## ☸️ Kubernetes Deployment

### Prerequisites
```bash
kubectl version          # 1.24+
helm version            # 3.8+ (optional)
```

### Step-by-Step Deployment

```bash
# 1. Create namespace and resources
kubectl apply -f kubernetes/namespace.yaml

# 2. Deploy Redis
kubectl apply -f kubernetes/redis.yaml
kubectl wait --for=condition=ready pod -l app=redis -n aican-agents --timeout=120s

# 3. Deploy agents
kubectl apply -f kubernetes/agent-deployments.yaml

# 4. Deploy manager
kubectl apply -f kubernetes/agent-manager.yaml

# 5. Set up auto-scaling
kubectl apply -f kubernetes/hpa.yaml

# 6. Configure ingress
kubectl apply -f kubernetes/ingress.yaml
```

### Kubernetes Scaling

```bash
# Manual scaling
kubectl scale deployment -n aican-agents research-agent --replicas=5

# Check HPA status
kubectl get hpa -n aican-agents

# View metrics
kubectl top pods -n aican-agents
```

### Useful Kubernetes Commands

```bash
# View all resources
kubectl get all -n aican-agents

# Check logs
kubectl logs -n aican-agents -l app=aican -f

# Port forward for testing
kubectl port-forward -n aican-agents svc/agent-manager 8000:8000

# Debug pod
kubectl exec -it -n aican-agents deployment/research-agent -- /bin/bash
```

## 💻 Local Development

### Python-based Local Deployment

```bash
# Install dependencies
pip install -e .
pip install aioredis fastapi uvicorn psutil prometheus-client

# Start Redis
redis-server --daemonize yes

# Start specific agents
python scripts/start-agents.py --agents research code data

# Start all agents
python scripts/start-agents.py

# Custom configuration
python scripts/start-agents.py --config config/agents.json --port-start 9000
```

### Configuration File Example

```json
{
  "research": {
    "port": 8001,
    "enabled": true,
    "max_concurrent_tasks": 10,
    "auto_restart": true,
    "resource_limits": {
      "max_memory_mb": 512,
      "max_cpu_percent": 50
    }
  },
  "code": {
    "port": 8002,
    "enabled": true,
    "max_concurrent_tasks": 5,
    "auto_restart": true,
    "resource_limits": {
      "max_memory_mb": 512,
      "max_cpu_percent": 60
    }
  }
}
```

## 🖥️ Command Line Interface

### Install CLI

```bash
# Make scripts executable
chmod +x scripts/agent-cli.py

# Create alias
echo 'alias aican-cli="python3 /path/to/scripts/agent-cli.py"' >> ~/.bashrc
source ~/.bashrc
```

### CLI Usage Examples

```bash
# Check system status
python scripts/agent-cli.py status

# List all agents
python scripts/agent-cli.py list

# Submit task to specific agent
python scripts/agent-cli.py task research "Analyze AI market trends for 2024"

# Execute workflow
python scripts/agent-cli.py workflow development "Build a task management API"

# Distribute task across agents
python scripts/agent-cli.py distribute "Optimize our Python codebase" --agents code code_analysis testing

# Get system metrics
python scripts/agent-cli.py metrics

# Interactive mode
python scripts/agent-cli.py interactive
```

### Interactive Mode Commands

```
> status                          # System status
> list                           # List agents
> task research "AI trends"      # Submit task
> workflow api "User service"    # Execute workflow
> metrics                        # View metrics
> help                          # Show help
> exit                          # Exit
```

## 🔍 Monitoring & Observability

### Prometheus Metrics

- **Agent Health**: `agent_health_status`
- **Task Metrics**: `agent_tasks_completed_total`, `agent_tasks_failed_total`
- **Resource Usage**: `agent_memory_usage_bytes`, `agent_cpu_usage_percent`
- **Queue Depth**: `agent_current_tasks`
- **Circuit Breaker**: `agent_circuit_breaker_open`

### Grafana Dashboards

1. **System Overview**: High-level system health
2. **Agent Performance**: Individual agent metrics
3. **Task Processing**: Task flow and completion rates
4. **Resource Utilization**: CPU, memory, and network usage
5. **Error Analysis**: Error rates and failure patterns

### Alerting Rules

- **Agent Down**: Agent unavailable for >2 minutes
- **High Memory**: Memory usage >90% for >5 minutes
- **High CPU**: CPU usage >90% for >5 minutes
- **Task Backlog**: >20 tasks queued for >10 minutes
- **High Failure Rate**: >10% task failure rate
- **Circuit Breaker Open**: Service circuit breaker triggered

## 🔐 Security

### Authentication & Authorization

```python
# JWT-based authentication
headers = {
    "Authorization": "Bearer <jwt_token>",
    "Content-Type": "application/json"
}

# Role-based access control
roles = {
    "admin": ["*"],
    "developer": ["task:submit", "status:read"],
    "viewer": ["status:read"]
}
```

### Network Security

- **TLS/SSL**: HTTPS endpoints with cert-manager
- **Network Policies**: Kubernetes network isolation
- **Secrets Management**: Kubernetes secrets or external vaults
- **Rate Limiting**: Per-client request throttling

### Input Validation

- **Request Sanitization**: XSS and injection prevention
- **Schema Validation**: Pydantic model validation
- **Resource Limits**: Memory and CPU constraints
- **Timeout Protection**: Request timeout enforcement

## 📊 Performance Tuning

### Resource Optimization

```yaml
# Kubernetes resource tuning
resources:
  requests:
    cpu: 250m        # Minimum CPU
    memory: 256Mi    # Minimum memory
  limits:
    cpu: 500m        # Maximum CPU
    memory: 512Mi    # Maximum memory
```

### Scaling Configuration

```yaml
# HPA configuration
spec:
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

### Task Queue Optimization

```python
# Agent configuration
config = {
    "max_concurrent_tasks": 5,        # Concurrent task limit
    "task_timeout": 300,              # Task timeout (seconds)
    "health_check_interval": 30,      # Health check frequency
    "restart_delay": 5                # Restart delay after failure
}
```

## 🐛 Troubleshooting

### Common Issues

#### 1. Agent Not Starting
```bash
# Check logs
docker logs aican-research-agent
kubectl logs -n aican-agents deployment/research-agent

# Verify Redis connection
redis-cli ping

# Check port availability
netstat -tulpn | grep 8001
```

#### 2. Service Discovery Failures
```bash
# Check Redis keys
redis-cli keys "service:*"
redis-cli keys "health:*"

# Verify agent registration
curl http://localhost:8000/agents
```

#### 3. High Memory Usage
```bash
# Check resource usage
docker stats
kubectl top pods -n aican-agents

# Restart agent
docker restart aican-research-agent
kubectl rollout restart deployment/research-agent -n aican-agents
```

#### 4. Task Queue Backup
```bash
# Check queue status
curl http://localhost:8001/status

# Clear stuck tasks (Redis)
redis-cli flushdb
```

### Debug Mode

```bash
# Enable debug logging
export AICAN_DEBUG=1
export LOG_LEVEL=DEBUG

# Run with verbose output
python scripts/start-agents.py --log-level DEBUG
```

### Health Checks

```bash
# Individual agent health
curl http://localhost:8001/health

# System health via manager
curl http://localhost:8000/status

# Kubernetes health
kubectl get pods -n aican-agents
kubectl describe pod <pod-name> -n aican-agents
```

## 🔄 Maintenance

### Updating Agents

```bash
# Docker update
docker-compose pull
docker-compose up -d

# Kubernetes rolling update
kubectl set image deployment/research-agent research-agent=aican/agent:v2.0 -n aican-agents
kubectl rollout status deployment/research-agent -n aican-agents
```

### Backup & Recovery

```bash
# Backup Redis data
redis-cli --rdb /backup/redis-dump.rdb

# Backup Kubernetes configs
kubectl get all -n aican-agents -o yaml > backup/aican-backup.yaml

# Restore
kubectl apply -f backup/aican-backup.yaml
```

### Log Rotation

```bash
# Docker log rotation
docker system prune --volumes

# Kubernetes log management
kubectl logs --tail=1000 deployment/research-agent -n aican-agents
```

## 📈 Performance Metrics

### Expected Performance

- **Startup Time**: 10-30 seconds per agent
- **Task Throughput**: 100-1000 tasks/hour per agent
- **Response Time**: 50-500ms for simple tasks
- **Memory Usage**: 256MB-1GB per agent
- **CPU Usage**: 10-50% under normal load

### Scaling Recommendations

| Load Level | Replicas | CPU Request | Memory Request |
|------------|----------|-------------|----------------|
| Light | 1-2 | 250m | 256Mi |
| Medium | 2-4 | 500m | 512Mi |
| Heavy | 4-8 | 1000m | 1Gi |
| Peak | 8-12 | 2000m | 2Gi |

## 🎯 Best Practices

### Development
1. **Start Small**: Begin with 2-3 agents locally
2. **Use Monitoring**: Always enable Prometheus metrics
3. **Test Locally**: Validate with Docker Compose first
4. **Resource Limits**: Set appropriate CPU/memory limits
5. **Health Checks**: Implement comprehensive health endpoints

### Production
1. **High Availability**: Run multiple replicas
2. **Auto-scaling**: Configure HPA based on CPU/memory
3. **Circuit Breakers**: Enable fault tolerance patterns
4. **Monitoring**: Set up alerting and dashboards
5. **Security**: Use TLS, authentication, and network policies

### Operations
1. **Gradual Rollouts**: Use rolling updates
2. **Backup Strategy**: Regular data and config backups
3. **Log Management**: Centralized logging with retention
4. **Capacity Planning**: Monitor and plan for growth
5. **Disaster Recovery**: Test recovery procedures

## 🚀 Next Steps

1. **Deploy Basic System**: Start with Docker Compose
2. **Add Monitoring**: Enable Prometheus and Grafana
3. **Scale to Kubernetes**: Move to production orchestration
4. **Implement Security**: Add authentication and encryption
5. **Optimize Performance**: Tune resources and scaling
6. **Add Custom Agents**: Extend with domain-specific agents

## 📞 Support

- **Documentation**: See `docs/` directory for detailed guides
- **Examples**: Check `examples/` for usage patterns
- **Issues**: Report problems via GitHub issues
- **Community**: Join our Discord/Slack for support

---

**🎉 Congratulations! You now have a fully autonomous AiCan agent system running with enterprise-grade features!** 🤖✨
