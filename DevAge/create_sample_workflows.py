#!/usr/bin/env python3
"""
Create Sample Workflows for DevAge Marketplace

Creates 3 sample workflows combining TAA, Tu, and Notion agents:
1. Statistical Validation Workflow - TAA + Tu + Notion
2. Automated Experiment Workflow - Tu + TAA + Notion
3. Performance Monitoring Workflow - TAA + Notion + Tu

Author: CC (Claude Code)
Date: 2025-11-16
"""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from agent_template_system import (
    AgentCompositionEngine,
    AgentTemplateRegistry,
    OrchestrationMode,
)


def create_statistical_validation_workflow(engine: AgentCompositionEngine) -> dict:
    """
    Workflow 1: Statistical Validation Workflow

    Flow: Tu orchestrates -> TAA validates -> Notion documents

    Use Case: Validate agent performance with statistical rigor and auto-document results
    """
    workflow = {
        "id": "statistical_validation_workflow_v1",
        "name": "Statistical Validation Workflow",
        "description": "Comprehensive statistical validation of agent performance with automated Notion documentation. Ensures p < 0.05 significance for all performance claims.",
        "version": "1.0.0",
        "author": "AiCan Team",
        "created_at": datetime.now().isoformat(),

        "agent_composition": [
            "tu_orchestrator_v2",
            "taa_statistical_v1",
            "notion_integration_v1"
        ],

        "orchestration_mode": "supervisor",

        "workflow_steps": [
            {
                "step": 1,
                "agent": "tu_orchestrator_v2",
                "action": "coordinate_validation",
                "description": "Tu coordinates the validation workflow",
                "input": {
                    "task": "validate_agent_performance",
                    "agents": ["taa_statistical_v1", "notion_integration_v1"]
                },
                "output": "coordination_plan"
            },
            {
                "step": 2,
                "agent": "taa_statistical_v1",
                "action": "statistical_analysis",
                "description": "TAA performs rigorous statistical analysis",
                "input": {
                    "metrics": "agent_performance_data",
                    "tests": ["paired_t_test", "confidence_intervals", "anomaly_detection"]
                },
                "output": "statistical_findings"
            },
            {
                "step": 3,
                "agent": "notion_integration_v1",
                "action": "document_results",
                "description": "Document findings in Notion with real-time sync",
                "input": {
                    "findings": "statistical_findings",
                    "format": "comprehensive_report"
                },
                "output": "notion_page_url"
            }
        ],

        "expected_outcomes": {
            "validation_confidence": "> 0.95",
            "p_value": "< 0.05",
            "documentation_complete": True,
            "time_to_completion": "< 5 minutes"
        },

        "use_cases": [
            "Validate new agent deployments",
            "Verify performance improvements",
            "Scientific experiment validation",
            "Regulatory compliance reporting"
        ],

        "pricing": {
            "estimated_cost_per_run": 0.24,  # $0.24 = Tu $0.19 + TAA $0.015 + Notion $0.02
            "breakdown": {
                "tu_orchestrator": 0.19,
                "taa_statistical": 0.05,
                "notion_integration": 0.02
            }
        }
    }

    # Compose workflow using engine
    composed = engine.compose_workflow(
        agent_ids=workflow["agent_composition"],
        orchestration_mode=OrchestrationMode.SUPERVISOR,
        workflow_config=workflow
    )

    workflow["composition"] = composed
    return workflow


