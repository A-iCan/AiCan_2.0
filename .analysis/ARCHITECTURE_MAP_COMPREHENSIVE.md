# AiCan 2.0 Agent Architecture - Comprehensive Map
**Date**: 2025-11-15  
**Scope**: Very Thorough Investigation of Current System  
**Focus**: Agent Implementations, Message Bus, Runtime, Tools, State Management, LLM Clients, Monitoring

---

## EXECUTIVE SUMMARY

AiCan 2.0 is a sophisticated multi-agent system with 40+ specialized agents, JSONL-based event coordination, and support for multiple LLM providers (Claude, OpenAI, Gemini, Vertex AI). The system uses an orchestrator-worker pattern, supervisor oversight via Tu Agent, and comprehensive observability via Prometheus/OpenTelemetry.

**Core Metrics:**
- Agent Implementations: 40+ classes across 66 Python files
- Total Agent Code: ~36,285 lines
- Core Modules: 30+ packages
- Message Bus Storage: 2.3MB JSONL messages
- Bus Message Versions: v2 (legacy), v3 (current - CloudEvents-inspired)

---

## 1. EXISTING AGENT IMPLEMENTATIONS

### 1.1 Primary Agent Classes (40+ Total)

#### LLM Integration Agents
| Agent | File | Purpose | LLM Used |
|-------|------|---------|----------|
| ClaudeAgent | `/aican/agents/claude_agent.py` | Direct Claude API wrapper | Anthropic Claude |
| ClaudeSDKAgent | `/aican/agents/claude_sdk_agent.py` | SDK-based Claude integration | Anthropic Claude SDK |
| OpenAIIntegrationAgent | `/aican/agents/openai_integration_agent.py` | OpenAI models (GPT-4, etc.) | OpenAI AsyncOpenAI |
| GeminiCLIAgent | `/aican/agents/gemini_cli_agent.py` | Google Gemini/Vertex AI | Google genai |
| ProductAgentH59 | `/aican/agents/product_agent_h59.py` | Revenue offer generation | Claude/Gemini (routing) |

#### Domain-Specific Agents
| Agent | File | Responsibilities |
|-------|------|------------------|
| GmailProductAgent | `/aican/agents/gmail_product_agent.py` | Email processing, classification, style learning |
| DeploymentAgent | `/aican/agents/deployment_agent.py` | Vercel/n8n/Docker/Kubernetes deployments |
| N8nAutomationAgent | `/aican/agents/n8n_automation_agent.py` | n8n workflow orchestration |
| NotionIntegrationAgent | `/aican/agents/notion_integration_agent.py` | Notion database/page operations |
| PodcastProductionAgent | `/aican/agents/podcast_production_agent.py` | Audio/podcast generation |
| EmailAgent | `/aican/agents/email_agent.py` | Email handling & filtering |
| TuNotionAgent | `/aican/agents/tu_notion_agent.py` | Team User ↔ Notion sync |
| DeploymentMonitorAgent | `/aican/agents/deployment_monitor_agent.py` | Deployment health monitoring |

#### Framework & Orchestration Agents
| Agent | File | Purpose |
|-------|------|---------|
| BaseAgent | `/aican/agents/base.py` | Abstract base class for all agents (Production-grade) |
| EnhancedBaseAgent | `/aican/agents/enhanced_base_agent.py` | Extended base with additional capabilities |
| SupervisorOrchestrator | `/aican/agents/supervisor_orchestrator.py` | Task decomposition & worker coordination |
| ClaudeOrchestrator | `/aican/agents/claude_sdk_agent.py` | Claude-specific orchestration |
| AgenticSystem | `/aican/agents/agentic_system.py` | Complete autonomous agent system |
| AIOSWorkflowAgent | `/aican/agents/aios_workflow_agent.py` | Advanced workflow orchestration |
| DynamicAgentSystem | `/aican/agents/dynamic_agent_system.py` | Runtime agent composition |
| ExecutionAgent | `/aican/agents/execution_agent.py` | Task execution & result processing |

#### Specialized Agents
| Agent | File | Purpose |
|-------|------|---------|
| TAAStatisticalAgent | `/aican/agents/taa_statistical_agent.py` | Statistical analysis & validation |
| BSXAgent | `/aican/agents/bsx_agent.py` | Hypothesis testing & metrics |
| CodeReviewAgentH58 | `/aican/agents/code_review_agent_h58.py` | Code quality review (H58 experiment) |
| AutonomousCodeImprover | `/aican/agents/autonomous_code_improver.py` | Self-improving code enhancement |
| ProductionCodeAgent | `/aican/agents/production_code_agent.py` | Production-grade code generation |
| ConslidatedCodeAgent | `/aican/agents/consolidated_code_agent.py` | Code consolidation & refactoring |
| ProductionHardeningAgent | `/aican/agents/production_hardening_agent.py` | Security & robustness hardening |
| EfficiencyOptimizerAgent | `/aican/agents/efficiency_optimizer_agent.py` | Performance optimization |
| IntelligentLoadBalancerAgent | `/aican/agents/intelligent_load_balancer_agent.py` | Workload distribution |
| BehalfNegotiationAgent | `/aican/agents/behalf_negotiation_agent.py` | On-behalf operations |

