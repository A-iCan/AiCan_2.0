#!/usr/bin/env python3
"""
Workflow Templates and Presets for AiCan 2.0

This module provides pre-configured workflow templates for common use cases,
making it easy to create and execute workflows without manual configuration.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
"""

import json

# Configure logging
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from aican.workflows.complete_workflow_system import WorkflowConfiguration

logger = logging.getLogger(__name__)


class WorkflowTemplateCategory(Enum):
    """Categories of workflow templates"""

    DATA_PROCESSING = auto()
    CODE_DEVELOPMENT = auto()
    DEVOPS = auto()
    MACHINE_LEARNING = auto()
    ANALYSIS = auto()
    AUTOMATION = auto()
    INTEGRATION = auto()
    MONITORING = auto()


@dataclass
class WorkflowTemplate:
    """Workflow template definition"""

    template_id: str
    name: str
    description: str
    category: WorkflowTemplateCategory
    version: str = "1.0.0"
    author: str = "system"
    tags: List[str] = field(default_factory=list)

    # Template configuration
    base_config: Dict[str, Any] = field(default_factory=dict)
    required_tools: List[str] = field(default_factory=list)
    required_agents: List[str] = field(default_factory=list)

    # Customization options
    parameters: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    # Usage metadata
    usage_count: int = 0
    last_used: Optional[datetime] = None
    success_rate: float = 1.0


