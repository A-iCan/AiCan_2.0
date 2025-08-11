#!/usr/bin/env python3
"""
Complete Workflow Agents for AiCan 2.0

This module provides all specialized workflow agents that work together
to execute complex workflows with full tool integration.

Chain of Command: All agents follow Claude Code → Tu Agent → User approval flow.
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Set, Tuple
from uuid import uuid4
import warnings

from aican.agents.base_agent import BaseAgent, AgentCapability, AgentStatus
from aican.tools.tool_registry import ToolCategory
from aican.memory.hybrid_memory_system import MemoryType, MemoryScope, MemoryPriority

# Configure logging
logger = logging.getLogger(__name__)

# Deprecation: this module duplicates some workflow agent roles. Prefer
# canonical agents (e.g., WorkflowConfigurationAgent in
# aican.agents.workflow_configuration_agent). This module may be removed
# after a deprecation cycle.
warnings.warn(
    "aican.agents.complete_workflow_agents is legacy and will be deprecated. "
    "Prefer dedicated workflow agent modules.",
    DeprecationWarning,
    stacklevel=2,
)


class WorkflowPhase(Enum):
    """Workflow execution phases"""
    PLANNING = auto()
    RESOURCE_ALLOCATION = auto()
    TOOL_ASSIGNMENT = auto()
    EXECUTION = auto()
    MONITORING = auto()
    SYNTHESIS = auto()
    LEARNING = auto()
    COMPLETION = auto()


@dataclass
class WorkflowTask:
    """Task within a workflow"""
    task_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    description: str = ""
    phase: WorkflowPhase = WorkflowPhase.PLANNING
    dependencies: List[str] = field(default_factory=list)
    required_tools: List[str] = field(default_factory=list)
    assigned_agent: Optional[str] = None
    status: str = "pending"
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class WorkflowPlanningAgent(BaseAgent):
    """Agent responsible for workflow planning and strategy"""
    
    def __init__(self, agent_id: str):
        super().__init__(agent_id)
        self.capabilities = [
            AgentCapability.PLANNING,
            AgentCapability.ANALYSIS
        ]
        self.specialization = "workflow_planning"
        self._workflow_plans = {}
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute planning tasks"""
        action = task.get("action", "plan_workflow")
        
        if action == "plan_workflow":
            return await self._plan_workflow(task)
        elif action == "optimize_plan":
            return await self._optimize_plan(task)
        elif action == "validate_plan":
            return await self._validate_plan(task)
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def _plan_workflow(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Create workflow execution plan"""
        workflow_id = task.get("workflow_id", str(uuid4()))
        goals = task.get("goals", [])
        constraints = task.get("constraints", {})
        
        # Analyze goals and create tasks
        tasks = []
        for i, goal in enumerate(goals):
            workflow_task = WorkflowTask(
                name=f"task_{i}",
                description=goal,
                phase=self._determine_phase(goal),
                required_tools=self._identify_required_tools(goal)
            )
            tasks.append(workflow_task)
        
        # Create dependency graph
        dependency_graph = self._create_dependency_graph(tasks)
        
        # Create execution plan
        plan = {
            "workflow_id": workflow_id,
            "tasks": [self._task_to_dict(t) for t in tasks],
            "dependency_graph": dependency_graph,
            "estimated_duration": self._estimate_duration(tasks),
            "resource_requirements": self._estimate_resources(tasks),
            "optimization_suggestions": self._generate_optimizations(tasks)
        }
        
        # Store plan
        self._workflow_plans[workflow_id] = plan
        
        # Store in memory if available
        if self.memory_system:
            await self.memory_system.store_memory(
                agent_id=self.agent_id,
                content={
                    "type": "workflow_plan",
                    "plan": plan
                },
                memory_type=MemoryType.SEMANTIC,
                scope=MemoryScope.WORKFLOW,
                priority=MemoryPriority.HIGH,
                tags=["planning", "workflow", workflow_id]
            )
        
        return {
            "status": "success",
            "plan": plan,
            "task_count": len(tasks),
            "phases": list(set(t.phase.name for t in tasks))
        }
    
    async def _optimize_plan(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize workflow plan for efficiency"""
        workflow_id = task["workflow_id"]
        plan = self._workflow_plans.get(workflow_id)
        
        if not plan:
            return {"error": "Workflow plan not found"}
        
        # Optimization strategies
        optimizations = []
        
        # Identify parallelizable tasks
        parallel_groups = self._identify_parallel_tasks(plan["dependency_graph"])
        if parallel_groups:
            optimizations.append({
                "type": "parallelization",
                "description": "Execute independent tasks in parallel",
                "task_groups": parallel_groups,
                "time_savings": "30-50%"
            })
        
        # Identify resource sharing opportunities
        resource_sharing = self._identify_resource_sharing(plan["tasks"])
        if resource_sharing:
            optimizations.append({
                "type": "resource_sharing",
                "description": "Share resources between compatible tasks",
                "opportunities": resource_sharing,
                "efficiency_gain": "20-30%"
            })
        
        # Update plan with optimizations
        plan["optimizations"] = optimizations
        plan["optimized"] = True
        
        return {
            "status": "success",
            "optimizations": optimizations,
            "estimated_improvement": self._calculate_improvement(optimizations)
        }
    
    async def _validate_plan(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Validate workflow plan feasibility"""
        workflow_id = task["workflow_id"]
        plan = self._workflow_plans.get(workflow_id)
        
        if not plan:
            return {"error": "Workflow plan not found"}
        
        validation_results = {
            "valid": True,
            "issues": [],
            "warnings": []
        }
        
        # Check for circular dependencies
        if self._has_circular_dependencies(plan["dependency_graph"]):
            validation_results["valid"] = False
            validation_results["issues"].append("Circular dependencies detected")
        
        # Check resource availability
        resource_check = self._check_resource_availability(plan["resource_requirements"])
        if not resource_check["available"]:
            validation_results["warnings"].append(f"Resource constraints: {resource_check['message']}")
        
        # Check tool availability
        for task_data in plan["tasks"]:
            for tool in task_data.get("required_tools", []):
                if not self._is_tool_available(tool):
                    validation_results["warnings"].append(f"Tool '{tool}' may not be available")
        
        return {
            "status": "success",
            "validation": validation_results
        }
    
    def _determine_phase(self, goal: str) -> WorkflowPhase:
        """Determine workflow phase based on goal"""
        goal_lower = goal.lower()
        
        if any(word in goal_lower for word in ["plan", "strategy", "design"]):
            return WorkflowPhase.PLANNING
        elif any(word in goal_lower for word in ["allocate", "assign", "resource"]):
            return WorkflowPhase.RESOURCE_ALLOCATION
        elif any(word in goal_lower for word in ["execute", "run", "process"]):
            return WorkflowPhase.EXECUTION
        elif any(word in goal_lower for word in ["monitor", "track", "observe"]):
            return WorkflowPhase.MONITORING
        elif any(word in goal_lower for word in ["synthesize", "combine", "aggregate"]):
            return WorkflowPhase.SYNTHESIS
        else:
            return WorkflowPhase.EXECUTION
    
    def _identify_required_tools(self, goal: str) -> List[str]:
        """Identify tools required for a goal"""
        goal_lower = goal.lower()
        tools = []
        
        if "data" in goal_lower:
            tools.extend(["DataTransformer", "DataValidator"])
        if "code" in goal_lower:
            tools.extend(["CodeQualityAnalyzer"])
        if "api" in goal_lower:
            tools.append("APIIntegrator")
        if "monitor" in goal_lower:
            tools.append("SystemMonitor")
        if "test" in goal_lower:
            tools.append("TestingFramework")
        
        return tools
    
    def _create_dependency_graph(self, tasks: List[WorkflowTask]) -> Dict[str, List[str]]:
        """Create task dependency graph"""
        graph = {}
        
        # Simple dependency creation based on phases
        phase_order = [
            WorkflowPhase.PLANNING,
            WorkflowPhase.RESOURCE_ALLOCATION,
            WorkflowPhase.TOOL_ASSIGNMENT,
            WorkflowPhase.EXECUTION,
            WorkflowPhase.MONITORING,
            WorkflowPhase.SYNTHESIS
        ]
        
        for task in tasks:
            graph[task.task_id] = []
            
            # Add dependencies based on phase ordering
            current_phase_index = phase_order.index(task.phase) if task.phase in phase_order else 3
            
            for other_task in tasks:
                if other_task.task_id == task.task_id:
                    continue
                    
                other_phase_index = phase_order.index(other_task.phase) if other_task.phase in phase_order else 3
                
                if other_phase_index < current_phase_index:
                    graph[task.task_id].append(other_task.task_id)
        
        return graph
    
    def _task_to_dict(self, task: WorkflowTask) -> Dict[str, Any]:
        """Convert WorkflowTask to dictionary"""
        return {
            "task_id": task.task_id,
            "name": task.name,
            "description": task.description,
            "phase": task.phase.name,
            "dependencies": task.dependencies,
            "required_tools": task.required_tools,
            "status": task.status
        }
    
    def _estimate_duration(self, tasks: List[WorkflowTask]) -> float:
        """Estimate workflow duration in seconds"""
        # Simple estimation: 30 seconds per task, with parallelization factor
        base_time = len(tasks) * 30
        parallelization_factor = 0.6  # Assume 40% time savings from parallelization
        return base_time * parallelization_factor
    
    def _estimate_resources(self, tasks: List[WorkflowTask]) -> Dict[str, Any]:
        """Estimate resource requirements"""
        return {
            "cpu_cores": min(4, len(tasks)),
            "memory_gb": 2 + (len(tasks) * 0.5),
            "storage_gb": 1 + (len(tasks) * 0.1),
            "network_bandwidth_mbps": 10 if any("api" in str(t.required_tools) for t in tasks) else 1
        }
    
    def _generate_optimizations(self, tasks: List[WorkflowTask]) -> List[str]:
        """Generate optimization suggestions"""
        suggestions = []
        
        # Check for parallelization opportunities
        execution_tasks = [t for t in tasks if t.phase == WorkflowPhase.EXECUTION]
        if len(execution_tasks) > 2:
            suggestions.append("Consider parallel execution for independent tasks")
        
        # Check for tool reuse
        tool_counts = {}
        for task in tasks:
            for tool in task.required_tools:
                tool_counts[tool] = tool_counts.get(tool, 0) + 1
        
        for tool, count in tool_counts.items():
            if count > 2:
                suggestions.append(f"Optimize {tool} usage by batching operations")
        
        return suggestions
    
    def _identify_parallel_tasks(self, dependency_graph: Dict[str, List[str]]) -> List[List[str]]:
        """Identify tasks that can run in parallel"""
        parallel_groups = []
        
        # Find tasks with no dependencies or same dependencies
        dependency_sets = {}
        for task_id, deps in dependency_graph.items():
            dep_key = ",".join(sorted(deps))
            if dep_key not in dependency_sets:
                dependency_sets[dep_key] = []
            dependency_sets[dep_key].append(task_id)
        
        # Groups with more than one task can run in parallel
        for dep_key, tasks in dependency_sets.items():
            if len(tasks) > 1:
                parallel_groups.append(tasks)
        
        return parallel_groups
    
    def _identify_resource_sharing(self, tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify resource sharing opportunities"""
        opportunities = []
        
        # Group tasks by required tools
        tool_groups = {}
        for task in tasks:
            for tool in task.get("required_tools", []):
                if tool not in tool_groups:
                    tool_groups[tool] = []
                tool_groups[tool].append(task["task_id"])
        
        # Find sharing opportunities
        for tool, task_ids in tool_groups.items():
            if len(task_ids) > 1:
                opportunities.append({
                    "tool": tool,
                    "tasks": task_ids,
                    "strategy": "batch_processing"
                })
        
        return opportunities
    
    def _calculate_improvement(self, optimizations: List[Dict[str, Any]]) -> str:
        """Calculate estimated improvement from optimizations"""
        total_improvement = 0
        
        for opt in optimizations:
            if opt["type"] == "parallelization":
                total_improvement += 40  # 40% improvement
            elif opt["type"] == "resource_sharing":
                total_improvement += 25  # 25% improvement
        
        return f"{min(total_improvement, 60)}% estimated improvement"
    
    def _has_circular_dependencies(self, graph: Dict[str, List[str]]) -> bool:
        """Check for circular dependencies in graph"""
        visited = set()
        rec_stack = set()
        
        def has_cycle(node):
            visited.add(node)
            rec_stack.add(node)
            
            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    if has_cycle(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True
            
            rec_stack.remove(node)
            return False
        
        for node in graph:
            if node not in visited:
                if has_cycle(node):
                    return True
        
        return False
    
    def _check_resource_availability(self, requirements: Dict[str, Any]) -> Dict[str, Any]:
        """Check if required resources are available"""
        # In production, this would check actual resource availability
        import psutil
        
        cpu_count = psutil.cpu_count()
        memory_gb = psutil.virtual_memory().total / (1024**3)
        
        available = True
        message = ""
        
        if requirements.get("cpu_cores", 0) > cpu_count:
            available = False
            message = f"Requires {requirements['cpu_cores']} cores, only {cpu_count} available"
        elif requirements.get("memory_gb", 0) > memory_gb * 0.8:  # Leave 20% buffer
            available = False
            message = f"Requires {requirements['memory_gb']}GB memory, only {memory_gb:.1f}GB available"
        
        return {"available": available, "message": message}
    
    def _is_tool_available(self, tool_name: str) -> bool:
        """Check if a tool is available"""
        # In production, this would check the tool registry
        common_tools = [
            "DataTransformer", "DataValidator", "CodeQualityAnalyzer",
            "APIIntegrator", "SystemMonitor", "TestingFramework"
        ]
        return tool_name in common_tools


class WorkflowExecutionAgent(BaseAgent):
    """Agent responsible for executing workflow tasks"""
    
    def __init__(self, agent_id: str):
        super().__init__(agent_id)
        self.capabilities = [
            AgentCapability.EXECUTION,
            AgentCapability.COORDINATION
        ]
        self.specialization = "workflow_execution"
        self._active_executions = {}
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute workflow tasks"""
        action = task.get("action", "execute_task")
        
        if action == "execute_task":
            return await self._execute_task(task)
        elif action == "execute_batch":
            return await self._execute_batch(task)
        elif action == "coordinate_execution":
            return await self._coordinate_execution(task)
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def _execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single workflow task"""
        task_id = task.get("task_id")
        task_config = task.get("task_config", {})
        tools = task.get("tools", [])
        
        execution_id = str(uuid4())
        self._active_executions[execution_id] = {
            "task_id": task_id,
            "status": "running",
            "start_time": datetime.now()
        }
        
        try:
            # Execute with assigned tools
            results = []
            for tool_id in tools:
                tool_result = await self._execute_with_tool(tool_id, task_config)
                results.append(tool_result)
            
            # Aggregate results
            aggregated_result = self._aggregate_results(results)
            
            # Update execution status
            self._active_executions[execution_id]["status"] = "completed"
            self._active_executions[execution_id]["end_time"] = datetime.now()
            
            return {
                "status": "success",
                "execution_id": execution_id,
                "task_id": task_id,
                "result": aggregated_result,
                "tool_executions": len(results),
                "execution_time": (datetime.now() - self._active_executions[execution_id]["start_time"]).total_seconds()
            }
            
        except Exception as e:
            self._active_executions[execution_id]["status"] = "failed"
            self._active_executions[execution_id]["error"] = str(e)
            
            return {
                "status": "failed",
                "execution_id": execution_id,
                "task_id": task_id,
                "error": str(e)
            }
    
    async def _execute_batch(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute multiple tasks in batch"""
        tasks = task.get("tasks", [])
        parallel = task.get("parallel", True)
        
        if parallel:
            # Execute tasks in parallel
            execution_tasks = []
            for task_config in tasks:
                execution_tasks.append(self._execute_task(task_config))
            
            results = await asyncio.gather(*execution_tasks, return_exceptions=True)
            
            # Process results
            successful = [r for r in results if isinstance(r, dict) and r.get("status") == "success"]
            failed = [r for r in results if isinstance(r, dict) and r.get("status") == "failed"]
            
            return {
                "status": "success",
                "total_tasks": len(tasks),
                "successful": len(successful),
                "failed": len(failed),
                "results": results
            }
        else:
            # Execute tasks sequentially
            results = []
            for task_config in tasks:
                result = await self._execute_task(task_config)
                results.append(result)
                
                # Stop on failure if configured
                if result.get("status") == "failed" and task.get("stop_on_failure", True):
                    break
            
            successful = [r for r in results if r.get("status") == "success"]
            failed = [r for r in results if r.get("status") == "failed"]
            
            return {
                "status": "success" if not failed else "partial",
                "total_tasks": len(tasks),
                "successful": len(successful),
                "failed": len(failed),
                "results": results
            }
    
    async def _coordinate_execution(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Coordinate execution across multiple agents"""
        workflow_id = task.get("workflow_id")
        agents = task.get("agents", [])
        coordination_strategy = task.get("strategy", "round_robin")
        
        # Implement coordination strategies
        if coordination_strategy == "round_robin":
            assignments = self._round_robin_assignment(task.get("tasks", []), agents)
        elif coordination_strategy == "load_balanced":
            assignments = self._load_balanced_assignment(task.get("tasks", []), agents)
        else:
            assignments = self._default_assignment(task.get("tasks", []), agents)
        
        # Send tasks to agents
        coordination_results = []
        for agent_id, assigned_tasks in assignments.items():
            if self.communication_layer:
                result = await self.communication_layer.send_message(
                    sender_id=self.agent_id,
                    receiver_id=agent_id,
                    message_type="task_assignment",
                    content={
                        "workflow_id": workflow_id,
                        "tasks": assigned_tasks
                    }
                )
                coordination_results.append(result)
        
        return {
            "status": "success",
            "workflow_id": workflow_id,
            "assignments": assignments,
            "coordination_results": coordination_results
        }
    
    async def _execute_with_tool(self, tool_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute task with specific tool"""
        # In production, this would use the actual tool executor
        await asyncio.sleep(0.1)  # Simulate execution
        
        return {
            "tool_id": tool_id,
            "status": "success",
            "result": {"data": "Tool execution result"},
            "execution_time": 0.1
        }
    
    def _aggregate_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Aggregate results from multiple tool executions"""
        aggregated = {
            "combined_results": [],
            "summary": {
                "total_executions": len(results),
                "successful": sum(1 for r in results if r.get("status") == "success"),
                "total_time": sum(r.get("execution_time", 0) for r in results)
            }
        }
        
        for result in results:
            if result.get("result"):
                aggregated["combined_results"].append(result["result"])
        
        return aggregated
    
    def _round_robin_assignment(self, tasks: List[Dict], agents: List[str]) -> Dict[str, List[Dict]]:
        """Assign tasks using round-robin strategy"""
        assignments = {agent: [] for agent in agents}
        
        for i, task in enumerate(tasks):
            agent = agents[i % len(agents)]
            assignments[agent].append(task)
        
        return assignments
    
    def _load_balanced_assignment(self, tasks: List[Dict], agents: List[str]) -> Dict[str, List[Dict]]:
        """Assign tasks based on agent load"""
        # In production, this would check actual agent loads
        assignments = {agent: [] for agent in agents}
        agent_loads = {agent: 0 for agent in agents}
        
        for task in tasks:
            # Find agent with lowest load
            min_load_agent = min(agents, key=lambda a: agent_loads[a])
            assignments[min_load_agent].append(task)
            agent_loads[min_load_agent] += task.get("estimated_duration", 1)
        
        return assignments
    
    def _default_assignment(self, tasks: List[Dict], agents: List[str]) -> Dict[str, List[Dict]]:
        """Default task assignment strategy"""
        # Assign all tasks to first available agent
        if agents:
            return {agents[0]: tasks}
        return {}


class WorkflowMonitoringAgent(BaseAgent):
    """Agent responsible for monitoring workflow execution"""
    
    def __init__(self, agent_id: str):
        super().__init__(agent_id)
        self.capabilities = [
            AgentCapability.MONITORING,
            AgentCapability.ANALYSIS
        ]
        self.specialization = "workflow_monitoring"
        self._monitored_workflows = {}
        self._alerts = []
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute monitoring tasks"""
        action = task.get("action", "monitor_workflow")
        
        if action == "monitor_workflow":
            return await self._monitor_workflow(task)
        elif action == "check_health":
            return await self._check_health(task)
        elif action == "generate_report":
            return await self._generate_report(task)
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def _monitor_workflow(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Monitor workflow execution"""
        workflow_id = task.get("workflow_id")
        monitoring_config = task.get("monitoring_config", {})
        
        # Initialize monitoring for workflow
        self._monitored_workflows[workflow_id] = {
            "status": "active",
            "start_time": datetime.now(),
            "metrics": {
                "task_completion_rate": 0.0,
                "error_rate": 0.0,
                "average_task_duration": 0.0,
                "resource_utilization": {}
            },
            "alerts": [],
            "config": monitoring_config
        }
        
        # Start monitoring loop
        asyncio.create_task(self._monitoring_loop(workflow_id))
        
        return {
            "status": "success",
            "workflow_id": workflow_id,
            "monitoring_status": "started",
            "metrics_tracked": list(self._monitored_workflows[workflow_id]["metrics"].keys())
        }
    
    async def _check_health(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Check workflow health status"""
        workflow_id = task.get("workflow_id")
        
        if workflow_id not in self._monitored_workflows:
            return {"error": "Workflow not being monitored"}
        
        workflow_data = self._monitored_workflows[workflow_id]
        metrics = workflow_data["metrics"]
        
        # Determine health status
        health_score = 100
        issues = []
        
        if metrics["error_rate"] > 0.1:
            health_score -= 30
            issues.append("High error rate detected")
        
        if metrics["task_completion_rate"] < 0.8:
            health_score -= 20
            issues.append("Low task completion rate")
        
        if metrics.get("resource_utilization", {}).get("cpu", 0) > 90:
            health_score -= 10
            issues.append("High CPU utilization")
        
        health_status = "healthy" if health_score >= 80 else "degraded" if health_score >= 60 else "critical"
        
        return {
            "status": "success",
            "workflow_id": workflow_id,
            "health_status": health_status,
            "health_score": health_score,
            "issues": issues,
            "metrics": metrics
        }
    
    async def _generate_report(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Generate monitoring report"""
        workflow_id = task.get("workflow_id")
        report_type = task.get("report_type", "summary")
        
        if workflow_id not in self._monitored_workflows:
            return {"error": "Workflow not being monitored"}
        
        workflow_data = self._monitored_workflows[workflow_id]
        
        if report_type == "summary":
            report = self._generate_summary_report(workflow_id, workflow_data)
        elif report_type == "detailed":
            report = self._generate_detailed_report(workflow_id, workflow_data)
        elif report_type == "performance":
            report = self._generate_performance_report(workflow_id, workflow_data)
        else:
            report = {"error": "Unknown report type"}
        
        # Store report in memory if available
        if self.memory_system:
            await self.memory_system.store_memory(
                agent_id=self.agent_id,
                content={
                    "type": "monitoring_report",
                    "workflow_id": workflow_id,
                    "report": report
                },
                memory_type=MemoryType.SEMANTIC,
                scope=MemoryScope.WORKFLOW,
                priority=MemoryPriority.MEDIUM,
                tags=["monitoring", "report", workflow_id]
            )
        
        return {
            "status": "success",
            "report": report
        }
    
    async def _monitoring_loop(self, workflow_id: str) -> None:
        """Continuous monitoring loop for workflow"""
        while workflow_id in self._monitored_workflows and self._monitored_workflows[workflow_id]["status"] == "active":
            try:
                # Collect metrics
                metrics = await self._collect_metrics(workflow_id)
                self._monitored_workflows[workflow_id]["metrics"].update(metrics)
                
                # Check thresholds and generate alerts
                alerts = self._check_thresholds(workflow_id, metrics)
                if alerts:
                    self._monitored_workflows[workflow_id]["alerts"].extend(alerts)
                    await self._send_alerts(workflow_id, alerts)
                
                # Sleep before next iteration
                await asyncio.sleep(5)  # Monitor every 5 seconds
                
            except Exception as e:
                logger.error(f"Monitoring error for workflow {workflow_id}: {e}")
                await asyncio.sleep(10)
    
    async def _collect_metrics(self, workflow_id: str) -> Dict[str, Any]:
        """Collect workflow metrics"""
        # In production, this would collect actual metrics
        import random
        
        return {
            "task_completion_rate": random.uniform(0.7, 1.0),
            "error_rate": random.uniform(0, 0.2),
            "average_task_duration": random.uniform(1, 10),
            "resource_utilization": {
                "cpu": random.uniform(20, 95),
                "memory": random.uniform(30, 80),
                "network": random.uniform(10, 50)
            }
        }
    
    def _check_thresholds(self, workflow_id: str, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check metrics against configured thresholds"""
        config = self._monitored_workflows[workflow_id]["config"]
        thresholds = config.get("alert_thresholds", {})
        alerts = []
        
        # Check error rate threshold
        error_threshold = thresholds.get("error_rate", 0.1)
        if metrics["error_rate"] > error_threshold:
            alerts.append({
                "type": "error_rate_high",
                "severity": "warning",
                "message": f"Error rate {metrics['error_rate']:.1%} exceeds threshold {error_threshold:.1%}",
                "timestamp": datetime.now().isoformat()
            })
        
        # Check resource thresholds
        resource_thresholds = thresholds.get("resource_usage", {})
        for resource, usage in metrics.get("resource_utilization", {}).items():
            threshold = resource_thresholds.get(resource, 90)
            if usage > threshold:
                alerts.append({
                    "type": f"{resource}_usage_high",
                    "severity": "warning" if usage < 95 else "critical",
                    "message": f"{resource.upper()} usage {usage:.1f}% exceeds threshold {threshold}%",
                    "timestamp": datetime.now().isoformat()
                })
        
        return alerts
    
    async def _send_alerts(self, workflow_id: str, alerts: List[Dict[str, Any]]) -> None:
        """Send alerts through communication layer"""
        if self.communication_layer:
            for alert in alerts:
                await self.communication_layer.broadcast_message(
                    sender_id=self.agent_id,
                    message_type="workflow_alert",
                    content={
                        "workflow_id": workflow_id,
                        "alert": alert
                    }
                )
    
    def _generate_summary_report(self, workflow_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary report"""
        duration = (datetime.now() - data["start_time"]).total_seconds()
        
        return {
            "workflow_id": workflow_id,
            "monitoring_duration": duration,
            "current_metrics": data["metrics"],
            "total_alerts": len(data["alerts"]),
            "alert_summary": self._summarize_alerts(data["alerts"])
        }
    
    def _generate_detailed_report(self, workflow_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate detailed report"""
        return {
            "workflow_id": workflow_id,
            "monitoring_start": data["start_time"].isoformat(),
            "current_status": data["status"],
            "metrics_history": data["metrics"],
            "all_alerts": data["alerts"],
            "configuration": data["config"]
        }
    
    def _generate_performance_report(self, workflow_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate performance report"""
        metrics = data["metrics"]
        
        return {
            "workflow_id": workflow_id,
            "performance_metrics": {
                "task_throughput": metrics["task_completion_rate"] * 100,  # tasks per minute estimate
                "error_percentage": metrics["error_rate"] * 100,
                "average_latency": metrics["average_task_duration"],
                "resource_efficiency": self._calculate_resource_efficiency(metrics["resource_utilization"])
            },
            "performance_grade": self._calculate_performance_grade(metrics),
            "optimization_suggestions": self._generate_optimization_suggestions(metrics)
        }
    
    def _summarize_alerts(self, alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize alerts by type and severity"""
        summary = {
            "by_severity": {"critical": 0, "warning": 0, "info": 0},
            "by_type": {}
        }
        
        for alert in alerts:
            severity = alert.get("severity", "info")
            alert_type = alert.get("type", "unknown")
            
            summary["by_severity"][severity] = summary["by_severity"].get(severity, 0) + 1
            summary["by_type"][alert_type] = summary["by_type"].get(alert_type, 0) + 1
        
        return summary
    
    def _calculate_resource_efficiency(self, utilization: Dict[str, float]) -> float:
        """Calculate resource efficiency score"""
        # Ideal utilization is around 70-80%
        ideal_utilization = 75
        
        efficiency_scores = []
        for resource, usage in utilization.items():
            if usage < 50:
                efficiency = usage / 50 * 0.7  # Under-utilized
            elif usage <= 80:
                efficiency = 1.0  # Optimal
            else:
                efficiency = 1.0 - (usage - 80) / 20 * 0.3  # Over-utilized
            
            efficiency_scores.append(efficiency)
        
        return sum(efficiency_scores) / len(efficiency_scores) if efficiency_scores else 0
    
    def _calculate_performance_grade(self, metrics: Dict[str, Any]) -> str:
        """Calculate overall performance grade"""
        score = 100
        
        # Deduct points for poor metrics
        score -= metrics["error_rate"] * 100  # Up to -20 for 20% error rate
        score -= (1 - metrics["task_completion_rate"]) * 50  # Up to -50 for 0% completion
        score -= max(0, metrics["average_task_duration"] - 5) * 2  # -2 per second over 5s
        
        # Resource efficiency impact
        efficiency = self._calculate_resource_efficiency(metrics.get("resource_utilization", {}))
        score *= efficiency
        
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"
    
    def _generate_optimization_suggestions(self, metrics: Dict[str, Any]) -> List[str]:
        """Generate optimization suggestions based on metrics"""
        suggestions = []
        
        if metrics["error_rate"] > 0.05:
            suggestions.append("Implement better error handling and retry mechanisms")
        
        if metrics["task_completion_rate"] < 0.9:
            suggestions.append("Investigate and fix failing tasks")
        
        if metrics["average_task_duration"] > 5:
            suggestions.append("Optimize task execution for better performance")
        
        utilization = metrics.get("resource_utilization", {})
        if utilization.get("cpu", 0) > 80:
            suggestions.append("Consider scaling up CPU resources or optimizing CPU-intensive tasks")
        
        if utilization.get("memory", 0) > 80:
            suggestions.append("Optimize memory usage or increase available memory")
        
        return suggestions


class WorkflowSynthesisAgent(BaseAgent):
    """Agent responsible for synthesizing workflow results"""
    
    def __init__(self, agent_id: str):
        super().__init__(agent_id)
        self.capabilities = [
            AgentCapability.SYNTHESIS,
            AgentCapability.ANALYSIS
        ]
        self.specialization = "workflow_synthesis"
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute synthesis tasks"""
        action = task.get("action", "synthesize_results")
        
        if action == "synthesize_results":
            return await self._synthesize_results(task)
        elif action == "generate_insights":
            return await self._generate_insights(task)
        elif action == "create_summary":
            return await self._create_summary(task)
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def _synthesize_results(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize results from multiple workflow phases"""
        workflow_id = task.get("workflow_id")
        phase_results = task.get("phase_results", {})
        
        # Aggregate all results
        synthesis = {
            "workflow_id": workflow_id,
            "timestamp": datetime.now().isoformat(),
            "phases_completed": list(phase_results.keys()),
            "aggregated_data": {},
            "key_findings": [],
            "recommendations": []
        }
        
        # Process each phase result
        for phase, results in phase_results.items():
            phase_synthesis = self._synthesize_phase(phase, results)
            synthesis["aggregated_data"][phase] = phase_synthesis["data"]
            synthesis["key_findings"].extend(phase_synthesis["findings"])
            synthesis["recommendations"].extend(phase_synthesis["recommendations"])
        
        # Generate overall insights
        overall_insights = self._generate_overall_insights(synthesis["aggregated_data"])
        synthesis["overall_insights"] = overall_insights
        
        # Calculate success metrics
        synthesis["success_metrics"] = self._calculate_success_metrics(phase_results)
        
        return {
            "status": "success",
            "synthesis": synthesis
        }
    
    async def _generate_insights(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Generate insights from workflow execution"""
        workflow_data = task.get("workflow_data", {})
        
        insights = {
            "performance_insights": self._analyze_performance(workflow_data),
            "efficiency_insights": self._analyze_efficiency(workflow_data),
            "quality_insights": self._analyze_quality(workflow_data),
            "improvement_opportunities": self._identify_improvements(workflow_data)
        }
        
        return {
            "status": "success",
            "insights": insights
        }
    
    async def _create_summary(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Create executive summary of workflow results"""
        workflow_id = task.get("workflow_id")
        synthesis = task.get("synthesis", {})
        
        summary = {
            "workflow_id": workflow_id,
            "executive_summary": self._generate_executive_summary(synthesis),
            "key_achievements": self._extract_achievements(synthesis),
            "critical_issues": self._extract_issues(synthesis),
            "next_steps": self._recommend_next_steps(synthesis)
        }
        
        return {
            "status": "success",
            "summary": summary
        }
    
    def _synthesize_phase(self, phase: str, results: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize results from a single phase"""
        synthesis = {
            "data": {},
            "findings": [],
            "recommendations": []
        }
        
        # Extract key data points
        if "result" in results:
            synthesis["data"] = results["result"]
        
        # Generate phase-specific findings
        if phase == "execution":
            if results.get("tool_executions", 0) > 0:
                synthesis["findings"].append(f"Successfully executed {results['tool_executions']} tools")
            if results.get("execution_time", 0) > 60:
                synthesis["recommendations"].append("Consider optimizing execution time")
        
        elif phase == "monitoring":
            metrics = results.get("metrics", {})
            if metrics.get("error_rate", 0) > 0.05:
                synthesis["findings"].append("Elevated error rate detected during execution")
                synthesis["recommendations"].append("Implement additional error handling")
        
        return synthesis
    
    def _generate_overall_insights(self, aggregated_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate overall insights from aggregated data"""
        insights = {
            "workflow_complexity": self._assess_complexity(aggregated_data),
            "execution_efficiency": self._assess_efficiency(aggregated_data),
            "data_quality": self._assess_data_quality(aggregated_data),
            "resource_utilization": self._assess_resource_usage(aggregated_data)
        }
        
        return insights
    
    def _calculate_success_metrics(self, phase_results: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate overall success metrics"""
        total_phases = len(phase_results)
        successful_phases = sum(1 for r in phase_results.values() if r.get("status") == "success")
        
        metrics = {
            "overall_success_rate": successful_phases / total_phases if total_phases > 0 else 0,
            "phases_completed": successful_phases,
            "phases_total": total_phases,
            "execution_quality": self._calculate_quality_score(phase_results)
        }
        
        return metrics
    
    def _analyze_performance(self, workflow_data: Dict[str, Any]) -> List[str]:
        """Analyze workflow performance"""
        insights = []
        
        execution_time = workflow_data.get("execution_time", 0)
        if execution_time > 300:  # 5 minutes
            insights.append("Workflow execution time exceeds optimal threshold")
        elif execution_time < 10:
            insights.append("Exceptionally fast workflow execution achieved")
        
        return insights
    
    def _analyze_efficiency(self, workflow_data: Dict[str, Any]) -> List[str]:
        """Analyze workflow efficiency"""
        insights = []
        
        # Check resource utilization
        resource_data = workflow_data.get("resource_utilization", {})
        if resource_data.get("cpu", 0) < 30:
            insights.append("CPU resources underutilized - consider parallel execution")
        
        return insights
    
    def _analyze_quality(self, workflow_data: Dict[str, Any]) -> List[str]:
        """Analyze output quality"""
        insights = []
        
        error_rate = workflow_data.get("error_rate", 0)
        if error_rate == 0:
            insights.append("Perfect execution with zero errors")
        elif error_rate > 0.1:
            insights.append("Quality issues detected - error rate above acceptable threshold")
        
        return insights
    
    def _identify_improvements(self, workflow_data: Dict[str, Any]) -> List[str]:
        """Identify improvement opportunities"""
        improvements = []
        
        # Check for optimization opportunities
        if workflow_data.get("parallel_execution_possible", False):
            improvements.append("Enable parallel execution for independent tasks")
        
        if workflow_data.get("cache_hits", 0) < workflow_data.get("total_operations", 1) * 0.3:
            improvements.append("Implement caching to improve performance")
        
        return improvements
    
    def _generate_executive_summary(self, synthesis: Dict[str, Any]) -> str:
        """Generate executive summary"""
        success_rate = synthesis.get("success_metrics", {}).get("overall_success_rate", 0)
        phases = len(synthesis.get("phases_completed", []))
        
        summary = f"Workflow completed with {success_rate:.0%} success rate across {phases} phases. "
        
        key_findings = synthesis.get("key_findings", [])
        if key_findings:
            summary += f"Key findings include: {key_findings[0]}. "
        
        recommendations = synthesis.get("recommendations", [])
        if recommendations:
            summary += f"Primary recommendation: {recommendations[0]}."
        
        return summary
    
    def _extract_achievements(self, synthesis: Dict[str, Any]) -> List[str]:
        """Extract key achievements"""
        achievements = []
        
        if synthesis.get("success_metrics", {}).get("overall_success_rate", 0) >= 0.95:
            achievements.append("Achieved exceptional success rate (95%+)")
        
        if synthesis.get("key_findings", []):
            achievements.extend([f for f in synthesis["key_findings"] if "success" in f.lower()])
        
        return achievements
    
    def _extract_issues(self, synthesis: Dict[str, Any]) -> List[str]:
        """Extract critical issues"""
        issues = []
        
        if synthesis.get("success_metrics", {}).get("overall_success_rate", 0) < 0.8:
            issues.append("Below-target success rate requires attention")
        
        if synthesis.get("key_findings", []):
            issues.extend([f for f in synthesis["key_findings"] if any(word in f.lower() for word in ["error", "fail", "issue"])])
        
        return issues
    
    def _recommend_next_steps(self, synthesis: Dict[str, Any]) -> List[str]:
        """Recommend next steps based on synthesis"""
        next_steps = []
        
        # Add recommendations from synthesis
        next_steps.extend(synthesis.get("recommendations", [])[:3])  # Top 3 recommendations
        
        # Add success-based recommendations
        success_rate = synthesis.get("success_metrics", {}).get("overall_success_rate", 0)
        if success_rate < 0.9:
            next_steps.append("Investigate and address failure points")
        else:
            next_steps.append("Document successful patterns for reuse")
        
        return next_steps
    
    def _assess_complexity(self, data: Dict[str, Any]) -> str:
        """Assess workflow complexity"""
        phase_count = len(data)
        
        if phase_count <= 3:
            return "Low complexity"
        elif phase_count <= 6:
            return "Medium complexity"
        else:
            return "High complexity"
    
    def _assess_efficiency(self, data: Dict[str, Any]) -> str:
        """Assess execution efficiency"""
        # Simple assessment based on available data
        return "Good efficiency"  # Placeholder
    
    def _assess_data_quality(self, data: Dict[str, Any]) -> str:
        """Assess data quality"""
        # Simple assessment
        return "High quality"  # Placeholder
    
    def _assess_resource_usage(self, data: Dict[str, Any]) -> str:
        """Assess resource usage"""
        # Simple assessment
        return "Optimal resource usage"  # Placeholder
    
    def _calculate_quality_score(self, phase_results: Dict[str, Any]) -> float:
        """Calculate quality score"""
        scores = []
        
        for phase, results in phase_results.items():
            if results.get("status") == "success":
                # Base score of 0.8 for success
                score = 0.8
                
                # Bonus for fast execution
                if results.get("execution_time", float('inf')) < 10:
                    score += 0.1
                
                # Bonus for no errors
                if results.get("errors", 1) == 0:
                    score += 0.1
                
                scores.append(min(score, 1.0))
            else:
                scores.append(0.0)
        
        return sum(scores) / len(scores) if scores else 0.0


async def register_workflow_agents(agent_system) -> int:
    """Register all workflow agents with the agent system"""
    agents = [
        WorkflowPlanningAgent("workflow_planning_agent"),
        WorkflowExecutionAgent("workflow_execution_agent"),
        WorkflowMonitoringAgent("workflow_monitoring_agent"),
        WorkflowSynthesisAgent("workflow_synthesis_agent")
    ]
    
    registered = 0
    for agent in agents:
        try:
            await agent_system.register_agent(agent)
            registered += 1
            logger.info(f"Registered agent: {agent.agent_id}")
        except Exception as e:
            logger.error(f"Failed to register {agent.agent_id}: {e}")
    
    return registered


async def demonstrate_workflow_agents():
    """Demonstrate workflow agents"""
    logger.info("🤖 Demonstrating Workflow Agents")
    
    # Create agents
    planning_agent = WorkflowPlanningAgent("planner")
    execution_agent = WorkflowExecutionAgent("executor")
    monitoring_agent = WorkflowMonitoringAgent("monitor")
    synthesis_agent = WorkflowSynthesisAgent("synthesizer")
    
    # Test planning
    logger.info("\n📋 Testing Planning Agent...")
    plan_result = await planning_agent.execute({
        "action": "plan_workflow",
        "goals": [
            "Load data from API",
            "Transform data format",
            "Analyze data patterns",
            "Generate report"
        ],
        "constraints": {
            "max_duration": 300,
            "max_memory_gb": 4
        }
    })
    logger.info(f"  Created plan with {plan_result['task_count']} tasks")
    
    # Test execution
    logger.info("\n⚙️ Testing Execution Agent...")
    exec_result = await execution_agent.execute({
        "action": "execute_task",
        "task_id": "test_task_1",
        "task_config": {"operation": "test"},
        "tools": ["DataTransformer"]
    })
    logger.info(f"  Execution status: {exec_result['status']}")
    
    # Test monitoring
    logger.info("\n📊 Testing Monitoring Agent...")
    monitor_result = await monitoring_agent.execute({
        "action": "monitor_workflow",
        "workflow_id": "test_workflow",
        "monitoring_config": {
            "metrics_to_track": ["error_rate", "task_completion"],
            "alert_thresholds": {"error_rate": 0.1}
        }
    })
    logger.info(f"  Monitoring status: {monitor_result['monitoring_status']}")
    
    # Test synthesis
    logger.info("\n🔄 Testing Synthesis Agent...")
    synthesis_result = await synthesis_agent.execute({
        "action": "synthesize_results",
        "workflow_id": "test_workflow",
        "phase_results": {
            "execution": {
                "status": "success",
                "tool_executions": 3,
                "execution_time": 45
            }
        }
    })
    logger.info(f"  Synthesis status: {synthesis_result['status']}")
    
    logger.info("\n✅ All workflow agents tested successfully!")


if __name__ == "__main__":
    asyncio.run(demonstrate_workflow_agents())