#### Tu Agent (Team User - Supervisory)
| Component | File | Role |
|-----------|------|------|
| TuAgentSupervisor | `/aican/agents/tu_agent_supervisor.py` | Primary approval authority |
| TuAgentInterface | `/aican/agents/tu_agent_interface.py` | Human interface layer |
| MasterOrchestratorTu | `/aican/agents/master_orchestrator_tu.py` | Tu-controlled orchestration |

#### Memory & State
| Component | File | Purpose |
|-----------|------|---------|
| AgentMemoryBank | `/aican/agents/agent_memory_bank.py` | Persistent memory layer |
| StateManager | `/aican/persistence/state_manager.py` | Redis-backed + SQLite persistence |

#### Supporting Infrastructure
| Component | File | Purpose |
|-----------|------|---------|
| AutonomousTriggers | `/aican/agents/autonomous_triggers.py` | Event-driven execution triggers |
| CommandCenter | `/aican/agents/command_center.py` | Metrics & observability collection |
| AutoPRSystem | `/aican/agents/auto_pr_system.py` | Autonomous PR creation & validation |

**Total Unique Agent Classes: 40+**  
**Base Class Pattern: All extend `BaseAgent` with OpenTelemetry tracing & Trust Layer integration**

---

## 2. MESSAGE BUS IMPLEMENTATION

### 2.1 Architecture Overview

**Location**: `/home/user/AiCan_2.0/DevAge/bus/`

**File Structure**:
```
DevAge/bus/
├── message_bus.jsonl              # Main coordination bus (2.3MB, 1000+ messages)
├── monitoring_bus.jsonl           # Monitoring-specific messages
├── telemetry_bus.jsonl            # Telemetry stream
├── cus_metrics.jsonl              # Metrics from revenue optimizer
├── outbox/
│   ├── bus_outbox.jsonl           # Outbox pattern for durability
│   ├── gg_outbox.jsonl            # Google agent outbox
│   └── sop_v17_3_1_envelopes.jsonl
├── inbox/
│   └── gg_inbox.jsonl             # Inbox for message consumption
├── tools/
│   └── bus_post.py                # Tool for posting messages
└── scripts/
    ├── cg_coordination_loop.py     # ChatGPT coordination
    ├── validate_bus_v22.py         # Bus validation
    ├── outbox_to_inbox.py          # Message routing
    └── [verification tools]
```

### 2.2 Message Schema Evolution

#### Schema v2 (Legacy - Still in Use)
```python
{
  "from": "CC",              # Agent identifier
  "to": ["CU", "GH"],        # Recipients (can be "ALL")
  "type": "STATUS|COORDINATION|DIRECTIVE",
  "priority": "P0|P1|P2|P3",
  "sop": "v22.2.3",          # SOP version
  "correlation_id": "...",   # Task tracking
  "stream": "coordination",  # Message category
  "ts": "2025-10-29T...",    # ISO 8601 timestamp
  "payload": {...}           # Dynamic content
}
```

#### Schema v3 (Current - CloudEvents Inspired)
**File**: `/aican/orchestrator/bus_schema_v3.py`

```python
@dataclass
class BusMessageV3:
    # Required fields
    schema: str = "v3"
    type: MessageType = MessageType.STATUS  # STATUS|COORDINATION|ASSESSMENT|TELEMETRY|ACK|DIRECTIVE
    priority: Priority = Priority.P2         # P0 (critical) through P3 (low)
    correlation_id: str                      # Task tracking ID (auto-generated)
    idempotency_key: str                     # Unique op ID (for duplicate detection)
    actor: Actor = Actor.CC                  # Sender: CC|CU|CG|GH|CD|GG|TU|SYSTEM
    target: List[str] = ["ALL"]              # Recipients (or specific agents)
    timestamp: str                           # ISO 8601 Z timezone
    
    # Optional fields
    event: Optional[str]                     # Namespace:action format
    pointers: Dict[str, str]                 # URLs (no embedded payloads)
    metadata: Dict[str, Any]                 # sop_version, session_id, etc.
    notes: Optional[str]                     # Human-readable description
```

### 2.3 Bus Client Implementation

**File**: `/aican/orchestrator/bus_client.py`

**Key Classes**:
- `BusClient`: Legacy v2 message posting/listening
- `BusClientV3`: Modern v3 CloudEvents-inspired client

