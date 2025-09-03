#!/usr/bin/env python3
"""
Advanced Monitoring System for AiCan 2.0
Enhanced monitoring with predictive analytics and intelligent alerting
"""

import asyncio
import json
import logging
import sqlite3
import statistics
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional


class AdvancedMonitoringSystem:
    """Advanced monitoring with predictive capabilities"""

    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.monitoring_db = self.base_path / "data/production/advanced_monitoring.db"
        self.monitoring_db.parent.mkdir(parents=True, exist_ok=True)
        self._init_monitoring_db()

        self.alert_thresholds = {
            "health_degradation_rate": 5,  # % per hour
            "response_time_increase": 0.2,  # seconds
            "confidence_decline": 0.05,  # points per hour
            "error_rate_spike": 0.1,  # 10% increase
        }

    def _init_monitoring_db(self):
        """Initialize advanced monitoring database"""
        with sqlite3.connect(self.monitoring_db) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    health_score REAL,
                    response_time REAL,
                    confidence_score REAL,
                    circuit_state TEXT,
                    active_processes INTEGER,
                    memory_usage REAL,
                    cpu_usage REAL
                );
                
                CREATE TABLE IF NOT EXISTS predictive_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    alert_type TEXT,
                    prediction TEXT,
                    confidence REAL,
                    recommended_action TEXT,
                    severity TEXT
                );
                
                CREATE TABLE IF NOT EXISTS system_trends (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    metric_name TEXT,
                    trend_direction TEXT,
                    trend_strength REAL,
                    forecast_value REAL,
                    time_horizon TEXT
                );
                
                CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON system_metrics(timestamp);
                CREATE INDEX IF NOT EXISTS idx_alerts_timestamp ON predictive_alerts(timestamp);
            """
            )

    def collect_current_metrics(self) -> Dict[str, Any]:
        """Collect current system metrics"""
        metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "health_score": 0,
            "response_time": 0,
            "confidence_score": 0,
            "circuit_state": "unknown",
            "active_processes": 0,
            "memory_usage": 0,
            "cpu_usage": 0,
        }

        try:
            # Get health data
            health_file = self.base_path / "health_reports/latest_health_report.json"
            if health_file.exists():
                with open(health_file) as f:
                    health = json.load(f)
                    metrics["health_score"] = health.get("health_score", 0)

            # Get monitor state
            monitor_file = self.base_path / "data/enhanced_monitor/current_state.json"
            if monitor_file.exists():
                with open(monitor_file) as f:
                    monitor = json.load(f)
                    metrics["confidence_score"] = monitor.get("confidence_score", 0)
                    metrics["circuit_state"] = monitor.get("circuit_state", "unknown")

            # Get recent response time from events
            events_file = self.base_path / "data/enhanced_monitor/events.jsonl"
            if events_file.exists():
                with open(events_file) as f:
                    lines = f.readlines()
                    if lines:
                        try:
                            latest_event = json.loads(lines[-1].strip())
                            response_time = latest_event.get("data", {}).get(
                                "response_time", 0
                            )
                            if (
                                response_time and response_time < 10
                            ):  # Reasonable response time
                                metrics["response_time"] = response_time
                        except:
                            pass

            # Get process count
            import subprocess

            try:
                result = subprocess.run(
                    ["ps", "aux"], capture_output=True, text=True, timeout=5
                )
                python_processes = len(
                    [
                        line
                        for line in result.stdout.split("\n")
                        if "python" in line.lower() and "AiCan" in line
                    ]
                )
                metrics["active_processes"] = python_processes
            except:
                pass

        except Exception as e:
            logging.error(f"Error collecting metrics: {e}")

        return metrics

    def store_metrics(self, metrics: Dict[str, Any]):
        """Store metrics in database"""
        with sqlite3.connect(self.monitoring_db) as conn:
            conn.execute(
                """
                INSERT INTO system_metrics 
                (timestamp, health_score, response_time, confidence_score, circuit_state, 
                 active_processes, memory_usage, cpu_usage)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    metrics["timestamp"],
                    metrics["health_score"],
                    metrics["response_time"],
                    metrics["confidence_score"],
                    metrics["circuit_state"],
                    metrics["active_processes"],
                    metrics["memory_usage"],
                    metrics["cpu_usage"],
                ),
            )

    def analyze_trends(self) -> List[Dict[str, Any]]:
        """Analyze system trends for predictive insights"""
        trends = []

        with sqlite3.connect(self.monitoring_db) as conn:
            # Analyze last 24 hours of data
            since = (datetime.utcnow() - timedelta(hours=24)).isoformat()

            # Health score trend
            cursor = conn.execute(
                """
                SELECT timestamp, health_score FROM system_metrics 
                WHERE timestamp > ? AND health_score IS NOT NULL 
                ORDER BY timestamp DESC LIMIT 50
            """,
                (since,),
            )

            health_data = cursor.fetchall()
            if len(health_data) > 5:
                health_scores = [row[1] for row in health_data]
                health_trend = self._calculate_trend(health_scores)

                trends.append(
                    {
                        "metric_name": "health_score",
                        "trend_direction": health_trend["direction"],
                        "trend_strength": health_trend["strength"],
                        "current_value": health_scores[0] if health_scores else 0,
                        "forecast_1h": health_trend.get("forecast", 0),
                    }
                )

            # Response time trend
            cursor = conn.execute(
                """
                SELECT timestamp, response_time FROM system_metrics 
                WHERE timestamp > ? AND response_time > 0 
                ORDER BY timestamp DESC LIMIT 50
            """,
                (since,),
            )

            response_data = cursor.fetchall()
            if len(response_data) > 5:
                response_times = [row[1] for row in response_data]
                response_trend = self._calculate_trend(response_times)

                trends.append(
                    {
                        "metric_name": "response_time",
                        "trend_direction": response_trend["direction"],
                        "trend_strength": response_trend["strength"],
                        "current_value": response_times[0] if response_times else 0,
                        "forecast_1h": response_trend.get("forecast", 0),
                    }
                )

            # Confidence score trend
            cursor = conn.execute(
                """
                SELECT timestamp, confidence_score FROM system_metrics 
                WHERE timestamp > ? AND confidence_score > 0 
                ORDER BY timestamp DESC LIMIT 50
            """,
                (since,),
            )

            confidence_data = cursor.fetchall()
            if len(confidence_data) > 5:
                confidence_scores = [row[1] for row in confidence_data]
                confidence_trend = self._calculate_trend(confidence_scores)

                trends.append(
                    {
                        "metric_name": "confidence_score",
                        "trend_direction": confidence_trend["direction"],
                        "trend_strength": confidence_trend["strength"],
                        "current_value": (
                            confidence_scores[0] if confidence_scores else 0
                        ),
                        "forecast_1h": confidence_trend.get("forecast", 0),
                    }
                )

        return trends

    def _calculate_trend(self, values: List[float]) -> Dict[str, Any]:
        """Calculate trend direction and strength"""
        if len(values) < 3:
            return {
                "direction": "stable",
                "strength": 0,
                "forecast": values[0] if values else 0,
            }

        # Simple linear regression for trend
        n = len(values)
        x = list(range(n))

        try:
            # Calculate slope
            x_mean = statistics.mean(x)
            y_mean = statistics.mean(values)

            numerator = sum((x[i] - x_mean) * (values[i] - y_mean) for i in range(n))
            denominator = sum((x[i] - x_mean) ** 2 for i in range(n))

            if denominator == 0:
                slope = 0
            else:
                slope = numerator / denominator

            # Determine trend direction and strength
            if abs(slope) < 0.01:
                direction = "stable"
            elif slope > 0:
                direction = "increasing"
            else:
                direction = "decreasing"

            strength = min(abs(slope) * 100, 10)  # Normalize to 0-10 scale

            # Simple forecast (linear extrapolation)
            forecast = values[0] + slope * 10  # Forecast 10 time units ahead

            return {
                "direction": direction,
                "strength": strength,
                "slope": slope,
                "forecast": forecast,
            }

        except Exception:
            return {"direction": "stable", "strength": 0, "forecast": values[0]}

    def generate_predictive_alerts(
        self, trends: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate predictive alerts based on trends"""
        alerts = []

        for trend in trends:
            metric = trend["metric_name"]
            direction = trend["trend_direction"]
            strength = trend["trend_strength"]
            forecast = trend.get("forecast_1h", 0)
            current = trend.get("current_value", 0)

            # Health score degradation alert
            if metric == "health_score" and direction == "decreasing" and strength > 2:
                if forecast < 70:  # Forecast below 70%
                    alerts.append(
                        {
                            "alert_type": "health_degradation",
                            "prediction": f"Health score may drop to {forecast:.1f}% in 1 hour",
                            "confidence": min(strength / 10, 1.0),
                            "recommended_action": "Investigate system issues and run diagnostics",
                            "severity": "HIGH" if forecast < 60 else "MEDIUM",
                        }
                    )

            # Response time increase alert
            if metric == "response_time" and direction == "increasing" and strength > 1:
                if forecast > current * 1.5:  # 50% increase forecasted
                    alerts.append(
                        {
                            "alert_type": "performance_degradation",
                            "prediction": f"Response time may increase to {forecast:.3f}s",
                            "confidence": min(strength / 5, 1.0),
                            "recommended_action": "Check system load and optimize performance",
                            "severity": "MEDIUM" if forecast < 1.0 else "HIGH",
                        }
                    )

            # Confidence decline alert
            if (
                metric == "confidence_score"
                and direction == "decreasing"
                and strength > 1
            ):
                if forecast < 0.3:  # Low confidence forecast
                    alerts.append(
                        {
                            "alert_type": "confidence_decline",
                            "prediction": f"System confidence may drop to {forecast:.3f}",
                            "confidence": min(strength / 3, 1.0),
                            "recommended_action": "Review system stability and error rates",
                            "severity": "MEDIUM",
                        }
                    )

        return alerts

    def store_predictive_alerts(self, alerts: List[Dict[str, Any]]):
        """Store predictive alerts in database"""
        with sqlite3.connect(self.monitoring_db) as conn:
            for alert in alerts:
                conn.execute(
                    """
                    INSERT INTO predictive_alerts 
                    (timestamp, alert_type, prediction, confidence, recommended_action, severity)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        datetime.utcnow().isoformat(),
                        alert["alert_type"],
                        alert["prediction"],
                        alert["confidence"],
                        alert["recommended_action"],
                        alert["severity"],
                    ),
                )

    async def run_advanced_monitoring(self, duration_minutes: int = 60):
        """Run advanced monitoring with predictive analytics"""
        print("🔮 STARTING ADVANCED MONITORING SYSTEM")
        print("=" * 60)
        print(f"Duration: {duration_minutes} minutes")
        print(f"Monitoring Database: {self.monitoring_db}")
        print("Features: Predictive Analytics, Trend Analysis, Intelligent Alerts")

        start_time = datetime.utcnow()
        end_time = start_time + timedelta(minutes=duration_minutes)

        collection_interval = 30  # seconds
        analysis_interval = 300  # 5 minutes
        last_analysis = start_time

        metrics_collected = 0
        alerts_generated = 0

        try:
            while datetime.utcnow() < end_time:
                # Collect current metrics
                current_metrics = self.collect_current_metrics()
                self.store_metrics(current_metrics)
                metrics_collected += 1

                # Log current status
                health = current_metrics.get("health_score", 0)
                response_time = current_metrics.get("response_time", 0)
                confidence = current_metrics.get("confidence_score", 0)

                print(
                    f"📊 Metrics: Health {health:.1f}% | Response {response_time:.3f}s | Confidence {confidence:.3f}"
                )

                # Periodic trend analysis and alert generation
                if (
                    datetime.utcnow() - last_analysis
                ).total_seconds() >= analysis_interval:
                    print("🔍 Running predictive analysis...")

                    trends = self.analyze_trends()
                    predictive_alerts = self.generate_predictive_alerts(trends)

                    if predictive_alerts:
                        self.store_predictive_alerts(predictive_alerts)
                        alerts_generated += len(predictive_alerts)

                        print(
                            f"⚠️  Generated {len(predictive_alerts)} predictive alerts:"
                        )
                        for alert in predictive_alerts:
                            severity_icon = {
                                "HIGH": "🚨",
                                "MEDIUM": "⚠️",
                                "LOW": "ℹ️",
                            }.get(alert["severity"], "📢")
                            print(
                                f"  {severity_icon} {alert['alert_type']}: {alert['prediction']}"
                            )

                    if trends:
                        print("📈 System Trends:")
                        for trend in trends:
                            trend_icon = {
                                "increasing": "📈",
                                "decreasing": "📉",
                                "stable": "➡️",
                            }.get(trend["trend_direction"], "📊")
                            print(
                                f"  {trend_icon} {trend['metric_name']}: {trend['trend_direction']} (strength: {trend['trend_strength']:.1f})"
                            )

                    last_analysis = datetime.utcnow()

                await asyncio.sleep(collection_interval)

        except KeyboardInterrupt:
            print("\n🛑 Advanced monitoring stopped by user")

        # Generate final report
        total_duration = (datetime.utcnow() - start_time).total_seconds() / 60

        print("\n" + "=" * 60)
        print("📊 ADVANCED MONITORING SUMMARY")
        print("=" * 60)
        print(f"⏱️  Duration: {total_duration:.1f} minutes")
        print(f"📈 Metrics collected: {metrics_collected}")
        print(f"🔮 Predictive alerts generated: {alerts_generated}")

        # Save summary report
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "duration_minutes": total_duration,
            "metrics_collected": metrics_collected,
            "alerts_generated": alerts_generated,
            "final_trends": self.analyze_trends(),
            "system_status": "Advanced monitoring completed successfully",
        }

        report_path = (
            self.base_path
            / f"reports/advanced_monitoring_report_{int(start_time.timestamp())}.json"
        )
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)

        print(f"📄 Report saved to: {report_path}")
        return report