def create_automated_experiment_workflow(engine: AgentCompositionEngine) -> dict:
    """
    Workflow 2: Automated Experiment Workflow

    Flow: Tu decomposes -> TAA designs experiment -> Tu executes -> TAA validates -> Notion reports

    Use Case: End-to-end automated experimentation with H0M methodology
    """
    workflow = {
        "id": "automated_experiment_workflow_v1",
        "name": "Automated Experiment Workflow",
        "description": "Complete H0M (Hypothesis-Outcome-Measurement) experimental workflow with automated execution, statistical validation, and documentation.",
        "version": "1.0.0",
        "author": "AiCan Team",
        "created_at": datetime.now().isoformat(),

        "agent_composition": [
            "tu_orchestrator_v2",
            "taa_statistical_v1",
            "notion_integration_v1"
        ],

        "orchestration_mode": "sequential",

        "workflow_steps": [
            {
                "step": 1,
                "agent": "tu_orchestrator_v2",
                "action": "decompose_hypothesis",
                "description": "Break down hypothesis into testable components",
                "input": {
                    "hypothesis": "user_hypothesis",
                    "methodology": "H0M"
                },
                "output": "experiment_plan"
            },
            {
                "step": 2,
                "agent": "taa_statistical_v1",
                "action": "design_experiment",
                "description": "Design statistically rigorous experiment",
                "input": {
                    "plan": "experiment_plan",
                    "alpha": 0.05,
                    "power": 0.80,
                    "min_sample_size": 30
                },
                "output": "experiment_design"
            },
            {
                "step": 3,
                "agent": "tu_orchestrator_v2",
                "action": "execute_experiment",
                "description": "Execute experiment with multi-agent coordination",
                "input": {
                    "design": "experiment_design"
                },
                "output": "experimental_results"
            },
            {
                "step": 4,
                "agent": "taa_statistical_v1",
                "action": "validate_results",
                "description": "Statistical validation of experimental outcomes",
                "input": {
                    "results": "experimental_results",
                    "design": "experiment_design"
                },
                "output": "validated_findings"
            },
            {
                "step": 5,
                "agent": "notion_integration_v1",
                "action": "publish_report",
                "description": "Publish comprehensive experiment report to Notion",
                "input": {
                    "findings": "validated_findings",
                    "template": "experiment_report"
                },
                "output": "published_url"
            }
        ],

        "expected_outcomes": {
            "experiment_complete": True,
            "statistical_power": "> 0.80",
            "hypothesis_validated": "boolean",
            "documentation_published": True,
            "time_to_completion": "< 30 minutes"
        },

        "use_cases": [
            "A/B testing automation",
            "Algorithm performance comparison",
            "Feature flag validation",
            "Scientific research automation"
        ],

        "pricing": {
            "estimated_cost_per_run": 0.48,  # Higher cost for full experiment
            "breakdown": {
                "tu_orchestrator": 0.38,  # 2x usage
                "taa_statistical": 0.10,  # 2x usage
                "notion_integration": 0.02
            }
        }
    }

    # Compose workflow
    composed = engine.compose_workflow(
        agent_ids=workflow["agent_composition"],
        orchestration_mode=OrchestrationMode.SEQUENTIAL,
        workflow_config=workflow
    )

    workflow["composition"] = composed
    return workflow


