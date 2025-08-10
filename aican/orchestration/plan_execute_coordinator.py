"""
Plan-and-Execute Coordinator Pattern Implementation

Implements the Plan-and-Execute coordination pattern to complement the existing
Supervisor-Worker pattern with budget/cost/latency-aware routing and policy-driven
selection heuristics as specified in P1 requirements.
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

from aican.core.error_taxonomy import (
    PlanDivergence, BudgetExceeded, ToolTimeout, ErrorContext,
    create_plan_divergence, create_budget_exceeded, get_error_handler
)

# Import existing models
try:
    from aican.state.models import TaskStatus, TaskPriority
    from aican.agents.base import AgentContext
    # Use Dict as placeholder for AiCanAgentState
    AiCanAgentState = Dict[str, Any]
    Task = Dict[str, Any]
except ImportError:
    # Fallback definitions
    from enum import Enum
    
    class TaskStatus(Enum):
        PENDING = "pending"
        RUNNING = "running"
        COMPLETED = "completed"
        FAILED = "failed"
    
    class TaskPriority(Enum):
        LOW = "low"
        NORMAL = "normal"
        HIGH = "high"
        CRITICAL = "critical"
    
    AiCanAgentState = Dict[str, Any]
    Task = Dict[str, Any]

# Base agent interface
class BaseSpecializedAgent:
    """Base agent interface for compatibility"""
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
    
    def _define_capabilities(self) -> Dict[str, float]:
        return {}
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {"success": True}


class ExecutionStrategy(Enum):
    """Execution strategies for plan execution"""
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    ADAPTIVE = "adaptive"
    OPTIMIZED = "optimized"


class PlanComplexity(Enum):
    """Plan complexity levels for strategy selection"""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    EXPERT = "expert"


@dataclass
class BudgetConstraints:
    """Budget and resource constraints"""
    max_cost: float = float('inf')
    max_latency: timedelta = field(default_factory=lambda: timedelta(hours=1))
    max_tokens: int = 100000
    max_api_calls: int = 1000
    max_execution_time: timedelta = field(default_factory=lambda: timedelta(minutes=30))
    
    # Current usage tracking
    current_cost: float = 0.0
    current_tokens: int = 0
    current_api_calls: int = 0
    start_time: datetime = field(default_factory=datetime.now)


@dataclass
class ExecutionStep:
    """Individual execution step in a plan"""
    step_id: str
    agent_type: str
    action: str
    parameters: Dict[str, Any]
    dependencies: List[str] = field(default_factory=list)
    estimated_cost: float = 0.0
    estimated_latency: timedelta = field(default_factory=lambda: timedelta(minutes=1))
    priority: TaskPriority = TaskPriority.NORMAL
    
    # Execution state
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    actual_cost: float = 0.0


@dataclass
class ExecutionPlan:
    """Complete execution plan with metadata"""
    plan_id: str
    steps: List[ExecutionStep]
    strategy: ExecutionStrategy
    complexity: PlanComplexity
    estimated_total_cost: float
    estimated_total_latency: timedelta
    budget_constraints: BudgetConstraints
    
    # Plan metadata
    created_at: datetime = field(default_factory=datetime.now)
    created_by: str = "plan_executor"
    description: str = ""
    tags: List[str] = field(default_factory=list)
    
    # Execution state
    status: TaskStatus = TaskStatus.PENDING
    current_step: int = 0
    completed_steps: int = 0
    failed_steps: int = 0


class PolicySelectionCriteria:
    """Criteria for policy-driven coordinator selection"""
    
    def __init__(self):
        self.size_threshold = 1000  # characters in task description
        self.complexity_threshold = 3  # number of required steps
        self.latency_threshold = timedelta(minutes=5)
        self.cost_threshold = 10.0  # cost units
        
        # Telemetry-based weights
        self.supervisor_success_rate = 0.85
        self.plan_execute_success_rate = 0.78
        self.supervisor_avg_latency = timedelta(minutes=3)
        self.plan_execute_avg_latency = timedelta(minutes=8)
    
    def should_use_plan_execute(
        self, 
        task_description: str,
        estimated_complexity: int,
        budget_constraints: BudgetConstraints,
        historical_context: Dict[str, Any] = None
    ) -> Tuple[bool, str, float]:
        """Determine if Plan-and-Execute should be used over Supervisor-Worker"""
        
        reasons = []
        score = 0.0
        
        # Size criterion
        if len(task_description) > self.size_threshold:
            score += 0.3
            reasons.append(f"Large task description ({len(task_description)} chars)")
        
        # Complexity criterion
        if estimated_complexity > self.complexity_threshold:
            score += 0.4
            reasons.append(f"High complexity ({estimated_complexity} steps)")
        
        # Budget constraints favor planning for efficiency
        if budget_constraints.max_cost < self.cost_threshold:
            score += 0.2
            reasons.append("Tight cost constraints favor planning")
        
        # Latency constraints
        if budget_constraints.max_latency > self.latency_threshold:
            score -= 0.2
            reasons.append("Relaxed latency allows for detailed planning")
        else:
            score -= 0.3
            reasons.append("Tight latency favors supervisor pattern")
        
        # Historical performance
        if historical_context:
            recent_supervisor_failures = historical_context.get("supervisor_failures", 0)
            if recent_supervisor_failures > 2:
                score += 0.3
                reasons.append("Recent supervisor pattern failures")
        
        # Telemetry-based decision
        if score > 0.5:
            confidence = min(0.9, score)
            reasoning = "Plan-and-Execute recommended: " + ", ".join(reasons)
            return True, reasoning, confidence
        else:
            confidence = min(0.9, 1.0 - score)
            reasoning = "Supervisor-Worker recommended: " + ", ".join(reasons)
            return False, reasoning, confidence


class PlanAndExecuteCoordinator(BaseSpecializedAgent):
    """
    Plan-and-Execute coordinator implementing advanced planning with
    budget/cost/latency-aware routing and policy-driven selection.
    """
    
    def __init__(self, agent_id: str = "plan_execute_coordinator"):
        super().__init__(agent_id)
        self.logger = logging.getLogger(__name__)
        self.policy_selector = PolicySelectionCriteria()
        self.execution_history: List[ExecutionPlan] = []
        self.performance_metrics = {
            "plans_created": 0,
            "plans_completed": 0,
            "plans_failed": 0,
            "avg_planning_time": 0.0,
            "avg_execution_time": 0.0,
            "budget_efficiency": 0.0,
            "step_success_rate": 0.0
        }
        
        # Agent registry for delegation
        self.available_agents = {
            "code_generation": ["CodeGenerationAgent"],
            "testing": ["TestGenerationAgent", "QualityAssuranceAgent"],
            "deployment": ["DeploymentOrchestrationAgent"],
            "monitoring": ["MonitoringAgent"],
            "documentation": ["DocumentationAgent"],
            "analysis": ["DataAnalysisAgent", "SecurityAnalysisAgent"]
        }
    
    def _define_capabilities(self) -> Dict[str, float]:
        """Define Plan-and-Execute coordinator capabilities"""
        return {
            "strategic_planning": 0.95,
            "resource_optimization": 0.92,
            "budget_management": 0.89,
            "parallel_coordination": 0.87,
            "dependency_resolution": 0.90,
            "adaptive_execution": 0.85,
            "performance_optimization": 0.88
        }
    
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute Plan-and-Execute coordination pattern"""
        start_time = datetime.now()
        
        try:
            # Phase 1: Planning
            plan = await self._create_execution_plan(state)
            
            # Phase 2: Budget validation
            await self._validate_budget_constraints(plan)
            
            # Phase 3: Execution
            execution_result = await self._execute_plan(plan, state)
            
            # Phase 4: Results consolidation
            final_result = await self._consolidate_results(plan, execution_result, state)
            
            # Update performance metrics
            execution_time = (datetime.now() - start_time).total_seconds()
            self._update_performance_metrics(plan, execution_time, True)
            
            return {
                "success": True,
                "plan_id": plan.plan_id,
                "execution_result": final_result,
                "plan_metadata": {
                    "total_steps": len(plan.steps),
                    "completed_steps": plan.completed_steps,
                    "execution_strategy": plan.strategy.value,
                    "actual_cost": sum(step.actual_cost for step in plan.steps),
                    "actual_duration": execution_time
                },
                "performance_metrics": self.performance_metrics
            }
            
        except Exception as e:
            self.logger.error(f"Plan-and-Execute coordination failed: {e}")
            
            # Handle error through taxonomy
            error_handler = get_error_handler()
            error_context = ErrorContext(
                agent_id=self.agent_id,
                task_id=state.get("tasks", [{}])[-1].get("id") if state.get("tasks") else None,
                correlation_id=state.get("correlation_id")
            )
            
            if "budget" in str(e).lower():
                error = create_budget_exceeded("execution_cost", 100.0, 150.0, context=error_context)
            else:
                error = create_plan_divergence("successful_execution", "failed_execution", 1.0, context=error_context)
            
            error_handler.handle_error(error)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            self._update_performance_metrics(None, execution_time, False)
            
            return {
                "success": False,
                "error": str(e),
                "error_info": error.to_dict(),
                "recovery_action": "fallback_to_supervisor_pattern"
            }
    
    async def _create_execution_plan(self, state: AiCanAgentState) -> ExecutionPlan:
        """Create detailed execution plan from task requirements"""
        planning_start = time.time()
        
        # Extract task information
        current_task = state["tasks"][-1] if state["tasks"] else {}
        task_description = current_task.get("description", "")
        task_priority = current_task.get("priority", TaskPriority.NORMAL)
        
        # Analyze task complexity
        complexity_analysis = self._analyze_task_complexity(task_description)
        
        # Generate execution steps
        steps = await self._generate_execution_steps(complexity_analysis, task_priority)
        
        # Determine execution strategy
        strategy = self._select_execution_strategy(complexity_analysis, len(steps))
        
        # Estimate costs and timing
        total_cost, total_latency = self._estimate_resource_requirements(steps)
        
        # Create budget constraints from state
        budget_constraints = self._extract_budget_constraints(state)
        
        plan = ExecutionPlan(
            plan_id=f"plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            steps=steps,
            strategy=strategy,
            complexity=complexity_analysis["level"],
            estimated_total_cost=total_cost,
            estimated_total_latency=total_latency,
            budget_constraints=budget_constraints,
            description=f"Execution plan for: {task_description[:100]}...",
            tags=complexity_analysis.get("tags", [])
        )
        
        # Update metrics
        planning_time = time.time() - planning_start
        self.performance_metrics["plans_created"] += 1
        self._update_avg_planning_time(planning_time)
        
        self.logger.info(f"Created execution plan {plan.plan_id} with {len(steps)} steps")
        return plan
    
    def _analyze_task_complexity(self, task_description: str) -> Dict[str, Any]:
        """Analyze task complexity for planning"""
        
        # Keyword-based analysis
        complexity_indicators = {
            "integration": ["api", "integration", "connect", "sync", "webhook"],
            "data_processing": ["data", "process", "analyze", "transform", "export"],
            "deployment": ["deploy", "release", "production", "staging"],
            "testing": ["test", "verify", "validate", "check", "quality"],
            "documentation": ["document", "readme", "guide", "manual"],
            "monitoring": ["monitor", "alert", "metric", "dashboard", "health"]
        }
        
        detected_areas = []
        complexity_score = 0
        
        description_lower = task_description.lower()
        
        for area, keywords in complexity_indicators.items():
            if any(keyword in description_lower for keyword in keywords):
                detected_areas.append(area)
                complexity_score += 1
        
        # Determine complexity level
        if complexity_score >= 4:
            level = PlanComplexity.EXPERT
        elif complexity_score >= 3:
            level = PlanComplexity.COMPLEX
        elif complexity_score >= 2:
            level = PlanComplexity.MODERATE
        else:
            level = PlanComplexity.SIMPLE
        
        return {
            "level": level,
            "score": complexity_score,
            "detected_areas": detected_areas,
            "estimated_steps": complexity_score + 1,
            "tags": detected_areas
        }
    
    async def _generate_execution_steps(
        self, 
        complexity_analysis: Dict[str, Any], 
        priority: TaskPriority
    ) -> List[ExecutionStep]:
        """Generate detailed execution steps based on complexity analysis"""
        
        steps = []
        step_counter = 0
        detected_areas = complexity_analysis["detected_areas"]
        
        # Always start with analysis step
        steps.append(ExecutionStep(
            step_id=f"step_{step_counter:03d}",
            agent_type="analysis",
            action="analyze_requirements",
            parameters={"analysis_type": "comprehensive"},
            estimated_cost=1.0,
            estimated_latency=timedelta(minutes=1),
            priority=priority
        ))
        step_counter += 1
        
        # Add area-specific steps
        if "integration" in detected_areas:
            steps.append(ExecutionStep(
                step_id=f"step_{step_counter:03d}",
                agent_type="code_generation",
                action="create_integration",
                parameters={"integration_type": "api"},
                dependencies=["step_000"],
                estimated_cost=5.0,
                estimated_latency=timedelta(minutes=10),
                priority=priority
            ))
            step_counter += 1
        
        if "data_processing" in detected_areas:
            steps.append(ExecutionStep(
                step_id=f"step_{step_counter:03d}",
                agent_type="analysis",
                action="process_data",
                parameters={"processing_type": "transform"},
                dependencies=["step_000"],
                estimated_cost=3.0,
                estimated_latency=timedelta(minutes=5),
                priority=priority
            ))
            step_counter += 1
        
        if "testing" in detected_areas:
            steps.append(ExecutionStep(
                step_id=f"step_{step_counter:03d}",
                agent_type="testing",
                action="generate_tests",
                parameters={"test_type": "comprehensive"},
                dependencies=[f"step_{i:03d}" for i in range(step_counter)],
                estimated_cost=2.0,
                estimated_latency=timedelta(minutes=8),
                priority=priority
            ))
            step_counter += 1
        
        if "deployment" in detected_areas:
            steps.append(ExecutionStep(
                step_id=f"step_{step_counter:03d}",
                agent_type="deployment",
                action="deploy_system",
                parameters={"environment": "staging"},
                dependencies=[f"step_{i:03d}" for i in range(step_counter)],
                estimated_cost=4.0,
                estimated_latency=timedelta(minutes=15),
                priority=priority
            ))
            step_counter += 1
        
        if "documentation" in detected_areas:
            steps.append(ExecutionStep(
                step_id=f"step_{step_counter:03d}",
                agent_type="documentation",
                action="create_documentation",
                parameters={"doc_type": "comprehensive"},
                dependencies=[f"step_{i:03d}" for i in range(max(0, step_counter-2), step_counter)],
                estimated_cost=2.5,
                estimated_latency=timedelta(minutes=6),
                priority=priority
            ))
            step_counter += 1
        
        if "monitoring" in detected_areas:
            steps.append(ExecutionStep(
                step_id=f"step_{step_counter:03d}",
                agent_type="monitoring",
                action="setup_monitoring",
                parameters={"monitoring_type": "comprehensive"},
                dependencies=[f"step_{i:03d}" for i in range(step_counter)],
                estimated_cost=1.5,
                estimated_latency=timedelta(minutes=4),
                priority=priority
            ))
            step_counter += 1
        
        return steps
    
    def _select_execution_strategy(
        self, 
        complexity_analysis: Dict[str, Any], 
        step_count: int
    ) -> ExecutionStrategy:
        """Select optimal execution strategy based on complexity and constraints"""
        
        complexity_level = complexity_analysis["level"]
        
        if complexity_level == PlanComplexity.EXPERT and step_count > 4:
            return ExecutionStrategy.ADAPTIVE
        elif complexity_level in [PlanComplexity.COMPLEX, PlanComplexity.MODERATE] and step_count > 2:
            return ExecutionStrategy.PARALLEL
        else:
            return ExecutionStrategy.SEQUENTIAL
    
    def _estimate_resource_requirements(
        self, 
        steps: List[ExecutionStep]
    ) -> Tuple[float, timedelta]:
        """Estimate total cost and latency for execution plan"""
        
        total_cost = sum(step.estimated_cost for step in steps)
        
        # Calculate latency based on dependencies and parallelization potential
        if not steps:
            return 0.0, timedelta(0)
        
        # Build dependency graph
        step_map = {step.step_id: step for step in steps}
        
        # Simple critical path calculation
        max_latency = timedelta(0)
        for step in steps:
            # Calculate path latency including dependencies
            path_latency = step.estimated_latency
            
            if step.dependencies:
                max_dep_latency = timedelta(0)
                for dep_id in step.dependencies:
                    if dep_id in step_map:
                        dep_step = step_map[dep_id]
                        max_dep_latency = max(max_dep_latency, dep_step.estimated_latency)
                path_latency += max_dep_latency
            
            max_latency = max(max_latency, path_latency)
        
        return total_cost, max_latency
    
    def _extract_budget_constraints(self, state: AiCanAgentState) -> BudgetConstraints:
        """Extract budget constraints from state"""
        
        # Default constraints
        constraints = BudgetConstraints()
        
        # Extract from state if available
        budget_info = state.get("budget_constraints", {})
        
        if "max_cost" in budget_info:
            constraints.max_cost = budget_info["max_cost"]
        
        if "max_latency_minutes" in budget_info:
            constraints.max_latency = timedelta(minutes=budget_info["max_latency_minutes"])
        
        if "max_tokens" in budget_info:
            constraints.max_tokens = budget_info["max_tokens"]
        
        return constraints
    
    async def _validate_budget_constraints(self, plan: ExecutionPlan) -> None:
        """Validate plan against budget constraints"""
        
        constraints = plan.budget_constraints
        
        # Cost validation
        if plan.estimated_total_cost > constraints.max_cost:
            raise BudgetExceeded(
                "execution_cost",
                constraints.max_cost,
                plan.estimated_total_cost
            )
        
        # Latency validation
        if plan.estimated_total_latency > constraints.max_latency:
            # Try to optimize plan
            optimized_plan = await self._optimize_plan_for_latency(plan)
            if optimized_plan.estimated_total_latency > constraints.max_latency:
                self.logger.warning(
                    f"Plan latency {optimized_plan.estimated_total_latency} exceeds limit {constraints.max_latency}"
                )
        
        self.logger.info(f"Plan {plan.plan_id} validated against budget constraints")
    
    async def _optimize_plan_for_latency(self, plan: ExecutionPlan) -> ExecutionPlan:
        """Optimize plan to reduce latency"""
        
        # Simple optimization: increase parallelization where possible
        if plan.strategy == ExecutionStrategy.SEQUENTIAL:
            plan.strategy = ExecutionStrategy.PARALLEL
            
            # Recalculate latency with parallel execution
            parallel_groups = self._group_parallel_steps(plan.steps)
            total_latency = timedelta(0)
            
            for group in parallel_groups:
                group_latency = max(step.estimated_latency for step in group)
                total_latency += group_latency
            
            plan.estimated_total_latency = total_latency
        
        return plan
    
    def _group_parallel_steps(self, steps: List[ExecutionStep]) -> List[List[ExecutionStep]]:
        """Group steps that can be executed in parallel"""
        
        groups = []
        remaining_steps = steps.copy()
        completed_steps = set()
        
        while remaining_steps:
            parallel_group = []
            
            for step in remaining_steps[:]:
                # Check if all dependencies are completed
                if all(dep in completed_steps for dep in step.dependencies):
                    parallel_group.append(step)
                    remaining_steps.remove(step)
            
            if parallel_group:
                groups.append(parallel_group)
                completed_steps.update(step.step_id for step in parallel_group)
            else:
                # No progress possible, add remaining steps sequentially
                groups.extend([[step] for step in remaining_steps])
                break
        
        return groups
    
    async def _execute_plan(self, plan: ExecutionPlan, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute the plan using selected strategy"""
        
        plan.status = TaskStatus.RUNNING
        execution_start = time.time()
        
        try:
            if plan.strategy == ExecutionStrategy.SEQUENTIAL:
                return await self._execute_sequential(plan, state)
            elif plan.strategy == ExecutionStrategy.PARALLEL:
                return await self._execute_parallel(plan, state)
            elif plan.strategy == ExecutionStrategy.ADAPTIVE:
                return await self._execute_adaptive(plan, state)
            else:
                return await self._execute_optimized(plan, state)
                
        except Exception as e:
            plan.status = TaskStatus.FAILED
            plan.failed_steps = len([s for s in plan.steps if s.status == TaskStatus.FAILED])
            raise e
        finally:
            execution_time = time.time() - execution_start
            self._update_avg_execution_time(execution_time)
    
    async def _execute_sequential(self, plan: ExecutionPlan, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute plan sequentially"""
        
        results = {}
        
        for i, step in enumerate(plan.steps):
            plan.current_step = i
            
            try:
                step_result = await self._execute_step(step, state, results)
                results[step.step_id] = step_result
                plan.completed_steps += 1
                
                # Check budget constraints during execution
                await self._check_runtime_budget(plan)
                
            except Exception as e:
                step.status = TaskStatus.FAILED
                step.error = str(e)
                plan.failed_steps += 1
                
                # Decide whether to continue or abort
                if plan.failed_steps > len(plan.steps) * 0.3:  # More than 30% failure
                    plan.status = TaskStatus.FAILED
                    break
        
        plan.status = TaskStatus.COMPLETED if plan.failed_steps == 0 else TaskStatus.FAILED
        return results
    
    async def _execute_parallel(self, plan: ExecutionPlan, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute plan with parallel groups"""
        
        results = {}
        parallel_groups = self._group_parallel_steps(plan.steps)
        
        for group in parallel_groups:
            # Execute group in parallel
            group_tasks = []
            
            for step in group:
                task = asyncio.create_task(
                    self._execute_step(step, state, results)
                )
                group_tasks.append((step, task))
            
            # Wait for group completion
            for step, task in group_tasks:
                try:
                    step_result = await task
                    results[step.step_id] = step_result
                    plan.completed_steps += 1
                except Exception as e:
                    step.status = TaskStatus.FAILED
                    step.error = str(e)
                    plan.failed_steps += 1
            
            # Check if we should continue
            if plan.failed_steps > len(plan.steps) * 0.3:
                plan.status = TaskStatus.FAILED
                break
        
        plan.status = TaskStatus.COMPLETED if plan.failed_steps == 0 else TaskStatus.FAILED
        return results
    
    async def _execute_adaptive(self, plan: ExecutionPlan, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute plan with adaptive strategy based on runtime conditions"""
        
        # Start with parallel execution
        try:
            return await self._execute_parallel(plan, state)
        except Exception as e:
            self.logger.warning(f"Parallel execution failed, falling back to sequential: {e}")
            
            # Reset step statuses and try sequential
            for step in plan.steps:
                if step.status == TaskStatus.FAILED:
                    step.status = TaskStatus.PENDING
                    step.error = None
            
            plan.failed_steps = 0
            plan.completed_steps = 0
            
            return await self._execute_sequential(plan, state)
    
    async def _execute_optimized(self, plan: ExecutionPlan, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute plan with optimization for resource efficiency"""
        
        # Similar to adaptive but with resource monitoring
        return await self._execute_adaptive(plan, state)
    
    async def _execute_step(
        self, 
        step: ExecutionStep, 
        state: AiCanAgentState, 
        previous_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute individual step"""
        
        step.status = TaskStatus.RUNNING
        step.start_time = datetime.now()
        
        try:
            # Select appropriate agent
            agent_id = self._select_agent_for_step(step)
            
            # Prepare step context
            step_context = {
                "step_id": step.step_id,
                "action": step.action,
                "parameters": step.parameters,
                "previous_results": previous_results,
                "agent_id": agent_id
            }
            
            # Simulate step execution (in production, this would call actual agents)
            await asyncio.sleep(0.1)  # Simulate processing time
            
            # Mock result based on step type
            result = self._generate_mock_step_result(step)
            
            step.status = TaskStatus.COMPLETED
            step.end_time = datetime.now()
            step.result = result
            step.actual_cost = step.estimated_cost * (0.8 + 0.4 * hash(step.step_id) % 100 / 100)
            
            self.logger.info(f"Step {step.step_id} completed successfully")
            return result
            
        except Exception as e:
            step.status = TaskStatus.FAILED
            step.end_time = datetime.now()
            step.error = str(e)
            
            self.logger.error(f"Step {step.step_id} failed: {e}")
            raise e
    
    def _select_agent_for_step(self, step: ExecutionStep) -> str:
        """Select appropriate agent for step execution"""
        
        agent_type = step.agent_type
        available_agents = self.available_agents.get(agent_type, [])
        
        if available_agents:
            # Simple selection - first available (in production, would consider load balancing)
            return available_agents[0]
        else:
            return f"Default{agent_type.title()}Agent"
    
    def _generate_mock_step_result(self, step: ExecutionStep) -> Dict[str, Any]:
        """Generate mock result for demonstration"""
        
        return {
            "step_id": step.step_id,
            "action": step.action,
            "status": "completed",
            "output": f"Mock output for {step.action}",
            "artifacts": [f"artifact_{step.step_id}.json"],
            "metrics": {
                "processing_time": 0.5,
                "success": True
            }
        }
    
    async def _check_runtime_budget(self, plan: ExecutionPlan) -> None:
        """Check budget constraints during execution"""
        
        current_cost = sum(step.actual_cost for step in plan.steps if step.actual_cost > 0)
        plan.budget_constraints.current_cost = current_cost
        
        if current_cost > plan.budget_constraints.max_cost:
            raise BudgetExceeded(
                "runtime_cost",
                plan.budget_constraints.max_cost,
                current_cost
            )
        
        # Check time constraints
        elapsed_time = datetime.now() - plan.budget_constraints.start_time
        if elapsed_time > plan.budget_constraints.max_execution_time:
            raise ToolTimeout(
                "plan_execution",
                plan.budget_constraints.max_execution_time.total_seconds()
            )
    
    async def _consolidate_results(
        self, 
        plan: ExecutionPlan, 
        execution_result: Dict[str, Any], 
        state: AiCanAgentState
    ) -> Dict[str, Any]:
        """Consolidate execution results into final output"""
        
        # Collect all artifacts
        all_artifacts = []
        for step in plan.steps:
            if step.result and "artifacts" in step.result:
                all_artifacts.extend(step.result["artifacts"])
        
        # Calculate final metrics
        total_actual_cost = sum(step.actual_cost for step in plan.steps)
        success_rate = plan.completed_steps / len(plan.steps) if plan.steps else 0.0
        
        consolidated_result = {
            "plan_execution_summary": {
                "plan_id": plan.plan_id,
                "total_steps": len(plan.steps),
                "completed_steps": plan.completed_steps,
                "failed_steps": plan.failed_steps,
                "success_rate": success_rate,
                "execution_strategy": plan.strategy.value
            },
            "artifacts": all_artifacts,
            "step_results": execution_result,
            "resource_usage": {
                "estimated_cost": plan.estimated_total_cost,
                "actual_cost": total_actual_cost,
                "cost_efficiency": plan.estimated_total_cost / max(total_actual_cost, 0.01),
                "execution_duration": (datetime.now() - plan.created_at).total_seconds()
            },
            "plan_metadata": {
                "complexity": plan.complexity.value,
                "created_at": plan.created_at.isoformat(),
                "tags": plan.tags
            }
        }
        
        # Update state with consolidated results
        state["artifacts"] = state.get("artifacts", {})
        state["artifacts"]["plan_execution"] = consolidated_result
        
        return consolidated_result
    
    def _update_performance_metrics(
        self, 
        plan: Optional[ExecutionPlan], 
        execution_time: float, 
        success: bool
    ) -> None:
        """Update coordinator performance metrics"""
        
        if success:
            self.performance_metrics["plans_completed"] += 1
            if plan:
                success_rate = plan.completed_steps / len(plan.steps) if plan.steps else 0.0
                self.performance_metrics["step_success_rate"] = (
                    (self.performance_metrics["step_success_rate"] * (self.performance_metrics["plans_completed"] - 1) + success_rate) 
                    / self.performance_metrics["plans_completed"]
                )
        else:
            self.performance_metrics["plans_failed"] += 1
    
    def _update_avg_planning_time(self, planning_time: float) -> None:
        """Update average planning time metric"""
        current_avg = self.performance_metrics["avg_planning_time"]
        plan_count = self.performance_metrics["plans_created"]
        
        self.performance_metrics["avg_planning_time"] = (
            (current_avg * (plan_count - 1) + planning_time) / plan_count
        )
    
    def _update_avg_execution_time(self, execution_time: float) -> None:
        """Update average execution time metric"""
        current_avg = self.performance_metrics["avg_execution_time"]
        completed_plans = self.performance_metrics["plans_completed"] + self.performance_metrics["plans_failed"]
        
        if completed_plans > 0:
            self.performance_metrics["avg_execution_time"] = (
                (current_avg * (completed_plans - 1) + execution_time) / completed_plans
            )
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get coordinator performance metrics"""
        return self.performance_metrics.copy()
    
    def get_execution_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent execution history"""
        recent_plans = self.execution_history[-limit:] if self.execution_history else []
        
        return [
            {
                "plan_id": plan.plan_id,
                "status": plan.status.value,
                "complexity": plan.complexity.value,
                "total_steps": len(plan.steps),
                "completed_steps": plan.completed_steps,
                "created_at": plan.created_at.isoformat(),
                "estimated_cost": plan.estimated_total_cost,
                "actual_cost": sum(step.actual_cost for step in plan.steps)
            }
            for plan in recent_plans
        ]


# Factory function
def create_plan_execute_coordinator() -> PlanAndExecuteCoordinator:
    """Create a Plan-and-Execute coordinator with default configuration"""
    return PlanAndExecuteCoordinator()


# Policy-driven coordinator selection
class CoordinatorSelector:
    """Policy-driven selector for choosing between coordination patterns"""
    
    def __init__(self):
        self.policy_selector = PolicySelectionCriteria()
        self.supervisor_coordinator = None  # Reference to supervisor
        self.plan_execute_coordinator = create_plan_execute_coordinator()
    
    async def select_coordinator(
        self, 
        task_description: str,
        context: Dict[str, Any] = None
    ) -> Tuple[str, BaseSpecializedAgent, str, float]:
        """Select optimal coordinator based on policy criteria"""
        
        # Estimate task complexity
        complexity = len(task_description.split("."))
        
        # Extract budget constraints from context
        budget_constraints = BudgetConstraints()
        if context and "budget" in context:
            budget_info = context["budget"]
            budget_constraints.max_cost = budget_info.get("max_cost", float('inf'))
            budget_constraints.max_latency = timedelta(
                minutes=budget_info.get("max_latency_minutes", 60)
            )
        
        # Get historical context
        historical_context = context.get("history", {}) if context else {}
        
        # Apply policy selection
        use_plan_execute, reasoning, confidence = self.policy_selector.should_use_plan_execute(
            task_description, complexity, budget_constraints, historical_context
        )
        
        if use_plan_execute:
            return (
                "plan_and_execute",
                self.plan_execute_coordinator,
                reasoning,
                confidence
            )
        else:
            # Would return supervisor coordinator
            return (
                "supervisor_worker",
                None,  # Supervisor would be injected
                reasoning,
                confidence
            )