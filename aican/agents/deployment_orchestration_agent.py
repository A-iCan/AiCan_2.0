"""
Deployment Orchestration Agent

This agent handles deployment pipeline setup, environment management,
and release workflow coordination for the AiCan 2.0 system.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for deployment and infrastructure operations.
"""

import asyncio
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType, Task, TaskStatus


class DeploymentEnvironment(Enum):
    """Deployment environment types"""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"
    LOCAL = "local"


class DeploymentStrategy(Enum):
    """Deployment strategies"""

    BLUE_GREEN = "blue_green"
    ROLLING = "rolling"
    CANARY = "canary"
    RECREATE = "recreate"
    IMMEDIATE = "immediate"


class InfrastructureType(Enum):
    """Infrastructure deployment types"""

    DOCKER = "docker"
    KUBERNETES = "kubernetes"
    SERVERLESS = "serverless"
    VM = "virtual_machine"
    BARE_METAL = "bare_metal"


@dataclass
class DeploymentConfig:
    """Deployment configuration"""

    environment: DeploymentEnvironment
    strategy: DeploymentStrategy
    infrastructure: InfrastructureType
    replicas: int
    health_check_url: str
    timeout_seconds: int
    rollback_enabled: bool
    auto_scaling: bool
    resource_limits: Dict[str, str]
    environment_variables: Dict[str, str]
    secrets: List[str]
    volumes: List[Dict[str, str]]
    networks: List[str]
    dependencies: List[str]


@dataclass
class DeploymentPipeline:
    """Deployment pipeline definition"""

    id: str
    name: str
    description: str
    stages: List[Dict[str, Any]]
    triggers: List[Dict[str, Any]]
    approvals: List[Dict[str, Any]]
    notifications: List[Dict[str, Any]]
    rollback_config: Dict[str, Any]
    monitoring_config: Dict[str, Any]
    created_at: datetime
    version: str = "1.0"


@dataclass
class EnvironmentSetup:
    """Environment setup configuration"""

    name: str
    infrastructure: InfrastructureType
    resources: Dict[str, Any]
    configuration: Dict[str, Any]
    security_config: Dict[str, Any]
    monitoring_config: Dict[str, Any]
    backup_config: Dict[str, Any]


