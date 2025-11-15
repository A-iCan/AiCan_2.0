"""
Sales Agent: AI-powered sales workflow orchestrator.

This agent coordinates CRM operations and lead scoring to automate sales workflows.
It implements the BaseAgent protocol with async operations.

Workflow:
1. INITIALIZE: Set up tools and context
2. PLAN: Analyze lead and determine actions (get lead data, score, prioritize)
3. ACT: Execute planned actions using tools
4. REFLECT: Evaluate outcomes and adjust strategy
5. TERMINATE: Complete when objective achieved or max iterations reached
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import structlog
from pydantic import BaseModel

from agents.base import (
    AgentContext,
    BaseAgent,
    Message,
    Tool,
    ToolInvocation,
)
from agents.sales_agent.tools.crm_connector import (
    ActivityType,
    CRMConnector,
    Lead,
    LeadStatus,
)
from agents.sales_agent.tools.lead_scorer import LeadScore, LeadScorer

logger = structlog.get_logger(__name__)


class SalesAgentConfig(BaseModel):
    """Configuration for Sales Agent."""

    crm_api_key: Optional[str] = None
    auto_score_leads: bool = True
    auto_log_activities: bool = True
    max_iterations: int = 5


class SalesAgent(BaseAgent):
    """
    Production-grade sales agent with CRM integration and lead scoring.

    Capabilities:
    - Fetch and analyze leads from CRM
    - Score leads using multi-factor algorithm
    - Log activities and update lead status
    - Generate personalized recommendations
    - Orchestrate complex sales workflows
    """

    def __init__(self, config: Optional[SalesAgentConfig] = None):
        """Initialize Sales Agent."""
        super().__init__(name="sales_agent")
        self.config = config or SalesAgentConfig()

        # Initialize tools
        self.crm = CRMConnector(api_key=self.config.crm_api_key)
        self.scorer = LeadScorer()

        # Agent state
        self.current_lead: Optional[Lead] = None
        self.current_score: Optional[LeadScore] = None

        logger.info("sales_agent_initialized", config=self.config.model_dump())

    async def initialize(self, ctx: AgentContext, input: Message) -> None:
        """
        Initialize agent for a task.

        Args:
            ctx: Agent execution context
            input: Initial user message/task
        """
        logger.info("sales_agent_initialize", run_id=ctx.run_id, task_id=ctx.task_id)

        # Parse input message to extract lead_id if provided
        if "lead_id" in input.metadata:
            lead_id = input.metadata["lead_id"]
            ctx.scratchpad["lead_id"] = lead_id
            logger.info("lead_id_extracted", lead_id=lead_id)

        ctx.scratchpad["iteration"] = 0
        ctx.scratchpad["actions_completed"] = []

    async def plan(self, ctx: AgentContext, history: List[Message]) -> List[ToolInvocation]:
        """
        Plan next actions based on current state and history.

        Standard workflow:
        1. If no lead data: fetch from CRM
        2. If lead fetched but not scored: score the lead
        3. If scored: log activity and update status

        Args:
            ctx: Agent context
            history: Message history

        Returns:
            List of tool invocations to execute
        """
        logger.info("sales_agent_plan", iteration=ctx.scratchpad.get("iteration", 0))

        actions: List[ToolInvocation] = []
        completed = set(ctx.scratchpad.get("actions_completed", []))

        # Action 1: Fetch lead data if not already done
        if "fetch_lead" not in completed:
            lead_id = ctx.scratchpad.get("lead_id")
            if lead_id:
                actions.append(
                    ToolInvocation(
                        name="crm_connector",
                        args={"action": "get_lead", "lead_id": lead_id},
                        idempotency_key=f"fetch_{lead_id}",
                    )
                )
                logger.info("planned_action", action="fetch_lead", lead_id=lead_id)

        # Action 2: Score lead if fetched but not scored
        if "fetch_lead" in completed and "score_lead" not in completed:
            if self.current_lead:
                actions.append(
                    ToolInvocation(
                        name="lead_scorer",
                        args={"lead": self.current_lead.model_dump()},
                        idempotency_key=f"score_{self.current_lead.id}",
                    )
                )
                logger.info("planned_action", action="score_lead", lead_id=self.current_lead.id)

        # Action 3: Log activity based on score
        if "score_lead" in completed and "log_activity" not in completed:
            if self.current_score and self.current_lead:
                actions.append(
                    ToolInvocation(
                        name="crm_connector",
                        args={
                            "action": "log_activity",
                            "lead_id": self.current_lead.id,
                            "activity_type": "note",
                            "subject": f"AI Lead Analysis - Score: {self.current_score.total_score}",
                            "description": self.current_score.recommended_action,
                            "metadata": {
                                "score": self.current_score.total_score,
                                "grade": self.current_score.grade,
                                "priority": self.current_score.priority.value,
                            },
                        },
                        idempotency_key=f"log_{self.current_lead.id}_{ctx.run_id}",
                    )
                )
                logger.info("planned_action", action="log_activity", lead_id=self.current_lead.id)

        return actions

    async def act(
        self,
        ctx: AgentContext,
        tool_invocations: List[ToolInvocation],
        tool_registry: Dict[str, Tool],
    ) -> List[Message]:
        """
        Execute planned tool invocations.

        Args:
            ctx: Agent context
            tool_invocations: List of tools to invoke
            tool_registry: Available tools

        Returns:
            Messages with tool results
        """
        logger.info("sales_agent_act", num_invocations=len(tool_invocations))

        results: List[Message] = []

        for invocation in tool_invocations:
            tool = tool_registry.get(invocation.name)
            if not tool:
                error_msg = f"Tool not found: {invocation.name}"
                logger.error("tool_not_found", tool_name=invocation.name)
                results.append(Message(role="system", content=error_msg))
                continue

            try:
                # Validate and execute tool
                tool.validate(invocation.args)
                result = await tool(ctx, **invocation.args)

                # Process result based on tool
                if invocation.name == "crm_connector":
                    await self._handle_crm_result(ctx, invocation.args, result)
                elif invocation.name == "lead_scorer":
                    await self._handle_scorer_result(ctx, result)

                # Create result message
                results.append(
                    Message(
                        role="tool",
                        content=str(result),
                        metadata={"tool": invocation.name, "success": result.get("success", False)},
                    )
                )

            except Exception as e:
                logger.error("tool_execution_error", tool=invocation.name, error=str(e))
                results.append(
                    Message(
                        role="system",
                        content=f"Tool execution failed: {e}",
                        metadata={"tool": invocation.name, "error": str(e)},
                    )
                )

        return results

    async def _handle_crm_result(
        self, ctx: AgentContext, args: Dict[str, Any], result: Dict[str, Any]
    ) -> None:
        """Process CRM connector results."""
        action = args.get("action")

        if action == "get_lead" and result.get("success"):
            lead_data = result.get("lead")
            if lead_data:
                self.current_lead = Lead(**lead_data)
                ctx.scratchpad["actions_completed"].append("fetch_lead")
                logger.info("lead_fetched", lead_id=self.current_lead.id)

        elif action == "log_activity" and result.get("success"):
            ctx.scratchpad["actions_completed"].append("log_activity")
            logger.info("activity_logged")

    async def _handle_scorer_result(self, ctx: AgentContext, result: Dict[str, Any]) -> None:
        """Process lead scorer results."""
        if result.get("success"):
            score_data = result.get("score")
            if score_data:
                self.current_score = LeadScore(**score_data)
                ctx.scratchpad["actions_completed"].append("score_lead")
                logger.info(
                    "lead_scored",
                    score=self.current_score.total_score,
                    grade=self.current_score.grade,
                )

    async def reflect(self, ctx: AgentContext, history: List[Message]) -> Optional[Message]:
        """
        Reflect on progress and generate insights.

        Args:
            ctx: Agent context
            history: Message history

        Returns:
            Optional reflection message
        """
        completed = ctx.scratchpad.get("actions_completed", [])

        if self.current_score and "reflection_generated" not in completed:
            reflection = (
                f"Lead Analysis Complete:\n"
                f"- Lead: {self.current_lead.name if self.current_lead else 'Unknown'}\n"
                f"- Score: {self.current_score.total_score}/100 (Grade: {self.current_score.grade})\n"
                f"- Priority: {self.current_score.priority.value.upper()}\n"
                f"- Recommended Action: {self.current_score.recommended_action}\n\n"
                f"Score Breakdown:\n"
            )

            for name, component in self.current_score.components.items():
                weighted = component.score * component.weight
                reflection += (
                    f"  • {name.capitalize()}: {component.score:.1f} "
                    f"(weighted: {weighted:.1f}) - {component.rationale}\n"
                )

            ctx.scratchpad["actions_completed"].append("reflection_generated")
            logger.info("reflection_generated")

            return Message(role="assistant", content=reflection)

        return None

    def should_terminate(self, ctx: AgentContext, history: List[Message]) -> bool:
        """
        Determine if agent should terminate.

        Terminates when:
        - All standard actions completed (fetch, score, log, reflect)
        - Max iterations reached
        - Error encountered

        Args:
            ctx: Agent context
            history: Message history

        Returns:
            True if should terminate
        """
        completed = set(ctx.scratchpad.get("actions_completed", []))
        required_actions = {"fetch_lead", "score_lead", "log_activity", "reflection_generated"}

        # Check if all actions completed
        if required_actions.issubset(completed):
            logger.info("agent_terminating", reason="all_actions_completed")
            return True

        # Check iteration limit
        iteration = ctx.scratchpad.get("iteration", 0)
        if iteration >= self.config.max_iterations:
            logger.warning("agent_terminating", reason="max_iterations_reached")
            return True

        # Check for errors
        for msg in history[-3:]:  # Check recent messages
            if msg.role == "system" and "error" in msg.content.lower():
                logger.warning("agent_terminating", reason="error_detected")
                return True

        ctx.scratchpad["iteration"] = iteration + 1
        return False

    async def cleanup(self) -> None:
        """Cleanup resources."""
        await self.crm.close()
        logger.info("sales_agent_cleanup_complete")


# ============================================================================
# Self-Test
# ============================================================================


async def _self_test():
    """Test SalesAgent workflow."""
    logger.info("sales_agent_self_test_start")

    agent = SalesAgent()

    try:
        # Create test context
        ctx = AgentContext(run_id="test_run", task_id="test_task")

        # Create initial message with lead_id
        input_msg = Message(
            role="user",
            content="Analyze lead_123 and provide recommendations",
            metadata={"lead_id": "lead_123"},
        )

        # Tool registry
        tool_registry: Dict[str, Tool] = {
            "crm_connector": agent.crm,
            "lead_scorer": agent.scorer,
        }

        # Run agent
        print("\n[Running Sales Agent Workflow]")
        history = await agent.run(ctx, input_msg, tool_registry, max_iters=5)

        # Verify results
        assert agent.current_lead is not None, "Lead should be fetched"
        assert agent.current_score is not None, "Lead should be scored"

        print("\n[✅ Sales Agent Workflow Complete]")
        print(f"Lead: {agent.current_lead.name}")
        print(f"Score: {agent.current_score.total_score}/100")
        print(f"Grade: {agent.current_score.grade}")
        print(f"Priority: {agent.current_score.priority.value}")
        print(f"\nMessages exchanged: {len(history)}")

        logger.info("sales_agent_self_test_passed")

    except Exception as e:
        print(f"\n[❌ Test Failed]: {e}")
        logger.error("sales_agent_self_test_failed", error=str(e))
        raise
    finally:
        await agent.cleanup()


if __name__ == "__main__":
    import asyncio

    asyncio.run(_self_test())
