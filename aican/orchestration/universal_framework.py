#!/usr/bin/env python3
"""
AiCan Universal AI Orchestration Framework
Implements the comprehensive workflow system from the AiCan Workflow Manuscript
with enterprise-grade multi-agent orchestration, advanced automation, and continuous improvement
"""

import asyncio
import hashlib
import json
import logging
import statistics
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Union

from jinja2 import Template

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

# Import our enterprise components
from aican.core.memory_optimizer import get_memory_optimizer
from aican.evaluation.agent_eval_system import get_evaluation_system
from aican.protocols.mcp_integration import create_mcp_client, get_mcp_server
from aican.security.constitutional_ai import get_constitutional_ai

logger = logging.getLogger(__name__)


class AgentSpecialization(Enum):
    """Agent specialization types"""

    RESEARCH = "research"
    CREATIVE = "creative"
    ANALYTICAL = "analytical"
    OPERATIONAL = "operational"
    QUALITY_ASSURANCE = "quality_assurance"
    COORDINATION = "coordination"
    MONITORING = "monitoring"


class TaskPriority(Enum):
    """Task priority levels"""

    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class OrchestrationStrategy(Enum):
    """Orchestration strategies from manuscript"""

    HIERARCHICAL_DELEGATION = "hierarchical_delegation"
    EXPERT_CONSULTATION = "expert_consultation"
    ITERATIVE_REFINEMENT = "iterative_refinement"
    DIRECT_EXECUTION = "direct_execution"
    PARALLEL_PROCESSING = "parallel_processing"


@dataclass
class WorkflowTask:
    """Universal workflow task definition"""

    task_id: str
    task_type: str
    description: str
    input_data: Dict[str, Any]
    priority: TaskPriority = TaskPriority.NORMAL
    assigned_agent: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    timeout_seconds: int = 300
    retry_count: int = 0
    max_retries: int = 3
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "pending"
    result: Optional[Dict[str, Any]] = None

    def can_execute(self, completed_tasks: Set[str]) -> bool:
        """Check if task dependencies are satisfied"""
        return all(dep in completed_tasks for dep in self.dependencies)


@dataclass
class AgentCapability:
    """Agent capability definition"""

    name: str
    description: str
    confidence: float
    cost_factor: float = 1.0
    specializations: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)


