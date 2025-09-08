"""
Supervisor Agent Pattern Implementation

Research-backed supervisor agent orchestration pattern based on 2024 enterprise
best practices for multi-agent coordination with LangGraph integration.

References:
- AWS Multi-Agent Orchestration Patterns 2024
- LangGraph Production Deployment Guidelines
- Enterprise Agent Coordination Best Practices

Chain of Command: Supervisor coordinates all agents while maintaining
Claude Code → Tu Agent → User approval flow.
"""

import asyncio
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from langgraph.graph import END, StateGraph

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import (
    AgentRole,
    AiCanAgentState,
    Task,
    TaskPriority,
    TaskStatus,
)


class SupervisorAction(Enum):
    """Actions the supervisor can take"""

    DELEGATE = "delegate"
    ESCALATE = "escalate"
    COORDINATE = "coordinate"
    MONITOR = "monitor"
    APPROVE = "approve"
    RETRY = "retry"
    TERMINATE = "terminate"


@dataclass
class AgentCapability:
    """Agent capability definition"""

    agent_id: str
    role: AgentRole
    specializations: List[str]
    load_capacity: int
    current_load: int
    success_rate: float
    average_response_time: float
    last_active: datetime
    status: str = "active"


@dataclass
class SupervisorDecision:
    """Supervisor decision structure"""

    action: SupervisorAction
    target_agent: Optional[str]
    reasoning: str
    confidence: float
    approval_required: bool
    escalation_level: str
    metadata: Dict[str, Any]


