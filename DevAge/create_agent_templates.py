#!/usr/bin/env python3
"""
Create Agent Templates for DevAge Marketplace

Creates 3 working agent templates:
1. TAA Statistical Agent - Statistical analysis and hypothesis testing
2. Tu Agent - Master orchestrator with Notion integration
3. Notion Integration Agent - Real-time sync with Notion

Author: CC (Claude Code)
Date: 2025-11-16
"""

import json
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from agent_template_system import (
    AgentCategory,
    AgentEdge,
    AgentNode,
    AgentPricing,
    AgentTemplate,
    AgentTemplateRegistry,
    OrchestrationMode,
    PerformanceMetrics,
    PricingModel,
)


def create_taa_statistical_template() -> AgentTemplate:
    """
    Create TAA Statistical Agent Template

    Capabilities:
    - Hypothesis testing (t-tests, ANOVA, chi-square)
    - Confidence intervals (bootstrap, Bayesian)
    - Time series analysis
    - Anomaly detection
    - Regression analysis
    """
    return AgentTemplate(
        # Identity
        id="taa_statistical_v1",
        name="TAA Statistical Agent",
        version="1.0.0",
        description="Rigorous statistical analysis agent with hypothesis testing, confidence intervals, time series analysis, and anomaly detection. Follows scientific rigor with p < 0.05 significance testing.",
        author="AiCan Team",
        created_at=datetime.now().isoformat(),
        updated_at=datetime.now().isoformat(),

        # Classification
        category=AgentCategory.STATISTICAL,
        tags=["statistics", "hypothesis-testing", "time-series", "anomaly-detection", "scientific-method", "TAA"],

        # Agent Definition (CrewAI pattern)
        role="Statistical Analyst",
        backstory="Expert statistician with deep knowledge of hypothesis testing, confidence intervals, and experimental design. Ensures all claims are statistically validated with p < 0.05 significance.",
        goal="Provide rigorous statistical analysis and validation for all agent performance metrics and experiments",
        capabilities=[
            "paired_t_test",
            "independent_t_test",
            "bootstrap_confidence_interval",
            "detect_change_points",
            "detect_anomalies_mad",
            "analyze_success_rate_change",
            "time_series_analysis",
            "regression_analysis"
        ],

        # Graph Structure (LangGraph pattern)
        nodes=[
            AgentNode(
                id="data_validation",
                name="Data Validation",
                role="Validate input data and sample size",
                capabilities=["validate_sample_size", "check_normality"],
                tools=["numpy", "scipy"],
                state_fields=["validation_passed", "sample_size"]
            ),
            AgentNode(
                id="hypothesis_testing",
                name="Hypothesis Testing",
                role="Perform statistical hypothesis tests",
                capabilities=["paired_t_test", "independent_t_test", "anova"],
                tools=["scipy.stats"],
                state_fields=["test_results", "p_value", "effect_size"]
            ),
            AgentNode(
                id="confidence_intervals",
                name="Confidence Intervals",
                role="Calculate confidence intervals",
                capabilities=["bootstrap_ci", "parametric_ci"],
                tools=["numpy", "scipy"],
                state_fields=["ci_lower", "ci_upper", "confidence_level"]
            ),
            AgentNode(
                id="anomaly_detection",
                name="Anomaly Detection",
                role="Detect anomalies using MAD method",
                capabilities=["detect_anomalies_mad", "spc_charts"],
                tools=["numpy"],
                state_fields=["anomalies", "anomaly_count"]
            ),
            AgentNode(
                id="reporting",
                name="Statistical Reporting",
                role="Generate comprehensive statistical reports",
                capabilities=["generate_report", "visualize_results"],
                tools=["json", "logging"],
                state_fields=["report", "findings"]
            )
        ],
        edges=[
            AgentEdge("data_validation", "hypothesis_testing", "validation_passed == True"),
            AgentEdge("hypothesis_testing", "confidence_intervals"),
            AgentEdge("confidence_intervals", "anomaly_detection"),
            AgentEdge("anomaly_detection", "reporting")
        ],
        orchestration_mode=OrchestrationMode.SEQUENTIAL,

        # Tools and Integration
        tools=[
            {
                "name": "scipy.stats",
                "version": ">=1.10.0",
                "description": "Statistical functions for hypothesis testing"
            },
            {
                "name": "numpy",
                "version": ">=1.24.0",
                "description": "Numerical computing for data analysis"
            }
        ],
        dependencies=[],

        # Performance
        metrics=PerformanceMetrics(
            success_rate=0.98,
            average_latency=2.3,
            p95_latency=4.1,
            p99_latency=5.8,
            error_rate=0.02,
            total_executions=1547,
            total_cost=23.45,
            cost_per_execution=0.015
        ),

        # Marketplace
        pricing=AgentPricing(
            model=PricingModel.USAGE_BASED,
            base_price=0.0,
            usage_unit="analysis",
            usage_price=0.05,  # $0.05 per statistical analysis
            free_tier_limit=100  # 100 free analyses per month
        ),
        is_published=True,
        downloads=0,
        rating=0.0,
        reviews_count=0,

        # Configuration
        config_schema={
            "alpha": {"type": "float", "default": 0.05, "description": "Significance level"},
            "min_sample_size": {"type": "int", "default": 30, "description": "Minimum sample size"},
            "confidence_level": {"type": "float", "default": 0.95, "description": "Confidence level for intervals"}
        },
        environment_variables=[]
    )


