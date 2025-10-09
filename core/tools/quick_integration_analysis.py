#!/usr/bin/env python3
"""
Quick Integration Analysis for AiCan_2.0 → DevAge
Analyzes 14GB AiCan_2.0 directory to identify integration candidates
"""

import os
import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime, timezone

AICAN_2_0 = Path.home() / "AiCan_2.0"
DEVAGE = Path.home() / "DevAge"

def analyze_aican_structure():
    """Analyze AiCan_2.0 top-level structure"""
    components = defaultdict(lambda: {"count": 0, "value": "UNKNOWN"})

    try:
        for item in AICAN_2_0.iterdir():
            if item.name.startswith('.'):
                components[item.name]["count"] += 1
                components[item.name]["type"] = "hidden/config"
            elif item.is_dir():
                py_files = list(item.rglob("*.py"))
                components[item.name]["count"] = len(py_files)
                components[item.name]["type"] = "directory"
                components[item.name]["py_files"] = len(py_files)
            else:
                components[item.name]["count"] = 1
                components[item.name]["type"] = "file"
    except Exception as e:
        return {"error": str(e)}

    return dict(components)

def check_notion_automation():
    """Check AiCan_2.0 Notion automation vs DevAge"""
    aican_notion = AICAN_2_0 / "notion_automation"
    devage_notion = DEVAGE / "s23g" / "notion"

    result = {
        "aican_has": aican_notion.exists(),
        "devage_has": devage_notion.exists() if devage_notion else False,
        "recommendation": "UNKNOWN"
    }

    if aican_notion.exists():
        files = list(aican_notion.glob("*.py"))
        result["aican_files"] = [f.name for f in files]
        result["aican_count"] = len(files)

        # Check for unique value
        if any("formula" in f.name for f in files):
            result["unique_value"] = "Formula automations"
            result["recommendation"] = "INTEGRATE - unique formula automation capability"
        else:
            result["recommendation"] = "EVALUATE - check for overlap"

    return result

def check_key_components():
    """Check for key components in AiCan_2.0"""
    key_files = {
        "ai_experiment_accelerator.py": "Experiment acceleration",
        "shared_memory_layer.py": "Shared memory coordination",
        "real_time_deployment_monitor.py": "Real-time deployment monitoring",
        "advanced_prompt_scheduler.py": "Prompt scheduling system"
    }

    findings = {}
    for file, description in key_files.items():
        path = AICAN_2_0 / file
        findings[file] = {
            "exists": path.exists(),
            "description": description,
            "size_kb": path.stat().st_size // 1024 if path.exists() else 0,
            "recommendation": "INTEGRATE" if path.exists() else "NOT_FOUND"
        }

    return findings

def generate_integration_report():
    """Generate integration recommendations"""
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "analysis_target": "AiCan_2.0 → DevAge integration",
        "method": "Quick structure analysis + component detection",

        "structure": analyze_aican_structure(),
        "notion_automation": check_notion_automation(),
        "key_components": check_key_components(),

        "recommendations": {
            "high_priority": [],
            "medium_priority": [],
            "low_priority": [],
            "archive": []
        }
    }

    # Generate recommendations
    notion = report["notion_automation"]
    if notion.get("recommendation") == "INTEGRATE - unique formula automation capability":
        report["recommendations"]["high_priority"].append({
            "component": "notion_automation/",
            "reason": "Unique formula automation not in DevAge",
            "effort": "LOW",
            "value": "HIGH"
        })

    # Check key components
    for file, data in report["key_components"].items():
        if data["exists"]:
            report["recommendations"]["medium_priority"].append({
                "component": file,
                "reason": data["description"],
                "effort": "MEDIUM",
                "value": "MEDIUM-HIGH"
            })

    # Save report
    output_path = DEVAGE / "s23g" / "coordination" / "reports" / f"QUICK_INTEGRATION_ANALYSIS_{int(datetime.now().timestamp())}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"✅ Report saved: {output_path}")
    print(f"\n📊 Integration Candidates:")
    print(f"  High Priority: {len(report['recommendations']['high_priority'])}")
    print(f"  Medium Priority: {len(report['recommendations']['medium_priority'])}")

    return report

if __name__ == "__main__":
    generate_integration_report()
