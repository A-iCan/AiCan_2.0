"""
Workflow Configuration Agent

This agent automates workflow template creation, agent coordination patterns,
and monitoring setup for the AiCan 2.0 system.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for workflow configuration operations.
"""

import asyncio
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from aican.agents.registry_utils import register_agent
from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType, Task, TaskStatus


class WorkflowType(Enum):
    """Types of workflows that can be configured"""

    DEVELOPMENT = "development"
    DEPLOYMENT = "deployment"
    MONITORING = "monitoring"
    INTEGRATION = "integration"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    SECURITY = "security"


class CoordinationPattern(Enum):
    """Agent coordination patterns"""

    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    HIERARCHICAL = "hierarchical"
    PIPELINE = "pipeline"
    EVENT_DRIVEN = "event_driven"
    MESH = "mesh"


@dataclass
class WorkflowTemplate:
    """Workflow template definition"""

    id: str
    name: str
    description: str
    type: WorkflowType
    coordination_pattern: CoordinationPattern
    agents: List[str]
    steps: List[Dict[str, Any]]
    triggers: List[Dict[str, Any]]
    outputs: List[str]
    metadata: Dict[str, Any]
    created_at: datetime
    version: str = "1.0"


@dataclass
class AgentCoordinationConfig:
    """Agent coordination configuration"""

    primary_agent: str
    secondary_agents: List[str]
    coordination_mode: CoordinationPattern
    timeout_seconds: int
    retry_attempts: int
    escalation_rules: Dict[str, Any]
    health_check_interval: int


