"""
Centralized N8N Workflow Registry

Production-ready workflow management with versioning and validation.

Based on industry best practices:
- AWS Step Functions: Workflow versioning and state machines
- Zapier/Make.com: Workflow templates and automation
- Salesforce Flow: Visual workflow builder patterns

Author: AiCan Team
Date: 2025-11-17
Version: 1.0.0
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import asdict

from aican.agents.n8n_automation_agent import (
    N8nWorkflow,
    N8nNode,
    N8nMetrics,
    WorkflowType,
    NodeType,
)


logger = logging.getLogger(__name__)


class N8nWorkflowRegistry:
    """
    Central registry for N8N workflows with versioning and validation.

    Features:
    - Workflow registration with schema validation
    - Version management (v1, v2, ...)
    - Workflow retrieval by ID or tag
    - Metrics tracking
    - Dependency mapping

    Industry Alignment:
    - AWS Step Functions: State machine registry
    - Airflow: DAG registry
    - Temporal: Workflow versioning
    """

    def __init__(self, registry_path: Optional[Path] = None):
        """
        Initialize workflow registry.

        Args:
            registry_path: Path to registry JSON file (default: experiments/n8n_workflows.json)
        """
        self.registry_path = registry_path or Path("experiments/n8n_workflows.json")
        self.workflows: Dict[str, Dict[str, N8nWorkflow]] = {}  # {workflow_id: {version: workflow}}
        self.metrics: Dict[str, N8nMetrics] = {}  # {workflow_id: metrics}

        # Load existing registry
        self._load_registry()

    def register_workflow(
        self,
        workflow: N8nWorkflow,
        version: str = "v1",
        force: bool = False
    ) -> str:
        """
        Register a new workflow with validation.

        Args:
            workflow: N8nWorkflow instance to register
            version: Workflow version (e.g., "v1", "v2")
            force: If True, overwrite existing version

        Returns:
            Workflow ID

        Raises:
            ValueError: If workflow already exists and force=False
            ValueError: If workflow validation fails

        Example:
            >>> from aican.agents.n8n_automation_agent import N8nWorkflow, WorkflowType
            >>> workflow = N8nWorkflow(
            ...     id="email_processor",
            ...     name="Email Processing Pipeline",
            ...     type=WorkflowType.EVENT_DRIVEN,
            ...     nodes=[...],
            ...     active=True
            ... )
            >>> registry = N8nWorkflowRegistry()
            >>> workflow_id = registry.register_workflow(workflow, version="v1")
        """
        # Validate workflow
        self._validate_workflow(workflow)

        # Check for existing version
        if workflow.id in self.workflows:
            if version in self.workflows[workflow.id] and not force:
                raise ValueError(
                    f"Workflow {workflow.id} version {version} already exists. "
                    f"Use force=True to overwrite."
                )
        else:
            self.workflows[workflow.id] = {}

        # Register workflow
        self.workflows[workflow.id][version] = workflow

        # Initialize metrics if not exists
        if workflow.id not in self.metrics:
            self.metrics[workflow.id] = N8nMetrics()

        # Save to disk
        self._save_registry()

        logger.info(f"Registered workflow: {workflow.id} (version: {version})")
        return workflow.id

    def get_workflow(
        self,
        workflow_id: str,
        version: str = "latest"
    ) -> N8nWorkflow:
        """
        Retrieve workflow by ID and version.

        Args:
            workflow_id: Unique workflow identifier
            version: Version to retrieve ("latest", "v1", "v2", ...)

        Returns:
            N8nWorkflow instance

        Raises:
            ValueError: If workflow or version not found

        Example:
            >>> registry = N8nWorkflowRegistry()
            >>> workflow = registry.get_workflow("email_processor", version="latest")
        """
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow not found: {workflow_id}")

        # Get latest version if requested
        if version == "latest":
            versions = sorted(self.workflows[workflow_id].keys())
            if not versions:
                raise ValueError(f"No versions found for workflow: {workflow_id}")
            version = versions[-1]

        if version not in self.workflows[workflow_id]:
            raise ValueError(
                f"Version {version} not found for workflow {workflow_id}. "
                f"Available: {list(self.workflows[workflow_id].keys())}"
            )

        return self.workflows[workflow_id][version]

    def list_workflows(
        self,
        workflow_type: Optional[WorkflowType] = None,
        tags: Optional[List[str]] = None,
        active_only: bool = False
    ) -> List[Dict[str, Any]]:
        """
        List all registered workflows with filters.

        Args:
            workflow_type: Filter by workflow type
            tags: Filter by tags (any tag matches)
            active_only: If True, only return active workflows

        Returns:
            List of workflow metadata dicts

        Example:
            >>> registry = N8nWorkflowRegistry()
            >>> active_workflows = registry.list_workflows(active_only=True)
            >>> event_driven = registry.list_workflows(workflow_type=WorkflowType.EVENT_DRIVEN)
        """
        results = []

        for workflow_id, versions in self.workflows.items():
            # Get latest version for filtering
            latest_version = sorted(versions.keys())[-1]
            workflow = versions[latest_version]

            # Apply filters
            if workflow_type and workflow.type != workflow_type:
                continue

            if active_only and not workflow.active:
                continue

            if tags and not any(tag in workflow.tags for tag in tags):
                continue

            # Build metadata
            results.append({
                "workflow_id": workflow_id,
                "name": workflow.name,
                "type": workflow.type.value,
                "versions": list(versions.keys()),
                "latest_version": latest_version,
                "active": workflow.active,
                "tags": workflow.tags,
                "node_count": len(workflow.nodes),
                "description": workflow.description,
            })

        return results

    def get_metrics(self, workflow_id: str) -> N8nMetrics:
        """
        Get execution metrics for workflow.

        Args:
            workflow_id: Unique workflow identifier

        Returns:
            N8nMetrics instance

        Example:
            >>> metrics = registry.get_metrics("email_processor")
            >>> print(f"Success rate: {metrics.executions_successful / metrics.executions_total * 100:.1f}%")
        """
        if workflow_id not in self.metrics:
            return N8nMetrics()

        return self.metrics[workflow_id]

    def update_metrics(
        self,
        workflow_id: str,
        execution_successful: bool,
        duration_ms: float,
        cost: float = 0.0
    ):
        """
        Update workflow execution metrics.

        Args:
            workflow_id: Unique workflow identifier
            execution_successful: Whether execution succeeded
            duration_ms: Execution duration in milliseconds
            cost: Estimated cost in USD

        Example:
            >>> registry.update_metrics(
            ...     workflow_id="email_processor",
            ...     execution_successful=True,
            ...     duration_ms=1250.5,
            ...     cost=0.002
            ... )
        """
        if workflow_id not in self.metrics:
            self.metrics[workflow_id] = N8nMetrics()

        metrics = self.metrics[workflow_id]

        # Update counters
        metrics.executions_total += 1
        if execution_successful:
            metrics.executions_successful += 1
        else:
            metrics.executions_failed += 1

        # Update duration (rolling average)
        if metrics.executions_total == 1:
            metrics.average_duration_ms = duration_ms
        else:
            metrics.average_duration_ms = (
                (metrics.average_duration_ms * (metrics.executions_total - 1) + duration_ms)
                / metrics.executions_total
            )

        # Update error rate
        metrics.error_rate = metrics.executions_failed / metrics.executions_total

        # Update cost
        metrics.cost_estimate += cost

        # Save to disk
        self._save_registry()

    def delete_workflow(
        self,
        workflow_id: str,
        version: Optional[str] = None
    ):
        """
        Delete workflow or specific version.

        Args:
            workflow_id: Unique workflow identifier
            version: If provided, delete only this version; if None, delete all versions

        Raises:
            ValueError: If workflow or version not found

        Example:
            >>> # Delete specific version
            >>> registry.delete_workflow("email_processor", version="v1")
            >>>
            >>> # Delete entire workflow (all versions)
            >>> registry.delete_workflow("email_processor")
        """
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow not found: {workflow_id}")

        if version is None:
            # Delete all versions
            del self.workflows[workflow_id]
            if workflow_id in self.metrics:
                del self.metrics[workflow_id]
            logger.info(f"Deleted workflow: {workflow_id} (all versions)")
        else:
            # Delete specific version
            if version not in self.workflows[workflow_id]:
                raise ValueError(f"Version {version} not found for workflow {workflow_id}")

            del self.workflows[workflow_id][version]

            # If no versions left, delete workflow entirely
            if not self.workflows[workflow_id]:
                del self.workflows[workflow_id]
                if workflow_id in self.metrics:
                    del self.metrics[workflow_id]

            logger.info(f"Deleted workflow: {workflow_id} (version: {version})")

        self._save_registry()

    def _validate_workflow(self, workflow: N8nWorkflow):
        """
        Validate workflow schema.

        Raises:
            ValueError: If validation fails
        """
        # Check required fields
        if not workflow.id:
            raise ValueError("Workflow ID is required")

        if not workflow.name:
            raise ValueError("Workflow name is required")

        if not isinstance(workflow.type, WorkflowType):
            raise ValueError(f"Invalid workflow type: {workflow.type}")

        # Validate nodes
        if not workflow.nodes:
            raise ValueError("Workflow must have at least one node")

        # Check for duplicate node IDs
        node_ids = [node.id for node in workflow.nodes]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("Duplicate node IDs found")

        # Validate node types
        for node in workflow.nodes:
            if not isinstance(node.type, NodeType):
                raise ValueError(f"Invalid node type: {node.type}")

        logger.debug(f"Workflow validation passed: {workflow.id}")

    def _load_registry(self):
        """Load registry from disk."""
        if not self.registry_path.exists():
            logger.info(f"Registry file not found, creating new: {self.registry_path}")
            self.registry_path.parent.mkdir(parents=True, exist_ok=True)
            self._save_registry()
            return

        try:
            with open(self.registry_path, 'r') as f:
                data = json.load(f)

            # Reconstruct workflows
            for workflow_id, versions in data.get("workflows", {}).items():
                self.workflows[workflow_id] = {}
                for version, workflow_data in versions.items():
                    # Convert back to N8nWorkflow
                    # Note: This is simplified; in production, use proper deserialization
                    self.workflows[workflow_id][version] = workflow_data

            # Reconstruct metrics
            for workflow_id, metrics_data in data.get("metrics", {}).items():
                self.metrics[workflow_id] = N8nMetrics(**metrics_data)

            logger.info(f"Loaded registry with {len(self.workflows)} workflows")

        except Exception as e:
            logger.error(f"Failed to load registry: {e}")
            # Start fresh on error
            self.workflows = {}
            self.metrics = {}

    def _save_registry(self):
        """Save registry to disk."""
        data = {
            "schema": "v1",
            "workflows": self.workflows,
            "metrics": {
                workflow_id: asdict(metrics)
                for workflow_id, metrics in self.metrics.items()
            },
            "last_updated": datetime.now(timezone.utc).isoformat()
        }

        self.registry_path.parent.mkdir(parents=True, exist_ok=True)

        with open(self.registry_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)

        logger.debug(f"Registry saved to {self.registry_path}")


# Singleton instance
_registry_instance: Optional[N8nWorkflowRegistry] = None


def get_registry() -> N8nWorkflowRegistry:
    """
    Get singleton registry instance.

    Returns:
        N8nWorkflowRegistry instance

    Example:
        >>> from aican.n8n.workflow_registry import get_registry
        >>> registry = get_registry()
        >>> workflows = registry.list_workflows(active_only=True)
    """
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = N8nWorkflowRegistry()
    return _registry_instance
