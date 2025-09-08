"""
GitHub Actions Compatibility Layer
================================

Workflow templates, composite action development, security best practices,
and enterprise-grade CI/CD integration patterns.
"""

import asyncio
import json
import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import jinja2
import yaml

from .interfaces import IConfiguration, TaskContext, TaskResult, TaskStatus


@dataclass
class WorkflowStep:
    """GitHub Actions workflow step definition."""

    name: str
    uses: Optional[str] = None
    run: Optional[str] = None
    with_: Optional[Dict[str, Any]] = None
    env: Optional[Dict[str, str]] = None
    if_: Optional[str] = None
    continue_on_error: bool = False
    timeout_minutes: Optional[int] = None
    shell: Optional[str] = None
    working_directory: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to GitHub Actions YAML format."""
        step = {"name": self.name}

        if self.uses:
            step["uses"] = self.uses
        if self.run:
            step["run"] = self.run
        if self.with_:
            step["with"] = self.with_
        if self.env:
            step["env"] = self.env
        if self.if_:
            step["if"] = self.if_
        if self.continue_on_error:
            step["continue-on-error"] = self.continue_on_error
        if self.timeout_minutes:
            step["timeout-minutes"] = self.timeout_minutes
        if self.shell:
            step["shell"] = self.shell
        if self.working_directory:
            step["working-directory"] = self.working_directory

        return step


@dataclass
class WorkflowJob:
    """GitHub Actions workflow job definition."""

    name: str
    runs_on: Union[str, List[str]]
    steps: List[WorkflowStep]
    needs: Optional[List[str]] = None
    if_: Optional[str] = None
    strategy: Optional[Dict[str, Any]] = None
    environment: Optional[str] = None
    concurrency: Optional[Dict[str, Any]] = None
    timeout_minutes: Optional[int] = None
    permissions: Optional[Dict[str, str]] = None
    defaults: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to GitHub Actions YAML format."""
        job = {
            "name": self.name,
            "runs-on": self.runs_on,
            "steps": [step.to_dict() for step in self.steps],
        }

        if self.needs:
            job["needs"] = self.needs
        if self.if_:
            job["if"] = self.if_
        if self.strategy:
            job["strategy"] = self.strategy
        if self.environment:
            job["environment"] = self.environment
        if self.concurrency:
            job["concurrency"] = self.concurrency
        if self.timeout_minutes:
            job["timeout-minutes"] = self.timeout_minutes
        if self.permissions:
            job["permissions"] = self.permissions
        if self.defaults:
            job["defaults"] = self.defaults

        return job


@dataclass
class WorkflowDefinition:
    """GitHub Actions workflow definition."""

    name: str
    on: Dict[str, Any]
    jobs: Dict[str, WorkflowJob]
    env: Optional[Dict[str, str]] = None
    defaults: Optional[Dict[str, Any]] = None
    concurrency: Optional[Dict[str, Any]] = None
    permissions: Optional[Dict[str, str]] = None

    def to_yaml(self) -> str:
        """Convert to GitHub Actions YAML workflow."""
        workflow = {
            "name": self.name,
            "on": self.on,
            "jobs": {job_id: job.to_dict() for job_id, job in self.jobs.items()},
        }

        if self.env:
            workflow["env"] = self.env
        if self.defaults:
            workflow["defaults"] = self.defaults
        if self.concurrency:
            workflow["concurrency"] = self.concurrency
        if self.permissions:
            workflow["permissions"] = self.permissions

        return yaml.dump(workflow, default_flow_style=False, sort_keys=False)


class IWorkflowTemplate(ABC):
    """Interface for workflow templates - Single Responsibility."""

    @abstractmethod
    def generate(self, context: Dict[str, Any]) -> WorkflowDefinition:
        """Generate workflow from template."""
        pass

    @abstractmethod
    def get_template_info(self) -> Dict[str, Any]:
        """Get template metadata."""
        pass