class BaseUniversalAgent:
    """Universal base agent following manuscript patterns"""

    def __init__(
        self,
        agent_id: str,
        specialization: AgentSpecialization,
        capabilities: List[AgentCapability],
    ):
        self.agent_id = agent_id
        self.specialization = specialization
        self.capabilities = {cap.name: cap for cap in capabilities}
        self.performance_metrics = {}
        self.memory_optimizer = get_memory_optimizer()
        self.constitutional_ai = get_constitutional_ai()
        self.evaluation_system = get_evaluation_system()
        self.mcp_client = None

        # Track agent lifecycle
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        self.total_tasks_processed = 0
        self.success_rate = 1.0

        # Initialize object pooling
        self.memory_optimizer.track_object(self)

        logger.info(f"Initialized {specialization.value} agent: {agent_id}")

    async def initialize_mcp(self):
        """Initialize MCP client for agent"""
        if not self.mcp_client:
            self.mcp_client = await create_mcp_client(self.agent_id)

    def can_handle(self, task: WorkflowTask) -> bool:
        """Check if agent can handle the task"""
        # Check specialization match
        if task.task_type in [cap.name for cap in self.capabilities.values()]:
            return True

        # Check if any capability can handle this task type
        for capability in self.capabilities.values():
            if task.task_type in capability.specializations:
                return True

        return False

    def get_confidence_score(self, task: WorkflowTask) -> float:
        """Get confidence score for handling this task"""
        if not self.can_handle(task):
            return 0.0

        # Find best matching capability
        best_confidence = 0.0

        for capability in self.capabilities.values():
            if (
                task.task_type == capability.name
                or task.task_type in capability.specializations
            ):
                best_confidence = max(best_confidence, capability.confidence)

        # Adjust for success rate
        return best_confidence * self.success_rate

    async def process_task(self, task: WorkflowTask) -> Dict[str, Any]:
        """Process a workflow task with full enterprise pipeline"""

        start_time = time.time()
        self.last_activity = datetime.now()

        try:
            # Security validation
            is_safe, violations = await self.constitutional_ai.validate_action(
                {"type": task.task_type, "content": str(task.input_data)},
                {"agent_id": self.agent_id},
            )

            if not is_safe:
                critical_violations = [
                    v for v in violations if v.severity.value == "critical"
                ]
                if critical_violations:
                    return {
                        "success": False,
                        "error": "Security violation detected",
                        "violations": [v.description for v in critical_violations],
                    }

            # Execute task
            result = await self.execute_task(task)

            # Track performance
            duration = time.time() - start_time
            await self.track_performance(task, result, duration)

            # Update MCP context if available
            if self.mcp_client:
                await self.mcp_client.update_context(
                    f"task_{task.task_id}",
                    {"result": result, "duration": duration},
                    {"agent_id": self.agent_id, "task_type": task.task_type},
                )

            self.total_tasks_processed += 1
            return result

        except Exception as e:
            logger.error(f"Task execution failed for {self.agent_id}: {e}")
            duration = time.time() - start_time

            # Track failure
            await self.track_performance(
                task, {"success": False, "error": str(e)}, duration
            )

            return {
                "success": False,
                "error": str(e),
                "agent_id": self.agent_id,
                "duration": duration,
            }

    async def execute_task(self, task: WorkflowTask) -> Dict[str, Any]:
        """Execute the actual task - to be implemented by specialized agents"""

        # Simulate task execution with capability-based performance
        capability_name = task.task_type
        capability = self.capabilities.get(capability_name)

        if not capability:
            # Find best matching capability
            for cap in self.capabilities.values():
                if task.task_type in cap.specializations:
                    capability = cap
                    break

        if not capability:
            raise ValueError(f"No capability found for task type: {task.task_type}")

        # Simulate processing time based on capability confidence
        processing_time = (1.0 - capability.confidence) * 2.0 + 0.5
        await asyncio.sleep(processing_time)

        # Generate result based on specialization
        result = await self._generate_specialized_result(task, capability)

        return {
            "success": True,
            "result": result,
            "confidence": capability.confidence,
            "agent_id": self.agent_id,
            "capability_used": capability.name,
            "processing_time": processing_time,
        }

    async def _generate_specialized_result(
        self, task: WorkflowTask, capability: AgentCapability
    ) -> Dict[str, Any]:
        """Generate specialized result based on agent type"""

        if self.specialization == AgentSpecialization.RESEARCH:
            return {
                "research_findings": f"Research results for {task.description}",
                "sources": ["source1", "source2", "source3"],
                "confidence": capability.confidence,
                "methodology": "systematic_review",
            }

        elif self.specialization == AgentSpecialization.CREATIVE:
            return {
                "creative_output": f"Creative solution for {task.description}",
                "alternatives": ["option1", "option2", "option3"],
                "innovation_score": capability.confidence * 0.9,
                "style": "engaging_professional",
            }

        elif self.specialization == AgentSpecialization.ANALYTICAL:
            return {
                "analysis": f"Analytical insights for {task.description}",
                "metrics": {"accuracy": 0.95, "completeness": 0.88},
                "recommendations": ["rec1", "rec2", "rec3"],
                "methodology": "statistical_analysis",
            }

        elif self.specialization == AgentSpecialization.QUALITY_ASSURANCE:
            return {
                "quality_score": capability.confidence * 0.9,
                "issues_found": [],
                "compliance_status": "passed",
                "improvement_suggestions": ["suggestion1", "suggestion2"],
            }

        else:
            return {
                "output": f"Processed {task.description}",
                "status": "completed",
                "quality_score": capability.confidence,
            }

    async def track_performance(
        self, task: WorkflowTask, result: Dict[str, Any], duration: float
    ):
        """Track agent performance for continuous improvement"""

        success = result.get("success", True)

        # Update success rate
        total_tasks = self.total_tasks_processed + 1
        current_successes = self.success_rate * self.total_tasks_processed
        if success:
            current_successes += 1

        self.success_rate = current_successes / total_tasks

        # Track with evaluation system
        task_data = {
            "type": task.task_type,
            "description": task.description,
            "input": task.input_data,
            "expected_output": result if success else None,
        }

        try:
            await self.evaluation_system.evaluate_agent_performance(
                self.agent_id, task_data
            )
        except Exception as e:
            logger.warning(f"Performance tracking failed: {e}")

    def escalate(self, task: WorkflowTask) -> Dict[str, Any]:
        """Escalate task to orchestrator"""
        return {
            "success": False,
            "escalated": True,
            "reason": f"Task {task.task_type} not compatible with {self.specialization.value} agent",
            "suggested_agent_type": self._suggest_agent_type(task),
        }

    def _suggest_agent_type(self, task: WorkflowTask) -> str:
        """Suggest appropriate agent type for task"""
        task_type_mapping = {
            "research": AgentSpecialization.RESEARCH.value,
            "analysis": AgentSpecialization.ANALYTICAL.value,
            "creative": AgentSpecialization.CREATIVE.value,
            "content_generation": AgentSpecialization.CREATIVE.value,
            "data_analysis": AgentSpecialization.ANALYTICAL.value,
            "quality_check": AgentSpecialization.QUALITY_ASSURANCE.value,
            "monitoring": AgentSpecialization.MONITORING.value,
        }

        return task_type_mapping.get(
            task.task_type, AgentSpecialization.OPERATIONAL.value
        )


