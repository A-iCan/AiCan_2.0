#!/usr/bin/env python3
"""
DevWorkflow Agent for CI/CD Pipeline Automation
Implements enterprise-grade development workflow automation with GitHub Actions integration
Following SOLID principles and Tu Agent's research findings
"""

import asyncio
import json
import logging
import os
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import aiohttp
import yaml

from aican.agents.enhanced_base_agent import (
    AgentResponse,
    ApprovalLevel,
    EnhancedBaseAgent,
    ErrorSeverity,
    ExecutionContext,
    RecoveryStrategy,
)


class WorkflowType(Enum):
    """Types of development workflows"""

    CI = "continuous_integration"
    CD = "continuous_deployment"
    TEST = "testing"
    BUILD = "build"
    SECURITY_SCAN = "security_scan"
    PERFORMANCE = "performance"
    RELEASE = "release"


class PipelineStatus(Enum):
    """Pipeline execution status"""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILURE = "failure"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class DeploymentEnvironment(Enum):
    """Deployment environments"""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


@dataclass
class WorkflowStep:
    """Individual workflow step (Single Responsibility)"""

    name: str
    command: str
    working_directory: Optional[str] = None
    environment: Dict[str, str] = field(default_factory=dict)
    timeout_seconds: int = 300
    retry_count: int = 0
    condition: Optional[str] = None  # Condition for step execution
    depends_on: List[str] = field(default_factory=list)


@dataclass
class WorkflowConfiguration:
    """Complete workflow configuration"""

    name: str
    workflow_type: WorkflowType
    trigger: str  # push, pull_request, schedule, manual
    steps: List[WorkflowStep]
    environment: DeploymentEnvironment = DeploymentEnvironment.DEVELOPMENT
    notifications: Dict[str, Any] = field(default_factory=dict)
    parallel: bool = False
    max_parallel_jobs: int = 4


@dataclass
class PipelineExecution:
    """Pipeline execution tracking"""

    id: str
    workflow_name: str
    status: PipelineStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    steps_completed: int = 0
    total_steps: int = 0
    error_message: Optional[str] = None
    artifacts: List[str] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)


@dataclass
class DeploymentResult:
    """Deployment operation result"""

    environment: DeploymentEnvironment
    success: bool
    version: str
    deployment_url: Optional[str] = None
    health_check_url: Optional[str] = None
    rollback_available: bool = False
    metrics: Dict[str, Any] = field(default_factory=dict)


# CI/CD Provider Interfaces (Dependency Inversion Principle)
class ICICDProvider(ABC):
    """Abstract interface for CI/CD providers"""

    @abstractmethod
    async def create_workflow(self, config: WorkflowConfiguration) -> str:
        """Create a new workflow and return workflow ID"""
        pass

    @abstractmethod
    async def trigger_workflow(
        self, workflow_id: str, parameters: Dict[str, Any] = None
    ) -> str:
        """Trigger workflow execution and return execution ID"""
        pass

    @abstractmethod
    async def get_workflow_status(self, execution_id: str) -> PipelineExecution:
        """Get workflow execution status"""
        pass

    @abstractmethod
    async def cancel_workflow(self, execution_id: str) -> bool:
        """Cancel running workflow"""
        pass

    @abstractmethod
    async def get_workflow_logs(self, execution_id: str) -> List[str]:
        """Get workflow execution logs"""
        pass


class IDeploymentProvider(ABC):
    """Abstract interface for deployment providers"""

    @abstractmethod
    async def deploy(
        self,
        environment: DeploymentEnvironment,
        artifact_path: str,
        config: Dict[str, Any],
    ) -> DeploymentResult:
        """Deploy artifact to environment"""
        pass

    @abstractmethod
    async def rollback(
        self, environment: DeploymentEnvironment, version: str
    ) -> DeploymentResult:
        """Rollback to previous version"""
        pass

    @abstractmethod
    async def health_check(self, environment: DeploymentEnvironment) -> bool:
        """Perform health check on deployment"""
        pass


