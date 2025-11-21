#!/usr/bin/env python3
"""
Real-time monitoring dashboards - visualizes metrics from cost and experiment tracking.
"""

import json
from typing import Dict, Optional, List
from datetime import datetime
from aican.monetization.cost_tracker import CostTracker
from aican.monetization.experiment_tracker import ExperimentTracker


class MetricsAggregator:
    """Aggregates metrics from cost and experiment tracking."""

    def __init__(self, cost_tracker: CostTracker, experiment_tracker: ExperimentTracker):
        self.cost_tracker = cost_tracker
        self.experiment_tracker = experiment_tracker
        self.snapshots: List[Dict] = []

    def capture_snapshot(self) -> Dict:
        """Capture current metrics snapshot."""

        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "costs": self.cost_tracker.get_cost_report(),
            "margins": self.cost_tracker.get_margin_report(),
            "experiments": self.experiment_tracker.get_results_summary()
        }

        self.snapshots.append(snapshot)
        return snapshot

    def get_dashboard(self) -> Dict:
        """Get comprehensive dashboard view."""

        latest_snapshot = self.snapshots[-1] if self.snapshots else None

        if not latest_snapshot:
            return {"error": "No metrics available"}

        return {
            "timestamp": datetime.now().isoformat(),
            "cost_metrics": self._format_cost_metrics(latest_snapshot),
            "margin_metrics": self._format_margin_metrics(latest_snapshot),
            "experiment_metrics": self._format_experiment_metrics(latest_snapshot),
            "health_status": self._calculate_health_status(latest_snapshot),
            "alerts": self._generate_alerts(latest_snapshot)
        }

    def _format_cost_metrics(self, snapshot: Dict) -> Dict:
        """Format cost metrics for display."""

        costs = snapshot["costs"]

        return {
            "total_costs": f"${costs['total_costs']:.2f}",
            "total_transactions": costs["total_records"],
            "breakdown_by_category": {
                cat: {
                    "count": data["count"],
                    "total": f"${data['total']:.2f}"
                }
                for cat, data in costs["by_category"].items()
            },
            "average_cost_per_transaction": f"${costs['total_costs'] / max(costs['total_records'], 1):.2f}"
        }

    def _format_margin_metrics(self, snapshot: Dict) -> Dict:
        """Format margin metrics for display."""

        margins = snapshot["margins"]

        return {
            "total_offers": margins.get("total_offers", 0),
            "average_margin_percent": f"{margins.get('average_margin', 0)}%",
            "min_margin_percent": f"{margins.get('min_margin', 0)}%",
            "max_margin_percent": f"{margins.get('max_margin', 0)}%",
            "guardrail_violations": margins.get("guardrail_violations", 0),
            "compliance_status": margins.get("compliance", "pass").upper(),
            "margin_floor_requirement": f"{margins.get('margin_floor', 40)}%"
        }

    def _format_experiment_metrics(self, snapshot: Dict) -> Dict:
        """Format experiment metrics for display."""

        experiments = snapshot["experiments"]

        return {
            "total_experiments": experiments["total_experiments"],
            "running": experiments["running"],
            "completed": experiments["completed"],
            "planned": experiments["planned"],
            "failed": experiments["failed"],
            "success_rate": f"{(experiments['completed'] / max(experiments['total_experiments'], 1) * 100):.1f}%"
        }

    def _calculate_health_status(self, snapshot: Dict) -> Dict:
        """Calculate overall system health."""

        costs = snapshot["costs"]
        margins = snapshot["margins"]
        experiments = snapshot["experiments"]

        # Health checks
        cost_ok = costs["total_records"] > 0
        margin_ok = margins.get("guardrail_violations", 0) == 0
        experiments_ok = experiments["running"] > 0 or experiments["completed"] > 0

        # Overall status
        checks_passed = sum([cost_ok, margin_ok, experiments_ok])
        overall = "healthy" if checks_passed == 3 else "degraded" if checks_passed >= 2 else "unhealthy"

        return {
            "overall_status": overall,
            "checks": {
                "costs_tracked": "pass" if cost_ok else "fail",
                "margins_compliant": "pass" if margin_ok else "fail",
                "experiments_active": "pass" if experiments_ok else "fail"
            }
        }

    def _generate_alerts(self, snapshot: Dict) -> List[Dict]:
        """Generate alerts based on metrics."""

        alerts = []

        # Check margin compliance
        margins = snapshot["margins"]
        if margins.get("guardrail_violations", 0) > 0:
            alerts.append({
                "severity": "high",
                "type": "margin_violation",
                "message": f"{margins.get('guardrail_violations', 0)} offers below margin floor",
                "action": "Review pricing and increase prices or reduce costs"
            })

        # Check cost trends
        costs = snapshot["costs"]
        if costs["total_records"] > 100:
            avg_cost = costs["total_costs"] / costs["total_records"]
            if avg_cost > 1.0:  # Alert if average cost > $1
                alerts.append({
                    "severity": "medium",
                    "type": "high_costs",
                    "message": f"Average cost per transaction: ${avg_cost:.2f}",
                    "action": "Review cost drivers and optimize"
                })

        # Check experiment progress
        experiments = snapshot["experiments"]
        if experiments["total_experiments"] == 0:
            alerts.append({
                "severity": "low",
                "type": "no_experiments",
                "message": "No experiments running",
                "action": "Create and launch experiments to test hypotheses"
            })

        if experiments["failed"] > 0:
            alerts.append({
                "severity": "medium",
                "type": "experiment_failures",
                "message": f"{experiments['failed']} experiments failed",
                "action": "Review failed experiments and address blockers"
            })

        return alerts

    def get_trend_analysis(self) -> Dict:
        """Analyze trends over time."""

        if len(self.snapshots) < 2:
            return {"error": "Insufficient data for trend analysis"}

        first = self.snapshots[0]
        latest = self.snapshots[-1]

        first_costs = first["costs"]["total_costs"]
        latest_costs = latest["costs"]["total_costs"]
        cost_trend = ((latest_costs - first_costs) / first_costs * 100) if first_costs > 0 else 0

        return {
            "time_range": {
                "start": first["timestamp"],
                "end": latest["timestamp"],
                "snapshots": len(self.snapshots)
            },
            "cost_trend": {
                "direction": "up" if cost_trend > 0 else "down",
                "percent_change": f"{abs(cost_trend):.1f}%",
                "first_snapshot_total": f"${first_costs:.2f}",
                "latest_snapshot_total": f"${latest_costs:.2f}"
            },
            "experiment_trend": {
                "first_completed": first["experiments"]["completed"],
                "latest_completed": latest["experiments"]["completed"],
                "new_completed": latest["experiments"]["completed"] - first["experiments"]["completed"]
            }
        }

    def export_report(self) -> Dict:
        """Export comprehensive report."""

        return {
            "generated_at": datetime.now().isoformat(),
            "current_dashboard": self.get_dashboard(),
            "trend_analysis": self.get_trend_analysis(),
            "snapshots": self.snapshots[-10:]  # Last 10 snapshots
        }


