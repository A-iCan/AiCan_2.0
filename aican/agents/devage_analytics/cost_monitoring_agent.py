#!/usr/bin/env python3
"""
Cost Monitoring Agent for DevAge Platform.

Tracks token usage and API costs per customer for MergeProof operations.
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pathlib import Path

from aican.agents.base import BaseAgent, AgentContext, AgentResponse, Message

logger = logging.getLogger(__name__)


class CostMonitoringAgent(BaseAgent):
    """Agent that monitors token usage and API costs per customer."""

    def __init__(self):
        super().__init__(
            agent_id="devage_cost_monitoring_agent",
            name="Cost Monitoring Agent",
            description="Tracks token usage and API costs per customer for DevAge platform",
            capabilities=["cost_tracking", "token_usage", "customer_attribution"],
        )
        self.cost_dir = Path("DevAge/cost_monitoring")
        self.cost_dir.mkdir(parents=True, exist_ok=True)

    def validate_input(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> bool:
        """Validate input before execution."""
        return True

    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """Execute cost monitoring."""
        logger.info(f"CostMonitoringAgent executing for context: {context.agent_id}")

        try:
            # Load cost logs
            cost_entries = await self._load_cost_logs()

            # Calculate costs per customer
            customer_costs = await self._calculate_customer_costs(cost_entries)

            # Track token usage
            token_usage = await self._track_token_usage(cost_entries)

            # Generate cost report
            cost_report = {
                "timestamp": datetime.now().isoformat(),
                "period": "last_24h",
                "total_cost_usd": sum(c["total_cost"] for c in customer_costs.values()),
                "customer_costs": customer_costs,
                "token_usage": token_usage,
                "cost_breakdown": {
                    "by_provider": self._calculate_provider_breakdown(cost_entries),
                    "by_model": self._calculate_model_breakdown(cost_entries),
                    "by_task": self._calculate_task_breakdown(cost_entries),
                },
            }

            # Save cost report
            report_file = self.cost_dir / f"cost_monitoring_{datetime.now().strftime('%Y%m%d')}.json"
            self._save_cost_report(cost_report, report_file)

            total_cost = cost_report["total_cost_usd"]
            customer_count = len(customer_costs)

            logger.info(f"Cost monitoring complete: ${total_cost:.2f} across {customer_count} customers")

            return AgentResponse(
                message=Message(
                    content=f"Cost monitoring complete: ${total_cost:.2f} total, "
                            f"{customer_count} customers, {sum(token_usage.values())} total tokens",
                    role="assistant",
                ),
                completed=True,
                metadata={
                    "total_cost_usd": total_cost,
                    "customer_count": customer_count,
                    "report_file": str(report_file),
                },
            )

        except Exception as e:
            logger.error(f"CostMonitoringAgent execution failed: {e}", exc_info=True)
            return AgentResponse(
                message=Message(
                    content=f"Cost monitoring failed: {str(e)}",
                    role="assistant",
                ),
                completed=False,
                metadata={"error": str(e)},
            )

    async def _load_cost_logs(self) -> List[Dict]:
        """Load cost logs from JSONL files."""
        cost_logs_dir = Path("aican/monetization/logs")
        if not cost_logs_dir.exists():
            # Return empty list if no logs yet
            return []

        cost_entries = []
        for log_file in cost_logs_dir.glob("cost_*.jsonl"):
            try:
                with open(log_file, "r") as f:
                    for line in f:
                        if line.strip():
                            cost_entries.append(json.loads(line))
            except Exception as e:
                logger.warning(f"Failed to load cost log from {log_file}: {e}")

        return cost_entries

    async def _calculate_customer_costs(self, cost_entries: List[Dict]) -> Dict[str, Dict]:
        """Calculate costs per customer."""
        customer_costs = {}

        for entry in cost_entries:
            user_id = entry.get("user_id") or entry.get("customer_id") or "unknown"
            cost_total = entry.get("cost_total_usd", 0)

            if user_id not in customer_costs:
                customer_costs[user_id] = {
                    "total_cost": 0.0,
                    "token_count": 0,
                    "api_calls": 0,
                    "cost_breakdown": {},
                }

            customer_costs[user_id]["total_cost"] += cost_total
            customer_costs[user_id]["token_count"] += entry.get("tokens_total", 0)
            customer_costs[user_id]["api_calls"] += 1

            # Breakdown by provider
            provider = entry.get("provider", "unknown")
            if provider not in customer_costs[user_id]["cost_breakdown"]:
                customer_costs[user_id]["cost_breakdown"][provider] = 0.0
            customer_costs[user_id]["cost_breakdown"][provider] += cost_total

        return customer_costs

    async def _track_token_usage(self, cost_entries: List[Dict]) -> Dict[str, int]:
        """Track token usage by provider/model."""
        token_usage = {}

        for entry in cost_entries:
            provider = entry.get("provider", "unknown")
            model = entry.get("model", "unknown")
            key = f"{provider}:{model}"

            if key not in token_usage:
                token_usage[key] = 0

            token_usage[key] += entry.get("tokens_total", 0)

        return token_usage

    def _calculate_provider_breakdown(self, cost_entries: List[Dict]) -> Dict[str, float]:
        """Calculate cost breakdown by provider."""
        breakdown = {}
        for entry in cost_entries:
            provider = entry.get("provider", "unknown")
            cost = entry.get("cost_total_usd", 0)
            breakdown[provider] = breakdown.get(provider, 0) + cost
        return breakdown

    def _calculate_model_breakdown(self, cost_entries: List[Dict]) -> Dict[str, float]:
        """Calculate cost breakdown by model."""
        breakdown = {}
        for entry in cost_entries:
            model = entry.get("model", "unknown")
            cost = entry.get("cost_total_usd", 0)
            breakdown[model] = breakdown.get(model, 0) + cost
        return breakdown

    def _calculate_task_breakdown(self, cost_entries: List[Dict]) -> Dict[str, float]:
        """Calculate cost breakdown by task type."""
        breakdown = {}
        for entry in cost_entries:
            task = entry.get("task_type") or entry.get("agent_id") or "unknown"
            cost = entry.get("cost_total_usd", 0)
            breakdown[task] = breakdown.get(task, 0) + cost
        return breakdown

    def _save_cost_report(self, report: Dict, filepath: Path):
        """Save cost report to JSON file."""
        filepath.write_text(json.dumps(report, indent=2, default=str))