class TaskDecomposer:
    """Advanced task decomposition following manuscript patterns"""

    def __init__(self):
        self.complexity_threshold = 0.7
        self.decomposition_patterns = {
            "research_and_create": [
                {
                    "type": "research",
                    "agent": AgentSpecialization.RESEARCH,
                    "priority": TaskPriority.HIGH,
                },
                {
                    "type": "analysis",
                    "agent": AgentSpecialization.ANALYTICAL,
                    "priority": TaskPriority.NORMAL,
                    "dependencies": ["research"],
                },
                {
                    "type": "content_generation",
                    "agent": AgentSpecialization.CREATIVE,
                    "priority": TaskPriority.NORMAL,
                    "dependencies": ["research", "analysis"],
                },
            ],
            "analyze_and_report": [
                {
                    "type": "data_analysis",
                    "agent": AgentSpecialization.ANALYTICAL,
                    "priority": TaskPriority.HIGH,
                },
                {
                    "type": "quality_check",
                    "agent": AgentSpecialization.QUALITY_ASSURANCE,
                    "priority": TaskPriority.NORMAL,
                    "dependencies": ["data_analysis"],
                },
                {
                    "type": "report_generation",
                    "agent": AgentSpecialization.CREATIVE,
                    "priority": TaskPriority.NORMAL,
                    "dependencies": ["data_analysis", "quality_check"],
                },
            ],
        }

    def assess_complexity(self, task: WorkflowTask) -> float:
        """Assess task complexity score"""
        complexity_factors = {
            "input_size": min(len(str(task.input_data)) / 1000, 1.0),
            "dependency_count": min(len(task.dependencies) / 5, 1.0),
            "description_complexity": min(len(task.description.split()) / 50, 1.0),
            "context_richness": min(len(task.context) / 10, 1.0),
        }

        return sum(complexity_factors.values()) / len(complexity_factors)

    def decompose(self, complex_task: WorkflowTask) -> List[WorkflowTask]:
        """Decompose complex task into subtasks"""

        complexity_score = self.assess_complexity(complex_task)

        if complexity_score < self.complexity_threshold:
            return [complex_task]  # Task is simple enough

        # Determine decomposition pattern
        pattern_key = self._identify_pattern(complex_task)
        pattern = self.decomposition_patterns.get(pattern_key, [])

        if not pattern:
            return [complex_task]  # No suitable pattern found

        # Create subtasks
        subtasks = []
        task_counter = 0

        for step in pattern:
            task_counter += 1
            subtask = WorkflowTask(
                task_id=f"{complex_task.task_id}_{task_counter}",
                task_type=step["type"],
                description=f"{step['type']} for {complex_task.description}",
                input_data=complex_task.input_data,
                priority=step["priority"],
                dependencies=[
                    f"{complex_task.task_id}_{i}"
                    for i in range(1, task_counter)
                    if self.decomposition_patterns[pattern_key][i - 1]["type"]
                    in step.get("dependencies", [])
                ],
                context={**complex_task.context, "parent_task": complex_task.task_id},
                timeout_seconds=complex_task.timeout_seconds // len(pattern),
            )
            subtasks.append(subtask)

        logger.info(
            f"Decomposed task {complex_task.task_id} into {len(subtasks)} subtasks using pattern: {pattern_key}"
        )
        return subtasks

    def _identify_pattern(self, task: WorkflowTask) -> str:
        """Identify appropriate decomposition pattern"""

        description_lower = task.description.lower()
        task_type_lower = task.task_type.lower()

        # Pattern matching heuristics
        if any(
            keyword in description_lower
            for keyword in ["research", "create", "generate", "content"]
        ):
            return "research_and_create"
        elif any(
            keyword in description_lower
            for keyword in ["analyze", "report", "insights", "data"]
        ):
            return "analyze_and_report"
        elif "research" in task_type_lower and "create" in task_type_lower:
            return "research_and_create"
        elif "analyze" in task_type_lower:
            return "analyze_and_report"

        return "research_and_create"  # Default pattern