**Features**:
- JSONL file-based durability (append-only)
- Idempotency tracking via `IdempotencyStore`
- Message correlation & tracking
- Outbox pattern for reliability
- Structured logging with structlog

**Key Methods**:
```python
async def post_message(
    from_agent: str,
    to: str,
    priority: str,
    msg_type: str,
    correlation_id: str,
    stream: str = "coordination",
    payload: Optional[Dict] = None,
    idempotency_key: Optional[str] = None
) -> Dict[str, Any]:
    # Posts message to bus, handles deduplication
    
async def listen(correlation_id: str) -> AsyncIterator[Dict]:
    # Subscribes to messages matching correlation_id
```

### 2.4 Current Bus Usage Pattern

**Actor Identifiers**:
- `CC` = Claude Code (this runtime)
- `CU` = Cursor (IDE agent)
- `CG` = ChatGPT (collaboration)
- `GH` = GitHub Copilot
- `CD` = Claude Desktop
- `GG` = Google Gemini
- `TU` = Team User (Human)
- `SYSTEM` = System-generated events

**Message Types**:
1. `STATUS`: Health/state updates
2. `COORDINATION`: Agent-to-agent directives
3. `ASSESSMENT`: Evaluation/review results
4. `TELEMETRY`: Metrics/performance data
5. `ACK`: Acknowledgments
6. `DIRECTIVE`: Action directives

**Sample Bus Messages** (from message_bus.jsonl):
```json
{
  "correlation_id": "cc2-build-fix-execute-20251029",
  "from": "CC2",
  "to": ["CU", "GH", "CC", "GG"],
  "type": "COORDINATION",
  "action": "build_fix_in_progress",
  "status": "EXECUTING_NOW",
  "ts": "2025-10-29T08:10:00Z",
  "body": {
    "phase": "KASD_EXECUTION",
    "current_action": "Fix build blocker",
    "root_cause": "./index.tsx breaking build",
    "fix_strategy": "Remove Vite artifacts from tsconfig"
  }
}
```

---

## 3. RUNTIME & ORCHESTRATION

### 3.1 Orchestration Architecture

**Primary Orchestrator**: `/aican/orchestrator/core.py`

```python
class AiCanOrchestrator(BaseOrchestrator):
    """Main orchestrator with Tu Agent approval chain"""
    
    def __init__(self):
        # Error handling system (circuit breakers, degradation)
        self._error_handler = setup_error_handling()
        
        # Tu Agent Supervisor (approval authority)
        self.tu_agent = TuAgentSupervisor()
        
        # Strategy patterns (5 execution strategies)
        self.strategies = {
            "sequential": SequentialStrategy(),
            "parallel": ParallelStrategy(),
            "conditional": ConditionalStrategy(),
            "pipeline": PipelineStrategy(),
            "adaptive": AdaptiveStrategy()
        }
        
        # Execution infrastructure
        self.workflow_executor = WorkflowExecutor()
        self.task_manager = TaskManager()
        self.agents = {}  # Agent registry
```

**Execution Strategies Implemented**:

1. **Sequential** (default):
   - Steps execute one after another
   - Fast failure on any step error
   - Dependency checking
   
2. **Parallel**:
   - Independent steps run concurrently (max 5 workers)
   - Semaphore-based concurrency control
   - Dependency-aware grouping
   
3. **Conditional**:
   - Steps execute based on conditions
   - Condition types: step_completed, result_contains
   - Dynamic path selection
   
4. **Pipeline**:
   - Data flows from step to step
   - Each step input = previous step output
   - Streaming-like execution
   
5. **Adaptive**:
   - Analyzes workflow characteristics
   - Auto-selects best strategy
   - Based on: dependencies, step count, estimated time

### 3.2 Execution Flow

```
User Request
    ↓
AiCanOrchestrator.execute()
    ├── Tu Agent Approval Check (blocks until approved)
    │   ├── Operation type → Priority mapping
    │   ├── Approval request posted to bus
    │   └── Wait for Tu Agent response
    │
    ├── Strategy Selection
    │   └── Delegate to: Sequential/Parallel/Conditional/Pipeline/Adaptive
    │
    ├── Task Manager
    │   ├── Create task record
    │   ├── Track execution state
    │   └── Update status as it progresses
    │
    ├── Workflow Executor
    │   ├── execute_step() for each step
    │   ├── Timeout handling (per-step configurable)
    │   ├── Retry logic (configurable)
    │   └── Dependency resolution
    │
    ├── Error Handler (Circuit Breaker Pattern)
    │   ├── Catch exceptions
    │   ├── Auto-recovery on WARNINGS/ERRORS
    │   ├── Escalate on CRITICAL/FATAL
    │   └── Graceful degradation
    │
    └── Return Results
        ├── Execution time metrics
        ├── Step results
        └── Performance metrics (avg latency per strategy)
```

### 3.3 Orchestration Components

