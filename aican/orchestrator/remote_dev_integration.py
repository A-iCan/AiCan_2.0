"""Integration module for Remote Development workflow with AiCan Orchestrator"""

from typing import Dict, List, Any, Optional
from datetime import datetime
import asyncio

from aican.orchestrator.core import AiCanOrchestrator
from aican.state.models import (
    AiCanAgentState,
    Task,
    TaskPriority,
    TaskStatus,
    add_task_to_state,
    transition_phase,
)
from aican.workflows.remote_dev_workflow import (
    RemoteDevelopmentWorkflow,
    setup_enterprise_remote_dev,
    harden_remote_security,
    setup_ai_development_tools,
    quick_remote_setup,
)


class RemoteDevelopmentOrchestrator(AiCanOrchestrator):
    """Extended orchestrator with remote development capabilities"""

    def __init__(self, llm_model=None):
        super().__init__(llm_model)
        self.remote_dev_workflow = None

        # Add remote development specific strategies
        self.remote_strategies = {
            "full_enterprise": self._enterprise_strategy,
            "security_focused": self._security_strategy,
            "ai_enhanced": self._ai_strategy,
            "quick_setup": self._quick_strategy,
        }

    def _analyze_remote_dev_requirements(self, task_description: str) -> Dict[str, Any]:
        """Analyze task to determine remote development requirements"""

        requirements = {
            "setup_type": "full_enterprise",  # default
            "components": [],
            "priority": TaskPriority.HIGH,
            "estimated_time": 30,  # minutes
        }

        # Analyze task description for specific requirements
        task_lower = task_description.lower()

        # Determine setup type
        if "quick" in task_lower or "fast" in task_lower:
            requirements["setup_type"] = "quick_setup"
            requirements["estimated_time"] = 5
        elif "security" in task_lower or "harden" in task_lower:
            requirements["setup_type"] = "security_focused"
            requirements["estimated_time"] = 15
        elif "ai" in task_lower or "copilot" in task_lower:
            requirements["setup_type"] = "ai_enhanced"
            requirements["estimated_time"] = 10
        elif "enterprise" in task_lower or "complete" in task_lower:
            requirements["setup_type"] = "full_enterprise"
            requirements["estimated_time"] = 30

        # Determine components needed
        if "ssh" in task_lower:
            requirements["components"].append("ssh_setup")
        if "tunnel" in task_lower:
            requirements["components"].append("tunnel_setup")
        if "monitor" in task_lower:
            requirements["components"].append("monitoring")
        if "copilot" in task_lower or "ai" in task_lower:
            requirements["components"].append("ai_integration")
        if "security" in task_lower:
            requirements["components"].append("security_hardening")

        # If no specific components, include all for enterprise setup
        if (
            not requirements["components"]
            and requirements["setup_type"] == "full_enterprise"
        ):
            requirements["components"] = [
                "ssh_setup",
                "tunnel_setup",
                "security_hardening",
                "ai_integration",
                "monitoring",
            ]

        return requirements

    async def analyze_task(self, state: AiCanAgentState) -> AiCanAgentState:
        """Extended task analysis for remote development tasks"""

        # Get the latest task
        latest_message = state["messages"][-1]["content"]

        # Check if this is a remote development task
        is_remote_dev = any(
            keyword in latest_message.lower()
            for keyword in [
                "remote",
                "vscode",
                "vs code",
                "ssh",
                "tunnel",
                "copilot",
                "remote development",
                "remote access",
                "remote coding",
            ]
        )

        if is_remote_dev:
            # Analyze remote development requirements
            requirements = self._analyze_remote_dev_requirements(latest_message)

            # Update state with remote dev context
            state["task_type"] = "remote_development"
            state["remote_dev_requirements"] = requirements
            state["accumulated_data"]["setup_type"] = requirements["setup_type"]

            # Add remote development agents to active agents
            state["active_agents"] = self._get_remote_dev_agents(requirements)

            # Create task for tracking
            task = Task(
                id=f"remote_dev_{datetime.now().timestamp()}",
                description=f"Setup VS Code remote development: {requirements['setup_type']}",
                priority=requirements["priority"],
                status=TaskStatus.PENDING,
                assigned_to="remote_dev_workflow",
                created_at=datetime.now(),
                metadata=requirements,
            )

            state = add_task_to_state(state, task)
        else:
            # Use parent class analysis for non-remote tasks
            state = await super().analyze_task(state)

        return state

    async def plan_execution(self, state: AiCanAgentState) -> AiCanAgentState:
        """Extended planning for remote development tasks"""

        if state.get("task_type") == "remote_development":
            requirements = state["remote_dev_requirements"]
            strategy = self.remote_strategies.get(
                requirements["setup_type"], self._enterprise_strategy
            )

            # Generate execution plan using selected strategy
            execution_plan = strategy(requirements)
            state["coordination_plan"] = execution_plan

            # Log the plan
            state["messages"].append(
                {
                    "role": "system",
                    "content": f"Remote development plan: {execution_plan}",
                    "timestamp": datetime.now().isoformat(),
                }
            )
        else:
            # Use parent class planning
            state = await super().plan_execution(state)

        return state

    async def delegate_to_agents(self, state: AiCanAgentState) -> AiCanAgentState:
        """Extended delegation for remote development workflow"""

        if state.get("task_type") == "remote_development":
            # Initialize remote development workflow
            self.remote_dev_workflow = RemoteDevelopmentWorkflow(self)

            requirements = state["remote_dev_requirements"]
            setup_type = requirements["setup_type"]

            # Execute appropriate workflow based on setup type
            try:
                if setup_type == "full_enterprise":
                    result = await self.remote_dev_workflow.execute_full_setup(
                        requirements
                    )
                elif setup_type == "security_focused":
                    result = await self.remote_dev_workflow.execute_security_hardening()
                elif setup_type == "ai_enhanced":
                    result = await self.remote_dev_workflow.execute_ai_setup()
                elif setup_type == "quick_setup":
                    result = await self.remote_dev_workflow.execute_quick_start()
                else:
                    result = await self.remote_dev_workflow.execute_full_setup(
                        requirements
                    )

                # Store results in state
                state["remote_dev_result"] = result

                if result["success"]:
                    # Add deployment package as artifact
                    if "deployment_package" in result:
                        state["artifacts"]["remote_dev_package"] = result[
                            "deployment_package"
                        ]

                    # Update state with success
                    state["messages"].append(
                        {
                            "role": "assistant",
                            "content": {
                                "status": "success",
                                "message": "Remote development environment configured successfully",
                                "details": result,
                            },
                            "timestamp": datetime.now().isoformat(),
                        }
                    )
                else:
                    # Handle failure
                    state["error_count"] += 1
                    state["error_log"].append(
                        {
                            "timestamp": datetime.now().isoformat(),
                            "error": result.get("error", "Unknown error"),
                            "phase": "remote_dev_setup",
                        }
                    )

            except Exception as e:
                state["error_count"] += 1
                state["error_log"].append(
                    {
                        "timestamp": datetime.now().isoformat(),
                        "error": str(e),
                        "phase": "remote_dev_delegation",
                    }
                )
        else:
            # Use parent class delegation
            state = await super().delegate_to_agents(state)

        return state

    def _get_remote_dev_agents(self, requirements: Dict[str, Any]) -> List[str]:
        """Get list of agents needed for remote development"""

        agents = []
        components = requirements.get("components", [])

        if "ssh_setup" in components or "tunnel_setup" in components:
            agents.append("vscode_remote")
        if "security_hardening" in components:
            agents.append("remote_security")
        if "ai_integration" in components:
            agents.append("ai_integration")
        if "monitoring" in components:
            agents.append("remote_monitoring")

        return agents

    # Strategy methods for different setup types
    def _enterprise_strategy(
        self, requirements: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Enterprise setup strategy"""
        return [
            {"step": "environment_analysis", "agent": "vscode_remote", "timeout": 300},
            {"step": "security_hardening", "agent": "remote_security", "timeout": 600},
            {"step": "ai_integration", "agent": "ai_integration", "timeout": 300},
            {"step": "monitoring_setup", "agent": "remote_monitoring", "timeout": 300},
            {"step": "validation", "agent": "testing", "timeout": 180},
        ]

    def _security_strategy(self, requirements: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Security-focused strategy"""
        return [
            {"step": "security_assessment", "agent": "remote_security", "timeout": 300},
            {"step": "ssh_hardening", "agent": "remote_security", "timeout": 600},
            {"step": "monitoring_setup", "agent": "remote_monitoring", "timeout": 300},
        ]

    def _ai_strategy(self, requirements: Dict[str, Any]) -> List[Dict[str, Any]]:
        """AI-enhanced development strategy"""
        return [
            {"step": "vscode_setup", "agent": "vscode_remote", "timeout": 300},
            {"step": "github_auth", "agent": "ai_integration", "timeout": 180},
            {"step": "copilot_setup", "agent": "ai_integration", "timeout": 300},
        ]

    def _quick_strategy(self, requirements: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Quick setup strategy"""
        return [
            {"step": "basic_setup", "agent": "vscode_remote", "timeout": 180},
            {"step": "essential_config", "agent": "vscode_remote", "timeout": 120},
        ]


# Convenience functions for direct orchestrator integration
async def orchestrate_remote_development(
    task_description: str, orchestrator: Optional[AiCanOrchestrator] = None
) -> Dict[str, Any]:
    """Main entry point for orchestrating remote development setup"""

    if not orchestrator:
        orchestrator = RemoteDevelopmentOrchestrator()
    elif not isinstance(orchestrator, RemoteDevelopmentOrchestrator):
        # Wrap existing orchestrator
        remote_orchestrator = RemoteDevelopmentOrchestrator()
        remote_orchestrator.llm = orchestrator.llm
        orchestrator = remote_orchestrator

    # Run the orchestrator with the task
    result = await orchestrator.run(
        task_description, workflow_id=f"remote_dev_{datetime.now().timestamp()}"
    )

    return result


# Task templates for common remote development scenarios
REMOTE_DEV_TASK_TEMPLATES = {
    "enterprise_setup": "Set up enterprise VS Code remote development environment with full security, AI integration, and monitoring",
    "quick_setup": "Quick setup VS Code remote development for immediate use",
    "security_hardening": "Harden security for existing VS Code remote development setup",
    "ai_integration": "Set up GitHub Copilot and AI tools for VS Code remote development",
    "monitoring_setup": "Configure monitoring and health checks for VS Code remote environments",
}


async def execute_remote_dev_template(
    template_name: str, orchestrator: Optional[AiCanOrchestrator] = None
) -> Dict[str, Any]:
    """Execute a predefined remote development task template"""

    if template_name not in REMOTE_DEV_TASK_TEMPLATES:
        raise ValueError(
            f"Unknown template: {template_name}. Available: {list(REMOTE_DEV_TASK_TEMPLATES.keys())}"
        )

    task_description = REMOTE_DEV_TASK_TEMPLATES[template_name]
    return await orchestrate_remote_development(task_description, orchestrator)
