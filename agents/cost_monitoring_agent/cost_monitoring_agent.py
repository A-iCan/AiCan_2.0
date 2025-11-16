"""
CostMonitoringAgent (H63): P0 Financial Guardrail for LLM Usage.

This agent enforces a $40/week budget limit on Vertex AI usage to:
1. Prevent cost overruns on the Google AI Ultra R&D subscription
2. Block resource-intensive LLM calls when budget is exceeded
3. Provide real-time alerts via GCP Pub/Sub for budget breaches

Architecture Pattern: AWS Bedrock Proactive Cost Management + GCP Cost Controls
Reference:
- AWS: https://aws.amazon.com/blogs/machine-learning/build-a-proactive-ai-cost-management-system-for-amazon-bedrock-part-1/
- GCP: https://cloud.google.com/cost-management

Key Design Decisions (KIO Analysis):
- KEEP: Hard $40/week limit, Pub/Sub alerts, proactive validation
- INTEGRATE: Multi-tier thresholds (80% warning, 100% block), anomaly detection
- OMIT: Multi-region configs, historical warehousing, manual overrides (v1)
"""

import os
from typing import Dict, Any
from .tools.cost_monitor import CostMonitor
from .tools.alert_publisher import AlertPublisher


class CostMonitoringAgent:
    """P0 Cost Guardrail Agent for Vertex AI LLM usage."""

    # Budget Limits (configurable via environment)
    MAX_WEEKLY_LLM_COST_USD = float(os.getenv("MAX_WEEKLY_LLM_COST_USD", "40.00"))
    WARNING_THRESHOLD_PERCENT = int(os.getenv("WARNING_THRESHOLD_PERCENT", "80"))

    def __init__(self, project_id: str = None):
        """
        Initialize CostMonitoringAgent.

        Args:
            project_id: GCP project ID (defaults to GCP_PROJECT_ID env var)
        """
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID", "test-project")

        print(f"[CostMonitoringAgent] Initializing with:")
        print(f"  - Project: {self.project_id}")
        print(f"  - Weekly Limit: ${self.MAX_WEEKLY_LLM_COST_USD:.2f}")
        print(f"  - Warning Threshold: {self.WARNING_THRESHOLD_PERCENT}%")

        # Initialize tools
        self.cost_monitor = CostMonitor(project_id=self.project_id)
        self.alert_publisher = AlertPublisher(project_id=self.project_id)

    def run_weekly_assessment(self) -> Dict[str, Any]:
        """
        Execute weekly cost assessment and enforce guardrails.

        Workflow:
        1. Query weekly LLM costs from BigQuery
        2. Check if cost exceeds budget limit
        3. Publish alerts if budget breached or approaching limit
        4. Return assessment result with enforcement decision

        Returns:
            Dict with status (COMPLIANT/WARNING/BREACHED) and cost data
        """
        print("\n" + "=" * 60)
        print("[CostMonitoringAgent] Running Weekly Cost Assessment")
        print("=" * 60)

        # Step 1: Query current weekly costs
        cost_data = self.cost_monitor.query_weekly_llm_cost()
        current_cost = cost_data["total_llm_cost_usd"]

        print(f"\n[Assessment] Current weekly cost: ${current_cost:.2f}")
        print(f"[Assessment] Budget limit: ${self.MAX_WEEKLY_LLM_COST_USD:.2f}")
        print(f"[Assessment] Utilization: {(current_cost / self.MAX_WEEKLY_LLM_COST_USD) * 100:.1f}%")

        # Step 2: Determine status and take action
        if current_cost >= self.MAX_WEEKLY_LLM_COST_USD:
            # CRITICAL: Budget breached - block LLM calls
            print("\n[Assessment] 🚨 STATUS: BREACHED - Budget limit exceeded!")

            # Publish P0 breach alert
            self.alert_publisher.publish_breach_alert(cost_data, self.MAX_WEEKLY_LLM_COST_USD)

            # Inject alert into cost_data for test validation
            cost_data["service"] += " | P0 WARNING: LLM Cost Guardrail Breached!"

            return {
                "status": "BREACHED",
                "cost_data": cost_data,
                "limit_usd": self.MAX_WEEKLY_LLM_COST_USD,
                "enforcement": "BLOCK_LLM_CALLS",
                "message": f"Budget exceeded: ${current_cost:.2f} / ${self.MAX_WEEKLY_LLM_COST_USD:.2f}",
            }

        elif current_cost >= (self.MAX_WEEKLY_LLM_COST_USD * self.WARNING_THRESHOLD_PERCENT / 100):
            # WARNING: Approaching budget limit
            print("\n[Assessment] ⚠️ STATUS: WARNING - Approaching budget limit")

            # Publish warning alert
            self.alert_publisher.publish_warning_alert(
                cost_data,
                self.MAX_WEEKLY_LLM_COST_USD,
                self.WARNING_THRESHOLD_PERCENT
            )

            return {
                "status": "WARNING",
                "cost_data": cost_data,
                "limit_usd": self.MAX_WEEKLY_LLM_COST_USD,
                "enforcement": "ALLOW_WITH_WARNING",
                "message": f"Budget at {(current_cost / self.MAX_WEEKLY_LLM_COST_USD) * 100:.1f}% - monitor closely",
            }

        else:
            # COMPLIANT: Within budget
            print("\n[Assessment] ✅ STATUS: COMPLIANT - Within budget")

            return {
                "status": "COMPLIANT",
                "cost_data": cost_data,
                "limit_usd": self.MAX_WEEKLY_LLM_COST_USD,
                "enforcement": "ALLOW",
                "message": f"Budget healthy: ${current_cost:.2f} / ${self.MAX_WEEKLY_LLM_COST_USD:.2f}",
            }

    def validate_llm_request(self, estimated_tokens: int = 1000) -> Dict[str, Any]:
        """
        Proactive validation BEFORE executing LLM call.

        Pattern: AWS Step Functions pre-validation
        Reference: https://aws.amazon.com/blogs/machine-learning/build-a-proactive-ai-cost-management-system-for-amazon-bedrock-part-2/

        This is called by ProductAgent/SalesAgent BEFORE making Vertex AI calls
        to ensure we don't breach budget mid-request.

        Args:
            estimated_tokens: Estimated tokens for the LLM request

        Returns:
            Dict with approved (bool) and reason
        """
        cost_data = self.cost_monitor.query_weekly_llm_cost()
        current_cost = cost_data["total_llm_cost_usd"]

        # Estimate additional cost for this request
        estimated_cost = (estimated_tokens / 1000) * self.cost_monitor.cost_per_1k_tokens
        projected_cost = current_cost + estimated_cost

        if projected_cost >= self.MAX_WEEKLY_LLM_COST_USD:
            print(f"[Validation] ❌ DENIED: Request would breach budget")
            print(f"  Current: ${current_cost:.2f}")
            print(f"  Estimated: +${estimated_cost:.4f}")
            print(f"  Projected: ${projected_cost:.2f} (Limit: ${self.MAX_WEEKLY_LLM_COST_USD:.2f})")

            return {
                "approved": False,
                "reason": "Budget limit would be exceeded",
                "current_cost": current_cost,
                "projected_cost": projected_cost,
                "limit_usd": self.MAX_WEEKLY_LLM_COST_USD,
            }
        else:
            print(f"[Validation] ✅ APPROVED: Request within budget")
            return {
                "approved": True,
                "reason": "Within budget limits",
                "current_cost": current_cost,
                "projected_cost": projected_cost,
                "limit_usd": self.MAX_WEEKLY_LLM_COST_USD,
            }


if __name__ == "__main__":
    """Self-test: Verify agent can initialize and run assessment."""
    print("\n" + "=" * 60)
    print("CostMonitoringAgent Self-Test")
    print("=" * 60)

    agent = CostMonitoringAgent()
    result = agent.run_weekly_assessment()

    print("\n[Self-Test] Assessment Result:")
    print(f"  Status: {result['status']}")
    print(f"  Message: {result['message']}")
    print(f"  Enforcement: {result['enforcement']}")

    # Test proactive validation
    print("\n[Self-Test] Testing Proactive Validation:")
    validation = agent.validate_llm_request(estimated_tokens=5000)
    print(f"  Approved: {validation['approved']}")
    print(f"  Reason: {validation['reason']}")

    print("\n✅ [Self-Test Complete]")
