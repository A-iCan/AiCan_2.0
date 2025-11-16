#!/usr/bin/env python3
"""
Command Center: Centralized Observability Dashboard

Implements Google SRE Command Center pattern for multi-agent system monitoring:
- Real-time agent health tracking
- Circuit breaker status visualization
- Message flow metrics
- Cost monitoring integration (H61)
- Task completion tracking

Architecture Pattern: Google Cloud Operations Command Center
References:
- Google SRE Book: https://sre.google/sre-book/monitoring-distributed-systems/
- AWS CloudWatch Dashboards
- Datadog APM Command Center
- Grafana Unified Alerting

Design Principles:
- Four Golden Signals: Latency, Traffic, Errors, Saturation
- Single pane of glass for all agent operations
- Real-time updates (WebSocket support)
- Historical trend analysis
- Alert aggregation
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class AgentHealthMetrics:
    """Health metrics for a single agent"""
    agent_id: str
    agent_name: str
    status: str  # active, degraded, down
    last_heartbeat: datetime
    uptime_seconds: float

    # Golden Signals
    latency_p50_ms: float = 0.0
    latency_p95_ms: float = 0.0
    latency_p99_ms: float = 0.0
    request_rate_per_min: float = 0.0
    error_rate_percent: float = 0.0
    saturation_percent: float = 0.0  # Resource utilization

    # Circuit Breaker
    circuit_breaker_state: str = "closed"  # closed, open, half_open
    failure_count: int = 0

    # Task Metrics
    tasks_completed: int = 0
    tasks_failed: int = 0
    tasks_in_progress: int = 0

    # Cost Metrics (H61 Integration)
    cost_today_usd: float = 0.0
    cost_7day_usd: float = 0.0


@dataclass
class MessageFlowMetrics:
    """Inter-agent message flow tracking"""
    total_messages: int = 0
    messages_per_type: Dict[str, int] = field(default_factory=dict)
    avg_message_latency_ms: float = 0.0
    failed_deliveries: int = 0
    retry_count: int = 0


@dataclass
class SystemHealthSnapshot:
    """Complete system health snapshot"""
    timestamp: datetime
    agents: Dict[str, AgentHealthMetrics]
    message_flow: MessageFlowMetrics
    alerts: List[Dict[str, Any]]
    cost_budget_status: Dict[str, Any]


class CommandCenter:
    """
    Centralized Observability Dashboard

    Provides real-time monitoring and alerting for multi-agent system.
    Follows Google SRE Command Center pattern.
    """

    def __init__(self):
        self._agents: Dict[str, AgentHealthMetrics] = {}
        self._message_flow = MessageFlowMetrics()
        self._alerts: List[Dict[str, Any]] = []
        self._latency_history: Dict[str, List[float]] = defaultdict(list)
        self._cost_tracking: Dict[str, float] = {}

        # Alert thresholds (configurable)
        self.thresholds = {
            "latency_p95_ms": 5000,  # P95 latency ≤ 5s (F²S² requirement)
            "error_rate_percent": 5.0,
            "saturation_percent": 80.0,
            "cost_budget_percent": 90.0,  # Alert at 90% of $76 budget
        }

        logger.info("[Command Center] Initialized")

    def register_agent(
        self,
        agent_id: str,
        agent_name: str,
        initial_status: str = "active"
    ) -> None:
        """Register an agent for monitoring"""
        self._agents[agent_id] = AgentHealthMetrics(
            agent_id=agent_id,
            agent_name=agent_name,
            status=initial_status,
            last_heartbeat=datetime.utcnow(),
            uptime_seconds=0.0
        )
        logger.info(f"[Command Center] Agent registered: {agent_id} ({agent_name})")

    def update_agent_metrics(
        self,
        agent_id: str,
        metrics: Dict[str, Any]
    ) -> None:
        """Update agent metrics (called by agents periodically)"""
        if agent_id not in self._agents:
            logger.warning(f"[Command Center] Unknown agent: {agent_id}")
            return

        agent = self._agents[agent_id]
        agent.last_heartbeat = datetime.utcnow()

        # Update metrics from dict
        for key, value in metrics.items():
            if hasattr(agent, key):
                setattr(agent, key, value)

        # Track latency history for trend analysis
        if "latency_p95_ms" in metrics:
            self._latency_history[agent_id].append(metrics["latency_p95_ms"])
            # Keep last 100 samples
            if len(self._latency_history[agent_id]) > 100:
                self._latency_history[agent_id].pop(0)

        # Check thresholds and generate alerts
        self._check_alert_conditions(agent_id)

    def record_message(
        self,
        message_type: str,
        latency_ms: float,
        success: bool
    ) -> None:
        """Record inter-agent message for flow tracking"""
        self._message_flow.total_messages += 1

        # Update per-type counter
        if message_type not in self._message_flow.messages_per_type:
            self._message_flow.messages_per_type[message_type] = 0
        self._message_flow.messages_per_type[message_type] += 1

        # Update average latency (rolling average)
        total = self._message_flow.total_messages
        current_avg = self._message_flow.avg_message_latency_ms
        self._message_flow.avg_message_latency_ms = (
            (current_avg * (total - 1) + latency_ms) / total
        )

        if not success:
            self._message_flow.failed_deliveries += 1

    def update_cost_tracking(
        self,
        agent_id: str,
        cost_usd: float,
        period: str = "today"
    ) -> None:
        """Update cost tracking (H61 integration)"""
        if agent_id not in self._agents:
            return

        agent = self._agents[agent_id]
        if period == "today":
            agent.cost_today_usd = cost_usd
        elif period == "7day":
            agent.cost_7day_usd = cost_usd

        # Check budget threshold
        total_7day_cost = sum(a.cost_7day_usd for a in self._agents.values())
        budget_limit = 76.0  # $76/month budget
        budget_percent = (total_7day_cost / budget_limit) * 100

        if budget_percent >= self.thresholds["cost_budget_percent"]:
            self._raise_alert(
                severity="WARNING",
                source="CostTracking",
                message=f"Cost at {budget_percent:.1f}% of budget (${total_7day_cost:.2f}/${budget_limit})",
                details={"budget_percent": budget_percent, "cost_7day": total_7day_cost}
            )

    def _check_alert_conditions(self, agent_id: str) -> None:
        """Check if agent metrics violate thresholds"""
        agent = self._agents[agent_id]

        # Check latency SLO
        if agent.latency_p95_ms > self.thresholds["latency_p95_ms"]:
            self._raise_alert(
                severity="WARNING",
                source=agent_id,
                message=f"P95 latency exceeded: {agent.latency_p95_ms:.0f}ms > {self.thresholds['latency_p95_ms']}ms",
                details={"latency_p95_ms": agent.latency_p95_ms}
            )

        # Check error rate
        if agent.error_rate_percent > self.thresholds["error_rate_percent"]:
            self._raise_alert(
                severity="ERROR",
                source=agent_id,
                message=f"Error rate too high: {agent.error_rate_percent:.1f}%",
                details={"error_rate": agent.error_rate_percent}
            )

        # Check saturation
        if agent.saturation_percent > self.thresholds["saturation_percent"]:
            self._raise_alert(
                severity="WARNING",
                source=agent_id,
                message=f"Agent saturated: {agent.saturation_percent:.1f}%",
                details={"saturation": agent.saturation_percent}
            )

        # Check circuit breaker
        if agent.circuit_breaker_state == "open":
            self._raise_alert(
                severity="CRITICAL",
                source=agent_id,
                message=f"Circuit breaker OPEN (failures: {agent.failure_count})",
                details={"failures": agent.failure_count}
            )

    def _raise_alert(
        self,
        severity: str,
        source: str,
        message: str,
        details: Dict[str, Any]
    ) -> None:
        """Raise an alert"""
        alert = {
            "timestamp": datetime.utcnow(),
            "severity": severity,
            "source": source,
            "message": message,
            "details": details,
            "acknowledged": False
        }
        self._alerts.append(alert)
        logger.warning(f"[Command Center Alert] {severity}: {message} (source: {source})")

        # Keep last 100 alerts
        if len(self._alerts) > 100:
            self._alerts.pop(0)

    def get_system_snapshot(self) -> SystemHealthSnapshot:
        """Get complete system health snapshot"""
        # Calculate budget status
        total_cost_7day = sum(a.cost_7day_usd for a in self._agents.values())
        budget_limit = 76.0

        return SystemHealthSnapshot(
            timestamp=datetime.utcnow(),
            agents=self._agents.copy(),
            message_flow=self._message_flow,
            alerts=[a for a in self._alerts if not a["acknowledged"]],
            cost_budget_status={
                "total_7day_usd": total_cost_7day,
                "budget_limit_usd": budget_limit,
                "budget_used_percent": (total_cost_7day / budget_limit) * 100,
                "budget_remaining_usd": budget_limit - total_cost_7day
            }
        )

    def get_agent_health(self, agent_id: str) -> Optional[AgentHealthMetrics]:
        """Get health metrics for specific agent"""
        return self._agents.get(agent_id)

    def get_all_agents_summary(self) -> Dict[str, Any]:
        """Get summary of all agents"""
        total = len(self._agents)
        active = sum(1 for a in self._agents.values() if a.status == "active")
        degraded = sum(1 for a in self._agents.values() if a.status == "degraded")
        down = sum(1 for a in self._agents.values() if a.status == "down")

        circuit_breakers_open = sum(
            1 for a in self._agents.values()
            if a.circuit_breaker_state == "open"
        )

        return {
            "total_agents": total,
            "active": active,
            "degraded": degraded,
            "down": down,
            "circuit_breakers_open": circuit_breakers_open,
            "unacknowledged_alerts": len([a for a in self._alerts if not a["acknowledged"]]),
            "message_flow_total": self._message_flow.total_messages,
            "message_flow_failures": self._message_flow.failed_deliveries
        }

    def get_dashboard_view(self) -> str:
        """Get human-readable dashboard view"""
        snapshot = self.get_system_snapshot()
        summary = self.get_all_agents_summary()

        lines = []
        lines.append("=" * 70)
        lines.append("COMMAND CENTER: System Health Dashboard")
        lines.append("=" * 70)
        lines.append(f"Timestamp: {snapshot.timestamp.isoformat()}")
        lines.append("")

        # System Summary
        lines.append("SYSTEM SUMMARY")
        lines.append("-" * 70)
        lines.append(f"  Total Agents: {summary['total_agents']}")
        lines.append(f"  Active: {summary['active']} | Degraded: {summary['degraded']} | Down: {summary['down']}")
        lines.append(f"  Circuit Breakers Open: {summary['circuit_breakers_open']}")
        lines.append(f"  Unacknowledged Alerts: {summary['unacknowledged_alerts']}")
        lines.append("")

        # Cost Budget
        lines.append("COST BUDGET STATUS")
        lines.append("-" * 70)
        budget = snapshot.cost_budget_status
        lines.append(f"  7-Day Cost: ${budget['total_7day_usd']:.2f} / ${budget['budget_limit_usd']:.2f}")
        lines.append(f"  Budget Used: {budget['budget_used_percent']:.1f}%")
        lines.append(f"  Remaining: ${budget['budget_remaining_usd']:.2f}")
        lines.append("")

        # Agent Health (Top 10 by latency)
        lines.append("AGENT HEALTH (Top 10 by P95 Latency)")
        lines.append("-" * 70)
        sorted_agents = sorted(
            snapshot.agents.values(),
            key=lambda a: a.latency_p95_ms,
            reverse=True
        )[:10]

        for agent in sorted_agents:
            status_icon = "✅" if agent.status == "active" else "⚠️" if agent.status == "degraded" else "❌"
            cb_icon = "🔴" if agent.circuit_breaker_state == "open" else "🟢"

            lines.append(f"  {status_icon} {agent.agent_name} ({agent.agent_id})")
            lines.append(f"     P95 Latency: {agent.latency_p95_ms:.0f}ms | Error Rate: {agent.error_rate_percent:.1f}%")
            lines.append(f"     Circuit Breaker: {cb_icon} {agent.circuit_breaker_state} | Failures: {agent.failure_count}")
            lines.append(f"     Tasks: {agent.tasks_completed} completed, {agent.tasks_in_progress} in progress, {agent.tasks_failed} failed")

        lines.append("")

        # Message Flow
        lines.append("MESSAGE FLOW METRICS")
        lines.append("-" * 70)
        lines.append(f"  Total Messages: {snapshot.message_flow.total_messages}")
        lines.append(f"  Avg Latency: {snapshot.message_flow.avg_message_latency_ms:.0f}ms")
        lines.append(f"  Failed Deliveries: {snapshot.message_flow.failed_deliveries}")
        lines.append(f"  Retry Count: {snapshot.message_flow.retry_count}")
        lines.append("")

        # Recent Alerts
        if snapshot.alerts:
            lines.append("RECENT ALERTS")
            lines.append("-" * 70)
            for alert in snapshot.alerts[-5:]:
                severity_icon = "🔴" if alert["severity"] == "CRITICAL" else "⚠️" if alert["severity"] == "WARNING" else "ℹ️"
                lines.append(f"  {severity_icon} [{alert['severity']}] {alert['message']}")
                lines.append(f"     Source: {alert['source']} | Time: {alert['timestamp'].strftime('%H:%M:%S')}")
        else:
            lines.append("No active alerts ✅")

        lines.append("")
        lines.append("=" * 70)

        return "\n".join(lines)

    def acknowledge_alert(self, alert_index: int) -> None:
        """Acknowledge an alert"""
        if 0 <= alert_index < len(self._alerts):
            self._alerts[alert_index]["acknowledged"] = True
            logger.info(f"[Command Center] Alert {alert_index} acknowledged")


# Global Command Center instance (singleton pattern)
_command_center = None


def get_command_center() -> CommandCenter:
    """Get global Command Center instance"""
    global _command_center
    if _command_center is None:
        _command_center = CommandCenter()
    return _command_center