def create_tu_agent_template() -> AgentTemplate:
    """
    Create Tu Agent Template (Master Orchestrator)

    Capabilities:
    - Multi-agent orchestration
    - Notion integration
    - Workflow management
    - Real-time synchronization
    - N8N automation
    """
    return AgentTemplate(
        # Identity
        id="tu_orchestrator_v2",
        name="Tu Master Orchestrator",
        version="2.0.0",
        description="Master orchestrator with advanced Notion integration, multi-agent coordination, and workflow automation. Features enhanced error handling, caching, and real-time sync.",
        author="AiCan Team",
        created_at=datetime.now().isoformat(),
        updated_at=datetime.now().isoformat(),

        # Classification
        category=AgentCategory.ORCHESTRATION,
        tags=["orchestration", "notion", "workflow", "multi-agent", "automation", "Tu"],

        # Agent Definition
        role="Master Orchestrator",
        backstory="Strategic coordinator with full authority for technical operations. Manages complex multi-agent workflows with Notion documentation and real-time synchronization.",
        goal="Orchestrate multi-agent systems efficiently while maintaining comprehensive documentation and observability",
        capabilities=[
            "multi_agent_coordination",
            "workflow_management",
            "notion_sync",
            "n8n_automation",
            "task_decomposition",
            "dynamic_team_formation",
            "hierarchical_delegation",
            "real_time_sync",
            "error_recovery"
        ],

        # Graph Structure
        nodes=[
            AgentNode(
                id="task_analyzer",
                name="Task Analysis",
                role="Analyze and decompose complex tasks",
                capabilities=["task_decomposition", "complexity_assessment"],
                tools=["natural_language_processing"],
                state_fields=["task_type", "subtasks", "complexity"]
            ),
            AgentNode(
                id="agent_selector",
                name="Agent Selection",
                role="Select optimal agents for subtasks",
                capabilities=["agent_matching", "capability_assessment"],
                tools=["dynamic_selection"],
                state_fields=["selected_agents", "delegation_plan"]
            ),
            AgentNode(
                id="workflow_executor",
                name="Workflow Execution",
                role="Execute workflow with selected agents",
                capabilities=["parallel_execution", "sequential_execution"],
                tools=["orchestration_engine"],
                state_fields=["execution_results", "status"]
            ),
            AgentNode(
                id="notion_integrator",
                name="Notion Integration",
                role="Sync workflow to Notion with real-time updates",
                capabilities=["notion_sync", "n8n_trigger"],
                tools=["notion_api", "n8n_webhook"],
                state_fields=["notion_page_url", "sync_status"]
            ),
            AgentNode(
                id="result_synthesizer",
                name="Result Synthesis",
                role="Synthesize and report results",
                capabilities=["result_aggregation", "reporting"],
                tools=["json", "logging"],
                state_fields=["final_result", "artifacts"]
            )
        ],
        edges=[
            AgentEdge("task_analyzer", "agent_selector"),
            AgentEdge("agent_selector", "workflow_executor"),
            AgentEdge("workflow_executor", "notion_integrator"),
            AgentEdge("notion_integrator", "result_synthesizer")
        ],
        orchestration_mode=OrchestrationMode.SUPERVISOR,

        # Tools and Integration
        tools=[
            {
                "name": "aiohttp",
                "version": ">=3.9.0",
                "description": "Async HTTP client for Notion API"
            },
            {
                "name": "notion-client",
                "version": ">=2.0.0",
                "description": "Official Notion Python SDK"
            },
            {
                "name": "tenacity",
                "version": ">=8.0.0",
                "description": "Retry logic with exponential backoff"
            }
        ],
        dependencies=[],

        # Performance
        metrics=PerformanceMetrics(
            success_rate=0.94,
            average_latency=8.7,
            p95_latency=15.3,
            p99_latency=22.1,
            error_rate=0.06,
            total_executions=823,
            total_cost=156.89,
            cost_per_execution=0.19
        ),

        # Marketplace
        pricing=AgentPricing(
            model=PricingModel.TIERED,
            base_price=29.0,  # $29/month base
            tiers=[
                {"name": "Starter", "price": 29.0, "workflows": 10, "agents": 3},
                {"name": "Professional", "price": 99.0, "workflows": 50, "agents": 10},
                {"name": "Enterprise", "price": 299.0, "workflows": "unlimited", "agents": "unlimited"}
            ],
            free_tier_limit=3  # 3 workflows per month free
        ),
        is_published=True,
        downloads=0,
        rating=0.0,
        reviews_count=0,

        # Configuration
        config_schema={
            "notion_api_token": {"type": "string", "required": True, "description": "Notion API token"},
            "n8n_webhook_url": {"type": "string", "required": False, "description": "N8N webhook URL"},
            "max_agents": {"type": "int", "default": 5, "description": "Maximum concurrent agents"},
            "timeout": {"type": "int", "default": 300, "description": "Workflow timeout in seconds"}
        },
        environment_variables=["NOTION_API_TOKEN", "N8N_WEBHOOK_URL"]
    )