class IActionBuilder(ABC):
    """Interface for custom action builders - Single Responsibility."""

    @abstractmethod
    def build_composite_action(
        self,
        name: str,
        steps: List[WorkflowStep],
        inputs: Optional[Dict[str, Any]] = None,
        outputs: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build composite action YAML."""
        pass

    @abstractmethod
    def build_docker_action(
        self,
        name: str,
        dockerfile_path: str,
        inputs: Optional[Dict[str, Any]] = None,
        outputs: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build Docker action YAML."""
        pass


class ISecurityManager(ABC):
    """Interface for GitHub Actions security management."""

    @abstractmethod
    def validate_workflow_security(self, workflow: WorkflowDefinition) -> List[str]:
        """Validate workflow for security issues."""
        pass

    @abstractmethod
    def apply_security_best_practices(
        self, workflow: WorkflowDefinition
    ) -> WorkflowDefinition:
        """Apply security best practices to workflow."""
        pass

    @abstractmethod
    def generate_oidc_config(self, provider: str) -> Dict[str, Any]:
        """Generate OIDC configuration."""
        pass


class CICDWorkflowTemplate(IWorkflowTemplate):
    """CI/CD workflow template for AiCan Framework."""

    def generate(self, context: Dict[str, Any]) -> WorkflowDefinition:
        """Generate CI/CD workflow."""

        # Extract context
        python_version = context.get("python_version", "3.11")
        test_command = context.get("test_command", "pytest")
        build_command = context.get("build_command", "python -m build")
        security_scan = context.get("security_scan", True)
        deploy_env = context.get("deploy_environment", "production")

        # Build workflow steps
        checkout_step = WorkflowStep(name="Checkout code", uses="actions/checkout@v4")

        python_setup_step = WorkflowStep(
            name="Set up Python",
            uses="actions/setup-python@v4",
            with_={"python-version": python_version, "cache": "pip"},
        )

        deps_install_step = WorkflowStep(
            name="Install dependencies",
            run="""
pip install --upgrade pip
pip install -e .
pip install pytest pytest-cov pytest-xdist
pip install safety bandit semgrep
""".strip(),
        )

        lint_step = WorkflowStep(
            name="Lint code",
            run="""
python -m flake8 framework/ --max-line-length=100
python -m black --check framework/
python -m isort --check-only framework/
""".strip(),
        )

        test_step = WorkflowStep(
            name="Run tests",
            run=f"{test_command} --cov=framework --cov-report=xml --cov-report=html -n auto",
            env={"PYTHONPATH": "."},
        )

        security_steps = []
        if security_scan:
            security_steps = [
                WorkflowStep(
                    name="Security scan - Safety",
                    run="safety check --json | tee safety-report.json",
                    continue_on_error=True,
                ),
                WorkflowStep(
                    name="Security scan - Bandit",
                    run="bandit -r framework/ -f json -o bandit-report.json",
                    continue_on_error=True,
                ),
                WorkflowStep(
                    name="Security scan - Semgrep",
                    run="semgrep --config=auto framework/ --json -o semgrep-report.json",
                    continue_on_error=True,
                ),
            ]

        build_step = WorkflowStep(name="Build package", run=build_command)

        upload_coverage_step = WorkflowStep(
            name="Upload coverage to Codecov",
            uses="codecov/codecov-action@v3",
            with_={
                "file": "./coverage.xml",
                "flags": "unittests",
                "name": "codecov-umbrella",
            },
        )

        # Build jobs
        test_job = WorkflowJob(
            name="Test and Quality Checks",
            runs_on="ubuntu-latest",
            steps=[
                checkout_step,
                python_setup_step,
                deps_install_step,
                lint_step,
                test_step,
                *security_steps,
                upload_coverage_step,
            ],
            permissions={"contents": "read", "security-events": "write"},
        )

        build_job = WorkflowJob(
            name="Build Package",
            runs_on="ubuntu-latest",
            needs=["test"],
            steps=[
                checkout_step,
                python_setup_step,
                deps_install_step,
                build_step,
                WorkflowStep(
                    name="Upload build artifacts",
                    uses="actions/upload-artifact@v3",
                    with_={
                        "name": "dist-packages",
                        "path": "dist/",
                        "retention-days": 30,
                    },
                ),
            ],
        )

        deploy_job = WorkflowJob(
            name="Deploy",
            runs_on="ubuntu-latest",
            needs=["build"],
            environment=deploy_env,
            if_="github.ref == 'refs/heads/main'",
            steps=[
                checkout_step,
                WorkflowStep(
                    name="Download build artifacts",
                    uses="actions/download-artifact@v3",
                    with_={"name": "dist-packages", "path": "dist/"},
                ),
                WorkflowStep(
                    name="Deploy to PyPI",
                    uses="pypa/gh-action-pypi-publish@release/v1",
                    with_={"password": "${{ secrets.PYPI_API_TOKEN }}"},
                    if_="startsWith(github.ref, 'refs/tags/')",
                ),
            ],
            permissions={"contents": "read", "id-token": "write"},
        )

        # Create workflow
        workflow = WorkflowDefinition(
            name="CI/CD Pipeline",
            on={
                "push": {"branches": ["main", "develop"], "tags": ["v*"]},
                "pull_request": {"branches": ["main", "develop"]},
                "workflow_dispatch": {},
            },
            jobs={"test": test_job, "build": build_job, "deploy": deploy_job},
            env={"PYTHON_VERSION": python_version, "FORCE_COLOR": "1"},
            concurrency={
                "group": "${{ github.workflow }}-${{ github.ref }}",
                "cancel-in-progress": True,
            },
            permissions={"contents": "read"},
        )

        return workflow

    def get_template_info(self) -> Dict[str, Any]:
        """Get template metadata."""
        return {
            "name": "CI/CD Pipeline",
            "description": "Comprehensive CI/CD workflow for Python projects",
            "version": "1.0.0",
            "supported_languages": ["python"],
            "features": [
                "automated_testing",
                "security_scanning",
                "code_quality_checks",
                "artifact_building",
                "deployment_automation",
            ],
        }


class CompositeActionBuilder(IActionBuilder):
    """Builder for GitHub Actions composite actions."""

    def build_composite_action(
        self,
        name: str,
        steps: List[WorkflowStep],
        inputs: Optional[Dict[str, Any]] = None,
        outputs: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build composite action YAML."""

        action = {
            "name": name,
            "description": f"Composite action for {name}",
            "runs": {"using": "composite", "steps": [step.to_dict() for step in steps]},
        }

        if inputs:
            action["inputs"] = inputs

        if outputs:
            action["outputs"] = outputs

        # Add shell to all run steps
        for step in action["runs"]["steps"]:
            if "run" in step and "shell" not in step:
                step["shell"] = "bash"

        return yaml.dump(action, default_flow_style=False, sort_keys=False)

    def build_docker_action(
        self,
        name: str,
        dockerfile_path: str,
        inputs: Optional[Dict[str, Any]] = None,
        outputs: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build Docker action YAML."""

        action = {
            "name": name,
            "description": f"Docker action for {name}",
            "runs": {"using": "docker", "image": dockerfile_path},
        }

        if inputs:
            action["inputs"] = inputs

        if outputs:
            action["outputs"] = outputs

        return yaml.dump(action, default_flow_style=False, sort_keys=False)


class GitHubActionsSecurityManager(ISecurityManager):
    """Security management for GitHub Actions workflows."""

    def __init__(self):
        self._logger = logging.getLogger(__name__)

        # Security rules
        self._dangerous_actions = ["actions/github-script", "github/super-linter"]

        self._required_permissions = {
            "contents": "read",
            "actions": "read",
            "security-events": "write",
        }

    def validate_workflow_security(self, workflow: WorkflowDefinition) -> List[str]:
        """Validate workflow for security issues."""
        issues = []

        # Check workflow-level permissions
        if not workflow.permissions:
            issues.append("Missing workflow-level permissions")
        else:
            # Check for overly broad permissions
            if "contents" in workflow.permissions:
                if workflow.permissions["contents"] == "write":
                    issues.append(
                        "Overly broad 'contents: write' permission at workflow level"
                    )

        # Check each job
        for job_id, job in workflow.jobs.items():
            issues.extend(self._validate_job_security(job_id, job))

        return issues

    def apply_security_best_practices(
        self, workflow: WorkflowDefinition
    ) -> WorkflowDefinition:
        """Apply security best practices to workflow."""

        # Set secure defaults for permissions
        if not workflow.permissions:
            workflow.permissions = {"contents": "read"}

        # Apply security to each job
        for job in workflow.jobs.values():
            # Pin action versions to full SHA
            for step in job.steps:
                if step.uses:
                    step.uses = self._pin_action_version(step.uses)

            # Set job-level permissions if not set
            if not job.permissions:
                job.permissions = {"contents": "read"}

        return workflow

    def generate_oidc_config(self, provider: str) -> Dict[str, Any]:
        """Generate OIDC configuration."""
        configs = {
            "aws": {
                "permissions": {"id-token": "write", "contents": "read"},
                "steps": [
                    WorkflowStep(
                        name="Configure AWS credentials",
                        uses="aws-actions/configure-aws-credentials@v4",
                        with_={
                            "role-to-assume": "${{ vars.AWS_ROLE_TO_ASSUME }}",
                            "role-session-name": "GitHubActions",
                            "aws-region": "${{ vars.AWS_REGION }}",
                        },
                    ).to_dict()
                ],
            },
            "azure": {
                "permissions": {"id-token": "write", "contents": "read"},
                "steps": [
                    WorkflowStep(
                        name="Azure Login",
                        uses="azure/login@v1",
                        with_={
                            "client-id": "${{ vars.AZURE_CLIENT_ID }}",
                            "tenant-id": "${{ vars.AZURE_TENANT_ID }}",
                            "subscription-id": "${{ vars.AZURE_SUBSCRIPTION_ID }}",
                        },
                    ).to_dict()
                ],
            },
            "gcp": {
                "permissions": {"id-token": "write", "contents": "read"},
                "steps": [
                    WorkflowStep(
                        name="Authenticate to Google Cloud",
                        uses="google-github-actions/auth@v2",
                        with_={
                            "workload_identity_provider": "${{ vars.WIF_PROVIDER }}",
                            "service_account": "${{ vars.WIF_SERVICE_ACCOUNT }}",
                        },
                    ).to_dict()
                ],
            },
        }

        return configs.get(provider, {})

    def _validate_job_security(self, job_id: str, job: WorkflowJob) -> List[str]:
        """Validate job security."""
        issues = []

        # Check for dangerous actions
        for step in job.steps:
            if step.uses:
                action_name = step.uses.split("@")[0]
                if action_name in self._dangerous_actions:
                    issues.append(
                        f"Job '{job_id}' uses potentially dangerous action: {action_name}"
                    )

        # Check for write permissions
        if job.permissions:
            for perm, level in job.permissions.items():
                if level == "write" and perm in ["contents", "actions", "packages"]:
                    issues.append(f"Job '{job_id}' has write permission for '{perm}'")

        return issues

    def _pin_action_version(self, action_uses: str) -> str:
        """Pin action to full SHA if using version tag."""
        if "@" not in action_uses:
            return action_uses

        action_name, version = action_uses.split("@", 1)

        # Skip if already using SHA
        if len(version) == 40 and all(c in "0123456789abcdef" for c in version.lower()):
            return action_uses

        # For common actions, return pinned versions (in real implementation,
        # this would query GitHub API to get the SHA for the version)
        pinned_versions = {
            "actions/checkout@v4": "actions/checkout@b4ffde65f46336ab88eb53be808477a3936bae11",
            "actions/setup-python@v4": "actions/setup-python@65d7f2d534ac1bc67fcd62888c5f4f3d2cb2b236",
            "actions/upload-artifact@v3": "actions/upload-artifact@a8a3f3ad30e3422c9c7b888a15615d19a852ae32",
        }

        return pinned_versions.get(action_uses, action_uses)


class GitHubActionsIntegration:
    """
    Main GitHub Actions integration orchestrator.
    Manages workflow generation, action building, and security.
    """

    def __init__(
        self,
        config: IConfiguration,
        template_engine: Optional[jinja2.Environment] = None,
    ):
        self._config = config
        self._logger = logging.getLogger(__name__)

        # Initialize Jinja2 for template rendering
        self._jinja_env = template_engine or jinja2.Environment(
            loader=jinja2.DictLoader({}), trim_blocks=True, lstrip_blocks=True
        )

        # Initialize components
        self._security_manager = GitHubActionsSecurityManager()
        self._action_builder = CompositeActionBuilder()
        self._workflow_templates = {"cicd": CICDWorkflowTemplate()}

    def generate_workflow(
        self, template_name: str, context: Dict[str, Any], output_path: str
    ) -> bool:
        """Generate workflow from template."""
        try:
            template = self._workflow_templates.get(template_name)
            if not template:
                self._logger.error(f"Unknown template: {template_name}")
                return False

            # Generate workflow
            workflow = template.generate(context)

            # Apply security best practices
            workflow = self._security_manager.apply_security_best_practices(workflow)

            # Validate security
            security_issues = self._security_manager.validate_workflow_security(
                workflow
            )
            if security_issues:
                self._logger.warning("Security issues found:")
                for issue in security_issues:
                    self._logger.warning(f"  - {issue}")

            # Write workflow file
            workflow_yaml = workflow.to_yaml()
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            Path(output_path).write_text(workflow_yaml)

            self._logger.info(f"Workflow generated: {output_path}")
            return True

        except Exception as e:
            self._logger.error(f"Failed to generate workflow: {e}")
            return False

    def create_custom_action(
        self, name: str, action_type: str, config: Dict[str, Any], output_path: str
    ) -> bool:
        """Create custom GitHub Action."""
        try:
            action_yaml = None

            if action_type == "composite":
                steps = [
                    WorkflowStep(**step_config)
                    for step_config in config.get("steps", [])
                ]
                action_yaml = self._action_builder.build_composite_action(
                    name=name,
                    steps=steps,
                    inputs=config.get("inputs"),
                    outputs=config.get("outputs"),
                )

            elif action_type == "docker":
                action_yaml = self._action_builder.build_docker_action(
                    name=name,
                    dockerfile_path=config.get("dockerfile", "Dockerfile"),
                    inputs=config.get("inputs"),
                    outputs=config.get("outputs"),
                )

            else:
                self._logger.error(f"Unknown action type: {action_type}")
                return False

            # Write action file
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            Path(output_path).write_text(action_yaml)

            self._logger.info(f"Custom action created: {output_path}")
            return True

        except Exception as e:
            self._logger.error(f"Failed to create custom action: {e}")
            return False

    def setup_enterprise_workflows(self, repository_path: str) -> bool:
        """Setup enterprise workflow templates."""
        try:
            workflows_dir = Path(repository_path) / ".github" / "workflows"
            workflows_dir.mkdir(parents=True, exist_ok=True)

            # Generate standard workflows
            workflows_to_create = [
                {
                    "template": "cicd",
                    "filename": "ci-cd.yml",
                    "context": {
                        "python_version": "3.11",
                        "test_command": "pytest --cov=framework --cov-report=xml -x -v",
                        "security_scan": True,
                        "deploy_environment": "production",
                    },
                }
            ]

            for workflow_config in workflows_to_create:
                output_path = workflows_dir / workflow_config["filename"]
                success = self.generate_workflow(
                    workflow_config["template"],
                    workflow_config["context"],
                    str(output_path),
                )

                if not success:
                    return False

            # Create reusable workflows directory
            reusable_dir = workflows_dir / "reusable"
            reusable_dir.mkdir(exist_ok=True)

            self._logger.info("Enterprise workflows setup completed")
            return True

        except Exception as e:
            self._logger.error(f"Failed to setup enterprise workflows: {e}")
            return False

    def validate_existing_workflows(self, workflows_dir: str) -> Dict[str, List[str]]:
        """Validate existing workflows for security issues."""
        validation_results = {}

        workflows_path = Path(workflows_dir)
        if not workflows_path.exists():
            return validation_results

        for workflow_file in workflows_path.glob("*.yml"):
            try:
                workflow_data = yaml.safe_load(workflow_file.read_text())

                # Convert to workflow definition for validation
                # This is a simplified conversion - full implementation would be more robust
                workflow = self._convert_yaml_to_workflow(workflow_data)

                security_issues = self._security_manager.validate_workflow_security(
                    workflow
                )
                validation_results[workflow_file.name] = security_issues

            except Exception as e:
                validation_results[workflow_file.name] = [f"Failed to validate: {e}"]

        return validation_results

    def _convert_yaml_to_workflow(
        self, workflow_data: Dict[str, Any]
    ) -> WorkflowDefinition:
        """Convert YAML workflow data to WorkflowDefinition."""
        # Simplified conversion - in real implementation this would be more complete
        jobs = {}

        for job_id, job_data in workflow_data.get("jobs", {}).items():
            steps = []
            for step_data in job_data.get("steps", []):
                step = WorkflowStep(
                    name=step_data.get("name", ""),
                    uses=step_data.get("uses"),
                    run=step_data.get("run"),
                )
                steps.append(step)

            job = WorkflowJob(
                name=job_data.get("name", job_id),
                runs_on=job_data.get("runs-on", "ubuntu-latest"),
                steps=steps,
                permissions=job_data.get("permissions"),
            )
            jobs[job_id] = job

        return WorkflowDefinition(
            name=workflow_data.get("name", "Workflow"),
            on=workflow_data.get("on", {}),
            jobs=jobs,
            permissions=workflow_data.get("permissions"),
        )
