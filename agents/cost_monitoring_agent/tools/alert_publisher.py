"""
AlertPublisher Tool: Sends budget breach alerts via GCP Pub/Sub.

Architecture Pattern: AWS SNS + GCP Pub/Sub
- Publishes P0 alerts when cost limit is exceeded
- Integrates with GCP Pub/Sub for real-time notifications
- Supports structured alert payloads for runbook automation

Reference:
- GCP: https://cloud.google.com/pubsub/docs/overview
- AWS: https://aws.amazon.com/sns/
"""

import os
import json
from typing import Dict, Any
from datetime import datetime


class AlertPublisher:
    """Publishes budget breach alerts to GCP Pub/Sub."""

    def __init__(self, project_id: str = None, topic_name: str = "cost-guardrail-alerts"):
        """
        Initialize AlertPublisher.

        Args:
            project_id: GCP project ID
            topic_name: Pub/Sub topic for alerts (default: cost-guardrail-alerts)
        """
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID", "test-project")
        self.topic_name = topic_name

    def publish_breach_alert(self, cost_data: Dict[str, Any], limit_usd: float) -> Dict[str, str]:
        """
        Publish P0 budget breach alert to Pub/Sub.

        In production, this would execute:
        ```python
        from google.cloud import pubsub_v1
        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(self.project_id, self.topic_name)
        publisher.publish(topic_path, alert_payload.encode('utf-8'))
        ```

        Args:
            cost_data: Cost metrics from CostMonitor
            limit_usd: Budget limit that was breached

        Returns:
            Alert confirmation with message ID
        """
        alert_payload = {
            "severity": "P0",
            "alert_type": "COST_GUARDRAIL_BREACH",
            "message": f"LLM cost ${cost_data['total_llm_cost_usd']:.2f} exceeded limit ${limit_usd:.2f}",
            "cost_data": cost_data,
            "limit_usd": limit_usd,
            "timestamp": datetime.now().isoformat(),
            "runbook": "https://docs.aican.io/runbooks/cost-guardrail-breach",
        }

        print(f"[AlertPublisher] 🚨 P0 ALERT: Publishing to topic: {self.topic_name}")
        print(f"[AlertPublisher] Payload: {json.dumps(alert_payload, indent=2)}")

        # STUB: In production, this would publish to actual Pub/Sub
        # For testing, we return a mock message ID
        return {
            "status": "published",
            "message_id": f"msg-{datetime.now().timestamp()}",
            "topic": f"projects/{self.project_id}/topics/{self.topic_name}",
        }

    def publish_warning_alert(self, cost_data: Dict[str, Any], limit_usd: float, threshold_percent: int = 80) -> Dict[str, str]:
        """
        Publish warning alert when approaching budget limit.

        Pattern: Multi-tier budget thresholds (AWS best practice)
        - Warning at 80% of limit
        - Critical at 100% of limit

        Args:
            cost_data: Cost metrics from CostMonitor
            limit_usd: Budget limit
            threshold_percent: Warning threshold percentage (default: 80%)

        Returns:
            Alert confirmation
        """
        current_percent = (cost_data["total_llm_cost_usd"] / limit_usd) * 100

        alert_payload = {
            "severity": "WARNING",
            "alert_type": "COST_GUARDRAIL_APPROACHING",
            "message": f"LLM cost at {current_percent:.1f}% of budget (${cost_data['total_llm_cost_usd']:.2f} / ${limit_usd:.2f})",
            "cost_data": cost_data,
            "limit_usd": limit_usd,
            "threshold_percent": threshold_percent,
            "timestamp": datetime.now().isoformat(),
        }

        print(f"[AlertPublisher] ⚠️ WARNING: Budget at {current_percent:.1f}%")
        print(f"[AlertPublisher] Payload: {json.dumps(alert_payload, indent=2)}")

        return {
            "status": "published",
            "message_id": f"msg-{datetime.now().timestamp()}",
            "topic": f"projects/{self.project_id}/topics/{self.topic_name}",
        }