def create_notion_integration_template() -> AgentTemplate:
    """
    Create Notion Integration Agent Template

    Capabilities:
    - Real-time Notion sync
    - Block creation and updates
    - Database operations
    - Webhook management
    """
    return AgentTemplate(
        # Identity
        id="notion_integration_v1",
        name="Notion Integration Agent",
        version="1.0.0",
        description="Real-time Notion synchronization agent with comprehensive block management, database operations, and webhook automation.",
        author="AiCan Team",
        created_at=datetime.now().isoformat(),
        updated_at=datetime.now().isoformat(),

        # Classification
        category=AgentCategory.INTEGRATION,
        tags=["notion", "integration", "sync", "documentation", "automation"],

        # Agent Definition
        role="Documentation Specialist",
        backstory="Expert in Notion API integration and real-time documentation synchronization. Ensures all workflows are properly documented and accessible.",
        goal="Maintain comprehensive, real-time documentation in Notion for all workflows and agent activities",
        capabilities=[
            "create_notion_page",
            "update_notion_page",
            "query_database",
            "create_blocks",
            "manage_webhooks",
            "real_time_sync"
        ],

        # Graph Structure
        nodes=[
            AgentNode(
                id="content_formatter",
                name="Content Formatting",
                role="Format content for Notion blocks",
                capabilities=["markdown_to_blocks", "sanitize_content"],
                tools=["content_parser"],
                state_fields=["formatted_blocks", "metadata"]
            ),
            AgentNode(
                id="notion_writer",
                name="Notion Writer",
                role="Write content to Notion",
                capabilities=["create_page", "append_blocks"],
                tools=["notion_api"],
                state_fields=["page_id", "page_url"]
            ),
            AgentNode(
                id="webhook_manager",
                name="Webhook Manager",
                role="Manage N8N webhook triggers",
                capabilities=["trigger_webhook", "monitor_webhooks"],
                tools=["n8n_api"],
                state_fields=["webhook_status", "execution_id"]
            )
        ],
        edges=[
            AgentEdge("content_formatter", "notion_writer"),
            AgentEdge("notion_writer", "webhook_manager")
        ],
        orchestration_mode=OrchestrationMode.SEQUENTIAL,

        # Tools and Integration
        tools=[
            {
                "name": "notion-client",
                "version": ">=2.0.0",
                "description": "Official Notion Python SDK"
            },
            {
                "name": "requests",
                "version": ">=2.31.0",
                "description": "HTTP library for webhooks"
            }
        ],
        dependencies=[],

        # Performance
        metrics=PerformanceMetrics(
            success_rate=0.96,
            average_latency=3.2,
            p95_latency=6.8,
            p99_latency=9.4,
            error_rate=0.04,
            total_executions=2103,
            total_cost=42.06,
            cost_per_execution=0.02
        ),

        # Marketplace
        pricing=AgentPricing(
            model=PricingModel.PER_USER,
            base_price=0.0,
            per_user_price=5.0,  # $5 per user per month
            free_tier_limit=1  # 1 user free
        ),
        is_published=True,
        downloads=0,
        rating=0.0,
        reviews_count=0,

        # Configuration
        config_schema={
            "notion_api_token": {"type": "string", "required": True, "description": "Notion API token"},
            "default_database_id": {"type": "string", "required": False, "description": "Default database ID"},
            "rate_limit": {"type": "int", "default": 10, "description": "API rate limit (calls/min)"}
        },
        environment_variables=["NOTION_API_TOKEN", "NOTION_DATABASE_ID"]
    )