async def main():
    """Main advanced monitoring execution"""
    import sys

    monitoring = AdvancedMonitoringSystem()

    if len(sys.argv) > 1:
        if sys.argv[1] == "--trends":
            # Analyze trends only
            trends = monitoring.analyze_trends()
            print("📈 Current System Trends:")
            for trend in trends:
                print(
                    f"  {trend['metric_name']}: {trend['trend_direction']} (strength: {trend['trend_strength']:.1f})"
                )

        elif sys.argv[1] == "--alerts":
            # Check predictive alerts
            trends = monitoring.analyze_trends()
            alerts = monitoring.generate_predictive_alerts(trends)

            print(f"🔮 Predictive Alerts ({len(alerts)} found):")
            for alert in alerts:
                severity_icon = {"HIGH": "🚨", "MEDIUM": "⚠️", "LOW": "ℹ️"}.get(
                    alert["severity"], "📢"
                )
                print(f"  {severity_icon} {alert['alert_type']}: {alert['prediction']}")

        else:
            try:
                duration = int(sys.argv[1])
                await monitoring.run_advanced_monitoring(duration)
            except ValueError:
                print(
                    "Usage: python3 advanced_monitoring_system.py [minutes|--trends|--alerts]"
                )
    else:
        # Default: run for 60 minutes
        await monitoring.run_advanced_monitoring(60)


if __name__ == "__main__":
    asyncio.run(main())