| Component | File | Purpose |
|-----------|------|---------|
| BaseOrchestrator | core.py | Abstract base class |
| AiCanOrchestrator | core.py | Main orchestrator |
| WorkflowExecutor | core.py | Step & workflow execution |
| TaskManager | core.py | Task lifecycle management |
| TaskRegistry | execution/task_registry.py | Task type registry |
| TaskHandlers | execution/task_handlers.py | Task-specific handlers |
| ExecutionContext | execution/real_execution_engine.py | Execution context object |
| ToolExecutor | execution/real_execution_engine.py | Safe tool execution |

### 3.4 Agent Supervisor Pattern

**Tu Agent Supervisor** (`/aican/agents/tu_agent_supervisor.py`):
- **Role**: Human-in-the-loop approval authority
- **Approval Levels**: CRITICAL, HIGH, NORMAL, LOW
- **Operation Types**: WORKFLOW_EXECUTION, DEPLOYMENT_OPERATION, INFRASTRUCTURE_CHANGE
- **Decision Flow**:
  1. Request approval from Tu Agent
  2. Tu Agent evaluates against SOP rules
  3. Return ApprovalDecision (approved/denied/pending)
  4. Proceed only if approved

---

## 4. TOOL IMPLEMENTATIONS

### 4.1 Tool Registry & Discovery

**Location**: `/aican/tools/`

**Core Classes**:

```python
class ToolRegistry:
    """Centralized registry for managing tools"""
    
    def discover_tools(self, path: str) -> Dict[str, ToolMetadata]:
        """Auto-discover tools via reflection"""
        
    def register_tool(self, tool: BaseTool) -> str:
        """Register tool with metadata"""
        
    def get_available_tools(self) -> List[ToolMetadata]:
        """List all discoverable tools"""
        
    def get_tool(self, tool_id: str) -> Optional[BaseTool]:
        """Retrieve tool by ID"""
```

**Tool Categories** (from `tool_registry.py`):
- DATA_PROCESSING
- CODE_GENERATION
- ANALYSIS
- COMMUNICATION
- FILE_MANAGEMENT
- DATABASE
- API_INTEGRATION
- MONITORING
- SECURITY
- MACHINE_LEARNING
- VISUALIZATION
- TESTING
- DEPLOYMENT
- DOCUMENTATION
- CUSTOM

### 4.2 Tool Execution Framework

**File**: `/aican/tools/tool_executor.py`

```python
class ToolExecutor:
    """Execute tools with safety constraints"""
    
    async def execute_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        context: AgentContext
    ) -> ToolResult:
        """Execute tool with timeout, retry, and safety checks"""
```

**Execution Safety Features**:
- Sandboxed environment (SandboxedExecutor)
- Trust Layer validation
- Constitutional AI constraints
- Tool allowlist (safe/restricted/forbidden)
- Resource limits (CPU, memory, timeout)

### 4.3 Available Tool Set

**Shell Integration** (`shell_integration.py`):
- Execute shell commands safely
- Script execution with timeout
- Output capture & streaming

**Workflow Integration** (`workflow_integration.py`):
- Trigger external workflows
- Wait for completion
- Pass data between workflows

**Development Tools** (`development_tools.py`):
- Git operations
- Code analysis
- Test running

**Enhanced Discovery** (`enhanced_tool_discovery.py`):
- Dynamic tool discovery
- Capability matching
- Resource requirement analysis

**Complete Tool Set** (`complete_tool_set.py`):
- 50+ pre-registered tools
- Ready for agent use
- Capability declarations

### 4.4 Tool Metadata Example

```python
@dataclass
class ToolMetadata:
    tool_id: str                           # Unique ID
    name: str = "file_reader"
    version: str = "1.0.0"
    description: str = "Read file contents"
    category: ToolCategory = ANALYSIS
    author: str = "system"
    tags: List[str] = ["file", "io", "read"]
    dependencies: List[str] = []           # Other tools required
    capabilities: List[ToolCapability] = [
        ToolCapability(
            name="read_file",
            description="Read file from filesystem",
            input_schema={"path": "string"},
            output_schema={"content": "string"}
        )
    ]
    execution_mode: ToolExecutionMode = SYNCHRONOUS
    max_concurrent_executions: int = 10
    timeout_seconds: int = 300
    tu_agent_approval_required: bool = False  # Tu Agent override
    resource_requirements: List[ResourceRequirement] = [IO_INTENSIVE]
```

---

## 5. STATE MANAGEMENT

### 5.1 Persistence Architecture

**Location**: `/aican/persistence/state_manager.py`

**Supported Storage Levels**:

```python
class PersistenceLevel(Enum):
    MEMORY_ONLY = "memory_only"               # In-process only
    REDIS_CACHE = "redis_cache"               # Redis caching layer
    DATABASE_PERSISTENT = "database_persistent"  # SQLite/PostgreSQL
    EVENT_SOURCED = "event_sourced"           # Event log with replay
```

