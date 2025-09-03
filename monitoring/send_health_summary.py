#!/usr/bin/env python3
"""Send daily health summary"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path


def get_latest_health_report():
    """Get the most recent health report"""
    reports_dir = Path("/Users/nguythe/AiCan_2.0/health_reports")
    if not reports_dir.exists():
        return None

    latest_file = reports_dir / "latest_health_report.json"
    if latest_file.exists():
        with open(latest_file) as f:
            return json.load(f)
    return None


def get_test_results():
    """Get latest test results"""
    test_files = list(Path("/Users/nguythe/AiCan_2.0").glob("test_results_88_*.json"))
    if not test_files:
        return None

    latest_test = max(test_files, key=lambda p: p.stat().st_mtime)
    with open(latest_test) as f:
        return json.load(f)


def generate_summary():
    """Generate daily summary"""
    health = get_latest_health_report()
    tests = get_test_results()

    summary = {
        "date": datetime.now().isoformat(),
        "health_score": health.get("health_score", 0) if health else 0,
        "test_score": tests.get("percentage", 0) if tests else 0,
        "status": (
            "operational"
            if (health and health.get("health_score", 0) > 80)
            else "degraded"
        ),
    }

    # Save summary
    summary_file = (
        Path("/Users/nguythe/AiCan_2.0/monitoring/daily_reports")
        / f"summary_{datetime.now().strftime('%Y%m%d')}.json"
    )
    with open(summary_file, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"📊 Daily Summary - {datetime.now().strftime('%Y-%m-%d')}")
    print(f"Health Score: {summary['health_score']:.0f}%")
    print(f"Test Score: {summary['test_score']:.0f}%")
    print(f"Status: {summary['status'].upper()}")

    return summary


if __name__ == "__main__":
    generate_summary()
