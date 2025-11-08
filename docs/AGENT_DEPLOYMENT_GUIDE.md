# AiCan Agent Deployment Guide

## Table of Contents

1. [Overview](#overview)
2. [Agent Architecture](#agent-architecture)
3. [Deployment Methods](#deployment-methods)
4. [Configuration and Initialization](#configuration-and-initialization)
5. [Deployment Environments](#deployment-environments)
6. [Agent Registry and Discovery](#agent-registry-and-discovery)
7. [Runtime Management](#runtime-management)
8. [API Endpoints and Integration](#api-endpoints-and-integration)
9. [Monitoring and Health Checks](#monitoring-and-health-checks)
10. [Scaling and Load Balancing](#scaling-and-load-balancing)
11. [Security Considerations](#security-considerations)
12. [Example Deployments](#example-deployments)

## Overview

The AiCan system provides a comprehensive framework for deploying specialized AI agents that can work individually or as part of an orchestrated workflow. This guide covers both standalone agent deployment and orchestrated multi-agent deployments.

### Available Agent Types

- **Research Agent**: Information gathering and analysis
- **Code Agent**: Code generation, analysis, and refactoring
- **Data Agent**: Data analysis and processing
- **Testing Agent**: Quality assurance and testing
- **Deployment Agent**: Infrastructure and deployment management
- **Monitoring Agent**: System observability and health monitoring
- **Development Agents**: Code generation, analysis, test generation, documentation
- **Remote Development Agents**: VSCode integration, security, AI integration

## Agent Architecture

### Base Agent Structure

All agents inherit from `BaseSpecializedAgent` and implement:

```python
from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState

class CustomAgent(BaseSpecializedAgent):
    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "capability_1": 0.95,
            "capability_2": 0.88
        }
    
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        # Agent logic implementation
        pass
```

### Agent State Management

Agents operate on shared state objects that include:
- Task definitions and status
- Artifact storage and retrieval
- Coordination plans
- Validation results
- Metrics and performance data

## Deployment Methods

### 1. Individual Agent Deployment

Deploy agents as standalone services for specific tasks:

```python
# individual_agent_deployment.py
import asyncio
from aican.agents.registry import create_agent
from aican.state.models import create_initial_state

async def deploy_individual_agent():
    # Create specific agent
    agent = create_agent("code_generation")
    
    # Initialize state
    state = create_initial_state("workflow_001", "Generate a REST API")
    
    # Execute agent
    result = await agent.run(state)
    return result

# Deploy
result = asyncio.run(deploy_individual_agent())
```

### 2. Orchestrated Deployment

Deploy agents through the orchestrator for complex workflows:

```python
# orchestrated_deployment.py
from aican.orchestrator.core import AiCanOrchestrator

async def deploy_orchestrated():
    orchestrator = AiCanOrchestrator()
    
    # Run multi-agent workflow
    result = await orchestrator.run(
        "Build a complete API with testing and deployment",
        workflow_id="api_project_001"
    )
    return result
```

### 3. Microservice Deployment

Deploy agents as independent microservices:

```bash
# Deploy individual agent as microservice
docker run -d \
  --name code-agent \
  -p 8001:8000 \
  -e AGENT_TYPE=code_generation \
  -e REDIS_URL=redis://redis:6379 \
  aican:latest
```

## Configuration and Initialization

### Environment Configuration

Create a comprehensive environment configuration:

```yaml
# agent_config.yaml
agent:
  type: "code_generation"
  capabilities:
    code_generation: 0.95
    code_review: 0.88
  resources:
    memory_limit: "1Gi"
    cpu_limit: "500m"
  
llm:
  provider: "openai"
  model: "gpt-4"
  temperature: 0.7
  max_tokens: 4000

redis:
  url: "redis://localhost:6379"
  timeout: 30

monitoring:
  enabled: true
  metrics_port: 9090
  health_check_interval: 30
```

### Python Configuration

```python
# agent_config.py
from dataclasses import dataclass
from typing import Dict, Optional

@dataclass
class AgentConfig:
    agent_type: str
    llm_model: Optional[str] = None
    redis_url: str = "redis://localhost:6379"
    metrics_enabled: bool = True
    health_check_port: int = 9090
    max_concurrent_tasks: int = 10
    timeout_seconds: int = 300
    
    @classmethod
    def from_env(cls):
        import os
        return cls(
            agent_type=os.getenv("AGENT_TYPE", "code"),
            llm_model=os.getenv("LLM_MODEL"),
            redis_url=os.getenv("REDIS_URL", "redis://localhost:6379"),
            metrics_enabled=os.getenv("METRICS_ENABLED", "true").lower() == "true",
            health_check_port=int(os.getenv("HEALTH_CHECK_PORT", "9090")),
            max_concurrent_tasks=int(os.getenv("MAX_CONCURRENT_TASKS", "10")),
            timeout_seconds=int(os.getenv("TIMEOUT_SECONDS", "300"))
        )

# Initialize agent with configuration
config = AgentConfig.from_env()
agent = create_agent(config.agent_type, config.llm_model)
```

## Deployment Environments

### Local Development

#### Direct Python Execution

```python
# local_deployment.py
import asyncio
from aican.agents.registry import create_agent
from aican.state.models import create_initial_state

async def main():
    # Create and run agent locally
    agent = create_agent("research")
    state = create_initial_state("local_001", "Research latest AI trends")
    
    result = await agent.run(state)
    print(f"Agent execution result: {result}")

if __name__ == "__main__":
    asyncio.run(main())
```

Run locally:
```bash
python local_deployment.py
```

#### Local Docker Development

```dockerfile
# Dockerfile.agent
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy agent code
COPY aican/ ./aican/
COPY agent_entrypoint.py .

# Environment variables
ENV AGENT_TYPE=code_generation
ENV PYTHONPATH=/app

EXPOSE 8000 9090

CMD ["python", "agent_entrypoint.py"]
```

```python
# agent_entrypoint.py
import asyncio
import os
from aican.agents.registry import create_agent
from aican.agents.api import AgentAPI

async def main():
    agent_type = os.getenv("AGENT_TYPE", "code")
    agent = create_agent(agent_type)
    
    # Start agent API server
    api = AgentAPI(agent)
    await api.start()

if __name__ == "__main__":
    asyncio.run(main())
```

### Docker Deployment

#### Single Agent Container

```bash
# Build agent image
docker build -f Dockerfile.agent -t aican-agent:latest .

# Run research agent
docker run -d \
  --name research-agent \
  -p 8001:8000 \
  -p 9091:9090 \
  -e AGENT_TYPE=research \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  -e REDIS_URL=redis://host.docker.internal:6379 \
  aican-agent:latest

# Run code agent
docker run -d \
  --name code-agent \
  -p 8002:8000 \
  -p 9092:9090 \
  -e AGENT_TYPE=code_generation \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  -e REDIS_URL=redis://host.docker.internal:6379 \
  aican-agent:latest
```

#### Multi-Agent Docker Compose

```yaml
# docker-compose.agents.yml
version: '3.8'

services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 30s
      timeout: 10s
      retries: 3

  research-agent:
    build:
      context: .
      dockerfile: Dockerfile.agent
    environment:
      - AGENT_TYPE=research
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - REDIS_URL=redis://redis:6379
      - METRICS_ENABLED=true
    ports:
      - "8001:8000"
      - "9091:9090"
    depends_on:
      - redis
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  code-agent:
    build:
      context: .
      dockerfile: Dockerfile.agent
    environment:
      - AGENT_TYPE=code_generation
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - REDIS_URL=redis://redis:6379
      - METRICS_ENABLED=true
    ports:
      - "8002:8000"
      - "9092:9090"
    depends_on:
      - redis
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  data-agent:
    build:
      context: .
      dockerfile: Dockerfile.agent
    environment:
      - AGENT_TYPE=data
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - REDIS_URL=redis://redis:6379
    ports:
      - "8003:8000"
      - "9093:9090"
    depends_on:
      - redis

  orchestrator:
    build:
      context: .
      dockerfile: Dockerfile
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - REDIS_URL=redis://redis:6379
      - AGENT_DISCOVERY_MODE=redis
    ports:
      - "8000:8000"
      - "9090:9090"
    depends_on:
      - redis
      - research-agent
      - code-agent
      - data-agent

networks:
  default:
    name: aican-network
```

Deploy with:
```bash
docker-compose -f docker-compose.agents.yml up -d
```

### Cloud Deployment (Kubernetes)

#### Agent Deployment Manifest

```yaml
# k8s/agent-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: code-agent
  labels:
    app: aican-agent
    agent-type: code-generation
spec:
  replicas: 3
  selector:
    matchLabels:
      app: aican-agent
      agent-type: code-generation
  template:
    metadata:
      labels:
        app: aican-agent
        agent-type: code-generation
    spec:
      containers:
      - name: code-agent
        image: aican-agent:latest
        ports:
        - containerPort: 8000
          name: http
        - containerPort: 9090
          name: metrics
        env:
        - name: AGENT_TYPE
          value: "code_generation"
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: aican-secrets
              key: openai-api-key
        - name: REDIS_URL
          value: "redis://redis-service:6379"
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5

---
apiVersion: v1
kind: Service
metadata:
  name: code-agent-service
spec:
  selector:
    app: aican-agent
    agent-type: code-generation
  ports:
  - name: http
    port: 80
    targetPort: 8000
  - name: metrics
    port: 9090
    targetPort: 9090
  type: ClusterIP

---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: code-agent-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: code-agent
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

#### Complete Kubernetes Deployment

```bash
# Create namespace
kubectl create namespace aican

# Create secrets
kubectl create secret generic aican-secrets \
  --from-literal=openai-api-key=$OPENAI_API_KEY \
  --namespace=aican

# Deploy Redis
kubectl apply -f k8s/redis-deployment.yaml -n aican

# Deploy agents
kubectl apply -f k8s/agent-deployment.yaml -n aican

# Deploy orchestrator
kubectl apply -f k8s/orchestrator-deployment.yaml -n aican

# Check deployments
kubectl get pods -n aican
kubectl get services -n aican
```

## Agent Registry and Discovery

### Redis-Based Agent Registry

```python
# agent_registry.py
import redis
import json
from typing import Dict, List, Optional
from dataclasses import asdict

class AgentRegistry:
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis = redis.from_url(redis_url)
        self.registry_key = "aican:agents"
    
    async def register_agent(self, agent_info: Dict[str, Any]):
        """Register an agent in the registry"""
        agent_id = agent_info["id"]
        await self.redis.hset(
            self.registry_key,
            agent_id,
            json.dumps(agent_info)
        )
        
        # Set TTL for health checking
        await self.redis.expire(f"{self.registry_key}:{agent_id}", 60)
    
    async def discover_agents(self, agent_type: Optional[str] = None) -> List[Dict]:
        """Discover available agents"""
        agents = await self.redis.hgetall(self.registry_key)
        agent_list = []
        
        for agent_id, agent_data in agents.items():
            agent_info = json.loads(agent_data)
            
            if agent_type is None or agent_info.get("type") == agent_type:
                agent_list.append(agent_info)
        
        return agent_list
    
    async def get_agent(self, agent_id: str) -> Optional[Dict]:
        """Get specific agent information"""
        agent_data = await self.redis.hget(self.registry_key, agent_id)
        return json.loads(agent_data) if agent_data else None
    
    async def unregister_agent(self, agent_id: str):
        """Remove agent from registry"""
        await self.redis.hdel(self.registry_key, agent_id)
        await self.redis.delete(f"{self.registry_key}:{agent_id}")

# Agent registration on startup
async def register_on_startup():
    registry = AgentRegistry()
    
    agent_info = {
        "id": f"code-agent-{os.getpid()}",
        "type": "code_generation",
        "endpoint": "http://localhost:8002",
        "capabilities": {
            "code_generation": 0.95,
            "code_review": 0.88
        },
        "status": "healthy",
        "last_heartbeat": datetime.now().isoformat()
    }
    
    await registry.register_agent(agent_info)
```

### Service Discovery Integration

```python
# service_discovery.py
import consul
from typing import Dict, List

class ConsulAgentDiscovery:
    def __init__(self, consul_host: str = "localhost", consul_port: int = 8500):
        self.consul = consul.Consul(host=consul_host, port=consul_port)
    
    def register_agent(self, agent_info: Dict[str, Any]):
        """Register agent with Consul"""
        service_name = f"aican-{agent_info['type']}"
        
        self.consul.agent.service.register(
            name=service_name,
            service_id=agent_info["id"],
            address=agent_info["host"],
            port=agent_info["port"],
            tags=[agent_info["type"], "aican", "agent"],
            check=consul.Check.http(
                f"http://{agent_info['host']}:{agent_info['port']}/health",
                interval="10s"
            )
        )
    
    def discover_agents(self, agent_type: str) -> List[Dict]:
        """Discover agents by type"""
        service_name = f"aican-{agent_type}"
        _, services = self.consul.health.service(service_name, passing=True)
        
        agents = []
        for service in services:
            agents.append({
                "id": service["Service"]["ID"],
                "host": service["Service"]["Address"],
                "port": service["Service"]["Port"],
                "type": agent_type,
                "status": "healthy"
            })
        
        return agents
```

## Runtime Management

### Agent Lifecycle Management

```python
# agent_manager.py
import asyncio
import signal
from typing import Dict, Any
from contextlib import asynccontextmanager

class AgentManager:
    def __init__(self, agent, config: AgentConfig):
        self.agent = agent
        self.config = config
        self.running = False
        self.tasks = set()
        self.registry = AgentRegistry(config.redis_url)
    
    @asynccontextmanager
    async def lifecycle(self):
        """Manage agent lifecycle"""
        try:
            await self.startup()
            yield self
        finally:
            await self.shutdown()
    
    async def startup(self):
        """Initialize agent and dependencies"""
        print(f"Starting {self.config.agent_type} agent...")
        
        # Register with service discovery
        await self.register_agent()
        
        # Start health check
        health_task = asyncio.create_task(self.health_check_loop())
        self.tasks.add(health_task)
        
        # Start heartbeat
        heartbeat_task = asyncio.create_task(self.heartbeat_loop())
        self.tasks.add(heartbeat_task)
        
        self.running = True
        print(f"Agent {self.config.agent_type} started successfully")
    
    async def shutdown(self):
        """Graceful shutdown"""
        print(f"Shutting down {self.config.agent_type} agent...")
        
        self.running = False
        
        # Cancel all tasks
        for task in self.tasks:
            task.cancel()
        
        # Wait for tasks to complete
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
        
        # Unregister from service discovery
        await self.unregister_agent()
        
        print("Agent shutdown complete")
    
    async def register_agent(self):
        """Register agent with discovery service"""
        agent_info = {
            "id": f"{self.config.agent_type}-{os.getpid()}",
            "type": self.config.agent_type,
            "endpoint": f"http://localhost:{self.config.health_check_port}",
            "capabilities": self.agent.capabilities,
            "status": "healthy",
            "last_heartbeat": datetime.now().isoformat()
        }
        
        await self.registry.register_agent(agent_info)
    
    async def unregister_agent(self):
        """Unregister agent"""
        agent_id = f"{self.config.agent_type}-{os.getpid()}"
        await self.registry.unregister_agent(agent_id)
    
    async def health_check_loop(self):
        """Periodic health check"""
        while self.running:
            try:
                # Perform health check
                health_status = await self.perform_health_check()
                
                if not health_status:
                    print("Health check failed - agent may be unhealthy")
                
                await asyncio.sleep(30)  # Check every 30 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Health check error: {e}")
                await asyncio.sleep(30)
    
    async def heartbeat_loop(self):
        """Send periodic heartbeat"""
        while self.running:
            try:
                agent_id = f"{self.config.agent_type}-{os.getpid()}"
                await self.registry.redis.set(
                    f"heartbeat:{agent_id}",
                    datetime.now().isoformat(),
                    ex=60  # 1 minute TTL
                )
                await asyncio.sleep(30)  # Heartbeat every 30 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Heartbeat error: {e}")
                await asyncio.sleep(30)
    
    async def perform_health_check(self) -> bool:
        """Perform agent health check"""
        try:
            # Check agent capabilities
            if not self.agent.capabilities:
                return False
            
            # Check Redis connectivity
            await self.registry.redis.ping()
            
            # Check LLM connectivity (if applicable)
            if hasattr(self.agent, 'llm') and self.agent.llm:
                # Perform a simple LLM test
                pass
            
            return True
        except Exception:
            return False

# Usage
async def run_agent():
    config = AgentConfig.from_env()
    agent = create_agent(config.agent_type)
    
    manager = AgentManager(agent, config)
    
    # Setup signal handlers
    def signal_handler(signum, frame):
        print(f"Received signal {signum}")
        manager.running = False
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    async with manager.lifecycle() as running_manager:
        # Keep agent running
        while manager.running:
            await asyncio.sleep(1)
```

### Task Queue Integration

```python
# task_queue.py
import asyncio
import json
from celery import Celery
from typing import Any, Dict

# Celery configuration for distributed task processing
celery_app = Celery(
    'aican_agents',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/0'
)

@celery_app.task
def execute_agent_task(agent_type: str, task_data: Dict[str, Any]) -> Dict[str, Any]:
    """Execute agent task via Celery"""
    try:
        agent = create_agent(agent_type)
        
        # Convert task data to state
        state = create_state_from_task_data(task_data)
        
        # Execute agent (synchronous version)
        result = asyncio.run(agent.run(state))
        
        return {
            "success": True,
            "result": result,
            "agent_type": agent_type
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "agent_type": agent_type
        }

# Redis-based task queue
class RedisTaskQueue:
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis = redis.from_url(redis_url)
        self.queue_key = "aican:tasks"
        self.result_key = "aican:results"
    
    async def enqueue_task(self, agent_type: str, task_data: Dict[str, Any]) -> str:
        """Enqueue a task for processing"""
        task_id = f"task_{datetime.now().timestamp()}"
        
        task = {
            "id": task_id,
            "agent_type": agent_type,
            "data": task_data,
            "created_at": datetime.now().isoformat(),
            "status": "pending"
        }
        
        await self.redis.lpush(self.queue_key, json.dumps(task))
        return task_id
    
    async def dequeue_task(self) -> Optional[Dict[str, Any]]:
        """Dequeue a task for processing"""
        task_data = await self.redis.brpop(self.queue_key, timeout=30)
        
        if task_data:
            return json.loads(task_data[1])
        return None
    
    async def store_result(self, task_id: str, result: Dict[str, Any]):
        """Store task result"""
        await self.redis.set(
            f"{self.result_key}:{task_id}",
            json.dumps(result),
            ex=3600  # 1 hour TTL
        )
    
    async def get_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get task result"""
        result_data = await self.redis.get(f"{self.result_key}:{task_id}")
        return json.loads(result_data) if result_data else None

# Task worker
class TaskWorker:
    def __init__(self, agent_type: str, queue: RedisTaskQueue):
        self.agent_type = agent_type
        self.queue = queue
        self.agent = create_agent(agent_type)
        self.running = False
    
    async def start(self):
        """Start processing tasks"""
        self.running = True
        
        while self.running:
            try:
                task = await self.queue.dequeue_task()
                
                if task and task["agent_type"] == self.agent_type:
                    await self.process_task(task)
                
            except Exception as e:
                print(f"Task processing error: {e}")
                await asyncio.sleep(5)
    
    async def process_task(self, task: Dict[str, Any]):
        """Process individual task"""
        task_id = task["id"]
        
        try:
            # Create state from task data
            state = create_state_from_task_data(task["data"])
            
            # Execute agent
            result = await self.agent.run(state)
            
            # Store result
            await self.queue.store_result(task_id, {
                "success": True,
                "result": result,
                "completed_at": datetime.now().isoformat()
            })
            
        except Exception as e:
            await self.queue.store_result(task_id, {
                "success": False,
                "error": str(e),
                "completed_at": datetime.now().isoformat()
            })
```

## API Endpoints and Integration

### FastAPI Agent Server

```python
# agent_api.py
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any, Optional
import asyncio
import uuid

app = FastAPI(title="AiCan Agent API", version="1.0.0")

# Pydantic models
class TaskRequest(BaseModel):
    description: str
    priority: str = "medium"
    timeout: int = 300
    context: Optional[Dict[str, Any]] = None

class TaskResponse(BaseModel):
    task_id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class HealthResponse(BaseModel):
    status: str
    agent_type: str
    capabilities: Dict[str, float]
    uptime: float

# Global state
active_tasks = {}
agent_manager = None

@app.on_event("startup")
async def startup_event():
    global agent_manager
    
    config = AgentConfig.from_env()
    agent = create_agent(config.agent_type)
    agent_manager = AgentManager(agent, config)
    
    await agent_manager.startup()

@app.on_event("shutdown")
async def shutdown_event():
    if agent_manager:
        await agent_manager.shutdown()

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    if not agent_manager:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    health_status = await agent_manager.perform_health_check()
    
    return HealthResponse(
        status="healthy" if health_status else "unhealthy",
        agent_type=agent_manager.config.agent_type,
        capabilities=agent_manager.agent.capabilities,
        uptime=time.time() - agent_manager.start_time
    )

@app.get("/ready")
async def readiness_check():
    """Readiness check for Kubernetes"""
    if not agent_manager or not agent_manager.running:
        raise HTTPException(status_code=503, detail="Agent not ready")
    
    return {"status": "ready"}

@app.post("/tasks", response_model=TaskResponse)
async def create_task(task_request: TaskRequest, background_tasks: BackgroundTasks):
    """Create and execute a new task"""
    task_id = str(uuid.uuid4())
    
    # Create initial response
    response = TaskResponse(
        task_id=task_id,
        status="accepted"
    )
    
    # Store task
    active_tasks[task_id] = {
        "status": "pending",
        "request": task_request,
        "created_at": datetime.now()
    }
    
    # Execute task in background
    background_tasks.add_task(execute_task_background, task_id, task_request)
    
    return response

@app.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task_status(task_id: str):
    """Get task status and results"""
    if task_id not in active_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = active_tasks[task_id]
    
    return TaskResponse(
        task_id=task_id,
        status=task["status"],
        result=task.get("result"),
        error=task.get("error")
    )

@app.delete("/tasks/{task_id}")
async def cancel_task(task_id: str):
    """Cancel a running task"""
    if task_id not in active_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = active_tasks[task_id]
    
    if task["status"] in ["pending", "running"]:
        task["status"] = "cancelled"
        return {"message": "Task cancelled"}
    else:
        raise HTTPException(status_code=400, detail="Task cannot be cancelled")

@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint"""
    metrics = []
    
    # Agent metrics
    metrics.append(f'agent_uptime_seconds {time.time() - agent_manager.start_time}')
    metrics.append(f'agent_tasks_total {len(active_tasks)}')
    
    # Task status metrics
    for status in ["pending", "running", "completed", "failed", "cancelled"]:
        count = sum(1 for task in active_tasks.values() if task["status"] == status)
        metrics.append(f'agent_tasks_by_status{{status="{status}"}} {count}')
    
    # Capability metrics
    for capability, score in agent_manager.agent.capabilities.items():
        metrics.append(f'agent_capability_score{{capability="{capability}"}} {score}')
    
    return "\n".join(metrics)

async def execute_task_background(task_id: str, task_request: TaskRequest):
    """Execute task in background"""
    try:
        # Update status
        active_tasks[task_id]["status"] = "running"
        
        # Create state
        state = create_initial_state(f"api_task_{task_id}", task_request.description)
        
        if task_request.context:
            state["context"].update(task_request.context)
        
        # Execute agent
        result = await agent_manager.agent.run(state)
        
        # Store result
        active_tasks[task_id].update({
            "status": "completed",
            "result": result,
            "completed_at": datetime.now()
        })
        
    except Exception as e:
        active_tasks[task_id].update({
            "status": "failed",
            "error": str(e),
            "completed_at": datetime.now()
        })

# Add OpenAPI documentation
@app.get("/", include_in_schema=False)
async def root():
    return {"message": f"AiCan {agent_manager.config.agent_type} Agent API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

### Agent Client SDK

```python
# agent_client.py
import httpx
from typing import Dict, Any, Optional
import asyncio

class AgentClient:
    def __init__(self, base_url: str, timeout: int = 300):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)
    
    async def health_check(self) -> Dict[str, Any]:
        """Check agent health"""
        response = await self.client.get(f"{self.base_url}/health")
        response.raise_for_status()
        return response.json()
    
    async def execute_task(self, description: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute a task and wait for completion"""
        # Create task
        task_response = await self.client.post(
            f"{self.base_url}/tasks",
            json={
                "description": description,
                "context": context or {}
            }
        )
        task_response.raise_for_status()
        task_data = task_response.json()
        task_id = task_data["task_id"]
        
        # Poll for completion
        while True:
            status_response = await self.client.get(f"{self.base_url}/tasks/{task_id}")
            status_response.raise_for_status()
            status_data = status_response.json()
            
            if status_data["status"] in ["completed", "failed", "cancelled"]:
                return status_data
            
            await asyncio.sleep(1)  # Poll every second
    
    async def create_task_async(self, description: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Create a task without waiting for completion"""
        response = await self.client.post(
            f"{self.base_url}/tasks",
            json={
                "description": description,
                "context": context or {}
            }
        )
        response.raise_for_status()
        return response.json()["task_id"]
    
    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """Get task status"""
        response = await self.client.get(f"{self.base_url}/tasks/{task_id}")
        response.raise_for_status()
        return response.json()
    
    async def cancel_task(self, task_id: str) -> Dict[str, Any]:
        """Cancel a task"""
        response = await self.client.delete(f"{self.base_url}/tasks/{task_id}")
        response.raise_for_status()
        return response.json()
    
    async def close(self):
        """Close the client"""
        await self.client.aclose()

# Multi-agent client
class MultiAgentClient:
    def __init__(self):
        self.agents = {}
        self.registry = AgentRegistry()
    
    async def discover_agents(self):
        """Discover available agents"""
        agents = await self.registry.discover_agents()
        
        for agent_info in agents:
            agent_type = agent_info["type"]
            endpoint = agent_info["endpoint"]
            
            if agent_type not in self.agents:
                self.agents[agent_type] = AgentClient(endpoint)
    
    async def execute_workflow(self, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Execute a multi-agent workflow"""
        results = {}
        
        for task in tasks:
            agent_type = task["agent_type"]
            description = task["description"]
            context = task.get("context", {})
            
            # Add previous results to context
            context["previous_results"] = results
            
            if agent_type not in self.agents:
                await self.discover_agents()
            
            if agent_type in self.agents:
                result = await self.agents[agent_type].execute_task(description, context)
                results[agent_type] = result
            else:
                results[agent_type] = {"error": f"Agent {agent_type} not available"}
        
        return results
    
    async def close(self):
        """Close all agent clients"""
        for client in self.agents.values():
            await client.close()

# Usage example
async def main():
    # Single agent usage
    client = AgentClient("http://localhost:8002")  # Code agent
    
    result = await client.execute_task(
        "Generate a REST API for user management",
        context={"language": "python", "framework": "fastapi"}
    )
    
    print(f"Code generation result: {result}")
    
    await client.close()
    
    # Multi-agent workflow
    multi_client = MultiAgentClient()
    
    workflow_tasks = [
        {
            "agent_type": "research",
            "description": "Research best practices for REST API design"
        },
        {
            "agent_type": "code_generation",
            "description": "Generate REST API based on research findings"
        },
        {
            "agent_type": "test_generation",
            "description": "Generate comprehensive tests for the API"
        }
    ]
    
    workflow_results = await multi_client.execute_workflow(workflow_tasks)
    print(f"Workflow results: {workflow_results}")
    
    await multi_client.close()

if __name__ == "__main__":
    asyncio.run(main())
```

## Monitoring and Health Checks

### Prometheus Metrics

```python
# metrics.py
from prometheus_client import Counter, Histogram, Gauge, generate_latest
import time
from functools import wraps

# Metrics definitions
TASK_COUNTER = Counter('agent_tasks_total', 'Total number of tasks processed', ['agent_type', 'status'])
TASK_DURATION = Histogram('agent_task_duration_seconds', 'Task execution duration', ['agent_type'])
ACTIVE_TASKS = Gauge('agent_active_tasks', 'Number of active tasks', ['agent_type'])
AGENT_HEALTH = Gauge('agent_health_status', 'Agent health status (1=healthy, 0=unhealthy)', ['agent_type'])
LLM_REQUESTS = Counter('agent_llm_requests_total', 'Total LLM requests', ['agent_type', 'model'])
LLM_LATENCY = Histogram('agent_llm_latency_seconds', 'LLM request latency', ['agent_type', 'model'])

def track_metrics(agent_type: str):
    """Decorator to track agent metrics"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            ACTIVE_TASKS.labels(agent_type=agent_type).inc()
            
            try:
                result = await func(*args, **kwargs)
                
                # Track success
                TASK_COUNTER.labels(agent_type=agent_type, status='success').inc()
                
                return result
            
            except Exception as e:
                # Track failure
                TASK_COUNTER.labels(agent_type=agent_type, status='failure').inc()
                raise
            
            finally:
                # Track duration and active tasks
                duration = time.time() - start_time
                TASK_DURATION.labels(agent_type=agent_type).observe(duration)
                ACTIVE_TASKS.labels(agent_type=agent_type).dec()
        
        return wrapper
    return decorator

class MetricsCollector:
    def __init__(self, agent_type: str):
        self.agent_type = agent_type
    
    def update_health_status(self, is_healthy: bool):
        """Update health status metric"""
        AGENT_HEALTH.labels(agent_type=self.agent_type).set(1 if is_healthy else 0)
    
    def track_llm_request(self, model: str, latency: float):
        """Track LLM request metrics"""
        LLM_REQUESTS.labels(agent_type=self.agent_type, model=model).inc()
        LLM_LATENCY.labels(agent_type=self.agent_type, model=model).observe(latency)
    
    def get_metrics(self) -> str:
        """Get Prometheus metrics in text format"""
        return generate_latest()
```

### Health Check Implementation

```python
# health_check.py
from typing import Dict, Any, List
import asyncio
import psutil
import redis
from datetime import datetime

class HealthChecker:
    def __init__(self, agent, config: AgentConfig):
        self.agent = agent
        self.config = config
        self.checks = []
        self._setup_checks()
    
    def _setup_checks(self):
        """Setup health check functions"""
        self.checks = [
            ("agent_capabilities", self._check_agent_capabilities),
            ("redis_connection", self._check_redis_connection),
            ("memory_usage", self._check_memory_usage),
            ("disk_space", self._check_disk_space),
            ("llm_connection", self._check_llm_connection)
        ]
    
    async def perform_health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check"""
        results = {}
        overall_healthy = True
        
        for check_name, check_func in self.checks:
            try:
                result = await check_func()
                results[check_name] = result
                
                if not result.get("healthy", False):
                    overall_healthy = False
                    
            except Exception as e:
                results[check_name] = {
                    "healthy": False,
                    "error": str(e)
                }
                overall_healthy = False
        
        return {
            "overall_healthy": overall_healthy,
            "timestamp": datetime.now().isoformat(),
            "checks": results
        }
    
    async def _check_agent_capabilities(self) -> Dict[str, Any]:
        """Check agent capabilities"""
        try:
            capabilities = getattr(self.agent, 'capabilities', {})
            
            if not capabilities:
                return {"healthy": False, "reason": "No capabilities defined"}
            
            # Check if all capabilities are within valid range
            for capability, score in capabilities.items():
                if not (0 <= score <= 1):
                    return {
                        "healthy": False,
                        "reason": f"Invalid capability score for {capability}: {score}"
                    }
            
            return {
                "healthy": True,
                "capabilities": capabilities,
                "capability_count": len(capabilities)
            }
        
        except Exception as e:
            return {"healthy": False, "error": str(e)}
    
    async def _check_redis_connection(self) -> Dict[str, Any]:
        """Check Redis connectivity"""
        try:
            redis_client = redis.from_url(self.config.redis_url)
            
            # Test ping
            await redis_client.ping()
            
            # Test basic operations
            test_key = "health_check_test"
            await redis_client.set(test_key, "test_value", ex=10)
            value = await redis_client.get(test_key)
            await redis_client.delete(test_key)
            
            if value != b"test_value":
                return {"healthy": False, "reason": "Redis read/write test failed"}
            
            return {"healthy": True, "redis_url": self.config.redis_url}
        
        except Exception as e:
            return {"healthy": False, "error": str(e)}
    
    async def _check_memory_usage(self) -> Dict[str, Any]:
        """Check memory usage"""
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            memory_percent = process.memory_percent()
            
            # Check if memory usage is above threshold (80%)
            memory_threshold = 80
            is_healthy = memory_percent < memory_threshold
            
            return {
                "healthy": is_healthy,
                "memory_percent": memory_percent,
                "memory_rss": memory_info.rss,
                "memory_vms": memory_info.vms,
                "threshold": memory_threshold
            }
        
        except Exception as e:
            return {"healthy": False, "error": str(e)}
    
    async def _check_disk_space(self) -> Dict[str, Any]:
        """Check disk space"""
        try:
            disk_usage = psutil.disk_usage('/')
            disk_percent = (disk_usage.used / disk_usage.total) * 100
            
            # Check if disk usage is above threshold (90%)
            disk_threshold = 90
            is_healthy = disk_percent < disk_threshold
            
            return {
                "healthy": is_healthy,
                "disk_percent": disk_percent,
                "disk_free_gb": disk_usage.free / (1024**3),
                "disk_total_gb": disk_usage.total / (1024**3),
                "threshold": disk_threshold
            }
        
        except Exception as e:
            return {"healthy": False, "error": str(e)}
    
    async def _check_llm_connection(self) -> Dict[str, Any]:
        """Check LLM connectivity"""
        try:
            if not hasattr(self.agent, 'llm') or not self.agent.llm:
                return {"healthy": True, "reason": "No LLM configured"}
            
            # Perform a simple test request
            start_time = time.time()
            
            # This would be replaced with actual LLM test
            test_response = await self._test_llm_connection()
            
            latency = time.time() - start_time
            
            return {
                "healthy": True,
                "latency_seconds": latency,
                "test_response": test_response
            }
        
        except Exception as e:
            return {"healthy": False, "error": str(e)}
    
    async def _test_llm_connection(self) -> str:
        """Test LLM connection with simple request"""
        # Mock implementation - replace with actual LLM test
        await asyncio.sleep(0.1)
        return "LLM connection test successful"
```

### Logging and Observability

```python
# logging_config.py
import logging
import json
from datetime import datetime
from typing import Any, Dict
import structlog

# Structured logging setup
def setup_logging(service_name: str, level: str = "INFO"):
    """Setup structured logging"""
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        level=getattr(logging, level.upper()),
        handlers=[logging.StreamHandler()]
    )
    
    # Create logger
    logger = structlog.get_logger(service_name)
    
    return logger

# Agent logger wrapper
class AgentLogger:
    def __init__(self, agent_type: str, agent_id: str):
        self.logger = setup_logging(f"aican.agent.{agent_type}")
        self.agent_type = agent_type
        self.agent_id = agent_id
    
    def log_task_start(self, task_id: str, description: str):
        """Log task start"""
        self.logger.info(
            "Task started",
            task_id=task_id,
            agent_type=self.agent_type,
            agent_id=self.agent_id,
            description=description
        )
    
    def log_task_complete(self, task_id: str, result: Dict[str, Any], duration: float):
        """Log task completion"""
        self.logger.info(
            "Task completed",
            task_id=task_id,
            agent_type=self.agent_type,
            agent_id=self.agent_id,
            success=result.get("success", False),
            confidence=result.get("confidence", 0),
            duration_seconds=duration
        )
    
    def log_task_error(self, task_id: str, error: str, duration: float):
        """Log task error"""
        self.logger.error(
            "Task failed",
            task_id=task_id,
            agent_type=self.agent_type,
            agent_id=self.agent_id,
            error=error,
            duration_seconds=duration
        )
    
    def log_health_check(self, health_status: Dict[str, Any]):
        """Log health check results"""
        self.logger.info(
            "Health check performed",
            agent_type=self.agent_type,
            agent_id=self.agent_id,
            healthy=health_status["overall_healthy"],
            checks=health_status["checks"]
        )
    
    def log_agent_startup(self):
        """Log agent startup"""
        self.logger.info(
            "Agent started",
            agent_type=self.agent_type,
            agent_id=self.agent_id
        )
    
    def log_agent_shutdown(self):
        """Log agent shutdown"""
        self.logger.info(
            "Agent shutdown",
            agent_type=self.agent_type,
            agent_id=self.agent_id
        )
```

## Scaling and Load Balancing

### Horizontal Pod Autoscaler (HPA)

```yaml
# k8s/agent-hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: code-agent-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: code-agent
  minReplicas: 2
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  - type: Pods
    pods:
      metric:
        name: agent_active_tasks
      target:
        type: AverageValue
        averageValue: "5"
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Percent
        value: 100
        periodSeconds: 60
      - type: Pods
        value: 2
        periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 50
        periodSeconds: 60
```

### Load Balancer Configuration

```yaml
# k8s/agent-load-balancer.yaml
apiVersion: v1
kind: Service
metadata:
  name: code-agent-lb
  annotations:
    service.beta.kubernetes.io/aws-load-balancer-type: "nlb"
    service.beta.kubernetes.io/aws-load-balancer-backend-protocol: "http"
spec:
  type: LoadBalancer
  selector:
    app: aican-agent
    agent-type: code-generation
  ports:
  - name: http
    port: 80
    targetPort: 8000
    protocol: TCP
  - name: metrics
    port: 9090
    targetPort: 9090
    protocol: TCP
  sessionAffinity: None
```

### NGINX Load Balancer

```nginx
# nginx-agent-lb.conf
upstream code_agents {
    least_conn;
    server code-agent-1:8000 max_fails=3 fail_timeout=30s;
    server code-agent-2:8000 max_fails=3 fail_timeout=30s;
    server code-agent-3:8000 max_fails=3 fail_timeout=30s;
}

upstream research_agents {
    least_conn;
    server research-agent-1:8000 max_fails=3 fail_timeout=30s;
    server research-agent-2:8000 max_fails=3 fail_timeout=30s;
}

server {
    listen 80;
    server_name agents.aican.local;

    # Code agent endpoints
    location /code/ {
        proxy_pass http://code_agents/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Health check
        proxy_connect_timeout 5s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # Retry logic
        proxy_next_upstream error timeout invalid_header http_500 http_502 http_503;
        proxy_next_upstream_tries 3;
    }

    # Research agent endpoints
    location /research/ {
        proxy_pass http://research_agents/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        proxy_connect_timeout 5s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        proxy_next_upstream error timeout invalid_header http_500 http_502 http_503;
        proxy_next_upstream_tries 3;
    }

    # Health check endpoint
    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }
}
```

### Circuit Breaker Pattern

```python
# circuit_breaker.py
import time
import asyncio
from enum import Enum
from typing import Callable, Any, Dict
from dataclasses import dataclass

class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

@dataclass
class CircuitBreakerConfig:
    failure_threshold: int = 5
    recovery_timeout: int = 60
    expected_exception: type = Exception

class CircuitBreaker:
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        
        except self.config.expected_exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        return (
            self.last_failure_time is not None and
            time.time() - self.last_failure_time >= self.config.recovery_timeout
        )
    
    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        self.state = CircuitState.CLOSED
    
    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.config.failure_threshold:
            self.state = CircuitState.OPEN

# Agent with circuit breaker
class ResilientAgentClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.client = httpx.AsyncClient()
        
        # Circuit breaker for different operations
        self.circuit_breakers = {
            "health": CircuitBreaker(CircuitBreakerConfig(failure_threshold=3, recovery_timeout=30)),
            "tasks": CircuitBreaker(CircuitBreakerConfig(failure_threshold=5, recovery_timeout=60))
        }
    
    async def health_check_with_breaker(self) -> Dict[str, Any]:
        """Health check with circuit breaker"""
        return await self.circuit_breakers["health"].call(self._health_check)
    
    async def execute_task_with_breaker(self, description: str) -> Dict[str, Any]:
        """Execute task with circuit breaker"""
        return await self.circuit_breakers["tasks"].call(self._execute_task, description)
    
    async def _health_check(self) -> Dict[str, Any]:
        """Internal health check"""
        response = await self.client.get(f"{self.base_url}/health")
        response.raise_for_status()
        return response.json()
    
    async def _execute_task(self, description: str) -> Dict[str, Any]:
        """Internal task execution"""
        response = await self.client.post(
            f"{self.base_url}/tasks",
            json={"description": description}
        )
        response.raise_for_status()
        return response.json()
```

## Security Considerations

### Authentication and Authorization

```python
# auth.py
import jwt
import bcrypt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

class AuthManager:
    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm
    
    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(hours=1)
        
        to_encode.update({"exp": expire})
        
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired"
            )
        except jwt.JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
    
    def hash_password(self, password: str) -> str:
        """Hash password"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

# Authentication dependency
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """Get current authenticated user"""
    auth_manager = AuthManager(os.getenv("SECRET_KEY", "your-secret-key"))
    
    try:
        payload = auth_manager.verify_token(credentials.credentials)
        user_id = payload.get("sub")
        
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials"
            )
        
        return {"user_id": user_id, "permissions": payload.get("permissions", [])}
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )

# Role-based access control
def require_permission(permission: str):
    """Decorator for permission-based access control"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: Dict[str, Any] = Depends(get_current_user), **kwargs):
            user_permissions = current_user.get("permissions", [])
            
            if permission not in user_permissions and "admin" not in user_permissions:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions"
                )
            
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator

# Secure agent API endpoints
@app.post("/tasks")
@require_permission("agent:execute")
async def create_secure_task(
    task_request: TaskRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create task with authentication"""
    # Add user context to task
    task_request.context = task_request.context or {}
    task_request.context["user_id"] = current_user["user_id"]
    
    # Execute task
    return await create_task(task_request)
```

### Input Validation and Sanitization

```python
# validation.py
from pydantic import BaseModel, validator, Field
from typing import Optional, Dict, Any, List
import re

class SecureTaskRequest(BaseModel):
    description: str = Field(..., min_length=1, max_length=10000)
    priority: str = Field("medium", regex="^(low|medium|high|critical)$")
    timeout: int = Field(300, ge=30, le=3600)  # 30 seconds to 1 hour
    context: Optional[Dict[str, Any]] = Field(default_factory=dict)
    allowed_domains: Optional[List[str]] = Field(default_factory=list)
    
    @validator('description')
    def validate_description(cls, v):
        """Validate and sanitize description"""
        # Remove potentially dangerous content
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'vbscript:',
            r'onload=',
            r'onerror=',
            r'eval\(',
            r'exec\(',
            r'system\(',
            r'subprocess\.',
            r'os\.',
            r'import\s+os',
            r'__import__'
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise ValueError(f"Description contains potentially dangerous content")
        
        return v.strip()
    
    @validator('context')
    def validate_context(cls, v):
        """Validate context dictionary"""
        if not v:
            return {}
        
        # Limit context size
        if len(str(v)) > 50000:  # 50KB limit
            raise ValueError("Context too large")
        
        # Check for dangerous keys
        dangerous_keys = ['__class__', '__module__', '__globals__', 'eval', 'exec']
        
        def check_dict_recursive(d):
            if isinstance(d, dict):
                for key, value in d.items():
                    if key in dangerous_keys:
                        raise ValueError(f"Dangerous key in context: {key}")
                    check_dict_recursive(value)
            elif isinstance(d, list):
                for item in d:
                    check_dict_recursive(item)
        
        check_dict_recursive(v)
        return v
    
    @validator('allowed_domains')
    def validate_domains(cls, v):
        """Validate allowed domains"""
        if not v:
            return []
        
        domain_pattern = r'^[a-zA-Z0-9][a-zA-Z0-9-]*[a-zA-Z0-9]*\.([a-zA-Z]{2,}|[a-zA-Z]{2,}\.[a-zA-Z]{2,})$'
        
        for domain in v:
            if not re.match(domain_pattern, domain):
                raise ValueError(f"Invalid domain format: {domain}")
        
        return v

# Input sanitizer
class InputSanitizer:
    @staticmethod
    def sanitize_text(text: str) -> str:
        """Sanitize text input"""
        # Remove null bytes
        text = text.replace('\x00', '')
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove control characters except newlines and tabs
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t')
        
        return text.strip()
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize filename"""
        # Remove path traversal attempts
        filename = filename.replace('..', '').replace('/', '').replace('\\', '')
        
        # Allow only alphanumeric, dots, dashes, and underscores
        filename = re.sub(r'[^a-zA-Z0-9._-]', '', filename)
        
        # Limit length
        return filename[:255]
    
    @staticmethod
    def validate_json_depth(obj: Any, max_depth: int = 10, current_depth: int = 0) -> bool:
        """Validate JSON object depth to prevent nested attacks"""
        if current_depth > max_depth:
            return False
        
        if isinstance(obj, dict):
            return all(
                InputSanitizer.validate_json_depth(value, max_depth, current_depth + 1)
                for value in obj.values()
            )
        elif isinstance(obj, list):
            return all(
                InputSanitizer.validate_json_depth(item, max_depth, current_depth + 1)
                for item in obj
            )
        
        return True
```

### Rate Limiting

```python
# rate_limiting.py
import time
import asyncio
from collections import defaultdict, deque
from typing import Dict, Tuple
from fastapi import HTTPException, Request
import redis

class RateLimiter:
    def __init__(self, requests_per_minute: int = 60, burst_size: int = 10):
        self.requests_per_minute = requests_per_minute
        self.burst_size = burst_size
        self.clients = defaultdict(lambda: deque())
    
    async def is_allowed(self, client_id: str) -> Tuple[bool, Dict[str, Any]]:
        """Check if request is allowed"""
        now = time.time()
        minute_ago = now - 60
        
        # Clean old requests
        client_requests = self.clients[client_id]
        while client_requests and client_requests[0] < minute_ago:
            client_requests.popleft()
        
        # Check rate limit
        if len(client_requests) >= self.requests_per_minute:
            return False, {
                "error": "Rate limit exceeded",
                "requests_per_minute": self.requests_per_minute,
                "reset_time": int(client_requests[0] + 60)
            }
        
        # Check burst limit
        burst_start = now - 10  # 10 seconds
        recent_requests = sum(1 for req_time in client_requests if req_time > burst_start)
        
        if recent_requests >= self.burst_size:
            return False, {
                "error": "Burst limit exceeded",
                "burst_size": self.burst_size,
                "retry_after": 10
            }
        
        # Add current request
        client_requests.append(now)
        
        return True, {
            "requests_remaining": self.requests_per_minute - len(client_requests),
            "reset_time": int(minute_ago + 60)
        }

class RedisRateLimiter:
    def __init__(self, redis_url: str, requests_per_minute: int = 60):
        self.redis = redis.from_url(redis_url)
        self.requests_per_minute = requests_per_minute
    
    async def is_allowed(self, client_id: str) -> Tuple[bool, Dict[str, Any]]:
        """Check if request is allowed using Redis"""
        key = f"rate_limit:{client_id}"
        now = time.time()
        
        # Use Redis pipeline for atomic operations
        pipe = self.redis.pipeline()
        
        # Remove expired entries
        pipe.zremrangebyscore(key, 0, now - 60)
        
        # Count current requests
        pipe.zcard(key)
        
        # Add current request
        pipe.zadd(key, {str(now): now})
        
        # Set expiration
        pipe.expire(key, 60)
        
        results = await pipe.execute()
        current_requests = results[1]
        
        if current_requests >= self.requests_per_minute:
            # Remove the request we just added
            await self.redis.zrem(key, str(now))
            
            return False, {
                "error": "Rate limit exceeded",
                "requests_per_minute": self.requests_per_minute
            }
        
        return True, {
            "requests_remaining": self.requests_per_minute - current_requests - 1
        }

# Rate limiting middleware
async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware"""
    client_ip = request.client.host
    user_agent = request.headers.get("user-agent", "unknown")
    client_id = f"{client_ip}:{hash(user_agent)}"
    
    rate_limiter = RateLimiter(requests_per_minute=100, burst_size=20)
    
    allowed, info = await rate_limiter.is_allowed(client_id)
    
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=info,
            headers={"Retry-After": str(info.get("retry_after", 60))}
        )
    
    response = await call_next(request)
    
    # Add rate limit headers
    response.headers["X-RateLimit-Limit"] = str(rate_limiter.requests_per_minute)
    response.headers["X-RateLimit-Remaining"] = str(info.get("requests_remaining", 0))
    response.headers["X-RateLimit-Reset"] = str(info.get("reset_time", 0))
    
    return response
```

### Secrets Management

```python
# secrets_management.py
import os
import json
import boto3
from typing import Dict, Any, Optional
from cryptography.fernet import Fernet
import base64

class SecretsManager:
    def __init__(self, encryption_key: Optional[str] = None):
        self.encryption_key = encryption_key or os.getenv("ENCRYPTION_KEY")
        if self.encryption_key:
            self.cipher = Fernet(self.encryption_key.encode())
    
    def encrypt_secret(self, secret: str) -> str:
        """Encrypt a secret"""
        if not self.cipher:
            raise ValueError("No encryption key configured")
        
        encrypted = self.cipher.encrypt(secret.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt_secret(self, encrypted_secret: str) -> str:
        """Decrypt a secret"""
        if not self.cipher:
            raise ValueError("No encryption key configured")
        
        encrypted_bytes = base64.b64decode(encrypted_secret.encode())
        decrypted = self.cipher.decrypt(encrypted_bytes)
        return decrypted.decode()

class AWSSecretsManager:
    def __init__(self, region_name: str = "us-west-2"):
        self.client = boto3.client('secretsmanager', region_name=region_name)
    
    def get_secret(self, secret_name: str) -> Dict[str, Any]:
        """Get secret from AWS Secrets Manager"""
        try:
            response = self.client.get_secret_value(SecretId=secret_name)
            return json.loads(response['SecretString'])
        except Exception as e:
            raise ValueError(f"Failed to retrieve secret {secret_name}: {e}")
    
    def update_secret(self, secret_name: str, secret_value: Dict[str, Any]):
        """Update secret in AWS Secrets Manager"""
        try:
            self.client.update_secret(
                SecretId=secret_name,
                SecretString=json.dumps(secret_value)
            )
        except Exception as e:
            raise ValueError(f"Failed to update secret {secret_name}: {e}")

class KubernetesSecretsManager:
    def __init__(self, namespace: str = "default"):
        self.namespace = namespace
    
    def get_secret_from_env(self, secret_name: str) -> str:
        """Get secret from Kubernetes environment variables"""
        env_var = f"{secret_name.upper().replace('-', '_')}"
        secret_value = os.getenv(env_var)
        
        if not secret_value:
            raise ValueError(f"Secret {secret_name} not found in environment")
        
        return secret_value
    
    def get_secret_from_file(self, secret_name: str) -> str:
        """Get secret from Kubernetes mounted file"""
        secret_path = f"/var/secrets/{secret_name}"
        
        try:
            with open(secret_path, 'r') as f:
                return f.read().strip()
        except FileNotFoundError:
            raise ValueError(f"Secret file {secret_path} not found")

# Unified secrets interface
class ConfigManager:
    def __init__(self):
        self.aws_secrets = AWSSecretsManager() if self._aws_available() else None
        self.k8s_secrets = KubernetesSecretsManager()
        self.local_secrets = SecretsManager()
    
    def _aws_available(self) -> bool:
        """Check if AWS credentials are available"""
        try:
            boto3.Session().get_credentials()
            return True
        except:
            return False
    
    def get_secret(self, secret_name: str, source: str = "auto") -> str:
        """Get secret from specified source"""
        if source == "auto":
            # Try different sources in order of preference
            sources = ["k8s_env", "k8s_file", "aws", "local"]
        else:
            sources = [source]
        
        for src in sources:
            try:
                if src == "k8s_env":
                    return self.k8s_secrets.get_secret_from_env(secret_name)
                elif src == "k8s_file":
                    return self.k8s_secrets.get_secret_from_file(secret_name)
                elif src == "aws" and self.aws_secrets:
                    secrets = self.aws_secrets.get_secret(secret_name)
                    return secrets.get(secret_name, "")
                elif src == "local":
                    return os.getenv(secret_name, "")
            except:
                continue
        
        raise ValueError(f"Secret {secret_name} not found in any source")
    
    def get_agent_config(self) -> Dict[str, Any]:
        """Get complete agent configuration with secrets"""
        return {
            "openai_api_key": self.get_secret("openai-api-key"),
            "redis_url": self.get_secret("redis-url"),
            "database_url": self.get_secret("database-url"),
            "langsmith_api_key": self.get_secret("langsmith-api-key"),
            "encryption_key": self.get_secret("encryption-key")
        }

# Usage in agent initialization
def initialize_secure_agent():
    """Initialize agent with secure configuration"""
    config_manager = ConfigManager()
    
    # Get secure configuration
    secure_config = config_manager.get_agent_config()
    
    # Initialize agent with secrets
    agent_config = AgentConfig(
        agent_type=os.getenv("AGENT_TYPE", "code"),
        llm_model=os.getenv("LLM_MODEL"),
        redis_url=secure_config["redis_url"],
        # Don't log sensitive values
        metrics_enabled=True
    )
    
    # Set LLM API key securely
    os.environ["OPENAI_API_KEY"] = secure_config["openai_api_key"]
    
    return create_agent(agent_config.agent_type), agent_config
```

## Example Deployments

### Example 1: Research Agent Deployment

```python
# examples/research_agent_deployment.py
"""
Complete example of deploying a research agent with monitoring and security
"""

import asyncio
import os
from datetime import datetime

from aican.agents.registry import create_agent
from aican.agents.api import AgentAPI
from aican.state.models import create_initial_state

async def deploy_research_agent():
    """Deploy research agent with full production setup"""
    
    # Configuration
    config = {
        "agent_type": "research",
        "redis_url": os.getenv("REDIS_URL", "redis://localhost:6379"),
        "port": int(os.getenv("PORT", "8001")),
        "metrics_port": int(os.getenv("METRICS_PORT", "9091")),
        "log_level": os.getenv("LOG_LEVEL", "INFO")
    }
    
    # Initialize logger
    logger = setup_logging("research_agent", config["log_level"])
    logger.info("Starting research agent deployment", config=config)
    
    try:
        # Create agent
        agent = create_agent(config["agent_type"])
        logger.info("Research agent created", capabilities=agent.capabilities)
        
        # Setup management
        agent_config = AgentConfig.from_env()
        manager = AgentManager(agent, agent_config)
        
        # Start API server
        api = AgentAPI(agent, config["port"])
        
        async with manager.lifecycle():
            logger.info("Research agent started successfully")
            
            # Example research task
            state = create_initial_state("research_demo", "Research latest AI safety developments")
            result = await agent.run(state)
            
            logger.info("Demo research completed", result=result)
            
            # Keep running
            await api.serve()
    
    except Exception as e:
        logger.error("Research agent deployment failed", error=str(e))
        raise

if __name__ == "__main__":
    asyncio.run(deploy_research_agent())
```

Dockerfile for research agent:

```dockerfile
# Dockerfile.research-agent
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy agent code
COPY aican/ ./aican/
COPY examples/research_agent_deployment.py .

# Environment variables
ENV AGENT_TYPE=research
ENV PORT=8000
ENV METRICS_PORT=9090
ENV PYTHONPATH=/app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Non-root user
RUN useradd -m -u 1000 agent
USER agent

EXPOSE 8000 9090

CMD ["python", "research_agent_deployment.py"]
```

### Example 2: Code Generation Agent with Auto-scaling

```python
# examples/code_agent_scaling.py
"""
Code generation agent with horizontal auto-scaling
"""

import asyncio
import os
import signal
from typing import Dict, Any

from aican.agents.registry import create_agent
from aican.agents.task_queue import RedisTaskQueue, TaskWorker

class ScalableCodeAgent:
    def __init__(self):
        self.config = AgentConfig.from_env()
        self.agent = create_agent("code_generation")
        self.task_queue = RedisTaskQueue(self.config.redis_url)
        self.workers = []
        self.running = False
    
    async def start(self, num_workers: int = None):
        """Start agent with multiple workers"""
        # Auto-detect number of workers based on CPU cores
        if num_workers is None:
            num_workers = min(os.cpu_count(), 4)
        
        self.running = True
        
        # Start task workers
        for i in range(num_workers):
            worker = TaskWorker("code_generation", self.task_queue)
            worker_task = asyncio.create_task(worker.start())
            self.workers.append((worker, worker_task))
        
        print(f"Started {num_workers} code generation workers")
        
        # Setup graceful shutdown
        def signal_handler(signum, frame):
            print(f"Received signal {signum}, shutting down...")
            self.running = False
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Keep running until signal
        while self.running:
            await asyncio.sleep(1)
        
        await self.stop()
    
    async def stop(self):
        """Stop all workers gracefully"""
        print("Stopping workers...")
        
        for worker, task in self.workers:
            worker.running = False
            task.cancel()
        
        # Wait for workers to stop
        await asyncio.gather(*[task for _, task in self.workers], return_exceptions=True)
        print("All workers stopped")
    
    async def submit_task(self, description: str, context: Dict[str, Any] = None) -> str:
        """Submit a task to the queue"""
        task_data = {
            "description": description,
            "context": context or {},
            "timestamp": datetime.now().isoformat()
        }
        
        task_id = await self.task_queue.enqueue_task("code_generation", task_data)
        return task_id
    
    async def get_result(self, task_id: str) -> Dict[str, Any]:
        """Get task result"""
        return await self.task_queue.get_result(task_id)

async def main():
    agent = ScalableCodeAgent()
    
    # Start in background
    start_task = asyncio.create_task(agent.start(num_workers=3))
    
    # Example usage
    await asyncio.sleep(2)  # Wait for workers to start
    
    # Submit test tasks
    task_ids = []
    for i in range(5):
        task_id = await agent.submit_task(
            f"Generate a Python class for task {i}",
            {"style": "modern", "include_tests": True}
        )
        task_ids.append(task_id)
        print(f"Submitted task {i}: {task_id}")
    
    # Wait for results
    for task_id in task_ids:
        while True:
            result = await agent.get_result(task_id)
            if result:
                print(f"Task {task_id} completed: {result['success']}")
                break
            await asyncio.sleep(1)
    
    # Stop agent
    agent.running = False
    await start_task

if __name__ == "__main__":
    asyncio.run(main())
```

Kubernetes deployment with HPA:

```yaml
# k8s/code-agent-scaling.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: code-agent-scalable
spec:
  replicas: 2
  selector:
    matchLabels:
      app: code-agent-scalable
  template:
    metadata:
      labels:
        app: code-agent-scalable
    spec:
      containers:
      - name: code-agent
        image: aican-code-agent:latest
        env:
        - name: AGENT_TYPE
          value: "code_generation"
        - name: REDIS_URL
          value: "redis://redis-service:6379"
        - name: NUM_WORKERS
          value: "3"
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
        ports:
        - containerPort: 8000
        - containerPort: 9090

---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: code-agent-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: code-agent-scalable
  minReplicas: 2
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Pods
    pods:
      metric:
        name: agent_queue_length
      target:
        type: AverageValue
        averageValue: "10"
```

### Example 3: Multi-Agent Workflow Deployment

```python
# examples/multi_agent_workflow.py
"""
Complete multi-agent workflow deployment
"""

import asyncio
from typing import List, Dict, Any

from aican.orchestrator.core import AiCanOrchestrator
from aican.agents.client import MultiAgentClient

class ProductionWorkflow:
    def __init__(self):
        self.orchestrator = AiCanOrchestrator()
        self.client = MultiAgentClient()
    
    async def deploy_full_stack_app(self, requirements: str) -> Dict[str, Any]:
        """Deploy a complete full-stack application"""
        
        workflow_tasks = [
            {
                "agent_type": "research",
                "description": f"Research architecture and technology stack for: {requirements}",
                "priority": "high"
            },
            {
                "agent_type": "code_generation",
                "description": "Generate backend API based on research findings",
                "depends_on": ["research"]
            },
            {
                "agent_type": "code_generation",
                "description": "Generate frontend application",
                "depends_on": ["research"]
            },
            {
                "agent_type": "test_generation",
                "description": "Generate comprehensive test suite",
                "depends_on": ["code_generation"]
            },
            {
                "agent_type": "documentation",
                "description": "Generate project documentation",
                "depends_on": ["code_generation", "test_generation"]
            },
            {
                "agent_type": "deployment",
                "description": "Prepare deployment configuration",
                "depends_on": ["test_generation"]
            }
        ]
        
        # Execute workflow
        results = await self.orchestrator.run(
            f"Build complete application: {requirements}",
            workflow_id=f"fullstack_{int(time.time())}"
        )
        
        return results
    
    async def deploy_microservice(self, service_spec: Dict[str, Any]) -> Dict[str, Any]:
        """Deploy a microservice with full CI/CD"""
        
        service_name = service_spec["name"]
        
        workflow = [
            {
                "agent_type": "code_generation",
                "description": f"Generate {service_name} microservice",
                "context": service_spec
            },
            {
                "agent_type": "test_generation",
                "description": f"Generate tests for {service_name}",
                "depends_on": ["code_generation"]
            },
            {
                "agent_type": "deployment",
                "description": f"Create Kubernetes deployment for {service_name}",
                "depends_on": ["test_generation"]
            },
            {
                "agent_type": "monitoring",
                "description": f"Setup monitoring for {service_name}",
                "depends_on": ["deployment"]
            }
        ]
        
        return await self.client.execute_workflow(workflow)

# Example deployment script
async def deploy_production_system():
    """Deploy complete production system"""
    
    workflow = ProductionWorkflow()
    
    # Deploy main application
    app_result = await workflow.deploy_full_stack_app(
        "E-commerce platform with user management, product catalog, and payment processing"
    )
    
    print(f"Main application deployment: {app_result['success']}")
    
    # Deploy supporting microservices
    microservices = [
        {
            "name": "user-service",
            "type": "api",
            "database": "postgresql",
            "features": ["authentication", "user-profiles", "permissions"]
        },
        {
            "name": "payment-service",
            "type": "api",
            "database": "postgresql",
            "features": ["payment-processing", "billing", "invoicing"],
            "security": "high"
        },
        {
            "name": "notification-service",
            "type": "worker",
            "queue": "redis",
            "features": ["email", "sms", "push-notifications"]
        }
    ]
    
    microservice_results = []
    for service_spec in microservices:
        result = await workflow.deploy_microservice(service_spec)
        microservice_results.append(result)
        print(f"Microservice {service_spec['name']}: {result.get('success', False)}")
    
    return {
        "main_app": app_result,
        "microservices": microservice_results
    }

if __name__ == "__main__":
    result = asyncio.run(deploy_production_system())
    print(f"Complete system deployment result: {result}")
```

### Example 4: Edge Deployment

```python
# examples/edge_deployment.py
"""
Lightweight agent deployment for edge computing
"""

import asyncio
import os
from typing import Dict, Any

class EdgeAgent:
    """Lightweight agent for edge deployment"""
    
    def __init__(self, agent_type: str):
        self.agent_type = agent_type
        self.capabilities = self._get_edge_capabilities()
        self.cache = {}
    
    def _get_edge_capabilities(self) -> Dict[str, float]:
        """Reduced capabilities for edge deployment"""
        if self.agent_type == "code_generation":
            return {
                "simple_code_generation": 0.8,
                "code_formatting": 0.9,
                "syntax_checking": 0.85
            }
        elif self.agent_type == "data":
            return {
                "data_validation": 0.9,
                "simple_analytics": 0.7,
                "data_transformation": 0.8
            }
        return {}
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute task with caching for edge performance"""
        
        # Check cache first
        cache_key = f"{self.agent_type}:{hash(task)}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        # Simulate lightweight processing
        await asyncio.sleep(0.1)
        
        result = {
            "success": True,
            "agent_type": self.agent_type,
            "task": task,
            "result": f"Edge-processed result for {task}",
            "capabilities_used": list(self.capabilities.keys()),
            "edge_optimized": True
        }
        
        # Cache result
        self.cache[cache_key] = result
        
        return result

# Edge deployment with minimal dependencies
async def deploy_edge_agents():
    """Deploy multiple agents for edge computing"""
    
    agents = {
        "code": EdgeAgent("code_generation"),
        "data": EdgeAgent("data")
    }
    
    # Example edge tasks
    tasks = [
        ("code", "Generate simple validation function"),
        ("data", "Validate JSON payload structure"),
        ("code", "Format Python code snippet"),
        ("data", "Transform CSV to JSON")
    ]
    
    results = []
    for agent_type, task in tasks:
        result = await agents[agent_type].execute(task)
        results.append(result)
        print(f"Edge task completed: {task} -> {result['success']}")
    
    return results

# Lightweight edge server
from http.server import HTTPServer, BaseHTTPRequestHandler
import json

class EdgeAgentHandler(BaseHTTPRequestHandler):
    agents = {
        "code": EdgeAgent("code_generation"),
        "data": EdgeAgent("data")
    }
    
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            request_data = json.loads(post_data.decode('utf-8'))
            agent_type = request_data.get("agent_type")
            task = request_data.get("task")
            
            if agent_type in self.agents:
                # Run async task in sync context
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                result = loop.run_until_complete(
                    self.agents[agent_type].execute(task)
                )
                loop.close()
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())
            else:
                self.send_error(400, "Invalid agent type")
        
        except Exception as e:
            self.send_error(500, str(e))
    
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            health = {
                "status": "healthy",
                "agents": list(self.agents.keys()),
                "edge_optimized": True
            }
            self.wfile.write(json.dumps(health).encode())
        else:
            self.send_error(404)

def run_edge_server(port: int = 8000):
    """Run lightweight edge server"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, EdgeAgentHandler)
    print(f"Edge agent server running on port {port}")
    httpd.serve_forever()

if __name__ == "__main__":
    if os.getenv("EDGE_SERVER", "false").lower() == "true":
        run_edge_server()
    else:
        asyncio.run(deploy_edge_agents())
```

Lightweight edge Dockerfile:

```dockerfile
# Dockerfile.edge
FROM python:3.11-alpine

WORKDIR /app

# Install minimal dependencies
RUN pip install --no-cache-dir aioredis

# Copy edge deployment code
COPY examples/edge_deployment.py .

# Minimal configuration
ENV EDGE_SERVER=true
ENV PORT=8000

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=2 \
    CMD wget --quiet --tries=1 --spider http://localhost:8000/health || exit 1

CMD ["python", "edge_deployment.py"]
```

This comprehensive guide provides everything needed to deploy AiCan agents in various environments, from development to production, with full consideration of security, monitoring, scaling, and operational concerns. Each example can be adapted to specific use cases and requirements.