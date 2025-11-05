#!/usr/bin/env python3
"""
Master Orchestrator Tu Agent - Optimized for CEO Tasks

Enhanced Agent Tu designed as the master orchestrator with access to all system
information and tools, specifically optimized for CEO-level strategic tasks.

Key Features:
- Centralized orchestration of all agents and systems
- CEO-level task classification and delegation
- Strategic decision-making capabilities
- Comprehensive system access and control
- Executive reporting and dashboard capabilities
"""

import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from aican.agents.jules_integration import JulesClient


class CEOTaskType(Enum):
    """CEO-level task types"""

    STRATEGIC_PLANNING = "strategic_planning"
    RESOURCE_ALLOCATION = "resource_allocation"
    PERFORMANCE_REVIEW = "performance_review"
    SYSTEM_OVERSIGHT = "system_oversight"
    CRISIS_MANAGEMENT = "crisis_management"
    DECISION_APPROVAL = "decision_approval"
    STAKEHOLDER_COMMUNICATION = "stakeholder_communication"
    INNOVATION_INITIATIVES = "innovation_initiatives"
    OPERATIONAL_EXCELLENCE = "operational_excellence"
    RISK_MANAGEMENT = "risk_management"


class TaskPriority(Enum):
    """Task priority levels"""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class DecisionType(Enum):
    """Decision types Tu can make"""

    EXECUTE = "execute"
    DELEGATE = "delegate"
    ESCALATE = "escalate"
    DEFER = "defer"
    REJECT = "reject"
    APPROVE = "approve"
    INVESTIGATE = "investigate"


@dataclass
class CEOTask:
    """CEO-level task structure"""

    task_id: str
    task_type: CEOTaskType
    title: str
    description: str
    priority: TaskPriority
    requester: str
    context: Dict[str, Any]
    deadline: Optional[datetime]
    stakeholders: List[str]
    resource_requirements: Dict[str, Any]
    success_criteria: List[str]
    created_at: datetime
    status: str = "pending"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TuDecision:
    """Tu's decision structure"""

    decision_id: str
    task_id: str
    decision_type: DecisionType
    reasoning: str
    confidence: float
    assigned_agents: List[str]
    execution_plan: Dict[str, Any]
    monitoring_criteria: List[str]
    escalation_triggers: List[str]
    estimated_completion: datetime
    created_at: datetime