class SupervisorAgent(BaseSpecializedAgent):
    """
    Research-backed supervisor agent implementing enterprise orchestration patterns.

    Based on 2024 research findings:
    - Supervisor pattern for agent coordination
    - Graph-based state management with LangGraph
    - Context engineering for reliable agent communication
    - Production-ready error handling and observability
    """

    def __init__(self, agent_id: str = "supervisor_agent"):
        super().__init__(agent_id)
        self.logger = logging.getLogger(__name__)
        self.agent_registry: Dict[str, AgentCapability] = {}
        self.decision_history: List[SupervisorDecision] = []
        self.coordination_graph: Optional[StateGraph] = None
        self.performance_metrics = {
            "decisions_made": 0,
            "successful_delegations": 0,
            "escalations": 0,
            "avg_decision_time": 0.0,
            "agent_utilization": {},
        }

        # Initialize coordination graph
        self._initialize_coordination_graph()

    def _define_capabilities(self) -> Dict[str, float]:
        """Define supervisor capabilities based on research patterns"""
        return {
            "agent_coordination": 0.98,
            "task_delegation": 0.96,
            "workload_balancing": 0.94,
            "conflict_resolution": 0.92,
            "performance_optimization": 0.91,
            "escalation_management": 0.95,
            "context_engineering": 0.93,
        }

    def _initialize_coordination_graph(self):
        """Initialize LangGraph-based coordination workflow"""
        workflow = StateGraph(AiCanAgentState)

        # Define supervisor workflow nodes
        workflow.add_node("analyze_request", self._analyze_request_node)
        workflow.add_node("select_agent", self._select_agent_node)
        workflow.add_node("delegate_task", self._delegate_task_node)
        workflow.add_node("monitor_execution", self._monitor_execution_node)
        workflow.add_node("coordinate_handoffs", self._coordinate_handoffs_node)
        workflow.add_node("validate_results", self._validate_results_node)
        workflow.add_node("escalate_to_tu", self._escalate_to_tu_node)

        # Define workflow edges based on supervisor pattern
        workflow.set_entry_point("analyze_request")

        workflow.add_edge("analyze_request", "select_agent")
        workflow.add_edge("select_agent", "delegate_task")
        workflow.add_edge("delegate_task", "monitor_execution")

        # Conditional edges for coordination flow
        workflow.add_conditional_edges(
            "monitor_execution",
            self._should_coordinate_handoff,
            {
                "coordinate": "coordinate_handoffs",
                "validate": "validate_results",
                "escalate": "escalate_to_tu",
            },
        )

        workflow.add_edge("coordinate_handoffs", "monitor_execution")
        workflow.add_edge("validate_results", END)
        workflow.add_edge("escalate_to_tu", END)

        self.coordination_graph = workflow.compile()
        self.logger.info("Supervisor coordination graph initialized")

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute supervision using LangGraph orchestration"""
        start_time = datetime.now()

        try:
            # Run the coordination graph
            final_state = await self.coordination_graph.ainvoke(state)

            # Calculate performance metrics
            execution_time = (datetime.now() - start_time).total_seconds()
            self._update_performance_metrics(execution_time)

            return {
                "success": True,
                "final_state": final_state,
                "supervisor_metrics": self.performance_metrics,
                "decision_history": self.decision_history[-5:],  # Last 5 decisions
                "coordination_summary": self._generate_coordination_summary(),
            }

        except Exception as e:
            self.logger.error(f"Supervisor execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "recovery_action": "escalate_to_tu_agent",
            }

    async def _analyze_request_node(self, state: AiCanAgentState) -> AiCanAgentState:
        """Analyze incoming request and determine coordination strategy"""
        current_task = state["tasks"][-1] if state["tasks"] else None

        if not current_task:
            self.logger.warning("No task found for analysis")
            return state

        # Analyze task complexity and requirements
        analysis = self._analyze_task_complexity(current_task)

        # Update state with analysis
        state["domain_context"]["task_analysis"] = analysis
        state["coordination_plan"] = self._generate_coordination_plan(analysis)

        self.logger.info(f"Task analyzed: {analysis['complexity_level']}")
        return state

    async def _select_agent_node(self, state: AiCanAgentState) -> AiCanAgentState:
        """Select optimal agent based on capabilities and current load"""
        task_analysis = state["domain_context"].get("task_analysis", {})
        required_skills = task_analysis.get("required_skills", [])

        # Agent selection using research-backed load balancing
        selected_agent = self._select_optimal_agent(required_skills)

        if selected_agent:
            state["next_agent"] = selected_agent["agent_id"]
            state["coordination_plan"].append(
                {
                    "action": "agent_selected",
                    "agent": selected_agent["agent_id"],
                    "reasoning": f"Best match for skills: {required_skills}",
                    "timestamp": datetime.now().isoformat(),
                }
            )
        else:
            state["requires_human_approval"] = True
            state["coordination_plan"].append(
                {
                    "action": "escalation_required",
                    "reason": "No suitable agent available",
                    "timestamp": datetime.now().isoformat(),
                }
            )

        return state

    async def _delegate_task_node(self, state: AiCanAgentState) -> AiCanAgentState:
        """Delegate task to selected agent with context engineering"""
        target_agent = state.get("next_agent")

        if not target_agent:
            return state

        # Create delegation with context engineering
        delegation = self._create_delegation_context(state, target_agent)

        # Record delegation decision
        decision = SupervisorDecision(
            action=SupervisorAction.DELEGATE,
            target_agent=target_agent,
            reasoning=delegation["reasoning"],
            confidence=delegation["confidence"],
            approval_required=False,
            escalation_level="none",
            metadata={"delegation_id": delegation["delegation_id"]},
        )

        self.decision_history.append(decision)

        # Update agent load
        if target_agent in self.agent_registry:
            self.agent_registry[target_agent].current_load += 1

        state["last_handoff"] = target_agent
        state["coordination_plan"].append(
            {
                "action": "task_delegated",
                "agent": target_agent,
                "delegation_id": delegation["delegation_id"],
                "timestamp": datetime.now().isoformat(),
            }
        )

        self.logger.info(f"Task delegated to {target_agent}")
        return state

    async def _monitor_execution_node(self, state: AiCanAgentState) -> AiCanAgentState:
        """Monitor agent execution with real-time feedback"""
        current_agent = state.get("last_handoff")

        if not current_agent:
            return state

        # Simulate monitoring (in production, this would be real monitoring)
        execution_status = await self._monitor_agent_execution(current_agent, state)

        state["metrics"]["monitoring_checks"] = (
            state["metrics"].get("monitoring_checks", 0) + 1
        )
        state["coordination_plan"].append(
            {
                "action": "execution_monitored",
                "agent": current_agent,
                "status": execution_status["status"],
                "progress": execution_status["progress"],
                "timestamp": datetime.now().isoformat(),
            }
        )

        # Update agent performance tracking
        if current_agent in self.agent_registry:
            self.agent_registry[current_agent].last_active = datetime.now()

        return state

    async def _coordinate_handoffs_node(
        self, state: AiCanAgentState
    ) -> AiCanAgentState:
        """Coordinate handoffs between agents"""
        coordination_plan = state.get("coordination_plan", [])

        # Determine if handoff is needed based on workflow
        handoff_needed = self._evaluate_handoff_necessity(state)

        if handoff_needed:
            next_agent = self._determine_next_agent(state)

            if next_agent:
                # Create handoff with context preservation
                handoff_context = self._create_handoff_context(state, next_agent)

                state["next_agent"] = next_agent
                state["coordination_plan"].append(
                    {
                        "action": "handoff_coordinated",
                        "from_agent": state.get("last_handoff"),
                        "to_agent": next_agent,
                        "context": handoff_context,
                        "timestamp": datetime.now().isoformat(),
                    }
                )

                self.logger.info(f"Handoff coordinated to {next_agent}")

        return state

    async def _validate_results_node(self, state: AiCanAgentState) -> AiCanAgentState:
        """Validate results and determine completion"""
        # Comprehensive result validation
        validation_results = self._validate_workflow_results(state)

        state["validation_results"] = validation_results
        state["overall_confidence"] = validation_results.get("confidence", 0.0)

        if validation_results["is_complete"]:
            state["should_continue"] = False
            state["current_phase"] = "completed"
        else:
            state["requires_human_approval"] = validation_results.get(
                "needs_approval", False
            )

        self.logger.info(f"Results validated: {validation_results['status']}")
        return state

    async def _escalate_to_tu_node(self, state: AiCanAgentState) -> AiCanAgentState:
        """Escalate to Tu Agent following chain of command"""
        escalation_context = self._create_escalation_context(state)

        # Record escalation decision
        decision = SupervisorDecision(
            action=SupervisorAction.ESCALATE,
            target_agent="TuNotionAgent",
            reasoning=escalation_context["reason"],
            confidence=0.95,
            approval_required=True,
            escalation_level="tu_agent",
            metadata=escalation_context,
        )

        self.decision_history.append(decision)
        self.performance_metrics["escalations"] += 1

        state["requires_human_approval"] = True
        state["coordination_plan"].append(
            {
                "action": "escalated_to_tu",
                "reason": escalation_context["reason"],
                "priority": escalation_context["priority"],
                "timestamp": datetime.now().isoformat(),
            }
        )

        self.logger.warning(f"Escalated to Tu Agent: {escalation_context['reason']}")
        return state

    def _should_coordinate_handoff(self, state: AiCanAgentState) -> str:
        """Determine next coordination action"""
        current_phase = state.get("current_phase", "")
        error_count = state.get("error_count", 0)

        # Escalation conditions
        if error_count > 3:
            return "escalate"

        # Check if handoff is needed
        if self._evaluate_handoff_necessity(state):
            return "coordinate"

        # Default to validation
        return "validate"

    def _analyze_task_complexity(self, task: Task) -> Dict[str, Any]:
        """Analyze task complexity using research-backed patterns"""
        description = task.get("description", "")

        # Complexity indicators
        complexity_indicators = {
            "multi_step": len(description.split(".")) > 3,
            "requires_integration": any(
                kw in description.lower()
                for kw in ["api", "integration", "sync", "connect"]
            ),
            "data_processing": any(
                kw in description.lower()
                for kw in ["data", "process", "analyze", "transform"]
            ),
            "user_interaction": any(
                kw in description.lower()
                for kw in ["user", "interface", "dashboard", "display"]
            ),
        }

        # Determine complexity level
        complexity_score = sum(complexity_indicators.values())
        if complexity_score >= 3:
            complexity_level = "high"
        elif complexity_score >= 2:
            complexity_level = "medium"
        else:
            complexity_level = "low"

        # Required skills extraction
        required_skills = []
        if complexity_indicators["requires_integration"]:
            required_skills.append("integration")
        if complexity_indicators["data_processing"]:
            required_skills.append("data_analysis")
        if complexity_indicators["user_interaction"]:
            required_skills.append("ui_development")

        return {
            "complexity_level": complexity_level,
            "complexity_score": complexity_score,
            "indicators": complexity_indicators,
            "required_skills": required_skills,
            "estimated_agents_needed": min(complexity_score + 1, 4),
        }

    def _select_optimal_agent(
        self, required_skills: List[str]
    ) -> Optional[Dict[str, Any]]:
        """Select optimal agent using load balancing and capability matching"""
        if not self.agent_registry:
            return None

        # Score agents based on capability and load
        agent_scores = []

        for agent_id, capability in self.agent_registry.items():
            if capability.status != "active":
                continue

            # Calculate capability score
            skill_match = len(set(required_skills) & set(capability.specializations))
            capability_score = skill_match / max(len(required_skills), 1)

            # Calculate load score (lower load is better)
            load_score = 1.0 - (capability.current_load / capability.load_capacity)

            # Calculate performance score
            performance_score = capability.success_rate

            # Combined score with weights based on research
            total_score = (
                capability_score * 0.4 + load_score * 0.3 + performance_score * 0.3
            )

            agent_scores.append(
                {
                    "agent_id": agent_id,
                    "capability": capability,
                    "score": total_score,
                    "reasoning": f"Skill match: {capability_score:.2f}, Load: {load_score:.2f}, Performance: {performance_score:.2f}",
                }
            )

        # Return best agent
        if agent_scores:
            return max(agent_scores, key=lambda x: x["score"])

        return None

    def _generate_coordination_plan(
        self, analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate coordination plan based on task analysis"""
        plan = [
            {
                "action": "task_analyzed",
                "complexity": analysis["complexity_level"],
                "estimated_agents": analysis["estimated_agents_needed"],
                "timestamp": datetime.now().isoformat(),
            }
        ]

        # Add coordination steps based on complexity
        if analysis["complexity_level"] == "high":
            plan.append(
                {
                    "action": "multi_agent_coordination_required",
                    "parallel_execution": True,
                    "monitoring_level": "intensive",
                }
            )

        return plan

    def _create_delegation_context(
        self, state: AiCanAgentState, target_agent: str
    ) -> Dict[str, Any]:
        """Create delegation context with context engineering"""
        return {
            "delegation_id": f"del_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "target_agent": target_agent,
            "task_context": state["domain_context"],
            "previous_results": state.get("artifacts", {}),
            "coordination_history": state.get("coordination_plan", []),
            "reasoning": f"Agent {target_agent} selected for optimal capability match",
            "confidence": 0.85,
            "expected_completion": "15 minutes",
        }

    async def _monitor_agent_execution(
        self, agent_id: str, state: AiCanAgentState
    ) -> Dict[str, Any]:
        """Monitor agent execution with real-time feedback"""
        # Simulate monitoring (replace with actual monitoring in production)
        await asyncio.sleep(0.1)

        return {
            "status": "running",
            "progress": 0.75,
            "health": "healthy",
            "resource_usage": {"cpu": 45, "memory": 60, "network": 25},
            "last_activity": datetime.now().isoformat(),
        }

    def _evaluate_handoff_necessity(self, state: AiCanAgentState) -> bool:
        """Evaluate if handoff to another agent is necessary"""
        coordination_plan = state.get("coordination_plan", [])
        current_phase = state.get("current_phase", "")

        # Check if current task requires multiple agents
        task_analysis = state["domain_context"].get("task_analysis", {})
        estimated_agents = task_analysis.get("estimated_agents_needed", 1)

        agents_used = len(
            set(step.get("agent") for step in coordination_plan if step.get("agent"))
        )

        return agents_used < estimated_agents

    def _determine_next_agent(self, state: AiCanAgentState) -> Optional[str]:
        """Determine next agent in workflow"""
        # Simple logic - in production, this would be more sophisticated
        current_agent = state.get("last_handoff")

        # Agent progression based on workflow type
        workflow_agents = [
            "CodeGenerationAgent",
            "TestGenerationAgent",
            "DocumentationAgent",
            "DeploymentOrchestrationAgent",
        ]

        if current_agent in workflow_agents:
            current_index = workflow_agents.index(current_agent)
            if current_index < len(workflow_agents) - 1:
                return workflow_agents[current_index + 1]

        return None

    def _create_handoff_context(
        self, state: AiCanAgentState, next_agent: str
    ) -> Dict[str, Any]:
        """Create handoff context preserving agent communication"""
        return {
            "from_agent": state.get("last_handoff"),
            "to_agent": next_agent,
            "shared_context": state["domain_context"],
            "artifacts": state.get("artifacts", {}),
            "progress_summary": "Previous agent completed initial phase",
            "next_steps": f"Agent {next_agent} to continue workflow",
        }

    def _validate_workflow_results(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Validate workflow results for completion"""
        artifacts = state.get("artifacts", {})
        tasks = state.get("tasks", [])
        error_count = state.get("error_count", 0)

        # Validation criteria
        has_artifacts = len(artifacts) > 0
        tasks_completed = all(
            task.get("status") == TaskStatus.COMPLETED for task in tasks
        )
        low_error_rate = error_count < 3

        is_complete = has_artifacts and tasks_completed and low_error_rate
        confidence = 0.9 if is_complete else 0.6

        return {
            "is_complete": is_complete,
            "confidence": confidence,
            "status": "completed" if is_complete else "in_progress",
            "validation_checks": {
                "has_artifacts": has_artifacts,
                "tasks_completed": tasks_completed,
                "low_error_rate": low_error_rate,
            },
            "needs_approval": not is_complete and error_count > 1,
        }

    def _create_escalation_context(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Create escalation context for Tu Agent"""
        error_count = state.get("error_count", 0)
        coordination_plan = state.get("coordination_plan", [])

        return {
            "escalation_id": f"esc_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "reason": "Workflow complexity exceeds supervisor capabilities",
            "priority": "high" if error_count > 2 else "medium",
            "context": {
                "error_count": error_count,
                "coordination_attempts": len(coordination_plan),
                "current_state": state.get("current_phase", "unknown"),
            },
            "recommended_action": "Tu Agent review and guidance required",
        }

    def _update_performance_metrics(self, execution_time: float):
        """Update supervisor performance metrics"""
        self.performance_metrics["decisions_made"] += 1

        # Update average decision time
        current_avg = self.performance_metrics["avg_decision_time"]
        decision_count = self.performance_metrics["decisions_made"]

        self.performance_metrics["avg_decision_time"] = (
            current_avg * (decision_count - 1) + execution_time
        ) / decision_count

    def _generate_coordination_summary(self) -> Dict[str, Any]:
        """Generate coordination summary for reporting"""
        return {
            "total_decisions": len(self.decision_history),
            "agent_registry_size": len(self.agent_registry),
            "active_agents": len(
                [a for a in self.agent_registry.values() if a.status == "active"]
            ),
            "avg_decision_time": self.performance_metrics["avg_decision_time"],
            "escalation_rate": self.performance_metrics["escalations"]
            / max(self.performance_metrics["decisions_made"], 1),
            "last_decision": (
                self.decision_history[-1].action.value
                if self.decision_history
                else None
            ),
        }

    def register_agent(self, agent_capability: AgentCapability):
        """Register an agent with the supervisor"""
        self.agent_registry[agent_capability.agent_id] = agent_capability
        self.logger.info(f"Agent registered: {agent_capability.agent_id}")

    def unregister_agent(self, agent_id: str):
        """Unregister an agent"""
        if agent_id in self.agent_registry:
            del self.agent_registry[agent_id]
            self.logger.info(f"Agent unregistered: {agent_id}")

    def get_agent_status(self) -> Dict[str, Any]:
        """Get current agent status for monitoring"""
        return {
            "supervisor_id": self.agent_id,
            "registered_agents": len(self.agent_registry),
            "active_agents": len(
                [a for a in self.agent_registry.values() if a.status == "active"]
            ),
            "recent_decisions": len(
                [
                    d
                    for d in self.decision_history
                    if (
                        datetime.now()
                        - datetime.fromisoformat(
                            d.metadata.get("timestamp", "2024-01-01T00:00:00")
                        )
                    ).total_seconds()
                    < 3600
                ]
            ),
            "performance_metrics": self.performance_metrics,
            "health": "healthy",
        }


# Factory function for creating supervisor with default agents
def create_production_supervisor() -> SupervisorAgent:
    """Create production supervisor with registered agents"""
    supervisor = SupervisorAgent("production_supervisor")

    # Register default agents based on AiCan architecture
    default_agents = [
        AgentCapability(
            agent_id="TuNotionAgent",
            role=AgentRole.ORCHESTRATOR,
            specializations=["coordination", "approval", "escalation"],
            load_capacity=5,
            current_load=0,
            success_rate=0.98,
            average_response_time=2.5,
            last_active=datetime.now(),
        ),
        AgentCapability(
            agent_id="WorkflowConfigurationAgent",
            role=AgentRole.ORCHESTRATOR,
            specializations=["workflow_design", "automation", "configuration"],
            load_capacity=3,
            current_load=0,
            success_rate=0.92,
            average_response_time=15.0,
            last_active=datetime.now(),
        ),
        AgentCapability(
            agent_id="CodeGenerationAgent",
            role=AgentRole.CODE,
            specializations=["code_generation", "refactoring", "analysis"],
            load_capacity=4,
            current_load=0,
            success_rate=0.89,
            average_response_time=8.0,
            last_active=datetime.now(),
        ),
        AgentCapability(
            agent_id="MonitoringAgent",
            role=AgentRole.MONITORING,
            specializations=["health_checks", "metrics", "alerting"],
            load_capacity=6,
            current_load=0,
            success_rate=0.95,
            average_response_time=3.0,
            last_active=datetime.now(),
        ),
    ]

    for agent in default_agents:
        supervisor.register_agent(agent)

    return supervisor