**State Types**:
- AGENT_STATE: Agent execution context
- WORKFLOW_STATE: Workflow progress
- EXECUTION_STATE: Current execution state
- CONFIGURATION: System configuration
- METRICS: Performance metrics
- EVENTS: Event log

### 5.2 State Snapshot Structure

```python
@dataclass
class StateSnapshot:
    state_id: str                      # Unique snapshot ID
    state_type: StateType              # One of the types above
    entity_id: str                     # Which agent/workflow
    data: Dict[str, Any]               # Actual state data
    timestamp: datetime                # When captured
    version: int = 1                   # Version counter
    checksum: str = ""                 # SHA256 integrity check
    metadata: Dict[str, Any] = {}      # Additional context
```

### 5.3 Implementation

**Features**:
- SQLite for persistent storage
- In-memory cache for fast access
- Checksum verification for integrity
- Versioning for state evolution
- Metadata for audit trails

**Key Methods**:
```python
async def save_state(
    entity_id: str,
    state_type: StateType,
    state_data: Dict[str, Any]
) -> StateSnapshot:
    """Save state with integrity verification"""
    
async def get_state(entity_id: str) -> Optional[StateSnapshot]:
    """Retrieve latest state for entity"""
    
async def list_state_history(
    entity_id: str,
    limit: int = 10
) -> List[StateSnapshot]:
    """Get state evolution history"""
```

### 5.4 Memory Optimization

**File**: `/aican/core/memory_optimizer.py`

- Tracks memory usage per agent
- Garbage collection hints
- Cache eviction policies
- Memory profiling

---

## 6. LLM CLIENT IMPLEMENTATIONS

### 6.1 Claude (Anthropic)

**Files**: 
- `/aican/agents/claude_agent.py` - Simple wrapper
- `/aican/agents/claude_sdk_agent.py` - Full SDK integration
- `/aican/mcp_client.py` - Model Context Protocol

**Implementation**:
```python
from anthropic import Anthropic

class ClaudeAgent(BaseAgent):
    def __init__(
        self,
        model: str = "claude-3-opus-20240229",
        api_key: str | None = None
    ):
        self.client = Anthropic(api_key=api_key)
        
    async def execute(
        self,
        messages: List[Message],
        context: AgentContext
    ) -> AgentResponse:
        """Call Claude with tool use & streaming"""
```

**Models Supported**:
- claude-3-opus-20240229 (most capable)
- claude-3-sonnet-20240229 (balanced)
- claude-3-haiku-20240307 (fast)

**Features**:
- OpenTelemetry tracing
- Token usage tracking (input/output)
- Tool use / function calling
- Vision (image) support
- Prompt caching (via SDK agent)

### 6.2 OpenAI

**File**: `/aican/agents/openai_integration_agent.py`

**Implementation**:
```python
from openai import AsyncOpenAI

class OpenAIIntegrationAgent:
    def __init__(
        self,
        model: str = "gpt-4o-mini",
        temperature: float = 0.7,
        max_tokens: int = 4000
    ):
        self.client = AsyncOpenAI(api_key=api_key)
```

**Models Supported**:
- gpt-4o (fast) - "gpt-4o-mini"
- gpt-4o-turbo - "gpt-4-turbo"
- gpt-4-turbo (legacy)
- gpt-3.5-turbo (legacy)

**Features**:
- Async API
- Rate limiting (0.1s between requests)
- Retry logic (3 attempts)
- Model-specific temperature settings
- Token cost tracking

### 6.3 Google Gemini / Vertex AI

**File**: `/aican/agents/gemini_cli_agent.py`

**Implementation**:
```python
import google.generativeai as genai

class GeminiCLIAgent:
    def __init__(self, model: str = "gemini-1.5-pro"):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model)
```

**Models**:
- gemini-1.5-pro (most capable)
- gemini-1.5-flash (fast)
- gemini-1.0-pro

**Features**:
- Vision API for image analysis
- Function calling (tool use)
- Streaming responses
- Safety filters configurable

### 6.4 LLM Client Wrapper

**File**: `/aican/integrations/read_client.py`

**Type-Safe SDK Pattern**:
```python
class StoryRequest(BaseModel):
    prompt: str = Field(..., min_length=10, max_length=500)
    pages: int = Field(8, ge=4, le=16)
    style: StoryStyle
    generate_images: bool = True
    generate_audio: bool = True

class ReadClient:
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def generate_story(self, request: StoryRequest) -> StoryManifest:
        """Generate story with Gemini + Imagen + TTS"""
```

### 6.5 Model Selection Strategy

