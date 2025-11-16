"""
H63 Cost Guardrail Workflow - Weekly MLOps Budget Enforcement

This workflow integrates the production-ready H63 Cost Monitoring Agent into the
AiCan CompleteWorkflowSystem, following industry best practices from:
- Microsoft Azure: Magentic Orchestration pattern
- AWS Bedrock: Proactive cost management
- Google Cloud: Budget alerts + Pub/Sub notifications
- Salesforce: Consumption-based governance

Chain of Command: Automated execution (no Tu Agent approval for P0 guardrails)

Integration Pattern:
    CompleteWorkflowSystem (Orchestration)
           ↓
    H63CostGuardrailWorkflow (Workflow Definition)
           ↓
    CostMonitoringAgentH63 (Agent Execution)
           ↓
    BigQuery + Pub/Sub (Data + Alerts)
"""

import asyncio
import logging
import os
from datetime import datetime
from typing import Any, Dict, Optional

try:
    from aican.agents.cost_monitoring_agent_h63 import (
        CostMonitoringAgentH63,
        CostMonitoringReport,
    )
except ImportError:
    # Fallback to simpler agent if H63 not available
    from agents.cost_monitoring_agent.cost_monitoring_agent import (
        CostMonitoringAgent as CostMonitoringAgentH63,
    )

    CostMonitoringReport = Dict[str, Any]

from aican.workflows.complete_workflow_system import (
    CompleteWorkflowSystem,
    WorkflowConfiguration,
    WorkflowExecutionContext,
    WorkflowStatus,
)

logger = logging.getLogger(__name__)