@register_agent("workflow_configuration", aliases=["workflow_config"])
class WorkflowConfigurationAgent(BaseSpecializedAgent):
    """Agent specialized in workflow configuration and template creation"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "workflow_template_creation": 0.95,
            "agent_coordination_setup": 0.93,
            "monitoring_configuration": 0.91,
            "automation_pipeline_design": 0.92,
            "integration_orchestration": 0.89,
            "health_check_setup": 0.90,
            "workflow_optimization": 0.88,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Configure workflows based on requirements"""
        task = state["tasks"][-1]
        workflow_requirements = self._analyze_workflow_requirements(task["description"])

        # Create workflow templates
        tu_agent_oversight_enabled = state.get("domain_context", {}).get(
            "tu_agent_oversight_enabled", False
        )
        templates = await self._create_workflow_templates(
            workflow_requirements, tu_agent_oversight_enabled
        )

        # Set up agent coordination
        coordination_configs = await self._setup_agent_coordination(
            workflow_requirements
        )

        # Configure monitoring
        monitoring_config = await self._configure_monitoring(workflow_requirements)

        # Create configuration artifact
        artifact = Artifact(
            id=f"workflow_config_{datetime.now().timestamp()}",
            type=ArtifactType.CONFIGURATION,
            content={
                "templates": [asdict(t) for t in templates],
                "coordination": [asdict(c) for c in coordination_configs],
                "monitoring": monitoring_config,
                "deployment_scripts": self._generate_deployment_scripts(templates),
                "health_checks": self._generate_health_checks(templates),
            },
            metadata={
                "workflows_configured": len(templates),
                "agents_coordinated": len(coordination_configs),
                "configuration_type": "complete_workflow_setup",
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="configured",
            confidence_score=0.92,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.92,
            "configuration_summary": {
                "templates_created": len(templates),
                "coordination_patterns": len(
                    set(t.coordination_pattern for t in templates)
                ),
                "monitoring_enabled": True,
                "health_checks_configured": True,
            },
        }

    def _analyze_workflow_requirements(self, description: str) -> Dict[str, Any]:
        """Analyze workflow configuration requirements"""
        requirements = {
            "workflow_types": [],
            "coordination_patterns": [],
            "agents_needed": [],
            "integration_points": [],
            "monitoring_level": "standard",
            "automation_level": "high",
        }

        # Detect workflow types
        workflow_keywords = {
            "development": ["dev", "code", "build", "test"],
            "deployment": ["deploy", "release", "production", "staging"],
            "monitoring": ["monitor", "health", "metrics", "alerts"],
            "integration": ["integrate", "api", "webhook", "sync"],
            "testing": ["test", "qa", "validation", "verify"],
            "documentation": ["docs", "document", "readme", "guide"],
            "security": ["security", "auth", "permission", "secure"],
        }

        description_lower = description.lower()
        for workflow_type, keywords in workflow_keywords.items():
            if any(keyword in description_lower for keyword in keywords):
                requirements["workflow_types"].append(workflow_type)

        # Detect coordination patterns
        if "sequential" in description_lower or "step by step" in description_lower:
            requirements["coordination_patterns"].append("sequential")
        if "parallel" in description_lower or "concurrent" in description_lower:
            requirements["coordination_patterns"].append("parallel")
        if "hierarchical" in description_lower or "hierarchy" in description_lower:
            requirements["coordination_patterns"].append("hierarchical")

        # Default to hierarchical if none specified
        if not requirements["coordination_patterns"]:
            requirements["coordination_patterns"].append("hierarchical")

        # Detect monitoring requirements
        if (
            "high availability" in description_lower
            or "enterprise" in description_lower
        ):
            requirements["monitoring_level"] = "enterprise"
        elif "basic" in description_lower or "simple" in description_lower:
            requirements["monitoring_level"] = "basic"

        return requirements

    async def _create_workflow_templates(
        self, requirements: Dict[str, Any], tu_agent_oversight_enabled: bool
    ) -> List[WorkflowTemplate]:
        """Create workflow templates based on requirements"""
        await asyncio.sleep(0.2)  # Simulate template generation

        templates = []

        for workflow_type in requirements["workflow_types"]:
            template = self._create_template_for_type(
                workflow_type, requirements, tu_agent_oversight_enabled
            )
            templates.append(template)

        # Always include a master orchestration template
        master_template = self._create_master_orchestration_template(
            requirements, tu_agent_oversight_enabled
        )
        templates.append(master_template)

        return templates

    def _create_template_for_type(
        self,
        workflow_type: str,
        requirements: Dict[str, Any],
        tu_agent_oversight_enabled: bool,
    ) -> WorkflowTemplate:
        """Create a specific workflow template"""
        template_id = (
            f"{workflow_type}_workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )

        if workflow_type == "development":
            return WorkflowTemplate(
                id=template_id,
                name="Development Workflow",
                description="Complete software development workflow with code generation, testing, and review",
                type=WorkflowType.DEVELOPMENT,
                coordination_pattern=CoordinationPattern.SEQUENTIAL,
                agents=[
                    "CodeGenerationAgent",
                    "TestGenerationAgent",
                    "CodeAnalysisAgent",
                    "DocumentationAgent",
                ],
                steps=[
                    {
                        "step": 1,
                        "agent": "CodeGenerationAgent",
                        "action": "generate_code",
                        "inputs": ["requirements"],
                        "outputs": ["code_artifact"],
                    },
                    {
                        "step": 2,
                        "agent": "TestGenerationAgent",
                        "action": "generate_tests",
                        "inputs": ["code_artifact"],
                        "outputs": ["test_suite"],
                    },
                    {
                        "step": 3,
                        "agent": "CodeAnalysisAgent",
                        "action": "analyze_code",
                        "inputs": ["code_artifact"],
                        "outputs": ["analysis_report"],
                    },
                    {
                        "step": 4,
                        "agent": "DocumentationAgent",
                        "action": "generate_docs",
                        "inputs": ["code_artifact", "analysis_report"],
                        "outputs": ["documentation"],
                    },
                ],
                triggers=[
                    {
                        "type": "manual",
                        "description": "User initiates development task",
                    },
                    {"type": "api", "endpoint": "/workflows/development/start"},
                    {"type": "webhook", "source": "notion", "event": "task_created"},
                ],
                outputs=[
                    "code_artifact",
                    "test_suite",
                    "analysis_report",
                    "documentation",
                ],
                metadata={
                    "estimated_duration": "10-30 minutes",
                    "complexity": "medium",
                    "success_criteria": ["code_quality > 0.8", "test_coverage > 80%"],
                },
                created_at=datetime.now(),
            )

        elif workflow_type == "deployment":
            return WorkflowTemplate(
                id=template_id,
                name="Deployment Workflow",
                description="Automated deployment pipeline with environment management",
                type=WorkflowType.DEPLOYMENT,
                coordination_pattern=CoordinationPattern.PIPELINE,
                agents=[
                    "DeploymentOrchestrationAgent",
                    "EnvironmentAgent",
                    "MonitoringAgent",
                ],
                steps=[
                    {
                        "step": 1,
                        "agent": "DeploymentOrchestrationAgent",
                        "action": "prepare_deployment",
                        "inputs": ["code_artifacts", "environment_config"],
                        "outputs": ["deployment_plan"],
                    },
                    {
                        "step": 2,
                        "agent": "EnvironmentAgent",
                        "action": "setup_environment",
                        "inputs": ["deployment_plan"],
                        "outputs": ["environment_ready"],
                    },
                    {
                        "step": 3,
                        "agent": "DeploymentOrchestrationAgent",
                        "action": "execute_deployment",
                        "inputs": ["deployment_plan", "environment_ready"],
                        "outputs": ["deployment_result"],
                    },
                    {
                        "step": 4,
                        "agent": "MonitoringAgent",
                        "action": "verify_deployment",
                        "inputs": ["deployment_result"],
                        "outputs": ["health_status"],
                    },
                ],
                triggers=[
                    {"type": "git", "event": "push", "branch": "main"},
                    {"type": "schedule", "cron": "0 2 * * *"},
                    {"type": "api", "endpoint": "/workflows/deployment/start"},
                ],
                outputs=["deployment_result", "health_status"],
                metadata={
                    "estimated_duration": "5-15 minutes",
                    "complexity": "high",
                    "rollback_enabled": True,
                },
                created_at=datetime.now(),
            )

        elif workflow_type == "monitoring":
            return WorkflowTemplate(
                id=template_id,
                name="Monitoring Workflow",
                description="Continuous monitoring with health checks and alerting",
                type=WorkflowType.MONITORING,
                coordination_pattern=CoordinationPattern.EVENT_DRIVEN,
                agents=["MonitoringWorkflowAgent", "AlertAgent", "HealthCheckAgent"],
                steps=[
                    {
                        "step": 1,
                        "agent": "HealthCheckAgent",
                        "action": "perform_health_checks",
                        "inputs": ["system_endpoints"],
                        "outputs": ["health_results"],
                    },
                    {
                        "step": 2,
                        "agent": "MonitoringWorkflowAgent",
                        "action": "analyze_metrics",
                        "inputs": ["health_results", "performance_metrics"],
                        "outputs": ["analysis_results"],
                    },
                    {
                        "step": 3,
                        "agent": "AlertAgent",
                        "action": "process_alerts",
                        "inputs": ["analysis_results"],
                        "outputs": ["alerts_sent"],
                        "condition": "issues_detected",
                    },
                ],
                triggers=[
                    {"type": "schedule", "interval": "30s"},
                    {"type": "event", "source": "system", "event": "error_detected"},
                    {
                        "type": "threshold",
                        "metric": "response_time",
                        "operator": ">",
                        "value": 1000,
                    },
                ],
                outputs=["health_results", "analysis_results", "alerts_sent"],
                metadata={
                    "estimated_duration": "continuous",
                    "complexity": "low",
                    "critical": True,
                },
                created_at=datetime.now(),
            )

        elif workflow_type == "integration":
            return WorkflowTemplate(
                id=template_id,
                name="Integration Workflow",
                description="External system integration with API synchronization",
                type=WorkflowType.INTEGRATION,
                coordination_pattern=CoordinationPattern.MESH,
                agents=["IntegrationWorkflowAgent", "APIAgent", "SyncAgent"],
                steps=[
                    {
                        "step": 1,
                        "agent": "IntegrationWorkflowAgent",
                        "action": "configure_integrations",
                        "inputs": ["integration_config"],
                        "outputs": ["integration_setup"],
                    },
                    {
                        "step": 2,
                        "agent": "APIAgent",
                        "action": "establish_connections",
                        "inputs": ["integration_setup"],
                        "outputs": ["api_connections"],
                    },
                    {
                        "step": 3,
                        "agent": "SyncAgent",
                        "action": "synchronize_data",
                        "inputs": ["api_connections"],
                        "outputs": ["sync_results"],
                    },
                ],
                triggers=[
                    {"type": "webhook", "source": "external_api"},
                    {"type": "schedule", "interval": "5m"},
                    {"type": "event", "source": "notion", "event": "data_updated"},
                ],
                outputs=["integration_setup", "api_connections", "sync_results"],
                metadata={
                    "estimated_duration": "2-10 minutes",
                    "complexity": "medium",
                    "external_dependencies": True,
                },
                created_at=datetime.now(),
            )

        else:
            # Generic template
            return WorkflowTemplate(
                id=template_id,
                name=f"{workflow_type.title()} Workflow",
                description=f"Generic {workflow_type} workflow template",
                type=WorkflowType(workflow_type),
                coordination_pattern=CoordinationPattern.SEQUENTIAL,
                agents=["GenericAgent"],
                steps=[
                    {
                        "step": 1,
                        "agent": "GenericAgent",
                        "action": f"execute_{workflow_type}",
                        "inputs": ["task_input"],
                        "outputs": ["task_output"],
                    }
                ],
                triggers=[
                    {
                        "type": "manual",
                        "description": f"User initiates {workflow_type} task",
                    }
                ],
                outputs=["task_output"],
                metadata={
                    "estimated_duration": "5-20 minutes",
                    "complexity": "medium",
                    "tu_agent_oversight": tu_agent_oversight_enabled,
                },
                created_at=datetime.now(),
            )

    def _create_master_orchestration_template(
        self, requirements: Dict[str, Any], tu_agent_oversight_enabled: bool
    ) -> WorkflowTemplate:
        """Create master orchestration workflow template"""
        return WorkflowTemplate(
            id=f"master_orchestration_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            name="Master Orchestration Workflow",
            description="Tu Agent orchestrates all workflow coordination and management",
            type=WorkflowType.INTEGRATION,
            coordination_pattern=CoordinationPattern.HIERARCHICAL,
            agents=[
                "TuNotionAgent",
                "WorkflowConfigurationAgent",
                "MonitoringWorkflowAgent",
            ],
            steps=[
                {
                    "step": 1,
                    "agent": "TuNotionAgent",
                    "action": "analyze_requirements",
                    "inputs": ["user_request"],
                    "outputs": ["workflow_plan"],
                },
                {
                    "step": 2,
                    "agent": "WorkflowConfigurationAgent",
                    "action": "configure_workflows",
                    "inputs": ["workflow_plan"],
                    "outputs": ["workflow_configuration"],
                },
                {
                    "step": 3,
                    "agent": "TuNotionAgent",
                    "action": "execute_workflows",
                    "inputs": ["workflow_configuration"],
                    "outputs": ["execution_results"],
                },
                {
                    "step": 4,
                    "agent": "MonitoringWorkflowAgent",
                    "action": "monitor_execution",
                    "inputs": ["execution_results"],
                    "outputs": ["monitoring_report"],
                },
            ],
            triggers=[
                {"type": "api", "endpoint": "/workflows/master/start"},
                {"type": "webhook", "source": "claude_code"},
                {"type": "event", "source": "tu_agent", "event": "workflow_request"},
            ],
            outputs=[
                "workflow_plan",
                "workflow_configuration",
                "execution_results",
                "monitoring_report",
            ],
            metadata={
                "estimated_duration": "variable",
                "complexity": "high",
                "master_workflow": True,
                "tu_agent_oversight": True,
            },
            created_at=datetime.now(),
        )

    async def _setup_agent_coordination(
        self, requirements: Dict[str, Any]
    ) -> List[AgentCoordinationConfig]:
        """Set up agent coordination configurations"""
        await asyncio.sleep(0.1)

        configs = []

        # Tu Agent as master coordinator
        master_config = AgentCoordinationConfig(
            primary_agent="TuNotionAgent",
            secondary_agents=[
                "WorkflowConfigurationAgent",
                "DeploymentOrchestrationAgent",
                "IntegrationWorkflowAgent",
                "MonitoringWorkflowAgent",
            ],
            coordination_mode=CoordinationPattern.HIERARCHICAL,
            timeout_seconds=300,
            retry_attempts=3,
            escalation_rules={
                "timeout": "escalate_to_user",
                "failure": "retry_with_different_agent",
                "critical_error": "immediate_user_notification",
            },
            health_check_interval=30,
        )
        configs.append(master_config)

        # Development team coordination
        dev_config = AgentCoordinationConfig(
            primary_agent="CodeGenerationAgent",
            secondary_agents=[
                "TestGenerationAgent",
                "CodeAnalysisAgent",
                "DocumentationAgent",
            ],
            coordination_mode=CoordinationPattern.SEQUENTIAL,
            timeout_seconds=180,
            retry_attempts=2,
            escalation_rules={
                "timeout": "escalate_to_tu_agent",
                "failure": "retry_once",
            },
            health_check_interval=60,
        )
        configs.append(dev_config)

        # Deployment team coordination
        deploy_config = AgentCoordinationConfig(
            primary_agent="DeploymentOrchestrationAgent",
            secondary_agents=["EnvironmentAgent", "MonitoringAgent"],
            coordination_mode=CoordinationPattern.PIPELINE,
            timeout_seconds=600,
            retry_attempts=1,
            escalation_rules={
                "timeout": "escalate_to_tu_agent",
                "failure": "immediate_escalation",
            },
            health_check_interval=15,
        )
        configs.append(deploy_config)

        return configs

    async def _configure_monitoring(
        self, requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Configure monitoring for workflows"""
        await asyncio.sleep(0.05)

        monitoring_level = requirements.get("monitoring_level", "standard")

        base_config = {
            "health_checks": {
                "enabled": True,
                "interval_seconds": 30,
                "timeout_seconds": 10,
                "retry_attempts": 3,
            },
            "metrics": {
                "performance": True,
                "resource_usage": True,
                "error_rates": True,
                "response_times": True,
            },
            "alerting": {
                "enabled": True,
                "channels": ["log", "webhook"],
                "severity_levels": ["info", "warning", "error", "critical"],
            },
            "logging": {"level": "INFO", "format": "structured", "retention_days": 30},
        }

        if monitoring_level == "enterprise":
            base_config.update(
                {
                    "advanced_metrics": {
                        "distributed_tracing": True,
                        "custom_metrics": True,
                        "business_metrics": True,
                    },
                    "alerting": {
                        "enabled": True,
                        "channels": ["log", "webhook", "email", "slack"],
                        "severity_levels": [
                            "debug",
                            "info",
                            "warning",
                            "error",
                            "critical",
                        ],
                        "escalation_rules": True,
                    },
                    "dashboards": {
                        "enabled": True,
                        "real_time": True,
                        "custom_views": True,
                    },
                }
            )
        elif monitoring_level == "basic":
            base_config["health_checks"]["interval_seconds"] = 60
            base_config["metrics"] = {"performance": True, "error_rates": True}
            base_config["alerting"]["channels"] = ["log"]

        return base_config

    def _generate_deployment_scripts(
        self, templates: List[WorkflowTemplate]
    ) -> Dict[str, str]:
        """Generate deployment scripts for workflows"""
        scripts = {}

        # Master deployment script
        scripts[
            "deploy_all.sh"
        ] = f"""#!/bin/bash
# AiCan 2.0 Workflow Deployment Script
# Generated: {datetime.now().isoformat()}

set -e

echo "Starting AiCan 2.0 workflow deployment..."

# Deploy workflow configurations
python3 -m aican.deployment.deploy_workflows \\
    --config-dir ./workflow_configs \\
    --environment production \\
    --monitoring-enabled

# Start agent coordination
python3 -m aican.agents.start_coordination \\
    --master-agent TuNotionAgent \\
    --coordination-mode hierarchical

# Verify deployment
python3 -m aican.monitoring.verify_deployment \\
    --workflows {','.join(t.id for t in templates)}

echo "Workflow deployment completed successfully!"
"""

        # Individual workflow deployment
        for template in templates:
            scripts[
                f"deploy_{template.type.value}.sh"
            ] = f"""#!/bin/bash
# Deploy {template.name}
# Generated: {datetime.now().isoformat()}

echo "Deploying {template.name}..."

python3 -m aican.workflows.deploy \\
    --template-id {template.id} \\
    --coordination-pattern {template.coordination_pattern.value} \\
    --agents {','.join(template.agents)}

echo "{template.name} deployed successfully!"
"""

        # Docker deployment
        scripts[
            "docker-compose.yml"
        ] = f"""version: '3.8'

services:
  aican-orchestrator:
    build: .
    environment:
      - AICAN_MODE=orchestrator
      - TU_AGENT_ENABLED=true
    ports:
      - "8000:8000"
    volumes:
      - ./workflow_configs:/app/configs
    depends_on:
      - redis
      - postgres

  aican-agents:
    build: .
    environment:
      - AICAN_MODE=agents
      - COORDINATION_MODE=hierarchical
    volumes:
      - ./workflow_configs:/app/configs
    depends_on:
      - aican-orchestrator

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=aican
      - POSTGRES_USER=aican
      - POSTGRES_PASSWORD=aican123
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
"""

        return scripts

    def _generate_health_checks(
        self, templates: List[WorkflowTemplate]
    ) -> Dict[str, Any]:
        """Generate health check configurations"""
        health_checks = {
            "global": {
                "endpoint": "/health",
                "interval": 30,
                "timeout": 10,
                "retry_attempts": 3,
                "success_threshold": 2,
                "failure_threshold": 3,
            },
            "workflows": {},
            "agents": {
                "TuNotionAgent": {
                    "endpoint": "/agents/tu/health",
                    "critical": True,
                    "interval": 15,
                },
                "WorkflowConfigurationAgent": {
                    "endpoint": "/agents/workflow-config/health",
                    "critical": False,
                    "interval": 60,
                },
            },
        }

        for template in templates:
            health_checks["workflows"][template.id] = {
                "endpoint": f"/workflows/{template.id}/health",
                "interval": 60,
                "timeout": 30,
                "expected_agents": template.agents,
                "success_criteria": {
                    "all_agents_healthy": True,
                    "workflow_responsive": True,
                    "recent_execution_successful": True,
                },
            }

        return health_checks