class WorkflowTemplateRegistry:
    """Registry for workflow templates"""

    def __init__(self):
        self.templates: Dict[str, WorkflowTemplate] = {}
        self._load_builtin_templates()

    def _load_builtin_templates(self) -> None:
        """Load built-in workflow templates"""

        # Data Processing Templates
        self.register_template(
            WorkflowTemplate(
                template_id="data_etl_pipeline",
                name="Data ETL Pipeline",
                description="Extract, Transform, and Load data pipeline",
                category=WorkflowTemplateCategory.DATA_PROCESSING,
                tags=["etl", "data", "pipeline"],
                base_config={
                    "workflow_type": "data_processing",
                    "priority": 7,
                    "goals": [
                        "Extract data from source",
                        "Validate data integrity",
                        "Transform data format",
                        "Load into destination",
                        "Generate processing report",
                    ],
                    "timeout_seconds": 600,
                    "enable_monitoring": True,
                    "enable_error_recovery": True,
                },
                required_tools=["DataTransformer", "DataValidator", "APIIntegrator"],
                required_agents=["workflow_execution_agent"],
                parameters={
                    "source": {
                        "type": "string",
                        "description": "Data source location",
                        "required": True,
                    },
                    "destination": {
                        "type": "string",
                        "description": "Data destination location",
                        "required": True,
                    },
                    "transform_type": {
                        "type": "string",
                        "description": "Type of transformation",
                        "default": "standard",
                        "options": ["standard", "custom", "advanced"],
                    },
                },
            )
        )

        self.register_template(
            WorkflowTemplate(
                template_id="batch_data_processing",
                name="Batch Data Processing",
                description="Process large datasets in batches",
                category=WorkflowTemplateCategory.DATA_PROCESSING,
                tags=["batch", "data", "processing"],
                base_config={
                    "workflow_type": "batch_processing",
                    "priority": 6,
                    "goals": [
                        "Split data into batches",
                        "Process batches in parallel",
                        "Aggregate results",
                        "Generate summary report",
                    ],
                    "timeout_seconds": 1800,
                    "enable_monitoring": True,
                    "constraints": {"max_batch_size": 1000, "parallel_batches": 4},
                },
                required_tools=["DataTransformer", "DataValidator"],
                parameters={
                    "input_data": {
                        "type": "string",
                        "description": "Input data path",
                        "required": True,
                    },
                    "batch_size": {
                        "type": "integer",
                        "description": "Size of each batch",
                        "default": 100,
                    },
                },
            )
        )

        # Code Development Templates
        self.register_template(
            WorkflowTemplate(
                template_id="code_quality_review",
                name="Code Quality Review",
                description="Comprehensive code quality analysis and review",
                category=WorkflowTemplateCategory.CODE_DEVELOPMENT,
                tags=["code", "quality", "review"],
                base_config={
                    "workflow_type": "code_analysis",
                    "priority": 8,
                    "goals": [
                        "Analyze code complexity",
                        "Check coding standards",
                        "Detect potential bugs",
                        "Identify security vulnerabilities",
                        "Generate quality report",
                    ],
                    "timeout_seconds": 300,
                    "enable_monitoring": True,
                },
                required_tools=["CodeQualityAnalyzer", "SecurityAnalyzer"],
                required_agents=["workflow_planning_agent", "workflow_synthesis_agent"],
                parameters={
                    "code_path": {
                        "type": "string",
                        "description": "Path to code directory",
                        "required": True,
                    },
                    "language": {
                        "type": "string",
                        "description": "Programming language",
                        "required": True,
                        "options": ["python", "javascript", "java", "go", "rust"],
                    },
                    "standards": {
                        "type": "array",
                        "description": "Coding standards to check",
                        "default": ["pep8", "security", "performance"],
                    },
                },
            )
        )

        self.register_template(
            WorkflowTemplate(
                template_id="automated_testing",
                name="Automated Testing Pipeline",
                description="Run comprehensive automated tests",
                category=WorkflowTemplateCategory.CODE_DEVELOPMENT,
                tags=["testing", "automation", "ci"],
                base_config={
                    "workflow_type": "testing",
                    "priority": 9,
                    "goals": [
                        "Run unit tests",
                        "Execute integration tests",
                        "Perform load testing",
                        "Generate coverage report",
                        "Create test summary",
                    ],
                    "timeout_seconds": 900,
                    "enable_monitoring": True,
                    "enable_error_recovery": True,
                },
                required_tools=["TestingFramework", "CodeQualityAnalyzer"],
                parameters={
                    "project_path": {
                        "type": "string",
                        "description": "Project directory path",
                        "required": True,
                    },
                    "test_types": {
                        "type": "array",
                        "description": "Types of tests to run",
                        "default": ["unit", "integration"],
                    },
                    "coverage_threshold": {
                        "type": "number",
                        "description": "Minimum coverage percentage",
                        "default": 80,
                    },
                },
            )
        )

        # DevOps Templates
        self.register_template(
            WorkflowTemplate(
                template_id="ci_cd_pipeline",
                name="CI/CD Pipeline",
                description="Continuous Integration and Deployment pipeline",
                category=WorkflowTemplateCategory.DEVOPS,
                tags=["cicd", "deployment", "automation"],
                base_config={
                    "workflow_type": "deployment",
                    "priority": 10,
                    "goals": [
                        "Pull latest code",
                        "Run automated tests",
                        "Build application",
                        "Deploy to environment",
                        "Verify deployment",
                        "Send notifications",
                    ],
                    "timeout_seconds": 1200,
                    "enable_monitoring": True,
                    "enable_error_recovery": True,
                    "require_tu_approval": True,
                },
                required_tools=["TestingFramework", "DeploymentManager"],
                required_agents=[
                    "workflow_execution_agent",
                    "workflow_monitoring_agent",
                ],
                parameters={
                    "repository": {
                        "type": "string",
                        "description": "Git repository URL",
                        "required": True,
                    },
                    "branch": {
                        "type": "string",
                        "description": "Branch to deploy",
                        "default": "main",
                    },
                    "environment": {
                        "type": "string",
                        "description": "Target environment",
                        "required": True,
                        "options": ["dev", "staging", "production"],
                    },
                },
            )
        )

        self.register_template(
            WorkflowTemplate(
                template_id="infrastructure_provisioning",
                name="Infrastructure Provisioning",
                description="Provision cloud infrastructure resources",
                category=WorkflowTemplateCategory.DEVOPS,
                tags=["infrastructure", "cloud", "provisioning"],
                base_config={
                    "workflow_type": "infrastructure",
                    "priority": 9,
                    "goals": [
                        "Validate infrastructure configuration",
                        "Create network resources",
                        "Provision compute resources",
                        "Configure security groups",
                        "Set up monitoring",
                        "Generate infrastructure report",
                    ],
                    "timeout_seconds": 1800,
                    "enable_monitoring": True,
                    "require_tu_approval": True,
                },
                required_tools=["APIIntegrator", "DeploymentManager"],
                parameters={
                    "cloud_provider": {
                        "type": "string",
                        "description": "Cloud provider",
                        "required": True,
                        "options": ["aws", "azure", "gcp"],
                    },
                    "config_file": {
                        "type": "string",
                        "description": "Infrastructure configuration file",
                        "required": True,
                    },
                },
            )
        )

        # Machine Learning Templates
        self.register_template(
            WorkflowTemplate(
                template_id="ml_training_pipeline",
                name="ML Model Training Pipeline",
                description="Train and evaluate machine learning models",
                category=WorkflowTemplateCategory.MACHINE_LEARNING,
                tags=["ml", "training", "model"],
                base_config={
                    "workflow_type": "ml_training",
                    "priority": 8,
                    "goals": [
                        "Load and preprocess data",
                        "Split into train/test sets",
                        "Train model",
                        "Evaluate performance",
                        "Optimize hyperparameters",
                        "Save model artifacts",
                    ],
                    "timeout_seconds": 3600,
                    "enable_monitoring": True,
                    "resource_limits": {"memory_gb": 16, "cpu_cores": 8},
                },
                required_tools=["MLModel", "DataTransformer"],
                parameters={
                    "dataset_path": {
                        "type": "string",
                        "description": "Path to training dataset",
                        "required": True,
                    },
                    "model_type": {
                        "type": "string",
                        "description": "Type of ML model",
                        "required": True,
                        "options": ["classification", "regression", "clustering"],
                    },
                    "metrics": {
                        "type": "array",
                        "description": "Evaluation metrics",
                        "default": ["accuracy", "precision", "recall"],
                    },
                },
            )
        )

        # Analysis Templates
        self.register_template(
            WorkflowTemplate(
                template_id="system_performance_analysis",
                name="System Performance Analysis",
                description="Analyze system performance and generate insights",
                category=WorkflowTemplateCategory.ANALYSIS,
                tags=["performance", "analysis", "monitoring"],
                base_config={
                    "workflow_type": "analysis",
                    "priority": 7,
                    "goals": [
                        "Collect performance metrics",
                        "Analyze resource utilization",
                        "Identify bottlenecks",
                        "Generate optimization recommendations",
                        "Create performance report",
                    ],
                    "timeout_seconds": 600,
                    "enable_monitoring": True,
                },
                required_tools=["SystemMonitor", "DataValidator"],
                required_agents=[
                    "workflow_monitoring_agent",
                    "workflow_synthesis_agent",
                ],
                parameters={
                    "target_system": {
                        "type": "string",
                        "description": "System to analyze",
                        "required": True,
                    },
                    "duration": {
                        "type": "integer",
                        "description": "Analysis duration in seconds",
                        "default": 300,
                    },
                    "metrics": {
                        "type": "array",
                        "description": "Metrics to collect",
                        "default": ["cpu", "memory", "disk", "network"],
                    },
                },
            )
        )

        # Automation Templates
        self.register_template(
            WorkflowTemplate(
                template_id="scheduled_automation",
                name="Scheduled Automation Workflow",
                description="Automated workflow for scheduled tasks",
                category=WorkflowTemplateCategory.AUTOMATION,
                tags=["automation", "scheduled", "recurring"],
                base_config={
                    "workflow_type": "automation",
                    "priority": 5,
                    "goals": [
                        "Execute scheduled tasks",
                        "Process results",
                        "Send notifications",
                        "Archive outputs",
                    ],
                    "timeout_seconds": 1800,
                    "enable_monitoring": True,
                },
                required_tools=["FileManager", "APIIntegrator"],
                parameters={
                    "tasks": {
                        "type": "array",
                        "description": "List of tasks to execute",
                        "required": True,
                    },
                    "schedule": {
                        "type": "string",
                        "description": "Cron expression for scheduling",
                        "default": "0 0 * * *",
                    },
                },
            )
        )

        # Integration Templates
        self.register_template(
            WorkflowTemplate(
                template_id="api_integration",
                name="API Integration Workflow",
                description="Integrate with external APIs and services",
                category=WorkflowTemplateCategory.INTEGRATION,
                tags=["api", "integration", "external"],
                base_config={
                    "workflow_type": "integration",
                    "priority": 6,
                    "goals": [
                        "Configure API connections",
                        "Authenticate with services",
                        "Fetch data from APIs",
                        "Transform and validate data",
                        "Store processed results",
                    ],
                    "timeout_seconds": 600,
                    "enable_monitoring": True,
                    "enable_error_recovery": True,
                },
                required_tools=["APIIntegrator", "DataTransformer", "DataValidator"],
                parameters={
                    "api_endpoints": {
                        "type": "array",
                        "description": "API endpoints to integrate",
                        "required": True,
                    },
                    "auth_method": {
                        "type": "string",
                        "description": "Authentication method",
                        "default": "api_key",
                        "options": ["api_key", "oauth", "basic"],
                    },
                },
            )
        )

        # Monitoring Templates
        self.register_template(
            WorkflowTemplate(
                template_id="health_check_monitoring",
                name="Health Check Monitoring",
                description="Monitor system health and availability",
                category=WorkflowTemplateCategory.MONITORING,
                tags=["monitoring", "health", "availability"],
                base_config={
                    "workflow_type": "monitoring",
                    "priority": 8,
                    "goals": [
                        "Check service availability",
                        "Monitor resource usage",
                        "Verify API endpoints",
                        "Check database connections",
                        "Generate health report",
                    ],
                    "timeout_seconds": 300,
                    "enable_monitoring": True,
                },
                required_tools=["SystemMonitor", "APIIntegrator", "DatabaseOperator"],
                required_agents=["workflow_monitoring_agent"],
                parameters={
                    "services": {
                        "type": "array",
                        "description": "Services to monitor",
                        "required": True,
                    },
                    "check_interval": {
                        "type": "integer",
                        "description": "Check interval in seconds",
                        "default": 60,
                    },
                    "alert_threshold": {
                        "type": "integer",
                        "description": "Consecutive failures before alert",
                        "default": 3,
                    },
                },
            )
        )

    def register_template(self, template: WorkflowTemplate) -> None:
        """Register a workflow template"""
        self.templates[template.template_id] = template
        logger.info(f"Registered workflow template: {template.name}")

    def get_template(self, template_id: str) -> Optional[WorkflowTemplate]:
        """Get a template by ID"""
        return self.templates.get(template_id)

    def list_templates(
        self, category: Optional[WorkflowTemplateCategory] = None
    ) -> List[WorkflowTemplate]:
        """List available templates"""
        templates = list(self.templates.values())

        if category:
            templates = [t for t in templates if t.category == category]

        return templates

    def search_templates(self, query: str) -> List[WorkflowTemplate]:
        """Search templates by name, description, or tags"""
        query_lower = query.lower()
        results = []

        for template in self.templates.values():
            if (
                query_lower in template.name.lower()
                or query_lower in template.description.lower()
                or any(query_lower in tag for tag in template.tags)
            ):
                results.append(template)

        return results

    def create_workflow_from_template(
        self, template_id: str, name: str, parameters: Dict[str, Any]
    ) -> WorkflowConfiguration:
        """Create a workflow configuration from a template"""
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template not found: {template_id}")

        # Validate required parameters
        for param_name, param_config in template.parameters.items():
            if param_config.get("required", False) and param_name not in parameters:
                raise ValueError(f"Required parameter missing: {param_name}")

        # Create base configuration
        config_dict = template.base_config.copy()
        config_dict["name"] = name
        config_dict["description"] = f"Created from template: {template.name}"

        # Apply parameter customizations
        if "goals" in config_dict and "{" in str(config_dict["goals"]):
            # Replace placeholders in goals
            goals = []
            for goal in config_dict["goals"]:
                for param_name, param_value in parameters.items():
                    goal = goal.replace(f"{{{param_name}}}", str(param_value))
                goals.append(goal)
            config_dict["goals"] = goals

        # Add metadata
        config_dict["metadata"] = {
            "template_id": template_id,
            "template_version": template.version,
            "parameters": parameters,
            "created_at": datetime.now().isoformat(),
        }

        # Create workflow configuration
        workflow_config = WorkflowConfiguration(**config_dict)

        # Update template usage
        template.usage_count += 1
        template.last_used = datetime.now()

        return workflow_config

    def export_template(self, template_id: str, path: Path) -> None:
        """Export a template to file"""
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template not found: {template_id}")

        template_dict = {
            "template_id": template.template_id,
            "name": template.name,
            "description": template.description,
            "category": template.category.name,
            "version": template.version,
            "author": template.author,
            "tags": template.tags,
            "base_config": template.base_config,
            "required_tools": template.required_tools,
            "required_agents": template.required_agents,
            "parameters": template.parameters,
        }

        with open(path, "w") as f:
            json.dump(template_dict, f, indent=2)

    def import_template(self, path: Path) -> str:
        """Import a template from file"""
        with open(path, "r") as f:
            template_dict = json.load(f)

        # Convert category string back to enum
        category = WorkflowTemplateCategory[template_dict["category"]]

        template = WorkflowTemplate(
            template_id=template_dict["template_id"],
            name=template_dict["name"],
            description=template_dict["description"],
            category=category,
            version=template_dict.get("version", "1.0.0"),
            author=template_dict.get("author", "imported"),
            tags=template_dict.get("tags", []),
            base_config=template_dict["base_config"],
            required_tools=template_dict.get("required_tools", []),
            required_agents=template_dict.get("required_agents", []),
            parameters=template_dict.get("parameters", {}),
        )

        self.register_template(template)
        return template.template_id