class PromptTemplateManager:
    """Advanced prompt engineering following manuscript patterns"""

    def __init__(self):
        self.templates = {
            "research": Template(
                """
You are a {{expertise_level}} research specialist focusing on {{domain}}.

Context: {{context}}

{% if examples %}
Examples of excellent research:
{% for example in examples %}
Query: {{example.query}}
Result: {{example.result}}
{% endfor %}
{% endif %}

Task: {{task_description}}

Requirements:
- Depth: {{depth_level}}
- Sources: {{source_requirements}}
- Format: {{output_format}}

Please conduct thorough research on: {{user_query}}
"""
            ),
            "analysis": Template(
                """
As an analytical expert, examine the following data:

{{data}}

Analytical Framework:
{% for method in analytical_methods %}
- {{method}}
{% endfor %}

Provide insights focusing on:
{{focus_areas | join(', ')}}

Output format: {{format}}

Analysis Request: {{query}}
"""
            ),
            "creation": Template(
                """
Create {{content_type}} with these specifications:

Style: {{style}}
Tone: {{tone}}
Length: {{length}}
Audience: {{target_audience}}

{% if reference_materials %}
Reference these materials:
{{reference_materials}}
{% endif %}

Requirements: {{requirements}}

Creation Request: {{request}}
"""
            ),
            "quality_assurance": Template(
                """
Perform quality assurance on the following content:

{{content}}

Evaluation Criteria:
{% for criterion in criteria %}
- {{criterion}}
{% endfor %}

Standards: {{standards}}
Compliance Requirements: {{compliance}}

Provide detailed quality assessment and improvement recommendations.
"""
            ),
        }

    def generate_prompt(self, template_type: str, **kwargs) -> str:
        """Generate specialized prompt using templates"""

        if template_type not in self.templates:
            raise ValueError(f"Unknown template type: {template_type}")

        template = self.templates[template_type]
        return template.render(**kwargs)


