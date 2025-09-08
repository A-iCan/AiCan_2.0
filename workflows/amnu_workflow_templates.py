#!/usr/bin/env python3
"""
AMNU Production Workflow Templates

Pre-built, production-ready workflow templates for common automation patterns.
Each template is optimized for specific use cases and can be customized.
"""

import asyncio
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from amnu_unified_orchestrator import (
    AmmuExecutionResult,
    AmmuUnifiedOrchestrator,
    AmmuWorkflowConfig,
)


@dataclass
class WorkflowTemplate:
    """Production workflow template definition"""

    id: str
    name: str
    description: str
    category: str
    components: List[str]
    template_config: Dict[str, Any]
    example_context: Dict[str, Any]
    estimated_duration: str
    complexity: str  # low, medium, high
    prerequisites: List[str]
    use_cases: List[str]


class AmmuWorkflowTemplateLibrary:
    """Library of production-ready AMNU workflow templates"""

    def __init__(self):
        self.templates = self._initialize_templates()
        self.usage_stats = {}

    def _initialize_templates(self) -> Dict[str, WorkflowTemplate]:
        """Initialize all production workflow templates"""
        templates = {}

        # 1. Data Synchronization Template
        templates["data_sync"] = WorkflowTemplate(
            id="data_sync",
            name="Multi-Source Data Synchronization",
            description="Synchronize data between multiple sources with validation and error handling",
            category="data_integration",
            components=["n8n", "workflow_engine", "self_healing"],
            template_config={
                "sync_frequency": "hourly",
                "validation_rules": ["required_fields", "data_types", "business_rules"],
                "error_handling": "retry_with_backoff",
                "notification_channels": ["email", "slack"],
                "batch_size": 1000,
                "timeout": 1800,
            },
            example_context={
                "source_systems": ["crm", "inventory", "analytics"],
                "target_system": "data_warehouse",
                "sync_tables": ["customers", "products", "orders"],
                "incremental": True,
            },
            estimated_duration="15-30 minutes",
            complexity="medium",
            prerequisites=["database_connections", "api_credentials"],
            use_cases=[
                "CRM to data warehouse sync",
                "Multi-system inventory updates",
                "Real-time analytics data feeds",
            ],
        )

        # 2. API Integration Orchestration Template
        templates["api_orchestration"] = WorkflowTemplate(
            id="api_orchestration",
            name="Multi-API Orchestration Workflow",
            description="Coordinate multiple API calls with dependency management and data transformation",
            category="api_integration",
            components=["langgraph", "n8n", "workflow_engine", "self_healing"],
            template_config={
                "api_timeout": 30,
                "retry_strategy": "exponential_backoff",
                "parallel_requests": 5,
                "rate_limiting": {"requests_per_minute": 100},
                "data_transformation": True,
                "response_caching": True,
                "error_aggregation": True,
            },
            example_context={
                "apis": [
                    {
                        "name": "user_service",
                        "endpoint": "/api/users",
                        "dependencies": [],
                    },
                    {
                        "name": "payment_service",
                        "endpoint": "/api/payments",
                        "dependencies": ["user_service"],
                    },
                    {
                        "name": "notification_service",
                        "endpoint": "/api/notify",
                        "dependencies": ["payment_service"],
                    },
                ],
                "workflow_type": "sequential_with_parallel_branches",
            },
            estimated_duration="5-15 minutes",
            complexity="high",
            prerequisites=["api_keys", "service_discovery"],
            use_cases=[
                "Order processing pipeline",
                "User onboarding automation",
                "Payment processing workflows",
            ],
        )

        # 3. Content Processing Pipeline Template
        templates["content_processing"] = WorkflowTemplate(
            id="content_processing",
            name="AI-Powered Content Processing Pipeline",
            description="Process various content types with AI analysis, transformation, and distribution",
            category="content_automation",
            components=["langgraph", "workflow_engine", "n8n", "self_healing"],
            template_config={
                "supported_formats": ["text", "image", "video", "audio"],
                "ai_processing": [
                    "sentiment_analysis",
                    "content_extraction",
                    "summarization",
                ],
                "quality_checks": True,
                "content_moderation": True,
                "auto_tagging": True,
                "distribution_channels": ["cms", "social_media", "email"],
            },
            example_context={
                "input_source": "content_uploads",
                "processing_steps": [
                    "format_detection",
                    "ai_analysis",
                    "quality_validation",
                    "content_enhancement",
                    "distribution",
                ],
                "output_formats": ["web", "mobile", "print"],
            },
            estimated_duration="10-45 minutes",
            complexity="high",
            prerequisites=["ai_services", "content_storage", "distribution_apis"],
            use_cases=[
                "Social media content automation",
                "Document processing workflows",
                "Video content pipelines",
            ],
        )

        # 4. System Health Monitoring Template
        templates["health_monitoring"] = WorkflowTemplate(
            id="health_monitoring",
            name="Comprehensive System Health Monitoring",
            description="Monitor system health across multiple services with intelligent alerting",
            category="monitoring",
            components=["workflow_engine", "n8n", "self_healing"],
            template_config={
                "check_frequency": "every_5_minutes",
                "health_endpoints": [],
                "metric_thresholds": {
                    "response_time": 5000,
                    "error_rate": 0.05,
                    "cpu_usage": 80,
                    "memory_usage": 85,
                },
                "alert_escalation": ["team", "manager", "oncall"],
                "auto_recovery": True,
                "dashboard_updates": True,
            },
            example_context={
                "monitored_services": ["api_gateway", "database", "cache", "queue"],
                "alert_channels": ["slack", "pagerduty", "email"],
                "recovery_actions": ["restart_service", "scale_up", "failover"],
            },
            estimated_duration="Continuous",
            complexity="medium",
            prerequisites=["monitoring_endpoints", "alert_integrations"],
            use_cases=[
                "Production system monitoring",
                "Service availability tracking",
                "Performance degradation detection",
            ],
        )

        # 5. Customer Onboarding Automation Template
        templates["customer_onboarding"] = WorkflowTemplate(
            id="customer_onboarding",
            name="Automated Customer Onboarding Journey",
            description="End-to-end customer onboarding with personalization and progress tracking",
            category="customer_experience",
            components=["langgraph", "n8n", "workflow_engine"],
            template_config={
                "onboarding_steps": [
                    "welcome_email",
                    "account_setup",
                    "profile_completion",
                    "feature_introduction",
                    "first_success_milestone",
                ],
                "personalization": True,
                "progress_tracking": True,
                "adaptive_flow": True,
                "integration_points": ["crm", "analytics", "support"],
            },
            example_context={
                "customer_segments": ["enterprise", "small_business", "individual"],
                "communication_preferences": ["email", "sms", "in_app"],
                "success_metrics": [
                    "activation_rate",
                    "time_to_value",
                    "feature_adoption",
                ],
            },
            estimated_duration="1-7 days",
            complexity="medium",
            prerequisites=[
                "customer_data",
                "communication_channels",
                "analytics_tracking",
            ],
            use_cases=[
                "SaaS customer onboarding",
                "E-commerce user activation",
                "Financial services account setup",
            ],
        )

        # 6. Incident Response Automation Template
        templates["incident_response"] = WorkflowTemplate(
            id="incident_response",
            name="Automated Incident Response and Recovery",
            description="Intelligent incident detection, response coordination, and recovery automation",
            category="operations",
            components=["langgraph", "workflow_engine", "n8n", "self_healing"],
            template_config={
                "detection_sources": ["monitoring", "logs", "user_reports"],
                "severity_classification": ["critical", "high", "medium", "low"],
                "response_teams": ["engineering", "devops", "support"],
                "escalation_matrix": True,
                "communication_plan": True,
                "recovery_procedures": True,
                "post_incident_analysis": True,
            },
            example_context={
                "incident_types": [
                    "service_outage",
                    "performance_degradation",
                    "security_breach",
                ],
                "response_actions": [
                    "investigate",
                    "mitigate",
                    "communicate",
                    "resolve",
                ],
                "stakeholders": ["internal_teams", "customers", "management"],
            },
            estimated_duration="30 minutes - 4 hours",
            complexity="high",
            prerequisites=["monitoring_systems", "communication_tools", "runbooks"],
            use_cases=[
                "Production incident management",
                "Security incident response",
                "Service degradation handling",
            ],
        )

        return templates

    def get_template(self, template_id: str) -> Optional[WorkflowTemplate]:
        """Get a specific workflow template"""
        return self.templates.get(template_id)

    def list_templates(self, category: Optional[str] = None) -> List[WorkflowTemplate]:
        """List available templates, optionally filtered by category"""
        templates = list(self.templates.values())

        if category:
            templates = [t for t in templates if t.category == category]

        return sorted(templates, key=lambda t: t.complexity)

    def get_categories(self) -> List[str]:
        """Get all available template categories"""
        return list(set(t.category for t in self.templates.values()))

    async def create_workflow_from_template(
        self,
        amnu: AmmuUnifiedOrchestrator,
        template_id: str,
        workflow_name: str,
        custom_context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Create a workflow instance from a template"""

        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")

        # Create workflow configuration
        workflow_config = AmmuWorkflowConfig(
            id=f"{template_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            name=workflow_name,
            description=f"{template.description} (from template: {template.name})",
            components=template.components,
            priority="medium",
            auto_deploy=True,
            monitoring_enabled=True,
            tu_approval_required=template.complexity == "high",
        )

        # Create workflow in AMNU
        workflow_id = await amnu.create_workflow(workflow_config)

        # Track template usage
        if template_id not in self.usage_stats:
            self.usage_stats[template_id] = {
                "usage_count": 0,
                "success_rate": 0.0,
                "avg_duration": 0.0,
                "last_used": None,
            }

        self.usage_stats[template_id]["usage_count"] += 1
        self.usage_stats[template_id]["last_used"] = datetime.now()

        return workflow_id

    async def execute_template_workflow(
        self,
        amnu: AmmuUnifiedOrchestrator,
        template_id: str,
        workflow_name: str,
        custom_context: Optional[Dict[str, Any]] = None,
    ) -> AmmuExecutionResult:
        """Create and execute a workflow from template"""

        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")

        # Create workflow
        workflow_id = await self.create_workflow_from_template(
            amnu, template_id, workflow_name, custom_context
        )

        # Prepare execution context
        execution_context = template.example_context.copy()
        if custom_context:
            execution_context.update(custom_context)

        execution_context.update(
            {
                "template_id": template_id,
                "template_name": template.name,
                "template_config": template.template_config,
                "created_from_template": True,
            }
        )

        # Execute workflow
        result = await amnu.execute_workflow(workflow_id, execution_context)

        # Update template usage statistics
        if result.success:
            stats = self.usage_stats[template_id]
            current_rate = stats["success_rate"]
            usage_count = stats["usage_count"]
            stats["success_rate"] = (
                (current_rate * (usage_count - 1)) + 1.0
            ) / usage_count

            current_avg = stats["avg_duration"]
            stats["avg_duration"] = (
                (current_avg * (usage_count - 1)) + result.execution_time
            ) / usage_count

        return result

    def generate_template_report(self) -> Dict[str, Any]:
        """Generate usage and performance report for templates"""
        return {
            "timestamp": datetime.now().isoformat(),
            "total_templates": len(self.templates),
            "categories": self.get_categories(),
            "usage_statistics": self.usage_stats,
            "top_templates": sorted(
                [(tid, stats) for tid, stats in self.usage_stats.items()],
                key=lambda x: x[1]["usage_count"],
                reverse=True,
            )[:5],
            "template_summary": {
                tid: {
                    "name": template.name,
                    "category": template.category,
                    "complexity": template.complexity,
                    "components": len(template.components),
                }
                for tid, template in self.templates.items()
            },
        }


async def demo_workflow_templates():
    """Demonstrate AMNU workflow templates"""
    print("🏗️  AMNU Production Workflow Templates Demo")
    print("=" * 60)

    # Initialize template library
    template_library = AmmuWorkflowTemplateLibrary()

    # Initialize AMNU
    amnu = AmmuUnifiedOrchestrator()
    await amnu.initialize()

    print(f"\n📚 Available Templates: {len(template_library.templates)}")
    print(f"📂 Categories: {', '.join(template_library.get_categories())}")

    # Display available templates
    print(f"\n🏷️  Template Catalog:")
    for category in template_library.get_categories():
        templates = template_library.list_templates(category)
        print(f"\n   📂 {category.upper()}:")
        for template in templates:
            complexity_icon = (
                "🟢"
                if template.complexity == "low"
                else "🟡"
                if template.complexity == "medium"
                else "🔴"
            )
            print(f"      {complexity_icon} {template.name}")
            print(f"         • {template.description}")
            print(f"         • Duration: {template.estimated_duration}")
            print(f"         • Components: {', '.join(template.components)}")

    # Demo template execution
    print(f"\n🚀 Executing Sample Templates...")

    # Test data sync template
    print(f"\n   🔄 Testing Data Synchronization Template...")
    result1 = await template_library.execute_template_workflow(
        amnu,
        "data_sync",
        "Demo Data Sync Workflow",
        {
            "source_systems": ["demo_crm", "demo_inventory"],
            "target_system": "demo_warehouse",
            "demo_mode": True,
        },
    )

    success_icon = "✅" if result1.success else "❌"
    print(
        f"      {success_icon} Data Sync: {result1.execution_time:.2f}s ({', '.join(result1.components_used)})"
    )

    # Test API orchestration template
    print(f"\n   🔗 Testing API Orchestration Template...")
    result2 = await template_library.execute_template_workflow(
        amnu,
        "api_orchestration",
        "Demo API Orchestration Workflow",
        {
            "apis": [
                {"name": "demo_service_1", "endpoint": "/api/demo1"},
                {"name": "demo_service_2", "endpoint": "/api/demo2"},
            ],
            "demo_mode": True,
        },
    )

    success_icon = "✅" if result2.success else "❌"
    print(
        f"      {success_icon} API Orchestration: {result2.execution_time:.2f}s ({', '.join(result2.components_used)})"
    )

    # Test health monitoring template
    print(f"\n   💊 Testing Health Monitoring Template...")
    result3 = await template_library.execute_template_workflow(
        amnu,
        "health_monitoring",
        "Demo Health Monitoring Workflow",
        {"monitored_services": ["demo_api", "demo_db"], "demo_mode": True},
    )

    success_icon = "✅" if result3.success else "❌"
    print(
        f"      {success_icon} Health Monitoring: {result3.execution_time:.2f}s ({', '.join(result3.components_used)})"
    )

    # Generate and display report
    print(f"\n📊 Template Usage Report:")
    report = template_library.generate_template_report()

    print(f"   • Total Templates: {report['total_templates']}")
    print(f"   • Categories: {len(report['categories'])}")
    print(f"   • Templates Used: {len(report['usage_statistics'])}")

    if report["top_templates"]:
        print(f"   • Most Used Templates:")
        for template_id, stats in report["top_templates"][:3]:
            template = template_library.get_template(template_id)
            print(
                f"     - {template.name}: {stats['usage_count']} uses, {stats['success_rate']:.1%} success rate"
            )

    print(f"\n📁 Template Data Saved to: /Users/nguythe/AiCan_2.0/data/amnu/templates/")

    # Save template report
    template_dir = Path("/Users/nguythe/AiCan_2.0/data/amnu/templates")
    template_dir.mkdir(parents=True, exist_ok=True)

    report_file = (
        template_dir
        / f"template_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )
    with open(report_file, "w") as f:
        json.dump(report, f, indent=2, default=str)

    print(f"\n✨ AMNU Workflow Templates Demo Complete!")


if __name__ == "__main__":
    asyncio.run(demo_workflow_templates())
