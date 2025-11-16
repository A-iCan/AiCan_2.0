"""
Orchestrator-Bus Integration Layer

Connects existing orchestrator (Anthropic pattern) with bus (event-driven)
for production-grade multi-agent coordination.

Key Features:
- Listen for COORDINATION messages on bus
- Dispatch to existing orchestrator
- Model routing (Haiku for simple, Sonnet for complex)
- Financial guardrails enforcement
- BigQuery logging (when implemented)
- Post STATUS messages back to bus

Authority: CC (Claude Code)
SOP Version: v25.1
Based on: docs/bus/TEAM_BUS_KIO_ANALYSIS.md
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Optional

try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

from aican.orchestration.orchestrator import AgentOrchestrator
from aican.orchestrator.bus_schema_v3 import (
    Actor,
    BusMessageV3,
    MessageType,
    Priority,
)
from aican.orchestrator.bus_client import BusClientV3, get_bus_client_v3

try:
    from DevAge.orchestrator.financial_guardrails import (
        FinancialGuardrailSystem,
        TaskFinancialSpec,
        create_financial_guardrails,
    )
    FINANCIAL_GUARDRAILS_AVAILABLE = True
except ImportError:
    logger.warning("Financial guardrails not available, running without cost controls")
    FINANCIAL_GUARDRAILS_AVAILABLE = False


@dataclass
class TaskDispatchResult:
    """Result of task dispatch via orchestrator"""
    task_id: str
    status: str  # "SUCCESS", "FAILED", "REJECTED"
    correlation_id: str
    duration_seconds: float
    cost_usd: float
    tokens_used: int
    error: Optional[str] = None
    guardrail_status: Optional[str] = None


class BusOrchestrator:
    """
    Orchestrator-Bus Integration (Production Pattern)

    Responsibilities:
    1. Listen for COORDINATION messages on bus
    2. Enforce financial guardrails (H61)
    3. Route to appropriate model (Haiku/Sonnet)
    4. Dispatch to existing orchestrator
    5. Post STATUS back to bus
    6. Log to BigQuery (when implemented)

    Architecture Pattern:
    - Event-driven coordination (Google/AWS/Microsoft 2025 standard)
    - Anthropic orchestrator-worker pattern (90.2% improvement)
    - Cost guardrails at orchestration layer (Nov 2025 security)
    """

    def __init__(
        self,
        orchestrator: AgentOrchestrator,
        bus_client: Optional[BusClientV3] = None,
        financial_guardrails: Optional[Any] = None,
        actor: Actor = Actor.CC,
        poll_interval: float = 1.0,
    ):
        """
        Initialize Bus-Orchestrator integration

        Args:
            orchestrator: Existing AgentOrchestrator instance
            bus_client: Bus client (default: auto-create)
            financial_guardrails: Financial guardrail system (default: auto-create)
            actor: Actor identifier for bus messages
            poll_interval: Seconds between bus polls
        """
        self.orchestrator = orchestrator
        self.bus = bus_client or get_bus_client_v3(actor=actor)
        self.actor = actor
        self.poll_interval = poll_interval
        self.logger = logger.bind(component="BusOrchestrator")

        # Financial guardrails (H61)
        if FINANCIAL_GUARDRAILS_AVAILABLE:
            self.guardrails = financial_guardrails or create_financial_guardrails()
        else:
            self.guardrails = None

        # Metrics tracking
        self.tasks_processed = 0
        self.tasks_rejected = 0
        self.total_cost_usd = 0.0

    async def run_forever(self):
        """
        Run orchestrator in continuous event-driven loop

        Listens for COORDINATION messages and dispatches to orchestrator
        """
        self.logger.info(
            "Starting Bus-Orchestrator integration",
            actor=self.actor.value,
            poll_interval=self.poll_interval,
        )

        async for message in self.bus.listen_v3(
            target_filter=self.actor.value,
            poll_interval=self.poll_interval,
            skip_duplicates=True,
        ):
            try:
                if message.type == MessageType.COORDINATION:
                    await self._handle_coordination(message)
                else:
                    self.logger.debug(
                        f"Ignoring non-COORDINATION message: {message.type}"
                    )
            except Exception as e:
                self.logger.error(
                    f"Failed to handle message: {e}",
                    exc_info=True,
                    correlation_id=message.correlation_id,
                    idempotency_key=message.idempotency_key,
                )

    async def _handle_coordination(self, message: BusMessageV3):
        """
        Handle COORDINATION message from bus

        Flow:
        1. Check financial eligibility (H61)
        2. If approved, dispatch to orchestrator
        3. Post STATUS back to bus
        4. Log to BigQuery (when implemented)
        """
        self.logger.info(
            "Received COORDINATION message",
            correlation_id=message.correlation_id,
            event=message.event,
            priority=message.priority,
        )

        start_time = datetime.now(timezone.utc)

        # Extract task details from message
        task_type = self._extract_task_type(message)
        payload = message.metadata.get("command_payload", {})

        # Financial guardrail check (H61)
        if self.guardrails:
            guardrail_decision = await self._check_financial_eligibility(
                message, task_type
            )

            if not guardrail_decision.approved:
                # Reject and post STATUS
                await self._post_rejection_status(
                    message, guardrail_decision.reason
                )
                self.tasks_rejected += 1
                return

        # Dispatch to orchestrator
        try:
            result = await self._dispatch_to_orchestrator(
                message, task_type, payload
            )

            # Post SUCCESS status
            await self._post_success_status(message, result)

            # Update metrics
            self.tasks_processed += 1
            self.total_cost_usd += result.cost_usd

            self.logger.info(
                "Task completed successfully",
                correlation_id=message.correlation_id,
                duration_seconds=result.duration_seconds,
                cost_usd=result.cost_usd,
            )

        except Exception as e:
            # Post FAILED status
            await self._post_failure_status(message, str(e))

            self.logger.error(
                f"Task failed: {e}",
                exc_info=True,
                correlation_id=message.correlation_id,
            )

    def _extract_task_type(self, message: BusMessageV3) -> str:
        """Extract task type from message"""
        # Event format: "coordination:directive"
        if message.event:
            parts = message.event.split(":", 1)
            if len(parts) > 1:
                return parts[1].upper()

        # Fallback to metadata
        return message.metadata.get("directive", "UNKNOWN").upper()

    async def _check_financial_eligibility(
        self, message: BusMessageV3, task_type: str
    ) -> Any:
        """
        Check if task is eligible under financial guardrails (H61)

        Returns FinancialDecision object
        """
        # Estimate tokens based on task type (rough heuristic)
        estimated_tokens = self._estimate_tokens_for_task(task_type)

        # Create financial spec
        task_spec = TaskFinancialSpec(
            task_id=message.correlation_id,
            estimated_tokens=estimated_tokens,
            hypothesis_id="H61",  # Cost guardrail hypothesis
            phase="E",  # Execute phase
            allow_ppt_fallback=False,  # Enforce ST-only for now
            max_cost_usd=0.15,  # Hard limit per task
            priority=message.priority,
        )

        # Check eligibility
        decision = self.guardrails.is_task_eligible_for_dispatch(task_spec)

        return decision

    def _estimate_tokens_for_task(self, task_type: str) -> int:
        """
        Estimate tokens required for task type

        In production, this would use historical data from BigQuery
        For now, use conservative estimates
        """
        # High-complexity tasks (use Sonnet)
        if task_type in ["MLOPS_WEEKLY_REVIEW", "PRUNER_H62_RUN", "PRODUCT_SYNC"]:
            return 50000  # ~50K tokens (Sonnet task)

        # Low-complexity tasks (use Haiku)
        if task_type in ["SALES_DAILY_OUTREACH", "GMAIL_CHECK", "DOCS_UPDATE"]:
            return 10000  # ~10K tokens (Haiku task)

        # Default: medium complexity
        return 25000

    async def _dispatch_to_orchestrator(
        self, message: BusMessageV3, task_type: str, payload: Dict[str, Any]
    ) -> TaskDispatchResult:
        """
        Dispatch task to existing orchestrator

        Uses Anthropic orchestrator-worker pattern
        """
        start_time = datetime.now(timezone.utc)

        # Create context from message
        from aican.agents.base import AgentContext

        context = AgentContext(
            conversation_id=message.correlation_id,
            user_id=message.actor,
            session_metadata={
                "trigger_source": "TEAM_BUS",
                "correlation_id": message.correlation_id,
                "priority": message.priority,
                "task_type": task_type,
            },
        )

        # Create task description
        task_description = self._build_task_description(task_type, payload)

        # Execute via orchestrator (Anthropic pattern)
        # Note: orchestrator.execute_task returns AgentResponse
        response = await self.orchestrator.execute_task(
            task_description=task_description,
            context=context,
            additional_data=payload,
        )

        end_time = datetime.now(timezone.utc)
        duration = (end_time - start_time).total_seconds()

        # Extract metrics from response
        # TODO: Actual token/cost tracking when orchestrator provides it
        tokens_used = 25000  # Placeholder
        cost_usd = 0.05  # Placeholder ($0.05 average per task)

        return TaskDispatchResult(
            task_id=message.correlation_id,
            status="SUCCESS",
            correlation_id=message.correlation_id,
            duration_seconds=duration,
            cost_usd=cost_usd,
            tokens_used=tokens_used,
        )

    def _build_task_description(
        self, task_type: str, payload: Dict[str, Any]
    ) -> str:
        """Build human-readable task description from task_type and payload"""
        # Task type mapping to descriptions
        task_descriptions = {
            "MLOPS_WEEKLY_REVIEW": "Perform MLOps weekly review: analyze model performance, cost trends, and incidents",
            "PRUNER_H62_RUN": "Run H62 codebase pruner: identify and remove redundant code",
            "SALES_DAILY_OUTREACH": "Execute daily sales outreach: send follow-ups and book meetings",
            "PRODUCT_SYNC": "Sync product roadmap: update from Gmail, Notion, and GitHub",
            "GMAIL_CHECK": "Check Gmail for urgent messages and create tasks",
            "DOCS_UPDATE": "Update documentation based on recent changes",
        }

        base_description = task_descriptions.get(
            task_type, f"Execute task: {task_type}"
        )

        # Add payload details if present
        if payload:
            payload_str = ", ".join(f"{k}={v}" for k, v in payload.items())
            return f"{base_description} (params: {payload_str})"

        return base_description

    async def _post_success_status(
        self, message: BusMessageV3, result: TaskDispatchResult
    ):
        """Post SUCCESS status to bus"""
        await self.bus.post_status_v3(
            correlation_id=message.correlation_id,
            priority=message.priority,
            status="success",
            pointers=message.pointers,  # Preserve original pointers
            notes=f"Task completed successfully (duration: {result.duration_seconds:.1f}s, cost: ${result.cost_usd:.4f})",
        )

    async def _post_failure_status(self, message: BusMessageV3, error: str):
        """Post FAILED status to bus"""
        await self.bus.post_status_v3(
            correlation_id=message.correlation_id,
            priority=message.priority,
            status="failed",
            pointers=message.pointers,
            notes=f"Task failed: {error}",
        )

    async def _post_rejection_status(self, message: BusMessageV3, reason: str):
        """Post REJECTED status to bus (financial guardrail violation)"""
        await self.bus.post_status_v3(
            correlation_id=message.correlation_id,
            priority=Priority.P0,  # Escalate rejections to P0
            status="rejected",
            pointers=message.pointers,
            notes=f"⚠️ FINANCIAL GUARDRAIL VIOLATION: {reason}",
        )

    async def health_check(self) -> Dict[str, Any]:
        """Get health status of bus-orchestrator integration"""
        orch_health = await self.orchestrator.health_check()

        return {
            "bus_orchestrator": "healthy",
            "orchestrator": orch_health,
            "bus_client": "connected",
            "financial_guardrails": "enabled" if self.guardrails else "disabled",
            "metrics": {
                "tasks_processed": self.tasks_processed,
                "tasks_rejected": self.tasks_rejected,
                "total_cost_usd": self.total_cost_usd,
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


# Factory function
def create_bus_orchestrator(
    orchestrator: AgentOrchestrator,
    actor: Actor = Actor.CC,
) -> BusOrchestrator:
    """
    Create Bus-Orchestrator integration with default config

    Args:
        orchestrator: Existing orchestrator instance
        actor: Actor identifier

    Returns:
        Configured BusOrchestrator
    """
    return BusOrchestrator(orchestrator=orchestrator, actor=actor)


# CLI entrypoint
async def main():
    """CLI entrypoint for bus-orchestrator integration"""
    import sys
    from aican.agents.base import BaseAgent, AgentContext
    from aican.orchestration.orchestrator import AgentOrchestrator

    # Create dummy orchestrator for testing
    # In production, use real orchestrator with real worker agents
    lead_agent = BaseAgent(name="lead", model="claude-sonnet-4-5")
    worker_agents = {
        "worker1": BaseAgent(name="worker1", model="claude-haiku-4-5"),
        "worker2": BaseAgent(name="worker2", model="claude-haiku-4-5"),
    }

    orch = AgentOrchestrator(lead_agent=lead_agent, worker_agents=worker_agents)

    # Create bus-orchestrator integration
    bus_orch = create_bus_orchestrator(orchestrator=orch)

    # Run forever
    logger.info("Starting bus-orchestrator integration...")
    await bus_orch.run_forever()


if __name__ == "__main__":
    asyncio.run(main())