class DashboardServer:
    """Simple server-like interface for dashboard data."""

    def __init__(self, cost_tracker: CostTracker, experiment_tracker: ExperimentTracker):
        self.aggregator = MetricsAggregator(cost_tracker, experiment_tracker)

    def get_overview(self) -> Dict:
        """Get dashboard overview."""
        self.aggregator.capture_snapshot()
        return self.aggregator.get_dashboard()

    def get_trends(self) -> Dict:
        """Get trend analysis."""
        return self.aggregator.get_trend_analysis()

    def get_health(self) -> Dict:
        """Get system health status."""
        if not self.aggregator.snapshots:
            self.aggregator.capture_snapshot()

        dashboard = self.aggregator.get_dashboard()
        return {
            "timestamp": datetime.now().isoformat(),
            "health": dashboard.get("health_status", {"overall_status": "unknown"})
        }

    def get_alerts(self) -> Dict:
        """Get active alerts."""
        if not self.aggregator.snapshots:
            self.aggregator.capture_snapshot()

        dashboard = self.aggregator.get_dashboard()
        return {
            "timestamp": datetime.now().isoformat(),
            "alerts": dashboard.get("alerts", []),
            "alert_count": len(dashboard.get("alerts", []))
        }

    def export_report(self) -> Dict:
        """Export full report."""
        return self.aggregator.export_report()


if __name__ == "__main__":
    # Demo
    cost_tracker = CostTracker()
    experiment_tracker = ExperimentTracker()

    # Add some test data
    cost_tracker.track_evaluation("Test Dashboard", "medium", "test-1")
    cost_tracker.track_offer("OFFER-1", "medium", 1500.0, "test-2")

    experiment_tracker.create_experiment(
        "EXP-001",
        "pricing",
        "Test hypothesis",
        {"price": 1500},
        {"price": 2000},
        "owner",
        "test"
    )

    # Create dashboard
    server = DashboardServer(cost_tracker, experiment_tracker)

    print("📊 MONITORING DASHBOARD")
    print("=" * 80)
    print()

    print("OVERVIEW:")
    overview = server.get_overview()
    print(json.dumps(overview, indent=2))
    print()

    print("HEALTH STATUS:")
    health = server.get_health()
    print(json.dumps(health, indent=2))
    print()

    print("ALERTS:")
    alerts = server.get_alerts()
    print(json.dumps(alerts, indent=2))
    print()

    print("TRENDS:")
    trends = server.get_trends()
    print(json.dumps(trends, indent=2))