def create_performance_monitoring_workflow(engine: AgentCompositionEngine) -> dict:
    """
    Workflow 3: Performance Monitoring Workflow

    Flow: TAA monitors (continuous) -> Notion logs (real-time) -> Tu escalates (on anomaly)

    Use Case: Continuous performance monitoring with automated alerting
    """
    workflow = {
        "id": "performance_monitoring_workflow_v1",
        "name": "Performance Monitoring Workflow",
        "description": "Continuous statistical monitoring of agent performance with real-time Notion dashboards and automated anomaly detection.",
        "version": "1.0.0",
        "author": "AiCan Team",
        "created_at": datetime.now().isoformat(),

        "agent_composition": [
            "taa_statistical_v1",
            "notion_integration_v1",
            "tu_orchestrator_v2"
        ],

        "orchestration_mode": "parallel",

        "workflow_steps": [
            {
                "step": 1,
                "agent": "taa_statistical_v1",
                "action": "continuous_monitoring",
                "description": "Monitor performance metrics with anomaly detection",
                "input": {
                    "metrics_stream": "agent_metrics",
                    "detection_method": "MAD",
                    "threshold": 3.5
                },
                "output": "performance_analysis",
                "mode": "continuous"
            },
            {
                "step": 2,
                "agent": "notion_integration_v1",
                "action": "real_time_dashboard",
                "description": "Update Notion dashboard in real-time",
                "input": {
                    "analysis": "performance_analysis",
                    "update_frequency": "60s"
                },
                "output": "dashboard_url",
                "mode": "continuous"
            },
            {
                "step": 3,
                "agent": "tu_orchestrator_v2",
                "action": "escalate_on_anomaly",
                "description": "Escalate to user when anomalies detected",
                "input": {
                    "anomalies": "detected_anomalies",
                    "severity_threshold": "P1"
                },
                "output": "escalation_status",
                "mode": "conditional"
            }
        ],

        "expected_outcomes": {
            "monitoring_active": True,
            "dashboard_updated": "< 60s latency",
            "anomaly_detection_rate": "> 95%",
            "false_positive_rate": "< 5%"
        },

        "use_cases": [
            "Production monitoring",
            "SLA compliance tracking",
            "Cost anomaly detection",
            "Performance regression detection"
        ],

        "pricing": {
            "estimated_cost_per_hour": 0.30,  # Hourly for continuous monitoring
            "breakdown": {
                "taa_statistical": 0.15,  # Continuous analysis
                "notion_integration": 0.10,  # Real-time updates
                "tu_orchestrator": 0.05   # On-demand escalation
            }
        }
    }

    # Compose workflow
    composed = engine.compose_workflow(
        agent_ids=workflow["agent_composition"],
        orchestration_mode=OrchestrationMode.PARALLEL,
        workflow_config=workflow
    )

    workflow["composition"] = composed
    return workflow


def main():
    """Create sample workflows"""
    print("\n" + "=" * 70)
    print("CREATING SAMPLE WORKFLOWS FOR DEVAGE MARKETPLACE")
    print("=" * 70)

    # Create registry and engine
    registry = AgentTemplateRegistry()
    engine = AgentCompositionEngine(registry)

    # Verify templates exist
    print("\n📦 Loaded Templates:")
    for template_id in ["taa_statistical_v1", "tu_orchestrator_v2", "notion_integration_v1"]:
        template = registry.get_template(template_id)
        if template:
            print(f"   ✅ {template.name} ({template_id})")
        else:
            print(f"   ❌ {template_id} NOT FOUND")
            return 1

    # Create workflows
    print("\n🔄 Creating Sample Workflows...")

    workflows_dir = Path("DevAge/marketplace/workflows")
    workflows_dir.mkdir(parents=True, exist_ok=True)

    workflows = [
        ("Statistical Validation Workflow", create_statistical_validation_workflow(engine)),
        ("Automated Experiment Workflow", create_automated_experiment_workflow(engine)),
        ("Performance Monitoring Workflow", create_performance_monitoring_workflow(engine))
    ]

    for name, workflow in workflows:
        print(f"\n✅ {name}")
        print(f"   ID: {workflow['id']}")
        print(f"   Agents: {len(workflow['agent_composition'])}")
        print(f"   Steps: {len(workflow['workflow_steps'])}")
        print(f"   Orchestration: {workflow['orchestration_mode']}")
        print(f"   Estimated Cost: ${workflow['pricing']['estimated_cost_per_run' if 'estimated_cost_per_run' in workflow['pricing'] else 'estimated_cost_per_hour']}")

        # Save workflow
        workflow_file = workflows_dir / f"{workflow['id']}.json"
        with open(workflow_file, 'w') as f:
            json.dump(workflow, f, indent=2, default=str)
        print(f"   ✓ Saved to {workflow_file}")

    print("\n📊 Workflow Summary:")
    print(f"   Total Workflows: {len(workflows)}")
    print(f"   Unique Agents Used: 3 (TAA, Tu, Notion)")
    print(f"   Orchestration Modes: Supervisor, Sequential, Parallel")

    print("\n" + "=" * 70)
    print("✅ ALL SAMPLE WORKFLOWS CREATED SUCCESSFULLY")
    print("=" * 70)

    # Print workflow files
    print("\n📄 Workflow Files Created:")
    for file in workflows_dir.glob("*.json"):
        print(f"   {file}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