class DeploymentOrchestrationAgent(BaseSpecializedAgent):
    """Agent specialized in deployment orchestration and environment management"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "deployment_pipeline_creation": 0.94,
            "environment_management": 0.92,
            "infrastructure_orchestration": 0.90,
            "release_automation": 0.93,
            "rollback_management": 0.91,
            "container_orchestration": 0.89,
            "cloud_deployment": 0.87,
            "monitoring_integration": 0.88,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Orchestrate deployment based on requirements"""
        task = state["tasks"][-1]
        deployment_requirements = self._analyze_deployment_requirements(task["description"])

        # Create deployment pipeline
        pipeline = await self._create_deployment_pipeline(deployment_requirements)

        # Setup environments
        environments = await self._setup_environments(deployment_requirements)

        # Generate infrastructure code
        infrastructure_code = await self._generate_infrastructure_code(
            deployment_requirements, environments
        )

        # Create CI/CD configurations
        cicd_configs = await self._create_cicd_configurations(pipeline, deployment_requirements)

        # Generate monitoring and alerting
        monitoring_setup = await self._setup_deployment_monitoring(deployment_requirements)

        # Create deployment artifact
        artifact = Artifact(
            id=f"deployment_orchestration_{datetime.now().timestamp()}",
            type=ArtifactType.CONFIGURATION,
            content={
                "pipeline": asdict(pipeline),
                "environments": [asdict(env) for env in environments],
                "infrastructure_code": infrastructure_code,
                "cicd_configs": cicd_configs,
                "monitoring_setup": monitoring_setup,
                "deployment_scripts": self._generate_deployment_scripts(pipeline, environments),
                "rollback_procedures": self._generate_rollback_procedures(pipeline),
            },
            metadata={
                "environments_configured": len(environments),
                "pipeline_stages": len(pipeline.stages),
                "infrastructure_type": deployment_requirements.get("infrastructure", "docker"),
                "deployment_strategy": deployment_requirements.get("strategy", "rolling"),
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="configured",
            confidence_score=0.91,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.91,
            "deployment_summary": {
                "pipeline_created": True,
                "environments_setup": len(environments),
                "infrastructure_ready": True,
                "cicd_configured": True,
                "monitoring_enabled": True,
            },
        }

    def _analyze_deployment_requirements(self, description: str) -> Dict[str, Any]:
        """Analyze deployment requirements from description"""
        requirements = {
            "environments": ["development", "staging", "production"],
            "infrastructure": "docker",
            "strategy": "rolling",
            "auto_scaling": True,
            "monitoring": True,
            "security": "standard",
            "backup": True,
            "high_availability": False,
        }

        description_lower = description.lower()

        # Detect infrastructure type
        if "kubernetes" in description_lower or "k8s" in description_lower:
            requirements["infrastructure"] = "kubernetes"
        elif "serverless" in description_lower or "lambda" in description_lower:
            requirements["infrastructure"] = "serverless"
        elif "vm" in description_lower or "virtual machine" in description_lower:
            requirements["infrastructure"] = "vm"

        # Detect deployment strategy
        if "blue green" in description_lower or "blue-green" in description_lower:
            requirements["strategy"] = "blue_green"
        elif "canary" in description_lower:
            requirements["strategy"] = "canary"
        elif "immediate" in description_lower or "direct" in description_lower:
            requirements["strategy"] = "immediate"

        # Detect environment requirements
        if "production only" in description_lower:
            requirements["environments"] = ["production"]
        elif "dev" in description_lower and "prod" not in description_lower:
            requirements["environments"] = ["development"]

        # Detect high availability requirements
        if "high availability" in description_lower or "ha" in description_lower:
            requirements["high_availability"] = True
            requirements["strategy"] = "blue_green"

        # Detect security requirements
        if "enterprise" in description_lower or "secure" in description_lower:
            requirements["security"] = "enterprise"
        elif "basic" in description_lower:
            requirements["security"] = "basic"

        return requirements

    async def _create_deployment_pipeline(self, requirements: Dict[str, Any]) -> DeploymentPipeline:
        """Create deployment pipeline configuration"""
        await asyncio.sleep(0.2)

        pipeline_id = f"deployment_pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Build stages based on requirements
        stages = []

        # 1. Build stage
        stages.append(
            {
                "name": "build",
                "description": "Build and test application",
                "actions": [
                    {
                        "name": "checkout_code",
                        "type": "git",
                        "config": {"branch": "main", "depth": 1},
                    },
                    {
                        "name": "install_dependencies",
                        "type": "shell",
                        "config": {"command": "pip install -r requirements.txt"},
                    },
                    {
                        "name": "run_tests",
                        "type": "shell",
                        "config": {"command": "python -m pytest tests/ -v --cov=."},
                    },
                    {
                        "name": "build_application",
                        "type": "shell",
                        "config": {"command": "python setup.py build"},
                    },
                ],
                "artifacts": ["test_results", "coverage_report", "build_artifacts"],
                "timeout": 300,
                "retry_attempts": 2,
            }
        )

        # 2. Security scanning stage
        if requirements.get("security") in ["standard", "enterprise"]:
            stages.append(
                {
                    "name": "security_scan",
                    "description": "Security vulnerability scanning",
                    "actions": [
                        {
                            "name": "dependency_scan",
                            "type": "security",
                            "config": {"tool": "safety", "command": "safety check"},
                        },
                        {
                            "name": "code_scan",
                            "type": "security",
                            "config": {"tool": "bandit", "command": "bandit -r . -f json"},
                        },
                    ],
                    "artifacts": ["security_report"],
                    "timeout": 180,
                    "blocking": True,
                }
            )

        # 3. Container build stage (if using Docker/Kubernetes)
        if requirements.get("infrastructure") in ["docker", "kubernetes"]:
            stages.append(
                {
                    "name": "container_build",
                    "description": "Build and push container images",
                    "actions": [
                        {
                            "name": "build_image",
                            "type": "docker",
                            "config": {
                                "dockerfile": "Dockerfile",
                                "tag": "aican:${BUILD_NUMBER}",
                                "build_args": {"VERSION": "${BUILD_NUMBER}"},
                            },
                        },
                        {
                            "name": "scan_image",
                            "type": "security",
                            "config": {"tool": "trivy", "target": "aican:${BUILD_NUMBER}"},
                        },
                        {
                            "name": "push_image",
                            "type": "docker",
                            "config": {
                                "registry": "registry.local",
                                "repository": "aican",
                                "tag": "${BUILD_NUMBER}",
                            },
                        },
                    ],
                    "artifacts": ["container_image", "image_scan_report"],
                    "timeout": 600,
                }
            )

        # 4. Environment-specific deployment stages
        for env in requirements.get("environments", ["development", "staging", "production"]):
            deploy_stage = {
                "name": f"deploy_{env}",
                "description": f"Deploy to {env} environment",
                "environment": env,
                "actions": self._get_deployment_actions(env, requirements),
                "health_checks": [
                    {
                        "name": "service_health",
                        "url": f"http://{env}.aican.local/health",
                        "timeout": 30,
                        "retry_attempts": 5,
                    }
                ],
                "rollback_enabled": env != "development",
                "timeout": 900,
            }

            # Add approval for production
            if env == "production":
                deploy_stage["approval_required"] = True
                deploy_stage["approvers"] = ["tu_agent", "user"]

            stages.append(deploy_stage)

        # 5. Post-deployment verification
        stages.append(
            {
                "name": "verification",
                "description": "Post-deployment verification and monitoring",
                "actions": [
                    {
                        "name": "smoke_tests",
                        "type": "test",
                        "config": {"command": "python -m pytest tests/smoke/ -v"},
                    },
                    {
                        "name": "performance_test",
                        "type": "test",
                        "config": {"command": "python -m pytest tests/performance/ -v"},
                    },
                    {
                        "name": "setup_monitoring",
                        "type": "monitoring",
                        "config": {"enable_alerts": True, "dashboards": True},
                    },
                ],
                "timeout": 300,
            }
        )

        # Build triggers
        triggers = [
            {
                "type": "git",
                "events": ["push"],
                "branches": ["main", "develop"],
                "paths": ["src/", "requirements.txt", "Dockerfile"],
            },
            {
                "type": "schedule",
                "cron": "0 2 * * *",  # Daily at 2 AM
                "description": "Nightly deployment",
            },
            {"type": "manual", "description": "Manual deployment trigger"},
        ]

        # Build notifications
        notifications = [
            {
                "type": "email",
                "events": ["deployment_started", "deployment_completed", "deployment_failed"],
                "recipients": ["admin@aican.local"],
            },
            {
                "type": "webhook",
                "events": ["deployment_completed", "deployment_failed"],
                "url": "http://localhost:8000/webhooks/deployment",
            },
        ]

        return DeploymentPipeline(
            id=pipeline_id,
            name="AiCan 2.0 Deployment Pipeline",
            description="Complete deployment pipeline with testing, security, and monitoring",
            stages=stages,
            triggers=triggers,
            approvals=[
                {
                    "stage": "deploy_production",
                    "required": True,
                    "approvers": ["tu_agent"],
                    "timeout": 3600,
                }
            ],
            notifications=notifications,
            rollback_config={
                "enabled": True,
                "automatic_triggers": ["health_check_failure", "error_rate_threshold"],
                "manual_trigger": True,
                "retention_count": 5,
            },
            monitoring_config={
                "metrics": ["response_time", "error_rate", "throughput"],
                "alerts": ["deployment_failure", "rollback_triggered"],
                "dashboards": ["deployment_status", "environment_health"],
            },
            created_at=datetime.now(),
        )

    def _get_deployment_actions(
        self, environment: str, requirements: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Get deployment actions for specific environment"""
        infrastructure = requirements.get("infrastructure", "docker")
        strategy = requirements.get("strategy", "rolling")

        actions = []

        if infrastructure == "kubernetes":
            actions.extend(
                [
                    {
                        "name": "apply_namespace",
                        "type": "kubectl",
                        "config": {"command": f"kubectl apply -f k8s/{environment}/namespace.yaml"},
                    },
                    {
                        "name": "apply_secrets",
                        "type": "kubectl",
                        "config": {"command": f"kubectl apply -f k8s/{environment}/secrets.yaml"},
                    },
                    {
                        "name": "deploy_application",
                        "type": "kubectl",
                        "config": {
                            "command": f"kubectl apply -f k8s/{environment}/",
                            "wait": True,
                            "timeout": "300s",
                        },
                    },
                ]
            )
        elif infrastructure == "docker":
            actions.extend(
                [
                    {
                        "name": "update_environment",
                        "type": "shell",
                        "config": {
                            "command": f"docker-compose -f docker-compose.{environment}.yml pull"
                        },
                    },
                    {
                        "name": "deploy_services",
                        "type": "shell",
                        "config": {
                            "command": f"docker-compose -f docker-compose.{environment}.yml up -d"
                        },
                    },
                ]
            )
        elif infrastructure == "serverless":
            actions.extend(
                [
                    {
                        "name": "deploy_functions",
                        "type": "serverless",
                        "config": {"command": f"serverless deploy --stage {environment}"},
                    }
                ]
            )

        return actions

    async def _setup_environments(self, requirements: Dict[str, Any]) -> List[EnvironmentSetup]:
        """Setup deployment environments"""
        await asyncio.sleep(0.15)

        environments = []
        infrastructure = InfrastructureType(requirements.get("infrastructure", "docker"))

        for env_name in requirements.get("environments", ["development", "staging", "production"]):
            env = EnvironmentSetup(
                name=env_name,
                infrastructure=infrastructure,
                resources=self._get_environment_resources(env_name, requirements),
                configuration=self._get_environment_configuration(env_name, requirements),
                security_config=self._get_security_configuration(env_name, requirements),
                monitoring_config=self._get_monitoring_configuration(env_name, requirements),
                backup_config=self._get_backup_configuration(env_name, requirements),
            )
            environments.append(env)

        return environments

    def _get_environment_resources(
        self, environment: str, requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get resource configuration for environment"""
        base_resources = {"cpu": "1000m", "memory": "2Gi", "storage": "10Gi", "replicas": 1}

        if environment == "production":
            if requirements.get("high_availability"):
                base_resources.update(
                    {"cpu": "2000m", "memory": "4Gi", "storage": "50Gi", "replicas": 3}
                )
            else:
                base_resources.update(
                    {"cpu": "1500m", "memory": "3Gi", "storage": "25Gi", "replicas": 2}
                )
        elif environment == "staging":
            base_resources.update(
                {"cpu": "1000m", "memory": "2Gi", "storage": "15Gi", "replicas": 1}
            )

        if requirements.get("auto_scaling"):
            base_resources["auto_scaling"] = {
                "enabled": True,
                "min_replicas": base_resources["replicas"],
                "max_replicas": base_resources["replicas"] * 3,
                "target_cpu": 70,
                "target_memory": 80,
            }

        return base_resources

    def _get_environment_configuration(
        self, environment: str, requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get environment-specific configuration"""
        config = {
            "LOG_LEVEL": "INFO" if environment == "production" else "DEBUG",
            "DEBUG": "false" if environment == "production" else "true",
            "ENVIRONMENT": environment.upper(),
            "DATABASE_HOST": f"db.{environment}.aican.local",
            "REDIS_HOST": f"redis.{environment}.aican.local",
            "API_BASE_URL": f"https://api.{environment}.aican.local",
        }

        if environment == "development":
            config.update({"HOT_RELOAD": "true", "MOCK_EXTERNAL_APIS": "true"})
        elif environment == "production":
            config.update(
                {"SSL_REQUIRED": "true", "RATE_LIMITING_ENABLED": "true", "CACHE_TTL": "3600"}
            )

        return config

    def _get_security_configuration(
        self, environment: str, requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get security configuration for environment"""
        security_level = requirements.get("security", "standard")

        base_security = {
            "network_policies": True,
            "pod_security_standards": "restricted" if environment == "production" else "baseline",
            "secrets_management": (
                "kubernetes" if requirements.get("infrastructure") == "kubernetes" else "docker"
            ),
            "ssl_termination": True if environment != "development" else False,
        }

        if security_level == "enterprise":
            base_security.update(
                {
                    "oauth_required": True,
                    "audit_logging": True,
                    "vulnerability_scanning": True,
                    "compliance_checks": True,
                    "encryption_at_rest": True,
                }
            )
        elif security_level == "basic":
            base_security.update({"basic_auth": True, "simple_logging": True})

        return base_security

    def _get_monitoring_configuration(
        self, environment: str, requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get monitoring configuration for environment"""
        monitoring = {
            "metrics_enabled": True,
            "logging_enabled": True,
            "health_checks": True,
            "alerting": environment == "production",
        }

        if requirements.get("monitoring"):
            monitoring.update(
                {
                    "prometheus": True,
                    "grafana": True,
                    "jaeger_tracing": environment in ["staging", "production"],
                    "log_aggregation": True,
                    "custom_metrics": True,
                }
            )

        return monitoring

    def _get_backup_configuration(
        self, environment: str, requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get backup configuration for environment"""
        if not requirements.get("backup"):
            return {"enabled": False}

        backup_config = {
            "enabled": True,
            "schedule": "0 2 * * *",  # Daily at 2 AM
            "retention_days": 7 if environment == "development" else 30,
            "compression": True,
        }

        if environment == "production":
            backup_config.update(
                {
                    "schedule": "0 */6 * * *",  # Every 6 hours
                    "retention_days": 90,
                    "offsite_backup": True,
                    "encryption": True,
                }
            )

        return backup_config

    async def _generate_infrastructure_code(
        self, requirements: Dict[str, Any], environments: List[EnvironmentSetup]
    ) -> Dict[str, str]:
        """Generate infrastructure as code"""
        await asyncio.sleep(0.1)

        infrastructure_code = {}
        infrastructure_type = requirements.get("infrastructure", "docker")

        if infrastructure_type == "kubernetes":
            infrastructure_code.update(self._generate_kubernetes_manifests(environments))
        elif infrastructure_type == "docker":
            infrastructure_code.update(self._generate_docker_compose_files(environments))
        elif infrastructure_type == "serverless":
            infrastructure_code.update(self._generate_serverless_config(environments))

        # Generate Terraform configuration
        infrastructure_code["terraform/main.tf"] = self._generate_terraform_config(
            requirements, environments
        )

        return infrastructure_code

    def _generate_kubernetes_manifests(
        self, environments: List[EnvironmentSetup]
    ) -> Dict[str, str]:
        """Generate Kubernetes manifests"""
        manifests = {}

        for env in environments:
            env_dir = f"k8s/{env.name}"

            # Namespace
            manifests[
                f"{env_dir}/namespace.yaml"
            ] = f"""apiVersion: v1
kind: Namespace
metadata:
  name: aican-{env.name}
  labels:
    environment: {env.name}
    app: aican
"""

            # Deployment
            manifests[
                f"{env_dir}/deployment.yaml"
            ] = f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: aican-app
  namespace: aican-{env.name}
  labels:
    app: aican
    environment: {env.name}
spec:
  replicas: {env.resources.get('replicas', 1)}
  selector:
    matchLabels:
      app: aican
      environment: {env.name}
  template:
    metadata:
      labels:
        app: aican
        environment: {env.name}
    spec:
      containers:
      - name: aican
        image: aican:latest
        ports:
        - containerPort: 8000
        env:
        - name: ENVIRONMENT
          value: "{env.name}"
        resources:
          requests:
            memory: "{env.resources.get('memory', '1Gi')}"
            cpu: "{env.resources.get('cpu', '500m')}"
          limits:
            memory: "{env.resources.get('memory', '1Gi')}"
            cpu: "{env.resources.get('cpu', '500m')}"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
"""

            # Service
            manifests[
                f"{env_dir}/service.yaml"
            ] = f"""apiVersion: v1
kind: Service
metadata:
  name: aican-service
  namespace: aican-{env.name}
  labels:
    app: aican
    environment: {env.name}
spec:
  selector:
    app: aican
    environment: {env.name}
  ports:
  - port: 80
    targetPort: 8000
    protocol: TCP
  type: ClusterIP
"""

            # Auto-scaling if enabled
            if env.resources.get("auto_scaling", {}).get("enabled"):
                manifests[
                    f"{env_dir}/hpa.yaml"
                ] = f"""apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: aican-hpa
  namespace: aican-{env.name}
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: aican-app
  minReplicas: {env.resources['auto_scaling']['min_replicas']}
  maxReplicas: {env.resources['auto_scaling']['max_replicas']}
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: {env.resources['auto_scaling']['target_cpu']}
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: {env.resources['auto_scaling']['target_memory']}
"""

        return manifests

    def _generate_docker_compose_files(
        self, environments: List[EnvironmentSetup]
    ) -> Dict[str, str]:
        """Generate Docker Compose files"""
        compose_files = {}

        for env in environments:
            compose_files[
                f"docker-compose.{env.name}.yml"
            ] = f"""version: '3.8'

services:
  aican-app:
    build: .
    ports:
      - "800{0 if env.name == 'development' else 1 if env.name == 'staging' else 2}:8000"
    environment:
      - ENVIRONMENT={env.name.upper()}
      - LOG_LEVEL={'DEBUG' if env.name == 'development' else 'INFO'}
    volumes:
      - ./logs:/app/logs
    depends_on:
      - redis
      - postgres
    restart: unless-stopped
    deploy:
      replicas: {env.resources.get('replicas', 1)}
      resources:
        limits:
          memory: {env.resources.get('memory', '1G')}
        reservations:
          memory: {int(env.resources.get('memory', '1G')[:-1]) // 2}G

  redis:
    image: redis:7-alpine
    ports:
      - "637{0 if env.name == 'development' else 1 if env.name == 'staging' else 2}:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=aican_{env.name}
      - POSTGRES_USER=aican
      - POSTGRES_PASSWORD=aican123
    ports:
      - "543{0 if env.name == 'development' else 1 if env.name == 'staging' else 2}:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

volumes:
  redis_data:
  postgres_data:
"""

        return compose_files

    def _generate_serverless_config(self, environments: List[EnvironmentSetup]) -> Dict[str, str]:
        """Generate serverless configuration"""
        serverless_configs = {}

        for env in environments:
            serverless_configs[
                f"serverless.{env.name}.yml"
            ] = f"""service: aican-{env.name}

provider:
  name: aws
  runtime: python3.9
  stage: {env.name}
  region: us-east-1
  environment:
    ENVIRONMENT: {env.name.upper()}
    LOG_LEVEL: {'DEBUG' if env.name == 'development' else 'INFO'}

functions:
  api:
    handler: main.handler
    events:
      - http:
          path: /{{proxy+}}
          method: ANY
          cors: true
    timeout: 30
    memorySize: {int(env.resources.get('memory', '1Gi')[:-2]) * 1024}

plugins:
  - serverless-python-requirements
  - serverless-offline

custom:
  pythonRequirements:
    dockerizePip: true
"""

        return serverless_configs

    def _generate_terraform_config(
        self, requirements: Dict[str, Any], environments: List[EnvironmentSetup]
    ) -> str:
        """Generate Terraform configuration"""
        return f"""# AiCan 2.0 Infrastructure
# Generated: {datetime.now().isoformat()}

terraform {{
  required_version = ">= 1.0"
  required_providers {{
    aws = {{
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }}
    kubernetes = {{
      source  = "hashicorp/kubernetes"
      version = "~> 2.0"
    }}
  }}
}}

provider "aws" {{
  region = var.aws_region
}}

# Variables
variable "aws_region" {{
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}}

variable "project_name" {{
  description = "Project name"
  type        = string
  default     = "aican"
}}

variable "environments" {{
  description = "Deployment environments"
  type        = list(string)
  default     = {[f'"{env.name}"' for env in environments]}
}}

# VPC Configuration
resource "aws_vpc" "main" {{
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {{
    Name = "${{var.project_name}}-vpc"
  }}
}}

# Subnets
resource "aws_subnet" "public" {{
  count             = 2
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.${{count.index + 1}}.0/24"
  availability_zone = data.aws_availability_zones.available.names[count.index]

  map_public_ip_on_launch = true

  tags = {{
    Name = "${{var.project_name}}-public-subnet-${{count.index + 1}}"
  }}
}}

resource "aws_subnet" "private" {{
  count             = 2
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.${{count.index + 10}}.0/24"
  availability_zone = data.aws_availability_zones.available.names[count.index]

  tags = {{
    Name = "${{var.project_name}}-private-subnet-${{count.index + 1}}"
  }}
}}

# Internet Gateway
resource "aws_internet_gateway" "main" {{
  vpc_id = aws_vpc.main.id

  tags = {{
    Name = "${{var.project_name}}-igw"
  }}
}}

# Route Tables
resource "aws_route_table" "public" {{
  vpc_id = aws_vpc.main.id

  route {{
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }}

  tags = {{
    Name = "${{var.project_name}}-public-rt"
  }}
}}

resource "aws_route_table_association" "public" {{
  count          = length(aws_subnet.public)
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}}

# Security Groups
resource "aws_security_group" "app" {{
  name_prefix = "${{var.project_name}}-app-"
  vpc_id      = aws_vpc.main.id

  ingress {{
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}

  ingress {{
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}

  egress {{
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }}

  tags = {{
    Name = "${{var.project_name}}-app-sg"
  }}
}}

# Data sources
data "aws_availability_zones" "available" {{
  state = "available"
}}

# Outputs
output "vpc_id" {{
  description = "VPC ID"
  value       = aws_vpc.main.id
}}

output "public_subnet_ids" {{
  description = "Public subnet IDs"
  value       = aws_subnet.public[*].id
}}

output "private_subnet_ids" {{
  description = "Private subnet IDs"
  value       = aws_subnet.private[*].id
}}
"""

    async def _create_cicd_configurations(
        self, pipeline: DeploymentPipeline, requirements: Dict[str, Any]
    ) -> Dict[str, str]:
        """Create CI/CD pipeline configurations"""
        await asyncio.sleep(0.1)

        configs = {}

        # GitHub Actions
        configs[".github/workflows/deploy.yml"] = self._generate_github_actions_config(
            pipeline, requirements
        )

        # GitLab CI
        configs[".gitlab-ci.yml"] = self._generate_gitlab_ci_config(pipeline, requirements)

        # Jenkins pipeline
        configs["Jenkinsfile"] = self._generate_jenkins_config(pipeline, requirements)

        return configs

    def _generate_github_actions_config(
        self, pipeline: DeploymentPipeline, requirements: Dict[str, Any]
    ) -> str:
        """Generate GitHub Actions workflow"""
        return f"""name: AiCan 2.0 Deployment Pipeline
# Generated: {datetime.now().isoformat()}

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
  workflow_dispatch:

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: aican

jobs:
  build:
    runs-on: ubuntu-latest
    outputs:
      image-tag: ${{{{ steps.meta.outputs.tags }}}}
      
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
      
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
        
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        
    - name: Run tests
      run: |
        python -m pytest tests/ -v --cov=. --cov-report=xml
        
    - name: Upload coverage reports
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        
    - name: Security scan
      run: |
        pip install safety bandit
        safety check
        bandit -r . -f json -o bandit-report.json
        
    - name: Log in to Container Registry
      uses: docker/login-action@v3
      with:
        registry: ${{{{ env.REGISTRY }}}}
        username: ${{{{ github.actor }}}}
        password: ${{{{ secrets.GITHUB_TOKEN }}}}
        
    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v5
      with:
        images: ${{{{ env.REGISTRY }}}}/${{{{ env.IMAGE_NAME }}}}
        tags: |
          type=ref,event=branch
          type=ref,event=pr
          type=sha
          
    - name: Build and push Docker image
      uses: docker/build-push-action@v5
      with:
        context: .
        push: true
        tags: ${{{{ steps.meta.outputs.tags }}}}
        labels: ${{{{ steps.meta.outputs.labels }}}}

  deploy-dev:
    if: github.ref == 'refs/heads/develop'
    needs: build
    runs-on: ubuntu-latest
    environment: development
    
    steps:
    - name: Deploy to Development
      run: |
        echo "Deploying to development environment"
        # Add deployment commands here
        
  deploy-staging:
    if: github.ref == 'refs/heads/main'
    needs: build
    runs-on: ubuntu-latest
    environment: staging
    
    steps:
    - name: Deploy to Staging
      run: |
        echo "Deploying to staging environment"
        # Add deployment commands here
        
  deploy-prod:
    if: github.ref == 'refs/heads/main'
    needs: deploy-staging
    runs-on: ubuntu-latest
    environment: production
    
    steps:
    - name: Deploy to Production
      run: |
        echo "Deploying to production environment"
        # Add deployment commands here
"""

    def _generate_gitlab_ci_config(
        self, pipeline: DeploymentPipeline, requirements: Dict[str, Any]
    ) -> str:
        """Generate GitLab CI configuration"""
        return f"""# AiCan 2.0 GitLab CI Pipeline
# Generated: {datetime.now().isoformat()}

stages:
  - build
  - test
  - security
  - deploy-dev
  - deploy-staging
  - deploy-prod

variables:
  DOCKER_DRIVER: overlay2
  DOCKER_TLS_CERTDIR: ""

build:
  stage: build
  image: python:3.9
  script:
    - pip install -r requirements.txt
    - python setup.py build
  artifacts:
    paths:
      - build/
    expire_in: 1 hour

test:
  stage: test
  image: python:3.9
  script:
    - pip install -r requirements.txt
    - python -m pytest tests/ -v --cov=. --cov-report=xml
  coverage: r'/TOTAL.*\s+(\d+%)/'
  artifacts:
    reports:
      coverage_report:
        coverage_format: cobertura
        path: coverage.xml

security:
  stage: security
  image: python:3.9
  script:
    - pip install safety bandit
    - safety check
    - bandit -r . -f json -o bandit-report.json
  artifacts:
    reports:
      sast: bandit-report.json

deploy-dev:
  stage: deploy-dev
  image: docker:latest
  services:
    - docker:dind
  script:
    - docker build -t aican:dev .
    - docker run -d --name aican-dev -p 8000:8000 aican:dev
  environment:
    name: development
    url: http://dev.aican.local
  only:
    - develop

deploy-staging:
  stage: deploy-staging
  image: docker:latest
  services:
    - docker:dind
  script:
    - docker build -t aican:staging .
    - docker run -d --name aican-staging -p 8001:8000 aican:staging
  environment:
    name: staging
    url: http://staging.aican.local
  only:
    - main

deploy-prod:
  stage: deploy-prod
  image: docker:latest
  services:
    - docker:dind
  script:
    - docker build -t aican:prod .
    - docker run -d --name aican-prod -p 8002:8000 aican:prod
  environment:
    name: production
    url: http://aican.local
  when: manual
  only:
    - main
"""

    def _generate_jenkins_config(
        self, pipeline: DeploymentPipeline, requirements: Dict[str, Any]
    ) -> str:
        """Generate Jenkins pipeline configuration"""
        return f"""// AiCan 2.0 Jenkins Pipeline
// Generated: {datetime.now().isoformat()}

pipeline {{
    agent any
    
    environment {{
        DOCKER_REGISTRY = 'registry.local'
        IMAGE_NAME = 'aican'
        BUILD_NUMBER = "${{env.BUILD_NUMBER}}"
    }}
    
    stages {{
        stage('Checkout') {{
            steps {{
                checkout scm
            }}
        }}
        
        stage('Build') {{
            steps {{
                sh '''
                    python -m pip install --upgrade pip
                    pip install -r requirements.txt
                    python setup.py build
                '''
            }}
        }}
        
        stage('Test') {{
            steps {{
                sh '''
                    python -m pytest tests/ -v --cov=. --cov-report=xml
                '''
            }}
            post {{
                always {{
                    publishCoverage adapters: [coberturaAdapter('coverage.xml')], sourceFileResolver: sourceFiles('STORE_LAST_BUILD')
                }}
            }}
        }}
        
        stage('Security Scan') {{
            steps {{
                sh '''
                    pip install safety bandit
                    safety check
                    bandit -r . -f json -o bandit-report.json
                '''
            }}
        }}
        
        stage('Build Docker Image') {{
            steps {{
                script {{
                    docker.build("${{env.DOCKER_REGISTRY}}/${{env.IMAGE_NAME}}:${{env.BUILD_NUMBER}}")
                }}
            }}
        }}
        
        stage('Deploy to Development') {{
            when {{
                branch 'develop'
            }}
            steps {{
                sh '''
                    docker run -d --name aican-dev-${{BUILD_NUMBER}} \\
                        -p 8000:8000 \\
                        ${{DOCKER_REGISTRY}}/${{IMAGE_NAME}}:${{BUILD_NUMBER}}
                '''
            }}
        }}
        
        stage('Deploy to Staging') {{
            when {{
                branch 'main'
            }}
            steps {{
                sh '''
                    docker run -d --name aican-staging-${{BUILD_NUMBER}} \\
                        -p 8001:8000 \\
                        ${{DOCKER_REGISTRY}}/${{IMAGE_NAME}}:${{BUILD_NUMBER}}
                '''
            }}
        }}
        
        stage('Deploy to Production') {{
            when {{
                branch 'main'
            }}
            steps {{
                input message: 'Deploy to Production?', ok: 'Deploy'
                sh '''
                    docker run -d --name aican-prod-${{BUILD_NUMBER}} \\
                        -p 8002:8000 \\
                        ${{DOCKER_REGISTRY}}/${{IMAGE_NAME}}:${{BUILD_NUMBER}}
                '''
            }}
        }}
    }}
    
    post {{
        always {{
            cleanWs()
        }}
        success {{
            emailext(
                subject: "Pipeline Success: ${{env.JOB_NAME}} - ${{env.BUILD_NUMBER}}",
                body: "The pipeline completed successfully.",
                to: "admin@aican.local"
            )
        }}
        failure {{
            emailext(
                subject: "Pipeline Failed: ${{env.JOB_NAME}} - ${{env.BUILD_NUMBER}}",
                body: "The pipeline failed. Please check the logs.",
                to: "admin@aican.local"
            )
        }}
    }}
}}
"""

    async def _setup_deployment_monitoring(self, requirements: Dict[str, Any]) -> Dict[str, Any]:
        """Setup deployment monitoring configuration"""
        await asyncio.sleep(0.05)

        return {
            "prometheus": {
                "enabled": True,
                "scrape_interval": "15s",
                "retention": "30d",
                "targets": ["localhost:8000/metrics", "localhost:9090"],
            },
            "grafana": {
                "enabled": True,
                "dashboards": ["deployment-status", "application-metrics", "infrastructure-health"],
            },
            "alertmanager": {
                "enabled": True,
                "rules": [
                    {
                        "name": "deployment_alerts",
                        "rules": [
                            {
                                "alert": "DeploymentFailed",
                                "expr": "deployment_status != 1",
                                "for": "5m",
                                "labels": {"severity": "critical"},
                                "annotations": {"summary": "Deployment has failed"},
                            },
                            {
                                "alert": "HighErrorRate",
                                "expr": "rate(http_requests_total{status=~'5..'}[5m]) > 0.1",
                                "for": "2m",
                                "labels": {"severity": "warning"},
                                "annotations": {"summary": "High error rate detected"},
                            },
                        ],
                    }
                ],
            },
            "logging": {
                "aggregation": "fluentd",
                "storage": "elasticsearch",
                "retention_days": 30,
                "log_level": "INFO",
            },
        }

    def _generate_deployment_scripts(
        self, pipeline: DeploymentPipeline, environments: List[EnvironmentSetup]
    ) -> Dict[str, str]:
        """Generate deployment scripts"""
        scripts = {}

        # Main deployment script
        scripts[
            "deploy.sh"
        ] = f"""#!/bin/bash
# AiCan 2.0 Deployment Script
# Generated: {datetime.now().isoformat()}

set -e

ENVIRONMENT=${{1:-development}}
VERSION=${{2:-latest}}
DRY_RUN=${{3:-false}}

echo "Starting deployment to $ENVIRONMENT environment (version: $VERSION)"

if [ "$DRY_RUN" = "true" ]; then
    echo "DRY RUN MODE - No actual deployment will occur"
fi

# Pre-deployment checks
echo "Running pre-deployment checks..."
python3 scripts/pre_deployment_check.py --environment $ENVIRONMENT

# Backup current deployment (production only)
if [ "$ENVIRONMENT" = "production" ]; then
    echo "Creating backup of current deployment..."
    python3 scripts/backup_deployment.py --environment $ENVIRONMENT
fi

# Deploy based on environment
case $ENVIRONMENT in
    "development")
        echo "Deploying to development..."
        if [ "$DRY_RUN" != "true" ]; then
            docker-compose -f docker-compose.development.yml up -d
        fi
        ;;
    "staging")
        echo "Deploying to staging..."
        if [ "$DRY_RUN" != "true" ]; then
            docker-compose -f docker-compose.staging.yml up -d
        fi
        ;;
    "production")
        echo "Deploying to production..."
        if [ "$DRY_RUN" != "true" ]; then
            docker-compose -f docker-compose.production.yml up -d
        fi
        ;;
    *)
        echo "Unknown environment: $ENVIRONMENT"
        exit 1
        ;;
esac

# Post-deployment verification
echo "Running post-deployment verification..."
python3 scripts/verify_deployment.py --environment $ENVIRONMENT --timeout 300

echo "Deployment completed successfully!"
"""

        # Rollback script
        scripts[
            "rollback.sh"
        ] = f"""#!/bin/bash
# AiCan 2.0 Rollback Script
# Generated: {datetime.now().isoformat()}

set -e

ENVIRONMENT=${{1:-staging}}
BACKUP_ID=${{2}}

if [ -z "$BACKUP_ID" ]; then
    echo "Error: Backup ID is required"
    echo "Usage: $0 <environment> <backup_id>"
    exit 1
fi

echo "Starting rollback to backup $BACKUP_ID in $ENVIRONMENT environment"

# Stop current deployment
echo "Stopping current deployment..."
docker-compose -f docker-compose.$ENVIRONMENT.yml down

# Restore from backup
echo "Restoring from backup $BACKUP_ID..."
python3 scripts/restore_backup.py --environment $ENVIRONMENT --backup-id $BACKUP_ID

# Start restored deployment
echo "Starting restored deployment..."
docker-compose -f docker-compose.$ENVIRONMENT.yml up -d

# Verify rollback
echo "Verifying rollback..."
python3 scripts/verify_deployment.py --environment $ENVIRONMENT --timeout 180

echo "Rollback completed successfully!"
"""

        # Health check script
        scripts[
            "health_check.py"
        ] = '''#!/usr/bin/env python3
"""
Health check script for AiCan 2.0 deployments
"""

import requests
import time
import sys
import argparse
from typing import List, Dict, Any

def check_endpoint(url: str, timeout: int = 10) -> Dict[str, Any]:
    """Check if an endpoint is healthy"""
    try:
        response = requests.get(url, timeout=timeout)
        return {
            "url": url,
            "status_code": response.status_code,
            "healthy": response.status_code == 200,
            "response_time": response.elapsed.total_seconds()
        }
    except Exception as e:
        return {
            "url": url,
            "status_code": None,
            "healthy": False,
            "error": str(e)
        }

def main():
    parser = argparse.ArgumentParser(description="Health check for AiCan deployment")
    parser.add_argument("--environment", required=True, help="Environment to check")
    parser.add_argument("--timeout", type=int, default=10, help="Request timeout")
    parser.add_argument("--retries", type=int, default=3, help="Number of retries")
    
    args = parser.parse_args()
    
    # Environment-specific endpoints
    endpoints = {
        "development": ["http://localhost:8000/health"],
        "staging": ["http://localhost:8001/health"],
        "production": ["http://localhost:8002/health"]
    }
    
    if args.environment not in endpoints:
        print(f"Unknown environment: {args.environment}")
        sys.exit(1)
    
    print(f"Checking health for {args.environment} environment...")
    
    all_healthy = True
    for endpoint in endpoints[args.environment]:
        for attempt in range(args.retries):
            result = check_endpoint(endpoint, args.timeout)
            
            if result["healthy"]:
                print(f"✓ {endpoint} - OK ({result['response_time']:.2f}s)")
                break
            else:
                print(f"✗ {endpoint} - Failed (attempt {attempt + 1}/{args.retries})")
                if attempt < args.retries - 1:
                    time.sleep(5)
                else:
                    all_healthy = False
    
    if all_healthy:
        print("All health checks passed!")
        sys.exit(0)
    else:
        print("Some health checks failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
'''

        return scripts

    def _generate_rollback_procedures(self, pipeline: DeploymentPipeline) -> Dict[str, Any]:
        """Generate rollback procedures"""
        return {
            "automatic_triggers": [
                {
                    "condition": "health_check_failure",
                    "threshold": "3_consecutive_failures",
                    "action": "immediate_rollback",
                },
                {
                    "condition": "error_rate_spike",
                    "threshold": "> 10%",
                    "window": "5_minutes",
                    "action": "rollback_with_notification",
                },
                {
                    "condition": "response_time_degradation",
                    "threshold": "> 2x_baseline",
                    "window": "10_minutes",
                    "action": "rollback_with_investigation",
                },
            ],
            "manual_procedures": {
                "emergency_rollback": {
                    "command": "./rollback.sh production $(cat .last_backup_id)",
                    "estimated_time": "2-5 minutes",
                    "verification": "health_check.py --environment production",
                },
                "planned_rollback": {
                    "steps": [
                        "Create new backup of current state",
                        "Stop current deployment gracefully",
                        "Restore from specified backup",
                        "Run health checks",
                        "Update monitoring dashboards",
                    ]
                },
            },
            "backup_retention": {
                "automatic_backups": "before_each_deployment",
                "retention_policy": "last_5_deployments",
                "storage_location": "./backups/",
                "compression": True,
            },
        }