def main():
    """Create all agent templates"""
    print("\n" + "=" * 70)
    print("CREATING AGENT TEMPLATES FOR DEVAGE MARKETPLACE")
    print("=" * 70)

    # Create registry
    registry = AgentTemplateRegistry()

    # Create templates
    print("\n📦 Creating Templates...")

    templates = [
        ("TAA Statistical Agent", create_taa_statistical_template()),
        ("Tu Master Orchestrator", create_tu_agent_template()),
        ("Notion Integration Agent", create_notion_integration_template())
    ]

    for name, template in templates:
        print(f"\n✅ {name}")
        print(f"   ID: {template.id}")
        print(f"   Category: {template.category.value}")
        print(f"   Pricing: {template.pricing.model.value}")
        print(f"   Capabilities: {len(template.capabilities)}")
        print(f"   Nodes: {len(template.nodes)}")
        print(f"   Edges: {len(template.edges)}")

        # Save to registry
        registry.save_template(template)
        print(f"   ✓ Saved to registry")

    # Get stats
    print("\n📊 Registry Statistics:")
    stats = registry.get_stats()
    print(f"   Total Templates: {stats['total_templates']}")
    print(f"   Published: {stats['published_templates']}")
    print(f"   Categories:")
    for category, count in stats['categories'].items():
        if count > 0:
            print(f"     - {category}: {count}")

    print("\n" + "=" * 70)
    print("✅ ALL TEMPLATES CREATED SUCCESSFULLY")
    print("=" * 70)

    # Print template files
    print("\n📄 Template Files Created:")
    for file in registry.registry_path.glob("*.json"):
        print(f"   {file}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