class UniversalOrchestrator:
    """Universal AI orchestration engine implementing manuscript patterns"""

    def __init__(self):
        self.agents: Dict[str, BaseUniversalAgent] = {}
        self.task_queue: asyncio.Queue = asyncio.Queue()
        self.completed_tasks: Set[str] = set()
        self.active_workflows: Dict[str, Dict[str, Any]] = {}
        self.task_decomposer = TaskDecomposer()
        self.prompt_manager = PromptTemplateManager()
        self.memory_optimizer = get_memory_optimizer()
        self.mcp_server = get_mcp_server()

        # Performance tracking
        self.workflow_metrics = {}
        self.orchestration_strategies = {
            OrchestrationStrategy.HIERARCHICAL_DELEGATION: self._hierarchical_delegation,
            OrchestrationStrategy.EXPERT_CONSULTATION: self._expert_consultation,
            OrchestrationStrategy.ITERATIVE_REFINEMENT: self._iterative_refinement,
            OrchestrationStrategy.DIRECT_EXECUTION: self._direct_execution,
            OrchestrationStrategy.PARALLEL_PROCESSING: self._parallel_processing,
        }

        self.running = False
        self._executor = ThreadPoolExecutor(
            max_workers=10, thread_name_prefix="Orchestrator"
        )

        logger.info("Universal orchestrator initialized")

    def register_agent(self, agent: BaseUniversalAgent):
        """Register agent with orchestrator"""
        self.agents[agent.agent_id] = agent
        logger.info(
            f"Registered agent: {agent.agent_id} ({agent.specialization.value})"
        )

    async def create_specialized_agents(self):
        """Create default set of specialized agents"""

        # Research Agent
        research_agent = BaseUniversalAgent(
            "research_agent",
            AgentSpecialization.RESEARCH,
            [
                AgentCapability(
                    "research",
                    "Information gathering and analysis",
                    0.87,
                    specializations=[
                        "web_search",
                        "document_analysis",
                        "summarization",
                    ],
                ),
                AgentCapability("fact_checking", "Verify information accuracy", 0.82),
            ],
        )
        await research_agent.initialize_mcp()
        self.register_agent(research_agent)

        # Creative Agent
        creative_agent = BaseUniversalAgent(
            "creative_agent",
            AgentSpecialization.CREATIVE,
            [
                AgentCapability(
                    "content_generation",
                    "Create engaging content",
                    0.88,
                    specializations=["writing", "ideation", "style_adaptation"],
                ),
                AgentCapability(
                    "creative_problem_solving", "Innovative solutions", 0.85
                ),
            ],
        )
        await creative_agent.initialize_mcp()
        self.register_agent(creative_agent)

        # Analytical Agent
        analytical_agent = BaseUniversalAgent(
            "analytical_agent",
            AgentSpecialization.ANALYTICAL,
            [
                AgentCapability(
                    "data_analysis",
                    "Statistical analysis and insights",
                    0.91,
                    specializations=["statistics", "pattern_recognition", "reporting"],
                ),
                AgentCapability(
                    "performance_analysis", "Performance metrics analysis", 0.89
                ),
            ],
        )
        await analytical_agent.initialize_mcp()
        self.register_agent(analytical_agent)

        # Quality Assurance Agent
        qa_agent = BaseUniversalAgent(
            "qa_agent",
            AgentSpecialization.QUALITY_ASSURANCE,
            [
                AgentCapability(
                    "quality_check",
                    "Content and output validation",
                    0.90,
                    specializations=["validation", "compliance", "testing"],
                ),
                AgentCapability(
                    "compliance_check", "Regulatory compliance verification", 0.86
                ),
            ],
        )
        await qa_agent.initialize_mcp()
        self.register_agent(qa_agent)

        logger.info(f"Created {len(self.agents)} specialized agents")

    async def execute_workflow(
        self, workflow_request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute complete workflow with strategy selection"""

        workflow_id = str(uuid.uuid4())
        start_time = time.time()

        # Create initial task
        main_task = WorkflowTask(
            task_id=f"workflow_{workflow_id}",
            task_type=workflow_request.get("type", "general"),
            description=workflow_request.get("description", ""),
            input_data=workflow_request.get("input", {}),
            priority=TaskPriority(workflow_request.get("priority", "normal")),
            context=workflow_request.get("context", {}),
            timeout_seconds=workflow_request.get("timeout", 600),
        )

        # Select orchestration strategy
        strategy = self._select_strategy(main_task)
        logger.info(f"Selected strategy for workflow {workflow_id}: {strategy.value}")

        # Execute workflow using selected strategy
        try:
            result = await self.orchestration_strategies[strategy](main_task)

            # Track performance
            duration = time.time() - start_time
            await self._track_workflow_performance(
                workflow_id, strategy, result, duration
            )

            return {
                "workflow_id": workflow_id,
                "strategy_used": strategy.value,
                "success": result.get("success", True),
                "result": result,
                "duration": duration,
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"Workflow {workflow_id} failed: {e}")
            duration = time.time() - start_time

            return {
                "workflow_id": workflow_id,
                "success": False,
                "error": str(e),
                "duration": duration,
                "timestamp": datetime.now().isoformat(),
            }

    def _select_strategy(self, task: WorkflowTask) -> OrchestrationStrategy:
        """Select optimal orchestration strategy"""

        complexity = self.task_decomposer.assess_complexity(task)

        # Strategy selection logic
        if complexity > 0.8:
            return OrchestrationStrategy.HIERARCHICAL_DELEGATION
        elif complexity > 0.6:
            return OrchestrationStrategy.EXPERT_CONSULTATION
        elif task.priority in [TaskPriority.CRITICAL, TaskPriority.HIGH]:
            return OrchestrationStrategy.PARALLEL_PROCESSING
        else:
            return OrchestrationStrategy.DIRECT_EXECUTION

    async def _hierarchical_delegation(self, task: WorkflowTask) -> Dict[str, Any]:
        """Hierarchical delegation strategy"""

        # Decompose task
        subtasks = self.task_decomposer.decompose(task)

        if len(subtasks) == 1:
            # Single task, delegate directly
            return await self._direct_execution(task)

        # Execute subtasks in dependency order
        results = {}

        for subtask in subtasks:
            # Wait for dependencies
            while not subtask.can_execute(set(results.keys())):
                await asyncio.sleep(0.1)

            # Execute subtask
            result = await self._direct_execution(subtask)
            results[subtask.task_id] = result

            # Stop if any subtask fails
            if not result.get("success", False):
                break

        # Synthesize results
        return self._synthesize_results(results)

    async def _expert_consultation(self, task: WorkflowTask) -> Dict[str, Any]:
        """Expert consultation strategy"""

        # Find best agent for task
        best_agent = self._find_best_agent(task)

        if not best_agent:
            return {"success": False, "error": "No suitable agent found"}

        # Execute with primary agent
        primary_result = await best_agent.process_task(task)

        # Get second opinion from different specialization
        consultation_agents = [
            agent
            for agent in self.agents.values()
            if agent.specialization != best_agent.specialization
            and agent.can_handle(task)
        ]

        if consultation_agents:
            consultant = consultation_agents[0]
            consultation_result = await consultant.process_task(task)

            # Combine insights
            return self._combine_expert_opinions(primary_result, consultation_result)

        return primary_result

    async def _iterative_refinement(self, task: WorkflowTask) -> Dict[str, Any]:
        """Iterative refinement strategy"""

        max_iterations = 3
        current_result = None

        for iteration in range(max_iterations):
            # Execute task
            if iteration == 0:
                current_result = await self._direct_execution(task)
            else:
                # Refine based on QA feedback
                refined_task = self._create_refinement_task(
                    task, current_result, qa_feedback
                )
                current_result = await self._direct_execution(refined_task)

            # Quality assessment
            qa_task = WorkflowTask(
                task_id=f"{task.task_id}_qa_{iteration}",
                task_type="quality_check",
                description=f"Quality assessment for {task.description}",
                input_data={
                    "content": current_result,
                    "standards": task.context.get("quality_standards", {}),
                },
                context=task.context,
            )

            qa_agent = self._find_agent_by_specialization(
                AgentSpecialization.QUALITY_ASSURANCE
            )
            if qa_agent:
                qa_feedback = await qa_agent.process_task(qa_task)

                # Check if quality is acceptable
                quality_score = qa_feedback.get("result", {}).get("quality_score", 0.0)
                if quality_score > 0.8:
                    break
            else:
                break  # No QA agent available

        return current_result

    async def _direct_execution(self, task: WorkflowTask) -> Dict[str, Any]:
        """Direct execution strategy"""

        agent = self._find_best_agent(task)

        if not agent:
            return {
                "success": False,
                "error": f"No agent available for task type: {task.task_type}",
                "suggested_agent": self._suggest_agent_for_task(task),
            }

        return await agent.process_task(task)

    async def _parallel_processing(self, task: WorkflowTask) -> Dict[str, Any]:
        """Parallel processing strategy"""

        # Decompose task
        subtasks = self.task_decomposer.decompose(task)

        if len(subtasks) == 1:
            return await self._direct_execution(task)

        # Group independent subtasks
        independent_groups = self._group_independent_tasks(subtasks)

        all_results = {}

        # Execute groups sequentially, tasks within groups in parallel
        for group in independent_groups:
            # Execute group tasks in parallel
            group_tasks = []
            for subtask in group:
                agent = self._find_best_agent(subtask)
                if agent:
                    group_tasks.append(agent.process_task(subtask))

            if group_tasks:
                group_results = await asyncio.gather(
                    *group_tasks, return_exceptions=True
                )

                # Process results
                for i, result in enumerate(group_results):
                    if not isinstance(result, Exception):
                        all_results[group[i].task_id] = result
                    else:
                        all_results[group[i].task_id] = {
                            "success": False,
                            "error": str(result),
                        }

        return self._synthesize_results(all_results)

    def _find_best_agent(self, task: WorkflowTask) -> Optional[BaseUniversalAgent]:
        """Find best agent for task"""

        suitable_agents = [
            (agent, agent.get_confidence_score(task))
            for agent in self.agents.values()
            if agent.can_handle(task)
        ]

        if not suitable_agents:
            return None

        # Sort by confidence score
        suitable_agents.sort(key=lambda x: x[1], reverse=True)
        return suitable_agents[0][0]

    def _find_agent_by_specialization(
        self, specialization: AgentSpecialization
    ) -> Optional[BaseUniversalAgent]:
        """Find agent by specialization"""

        for agent in self.agents.values():
            if agent.specialization == specialization:
                return agent

        return None

    def _synthesize_results(self, results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Synthesize multiple task results"""

        if not results:
            return {"success": False, "error": "No results to synthesize"}

        # Check overall success
        all_successful = all(
            result.get("success", False) for result in results.values()
        )

        # Combine results
        combined_output = {}
        errors = []

        for task_id, result in results.items():
            if result.get("success"):
                if "result" in result:
                    combined_output[task_id] = result["result"]
            else:
                errors.append(f"{task_id}: {result.get('error', 'Unknown error')}")

        synthesis = {
            "success": all_successful,
            "combined_results": combined_output,
            "individual_results": results,
            "synthesis_timestamp": datetime.now().isoformat(),
        }

        if errors:
            synthesis["errors"] = errors

        return synthesis

    def _combine_expert_opinions(
        self, primary: Dict[str, Any], consultation: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Combine expert opinions"""

        return {
            "success": primary.get("success", False)
            and consultation.get("success", False),
            "primary_result": primary,
            "consultation_result": consultation,
            "consensus": self._find_consensus(primary, consultation),
            "confidence": (
                primary.get("confidence", 0.5) + consultation.get("confidence", 0.5)
            )
            / 2,
        }

    def _find_consensus(
        self, result1: Dict[str, Any], result2: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Find consensus between two results"""

        # Simple consensus logic - would be more sophisticated in production
        consensus = {
            "agreement_score": 0.8,  # Simulated
            "common_elements": [],
            "differences": [],
            "recommended_approach": "primary",  # Default to primary result
        }

        return consensus

    def _group_independent_tasks(
        self, tasks: List[WorkflowTask]
    ) -> List[List[WorkflowTask]]:
        """Group independent tasks for parallel execution"""

        groups = []
        remaining_tasks = tasks.copy()

        while remaining_tasks:
            # Find tasks with no dependencies in remaining set
            independent_tasks = [
                task
                for task in remaining_tasks
                if not any(
                    dep in [t.task_id for t in remaining_tasks if t != task]
                    for dep in task.dependencies
                )
            ]

            if independent_tasks:
                groups.append(independent_tasks)
                for task in independent_tasks:
                    remaining_tasks.remove(task)
            else:
                # If no independent tasks found, take first one to break cycle
                groups.append([remaining_tasks[0]])
                remaining_tasks.pop(0)

        return groups

    async def _track_workflow_performance(
        self,
        workflow_id: str,
        strategy: OrchestrationStrategy,
        result: Dict[str, Any],
        duration: float,
    ):
        """Track workflow performance metrics"""

        self.workflow_metrics[workflow_id] = {
            "strategy": strategy.value,
            "success": result.get("success", False),
            "duration": duration,
            "timestamp": datetime.now().isoformat(),
            "result_quality": self._assess_result_quality(result),
        }

        # Optimize memory if needed
        if len(self.workflow_metrics) > 1000:
            # Keep only recent 500 workflows
            sorted_workflows = sorted(
                self.workflow_metrics.items(),
                key=lambda x: x[1]["timestamp"],
                reverse=True,
            )
            self.workflow_metrics = dict(sorted_workflows[:500])

    def _assess_result_quality(self, result: Dict[str, Any]) -> float:
        """Assess overall result quality"""

        if not result.get("success", False):
            return 0.0

        # Basic quality assessment
        quality_factors = []

        # Check for completeness
        if "result" in result or "combined_results" in result:
            quality_factors.append(0.8)

        # Check for confidence scores
        if "confidence" in result:
            quality_factors.append(result["confidence"])

        # Check for errors
        if "errors" in result:
            error_penalty = min(len(result["errors"]) * 0.1, 0.5)
            quality_factors.append(1.0 - error_penalty)
        else:
            quality_factors.append(1.0)

        return sum(quality_factors) / len(quality_factors) if quality_factors else 0.5

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""

        return {
            "orchestrator_status": "running" if self.running else "stopped",
            "total_agents": len(self.agents),
            "agents_by_specialization": {
                spec.value: len(
                    [a for a in self.agents.values() if a.specialization == spec]
                )
                for spec in AgentSpecialization
            },
            "active_workflows": len(self.active_workflows),
            "completed_workflows": len(self.workflow_metrics),
            "task_queue_size": self.task_queue.qsize(),
            "memory_optimization": self.memory_optimizer.get_optimization_stats(),
            "mcp_server_stats": (
                self.mcp_server.get_stats() if self.mcp_server else None
            ),
            "timestamp": datetime.now().isoformat(),
        }


# Global orchestrator instance
_universal_orchestrator = None


def get_universal_orchestrator() -> UniversalOrchestrator:
    """Get global universal orchestrator instance"""
    global _universal_orchestrator
    if _universal_orchestrator is None:
        _universal_orchestrator = UniversalOrchestrator()
    return _universal_orchestrator


async def initialize_universal_framework():
    """Initialize the universal AI orchestration framework"""
    orchestrator = get_universal_orchestrator()
    await orchestrator.create_specialized_agents()
    return orchestrator


async def execute_universal_workflow(
    workflow_request: Dict[str, Any],
) -> Dict[str, Any]:
    """Execute workflow using universal orchestration framework"""
    orchestrator = get_universal_orchestrator()
    return await orchestrator.execute_workflow(workflow_request)


async def main():
    """Demo and testing of universal orchestration framework"""
    logging.basicConfig(level=logging.INFO)

    print("AiCan Universal AI Orchestration Framework Demo")
    print("=" * 60)

    # Initialize framework
    print("Initializing universal framework...")
    orchestrator = await initialize_universal_framework()

    # Test different workflow types
    test_workflows = [
        {
            "type": "research_and_create",
            "description": "Research AI trends and create comprehensive report",
            "input": {
                "topic": "Enterprise AI Orchestration 2025",
                "depth": "comprehensive",
            },
            "priority": "high",
            "context": {
                "audience": "technical_leadership",
                "format": "executive_summary",
            },
        },
        {
            "type": "data_analysis",
            "description": "Analyze system performance metrics",
            "input": {"metrics": {"cpu": 90.3, "memory": 82.2, "uptime": 21517}},
            "priority": "normal",
            "context": {"optimization_focus": "memory_efficiency"},
        },
        {
            "type": "quality_assurance",
            "description": "Quality check of agent orchestration system",
            "input": {"system_status": orchestrator.get_system_status()},
            "priority": "high",
            "context": {"standards": "enterprise_grade", "compliance": "SOC2"},
        },
    ]

    # Execute workflows
    for i, workflow in enumerate(test_workflows, 1):
        print(f"\n--- Executing Workflow {i}: {workflow['description']} ---")

        result = await execute_universal_workflow(workflow)

        print(f"Strategy Used: {result['strategy_used']}")
        print(f"Success: {result['success']}")
        print(f"Duration: {result['duration']:.2f}s")

        if result["success"]:
            print("✅ Workflow completed successfully")
        else:
            print(f"❌ Workflow failed: {result.get('error', 'Unknown error')}")

    # Show system status
    print("\n" + "=" * 60)
    print("System Status:")
    status = orchestrator.get_system_status()

    print(f"  Total Agents: {status['total_agents']}")
    print(f"  Completed Workflows: {status['completed_workflows']}")
    print(
        f"  Memory Optimization Active: {status['memory_optimization']['monitoring_active']}"
    )

    agents_by_spec = status["agents_by_specialization"]
    print("\n  Agents by Specialization:")
    for spec, count in agents_by_spec.items():
        if count > 0:
            print(f"    {spec}: {count}")

    print("\nUniversal orchestration framework demo completed!")


if __name__ == "__main__":
    asyncio.run(main())