# Preset configurations for quick start
class WorkflowPresets:
    """Pre-configured workflow settings for common scenarios"""

    @staticmethod
    def development_preset() -> Dict[str, Any]:
        """Preset for development workflows"""
        return {
            "priority": 5,
            "timeout_seconds": 300,
            "enable_monitoring": True,
            "enable_error_recovery": True,
            "require_tu_approval": False,
            "resource_limits": {"cpu_cores": 2, "memory_gb": 4},
        }

    @staticmethod
    def production_preset() -> Dict[str, Any]:
        """Preset for production workflows"""
        return {
            "priority": 8,
            "timeout_seconds": 1800,
            "enable_monitoring": True,
            "enable_error_recovery": True,
            "require_tu_approval": True,
            "resource_limits": {"cpu_cores": 8, "memory_gb": 16},
            "constraints": {"require_encryption": True, "audit_logging": True},
        }

    @staticmethod
    def testing_preset() -> Dict[str, Any]:
        """Preset for testing workflows"""
        return {
            "priority": 6,
            "timeout_seconds": 600,
            "enable_monitoring": True,
            "enable_error_recovery": False,
            "require_tu_approval": False,
            "resource_limits": {"cpu_cores": 4, "memory_gb": 8},
        }

    @staticmethod
    def batch_processing_preset() -> Dict[str, Any]:
        """Preset for batch processing workflows"""
        return {
            "priority": 4,
            "timeout_seconds": 7200,
            "enable_monitoring": True,
            "enable_error_recovery": True,
            "require_tu_approval": False,
            "resource_limits": {"cpu_cores": 16, "memory_gb": 32},
            "constraints": {"max_parallel_tasks": 10, "checkpoint_interval": 100},
        }

    @staticmethod
    def real_time_preset() -> Dict[str, Any]:
        """Preset for real-time workflows"""
        return {
            "priority": 10,
            "timeout_seconds": 60,
            "enable_monitoring": True,
            "enable_error_recovery": True,
            "require_tu_approval": False,
            "resource_limits": {"cpu_cores": 4, "memory_gb": 8},
            "constraints": {"max_latency_ms": 100, "high_availability": True},
        }


