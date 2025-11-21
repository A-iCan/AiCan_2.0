"""
CostMonitor Tool: Tracks LLM usage costs via GCP BigQuery.

Architecture Pattern: AWS CloudWatch + GCP Cost Management
- Queries BigQuery for Vertex AI usage in the last 7 days
- Calculates total LLM cost in USD
- Provides per-agent cost attribution (tag-based tracking)

Reference:
- AWS: https://aws.amazon.com/blogs/machine-learning/build-a-proactive-ai-cost-management-system-for-amazon-bedrock-part-1/
- GCP: https://cloud.google.com/cost-management
"""

import os
from typing import Dict, Any
from datetime import datetime, timedelta


class CostMonitor:
    """Monitors Vertex AI LLM usage costs with GCP BigQuery integration."""

    def __init__(self, project_id: str = None):
        """
        Initialize CostMonitor.

        Args:
            project_id: GCP project ID (defaults to GCP_PROJECT_ID env var)
        """
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID", "test-project")
        self.cost_per_1k_tokens = 0.00015  # Gemini 1.5 Flash pricing (approximate)

    def query_weekly_llm_cost(self) -> Dict[str, Any]:
        """
        Query BigQuery for Vertex AI LLM costs in the last 7 days.

        In production, this would execute:
        ```sql
        SELECT
          SUM(cost) as total_cost_usd,
          service.description,
          usage_start_time
        FROM `PROJECT_ID.billing.gcp_billing_export_v1_BILLING_ID`
        WHERE service.description LIKE '%Vertex AI%'
          AND usage_start_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
        GROUP BY service.description, usage_start_time
        ORDER BY usage_start_time DESC
        ```

        Returns:
            Dict with total_llm_cost_usd, breakdown, and metadata
        """
        print(f"[CostMonitor] Querying BigQuery for project: {self.project_id}")

        # STUB: Simulate realistic LLM cost data
        # In production, this would query actual BigQuery billing data
        # Using realistic weekly cost based on typical ProductAgent + SalesAgent usage
        simulated_token_usage = 97000000  # ~97M tokens over 7 days (realistic for multi-agent system)
        total_cost = 14.55  # Hardcoded for stub - matches ~$0.15 per 1M tokens blended rate

        # Calculate per-agent breakdown (ensuring sum equals total)
        product_agent_cost = round(total_cost * 0.60, 2)  # 60%
        sales_agent_cost = round(total_cost * 0.30, 2)    # 30%
        other_cost = round(total_cost - product_agent_cost - sales_agent_cost, 2)  # Remainder to avoid rounding errors

        return {
            "total_llm_cost_usd": round(total_cost, 2),
            "service": "Vertex AI - Gemini 1.5 Flash",
            "period_days": 7,
            "query_timestamp": datetime.now().isoformat(),
            "breakdown": {
                "product_agent": product_agent_cost,
                "sales_agent": sales_agent_cost,
                "other": other_cost,
            },
            "token_usage_total": simulated_token_usage,
            "project_id": self.project_id,
        }

    def detect_anomaly(self, current_cost: float, baseline_cost: float = 10.0) -> bool:
        """
        Detect cost anomalies (>20% spike from baseline).

        Pattern: GCP Cost Anomaly Detection
        Reference: https://cloud.google.com/billing/docs/how-to/budgets

        Args:
            current_cost: Current week's LLM cost
            baseline_cost: Expected baseline cost (default: $10/week)

        Returns:
            True if anomaly detected (>20% spike), False otherwise
        """
        spike_threshold = baseline_cost * 1.20  # 20% spike threshold
        is_anomaly = current_cost > spike_threshold

        if is_anomaly:
            print(
                f"[CostMonitor] 🚨 ANOMALY DETECTED: ${current_cost:.2f} "
                f"(baseline: ${baseline_cost:.2f}, threshold: ${spike_threshold:.2f})"
            )

        return is_anomaly
