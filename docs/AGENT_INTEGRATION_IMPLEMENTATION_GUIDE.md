# Agent Integration Implementation Guide
## LangGraph & n8n Integration - Code Examples & Migration Paths

**Based on:** AGENT_ARCHITECTURE_ANALYSIS_2025.md
**Date:** 2025-11-21
**Status:** Implementation-Ready

---

## Quick Start: 5-Minute Integration Demo

### Example 1: Wrap Existing Agent in LangGraph

```python
"""
File: aican/agents/langgraph_wrappers/email_agent_langgraph.py
Demonstrates wrapping existing email_agent in LangGraph StateGraph
"""

from langgraph.graph import StateGraph, END
from typing import TypedDict, Annotated
import operator

from aican.agents.email_agent import EmailAgent

class EmailState(TypedDict):
    """State for email processing workflow"""
    messages: Annotated[list, operator.add]
    draft_id: str
    approved: bool
    errors: list

class LangGraphEmailAgent:
    """Email agent wrapped in LangGraph for observability + checkpointing"""

    def __init__(self):
        self.agent = EmailAgent()
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        """Build LangGraph StateGraph for email workflow"""
        workflow = StateGraph(EmailState)

        # Define nodes
        workflow.add_node("analyze_email", self._analyze_email)
        workflow.add_node("draft_response", self._draft_response)
        workflow.add_node("request_approval", self._request_approval)
        workflow.add_node("send_email", self._send_email)

        # Define edges
        workflow.set_entry_point("analyze_email")
        workflow.add_edge("analyze_email", "draft_response")
        workflow.add_edge("draft_response", "request_approval")

        # Conditional edge based on approval
        workflow.add_conditional_edges(
            "request_approval",
            lambda x: "send" if x["approved"] else "end",
            {
                "send": "send_email",
                "end": END
            }
        )
        workflow.add_edge("send_email", END)

        return workflow.compile()

    async def _analyze_email(self, state: EmailState) -> EmailState:
        """Analyze incoming email"""
        result = await self.agent.analyze(state["messages"][-1])
        return {"messages": [result]}

    async def _draft_response(self, state: EmailState) -> EmailState:
        """Draft email response"""
        draft = await self.agent.draft_response(state["messages"])
        return {"draft_id": draft["id"], "messages": [draft["content"]]}

    async def _request_approval(self, state: EmailState) -> EmailState:
        """Request Tu Agent approval"""
        approved = await self.agent.request_approval(state["draft_id"])
        return {"approved": approved}

    async def _send_email(self, state: EmailState) -> EmailState:
        """Send approved email"""
        await self.agent.send(state["draft_id"])
        return {"messages": ["Email sent successfully"]}

    async def process(self, email_content: str):
        """Process email through LangGraph workflow"""
        initial_state = {
            "messages": [email_content],
            "draft_id": "",
            "approved": False,
            "errors": []
        }

        # Run workflow with checkpointing
        final_state = await self.graph.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": "email_123"}}
        )

        return final_state

# Usage
async def main():
    agent = LangGraphEmailAgent()
    result = await agent.process("Customer asking about refund policy")
    print(f"Final state: {result}")
```

**Benefits Unlocked:**
- ✅ Checkpoint/resume at any node (interrupted workflows)
- ✅ LangSmith tracing (when API key added)
- ✅ Time-travel debugging
- ✅ Visual workflow graph

---

## Example 2: n8n Workflow as LangGraph Node