class MasterOrchestratorTu:
    """
    Master Orchestrator Tu Agent - CEO-level task handler

    This agent serves as the central orchestrator for all system operations,
    with specialized capabilities for handling CEO-level strategic tasks.
    """

    def __init__(self, agent_id: str = "master_tu_orchestrator"):
        self.agent_id = agent_id
        self.logger = logging.getLogger(__name__)

        # Core state
        self.is_active = True
        self.startup_time = datetime.now()

        # Task management
        self.pending_tasks: Dict[str, CEOTask] = {}
        self.completed_tasks: Dict[str, CEOTask] = {}
        self.active_decisions: Dict[str, TuDecision] = {}
        self.decision_history: List[TuDecision] = []

        # System resources
        self.available_agents = self._initialize_agent_registry()
        self.system_tools = self._initialize_system_tools()
        self.information_sources = self._initialize_information_sources()

        # Jules integration for CEO-level strategic reasoning
        self.jules_client = JulesClient(
            source_repo="sources/github/teano-uTTu-9788/AiCan_2.0",
            starting_branch="main"
        )
        self.jules_enabled = True  # Can be disabled if API key not set

        # Performance metrics
        self.performance_metrics = {
            "tasks_processed": 0,
            "decisions_made": 0,
            "success_rate": 0.0,
            "average_completion_time": 0.0,
            "agent_utilization": {},
            "resource_efficiency": 0.0,
            "stakeholder_satisfaction": 0.0,
        }

        # CEO-specific capabilities
        self.ceo_capabilities = {
            "strategic_analysis": 0.95,
            "resource_optimization": 0.92,
            "stakeholder_management": 0.90,
            "crisis_resolution": 0.88,
            "innovation_leadership": 0.85,
            "operational_oversight": 0.93,
            "decision_quality": 0.94,
            "execution_effectiveness": 0.91,
        }

        self.logger.info(f"Master Orchestrator Tu initialized: {self.agent_id}")

    async def handle_ceo_task(self, task: CEOTask) -> TuDecision:
        """
        Handle a CEO-level task with comprehensive analysis and decision-making
        """
        self.logger.info(f"Processing CEO task: {task.title} (Type: {task.task_type.value})")

        # Store the task
        self.pending_tasks[task.task_id] = task

        # Analyze the task
        analysis = await self._analyze_ceo_task(task)

        # Make strategic decision
        decision = await self._make_strategic_decision(task, analysis)

        # Execute or delegate based on decision
        if decision.decision_type == DecisionType.EXECUTE:
            await self._execute_ceo_task(task, decision)
        elif decision.decision_type == DecisionType.DELEGATE:
            await self._delegate_task(task, decision)
        elif decision.decision_type == DecisionType.ESCALATE:
            await self._escalate_task(task, decision)

        # Store decision
        self.active_decisions[decision.decision_id] = decision
        self.decision_history.append(decision)

        # Update metrics
        self.performance_metrics["tasks_processed"] += 1
        self.performance_metrics["decisions_made"] += 1

        return decision

    async def _analyze_ceo_task(self, task: CEOTask) -> Dict[str, Any]:
        """
        Comprehensive analysis of CEO task including strategic implications
        """
        analysis = {
            "complexity_score": self._calculate_complexity(task),
            "strategic_impact": self._assess_strategic_impact(task),
            "resource_assessment": self._assess_resources(task),
            "stakeholder_analysis": self._analyze_stakeholders(task),
            "risk_evaluation": self._evaluate_risks(task),
            "timeline_analysis": self._analyze_timeline(task),
            "success_probability": 0.0,
            "recommended_approach": "",
        }

        # Calculate success probability based on multiple factors
        factors = [
            analysis["complexity_score"],
            analysis["strategic_impact"]["alignment_score"],
            analysis["resource_assessment"]["availability_score"],
            analysis["risk_evaluation"]["mitigation_score"],
        ]
        analysis["success_probability"] = sum(factors) / len(factors)

        # Determine recommended approach
        if analysis["success_probability"] > 0.8:
            analysis["recommended_approach"] = "execute_immediately"
        elif analysis["success_probability"] > 0.6:
            analysis["recommended_approach"] = "execute_with_monitoring"
        elif analysis["success_probability"] > 0.4:
            analysis["recommended_approach"] = "delegate_with_oversight"
        else:
            analysis["recommended_approach"] = "requires_planning"

        return analysis

    async def _make_strategic_decision(self, task: CEOTask, analysis: Dict[str, Any]) -> TuDecision:
        """
        Make strategic decision based on comprehensive analysis
        """
        decision_id = f"decision_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Determine decision type based on analysis
        decision_type = self._determine_decision_type(task, analysis)

        # Generate execution plan
        execution_plan = await self._generate_execution_plan(task, analysis, decision_type)

        # Select appropriate agents for execution
        assigned_agents = self._select_optimal_agents(task, analysis)

        # Create decision
        decision = TuDecision(
            decision_id=decision_id,
            task_id=task.task_id,
            decision_type=decision_type,
            reasoning=self._generate_decision_reasoning(task, analysis, decision_type),
            confidence=analysis["success_probability"],
            assigned_agents=assigned_agents,
            execution_plan=execution_plan,
            monitoring_criteria=self._define_monitoring_criteria(task),
            escalation_triggers=self._define_escalation_triggers(task),
            estimated_completion=self._estimate_completion_time(task, analysis),
            created_at=datetime.now(),
        )

        return decision

    def _calculate_complexity(self, task: CEOTask) -> float:
        """Calculate task complexity score (0.0 to 1.0)"""
        complexity_factors = {
            "stakeholder_count": min(len(task.stakeholders) / 10, 1.0),
            "resource_diversity": min(len(task.resource_requirements) / 5, 1.0),
            "timeline_pressure": (
                1.0 if task.deadline and (task.deadline - datetime.now()).days < 7 else 0.5
            ),
            "success_criteria_count": min(len(task.success_criteria) / 8, 1.0),
            "strategic_scope": (
                0.8
                if task.task_type in [CEOTaskType.STRATEGIC_PLANNING, CEOTaskType.CRISIS_MANAGEMENT]
                else 0.4
            ),
        }

        return sum(complexity_factors.values()) / len(complexity_factors)

    def _assess_strategic_impact(self, task: CEOTask) -> Dict[str, Any]:
        """Assess strategic impact of the task"""
        impact_mapping = {
            CEOTaskType.STRATEGIC_PLANNING: {"scope": "high", "alignment_score": 0.95},
            CEOTaskType.RESOURCE_ALLOCATION: {"scope": "medium", "alignment_score": 0.85},
            CEOTaskType.CRISIS_MANAGEMENT: {"scope": "high", "alignment_score": 0.90},
            CEOTaskType.PERFORMANCE_REVIEW: {"scope": "medium", "alignment_score": 0.80},
            CEOTaskType.INNOVATION_INITIATIVES: {"scope": "high", "alignment_score": 0.88},
        }

        return impact_mapping.get(task.task_type, {"scope": "low", "alignment_score": 0.70})

    def _assess_resources(self, task: CEOTask) -> Dict[str, Any]:
        """Assess resource availability and requirements"""
        required_agents = task.resource_requirements.get("agents", [])
        available_count = len([a for a in required_agents if a in self.available_agents])

        return {
            "availability_score": available_count / max(len(required_agents), 1),
            "resource_utilization": self._calculate_current_utilization(),
            "additional_resources_needed": max(0, len(required_agents) - available_count),
        }

    def _analyze_stakeholders(self, task: CEOTask) -> Dict[str, Any]:
        """Analyze stakeholders and their interests"""
        return {
            "stakeholder_count": len(task.stakeholders),
            "complexity_level": (
                "high"
                if len(task.stakeholders) > 5
                else "medium" if len(task.stakeholders) > 2 else "low"
            ),
            "communication_strategy": "multi_channel" if len(task.stakeholders) > 3 else "direct",
            "approval_required": any(
                "executive" in s.lower() or "board" in s.lower() for s in task.stakeholders
            ),
        }

    def _evaluate_risks(self, task: CEOTask) -> Dict[str, Any]:
        """Evaluate risks and mitigation strategies"""
        risk_factors = []

        # Timeline risk
        if task.deadline and (task.deadline - datetime.now()).days < 3:
            risk_factors.append("tight_timeline")

        # Resource risk
        if self._calculate_current_utilization() > 0.8:
            risk_factors.append("resource_constraint")

        # Complexity risk
        if len(task.stakeholders) > 5:
            risk_factors.append("stakeholder_complexity")

        mitigation_score = max(0.3, 1.0 - (len(risk_factors) * 0.2))

        return {
            "identified_risks": risk_factors,
            "risk_level": (
                "high" if len(risk_factors) > 2 else "medium" if len(risk_factors) > 0 else "low"
            ),
            "mitigation_score": mitigation_score,
            "mitigation_strategies": self._generate_mitigation_strategies(risk_factors),
        }

    def _analyze_timeline(self, task: CEOTask) -> Dict[str, Any]:
        """Analyze timeline and scheduling considerations"""
        if not task.deadline:
            return {"urgency": "low", "scheduling_flexibility": "high", "buffer_time": "adequate"}

        days_remaining = (task.deadline - datetime.now()).days

        if days_remaining < 1:
            urgency = "critical"
            flexibility = "none"
            buffer = "none"
        elif days_remaining < 3:
            urgency = "high"
            flexibility = "low"
            buffer = "minimal"
        elif days_remaining < 7:
            urgency = "medium"
            flexibility = "medium"
            buffer = "limited"
        else:
            urgency = "low"
            flexibility = "high"
            buffer = "adequate"

        return {
            "urgency": urgency,
            "scheduling_flexibility": flexibility,
            "buffer_time": buffer,
            "days_remaining": days_remaining,
        }

    def _determine_decision_type(self, task: CEOTask, analysis: Dict[str, Any]) -> DecisionType:
        """Determine the appropriate decision type based on analysis"""
        success_prob = analysis["success_probability"]
        complexity = analysis["complexity_score"]
        urgency = analysis["timeline_analysis"]["urgency"]

        # High confidence and CEO-level task -> Execute
        if success_prob > 0.8 and task.task_type in [
            CEOTaskType.STRATEGIC_PLANNING,
            CEOTaskType.CRISIS_MANAGEMENT,
        ]:
            return DecisionType.EXECUTE

        # Medium confidence and suitable for delegation -> Delegate
        elif success_prob > 0.6 and complexity < 0.7:
            return DecisionType.DELEGATE

        # Critical urgency -> Execute regardless
        elif urgency == "critical":
            return DecisionType.EXECUTE

        # Low confidence -> Investigate first
        elif success_prob < 0.5:
            return DecisionType.INVESTIGATE

        # Default to approval for review
        else:
            return DecisionType.APPROVE

    async def _generate_execution_plan(
        self, task: CEOTask, analysis: Dict[str, Any], decision_type: DecisionType
    ) -> Dict[str, Any]:
        """Generate detailed execution plan"""
        return {
            "approach": analysis["recommended_approach"],
            "phases": self._define_execution_phases(task, decision_type),
            "resource_allocation": self._plan_resource_allocation(task),
            "timeline": self._create_timeline(task, analysis),
            "communication_plan": self._create_communication_plan(task),
            "quality_gates": self._define_quality_gates(task),
            "contingency_plans": self._create_contingency_plans(task, analysis),
        }

    def _select_optimal_agents(self, task: CEOTask, analysis: Dict[str, Any]) -> List[str]:
        """Select optimal agents for task execution"""
        required_capabilities = self._identify_required_capabilities(task)

        # For now, return basic agent selection logic
        # In production, this would involve sophisticated matching
        selected_agents = []

        for capability in required_capabilities:
            for agent_id, agent_info in self.available_agents.items():
                if capability in agent_info.get("capabilities", []):
                    if agent_id not in selected_agents:
                        selected_agents.append(agent_id)
                        break

        return selected_agents[:5]  # Limit to 5 agents max

    def _initialize_agent_registry(self) -> Dict[str, Dict[str, Any]]:
        """Initialize registry of available agents"""
        return {
            "WorkflowConfigurationAgent": {
                "capabilities": ["workflow_design", "automation", "configuration"],
                "status": "active",
                "load": 0.3,
            },
            "CodeGenerationAgent": {
                "capabilities": ["code_generation", "refactoring", "analysis"],
                "status": "active",
                "load": 0.5,
            },
            "MonitoringAgent": {
                "capabilities": ["health_checks", "metrics", "alerting"],
                "status": "active",
                "load": 0.2,
            },
            "DataAnalysisAgent": {
                "capabilities": ["data_processing", "analytics", "reporting"],
                "status": "active",
                "load": 0.4,
            },
            "CommunicationAgent": {
                "capabilities": ["stakeholder_communication", "reporting", "notifications"],
                "status": "active",
                "load": 0.1,
            },
        }

    def _initialize_system_tools(self) -> Dict[str, Dict[str, Any]]:
        """Initialize available system tools"""
        return {
            "notion_api": {
                "status": "available",
                "capabilities": ["documentation", "project_management"],
            },
            "github_integration": {
                "status": "available",
                "capabilities": ["code_management", "collaboration"],
            },
            "monitoring_dashboard": {
                "status": "available",
                "capabilities": ["metrics", "alerting"],
            },
            "communication_tools": {
                "status": "available",
                "capabilities": ["email", "slack", "teams"],
            },
            "analytics_platform": {
                "status": "available",
                "capabilities": ["data_analysis", "reporting"],
            },
        }

    def _initialize_information_sources(self) -> Dict[str, Dict[str, Any]]:
        """Initialize available information sources"""
        return {
            "system_metrics": {"source": "monitoring", "freshness": "real_time"},
            "project_status": {"source": "notion", "freshness": "daily"},
            "code_quality": {"source": "github", "freshness": "continuous"},
            "user_feedback": {"source": "support_system", "freshness": "weekly"},
            "performance_data": {"source": "analytics", "freshness": "hourly"},
        }

    # Helper methods for various calculations and operations
    def _calculate_current_utilization(self) -> float:
        """Calculate current system utilization"""
        total_load = sum(agent["load"] for agent in self.available_agents.values())
        return total_load / len(self.available_agents)

    def _generate_decision_reasoning(
        self, task: CEOTask, analysis: Dict[str, Any], decision_type: DecisionType
    ) -> str:
        """Generate reasoning for the decision"""
        return f"""
        Decision Reasoning for {task.title}:
        - Task Type: {task.task_type.value}
        - Success Probability: {analysis['success_probability']:.2f}
        - Complexity Score: {analysis['complexity_score']:.2f}
        - Strategic Impact: {analysis['strategic_impact']['scope']}
        - Decision: {decision_type.value}
        
        This decision optimizes for strategic value while managing risk and resource constraints.
        """

    def _define_monitoring_criteria(self, task: CEOTask) -> List[str]:
        """Define monitoring criteria for task execution"""
        return [
            "Progress against timeline",
            "Resource utilization efficiency",
            "Stakeholder satisfaction metrics",
            "Quality gate compliance",
            "Risk indicator levels",
        ]

    def _define_escalation_triggers(self, task: CEOTask) -> List[str]:
        """Define escalation triggers"""
        return [
            "Timeline delay > 20%",
            "Budget overrun > 15%",
            "Quality gate failure",
            "Stakeholder escalation",
            "Critical risk materialization",
        ]

    def _estimate_completion_time(self, task: CEOTask, analysis: Dict[str, Any]) -> datetime:
        """Estimate task completion time"""
        base_hours = {
            CEOTaskType.STRATEGIC_PLANNING: 24,
            CEOTaskType.RESOURCE_ALLOCATION: 8,
            CEOTaskType.PERFORMANCE_REVIEW: 16,
            CEOTaskType.CRISIS_MANAGEMENT: 4,
            CEOTaskType.INNOVATION_INITIATIVES: 48,
        }

        hours = base_hours.get(task.task_type, 12)
        complexity_multiplier = 1 + analysis["complexity_score"]

        total_hours = hours * complexity_multiplier
        return datetime.now() + timedelta(hours=total_hours)

    # Additional helper methods for execution planning
    def _define_execution_phases(
        self, task: CEOTask, decision_type: DecisionType
    ) -> List[Dict[str, Any]]:
        """Define execution phases"""
        if decision_type == DecisionType.EXECUTE:
            return [
                {"phase": "analysis", "duration": "2 hours"},
                {"phase": "planning", "duration": "4 hours"},
                {"phase": "execution", "duration": "12 hours"},
                {"phase": "review", "duration": "2 hours"},
            ]
        elif decision_type == DecisionType.DELEGATE:
            return [
                {"phase": "delegation", "duration": "1 hour"},
                {"phase": "monitoring", "duration": "ongoing"},
                {"phase": "review", "duration": "2 hours"},
            ]
        else:
            return [{"phase": "investigation", "duration": "4 hours"}]

    def _plan_resource_allocation(self, task: CEOTask) -> Dict[str, Any]:
        """Plan resource allocation"""
        return {
            "agents_required": len(task.resource_requirements.get("agents", [])),
            "tools_needed": task.resource_requirements.get("tools", []),
            "budget_estimate": task.resource_requirements.get("budget", 0),
            "timeline_buffer": "20%",
        }

    def _create_timeline(self, task: CEOTask, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create detailed timeline"""
        return {
            "start_date": datetime.now().isoformat(),
            "estimated_completion": self._estimate_completion_time(task, analysis).isoformat(),
            "milestone_dates": [],
            "buffer_time": "20%",
        }

    def _create_communication_plan(self, task: CEOTask) -> Dict[str, Any]:
        """Create communication plan"""
        return {
            "stakeholder_updates": "daily" if task.priority == TaskPriority.CRITICAL else "weekly",
            "progress_reports": "milestone_based",
            "escalation_protocol": "immediate_for_critical_issues",
            "channels": ["email", "dashboard", "meetings"],
        }

    def _define_quality_gates(self, task: CEOTask) -> List[Dict[str, Any]]:
        """Define quality gates"""
        return [
            {"gate": "requirements_review", "criteria": "stakeholder_approval"},
            {"gate": "progress_checkpoint", "criteria": "50%_completion"},
            {"gate": "final_review", "criteria": "success_criteria_met"},
        ]

    def _create_contingency_plans(self, task: CEOTask, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create contingency plans"""
        return {
            "timeline_delays": "add_additional_resources",
            "resource_constraints": "prioritize_critical_components",
            "stakeholder_issues": "escalate_to_executive_level",
            "quality_issues": "implement_additional_review_cycles",
        }

    def _identify_required_capabilities(self, task: CEOTask) -> List[str]:
        """Identify required capabilities for task"""
        capability_mapping = {
            CEOTaskType.STRATEGIC_PLANNING: ["strategic_analysis", "planning", "communication"],
            CEOTaskType.RESOURCE_ALLOCATION: ["resource_management", "optimization", "analysis"],
            CEOTaskType.PERFORMANCE_REVIEW: ["data_analysis", "reporting", "assessment"],
            CEOTaskType.CRISIS_MANAGEMENT: ["crisis_response", "communication", "coordination"],
            CEOTaskType.INNOVATION_INITIATIVES: ["innovation", "research", "development"],
        }

        return capability_mapping.get(task.task_type, ["general_support"])

    def _generate_mitigation_strategies(self, risk_factors: List[str]) -> List[str]:
        """Generate mitigation strategies for identified risks"""
        strategies = []

        for risk in risk_factors:
            if risk == "tight_timeline":
                strategies.append("Add additional resources or extend timeline")
            elif risk == "resource_constraint":
                strategies.append("Prioritize tasks and reallocate resources")
            elif risk == "stakeholder_complexity":
                strategies.append("Implement structured communication plan")

        return strategies

    async def _execute_ceo_task(self, task: CEOTask, decision: TuDecision):
        """Execute CEO task directly"""
        self.logger.info(f"Executing CEO task: {task.title}")
        # Implementation would involve actual task execution
        task.status = "executing"

    async def _delegate_task(self, task: CEOTask, decision: TuDecision):
        """Delegate task to selected agents"""
        self.logger.info(f"Delegating task: {task.title} to agents: {decision.assigned_agents}")
        # Implementation would involve agent coordination
        task.status = "delegated"

    async def _escalate_task(self, task: CEOTask, decision: TuDecision):
        """Escalate task for higher-level review"""
        self.logger.info(f"Escalating task: {task.title}")
        task.status = "escalated"

    def get_executive_dashboard(self) -> Dict[str, Any]:
        """Get executive dashboard with key metrics and status"""
        return {
            "system_overview": {
                "agent_id": self.agent_id,
                "status": "active" if self.is_active else "inactive",
                "uptime": str(datetime.now() - self.startup_time),
                "tasks_in_queue": len(self.pending_tasks),
                "active_decisions": len(self.active_decisions),
            },
            "performance_metrics": self.performance_metrics,
            "ceo_capabilities": self.ceo_capabilities,
            "resource_status": {
                "agent_utilization": self._calculate_current_utilization(),
                "available_agents": len(
                    [a for a in self.available_agents.values() if a["status"] == "active"]
                ),
                "system_tools": len(
                    [t for t in self.system_tools.values() if t["status"] == "available"]
                ),
            },
            "recent_decisions": [
                {
                    "decision_id": d.decision_id,
                    "task_type": (
                        self.pending_tasks.get(d.task_id, {}).task_type.value
                        if d.task_id in self.pending_tasks
                        else "unknown"
                    ),
                    "decision_type": d.decision_type.value,
                    "confidence": d.confidence,
                    "created_at": d.created_at.isoformat(),
                }
                for d in self.decision_history[-5:]
            ],
        }


    def dispatch_to_jules_for_strategic_analysis(self, task: CEOTask) -> Optional[Dict[str, Any]]:
        """
        Dispatch CEO task to Jules for advanced strategic analysis.

        Uses Jules when task requires:
        - Novel strategic planning
        - Complex multi-agent coordination
        - High-stakes decision making
        - Innovation initiatives

        Args:
            task: CEOTask requiring strategic analysis

        Returns:
            Dict with Jules session info or None if not applicable/disabled
        """
        if not self.jules_enabled:
            self.logger.info("Jules integration disabled - using local analysis")
            return None

        # Determine if task needs Jules reasoning
        jules_worthy_types = [
            CEOTaskType.STRATEGIC_PLANNING,
            CEOTaskType.INNOVATION_INITIATIVES,
            CEOTaskType.CRISIS_MANAGEMENT,
            CEOTaskType.RESOURCE_ALLOCATION,
        ]

        if task.task_type not in jules_worthy_types:
            self.logger.info(f"Task type {task.task_type.value} handled locally (no Jules needed)")
            return None

        # Build strategic analysis prompt
        prompt = f"""
CEO-Level Strategic Analysis Task

**Task ID:** {task.task_id}
**Type:** {task.task_type.value}
**Priority:** {task.priority.value}
**Requester:** {task.requester}

**Title:** {task.title}

**Description:**
{task.description}

**Context:**
{task.context}

**Stakeholders:**
{', '.join(task.stakeholders)}

**Resource Requirements:**
{task.resource_requirements}

**Success Criteria:**
{', '.join(task.success_criteria)}

**Deadline:** {task.deadline.isoformat() if task.deadline else 'Not specified'}

**Expected Deliverables:**

1. **Strategic Analysis:**
   - Comprehensive assessment of strategic implications
   - Multi-dimensional impact analysis (technical, business, operational)
   - Opportunity and risk evaluation

2. **Execution Plan:**
   - Detailed implementation roadmap
   - Agent assignments with specific responsibilities
   - Resource allocation recommendations
   - Timeline with milestones and checkpoints

3. **Decision Framework:**
   - Key decision points requiring CEO approval
   - Success metrics and KPIs
   - Escalation criteria
   - Contingency plans

4. **Stakeholder Communication:**
   - Communication strategy for each stakeholder
   - Key messages and talking points
   - Update frequency and channels

**SOP Compliance:**
- Follow KASD → H0M → KIO framework
- Apply F²S² principles (Fast, Safe, Simple, Scalable)
- Zero-regression requirement
- Measurable outcomes with NNP scoring

**Repository:** sources/github/teano-uTTu-9788/AiCan_2.0
**Branch:** main
"""

        title = f"CEO Task: {task.title[:60]}"

        # Dispatch to Jules
        result = self.jules_client.dispatch_task(prompt, title)

        if result.status == "success":
            self.logger.info(f"Jules session created for task {task.task_id}: {result.session_id}")
            return {
                "jules_session_id": result.session_id,
                "jules_state": result.state,
                "monitor_url": result.monitor_url,
                "timestamp": result.timestamp,
                "task_id": task.task_id
            }
        else:
            self.logger.error(f"Jules dispatch failed for task {task.task_id}: {result.error}")
            return {
                "status": "error",
                "error": result.error,
                "task_id": task.task_id
            }


# Factory function
def create_master_orchestrator_tu() -> MasterOrchestratorTu:
    """Create an instance of the Master Orchestrator Tu Agent"""
    return MasterOrchestratorTu()


# Helper function to create CEO tasks
def create_ceo_task(
    title: str,
    description: str,
    task_type: CEOTaskType,
    priority: TaskPriority = TaskPriority.MEDIUM,
    requester: str = "system",
    stakeholders: List[str] = None,
    deadline: Optional[datetime] = None,
    **kwargs,
) -> CEOTask:
    """Helper function to create CEO tasks"""
    task_id = f"ceo_task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    return CEOTask(
        task_id=task_id,
        task_type=task_type,
        title=title,
        description=description,
        priority=priority,
        requester=requester,
        context=kwargs.get("context", {}),
        deadline=deadline,
        stakeholders=stakeholders or [],
        resource_requirements=kwargs.get("resource_requirements", {}),
        success_criteria=kwargs.get("success_criteria", []),
        created_at=datetime.now(),
    )