**Intelligent Routing** (ProductAgentH59):
- For cost-sensitive: Use claude-3-haiku or gpt-4o-mini
- For quality: Use claude-3-opus or gpt-4o
- For specific domains: Use specialized models (e.g., Gemini for images)
- For real-time: Use fastest model (haiku/mini)

---

## 7. MONITORING & OBSERVABILITY

### 7.1 Golden Signals Implementation

**File**: `/aican/monitoring/golden_signals.py`

**Based on Google SRE Best Practices**:

**1. LATENCY** (Task Duration)
```python
task_latency = Histogram(
    'aican_task_duration_seconds',
    'Task processing latency',
    ['agent_type', 'task_type', 'status'],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]
)
# Target: p95 < 300ms, p99 < 1000ms
```

**2. TRAFFIC** (Throughput)
```python
task_counter = Counter(
    'aican_tasks_total',
    'Total tasks processed',
    ['agent_type', 'task_type', 'status']
)
```

**3. ERRORS** (Error Rate)
```python
error_counter = Counter(
    'aican_errors_total',
    'Total errors by type',
    ['agent_type', 'error_type', 'severity']
)
# Target: < 2% for non-critical, < 0.1% for critical
```

**4. SATURATION** (Resource Utilization)
```python
queue_depth = Gauge(...)                    # Queue backlog
cpu_usage = Gauge(...)                      # CPU %
memory_usage = Gauge(...)                   # Memory %
active_tasks = Gauge(...)                   # Currently executing
# Target: CPU < 80%, memory < 85%, queue < 100
```

### 7.2 Metrics Collection

**File**: `/aican/monitoring/metrics_collector.py`

```python
class MetricsCollector:
    async def record_agent_execution(
        self,
        agent_id: str,
        task_type: str,
        execution_time: float,
        success: bool,
        tokens_used: int = 0,
        cost_usd: float = 0.0
    ):
        """Record execution metrics"""
```

**Collected Metrics**:
- Agent ID & name
- Task type
- Execution time
- Success/failure
- Token usage
- Cost (LLM calls)
- Tool invocations
- Error types

### 7.3 OpenTelemetry Integration

**Base Implementation** (in BaseAgent):
```python
try:
    from opentelemetry import trace
    TRACING_ENABLED = True
except ImportError:
    TRACING_ENABLED = False

class BaseAgent:
    def __init__(self, enable_tracing: bool = True):
        if enable_tracing and TRACING_ENABLED:
            self.tracer = trace.get_tracer(f"aican.agent.{self.name}")
```

**Decorators**:
```python
@instrument_task(agent_type="ClaudeAgent", task_type="chat")
async def execute(self, messages, context):
    """Auto-instruments with tracing & metrics"""
```

### 7.4 Monitoring Dashboard

**File**: `/aican/monitoring/dashboard.py`

**Provides**:
- Real-time agent status
- Performance metrics
- Error tracking
- Resource utilization
- Throughput graphs
- Latency percentiles

### 7.5 Error Handling & Observability

**File**: `/aican/core/error_handling.py`

**Error Categorization**:
- ErrorCategory: TIMEOUT, VALIDATION, SECURITY, DEPENDENCY, RESOURCE
- ErrorSeverity: INFO, WARNING, ERROR, CRITICAL, FATAL

**Features**:
- Automatic correlation tracking
- Circuit breakers (bulkhead pattern)
- Graceful degradation
- Error aggregation & reporting

---

## 8. ARCHITECTURE PATTERNS

### 8.1 Design Patterns Used

**1. Orchestrator-Worker Pattern** (Anthropic-recommended)
- Lead agent: Planning, delegation
- Worker agents: Specialized execution
- Parallelization: 5 workers max
- Result synthesis

**2. Supervisor Pattern**
- Tu Agent: Approval authority
- SOP enforcement
- Audit trail via bus messages

**3. Event-Driven Architecture**
- Message bus: JSONL coordination
- Pub/Sub pattern: Agents listen to topics
- Async/await: Non-blocking calls

**4. Layered Architecture**
```
┌─────────────────────────────┐
│  API Layer (FastAPI)        │ /aican/api.py
├─────────────────────────────┤
│  Orchestration Layer        │ orchestrator/*.py, orchestration/*.py
├─────────────────────────────┤
│  Agent Layer (40+)          │ agents/*.py
├─────────────────────────────┤
│  Tool/Execution Layer       │ tools/*.py, execution/*.py
├─────────────────────────────┤
│  LLM Integration Layer      │ claude_agent, openai_agent, etc.
├─────────────────────────────┤
│  Persistence Layer          │ persistence/*.py, state_manager.py
├─────────────────────────────┤
│  Bus/Message Layer          │ DevAge/bus/message_bus.jsonl
├─────────────────────────────┤
│  Security & Observability   │ security/*.py, monitoring/*.py
└─────────────────────────────┘
```

**5. Circuit Breaker Pattern**
- Prevents cascading failures
- Monitors error rates
- Auto-recovery on success

