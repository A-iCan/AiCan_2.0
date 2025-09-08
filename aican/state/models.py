from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, TypedDict

try:
    from langgraph.graph import StateGraph
except ImportError:
    # Fallback if langgraph is not available
    StateGraph = None


class TaskPriority(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AgentRole(Enum):
    ORCHESTRATOR = "orchestrator"
    RESEARCH = "research"
    CODE = "code"
    DATA = "data"
    TESTING = "testing"
    DEPLOYMENT = "deployment"
    MONITORING = "monitoring"


class ArtifactType(Enum):
    CODE = "code"
    DATA = "data"
    DOCUMENTATION = "documentation"
    REPORT = "report"
    DIAGRAM = "diagram"
    CONFIGURATION = "configuration"
    WORKFLOW = "workflow"
    ANALYSIS = "analysis"


class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    FAILED = "failed"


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


class Task(TypedDict):
    id: str
    description: str
    priority: TaskPriority
    status: TaskStatus
    assigned_to: Optional[str]
    dependencies: List[str]
    artifacts: List[str]
    metrics: Dict[str, float]
    created_at: datetime
    updated_at: datetime
    error_log: List[str]


class AgentPerformance(TypedDict):
    agent_id: str
    tasks_completed: int
    success_rate: float
    average_completion_time: float
    specialization_scores: Dict[str, float]
    last_active: datetime


class AiCanAgentState(TypedDict):
    # Core workflow state
    messages: List[Dict[str, Any]]
    tasks: List[Task]
    artifacts: Dict[str, Artifact]

    # Agent management
    active_agents: List[str]
    agent_performances: Dict[str, AgentPerformance]
    current_phase: str

    # Execution tracking
    workflow_id: str
    iteration: int
    max_iterations: int

    # Quality metrics
    overall_confidence: float
    validation_results: Dict[str, Any]
    error_count: int

    # Coordination metadata
    last_handoff: Optional[str]
    next_agent: Optional[str]
    coordination_plan: List[Dict[str, Any]]

    # Research and context
    research_findings: List[Dict[str, Any]]
    external_references: List[str]
    domain_context: Dict[str, Any]

    # Monitoring and observability
    trace_id: str
    parent_span_id: Optional[str]
    metrics: Dict[str, float]
    events: List[Dict[str, Any]]

    # Control flow
    should_continue: bool
    requires_human_approval: bool
    emergency_stop: bool


def create_initial_state(workflow_id: str, initial_task: str) -> AiCanAgentState:
    """Create the initial state for a new workflow"""
    return AiCanAgentState(
        messages=[
            {
                "role": "user",
                "content": initial_task,
                "timestamp": datetime.now().isoformat(),
            }
        ],
        tasks=[],
        artifacts={},
        active_agents=["orchestrator"],
        agent_performances={},
        current_phase="initialization",
        workflow_id=workflow_id,
        iteration=0,
        max_iterations=100,
        overall_confidence=0.0,
        validation_results={},
        error_count=0,
        last_handoff=None,
        next_agent=None,
        coordination_plan=[],
        research_findings=[],
        external_references=[],
        domain_context={},
        trace_id=f"trace_{workflow_id}",
        parent_span_id=None,
        metrics={
            "start_time": datetime.now().timestamp(),
            "tokens_used": 0,
            "api_calls": 0,
        },
        events=[
            {
                "type": "workflow_started",
                "timestamp": datetime.now().isoformat(),
                "details": {"initial_task": initial_task},
            }
        ],
        should_continue=True,
        requires_human_approval=False,
        emergency_stop=False,
    )


def update_state_metrics(state: AiCanAgentState, **metrics) -> AiCanAgentState:
    """Update state metrics"""
    state["metrics"].update(metrics)
    state["events"].append(
        {
            "type": "metrics_updated",
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics,
        }
    )
    return state


def add_task_to_state(state: AiCanAgentState, task: Task) -> AiCanAgentState:
    """Add a new task to the state"""
    state["tasks"].append(task)
    state["events"].append(
        {
            "type": "task_created",
            "timestamp": datetime.now().isoformat(),
            "task_id": task["id"],
            "priority": task["priority"].value,
        }
    )
    return state


def transition_phase(state: AiCanAgentState, new_phase: str) -> AiCanAgentState:
    """Transition to a new workflow phase"""
    old_phase = state["current_phase"]
    state["current_phase"] = new_phase
    state["events"].append(
        {
            "type": "phase_transition",
            "timestamp": datetime.now().isoformat(),
            "from_phase": old_phase,
            "to_phase": new_phase,
        }
    )
    return state
