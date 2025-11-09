# AiCan 2.0 API Reference

## Core Orchestrator API

### `AiCanOrchestrator`

Main orchestration class for managing multi-agent workflows.

#### Constructor

```python
AiCanOrchestrator(llm_model=None, config=None)
```

**Parameters:**
- `llm_model` (optional): Custom LLM model instance
- `config` (optional): Configuration dictionary

#### Methods

##### `async run(initial_task: str, workflow_id: Optional[str] = None) -> Dict[str, Any]`

Execute a task using the multi-agent system.

**Parameters:**
- `initial_task`: Task description in natural language
- `workflow_id`: Optional unique identifier for the workflow

**Returns:**
```python
{
    "success": bool,
    "workflow_id": str,
    "iterations": int,
    "artifacts": Dict[str, Artifact],
    "confidence": float,
    "validation": Dict[str, float]
}
```

**Example:**
```python
from aican import AiCanOrchestrator

orchestrator = AiCanOrchestrator()
result = await orchestrator.run(
    "Build a REST API for user management with authentication"
)

print(f"Success: {result['success']}")
print(f"Confidence: {result['confidence']:.2f}")
```

## Agent API

### `BaseSpecializedAgent`

Abstract base class for all specialized agents.

#### Methods

##### `async execute(state: AiCanAgentState) -> Dict[str, Any]`

Execute the agent's specialized function.

**Parameters:**
- `state`: Current workflow state

**Returns:**
```python
{
    "success": bool,
    "artifact": Artifact,
    "confidence": float,
    "execution_time": float
}
```

### Specialized Agents

#### `ResearchAgent`

Handles research and information gathering tasks.

**Capabilities:**
- Web search and scraping
- Literature review and analysis
- Fact-checking and verification
- Trend analysis and insights

**Example:**
```python
from aican.agents import create_agent

research_agent = create_agent("research")
result = await research_agent.execute(state)
```

#### `CodeAgent`

Manages code generation, analysis, and optimization.

**Capabilities:**
- Code generation in 13+ languages
- Code analysis and review
- Refactoring and optimization
- Documentation generation

#### `DataAgent`

Specializes in data analysis and machine learning.

**Capabilities:**
- Data preprocessing and cleaning
- Statistical analysis and visualization
- Machine learning model development
- Predictive analytics

#### `TestingAgent`

Handles quality assurance and testing.

**Capabilities:**
- Unit test generation
- Integration testing
- Performance testing
- Security testing

#### `DeploymentAgent`

Manages deployment and infrastructure.

**Capabilities:**
- Containerization with Docker
- Kubernetes orchestration
- CI/CD pipeline setup
- Infrastructure as Code

#### `MonitoringAgent`

Provides observability and monitoring.

**Capabilities:**
- Metrics collection and analysis
- Log aggregation and analysis
- Alerting and notification
- Performance optimization

## State Management API

### `AiCanAgentState`

Core state object managing workflow execution.

#### Properties

```python
class AiCanAgentState(TypedDict):
    messages: List[Dict[str, Any]]
    tasks: List[Task]
    artifacts: Dict[str, Artifact]
    active_agents: List[str]
    current_phase: str
    workflow_id: str
    iteration: int
    overall_confidence: float
    # ... additional fields
```

#### Functions

##### `create_initial_state(workflow_id: str, initial_task: str) -> AiCanAgentState`

Create initial state for a new workflow.

##### `update_state_metrics(state: AiCanAgentState, **metrics) -> AiCanAgentState`

Update state with new metrics.

##### `transition_phase(state: AiCanAgentState, new_phase: str) -> AiCanAgentState`

Transition workflow to a new phase.

## Artifacts API

### `Artifact`

Represents output from agent execution.

```python
class Artifact(TypedDict):
    id: str
    type: ArtifactType
    content: Any
    metadata: Dict[str, Any]
    created_by: str
    created_at: datetime
    version: str
    validation_status: str
    confidence_score: float
```

### `ArtifactType`