def demonstrate_workflow_templates():
    """Demonstrate workflow templates"""
    logger.info("📋 Demonstrating Workflow Templates")

    # Create registry
    registry = WorkflowTemplateRegistry()

    # List all templates
    logger.info(f"\n📚 Available Templates: {len(registry.templates)}")
    for category in WorkflowTemplateCategory:
        templates = registry.list_templates(category)
        if templates:
            logger.info(f"\n{category.name}:")
            for template in templates:
                logger.info(f"  - {template.name}: {template.description}")

    # Search templates
    logger.info("\n🔍 Searching for 'data' templates:")
    results = registry.search_templates("data")
    for template in results:
        logger.info(f"  - {template.name}")

    # Create workflow from template
    logger.info("\n🚀 Creating workflow from template:")

    workflow_config = registry.create_workflow_from_template(
        template_id="data_etl_pipeline",
        name="Customer Data ETL",
        parameters={
            "source": "s3://data-bucket/customers",
            "destination": "postgres://db/customers",
            "transform_type": "advanced",
        },
    )

    logger.info(f"  Created workflow: {workflow_config.name}")
    logger.info(f"  Goals: {len(workflow_config.goals)}")
    logger.info(f"  Priority: {workflow_config.priority}")

    # Show presets
    logger.info("\n⚙️ Available Presets:")
    presets = [
        ("Development", WorkflowPresets.development_preset()),
        ("Production", WorkflowPresets.production_preset()),
        ("Testing", WorkflowPresets.testing_preset()),
        ("Batch Processing", WorkflowPresets.batch_processing_preset()),
        ("Real-time", WorkflowPresets.real_time_preset()),
    ]

    for name, preset in presets:
        logger.info(f"\n{name} Preset:")
        logger.info(f"  Priority: {preset['priority']}")
        logger.info(f"  Timeout: {preset['timeout_seconds']}s")
        logger.info(f"  Tu Approval: {preset.get('require_tu_approval', False)}")


if __name__ == "__main__":
    demonstrate_workflow_templates()