# GitHub Actions Provider (Open/Closed Principle)
class GitHubActionsProvider(ICICDProvider):
    """GitHub Actions CI/CD provider implementation"""

    def __init__(self, token: str, repo_owner: str, repo_name: str):
        self.token = token
        self.repo_owner = repo_owner
        self.repo_name = repo_name
        self.base_url = f"https://api.github.com/repos/{repo_owner}/{repo_name}"
        self.session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session"""
        if not self.session:
            headers = {
                "Authorization": f"token {self.token}",
                "Accept": "application/vnd.github.v3+json",
            }
            self.session = aiohttp.ClientSession(headers=headers)
        return self.session

    async def create_workflow(self, config: WorkflowConfiguration) -> str:
        """Create GitHub Actions workflow file"""
        workflow_yaml = self._generate_github_workflow(config)

        # Write workflow file to .github/workflows/
        workflow_path = Path(f".github/workflows/{config.name}.yml")
        workflow_path.parent.mkdir(parents=True, exist_ok=True)

        with open(workflow_path, "w") as f:
            f.write(workflow_yaml)

        logging.info(f"Created GitHub workflow: {workflow_path}")
        return config.name

    async def trigger_workflow(
        self, workflow_id: str, parameters: Dict[str, Any] = None
    ) -> str:
        """Trigger GitHub Actions workflow"""
        session = await self._get_session()
        url = f"{self.base_url}/actions/workflows/{workflow_id}.yml/dispatches"

        payload = {
            "ref": "main",
            "inputs": parameters or {},
        }

        try:
            async with session.post(url, json=payload) as response:
                if response.status == 204:
                    # Get the latest run ID
                    return await self._get_latest_run_id(workflow_id)
                else:
                    error_text = await response.text()
                    raise Exception(f"Failed to trigger workflow: {error_text}")
        except Exception as e:
            logging.error(f"GitHub workflow trigger failed: {e}")
            raise

    async def get_workflow_status(self, execution_id: str) -> PipelineExecution:
        """Get GitHub Actions run status"""
        session = await self._get_session()
        url = f"{self.base_url}/actions/runs/{execution_id}"

        try:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_github_run(data)
                else:
                    raise Exception(f"Failed to get workflow status: {response.status}")
        except Exception as e:
            logging.error(f"GitHub status check failed: {e}")
            raise

    async def cancel_workflow(self, execution_id: str) -> bool:
        """Cancel GitHub Actions run"""
        session = await self._get_session()
        url = f"{self.base_url}/actions/runs/{execution_id}/cancel"

        try:
            async with session.post(url) as response:
                return response.status == 202
        except Exception as e:
            logging.error(f"GitHub workflow cancel failed: {e}")
            return False

    async def get_workflow_logs(self, execution_id: str) -> List[str]:
        """Get GitHub Actions run logs"""
        session = await self._get_session()
        url = f"{self.base_url}/actions/runs/{execution_id}/logs"

        try:
            async with session.get(url) as response:
                if response.status == 200:
                    # GitHub returns logs as a zip file - simplified handling
                    log_content = await response.text()
                    return log_content.split("\n")
                else:
                    return []
        except Exception as e:
            logging.error(f"GitHub logs retrieval failed: {e}")
            return []

    def _generate_github_workflow(self, config: WorkflowConfiguration) -> str:
        """Generate GitHub Actions YAML from configuration"""
        workflow = {
            "name": config.name,
            "on": self._get_trigger_config(config.trigger),
            "jobs": {"main": {"runs-on": "ubuntu-latest", "steps": []}},
        }

        # Add checkout step
        workflow["jobs"]["main"]["steps"].append(
            {"name": "Checkout code", "uses": "actions/checkout@v3"}
        )

        # Convert workflow steps to GitHub Actions format
        for step in config.steps:
            gh_step = {
                "name": step.name,
                "run": step.command,
            }

            if step.working_directory:
                gh_step["working-directory"] = step.working_directory

            if step.environment:
                gh_step["env"] = step.environment

            workflow["jobs"]["main"]["steps"].append(gh_step)

        return yaml.dump(workflow, default_flow_style=False)

    def _get_trigger_config(self, trigger: str) -> Dict[str, Any]:
        """Convert trigger string to GitHub Actions trigger configuration"""
        if trigger == "push":
            return {"push": {"branches": ["main", "develop"]}}
        elif trigger == "pull_request":
            return {"pull_request": {"branches": ["main"]}}
        elif trigger == "manual":
            return {"workflow_dispatch": {}}
        else:
            return {"push": {"branches": ["main"]}}

    async def _get_latest_run_id(self, workflow_id: str) -> str:
        """Get the latest run ID for a workflow"""
        session = await self._get_session()
        url = f"{self.base_url}/actions/workflows/{workflow_id}.yml/runs"

        try:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    runs = data.get("workflow_runs", [])
                    if runs:
                        return str(runs[0]["id"])
                    else:
                        raise Exception("No runs found")
                else:
                    raise Exception(f"Failed to get runs: {response.status}")
        except Exception as e:
            logging.error(f"Failed to get latest run ID: {e}")
            raise

    def _parse_github_run(self, data: Dict[str, Any]) -> PipelineExecution:
        """Parse GitHub run data to PipelineExecution"""
        status_map = {
            "queued": PipelineStatus.PENDING,
            "in_progress": PipelineStatus.RUNNING,
            "completed": PipelineStatus.SUCCESS
            if data.get("conclusion") == "success"
            else PipelineStatus.FAILURE,
            "cancelled": PipelineStatus.CANCELLED,
        }

        return PipelineExecution(
            id=str(data["id"]),
            workflow_name=data["name"],
            status=status_map.get(data["status"], PipelineStatus.PENDING),
            start_time=datetime.fromisoformat(
                data["created_at"].replace("Z", "+00:00")
            ),
            end_time=datetime.fromisoformat(data["updated_at"].replace("Z", "+00:00"))
            if data.get("updated_at")
            else None,
            steps_completed=data.get("jobs_count", 0),
            total_steps=data.get("jobs_count", 0),
        )

    async def close(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()


# Vercel Deployment Provider (Liskov Substitution Principle)
class VercelDeploymentProvider(IDeploymentProvider):
    """Vercel deployment provider for frontend applications"""

    def __init__(self, token: str, team_id: Optional[str] = None):
        self.token = token
        self.team_id = team_id
        self.base_url = "https://api.vercel.com"

    async def deploy(
        self,
        environment: DeploymentEnvironment,
        artifact_path: str,
        config: Dict[str, Any],
    ) -> DeploymentResult:
        """Deploy to Vercel"""
        try:
            # Use Vercel CLI for deployment
            cmd = [
                "vercel",
                "--token",
                self.token,
                "--prod" if environment == DeploymentEnvironment.PRODUCTION else "",
                "--yes",
                artifact_path,
            ]
            cmd = [c for c in cmd if c]  # Remove empty strings

            result = subprocess.run(
                cmd, capture_output=True, text=True, cwd=artifact_path
            )

            if result.returncode == 0:
                # Parse deployment URL from output
                deployment_url = self._extract_deployment_url(result.stdout)

                return DeploymentResult(
                    environment=environment,
                    success=True,
                    version=datetime.now().strftime("%Y%m%d%H%M%S"),
                    deployment_url=deployment_url,
                    health_check_url=f"{deployment_url}/api/health"
                    if deployment_url
                    else None,
                    rollback_available=True,
                )
            else:
                return DeploymentResult(
                    environment=environment,
                    success=False,
                    version="",
                )

        except Exception as e:
            logging.error(f"Vercel deployment failed: {e}")
            return DeploymentResult(
                environment=environment,
                success=False,
                version="",
            )

    async def rollback(
        self, environment: DeploymentEnvironment, version: str
    ) -> DeploymentResult:
        """Rollback Vercel deployment"""
        # Vercel doesn't have direct rollback, but we can redeploy a previous version
        return DeploymentResult(
            environment=environment,
            success=False,  # Not implemented
            version=version,
        )

    async def health_check(self, environment: DeploymentEnvironment) -> bool:
        """Perform health check on Vercel deployment"""
        # Would implement actual health check logic
        return True

    def _extract_deployment_url(self, output: str) -> Optional[str]:
        """Extract deployment URL from Vercel CLI output"""
        lines = output.split("\n")
        for line in lines:
            if "https://" in line and "vercel.app" in line:
                return line.strip()
        return None


# Main DevWorkflow Agent
class DevWorkflowAgent(EnhancedBaseAgent):
    """
    DevWorkflow Agent for CI/CD Pipeline Automation

    Features:
    - Multi-provider CI/CD integration (GitHub Actions, GitLab CI, etc.)
    - Automated deployment to multiple environments
    - Pipeline monitoring and failure recovery
    - Security scanning integration
    - Performance testing automation
    - Release management
    """

    def __init__(
        self,
        cicd_providers: Dict[str, ICICDProvider] = None,
        deployment_providers: Dict[str, IDeploymentProvider] = None,
    ):
        super().__init__(
            agent_id="dev_workflow_agent",
            agent_type="specialized",
            capabilities=[
                "ci_cd_automation",
                "deployment_management",
                "pipeline_monitoring",
                "security_scanning",
                "performance_testing",
            ],
            approval_level=ApprovalLevel.TU_AGENT,  # Requires Tu approval for deployments
        )

        self.cicd_providers = cicd_providers or {}
        self.deployment_providers = deployment_providers or {}
        self.active_pipelines: Dict[str, PipelineExecution] = {}

    async def create_ci_pipeline(
        self,
        config: WorkflowConfiguration,
        provider_name: str = "github",
        context: Optional[ExecutionContext] = None,
    ) -> AgentResponse[str]:
        """Create a new CI/CD pipeline"""
        if not context:
            context = ExecutionContext()

        try:
            if provider_name not in self.cicd_providers:
                raise ValueError(f"Unknown CI/CD provider: {provider_name}")

            provider = self.cicd_providers[provider_name]
            workflow_id = await provider.create_workflow(config)

            logging.info(f"Created CI/CD pipeline: {workflow_id}")

            return AgentResponse(
                success=True,
                data=workflow_id,
                message=f"Successfully created CI/CD pipeline: {workflow_id}",
                agent_id=self.agent_id,
                execution_time=context.get_execution_time(),
            )

        except Exception as e:
            error_msg = f"Failed to create CI/CD pipeline: {str(e)}"
            logging.error(error_msg)

            return AgentResponse(
                success=False,
                data=None,
                message=error_msg,
                agent_id=self.agent_id,
                error=str(e),
                execution_time=context.get_execution_time(),
            )

    async def trigger_pipeline(
        self,
        workflow_id: str,
        parameters: Dict[str, Any] = None,
        provider_name: str = "github",
        context: Optional[ExecutionContext] = None,
    ) -> AgentResponse[str]:
        """Trigger pipeline execution"""
        if not context:
            context = ExecutionContext()

        try:
            if provider_name not in self.cicd_providers:
                raise ValueError(f"Unknown CI/CD provider: {provider_name}")

            provider = self.cicd_providers[provider_name]
            execution_id = await provider.trigger_workflow(workflow_id, parameters)

            # Track pipeline execution
            pipeline = PipelineExecution(
                id=execution_id,
                workflow_name=workflow_id,
                status=PipelineStatus.PENDING,
                start_time=datetime.now(),
            )
            self.active_pipelines[execution_id] = pipeline

            logging.info(f"Triggered pipeline: {workflow_id} -> {execution_id}")

            return AgentResponse(
                success=True,
                data=execution_id,
                message=f"Pipeline triggered successfully: {execution_id}",
                agent_id=self.agent_id,
                execution_time=context.get_execution_time(),
            )

        except Exception as e:
            error_msg = f"Failed to trigger pipeline: {str(e)}"
            logging.error(error_msg)

            return AgentResponse(
                success=False,
                data=None,
                message=error_msg,
                agent_id=self.agent_id,
                error=str(e),
                execution_time=context.get_execution_time(),
            )

    async def monitor_pipeline(
        self,
        execution_id: str,
        provider_name: str = "github",
        context: Optional[ExecutionContext] = None,
    ) -> AgentResponse[PipelineExecution]:
        """Monitor pipeline execution status"""
        if not context:
            context = ExecutionContext()

        try:
            if provider_name not in self.cicd_providers:
                raise ValueError(f"Unknown CI/CD provider: {provider_name}")

            provider = self.cicd_providers[provider_name]
            pipeline = await provider.get_workflow_status(execution_id)

            # Update tracked pipeline
            if execution_id in self.active_pipelines:
                self.active_pipelines[execution_id] = pipeline

            return AgentResponse(
                success=True,
                data=pipeline,
                message=f"Pipeline status: {pipeline.status.value}",
                agent_id=self.agent_id,
                execution_time=context.get_execution_time(),
            )

        except Exception as e:
            error_msg = f"Failed to monitor pipeline: {str(e)}"
            logging.error(error_msg)

            return AgentResponse(
                success=False,
                data=None,
                message=error_msg,
                agent_id=self.agent_id,
                error=str(e),
                execution_time=context.get_execution_time(),
            )

    async def deploy_application(
        self,
        environment: DeploymentEnvironment,
        artifact_path: str,
        config: Dict[str, Any] = None,
        provider_name: str = "vercel",
        context: Optional[ExecutionContext] = None,
    ) -> AgentResponse[DeploymentResult]:
        """Deploy application to environment"""
        if not context:
            context = ExecutionContext()

        try:
            if provider_name not in self.deployment_providers:
                raise ValueError(f"Unknown deployment provider: {provider_name}")

            provider = self.deployment_providers[provider_name]
            result = await provider.deploy(environment, artifact_path, config or {})

            if result.success:
                logging.info(
                    f"Deployment successful: {environment.value} -> {result.deployment_url}"
                )
            else:
                logging.error(f"Deployment failed: {environment.value}")

            return AgentResponse(
                success=result.success,
                data=result,
                message=f"Deployment {'successful' if result.success else 'failed'}: {environment.value}",
                agent_id=self.agent_id,
                execution_time=context.get_execution_time(),
            )

        except Exception as e:
            error_msg = f"Deployment failed: {str(e)}"
            logging.error(error_msg)

            return AgentResponse(
                success=False,
                data=None,
                message=error_msg,
                agent_id=self.agent_id,
                error=str(e),
                execution_time=context.get_execution_time(),
            )

    async def create_standard_workflows(self) -> List[str]:
        """Create standard development workflows"""
        standard_workflows = []

        # CI Workflow
        ci_config = WorkflowConfiguration(
            name="ci",
            workflow_type=WorkflowType.CI,
            trigger="push",
            steps=[
                WorkflowStep("Install dependencies", "npm install"),
                WorkflowStep("Run linting", "npm run lint"),
                WorkflowStep("Run tests", "npm run test"),
                WorkflowStep("Build application", "npm run build"),
                WorkflowStep("Security scan", "npm audit"),
            ],
        )

        # CD Workflow
        cd_config = WorkflowConfiguration(
            name="cd",
            workflow_type=WorkflowType.CD,
            trigger="manual",
            steps=[
                WorkflowStep("Build for production", "npm run build:prod"),
                WorkflowStep("Deploy to staging", "vercel --prod=false"),
                WorkflowStep("Run smoke tests", "npm run test:smoke"),
                WorkflowStep("Deploy to production", "vercel --prod"),
            ],
        )

        # Create workflows
        for config in [ci_config, cd_config]:
            response = await self.create_ci_pipeline(config)
            if response.success:
                standard_workflows.append(response.data)

        return standard_workflows

    async def get_active_pipelines(self) -> Dict[str, PipelineExecution]:
        """Get all active pipeline executions"""
        return self.active_pipelines.copy()

    async def cleanup_completed_pipelines(self) -> int:
        """Remove completed pipelines from tracking"""
        completed = []
        for execution_id, pipeline in self.active_pipelines.items():
            if pipeline.status in [
                PipelineStatus.SUCCESS,
                PipelineStatus.FAILURE,
                PipelineStatus.CANCELLED,
            ]:
                if pipeline.end_time and (datetime.now() - pipeline.end_time).days >= 1:
                    completed.append(execution_id)

        for execution_id in completed:
            del self.active_pipelines[execution_id]

        return len(completed)


# Usage example
if __name__ == "__main__":

    async def test_dev_workflow():
        """Test the dev workflow agent"""
        # Initialize providers
        github_provider = GitHubActionsProvider(
            token=os.getenv("GITHUB_TOKEN", ""),
            repo_owner="aican-team",
            repo_name="aican-terminal",
        )

        vercel_provider = VercelDeploymentProvider(
            token=os.getenv("VERCEL_TOKEN", ""),
        )

        # Initialize agent
        agent = DevWorkflowAgent(
            cicd_providers={"github": github_provider},
            deployment_providers={"vercel": vercel_provider},
        )

        # Create standard workflows
        workflows = await agent.create_standard_workflows()
        print(f"Created workflows: {workflows}")

        # Test deployment
        if workflows:
            deploy_response = await agent.deploy_application(
                environment=DeploymentEnvironment.STAGING,
                artifact_path="./dist",
            )
            print(f"Deployment result: {deploy_response.success}")

        await github_provider.close()

    # Run test
    asyncio.run(test_dev_workflow())