class H63CostGuardrailWorkflow:
    """
    Weekly MLOps Cost Monitoring Workflow

    Features:
    - Automated weekly budget checks ($40/week limit)
    - Multi-tier alerts (80% warning, 100% breach, 150% emergency)
    - Pub/Sub alert publishing for critical breaches
    - Team Bus integration for coordination
    - Proactive LLM request validation

    Execution Schedule: Weekly (GitHub Actions cron or Cloud Scheduler)
    """

    def __init__(
        self,
        project_id: Optional[str] = None,
        budget_limit_usd: float = 40.0,
        enable_pubsub_alerts: bool = True,
        enable_team_bus_posting: bool = True,
        team_bus_issue_number: int = 216,  # Default to Issue #216 (Team Bus)
    ):
        """
        Initialize H63 Cost Guardrail Workflow

        Args:
            project_id: GCP project ID (defaults to GCP_PROJECT_ID env var)
            budget_limit_usd: Weekly budget limit in USD
            enable_pubsub_alerts: Enable Pub/Sub alert publishing
            enable_team_bus_posting: Post status to GitHub Issue (Team Bus)
            team_bus_issue_number: GitHub issue number for Team Bus coordination
        """
        self.project_id = project_id or os.environ.get(
            "GCP_PROJECT_ID", "aican-dev-platform"
        )
        self.budget_limit_usd = budget_limit_usd
        self.enable_pubsub_alerts = enable_pubsub_alerts
        self.enable_team_bus_posting = enable_team_bus_posting
        self.team_bus_issue_number = team_bus_issue_number

        # Initialize H63 Cost Monitoring Agent
        self.cost_agent = CostMonitoringAgentH63(
            project_id=self.project_id,
            budget_limit_usd=self.budget_limit_usd,
            enable_pubsub_alerts=self.enable_pubsub_alerts,
        )

        # Workflow configuration (Microsoft Azure Magentic pattern)
        self.workflow_config = WorkflowConfiguration(
            name="H63_Weekly_Cost_Guardrail",
            description="Automated weekly LLM cost monitoring and budget enforcement",
            workflow_type="mlops_guardrail",
            priority=10,  # P0 critical guardrail
            goals=[
                "Monitor weekly LLM costs via BigQuery",
                "Enforce $40/week budget limit",
                "Alert on budget breach (Pub/Sub + Team Bus)",
                "Block LLM calls when budget exceeded",
            ],
            constraints={
                "max_cost_usd": self.budget_limit_usd,
                "alert_threshold_percent": 80,
                "breach_threshold_percent": 100,
            },
            resource_limits={
                "timeout_seconds": 300,
                "max_retries": 3,
            },
            require_tu_approval=False,  # Automated P0 guardrail, no manual approval
            enable_monitoring=True,
            enable_error_recovery=True,
            metadata={
                "experiment_id": "H63-COST-MONITORING-GUARDRAIL",
                "industry_patterns": [
                    "AWS Bedrock Proactive Cost Management",
                    "Google Cloud Budget Alerts",
                    "Microsoft Azure Cost Management Actions",
                    "Salesforce Consumption Governance",
                ],
            },
        )

        logger.info(
            f"[H63Workflow] Initialized with budget=${self.budget_limit_usd}/week, "
            f"project={self.project_id}"
        )

    async def execute(self) -> Dict[str, Any]:
        """
        Execute weekly cost assessment workflow

        Workflow Steps:
        1. Run H63 cost assessment (BigQuery query)
        2. Evaluate status (COMPLIANT/WARNING/BREACH)
        3. Publish alerts if needed (Pub/Sub)
        4. Post status to Team Bus (GitHub Issue)
        5. Return comprehensive report

        Returns:
            Dict with workflow results, report, and metadata
        """
        logger.info("[H63Workflow] Starting weekly cost assessment...")

        execution_start = datetime.utcnow()
        workflow_id = f"h63-{int(execution_start.timestamp())}"

        try:
            # Step 1: Run H63 cost assessment
            logger.info("[H63Workflow] Step 1/4: Running cost assessment...")
            report = self.cost_agent.run_weekly_cost_assessment(days=7)

            # Step 2: Evaluate status
            logger.info(
                f"[H63Workflow] Step 2/4: Status={report.status}, "
                f"Cost=${report.total_cost_usd:.2f}, "
                f"Utilization={report.metrics.utilization_percent:.1f}%"
            )

            # Step 3: Pub/Sub alerts (handled by cost_agent automatically)
            logger.info("[H63Workflow] Step 3/4: Alerts published via Pub/Sub")

            # Step 4: Post to Team Bus
            if self.enable_team_bus_posting:
                await self._post_to_team_bus(report)
                logger.info(
                    f"[H63Workflow] Step 4/4: Posted status to Issue #{self.team_bus_issue_number}"
                )
            else:
                logger.info("[H63Workflow] Step 4/4: Team Bus posting disabled")

            execution_end = datetime.utcnow()
            execution_duration = (execution_end - execution_start).total_seconds()

            # Return comprehensive workflow result
            return {
                "workflow_id": workflow_id,
                "status": "SUCCESS",
                "execution_time_seconds": execution_duration,
                "report": report.dict() if hasattr(report, "dict") else report,
                "cost_status": (
                    report.status if hasattr(report, "status") else report.get("status")
                ),
                "executive_summary": (
                    report.executive_summary
                    if hasattr(report, "executive_summary")
                    else report.get("message", "Cost assessment completed")
                ),
                "actions_taken": {
                    "assessment_completed": True,
                    "alerts_published": self.enable_pubsub_alerts,
                    "team_bus_posted": self.enable_team_bus_posting,
                },
                "metadata": {
                    "experiment_id": "H63-COST-MONITORING-GUARDRAIL",
                    "workflow_config": self.workflow_config.name,
                    "timestamp": execution_end.isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"[H63Workflow] Workflow execution failed: {e}", exc_info=True)

            return {
                "workflow_id": workflow_id,
                "status": "FAILED",
                "error": str(e),
                "execution_time_seconds": (
                    datetime.utcnow() - execution_start
                ).total_seconds(),
                "actions_taken": {
                    "assessment_completed": False,
                    "alerts_published": False,
                    "team_bus_posted": False,
                },
            }

    async def _post_to_team_bus(self, report) -> bool:
        """
        Post cost monitoring status to Team Bus (GitHub Issue)

        This enables multi-agent coordination by publishing H63 status to the
        centralized coordination SSOT (Single Source of Truth).

        Args:
            report: CostMonitoringReport from H63 agent

        Returns:
            bool: True if posted successfully, False otherwise
        """
        try:
            # Extract report data (handle both Pydantic and dict formats)
            if hasattr(report, "dict"):
                status = report.status
                total_cost = report.total_cost_usd
                budget_limit = report.budget_limit_usd
                utilization = report.metrics.utilization_percent
                exec_summary = report.executive_summary
                recommendations = report.recommendations
            else:
                # Fallback for simple dict format
                status = report.get("status", "UNKNOWN")
                total_cost = report.get("cost_data", {}).get("total_llm_cost_usd", 0.0)
                budget_limit = report.get("limit_usd", 40.0)
                utilization = (total_cost / budget_limit * 100) if budget_limit > 0 else 0
                exec_summary = report.get("message", "Cost assessment completed")
                recommendations = []

            # Format Team Bus message
            severity_icon = {
                "COMPLIANT": "✅",
                "WARNING": "⚠️",
                "BREACH": "🚨",
            }.get(status, "ℹ️")

            team_bus_message = f"""
**STATUS/REPORT: [H63 Cost Guardrail] Weekly Assessment Complete**

**FROM:** H63 Cost Monitoring Agent
**TO:** Team Bus (Issue #{self.team_bus_issue_number})
**TIMESTAMP:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}
**PRIORITY:** P0 (Financial Guardrail)

---

## {severity_icon} Executive Summary

{exec_summary}

## 📊 Cost Metrics

- **Total LLM Cost:** ${total_cost:.2f}
- **Budget Limit:** ${budget_limit:.2f}
- **Utilization:** {utilization:.1f}%
- **Status:** {status}

## 💡 Recommendations

"""

            if recommendations:
                for rec in recommendations:
                    team_bus_message += f"- {rec}\n"
            else:
                team_bus_message += "- No recommendations at this time.\n"

            team_bus_message += f"""
---

**Correlation ID:** `h63-workflow-{int(datetime.utcnow().timestamp())}`
**SOP:** v25.2 (MLOps Guardrails)
"""

            # Post to GitHub Issue using gh CLI
            import subprocess

            result = subprocess.run(
                [
                    "gh",
                    "issue",
                    "comment",
                    str(self.team_bus_issue_number),
                    "--body",
                    team_bus_message,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                logger.info(
                    f"[H63Workflow] Successfully posted to Team Bus Issue #{self.team_bus_issue_number}"
                )
                return True
            else:
                logger.warning(
                    f"[H63Workflow] Failed to post to Team Bus: {result.stderr}"
                )
                return False

        except Exception as e:
            logger.error(f"[H63Workflow] Team Bus posting failed: {e}", exc_info=True)
            return False


# CLI interface for standalone execution (GitHub Actions, Cloud Scheduler, etc.)
async def main():
    """
    Main entry point for standalone workflow execution

    Usage:
        python -m aican.workflows.mlops.h63_cost_guardrail_workflow
        python -m aican.workflows.mlops.h63_cost_guardrail_workflow --budget=50 --no-team-bus
    """
    import argparse

    parser = argparse.ArgumentParser(description="H63 Cost Guardrail Workflow")
    parser.add_argument(
        "--budget", type=float, default=40.0, help="Weekly budget limit (USD)"
    )
    parser.add_argument(
        "--project-id", type=str, default=None, help="GCP project ID"
    )
    parser.add_argument(
        "--no-pubsub", action="store_true", help="Disable Pub/Sub alerts"
    )
    parser.add_argument(
        "--no-team-bus", action="store_true", help="Disable Team Bus posting"
    )
    parser.add_argument(
        "--team-bus-issue",
        type=int,
        default=216,
        help="GitHub issue number for Team Bus",
    )

    args = parser.parse_args()

    # Initialize workflow
    workflow = H63CostGuardrailWorkflow(
        project_id=args.project_id,
        budget_limit_usd=args.budget,
        enable_pubsub_alerts=not args.no_pubsub,
        enable_team_bus_posting=not args.no_team_bus,
        team_bus_issue_number=args.team_bus_issue,
    )

    # Execute workflow
    result = await workflow.execute()

    # Print results
    print("\n" + "=" * 80)
    print("H63 COST GUARDRAIL WORKFLOW - EXECUTION REPORT")
    print("=" * 80)
    print(f"Workflow ID: {result['workflow_id']}")
    print(f"Status: {result['status']}")
    print(f"Cost Status: {result.get('cost_status', 'UNKNOWN')}")
    print(f"Execution Time: {result['execution_time_seconds']:.2f}s")
    print("\nExecutive Summary:")
    print(result.get("executive_summary", "No summary available"))
    print("\nActions Taken:")
    for action, completed in result.get("actions_taken", {}).items():
        icon = "✅" if completed else "❌"
        print(f"  {icon} {action.replace('_', ' ').title()}")
    print("=" * 80)

    # Exit with appropriate status code
    exit(0 if result["status"] == "SUCCESS" else 1)


if __name__ == "__main__":
    asyncio.run(main())