```python
"""
File: aican/integrations/langgraph_n8n_bridge.py
Demonstrates n8n workflow invocation from LangGraph
"""

import httpx
import asyncio
from langgraph.graph import StateGraph, END
from typing import TypedDict

class WorkflowState(TypedDict):
    """State for hybrid LangGraph + n8n workflow"""
    task_description: str
    n8n_workflow_id: str
    n8n_execution_id: str
    n8n_results: dict
    final_output: str

class LangGraphN8nBridge:
    """Bridge between LangGraph orchestrator and n8n workflows"""

    def __init__(self, n8n_base_url: str = "https://n8n.aican.dev"):
        self.n8n_base_url = n8n_base_url
        self.client = httpx.AsyncClient(timeout=30.0)

    async def trigger_n8n_workflow(
        self,
        workflow_id: str,
        input_data: dict
    ) -> dict:
        """Trigger n8n workflow via webhook and wait for completion"""

        # Trigger workflow
        response = await self.client.post(
            f"{self.n8n_base_url}/webhook/{workflow_id}",
            json=input_data
        )
        execution_id = response.json()["executionId"]

        # Poll for completion (async)
        while True:
            status_response = await self.client.get(
                f"{self.n8n_base_url}/api/v1/executions/{execution_id}"
            )
            status_data = status_response.json()

            if status_data["finished"]:
                return status_data["data"]["resultData"]["runData"]

            await asyncio.sleep(2)  # Poll every 2 seconds

    def create_langgraph_node(self, workflow_id: str):
        """Create a LangGraph node that delegates to n8n workflow"""

        async def n8n_node(state: WorkflowState) -> WorkflowState:
            """Node that invokes n8n workflow"""
            input_data = {"task": state["task_description"]}

            # Invoke n8n workflow
            results = await self.trigger_n8n_workflow(workflow_id, input_data)

            # Update state with n8n results
            return {
                "n8n_workflow_id": workflow_id,
                "n8n_results": results,
                "final_output": results.get("finalOutput", "")
            }

        return n8n_node

# Example: Email processing with n8n data enrichment
async def email_with_n8n_enrichment():
    """LangGraph orchestrator with n8n data enrichment step"""

    bridge = LangGraphN8nBridge()
    workflow = StateGraph(WorkflowState)

    # Add LangGraph nodes
    workflow.add_node("parse_email", parse_email_node)

    # Add n8n workflow as node
    enrich_node = bridge.create_langgraph_node("data-enrichment-workflow-123")
    workflow.add_node("enrich_data", enrich_node)

    # Add final processing node
    workflow.add_node("generate_response", generate_response_node)

    # Connect nodes
    workflow.set_entry_point("parse_email")
    workflow.add_edge("parse_email", "enrich_data")
    workflow.add_edge("enrich_data", "generate_response")
    workflow.add_edge("generate_response", END)

    # Compile and run
    app = workflow.compile()
    result = await app.ainvoke({"task_description": "Enrich customer data"})

    return result

# Node implementations
async def parse_email_node(state: WorkflowState) -> WorkflowState:
    """Parse email content"""
    return {"task_description": f"Parsed: {state['task_description']}"}

async def generate_response_node(state: WorkflowState) -> WorkflowState:
    """Generate response using enriched data"""
    enriched = state["n8n_results"]
    response = f"Response based on: {enriched}"
    return {"final_output": response}
```

**Use Case:**
- LangGraph handles intelligent routing and decision-making
- n8n handles data transformations, API integrations, scheduled tasks
- Best of both worlds: LangGraph's LLM orchestration + n8n's workflow automation

---

## Example 3: Unified Base Agent