**6. Outbox Pattern** (Message Bus)
- Ensures durability
- Prevents message loss
- Ordered message delivery

### 8.2 Communication Patterns

**Agent-to-Agent**:
1. Direct function calls (in-process)
2. Message bus (async, decoupled)
3. REST API (if deployed separately)

**Agent-to-LLM**:
1. Anthropic SDK
2. OpenAI AsyncOpenAI
3. Google genai
4. Vertex AI (via genai)

**Agent-to-Tools**:
1. Tool executor with safety checks
2. Sandboxed execution
3. Constitutional AI validation

---

## 9. GAPS & LIMITATIONS IN CURRENT IMPLEMENTATION

### 9.1 Architectural Gaps

| Gap | Impact | Location |
|-----|--------|----------|
| No persistent workflow state | Lost progress on restart | orchestration/* |
| JSONL message bus unscalable | Performance limits at scale | DevAge/bus/ |
| Synchronous tool execution | Blocks on slow operations | tools/tool_executor.py |
| Limited horizontal scaling | Single-machine only | N/A |
| No distributed tracing ID | Cross-process tracking weak | monitoring/* |
| Partial async/await support | Some sync blocking calls | agents/*.py |

### 9.2 Integration Point Gaps

| Gap | Needed For | File |
|-----|-----------|------|
| No explicit task queue | High-volume workflows | N/A (consider Redis Queue) |
| Limited retry strategies | Complex fault scenarios | resilience/retry_patterns.py |
| Missing service discovery | Multi-agent deployment | N/A |
| No API rate limiting | External API protection | api.py |
| Limited monitoring alerts | Ops visibility | monitoring/golden_signals.py |
| Incomplete error propagation | Root cause analysis | core/error_handling.py |

### 9.3 Testing Gaps

| Gap | Impact |
|-----|--------|
| Limited integration tests | Orchestration reliability unknown |
| No load testing | Scaling characteristics unknown |
| Incomplete E2E tests | End-to-end flows not verified |
| Mock LLM clients needed | Tests don't use real APIs |

### 9.4 Production Readiness

**Ready for Production**:
- Agent base classes (industry-standard patterns)
- Tool registry & execution
- State persistence (SQLite)
- Golden signals monitoring
- Error handling framework
- Trust Layer integration

**Needs Hardening**:
- Message bus scaling (current JSONL: 2.3MB)
- Distributed deployment (single-machine)
- API authentication/authorization
- Database choice (SQLite → PostgreSQL)
- Container orchestration (manual → Kubernetes)

---

## 10. INTEGRATION POINTS FOR NEW RUNTIME

### 10.1 Entry Points for Agent Execution

```
New Runtime Integration Points:
├── REST API (/aican/api.py)
│   └── POST /api/v1/agents/execute
│   └── POST /api/v1/workflows/execute
│   └── GET /api/v1/agents/health
│
├── Message Bus (DevAge/bus/message_bus.jsonl)
│   └── Subscribe to bus_client_v3
│   └── Post messages for coordination
│
├── Orchestrator (orchestrator/core.py)
│   └── AiCanOrchestrator.execute(config)
│   └── Instantiate: create_orchestrator()
│
├── Direct Agent Calls
│   └── agent.execute(messages, context)
│   └── agent.initialize() → agent.execute() → agent.shutdown()
│
└── CLI Entry Points (scripts/)
    └── deployment_agent.py
    └── run_productive_agents.py
```

### 10.2 Configuration & Setup

**Environment Variables**:
```bash
ANTHROPIC_API_KEY=sk-...          # Claude API
OPENAI_API_KEY=sk-...             # OpenAI API
GOOGLE_API_KEY=...                # Gemini API
ALLOWED_ORIGINS=localhost:3000    # CORS
DATABASE_URL=sqlite:///aican.db   # State storage
REDIS_URL=redis://localhost:6379  # (Optional) Cache
```

**Agent Initialization**:
```python
from aican.orchestrator.core import create_orchestrator

# Create orchestrator
orchestrator = create_orchestrator()

# Initialize
await orchestrator.initialize()

# Execute workflow
result = await orchestrator.execute({
    "type": "workflow",
    "workflow_id": "my-workflow",
    "strategy": "adaptive",
    "steps": [...]
})

# Cleanup
await orchestrator.shutdown()
```

### 10.3 Data Flow for New Runtime

```
┌──────────────────┐
│  External System │
└────────┬─────────┘
         │
         ├→ REST API (aican/api.py)
         │   └→ create_orchestrator()
         │       └→ AiCanOrchestrator
         │           ├→ Tu Agent approval
         │           ├→ Strategy selection
         │           ├→ Workflow execution
         │           └→ Tool invocation
         │
         ├→ Bus Messages (message_bus.jsonl)
         │   └→ Agent coordination
         │       ├→ Agent A posts DIRECTIVE
         │       └→ Agent B listens, executes
         │
         └→ Message passing (in-process)
             └→ Direct function calls
```

### 10.4 Key Interfaces to Implement

**Agent Interface** (must implement):
```python
class CustomAgent(BaseAgent):
    async def initialize(self) -> None:
        """Setup agent resources"""
        
    async def execute(
        self,
        messages: List[Message],
        context: AgentContext
    ) -> AgentResponse:
        """Execute agent logic"""
```

**Tool Interface**:
```python
class CustomTool(BaseTool):
    async def execute(
        self,
        parameters: Dict[str, Any],
        context: AgentContext
    ) -> ToolResult:
        """Execute tool safely"""
```

**Orchestrator Integration**:
```python
orchestrator.register_agent("my_agent", custom_agent)
result = await orchestrator.execute({
    "type": "task",
    "task_id": "custom-task"
})
```

---

## 11. SUMMARY MATRIX

| Component | Files | Classes | Pattern | Status |
|-----------|-------|---------|---------|--------|
| Agents | 66 | 40+ | BaseAgent subclasses | Production |
| Message Bus | DevAge/bus | JSONL schema v2/v3 | Event-driven | Production |
| Orchestrator | 7 | 1 main class | Strategy pattern | Production |
| Tools | 14 | ToolRegistry, ToolExecutor | Registry pattern | Production |
| Monitoring | 15 | Golden signals, Prometheus | SRE patterns | Production |
| Persistence | 3 | StateManager | SQLite + Redis | Production |
| Execution | 5 | Real execution engine | Safe sandbox | Beta |
| LLM Clients | 4+ | Claude, OpenAI, Gemini | Wrapper pattern | Production |
| Security | Multiple | Trust layer, Constitutional AI | Defense layers | Production |
| Error Handling | Multiple | ErrorHandler, CircuitBreaker | Resilience | Production |

---

## 12. RECOMMENDATIONS FOR RUNTIME DEVELOPMENT

### 12.1 Short-term (Sprint 1-2)

1. **Stabilize Message Bus**
   - Migrate JSONL to PostgreSQL/Redis
   - Implement async message delivery
   - Add ordering guarantees

2. **Add Distributed Tracing**
   - Use correlation_id across all messages
   - Implement OpenTelemetry backend integration
   - Add trace visualization

3. **Complete Test Coverage**
   - Unit tests for each agent (mock LLMs)
   - Integration tests for orchestrator
   - Load tests for message bus

### 12.2 Medium-term (Sprint 3-4)

1. **Horizontal Scaling**
   - Deploy agents across machines
   - Implement service discovery
   - Add load balancer (intelligent_load_balancer_agent)

2. **Production Hardening**
   - API auth/authz (OAuth2/JWT)
   - Secrets management (vault)
   - Rate limiting & quotas

3. **Performance Optimization**
   - Profile critical paths
   - Optimize message serialization
   - Cache LLM responses

### 12.3 Long-term (Sprint 5+)

1. **Advanced Patterns**
   - Implement streaming responses
   - Add agent federation
   - Support custom agent deployment

2. **Enterprise Features**
   - Multi-tenancy
   - Compliance reporting
   - Advanced scheduling

3. **Research Directions**
   - Self-healing agents
   - Emergent behaviors
   - Collective intelligence

---

## 13. FILE REFERENCE GUIDE

### Core Agent System
- `/aican/agents/base.py` - Base agent class
- `/aican/agents/__init__.py` - Agent exports
- `/aican/orchestrator/core.py` - Main orchestrator

### Message Bus
- `/aican/orchestrator/bus_client.py` - Bus client
- `/aican/orchestrator/bus_schema_v3.py` - Message schema
- `/DevAge/bus/message_bus.jsonl` - Live message bus

### LLM Integration
- `/aican/agents/claude_agent.py` - Claude wrapper
- `/aican/agents/openai_integration_agent.py` - OpenAI wrapper
- `/aican/agents/gemini_cli_agent.py` - Gemini wrapper

### Tools & Execution
- `/aican/tools/tool_registry.py` - Tool registry
- `/aican/tools/tool_executor.py` - Tool execution
- `/aican/execution/real_execution_engine.py` - Execution engine

### Persistence & State
- `/aican/persistence/state_manager.py` - State management

### Monitoring
- `/aican/monitoring/golden_signals.py` - Metrics
- `/aican/monitoring/metrics_collector.py` - Collection
- `/aican/core/error_handling.py` - Error handling

### API & Integration
- `/aican/api.py` - FastAPI endpoints
- `/aican/mcp_client.py` - Model Context Protocol

---

**Document Generated**: 2025-11-15  
**Format**: Markdown with code examples  
**Scope**: Very Thorough Architecture Investigation