Enumeration of artifact types:
- `CODE`: Source code and scripts
- `DATA`: Datasets and analysis results
- `DOCUMENTATION`: Text and documentation
- `REPORT`: Analysis reports and summaries
- `DIAGRAM`: Visual diagrams and charts
- `CONFIGURATION`: Infrastructure and config files

## Configuration API

### Environment Variables

```bash
# Core Configuration
OPENAI_API_KEY=your_openai_key
LANGSMITH_API_KEY=your_langsmith_key
LANGSMITH_PROJECT=aican-production

# Infrastructure
REDIS_URL=redis://localhost:6379
POSTGRES_URL=postgresql://user:pass@localhost:5432/aican

# Monitoring
PROMETHEUS_ENABLED=true
GRAFANA_ENABLED=true
LOG_LEVEL=INFO
```

### Configuration File

```python
# config.py
AICAN_CONFIG = {
    "orchestrator": {
        "max_iterations": 100,
        "timeout": 300,
        "retry_attempts": 3
    },
    "agents": {
        "research": {"timeout": 60},
        "code": {"timeout": 120},
        "data": {"timeout": 180},
        "testing": {"timeout": 90},
        "deployment": {"timeout": 240},
        "monitoring": {"timeout": 30}
    },
    "monitoring": {
        "metrics_interval": 30,
        "health_check_interval": 10,
        "alert_thresholds": {
            "error_rate": 0.05,
            "latency_p95": 500,
            "success_rate": 0.90
        }
    }
}
```

## Error Handling

### Exception Types

#### `AiCanException`
Base exception for all AiCan errors.

#### `OrchestrationError`
Raised when orchestration fails.

#### `AgentExecutionError`
Raised when agent execution fails.

#### `StateValidationError`
Raised when state validation fails.

### Error Response Format

```python
{
    "error": {
        "type": "AgentExecutionError",
        "message": "Research agent failed to complete task",
        "code": "AGENT_EXECUTION_FAILED",
        "details": {
            "agent": "research",
            "task_id": "task_123",
            "retry_count": 3
        },
        "timestamp": "2024-08-02T10:30:00Z"
    }
}
```

## Rate Limits

### API Limits
- **Requests per minute**: 1000
- **Concurrent workflows**: 100
- **Maximum task duration**: 30 minutes

### Resource Limits
- **Memory per agent**: 2GB
- **CPU per agent**: 2 cores
- **Storage per workflow**: 1GB

## Authentication

### API Key Authentication

```python
from aican import AiCanOrchestrator

orchestrator = AiCanOrchestrator(
    config={"api_key": "your_api_key"}
)
```

### Token-based Authentication

```python
import os
from aican import AiCanOrchestrator

# Set environment variable
os.environ["AICAN_API_TOKEN"] = "your_token"

orchestrator = AiCanOrchestrator()
```

## Examples

### Basic Usage

```python
import asyncio
from aican import AiCanOrchestrator

async def main():
    orchestrator = AiCanOrchestrator()
    
    result = await orchestrator.run(
        "Create a Python web scraper for e-commerce data"
    )
    
    if result["success"]:
        print(f"Task completed with {result['confidence']:.1%} confidence")
        for artifact_id, artifact in result["artifacts"].items():
            print(f"- {artifact_id}: {artifact['type']}")
    else:
        print(f"Task failed: {result.get('error', 'Unknown error')}")

asyncio.run(main())
```

### Advanced Usage

```python
from aican import AiCanOrchestrator
from aican.state import create_initial_state

async def advanced_workflow():
    orchestrator = AiCanOrchestrator(
        config={
            "max_iterations": 50,
            "timeout": 600,
            "agents": {
                "research": {"temperature": 0.7},
                "code": {"temperature": 0.3}
            }
        }
    )
    
    # Create custom initial state
    state = create_initial_state("custom_workflow", "Complex task")
    
    # Execute with monitoring
    result = await orchestrator.run(
        "Build a complete MLOps pipeline with monitoring",
        workflow_id="mlops_pipeline_001"
    )
    
    return result
```

---

*For more examples and detailed documentation, visit the [AiCan 2.0 Wiki](https://github.com/teano-uTTu-9788/AiCan_2.0/wiki).*