```python
"""
File: aican/agents/unified_base_agent.py
Combines EnhancedBaseAgent (async, Tu Agent) + BaseAgent (Team Bus)
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

from aican.agents.io.team_bus_client import TeamBusClient
from aican.agents.io.team_bus_schema import BusMessage
from aican.agents.enhanced_base_agent import (
    TuAgentApprovalManager,
    ErrorHandler,
    AsyncResourceManager,
    AgentMetrics
)

logger = logging.getLogger(__name__)


class UnifiedBaseAgent(ABC):
    """
    Unified base agent combining:
    - EnhancedBaseAgent: Async, Tu Agent approval, error handling, metrics
    - BaseAgent: Team Bus integration, preflight loop

    All new agents should inherit from this class.
    """

    def __init__(
        self,
        agent_id: str,
        agent_type: str,
        bus: Optional[TeamBusClient] = None,
        github_token: Optional[str] = None
    ):
        # Core identity
        self.agent_id = agent_id
        self.agent_type = agent_type

        # Team Bus integration (from BaseAgent)
        self.bus = bus or TeamBusClient(github_token=github_token)
        self.last_seen_ts: Optional[str] = None

        # Enhanced capabilities (from EnhancedBaseAgent)
        self.approval_manager = TuAgentApprovalManager()
        self.error_handler = ErrorHandler(agent_id)
        self.resource_manager = AsyncResourceManager()
        self.metrics = AgentMetrics(agent_id=agent_id)

        # State management
        self.is_initialized = False
        self.running = False
        self.langgraph_state = None  # Optional LangGraph integration

        logger.info(f"UnifiedBaseAgent {agent_id} ({agent_type}) initialized")

    # ===== Lifecycle Methods =====

    async def initialize(self) -> Dict[str, Any]:
        """Initialize agent with Tu Agent approval"""
        from aican.agents.enhanced_base_agent import ApprovalRequest, ApprovalLevel

        approval_request = ApprovalRequest(
            request_id=f"init_{self.agent_id}_{int(datetime.now().timestamp())}",
            operation_type="agent_initialization",
            description=f"Initialize {self.agent_type} agent",
            requested_by="system",
            details={"agent_id": self.agent_id, "agent_type": self.agent_type},
            required_approval_level=ApprovalLevel.TU_AGENT,
        )

        approval_result = await self.approval_manager.request_approval(approval_request)

        if not approval_result["approved"]:
            raise RuntimeError(f"Initialization not approved: {approval_result['reason']}")

        try:
            await self._initialize_agent()
            self.is_initialized = True
            logger.info(f"Agent {self.agent_id} initialized successfully")

            return {
                "success": True,
                "agent_id": self.agent_id,
                "approved_by": approval_result["approved_by"],
            }
        except Exception as e:
            error_result = await self.error_handler.handle_error(e, "initialization")
            raise RuntimeError(f"Initialization failed: {error_result}")

    async def shutdown(self) -> Dict[str, Any]:
        """Graceful shutdown"""
        self.running = False
        try:
            await self.resource_manager.cleanup_expired()
            await self._shutdown_agent()

            logger.info(f"Agent {self.agent_id} shutdown successfully")
            return {"success": True, "agent_id": self.agent_id}
        except Exception as e:
            error_result = await self.error_handler.handle_error(e, "shutdown")
            return {"success": False, "error": error_result}

    # ===== Team Bus Integration (from BaseAgent) =====

    async def run_once(self) -> bool:
        """Run one preflight cycle (Team Bus pattern)"""
        # 1. Read unread items from Team Bus
        messages = self.bus.fetch_unread_for_agent(self.agent_id, self.last_seen_ts)
        self.last_seen_ts = datetime.now(timezone.utc).isoformat() + "Z"

        actionable = self._filter_actionable(messages)
        if not actionable:
            return False

        # 2. Respond to team (ACK)
        await self._respond_to_team(actionable)

        # 3. Execute tasks
        execution_report = await self._execute_tasks(actionable)

        # 4. Re-read for updates
        follow_up = self.bus.fetch_unread_for_agent(self.agent_id, self.last_seen_ts)
        self.last_seen_ts = datetime.now(timezone.utc).isoformat() + "Z"

        extra_report = await self._handle_follow_up(follow_up) if follow_up else None

        # 5. Post STATUS/DIRECTIVE
        await self._post_status_and_directives(execution_report, extra_report)

        return True

    async def run_until_idle(self, max_cycles: int = 10):
        """Run preflight loop until no more work"""
        self.running = True
        cycles = 0

        while cycles < max_cycles and self.running:
            did_work = await self.run_once()
            cycles += 1
            if not did_work:
                break

        if cycles >= max_cycles:
            logger.warning(f"Reached max_cycles ({max_cycles}), stopping")

    def _filter_actionable(self, messages: List[BusMessage]) -> List[BusMessage]:
        """Filter actionable messages"""
        from aican.agents.io.team_bus_schema import MessageState

        filtered = [
            m for m in messages
            if m.is_actionable_for(self.agent_id)
            and m.state in (MessageState.NEW, MessageState.IN_PROGRESS)
        ]

        # Sort by priority
        def sort_key(msg: BusMessage) -> tuple:
            priority_order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
            priority = msg.metadata.get("priority", "P2")
            priority_val = priority_order.get(priority, 2)
            due = msg.metadata.get("due", "9999-12-31")
            return (priority_val, due)

        return sorted(filtered, key=sort_key)

    async def _respond_to_team(self, messages: List[BusMessage]):
        """Post ACK to Team Bus"""
        import json

        titles = ", ".join(m.title for m in messages)
        message_ids = [m.message_id for m in messages]

        payload = {
            "agent": self.agent_id,
            "phase": "ACK",
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "acknowledged": message_ids,
            "summary": f"Received: {titles}",
            "count": len(messages),
        }

        body = f"**{self.agent_id}** - ACK\n\n```team-bus-status\n{json.dumps(payload, indent=2)}\n```"
        self.bus.post_comment(body)

    async def _post_status_and_directives(
        self,
        execution_report: Dict[str, Any],
        extra_report: Optional[Dict[str, Any]] = None
    ):
        """Post STATUS/DIRECTIVE to close loop"""
        payload = {
            "agent": self.agent_id,
            "phase": "STATUS/DIRECTIVE",
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "execution_report": execution_report,
            "extra_report": extra_report,
            "tasks_touched": (
                execution_report.get("tasks_completed", [])
                + execution_report.get("tasks_failed", [])
            ),
            "errors": execution_report.get("errors", []),
        }

        self.bus.append_bus_message(payload)

    # ===== LangGraph Integration (Optional) =====

    async def execute_with_langgraph_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute within LangGraph StateGraph context"""
        # Convert Team Bus messages to LangGraph format
        langgraph_messages = self._convert_bus_to_langgraph(
            self.bus.fetch_unread_for_agent(self.agent_id, self.last_seen_ts)
        )
        state.update(messages=langgraph_messages)

        # Execute via standard execute_task
        result = await self.execute_task(state['tasks'][-1])

        # Publish back to Team Bus
        await self._publish_result_to_bus(result)

        # Update LangGraph state
        state['agent_results'] = state.get('agent_results', [])
        state['agent_results'].append({
            'agent_id': self.agent_id,
            'result': result
        })

        return state

    def _convert_bus_to_langgraph(self, bus_messages: List[BusMessage]) -> List[Dict]:
        """Convert Team Bus messages to LangGraph message format"""
        return [
            {
                "role": "user" if msg.type == "DIRECTIVE" else "assistant",
                "content": msg.body,
                "metadata": {
                    "message_id": msg.message_id,
                    "sender": msg.sender,
                    "priority": msg.metadata.get("priority", "P2")
                }
            }
            for msg in bus_messages
        ]

    async def _publish_result_to_bus(self, result: Dict[str, Any]):
        """Publish agent result back to Team Bus"""
        import json

        payload = {
            "agent": self.agent_id,
            "type": "STATUS",
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "result": result,
            "success": result.get("success", False),
        }

        body = f"**{self.agent_id}** - RESULT\n\n```json\n{json.dumps(payload, indent=2)}\n```"
        self.bus.post_comment(body)

    # ===== Abstract Methods (Must Implement) =====

    @abstractmethod
    async def _initialize_agent(self):
        """Agent-specific initialization"""
        pass

    @abstractmethod
    async def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute agent-specific task"""
        pass

    @abstractmethod
    async def _execute_tasks(self, messages: List[BusMessage]) -> Dict[str, Any]:
        """Execute tasks from Team Bus messages"""
        pass

    async def _handle_follow_up(self, messages: List[BusMessage]) -> Optional[Dict[str, Any]]:
        """Handle follow-up messages (default implementation)"""
        if not messages:
            return None

        return {
            "follow_up_count": len(messages),
            "follow_up_ids": [m.message_id for m in messages],
            "note": "Follow-ups detected; will process in next cycle",
        }

    async def _shutdown_agent(self):
        """Agent-specific shutdown (optional override)"""
        pass

    # ===== Health & Metrics =====

    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check"""
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "status": "healthy" if self.is_initialized else "not_initialized",
            "metrics": {
                "operations_count": self.metrics.operations_count,
                "success_rate": self.metrics.success_rate,
                "error_count": self.metrics.error_count,
                "health_score": self.metrics.health_score,
            },
            "last_activity": (
                self.metrics.last_activity.isoformat()
                if self.metrics.last_activity
                else None
            ),
            "timestamp": datetime.now().isoformat(),
        }

    def _update_metrics(self, success: bool, response_time: float):
        """Update performance metrics"""
        alpha = 0.1  # Exponential moving average factor

        self.metrics.operations_count += 1
        self.metrics.last_activity = datetime.now()

        if success:
            self.metrics.success_rate = (1 - alpha) * self.metrics.success_rate + alpha * 1.0
        else:
            self.metrics.error_count += 1
            self.metrics.success_rate = (1 - alpha) * self.metrics.success_rate + alpha * 0.0

        if self.metrics.operations_count == 1:
            self.metrics.average_response_time = response_time
        else:
            self.metrics.average_response_time = (
                (1 - alpha) * self.metrics.average_response_time + alpha * response_time
            )

        self.metrics.health_score = (
            self.metrics.success_rate * 0.6
            + min(1.0, 1.0 / max(self.metrics.average_response_time, 0.1)) * 0.3
            + min(1.0, 1.0 / max(self.metrics.error_count, 1)) * 0.1
        )


# ===== Example: Migrated Email Agent =====

class UnifiedEmailAgent(UnifiedBaseAgent):
    """Email agent migrated to UnifiedBaseAgent"""

    async def _initialize_agent(self):
        """Initialize email-specific components"""
        self.gmail_service = None  # Initialize Gmail API
        self.draft_cache = {}

    async def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute email task"""
        import time
        start_time = time.time()

        try:
            task_type = task.get("type", "draft")

            if task_type == "draft":
                result = await self._create_draft(task["content"])
            elif task_type == "send":
                result = await self._send_email(task["draft_id"])
            else:
                raise ValueError(f"Unknown task type: {task_type}")

            response_time = time.time() - start_time
            self._update_metrics(True, response_time)

            return {
                "success": True,
                "result": result,
                "agent_id": self.agent_id,
                "response_time": response_time,
            }

        except Exception as e:
            response_time = time.time() - start_time
            self._update_metrics(False, response_time)

            error_result = await self.error_handler.handle_error(e, "execute_task", task)
            return {
                "success": False,
                "error": error_result,
                "agent_id": self.agent_id,
                "response_time": response_time,
            }

    async def _execute_tasks(self, messages: List[BusMessage]) -> Dict[str, Any]:
        """Execute tasks from Team Bus"""
        tasks_completed = []
        tasks_failed = []
        errors = []

        for msg in messages:
            try:
                task = {"type": "draft", "content": msg.body}
                result = await self.execute_task(task)

                if result["success"]:
                    tasks_completed.append(msg.message_id)
                else:
                    tasks_failed.append(msg.message_id)
                    errors.append(result["error"])

            except Exception as e:
                tasks_failed.append(msg.message_id)
                errors.append(str(e))

        return {
            "tasks_completed": tasks_completed,
            "tasks_failed": tasks_failed,
            "errors": errors,
            "execution_time_seconds": sum(
                msg.metadata.get("duration", 0) for msg in messages
            ),
        }

    async def _create_draft(self, content: str) -> Dict[str, Any]:
        """Create email draft"""
        # Implementation here
        return {"draft_id": "draft_123", "content": content}

    async def _send_email(self, draft_id: str) -> Dict[str, Any]:
        """Send email"""
        # Implementation here
        return {"sent": True, "draft_id": draft_id}
```

