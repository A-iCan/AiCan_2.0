"""
SalesAgent: Production-grade AI sales automation agent.

Architecture:
- Async workflow orchestration
- Multi-tool coordination (CRM, Scoring, Email Generation)
- Plan-Act-Reflect loop (from BaseAgent pattern)
- Error handling and logging
"""

from typing import Dict, List, Any, Optional
from datetime import datetime

from agents.base import BaseAgent, AgentContext, Message, ToolInvocation, Tool
from .tools import CRMConnector, LeadScorer, EmailGenerator


class SalesAgent(BaseAgent):
    """
    Production-grade sales automation agent.

    Workflow:
    1. Initialize: Fetch high-priority leads from CRM
    2. Plan: Determine which leads to process
    3. Act: Score leads → Generate emails → Log activities
    4. Reflect: Assess outcomes and adjust strategy
    5. Terminate: When all leads processed or max iterations reached
    """

    def __init__(
        self,
        name: str = "SalesAgent",
        crm_endpoint: str = None,
        scorer_model: str = None,
        email_model: str = None
    ):
        """
        Initialize Sales Agent.

        Args:
            name: Agent name
            crm_endpoint: CRM API endpoint (stub mode if None)
            scorer_model: Lead scoring model ID (rule-based if None)
            email_model: Email generation model ID (template-based if None)
        """
        super().__init__(name)

        self.crm = CRMConnector(api_endpoint=crm_endpoint)
        self.scorer = LeadScorer(model_id=scorer_model)
        self.email_gen = EmailGenerator(model_id=email_model)

        self.processed_leads: List[str] = []
        self.results: List[Dict[str, Any]] = []

        print(f"[{self.name}] Initialized with production-grade tools")

    async def initialize(self, ctx: AgentContext, input: Message) -> None:
        """
        Initialize agent for a sales workflow run.

        Args:
            ctx: Agent execution context
            input: Initial message/task
        """
        ctx.scratchpad["task"] = input.content
        ctx.scratchpad["start_time"] = datetime.utcnow().isoformat()
        ctx.scratchpad["leads_to_process"] = []
        ctx.scratchpad["current_lead_index"] = 0

        print(f"[{self.name}] Task: {input.content}")

        # Fetch high-priority leads
        leads = await self.crm.get_high_priority_leads(limit=10)
        ctx.scratchpad["leads_to_process"] = leads

        print(f"[{self.name}] Fetched {len(leads)} high-priority leads")

    async def plan(self, ctx: AgentContext, history: List[Message]) -> List[ToolInvocation]:
        """
        Plan next actions based on current state.

        Returns:
            List of tool invocations to execute
        """
        leads = ctx.scratchpad.get("leads_to_process", [])
        current_idx = ctx.scratchpad.get("current_lead_index", 0)

        if current_idx >= len(leads):
            # No more leads to process
            return []

        # Process next lead
        lead = leads[current_idx]

        # Return plan: score lead, generate email, log activity
        # In this implementation, we handle it directly in act()
        # This is a simplified version; production would use actual tool registry
        return [
            ToolInvocation(
                name="process_lead",
                args={"lead_id": lead["id"]},
                timeout_seconds=30
            )
        ]

    async def act(
        self,
        ctx: AgentContext,
        tool_invocations: List[ToolInvocation],
        tool_registry: Dict[str, Tool],
    ) -> List[Message]:
        """
        Execute planned actions.

        Returns:
            Messages describing action outcomes
        """
        if not tool_invocations:
            return [Message(
                role="agent",
                content="No actions to execute",
                metadata={"status": "idle"}
            )]

        leads = ctx.scratchpad.get("leads_to_process", [])
        current_idx = ctx.scratchpad.get("current_lead_index", 0)
        lead = leads[current_idx]

        print(f"\n[{self.name}] Processing Lead {current_idx + 1}/{len(leads)}: {lead['name']}")

        try:
            # Step 1: Score the lead
            print(f"  → Scoring lead...")
            score_result = await self.scorer.score_lead(lead)
            print(f"  ✓ Score: {score_result['score']:.3f} ({score_result['priority']})")

            # Step 2: Generate personalized email
            print(f"  → Generating email...")
            email = await self.email_gen.draft_email(lead, score_result)
            print(f"  ✓ Email: {email['subject']}")

            # Step 3: Log activity to CRM
            print(f"  → Logging activity...")
            await self.crm.log_activity(
                lead["id"],
                "email_drafted",
                {
                    "subject": email["subject"],
                    "template": email["template_used"],
                    "score": score_result["score"],
                    "priority": score_result["priority"]
                }
            )
            print(f"  ✓ Activity logged")

            # Store result
            result = {
                "lead_id": lead["id"],
                "lead_name": lead["name"],
                "score": score_result["score"],
                "priority": score_result["priority"],
                "email_subject": email["subject"],
                "email_template": email["template_used"],
                "processed_at": datetime.utcnow().isoformat(),
            }
            self.results.append(result)
            self.processed_leads.append(lead["id"])

            # Move to next lead
            ctx.scratchpad["current_lead_index"] = current_idx + 1

            return [Message(
                role="agent",
                content=f"Processed lead: {lead['name']} (Score: {score_result['score']:.3f}, Priority: {score_result['priority']})",
                metadata=result
            )]

        except Exception as e:
            error_msg = f"Error processing lead {lead['id']}: {str(e)}"
            print(f"  ✗ {error_msg}")

            return [Message(
                role="agent",
                content=error_msg,
                metadata={"error": str(e), "lead_id": lead["id"]}
            )]

    async def reflect(self, ctx: AgentContext, history: List[Message]) -> Optional[Message]:
        """
        Reflect on recent actions and adjust strategy.

        Returns:
            Reflection message if adjustments needed
        """
        # Simple reflection: track success rate
        total_processed = len(self.processed_leads)

        if total_processed > 0 and total_processed % 5 == 0:
            high_priority_count = sum(
                1 for r in self.results if r["priority"] == "HIGH"
            )
            return Message(
                role="agent",
                content=f"Reflection: Processed {total_processed} leads, {high_priority_count} high-priority",
                metadata={"total": total_processed, "high_priority": high_priority_count}
            )

        return None

    def should_terminate(self, ctx: AgentContext, history: List[Message]) -> bool:
        """
        Determine if workflow should terminate.

        Returns:
            True if all leads processed or error threshold exceeded
        """
        leads = ctx.scratchpad.get("leads_to_process", [])
        current_idx = ctx.scratchpad.get("current_lead_index", 0)

        # Terminate if all leads processed
        if current_idx >= len(leads):
            print(f"\n[{self.name}] ✓ All leads processed")
            return True

        # Terminate if too many errors
        error_count = sum(1 for msg in history if "error" in msg.metadata)
        if error_count > len(leads) * 0.5:  # More than 50% errors
            print(f"\n[{self.name}] ✗ Error threshold exceeded ({error_count} errors)")
            return True

        return False

    async def run_workflow(
        self,
        task: str = "Process high-priority leads",
        max_iterations: int = 20
    ) -> Dict[str, Any]:
        """
        Simplified workflow runner for testing/demo.

        Args:
            task: Task description
            max_iterations: Max iterations before forced termination

        Returns:
            Workflow summary with results
        """
        print(f"\n{'='*70}")
        print(f"[{self.name}] Starting Sales Workflow")
        print(f"{'='*70}\n")

        # Create context and input
        ctx = AgentContext(
            run_id=f"run_{datetime.utcnow().timestamp()}",
            task_id="sales_workflow",
            scratchpad={}
        )
        input_msg = Message(role="user", content=task)

        # Run agent loop
        history = await self.run(ctx, input_msg, tool_registry={}, max_iters=max_iterations)

        # Generate summary
        end_time = datetime.utcnow().isoformat()
        summary = {
            "status": "completed",
            "start_time": ctx.scratchpad.get("start_time"),
            "end_time": end_time,
            "leads_processed": len(self.processed_leads),
            "total_leads": len(ctx.scratchpad.get("leads_to_process", [])),
            "results": self.results,
            "iterations": len(history),
            "messages": [{"role": msg.role, "content": msg.content} for msg in history]
        }

        print(f"\n{'='*70}")
        print(f"[{self.name}] Workflow Complete")
        print(f"{'='*70}")
        print(f"Leads Processed: {summary['leads_processed']}/{summary['total_leads']}")
        print(f"Iterations: {summary['iterations']}")

        # Print results summary
        if self.results:
            print(f"\nResults Summary:")
            for result in self.results:
                print(f"  • {result['lead_name']}: {result['priority']} (Score: {result['score']:.3f})")
                print(f"    Email: {result['email_subject']}")

        return summary


if __name__ == "__main__":
    import asyncio

    async def test_sales_agent():
        """Self-test for SalesAgent."""
        print("=== [SalesAgent Self-Test] ===\n")

        # Create agent in stub mode
        agent = SalesAgent()

        # Run workflow
        summary = await agent.run_workflow(
            task="Process and qualify high-priority leads",
            max_iterations=15
        )

        # Validate results
        print("\n=== Validation ===")
        assert summary["leads_processed"] > 0, "No leads processed!"
        assert len(summary["results"]) > 0, "No results generated!"

        print(f"✓ Processed {summary['leads_processed']} leads")
        print(f"✓ Generated {len(summary['results'])} email drafts")
        print("\n=== [SalesAgent Self-Test Complete] ===")

    asyncio.run(test_sales_agent())
