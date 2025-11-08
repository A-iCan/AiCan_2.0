# AiCan Enhanced Workflow Management System

## Overview

The AiCan Enhanced Workflow Management System is a comprehensive, production-ready workflow orchestration platform designed specifically for the AiCan ecosystem. It provides advanced capabilities for managing complex workflows, from simple karaoke processing to sophisticated multi-step operations with intelligent error handling, monitoring, and recovery.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Core Components](#core-components)
3. [Installation & Setup](#installation--setup)
4. [Quick Start Guide](#quick-start-guide)
5. [Workflow Definition](#workflow-definition)
6. [API Reference](#api-reference)
7. [Integration Patterns](#integration-patterns)
8. [Monitoring & Operations](#monitoring--operations)
9. [Error Handling & Recovery](#error-handling--recovery)
10. [Performance Optimization](#performance-optimization)
11. [Security Considerations](#security-considerations)
12. [Troubleshooting](#troubleshooting)
13. [Best Practices](#best-practices)

---

## Architecture Overview

The AiCan Workflow System follows a modular architecture with five core components:

```
┌─────────────────────────────────────────────────────────────┐
│                    AiCan Enhanced API                       │
│                    (REST + WebSocket)                       │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────┼───────────────────────────────────────┐
│     Enhanced Workflow Engine     │     Advanced Execution    │
│     - Workflow Management        │     Engine                 │
│     - Orchestration Logic        │     - Task Execution      │
│     - Tu Agent Integration       │     - Dependency Resolver │
└─────────────────────┼───────────────────┬───────────────────┘
                      │                   │
┌─────────────────────┼───────────────────┼───────────────────┐
│  Enhanced State     │  Error Handling   │  Monitoring       │
│  Manager            │  System           │  System           │
│  - Persistence      │  - Circuit Breakers│ - Metrics        │
│  - Transactions     │  - Retry Logic    │  - Alerts         │
│  - Caching         │  - Recovery       │  - Health Checks  │
└─────────────────────┴───────────────────┴───────────────────┘
```

### Key Features

- **Advanced Orchestration**: Hybrid execution modes (sequential, parallel, conditional, intelligent)
- **State Management**: ACID transactions, caching, and checkpoint-based recovery
- **Error Resilience**: Circuit breakers, intelligent retry mechanisms, and automated recovery
- **Real-time Monitoring**: Comprehensive metrics, health checks, and alerting
- **Production Ready**: High availability, scalability, and security features

---

## Core Components

### 1. Enhanced Workflow Engine (`aican_enhanced_workflow_system.py`)

The core orchestration engine that manages workflow definitions, executions, and lifecycle.

**Key Features:**
- Unified YAML/JSON workflow definitions
- Multiple execution modes (sequential, parallel, hybrid, intelligent)
- Tu Agent integration for approval workflows
- Real-time execution tracking
- Comprehensive task management

**Example Usage:**
```python
from aican_enhanced_workflow_system import create_enhanced_workflow_engine

# Initialize engine
engine = await create_enhanced_workflow_engine({
    "database_path": "workflows.db",
    "max_workers": 16
})

# Create workflow from YAML
workflow_id = await engine.create_workflow_from_yaml(yaml_content)

# Execute workflow
execution_id = await engine.start_workflow(workflow_id, context)
```

### 2. Advanced Execution Engine (`aican_advanced_execution_engine.py`)

Sophisticated task execution system with intelligent dependency resolution and resource management.

**Key Features:**
- Dynamic dependency resolution
- Resource-aware task scheduling
- Circuit breaker patterns
- Performance profiling
- Parallel execution optimization

**Example Usage:**
```python
from aican_advanced_execution_engine import create_advanced_execution_engine

# Initialize execution engine
exec_engine = await create_advanced_execution_engine({
    "max_workers": 16,
    "cpu_cores": 8,
    "memory_gb": 16
})

# Execute workflow with advanced orchestration
success = await exec_engine.execute_workflow(execution, tasks)
```

### 3. Enhanced State Manager (`aican_state_manager.py`)

Robust persistence layer with ACID transactions, caching, and recovery capabilities.

**Key Features:**
- ACID transaction support
- Multi-version concurrency control
- Automatic backup and recovery
- Efficient querying and indexing
- Compression and storage optimization

**Example Usage:**
```python
from aican_state_manager import create_enhanced_state_manager

# Initialize state manager
state_mgr = await create_enhanced_state_manager({
    "database_path": "state.db",
    "cache_enabled": True,
    "compression": True
})

# Store workflow with transaction
transaction_id = state_mgr.begin_transaction()
await state_mgr.store_workflow(workflow, transaction_id)
await state_mgr.commit_transaction(transaction_id)
```

### 4. Error Handling System (`aican_error_handling_system.py`)

Comprehensive error management with intelligent recovery and circuit breaker patterns.

**Key Features:**
- Multi-level error classification
- Adaptive retry mechanisms
- Circuit breaker patterns
- Error correlation and root cause analysis
- Automated incident response

**Example Usage:**
```python
from aican_error_handling_system import create_enhanced_error_handler

# Initialize error handler
error_handler = await create_enhanced_error_handler({
    "circuit_breakers": {
        "karaoke_processing": {"failure_threshold": 5}
    }
})

# Handle error with context
error_context = await error_handler.handle_error(
    exception, context, workflow_id, execution_id
)
```

### 5. Monitoring System (`aican_monitoring_system.py`)

Real-time monitoring, metrics collection, and alerting system.

**Key Features:**
- Real-time metrics collection
- Intelligent anomaly detection
- Configurable alerting rules
- Health check automation
- Performance profiling

**Example Usage:**
```python
from aican_monitoring_system import create_enhanced_monitoring_system

# Initialize monitoring
monitor = await create_enhanced_monitoring_system({
    "prometheus_enabled": True,
    "retention_days": 7
})

# Record metrics
monitor.record_metric("workflow_duration", 123.45, {"workflow_id": "test"})

# Add alert rule
monitor.create_alert_rule(AlertRule(
    id="high_error_rate",
    name="High Error Rate Alert",
    metric_name="error_rate",
    threshold=5.0,
    severity=AlertSeverity.WARNING
))
```

### 6. Enhanced API (`aican_enhanced_api.py`)

Production-ready REST API with comprehensive workflow management endpoints.

**Key Features:**
- Full CRUD operations for workflows
- Real-time execution control
- Bulk operations support
- WebSocket for live updates
- Comprehensive error handling

---

## Installation & Setup

### Prerequisites

- Python 3.8+
- SQLite 3.24+
- Optional: PostgreSQL/MySQL for production deployments
- Optional: Redis for distributed caching
- Optional: Prometheus/Grafana for monitoring

### Installation

1. **Clone the Repository**
```bash
git clone <repository-url>
cd AiCan_2.0
```

2. **Install Dependencies**
```bash
pip install -r requirements.txt

# For full API functionality
pip install fastapi uvicorn

# For monitoring integration
pip install prometheus-client

# For advanced features
pip install psutil aiofiles
```

3. **Initialize Database**
```bash
python -c "
from aican_enhanced_workflow_system import create_enhanced_workflow_engine
import asyncio

async def init():
    engine = await create_enhanced_workflow_engine()
    print('Database initialized successfully')

asyncio.run(init())
"
```

4. **Start the API Server**
```bash
python aican_enhanced_api.py
```

The API will be available at `http://localhost:8002` with documentation at `http://localhost:8002/docs`.

---

## Quick Start Guide

### 1. Create Your First Workflow

Create a simple karaoke processing workflow:

```yaml
# basic_karaoke.yaml
id: basic_karaoke
name: Basic Karaoke Processing
description: Simple karaoke workflow for YouTube videos
version: 1.0.0
execution_mode: hybrid
max_concurrent_tasks: 3

tasks:
  - id: validate_url
    name: Validate YouTube URL
    type: api_call
    parameters:
      url: "https://www.youtube.com/oembed"
      method: GET
      params:
        url: "${input.youtube_url}"
        format: json
    timeout: 30
    max_retries: 2

  - id: download_audio
    name: Download Audio
    type: karaoke_process
    parameters:
      youtube_url: "${input.youtube_url}"
      quality: "${input.quality:high}"
    dependencies:
      - task_id: validate_url
    timeout: 600
    max_retries: 3

  - id: separate_audio
    name: Separate Vocals
    type: audio_separation
    parameters:
      input_file: "${download_audio.result.audio_file}"
      algorithm: spleeter
    dependencies:
      - task_id: download_audio
    timeout: 300

triggers:
  - type: manual
    enabled: true
  - type: api_webhook
    enabled: true
    parameters:
      endpoint: "/webhook/karaoke-basic"

notifications:
  on_completion:
    webhook: "${config.webhook_url}"
    email: "${config.notification_email}"

tags: ["karaoke", "basic", "youtube"]
```

### 2. Upload and Execute via API

```bash
# Create workflow
curl -X POST "http://localhost:8002/workflows" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Basic Karaoke Processing",
    "description": "Simple karaoke workflow",
    "category": "karaoke",
    "definition_type": "yaml",
    "definition_content": "<yaml-content-here>",
    "tags": ["karaoke", "demo"]
  }'

# Execute workflow
curl -X POST "http://localhost:8002/workflows/{workflow_id}/execute" \
  -H "Content-Type: application/json" \
  -d '{
    "variables": {
      "youtube_url": "https://youtube.com/watch?v=demo",
      "quality": "high"
    },
    "priority": 7
  }'
```

### 3. Monitor Execution

```bash
# Get execution status
curl "http://localhost:8002/executions/{execution_id}"

# Get execution tasks
curl "http://localhost:8002/executions/{execution_id}/tasks"

# WebSocket for real-time updates
wscat -c ws://localhost:8002/ws
```

---

## Workflow Definition

### Schema Structure

```yaml
# Required fields
id: string                    # Unique workflow identifier
name: string                  # Human-readable name
description: string           # Workflow description
version: string               # Version (semantic versioning)

# Execution configuration
execution_mode: enum          # sequential|parallel|hybrid|intelligent
max_concurrent_tasks: int     # Maximum parallel tasks
timeout: int                  # Workflow timeout (seconds)
max_retries: int             # Maximum retry attempts

# Security and approval
requires_approval: bool       # Requires Tu Agent approval
allowed_users: [string]       # Authorized users
allowed_roles: [string]       # Authorized roles

# Tasks definition
tasks:
  - id: string               # Unique task identifier
    name: string             # Task name
    type: enum               # Task type (see Task Types)
    description: string      # Task description
    
    # Execution parameters
    parameters: object       # Task-specific parameters
    environment: object      # Environment variables
    working_directory: string # Working directory
    
    # Dependencies
    dependencies:
      - task_id: string      # Dependent task ID
        condition: string    # Optional condition
        wait_for_completion: bool
        required_status: enum
        timeout: int
    
    # Control flow
    condition: string        # Execution condition
    preconditions: [string]  # Pre-execution checks
    postconditions: [string] # Post-execution validations
    
    # Error handling
    timeout: int            # Task timeout
    max_retries: int        # Maximum retries
    retry_delay: int        # Delay between retries
    retry_backoff: float    # Backoff multiplier
    ignore_failure: bool    # Continue on failure
    
    # Resource requirements
    resources:
      cpu_cores: int        # Required CPU cores
      memory_mb: int        # Required memory (MB)
      disk_mb: int         # Required disk space (MB)
      gpu_count: int       # Required GPUs
    
    # Callbacks
    on_start: [string]      # Start callbacks
    on_success: [string]    # Success callbacks
    on_failure: [string]    # Failure callbacks
    on_retry: [string]      # Retry callbacks

# Triggers
triggers:
  - type: enum             # manual|scheduled|webhook|file_watch
    enabled: bool
    parameters: object     # Trigger-specific config
    conditions: [string]   # Trigger conditions
    cron_expression: string # For scheduled triggers

# Notifications
notifications:
  on_completion:
    webhook: string        # Webhook URL
    email: string         # Email address
  on_failure:
    webhook: string
    email: string
    alert: bool           # Create alert

# Metadata
tags: [string]            # Classification tags
metadata: object          # Additional metadata
```

### Task Types

#### AiCan Specific Tasks

- **`karaoke_process`**: YouTube karaoke processing
- **`vietnamese_lyrics`**: Vietnamese lyrics fetching and processing
- **`audio_separation`**: AI-powered vocal/instrumental separation
- **`video_generation`**: Karaoke video generation with lyrics
- **`lyrics_sync`**: Lyrics synchronization with audio

#### System Tasks

- **`api_call`**: HTTP API requests
- **`shell_command`**: Shell command execution
- **`python_script`**: Python script execution
- **`file_operation`**: File system operations
- **`data_transformation`**: Data processing and transformation

#### Control Flow Tasks

- **`conditional`**: Conditional execution branching
- **`loop`**: Iterative task execution
- **`parallel`**: Parallel task execution
- **`wait`**: Delay/wait operations
- **`barrier`**: Synchronization barriers

#### Integration Tasks

- **`agent_task`**: AiCan agent task execution
- **`tu_approval`**: Tu Agent approval request
- **`webhook`**: Webhook notifications
- **`email`**: Email notifications

### Variable Substitution

The workflow system supports dynamic variable substitution:

- **Input variables**: `${input.variable_name}`
- **Task results**: `${task_id.result.field}`
- **Environment variables**: `${env.VAR_NAME}`
- **Configuration values**: `${config.setting_name}`
- **Default values**: `${input.var_name:default_value}`

### Example: Vietnamese Karaoke Workflow

```yaml
id: vietnamese_karaoke
name: Vietnamese Karaoke Processing
description: Advanced Vietnamese karaoke with lyrics processing
version: 1.0.0
execution_mode: hybrid
max_concurrent_tasks: 4

tasks:
  - id: validate_url
    name: Validate YouTube URL
    type: api_call
    parameters:
      url: "https://www.youtube.com/oembed"
      method: GET
      params:
        url: "${input.youtube_url}"
    timeout: 30

  - id: download_content
    name: Download Video and Audio
    type: karaoke_process
    parameters:
      youtube_url: "${input.youtube_url}"
      quality: "${input.quality:high}"
      download_video: true
    dependencies: [validate_url]
    timeout: 900

  - id: get_vietnamese_lyrics
    name: Fetch Vietnamese Lyrics
    type: vietnamese_lyrics
    parameters:
      song_title: "${download_content.result.title}"
      artist: "${download_content.result.artist}"
      dialect: "${input.dialect:northern}"
    dependencies: [download_content]
    timeout: 120

  - id: correct_lyrics
    name: Correct Vietnamese Lyrics
    type: agent_task
    parameters:
      agent_type: vietnamese_corrector
      task:
        lyrics: "${get_vietnamese_lyrics.result.lyrics}"
        dialect: "${input.dialect:northern}"
    dependencies: [get_vietnamese_lyrics]
    timeout: 180

  - id: separate_audio
    name: AI Audio Separation
    type: audio_separation
    parameters:
      input_file: "${download_content.result.audio_file}"
      algorithm: demucs
      stems: 4
    dependencies: [download_content]
    timeout: 600

  - id: sync_lyrics
    name: Synchronize Lyrics
    type: lyrics_sync
    parameters:
      audio_file: "${separate_audio.result.vocals_file}"
      lyrics: "${correct_lyrics.result.corrected_lyrics}"
      language: vi
    dependencies: [separate_audio, correct_lyrics]
    timeout: 300

  - id: generate_video
    name: Generate Karaoke Video
    type: video_generation
    parameters:
      audio_file: "${separate_audio.result.instrumental_file}"
      lyrics_file: "${sync_lyrics.result.synchronized_lyrics}"
      template: vietnamese_karaoke
      resolution: "1920x1080"
    dependencies: [sync_lyrics]
    timeout: 900

triggers:
  - type: manual
    enabled: true
  - type: api_webhook
    enabled: true
    parameters:
      endpoint: "/webhook/vietnamese-karaoke"

tags: ["karaoke", "vietnamese", "advanced"]
```

---

## API Reference

### Base URL
```
http://localhost:8002
```

### Authentication
Currently supports bearer token authentication (configurable).

### Workflow Management

#### Create Workflow
```http
POST /workflows
Content-Type: application/json

{
  "name": "string",
  "description": "string",
  "category": "string",
  "definition_type": "yaml|json",
  "definition_content": "string",
  "tags": ["string"],
  "execution_mode": "hybrid",
  "max_concurrent_tasks": 5,
  "timeout": 3600,
  "requires_approval": true
}
```

#### List Workflows
```http
GET /workflows?category=karaoke&tags=demo&limit=50&offset=0
```

#### Get Workflow
```http
GET /workflows/{workflow_id}
```

#### Update Workflow
```http
PUT /workflows/{workflow_id}
Content-Type: application/json

{
  "name": "Updated Name",
  "description": "Updated description",
  "tags": ["updated", "tags"]
}
```

#### Delete Workflow
```http
DELETE /workflows/{workflow_id}
```

### Execution Management

#### Execute Workflow
```http
POST /workflows/{workflow_id}/execute
Content-Type: application/json

{
  "context": {
    "user_id": "user123",
    "source": "api"
  },
  "variables": {
    "youtube_url": "https://youtube.com/watch?v=demo",
    "quality": "high"
  },
  "priority": 7,
  "max_retries": 3
}
```

#### List Executions
```http
GET /executions?workflow_id={id}&status=running&limit=50
```

#### Get Execution
```http
GET /executions/{execution_id}
```

#### Get Execution Tasks
```http
GET /executions/{execution_id}/tasks
```

#### Control Execution
```http
POST /executions/{execution_id}/pause
POST /executions/{execution_id}/resume
POST /executions/{execution_id}/cancel
```

### Bulk Operations

#### Bulk Workflow Operations
```http
POST /workflows/bulk
Content-Type: application/json

{
  "operation": "execute",
  "workflow_ids": ["id1", "id2", "id3"],
  "parameters": {
    "priority": 7,
    "context": {"batch_id": "batch_123"}
  }
}
```

### System Information

#### Health Check
```http
GET /health
```

Response:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "version": "2.0.0",
  "uptime": 3600.0,
  "components": {
    "workflow_engine": {"status": "healthy"},
    "execution_engine": {"status": "healthy"},
    "state_manager": {"status": "healthy"},
    "error_handler": {"status": "healthy"},
    "monitoring_system": {"status": "healthy"}
  },
  "overall_health_score": 100.0,
  "active_executions": 5,
  "total_workflows": 25
}
```

#### Get Metrics
```http
GET /metrics
```

#### Get Alerts
```http
GET /alerts?status=active&severity=warning
```

### WebSocket Real-time Updates

Connect to `ws://localhost:8002/ws` for real-time updates:

```javascript
const ws = new WebSocket('ws://localhost:8002/ws');

ws.onmessage = function(event) {
  const data = JSON.parse(event.data);
  console.log('Update:', data);
};

// Send ping to keep connection alive
setInterval(() => {
  ws.send(JSON.stringify({type: 'ping'}));
}, 30000);
```

---

## Integration Patterns

### 1. AiKara Karaoke Processing Integration

The workflow system seamlessly integrates with the existing AiKara karaoke processing pipeline:

```python
# Task handler for karaoke processing
async def handle_karaoke_process(execution, task, context):
    from existing_aikara_system import process_karaoke
    
    youtube_url = task.parameters.get("youtube_url")
    quality = task.parameters.get("quality", "high")
    
    # Use existing AiKara functionality
    result = await process_karaoke(
        url=youtube_url,
        quality=quality,
        output_dir=context.get("output_dir", "/tmp")
    )
    
    return {
        "audio_file": result.audio_path,
        "karaoke_file": result.karaoke_path,
        "title": result.title,
        "duration": result.duration
    }

# Register the handler
workflow_engine.register_task_handler(
    TaskType.KARAOKE_PROCESS, 
    handle_karaoke_process
)
```

### 2. Vietnamese Lyrics API Integration

```python
# Vietnamese lyrics service integration
async def handle_vietnamese_lyrics(execution, task, context):
    import aiohttp
    
    song_title = task.parameters.get("song_title")
    artist = task.parameters.get("artist")
    dialect = task.parameters.get("dialect", "northern")
    
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://api.vietnamese-lyrics.com/search",
            json={
                "title": song_title,
                "artist": artist,
                "dialect": dialect
            }
        ) as response:
            if response.status == 200:
                data = await response.json()
                return {
                    "lyrics": data["lyrics"],
                    "synchronized": data.get("synchronized", False),
                    "confidence": data.get("confidence", 0.0)
                }
            else:
                raise Exception(f"Lyrics API error: {response.status}")

workflow_engine.register_task_handler(
    TaskType.VIETNAMESE_LYRICS,
    handle_vietnamese_lyrics
)
```

### 3. Tu Agent Integration

The system automatically integrates with Tu Agent for approval workflows:

```python
# Tu Agent approval integration
class TuAgentIntegration:
    def __init__(self, tu_agent):
        self.tu_agent = tu_agent
    
    async def request_approval(self, workflow, execution, context):
        if not workflow.requires_approval:
            return True
        
        approval_request = {
            "workflow_id": workflow.id,
            "workflow_name": workflow.name,
            "execution_id": execution.id,
            "description": workflow.description,
            "context": context,
            "estimated_duration": workflow.timeout,
            "resource_requirements": self._calculate_resources(workflow)
        }
        
        # Submit to Tu Agent
        approval_id = await self.tu_agent.request_approval(
            operation_type="workflow_execution",
            description=f"Execute workflow: {workflow.name}",
            details=approval_request,
            requesting_agent="workflow_engine"
        )
        
        # Wait for approval
        approval_response = await self.tu_agent.wait_for_approval(
            approval_id, timeout=300
        )
        
        return approval_response.decision == "approved"
```

### 4. External System Integration

```python
# Generic external system integration
class ExternalSystemConnector:
    def __init__(self, system_config):
        self.config = system_config
        self.session = aiohttp.ClientSession()
    
    async def call_external_api(self, endpoint, method="GET", data=None):
        url = f"{self.config['base_url']}/{endpoint.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {self.config['api_key']}",
            "Content-Type": "application/json"
        }
        
        async with self.session.request(
            method, url, json=data, headers=headers
        ) as response:
            if response.status >= 400:
                raise Exception(f"External API error: {response.status}")
            return await response.json()
    
    async def handle_webhook(self, webhook_data):
        # Process incoming webhook
        return await self.call_external_api(
            "/webhooks/process", 
            method="POST", 
            data=webhook_data
        )

# Register external system
external_connector = ExternalSystemConnector({
    "base_url": "https://external-system.com/api",
    "api_key": "your-api-key"
})

workflow_engine.register_external_system("external_api", external_connector)
```

---

## Monitoring & Operations

### Metrics Collection

The system automatically collects comprehensive metrics:

#### Workflow Metrics
- `workflow_executions_total` - Total workflow executions
- `workflow_execution_duration` - Execution duration histogram
- `workflow_success_rate` - Success rate by workflow
- `active_workflows` - Currently active workflows

#### Task Metrics
- `task_executions_total` - Total task executions
- `task_execution_duration` - Task duration histogram
- `task_retry_count` - Task retry statistics
- `task_error_rate` - Task error rates

#### System Metrics
- `api_requests_total` - API request counts
- `api_request_duration` - API response times
- `database_connections` - Active DB connections
- `memory_usage` - System memory usage
- `cpu_usage` - System CPU usage

#### Error Metrics
- `error_rate` - Error rate by component
- `circuit_breaker_trips` - Circuit breaker activations
- `recovery_success_rate` - Error recovery success rate

### Health Checks

Automated health checks monitor system components:

```python
# Custom health check
async def custom_health_check():
    try:
        # Check external dependency
        async with aiohttp.ClientSession() as session:
            async with session.get("https://external-service.com/health") as resp:
                return resp.status == 200
    except:
        return False

# Register health check
monitoring_system.add_health_check(HealthCheck(
    id="external_service",
    name="External Service Health",
    description="Check external service availability",
    check_function=custom_health_check,
    interval=60,
    timeout=10
))
```

### Alerting Rules

Configure intelligent alerting:

```python
# High error rate alert
high_error_alert = AlertRule(
    id="high_error_rate",
    name="High Error Rate",
    description="Error rate exceeds threshold",
    severity=AlertSeverity.WARNING,
    metric_name="error_rate",
    condition="> 5.0",
    threshold=5.0,
    operator=">",
    evaluation_interval=60,
    for_duration=300,
    notification_channels=["email", "slack"]
)

monitoring_system.create_alert_rule(high_error_alert)

# Workflow failure alert
workflow_failure_alert = AlertRule(
    id="workflow_failures",
    name="Multiple Workflow Failures",
    description="High number of workflow failures",
    severity=AlertSeverity.CRITICAL,
    metric_name="workflow_executions_total",
    condition="failure_rate > 10.0",
    threshold=10.0,
    label_filters={"status": "failed"},
    notification_channels=["email", "slack", "pagerduty"]
)

monitoring_system.create_alert_rule(workflow_failure_alert)
```

### Dashboard Configuration

Integration with Grafana/Prometheus:

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'aican-workflow'
    static_configs:
      - targets: ['localhost:8002']
    metrics_path: '/metrics'
    scrape_interval: 30s
```

Sample Grafana dashboard queries:
```promql
# Workflow execution rate
rate(aican_workflow_executions_total[5m])

# Average execution duration
histogram_quantile(0.95, aican_workflow_execution_duration_seconds_bucket)

# Error rate by component
rate(aican_error_rate[5m]) by (component, severity)

# Resource utilization
aican_resource_usage by (resource_type)
```

---

## Error Handling & Recovery

### Error Classification

The system automatically classifies errors into categories:

- **Network Errors**: Connection failures, timeouts
- **Resource Errors**: Memory, disk, CPU limitations
- **Validation Errors**: Input validation failures
- **Authentication Errors**: Permission denied, invalid credentials
- **Business Logic Errors**: Workflow-specific errors
- **System Errors**: Internal system failures

### Recovery Strategies

#### 1. Retry with Exponential Backoff

```python
retry_config = RetryConfig(
    max_attempts=5,
    base_delay=1.0,
    max_delay=60.0,
    exponential_base=2.0,
    jitter=True,
    retry_on_exceptions={"ConnectionError", "TimeoutError"},
    no_retry_on_exceptions={"AuthenticationError"}
)

error_handler.set_retry_config("external_api", retry_config)
```

#### 2. Circuit Breaker Pattern

```python
# Configure circuit breaker
circuit_breaker_config = {
    "failure_threshold": 5,
    "recovery_timeout": 60,
    "half_open_max_calls": 3
}

error_handler.add_circuit_breaker("karaoke_processing", circuit_breaker_config)
```

#### 3. Fallback Mechanisms

```python
# Define fallback strategy
async def karaoke_fallback(error_context):
    if error_context.category == ErrorCategory.EXTERNAL_SERVICE:
        # Use alternative service
        return await alternative_karaoke_service.process(
            error_context.context_data["youtube_url"]
        )
    return None

error_handler.register_recovery_handler(
    RecoveryStrategy.FALLBACK,
    karaoke_fallback
)
```

### Error Budgets

Define error budgets for SLA monitoring:

```python
# Define error budget (1% error rate over 24 hours)
error_handler.add_error_budget(
    name="karaoke_processing",
    period_hours=24,
    error_threshold=1.0
)

# Global error budget (0.5% error rate over 1 hour)
error_handler.add_error_budget(
    name="global",
    period_hours=1,
    error_threshold=0.5
)
```

### Incident Response

Automated incident creation and response:

```python
# Configure incident response
incident_config = {
    "auto_create_incidents": True,
    "incident_severity_mapping": {
        ErrorSeverity.CRITICAL: "P1",
        ErrorSeverity.HIGH: "P2",
        ErrorSeverity.MEDIUM: "P3"
    },
    "automated_actions": [
        "notify_oncall",
        "create_ticket",
        "scale_resources"
    ]
}
```

---

## Performance Optimization

### Execution Optimization

#### 1. Task Parallelization

```yaml
# Optimize task dependencies for parallel execution
tasks:
  - id: download_audio
    name: Download Audio
    type: karaoke_process
    # No dependencies - can start immediately
    
  - id: get_lyrics
    name: Get Lyrics
    type: vietnamese_lyrics
    # Can run in parallel with download_audio
    
  - id: process_audio
    name: Process Audio
    type: audio_separation
    dependencies: [download_audio]
    
  - id: sync_lyrics
    name: Sync Lyrics
    type: lyrics_sync
    dependencies: [process_audio, get_lyrics]
    # Waits for both parallel branches
```

#### 2. Resource Management

```python
# Configure resource pools
execution_engine_config = {
    "max_workers": 16,
    "cpu_cores": 8,
    "memory_gb": 16,
    "gpu_count": 1,
    "resource_pools": {
        "cpu_intensive": {
            "cpu_cores": 4,
            "memory_gb": 8
        },
        "gpu_processing": {
            "gpu_count": 1,
            "memory_gb": 4
        }
    }
}
```

#### 3. Caching Strategy

```python
# Enable caching for frequently accessed data
state_manager_config = {
    "cache_enabled": True,
    "cache_size": 1000,
    "cache_ttl": 300,  # 5 minutes
    "compression": True,
    "versioning": "hybrid"
}
```

### Database Optimization

#### 1. Indexing Strategy

```sql
-- Optimize common queries
CREATE INDEX idx_executions_workflow_status ON executions(workflow_id, status);
CREATE INDEX idx_executions_created_at ON executions(created_at);
CREATE INDEX idx_workflows_category_tags ON workflows(category, tags);
```

#### 2. Connection Pooling

```python
# Configure connection pool
state_manager_config = {
    "max_connections": 20,
    "connection_timeout": 30,
    "pool_recycle": 3600
}
```

### Monitoring Performance

```python
# Performance profiling
profile_id = monitoring_system.start_performance_profile(
    component="karaoke_processor",
    operation="audio_separation",
    workflow_id=workflow_id,
    execution_id=execution_id
)

# ... perform operation ...

profile = monitoring_system.end_performance_profile(profile_id)
print(f"Operation took {profile.duration:.2f} seconds")
```

---

## Security Considerations

### Authentication & Authorization

```python
# Configure authentication
api_config = {
    "authentication": {
        "type": "bearer_token",
        "secret_key": "your-secret-key",
        "token_expiry": 3600
    },
    "authorization": {
        "enabled": True,
        "roles": {
            "admin": ["create", "read", "update", "delete", "execute"],
            "operator": ["read", "execute", "pause", "resume"],
            "viewer": ["read"]
        }
    }
}
```

### Input Validation

```python
# Validate workflow definitions
def validate_workflow_definition(definition):
    required_fields = ["id", "name", "tasks"]
    for field in required_fields:
        if field not in definition:
            raise ValidationError(f"Missing required field: {field}")
    
    # Validate task dependencies
    task_ids = {task["id"] for task in definition["tasks"]}
    for task in definition["tasks"]:
        for dep in task.get("dependencies", []):
            dep_id = dep if isinstance(dep, str) else dep["task_id"]
            if dep_id not in task_ids:
                raise ValidationError(f"Invalid dependency: {dep_id}")
```

### Secure Configuration

```python
# Secure configuration management
import os
from cryptography.fernet import Fernet

class SecureConfig:
    def __init__(self):
        self.encryption_key = os.environ.get("ENCRYPTION_KEY")
        self.cipher = Fernet(self.encryption_key) if self.encryption_key else None
    
    def get_secret(self, key):
        encrypted_value = os.environ.get(key)
        if self.cipher and encrypted_value:
            return self.cipher.decrypt(encrypted_value.encode()).decode()
        return encrypted_value

# Usage
config = SecureConfig()
database_password = config.get_secret("DATABASE_PASSWORD")
api_key = config.get_secret("EXTERNAL_API_KEY")
```

### Network Security

```python
# HTTPS and security headers
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app.add_middleware(HTTPSRedirectMiddleware)
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=["localhost", "*.yourdomain.com"]
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)
```

---

## Troubleshooting

### Common Issues

#### 1. Workflow Execution Stuck

**Symptoms**: Workflow shows "running" status but no progress
**Causes**: 
- Dependency deadlock
- Resource exhaustion
- Task timeout

**Solutions**:
```bash
# Check execution details
curl "http://localhost:8002/executions/{execution_id}"

# Check task dependencies
curl "http://localhost:8002/executions/{execution_id}/tasks"

# Check system resources
curl "http://localhost:8002/health"

# Cancel stuck execution
curl -X POST "http://localhost:8002/executions/{execution_id}/cancel"
```

#### 2. High Error Rate

**Symptoms**: Multiple workflow failures, circuit breakers opening
**Diagnosis**:
```bash
# Check error metrics
curl "http://localhost:8002/metrics" | grep error_rate

# Check active alerts
curl "http://localhost:8002/alerts?status=active"

# Check circuit breaker status
curl "http://localhost:8002/health" | jq '.components.error_handler'
```

**Solutions**:
- Review and fix failing tasks
- Adjust circuit breaker thresholds
- Scale resources if needed
- Check external service availability

#### 3. Database Connection Issues

**Symptoms**: Database connection errors, slow queries
**Diagnosis**:
```python
# Check database health
async def diagnose_db():
    state_manager = await create_enhanced_state_manager()
    stats = state_manager.get_statistics()
    print(f"Active connections: {stats['connection_pool_size']}")
    print(f"Active transactions: {stats['active_transactions']}")
```

**Solutions**:
- Increase connection pool size
- Optimize slow queries
- Check database disk space
- Restart database service if needed

### Debug Mode

Enable debug mode for detailed logging:

```python
# Enable debug logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Enable detailed error context
error_handler_config = {
    "debug_mode": True,
    "capture_stack_traces": True,
    "log_error_context": True
}
```

### Performance Debugging

```python
# Profile slow operations
async def debug_slow_workflow():
    # Start profiling
    profile_id = monitoring_system.start_performance_profile(
        "workflow_engine", "execute_workflow"
    )
    
    # Execute workflow
    execution_id = await workflow_engine.start_workflow(workflow_id, context)
    
    # End profiling
    profile = monitoring_system.end_performance_profile(profile_id)
    
    print(f"Execution took {profile.duration:.2f}s")
    print(f"CPU usage: {profile.cpu_usage:.1f}%")
    print(f"Memory usage: {profile.memory_usage:.1f}MB")
```

---

## Best Practices

### Workflow Design

#### 1. Task Independence
- Design tasks to be as independent as possible
- Minimize shared state between tasks
- Use clear input/output contracts

#### 2. Error Handling
- Always define timeout values
- Set appropriate retry counts
- Use circuit breakers for external services
- Implement fallback strategies

#### 3. Resource Management
- Specify resource requirements for tasks
- Use resource affinity for similar tasks
- Monitor resource utilization

#### 4. Testing Strategy
```python
# Unit test for workflow
async def test_karaoke_workflow():
    # Create test workflow
    workflow = create_test_workflow("karaoke_basic")
    
    # Mock external dependencies
    with mock.patch('external_service.call') as mock_call:
        mock_call.return_value = {"status": "success"}
        
        # Execute workflow
        execution_id = await workflow_engine.start_workflow(
            workflow.id, 
            {"youtube_url": "https://test.com/video"}
        )
        
        # Verify results
        execution = workflow_engine.get_execution(execution_id)
        assert execution.status == WorkflowStatus.COMPLETED
```

### Production Deployment

#### 1. Environment Configuration
```bash
# Production environment variables
export AICAN_ENV=production
export DATABASE_URL=postgresql://user:pass@db:5432/aican
export REDIS_URL=redis://redis:6379/0
export SECRET_KEY=your-secret-key
export LOG_LEVEL=INFO
```

#### 2. Docker Deployment
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8002
CMD ["python", "aican_enhanced_api.py"]
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  aican-workflow:
    build: .
    ports:
      - "8002:8002"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/aican
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
  
  db:
    image: postgres:13
    environment:
      POSTGRES_DB: aican
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:6-alpine
  
volumes:
  postgres_data:
```

#### 3. Monitoring Setup
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'aican-workflow'
    static_configs:
      - targets: ['aican-workflow:8002']
```

#### 4. Load Balancing
```nginx
upstream aican_backend {
    server aican-workflow-1:8002;
    server aican-workflow-2:8002;
    server aican-workflow-3:8002;
}

server {
    listen 80;
    location / {
        proxy_pass http://aican_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Scaling Considerations

#### 1. Horizontal Scaling
- Use external database (PostgreSQL/MySQL)
- Implement distributed caching (Redis)
- Use message queue for task distribution
- Load balance API requests

#### 2. Vertical Scaling
- Increase worker thread counts
- Allocate more memory for caching
- Use faster storage for database
- Optimize database queries

#### 3. Auto-scaling
```python
# Auto-scaling based on queue depth
async def auto_scale_monitor():
    while True:
        queue_depth = monitoring_system.get_metric_value("queue_depth")
        if queue_depth > 100:
            # Scale up
            await scale_workers(scale_factor=1.5)
        elif queue_depth < 10:
            # Scale down
            await scale_workers(scale_factor=0.8)
        
        await asyncio.sleep(60)
```

---

## Conclusion

The AiCan Enhanced Workflow Management System provides a comprehensive, production-ready platform for orchestrating complex workflows with advanced error handling, monitoring, and recovery capabilities. 

Key benefits:
- **Scalability**: Handles high-volume workflow execution
- **Reliability**: Robust error handling and recovery
- **Observability**: Comprehensive monitoring and alerting
- **Flexibility**: Supports diverse workflow patterns
- **Integration**: Seamless integration with existing AiCan systems

For additional support or questions, please refer to the API documentation at `/docs` or contact the development team.

---

*This documentation is version 2.0.0 and covers the enhanced workflow management system as of January 2024.*