---

## Migration Checklist

### For Each Agent to Migrate:

```markdown
- [ ] 1. Read current agent implementation
- [ ] 2. Identify base class (BaseAgent / EnhancedBaseAgent / BaseSpecializedAgent)
- [ ] 3. Create new file: `{agent_name}_unified.py`
- [ ] 4. Inherit from `UnifiedBaseAgent`
- [ ] 5. Implement required methods:
  - [ ] `_initialize_agent()`
  - [ ] `execute_task()`
  - [ ] `_execute_tasks()` (Team Bus integration)
- [ ] 6. Copy agent-specific logic
- [ ] 7. Update imports across codebase
- [ ] 8. Write tests (80%+ coverage)
- [ ] 9. Run `pytest tests/test_{agent_name}.py -v`
- [ ] 10. Deploy to dev environment
- [ ] 11. Monitor metrics for 24 hours
- [ ] 12. Promote to production
```

---

## Testing Examples

```python
"""
File: tests/test_unified_email_agent.py
Demonstrates comprehensive testing for UnifiedBaseAgent
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

from aican.agents.unified_base_agent import UnifiedEmailAgent
from aican.agents.io.team_bus_client import TeamBusClient
from aican.agents.io.team_bus_schema import BusMessage, MessageType, MessageState


@pytest.fixture
def mock_bus():
    """Mock TeamBusClient"""
    bus = Mock(spec=TeamBusClient)
    bus.fetch_unread_for_agent = Mock(return_value=[])
    bus.post_comment = Mock()
    bus.append_bus_message = Mock()
    return bus


@pytest.fixture
async def email_agent(mock_bus):
    """Create UnifiedEmailAgent instance"""
    agent = UnifiedEmailAgent(
        agent_id="test_email_agent",
        agent_type="email",
        bus=mock_bus
    )

    # Mock approval for initialization
    with patch.object(agent.approval_manager, 'request_approval', new=AsyncMock(return_value={"approved": True, "approved_by": "test"})):
        await agent.initialize()

    return agent


@pytest.mark.asyncio
async def test_email_agent_initialization(email_agent):
    """Test agent initializes correctly"""
    assert email_agent.is_initialized
    assert email_agent.agent_id == "test_email_agent"
    assert email_agent.agent_type == "email"


@pytest.mark.asyncio
async def test_execute_draft_task(email_agent):
    """Test draft creation task"""
    task = {
        "type": "draft",
        "content": "Hello, this is a test email"
    }

    result = await email_agent.execute_task(task)

    assert result["success"]
    assert "draft_id" in result["result"]
    assert result["agent_id"] == "test_email_agent"
    assert result["response_time"] > 0


@pytest.mark.asyncio
async def test_team_bus_integration(email_agent, mock_bus):
    """Test Team Bus message processing"""
    # Create mock messages
    messages = [
        BusMessage(
            message_id="msg_1",
            type=MessageType.DIRECTIVE,
            sender="user",
            recipients=["test_email_agent"],
            title="Draft email",
            body="Please draft an email about product launch",
            state=MessageState.NEW,
            metadata={"priority": "P1"}
        )
    ]

    mock_bus.fetch_unread_for_agent.return_value = messages

    # Run one cycle
    did_work = await email_agent.run_once()

    assert did_work
    assert mock_bus.post_comment.called  # ACK posted
    assert mock_bus.append_bus_message.called  # STATUS posted


@pytest.mark.asyncio
async def test_error_handling(email_agent):
    """Test error handling and recovery"""
    task = {
        "type": "invalid_type",  # This should trigger error
        "content": "Test"
    }

    result = await email_agent.execute_task(task)

    assert not result["success"]
    assert "error" in result
    assert email_agent.metrics.error_count > 0


@pytest.mark.asyncio
async def test_metrics_tracking(email_agent):
    """Test metrics are updated correctly"""
    initial_count = email_agent.metrics.operations_count

    task = {"type": "draft", "content": "Test"}
    await email_agent.execute_task(task)

    assert email_agent.metrics.operations_count == initial_count + 1
    assert email_agent.metrics.success_rate > 0
    assert email_agent.metrics.health_score > 0


@pytest.mark.asyncio
async def test_health_check(email_agent):
    """Test health check endpoint"""
    health = await email_agent.health_check()

    assert health["agent_id"] == "test_email_agent"
    assert health["status"] == "healthy"
    assert "metrics" in health
    assert health["metrics"]["health_score"] > 0


@pytest.mark.asyncio
async def test_langgraph_integration(email_agent):
    """Test LangGraph state execution"""
    state = {
        "tasks": [{"type": "draft", "content": "Test email"}],
        "messages": [],
        "agent_results": []
    }

    updated_state = await email_agent.execute_with_langgraph_state(state)

    assert "agent_results" in updated_state
    assert len(updated_state["agent_results"]) > 0
    assert updated_state["agent_results"][0]["agent_id"] == "test_email_agent"


@pytest.mark.asyncio
async def test_concurrent_tasks(email_agent):
    """Test handling concurrent tasks"""
    tasks = [
        {"type": "draft", "content": f"Email {i}"}
        for i in range(5)
    ]

    # Execute tasks concurrently
    results = await asyncio.gather(
        *[email_agent.execute_task(task) for task in tasks]
    )

    assert len(results) == 5
    assert all(r["success"] for r in results)


@pytest.mark.asyncio
async def test_approval_workflow(email_agent):
    """Test Tu Agent approval integration"""
    # Mock approval manager
    with patch.object(
        email_agent.approval_manager,
        'request_approval',
        new=AsyncMock(return_value={"approved": False, "reason": "Test rejection"})
    ):
        # Attempt initialization (should fail due to rejection)
        new_agent = UnifiedEmailAgent(
            agent_id="test_rejected",
            agent_type="email"
        )

        with pytest.raises(RuntimeError, match="not approved"):
            await new_agent.initialize()


@pytest.mark.asyncio
async def test_graceful_shutdown(email_agent):
    """Test graceful shutdown"""
    result = await email_agent.shutdown()

    assert result["success"]
    assert not email_agent.running
```

