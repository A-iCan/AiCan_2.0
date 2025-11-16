# Development Guide

## Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/your-org/AiCan_2.0.git
cd AiCan_2.0
```

### 2. Environment Setup

#### Create Virtual Environment
```bash
python3.10 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

#### Install Dependencies
```bash
pip install -e .
```

### 3. Configuration

#### Copy Environment Template
```bash
cp .env.example .env
```

#### Edit `.env` File
Update the following required variables:
- `ANTHROPIC_API_KEY` - Your Anthropic API key
- `OPENAI_API_KEY` - Your OpenAI API key (if using OpenAI agents)
- `GCP_PROJECT_ID` - Your Google Cloud project ID

See `.env.example` for all available configuration options.

### 4. Local Database Setup

**Important**: Database files (*.db) are not tracked in git. You need to initialize them locally.

#### Initialize Databases
```bash
# The databases will be created automatically on first run
# Alternatively, run the initialization script:
python -c "from aican.state.models import init_database; init_database()"
```

#### Database Locations
- `aican_state.db` - Main application state
- `episodic_memory.db` - Agent memory system
- `tasks.db` - Task queue
- `data/production/approvals.db` - Approval workflow state
- `data/workflows/*.db` - Workflow execution state
- `logs/analytics/metrics.db` - Metrics storage

**Note**: These files are gitignored. Each developer maintains their own local databases.

### 5. Run Tests

#### All Tests
```bash
make test
# Or:
pytest tests/
```

#### Specific Test Suite
```bash
pytest tests/unit/
pytest tests/integration/
pytest tests/performance/
```

#### With Coverage
```bash
pytest --cov=aican --cov-report=html
open htmlcov/index.html  # View coverage report
```

#### Smoke Tests (Quick Validation)
```bash
pytest -m smoke
```

### 6. Start Development Server

#### FastAPI Application
```bash
# Development mode with auto-reload
uvicorn aican.api:app --reload --port 8000

# Or using make:
make run
```

#### Access API Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI JSON: http://localhost:8000/openapi.json

### 7. Code Quality

#### Linting
```bash
make lint
# Or:
ruff check aican/
```

#### Type Checking
```bash
make typecheck
# Or:
mypy aican/
```

#### Security Scanning
```bash
bandit -r aican/
pip-audit
```

#### Pre-commit Hooks
```bash
pre-commit install
pre-commit run --all-files
```

## Architecture Overview

### Orchestrator Patterns

AiCan 2.0 uses **3 canonical orchestrators**:

1. **`core.py`** - Base abstractions and interfaces
   - Use when: Building custom orchestration logic
   - Pattern: Abstract base classes, dependency injection

2. **`supervisor_agent.py`** - Hierarchical coordination (AWS Bedrock pattern)
   - Use when: Need supervisor-worker pattern
   - Pattern: Supervisor breaks down tasks, delegates to specialists, consolidates results

3. **`event_driven_engine.py`** - Event-based workflows (Google Cloud EDA pattern)
   - Use when: Async, loosely-coupled workflows
   - Pattern: Pub/Sub, event-driven architecture

**Deprecated orchestrators** are archived in `archive/deprecated_orchestrators_20251115/` with migration guides.

### Agent System

**20+ specialized agents** via registry pattern:
```python
from aican.agents.registry import create_agent

agent = create_agent("code", llm_model="gpt-4")
response = await agent.execute(messages, context)
```

See `aican/agents/registry.py` for available agents:
- `code`, `research`, `data`, `testing`, `deployment`, `monitoring`
- `email`, `notion`, `vscode_remote`, `gemmie`
- And more...

### Workflow Execution

```python
from aican.execution.workflow_executor import WorkflowExecutor

executor = WorkflowExecutor(repository, registry, approval_mgr)
result = await executor.execute_workflow("workflow-id", "execution-id", context)
```

## Common Development Tasks

### Adding a New Agent

1. Create agent file: `aican/agents/my_agent.py`
2. Extend `BaseAgent`:
```python
from aican.agents.base import BaseAgent, AgentContext, AgentResponse

class MyAgent(BaseAgent):
    async def execute(self, messages, context: AgentContext) -> AgentResponse:
        # Your logic here
        return AgentResponse(...)
```
3. Register in `aican/agents/registry.py`:
```python
AGENT_REGISTRY["my_agent"] = "aican.agents.my_agent.MyAgent"
```
4. Add tests: `tests/unit/test_my_agent.py`

### Adding a New Workflow

1. Define workflow YAML: `config/workflows/my_workflow.yaml`
2. Create workflow handler: `aican/workflows/my_workflow_handler.py`
3. Register handler in task registry
4. Add integration test: `tests/integration/test_my_workflow.py`

### Database Migrations (Future)

When we migrate to PostgreSQL (Phase 2):
```bash
# Create migration
alembic revision --autogenerate -m "Description"

# Apply migration
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Troubleshooting

### Import Errors
```
ModuleNotFoundError: No module named 'aican'
```
**Solution**: Install in editable mode: `pip install -e .`

### Database Locked
```
sqlite3.OperationalError: database is locked
```
**Solution**: SQLite doesn't handle concurrency well. For high concurrency:
1. Reduce concurrent workflows
2. Or migrate to PostgreSQL (see Phase 2 in `docs/STRATEGIC_ANALYSIS_2025.md`)

### CORS Errors in Browser
```
Access to fetch at 'http://localhost:8000' from origin 'http://localhost:3000' has been blocked by CORS policy
```
**Solution**: Update `ALLOWED_ORIGINS` in `.env`:
```
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173
```

### Missing API Keys
```
Error: ANTHROPIC_API_KEY not set
```
**Solution**: Update `.env` with your API keys

## Performance Testing

### Load Testing
```bash
# Install locust
pip install locust

# Run baseline load test
locust -f tests/performance/baseline_load_test.py \
  --headless \
  -u 50 \
  -r 10 \
  --run-time 5m \
  --html=reports/load_test_$(date +%Y%m%d).html
```

### Profiling
```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Your code here

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)
```

## Resources

- **Architecture**: `docs/STRATEGIC_ANALYSIS_2025.md`
- **API Documentation**: `docs/API.md`
- **Deployment**: `docs/DEPLOYMENT.md`
- **Migration Guide**: `docs/ARCHITECTURE_MIGRATION.md`
- **ADRs**: `docs/adr/`

## Getting Help

- GitHub Issues: https://github.com/your-org/AiCan_2.0/issues
- Slack: #aican-dev
- Documentation: https://docs.aican.dev
