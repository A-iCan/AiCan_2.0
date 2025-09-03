#!/usr/bin/env python3
"""
Continuous Improvement Monitor for AiCan 2.0
Tracks improvement metrics and suggests optimizations
"""

import os
import json
import time
import logging
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class ContinuousImprovementMonitor:
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.metrics_db = self.base_path / "code_metrics.db"
        self.reports_dir = self.base_path / "reports" / "improvements"
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def analyze_code_improvements(self) -> Dict[str, Any]:
        """Analyze code improvement trends"""
        try:
            conn = sqlite3.connect(self.metrics_db)
            cursor = conn.cursor()

            # Get improvement statistics
            cursor.execute(
                """
                SELECT 
                    COUNT(*) as total_improvements,
                    AVG(quality_improvement) as avg_improvement,
                    MAX(quality_improvement) as max_improvement,
                    MIN(quality_improvement) as min_improvement
                FROM code_improvements
                WHERE timestamp > datetime('now', '-7 days')
            """
            )

            stats = cursor.fetchone()

            # Get top improved files
            cursor.execute(
                """
                SELECT file_path, COUNT(*) as improvement_count, 
                       AVG(quality_improvement) as avg_improvement
                FROM code_improvements
                WHERE timestamp > datetime('now', '-7 days')
                GROUP BY file_path
                ORDER BY improvement_count DESC
                LIMIT 10
            """
            )

            top_files = cursor.fetchall()

            conn.close()

            return {
                "total_improvements": stats[0] or 0,
                "avg_improvement": stats[1] or 0,
                "max_improvement": stats[2] or 0,
                "min_improvement": stats[3] or 0,
                "top_improved_files": [
                    {"file": row[0], "count": row[1], "avg_improvement": row[2]}
                    for row in top_files
                ],
            }
        except Exception as e:
            logger.error(f"Error analyzing improvements: {e}")
            return {"error": str(e)}

    def analyze_system_performance(self) -> Dict[str, Any]:
        """Analyze system performance trends"""
        metrics_file = self.base_path / "deployment" / "data" / "health_metrics.json"

        try:
            if metrics_file.exists():
                with open(metrics_file, "r") as f:
                    data = json.load(f)

                history = data.get("history", [])
                if history:
                    # Calculate trends
                    cpu_values = [m["cpu_percent"] for m in history[-50:]]
                    memory_values = [m["memory"]["percent"] for m in history[-50:]]

                    return {
                        "cpu_trend": {
                            "current": cpu_values[-1] if cpu_values else 0,
                            "average": (
                                sum(cpu_values) / len(cpu_values) if cpu_values else 0
                            ),
                            "max": max(cpu_values) if cpu_values else 0,
                            "min": min(cpu_values) if cpu_values else 0,
                        },
                        "memory_trend": {
                            "current": memory_values[-1] if memory_values else 0,
                            "average": (
                                sum(memory_values) / len(memory_values)
                                if memory_values
                                else 0
                            ),
                            "max": max(memory_values) if memory_values else 0,
                            "min": min(memory_values) if memory_values else 0,
                        },
                        "samples": len(history),
                    }
        except Exception as e:
            logger.error(f"Error analyzing performance: {e}")

        return {"error": "No performance data available"}

    def identify_optimization_opportunities(self) -> List[Dict[str, Any]]:
        """Identify areas for system optimization"""
        opportunities = []

        # Check memory usage
        perf_data = self.analyze_system_performance()
        if "memory_trend" in perf_data:
            avg_memory = perf_data["memory_trend"].get("average", 0)
            if avg_memory > 80:
                opportunities.append(
                    {
                        "type": "memory_optimization",
                        "severity": "high",
                        "description": f"Average memory usage is {avg_memory:.1f}% - consider optimizing memory-intensive operations",
                        "actions": [
                            "Review and optimize large data structures",
                            "Implement memory pooling for frequently allocated objects",
                            "Add garbage collection triggers after heavy operations",
                        ],
                    }
                )

        # Check improvement patterns
        improvement_data = self.analyze_code_improvements()
        if "avg_improvement" in improvement_data:
            avg_imp = improvement_data.get("avg_improvement", 0)
            if avg_imp < 5:
                opportunities.append(
                    {
                        "type": "improvement_quality",
                        "severity": "medium",
                        "description": f"Average code improvement is only {avg_imp:.1f}% - quality gates may be too strict",
                        "actions": [
                            "Review quality gate thresholds",
                            "Analyze rejected improvements for patterns",
                            "Consider context-specific quality metrics",
                        ],
                    }
                )

        # Check error patterns
        error_count = self._count_recent_errors()
        if error_count > 10:
            opportunities.append(
                {
                    "type": "error_reduction",
                    "severity": "high",
                    "description": f"Found {error_count} errors in recent logs",
                    "actions": [
                        "Implement better error handling",
                        "Add input validation",
                        "Review and fix common error patterns",
                    ],
                }
            )

        return opportunities

    def _count_recent_errors(self) -> int:
        """Count recent errors in logs"""
        error_count = 0
        log_dir = self.base_path / "logs"

        try:
            for log_file in log_dir.rglob("*.log"):
                if log_file.stat().st_mtime > time.time() - 86400:  # Last 24 hours
                    with open(log_file, "r") as f:
                        for line in f:
                            if "ERROR" in line or "CRITICAL" in line:
                                error_count += 1
        except Exception:
            pass

        return error_count

    def generate_improvement_report(self) -> Dict[str, Any]:
        """Generate comprehensive improvement report"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "code_improvements": self.analyze_code_improvements(),
            "system_performance": self.analyze_system_performance(),
            "optimization_opportunities": self.identify_optimization_opportunities(),
            "recommendations": self._generate_recommendations(),
        }

        # Save report
        report_file = (
            self.reports_dir
            / f"improvement_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2)

        logger.info(f"Improvement report saved: {report_file}")
        return report

    def _generate_recommendations(self) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []

        # Base recommendations
        recommendations.append("Schedule weekly review of improvement metrics")
        recommendations.append("Monitor memory usage trends closely")
        recommendations.append("Review and optimize slow-performing code paths")

        # Performance-based recommendations
        perf_data = self.analyze_system_performance()
        if "cpu_trend" in perf_data:
            if perf_data["cpu_trend"].get("average", 0) > 60:
                recommendations.append(
                    "Consider implementing CPU-intensive operation caching"
                )

        # Improvement-based recommendations
        imp_data = self.analyze_code_improvements()
        if imp_data.get("total_improvements", 0) < 10:
            recommendations.append("Increase code improvement frequency or scope")

        return recommendations

    def monitor_continuous(self, interval: int = 3600):
        """Run continuous monitoring"""
        logger.info("Starting continuous improvement monitoring...")

        while True:
            try:
                # Generate report
                report = self.generate_improvement_report()

                # Log summary
                logger.info(f"Improvement Report Generated:")
                logger.info(
                    f"- Code Improvements: {report['code_improvements'].get('total_improvements', 0)}"
                )
                logger.info(
                    f"- Avg Improvement: {report['code_improvements'].get('avg_improvement', 0):.1f}%"
                )
                logger.info(
                    f"- Opportunities Found: {len(report['optimization_opportunities'])}"
                )

                # Alert on critical opportunities
                for opp in report["optimization_opportunities"]:
                    if opp["severity"] == "high":
                        logger.warning(f"HIGH PRIORITY: {opp['description']}")

                # Wait for next cycle
                time.sleep(interval)

            except KeyboardInterrupt:
                logger.info("Monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                time.sleep(interval)


if __name__ == "__main__":
    monitor = ContinuousImprovementMonitor()

    # Generate initial report
    report = monitor.generate_improvement_report()

    print("\n📊 Continuous Improvement Report")
    print("=" * 50)
    print(f"Generated: {report['timestamp']}")
    print(f"\nCode Improvements:")
    print(f"  Total: {report['code_improvements'].get('total_improvements', 0)}")
    print(f"  Average: {report['code_improvements'].get('avg_improvement', 0):.1f}%")

    print(f"\nOptimization Opportunities: {len(report['optimization_opportunities'])}")
    for opp in report["optimization_opportunities"]:
        print(f"  - [{opp['severity'].upper()}] {opp['type']}: {opp['description']}")

    print(f"\nRecommendations:")
    for rec in report["recommendations"]:
        print(f"  - {rec}")

    # Start continuous monitoring
    print("\nStarting continuous monitoring (1-hour intervals)...")
    monitor.monitor_continuous()