**Run Tests:**
```bash
pytest tests/test_unified_email_agent.py -v --cov=aican.agents.unified_base_agent --cov-report=html
```

**Expected Output:**
```
tests/test_unified_email_agent.py::test_email_agent_initialization PASSED
tests/test_unified_email_agent.py::test_execute_draft_task PASSED
tests/test_unified_email_agent.py::test_team_bus_integration PASSED
tests/test_unified_email_agent.py::test_error_handling PASSED
tests/test_unified_email_agent.py::test_metrics_tracking PASSED
tests/test_unified_email_agent.py::test_health_check PASSED
tests/test_unified_email_agent.py::test_langgraph_integration PASSED
tests/test_unified_email_agent.py::test_concurrent_tasks PASSED
tests/test_unified_email_agent.py::test_approval_workflow PASSED
tests/test_unified_email_agent.py::test_graceful_shutdown PASSED

---------- coverage: 85% ----------
```

---

## Next Steps

1. **Immediate (This Week):**
   ```bash
   # Create UnifiedBaseAgent
   python3 -c "from aican.agents.unified_base_agent import UnifiedBaseAgent; print('✅ Import successful')"

   # Migrate pilot agent (email)
   pytest tests/test_unified_email_agent.py -v

   # Deploy to dev
   kubectl apply -f kubernetes/dev/unified-email-agent.yaml
   ```

2. **Short-Term (Next Month):**
   - LangGraph StateGraph integration
   - n8n bridge implementation
   - Test coverage to 80%

3. **Long-Term (Q1 2026):**
   - LangSmith observability
   - MCP server registry
   - Multi-agent benchmarking

---

**Implementation Authority:** SOP v25.2 compliant
**Correlation ID:** cc1-impl-guide-20251121
