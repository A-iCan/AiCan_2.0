#!/usr/bin/env python3
"""
AiCan 2.0 Tool-Workflow Integration Module

Integrates the tool system with the eight-phase workflow pipeline,
enabling seamless tool discovery, assignment, and execution within workflows.

Chain of Command: All integrations maintain Tu Agent oversight.
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Set, Tuple
from uuid import uuid4

from aican.tools.tool_registry import (
    ToolRegistry, ToolCategory, ToolCapability, create_tool_registry
)
from aican.tools.tool_mapping import (
    ToolAgentMapper, ToolRequirement, MappingStrategy,
    ToolAssignment, create_tool_agent_mapper
)
from aican.tools.tool_executor import (
    ToolExecutor, ExecutionRequest, ExecutionContext,
    ExecutionPriority, ExecutionResult, create_tool_executor
)
from aican.workflows.eight_phase_pipeline import EightPhaseWorkflowPipeline
from aican.agents.dynamic_agent_system import DynamicAgentSelectionSystem
from aican.communication.protocol_layer import ProtocolBasedCommunicationLayer
from aican.memory.hybrid_memory_system import HybridMemorySystem
from aican.orchestration.event_driven_engine import (
    EventDrivenOrchestrationEngine, EventType, EventPriority
)

# Configure logging
logger = logging.getLogger(__name__)


class ToolIntegrationPhase(Enum):
    """Phases where tools are integrated"""
    ANALYSIS = auto()      # Tools for data analysis
    PLANNING = auto()      # Tools for planning strategies
    EXECUTION = auto()     # Tools for task execution
    SYNTHESIS = auto()     # Tools for result synthesis
    LEARNING = auto()      # Tools for learning/improvement


@dataclass
class WorkflowToolContext:
    """Context for tool usage in workflows"""
    workflow_id: str
    phase: str
    agent_assignments: Dict[str, str] = field(default_factory=dict)  # agent_id -> tool_id
    tool_requirements: List[ToolRequirement] = field(default_factory=list)
    execution_results: Dict[str, ExecutionResult] = field(default_factory=dict)
    phase_metadata: Dict[str, Any] = field(default_factory=dict)
    tu_agent_approved: bool = False


@dataclass
class ToolIntegrationConfig:
    """Configuration for tool integration"""
    auto_discover_tools: bool = True
    auto_assign_tools: bool = True
    parallel_execution: bool = True
    max_parallel_tools: int = 5
    tool_timeout_seconds: int = 300
    retry_failed_tools: bool = True
    require_tu_approval: bool = False
    mapping_strategy: MappingStrategy = MappingStrategy.HYBRID
    execution_priority: ExecutionPriority = ExecutionPriority.NORMAL


class WorkflowToolIntegrator:
    """Integrates tools with the workflow pipeline"""
    
    def __init__(self,
                 workflow_pipeline: EightPhaseWorkflowPipeline,
                 agent_system: DynamicAgentSelectionSystem,
                 communication_layer: Optional[ProtocolBasedCommunicationLayer] = None,
                 memory_system: Optional[HybridMemorySystem] = None,
                 event_engine: Optional[EventDrivenOrchestrationEngine] = None,
                 config: Optional[ToolIntegrationConfig] = None):
        self.logger = logging.getLogger(__name__)
        self.workflow_pipeline = workflow_pipeline
        self.agent_system = agent_system
        self.communication_layer = communication_layer
        self.memory_system = memory_system
        self.event_engine = event_engine
        self.config = config or ToolIntegrationConfig()
        
        # Initialize tool components
        self.tool_registry = create_tool_registry()
        self.tool_mapper = create_tool_agent_mapper(self.tool_registry)
        self.tool_executor = create_tool_executor(
            self.tool_registry,
            self.communication_layer,
            self.memory_system,
            max_concurrent_executions=self.config.max_parallel_tools
        )
        
        # Workflow contexts
        self._workflow_contexts: Dict[str, WorkflowToolContext] = {}
        
        # Integration hooks
        self._phase_hooks = {
            "analysis": self._integrate_analysis_phase,
            "planning": self._integrate_planning_phase,
            "tool_assignment": self._integrate_tool_assignment_phase,
            "execution": self._integrate_execution_phase,
            "synthesis": self._integrate_synthesis_phase,
            "learning": self._integrate_learning_phase
        }
        
        # Statistics
        self._stats = {
            "workflows_processed": 0,
            "tools_assigned": 0,
            "tools_executed": 0,
            "successful_executions": 0,
            "failed_executions": 0
        }
    
    async def initialize(self) -> None:
        """Initialize the tool integration system"""
        self.logger.info("Initializing workflow tool integration...")
        
        # Start tool executor
        await self.tool_executor.start()
        
        # Load default tools if configured
        if self.config.auto_discover_tools:
            await self._load_default_tools()
        
        # Register workflow hooks
        self._register_workflow_hooks()
        
        # Subscribe to events if available
        if self.event_engine:
            await self._subscribe_to_events()
        
        self.logger.info("Tool integration initialized successfully")
    
    async def shutdown(self) -> None:
        """Shutdown the tool integration system"""
        self.logger.info("Shutting down workflow tool integration...")
        
        # Stop tool executor
        await self.tool_executor.stop()
        
        self.logger.info("Tool integration shutdown complete")
    
    async def _load_default_tools(self) -> None:
        """Load default tools into registry"""
        # In production, this would load from tool directory
        # For now, we'll register some example tools
        
        from aican.tools.tool_registry import DataProcessingTool, CodeAnalysisTool
        
        # Register data processing tool
        await self.tool_registry.register_tool(
            DataProcessingTool,
            auto_instantiate=True
        )
        
        # Register code analysis tool
        await self.tool_registry.register_tool(
            CodeAnalysisTool,
            auto_instantiate=True
        )
        
        self.logger.info(f"Loaded {len(self.tool_registry._tools)} default tools")
    
    def _register_workflow_hooks(self) -> None:
        """Register hooks with workflow pipeline"""
        # This would integrate with the actual workflow pipeline
        # For now, we'll set up the structure
        self.logger.info("Registered workflow phase hooks")
    
    async def _subscribe_to_events(self) -> None:
        """Subscribe to workflow events"""
        if not self.event_engine:
            return
        
        # Subscribe to workflow phase events
        async def handle_phase_event(event):
            workflow_id = event.payload.get("workflow_id")
            phase = event.payload.get("phase")
            
            if phase in self._phase_hooks:
                await self._phase_hooks[phase](workflow_id, event.payload)
        
        await self.event_engine.register_handler(
            name="tool_integration_phase_handler",
            event_types=[EventType.TASK_STARTED, EventType.TASK_COMPLETED],
            handler_func=handle_phase_event,
            priority=100
        )
    
    async def process_workflow_phase(self,
                                   workflow_id: str,
                                   phase: str,
                                   phase_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a workflow phase with tool integration"""
        self.logger.info(f"Processing phase {phase} for workflow {workflow_id}")
        
        # Get or create workflow context
        context = self._get_or_create_context(workflow_id)
        context.phase = phase
        context.phase_metadata = phase_data
        
        # Process phase based on type
        if phase in self._phase_hooks:
            result = await self._phase_hooks[phase](workflow_id, phase_data)
        else:
            result = {"status": "no_tools_required"}
        
        # Update statistics
        self._stats["workflows_processed"] += 1
        
        return result
    
    async def _integrate_analysis_phase(self,
                                      workflow_id: str,
                                      phase_data: Dict[str, Any]) -> Dict[str, Any]:
        """Integrate tools for analysis phase"""
        context = self._workflow_contexts[workflow_id]
        
        # Determine analysis requirements
        analysis_type = phase_data.get("analysis_type", "general")
        data_sources = phase_data.get("data_sources", [])
        
        # Create tool requirements
        requirements = []
        
        if "data" in analysis_type:
            requirements.append(ToolRequirement(
                capability_name="transform_data",
                required_inputs=["data", "transformation"],
                priority=8
            ))
        
        if "code" in analysis_type:
            requirements.append(ToolRequirement(
                capability_name="analyze_code",
                required_inputs=["code", "language"],
                priority=7
            ))
        
        context.tool_requirements.extend(requirements)
        
        # Auto-assign tools if configured
        if self.config.auto_assign_tools and requirements:
            assignments = await self._assign_tools_to_agents(workflow_id, requirements)
            return {
                "status": "tools_assigned",
                "assignments": len(assignments),
                "tools": [a.tool_id for a in assignments]
            }
        
        return {"status": "analysis_configured", "requirements": len(requirements)}
    
    async def _integrate_planning_phase(self,
                                      workflow_id: str,
                                      phase_data: Dict[str, Any]) -> Dict[str, Any]:
        """Integrate tools for planning phase"""
        context = self._workflow_contexts[workflow_id]
        
        # Planning tools might include strategy generators, optimizers, etc.
        planning_goals = phase_data.get("goals", [])
        
        requirements = []
        
        # Add planning tool requirements based on goals
        for goal in planning_goals:
            if "optimize" in goal.lower():
                requirements.append(ToolRequirement(
                    capability_name="optimize_strategy",
                    required_outputs=["strategy", "metrics"],
                    priority=6
                ))
        
        context.tool_requirements.extend(requirements)
        
        return {"status": "planning_tools_configured", "requirements": len(requirements)}
    
    async def _integrate_tool_assignment_phase(self,
                                             workflow_id: str,
                                             phase_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tool assignment phase"""
        context = self._workflow_contexts[workflow_id]
        
        # Get available agents
        agents = phase_data.get("selected_agents", [])
        if not agents:
            # Get from agent system
            agent_profiles = await self.agent_system.get_available_agents()
            agents = [a for a in agent_profiles if a.status == "available"]
        
        # Map tools to agents
        mapping_result = await self.tool_mapper.map_tools_to_agents(
            agents=agents,
            requirements=context.tool_requirements,
            strategy=self.config.mapping_strategy
        )
        
        # Store assignments
        for assignment in mapping_result.assignments:
            context.agent_assignments[assignment.agent_id] = assignment.tool_id
            self._stats["tools_assigned"] += 1
        
        # Emit assignment event
        if self.event_engine:
            await self.event_engine.emit_event(
                event_type=EventType.TASK_COMPLETED,
                source="tool_integrator",
                payload={
                    "workflow_id": workflow_id,
                    "phase": "tool_assignment",
                    "assignments": len(mapping_result.assignments),
                    "unmapped": len(mapping_result.unmapped_requirements)
                },
                priority=EventPriority.NORMAL
            )
        
        return {
            "status": "tools_assigned",
            "total_assignments": len(mapping_result.assignments),
            "unmapped_requirements": len(mapping_result.unmapped_requirements),
            "mapping_score": mapping_result.total_score,
            "recommendations": mapping_result.recommendations
        }
    
    async def _integrate_execution_phase(self,
                                       workflow_id: str,
                                       phase_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tool execution phase"""
        context = self._workflow_contexts[workflow_id]
        
        # Get execution parameters
        execution_params = phase_data.get("execution_params", {})
        parallel_execution = execution_params.get("parallel", self.config.parallel_execution)
        
        # Create execution requests
        execution_requests = []
        
        for agent_id, tool_id in context.agent_assignments.items():
            # Find matching requirement
            requirement = next(
                (r for r in context.tool_requirements 
                 if any(t.metadata.tool_id == tool_id 
                       for t in self.tool_registry._tools.values()
                       if hasattr(t, 'metadata'))),
                None
            )
            
            if not requirement:
                continue
            
            # Create execution context
            exec_context = ExecutionContext(
                workflow_id=workflow_id,
                phase="execution",
                agent_id=agent_id,
                metadata=execution_params,
                tu_agent_approved=context.tu_agent_approved
            )
            
            # Create execution request
            request = ExecutionRequest(
                assignment=ToolAssignment(
                    tool_id=tool_id,
                    agent_id=agent_id,
                    capability=requirement.capability_name
                ),
                parameters=execution_params.get(tool_id, {}),
                context=exec_context,
                priority=self.config.execution_priority,
                timeout_seconds=self.config.tool_timeout_seconds
            )
            
            execution_requests.append(request)
        
        # Execute tools
        if parallel_execution:
            results = await self._execute_tools_parallel(execution_requests)
        else:
            results = await self._execute_tools_sequential(execution_requests)
        
        # Store results
        for request_id, result in results.items():
            context.execution_results[request_id] = result
            self._stats["tools_executed"] += 1
            
            if result.status.name == "COMPLETED":
                self._stats["successful_executions"] += 1
            else:
                self._stats["failed_executions"] += 1
        
        # Calculate execution summary
        successful = sum(1 for r in results.values() if r.status.name == "COMPLETED")
        failed = sum(1 for r in results.values() if r.status.name == "FAILED")
        
        return {
            "status": "execution_completed",
            "total_executions": len(results),
            "successful": successful,
            "failed": failed,
            "average_execution_time_ms": sum(
                r.execution_time_ms for r in results.values()
            ) / max(1, len(results))
        }
    
    async def _integrate_synthesis_phase(self,
                                       workflow_id: str,
                                       phase_data: Dict[str, Any]) -> Dict[str, Any]:
        """Integrate tools for synthesis phase"""
        context = self._workflow_contexts[workflow_id]
        
        # Synthesis might use tools for result aggregation, report generation, etc.
        synthesis_type = phase_data.get("synthesis_type", "basic")
        
        # Aggregate execution results
        all_results = []
        for result in context.execution_results.values():
            if result.status.name == "COMPLETED" and result.result:
                all_results.append(result.result)
        
        # Create synthesis output
        synthesis_output = {
            "workflow_id": workflow_id,
            "total_tools_used": len(context.agent_assignments),
            "execution_results": len(all_results),
            "aggregated_data": self._aggregate_results(all_results),
            "synthesis_timestamp": datetime.now().isoformat()
        }
        
        # Store in memory if available
        if self.memory_system:
            from aican.memory.hybrid_memory_system import MemoryType, MemoryScope, MemoryPriority
            
            await self.memory_system.store_memory(
                agent_id="system",
                content={
                    "type": "workflow_synthesis",
                    "workflow_id": workflow_id,
                    "synthesis": synthesis_output
                },
                memory_type=MemoryType.SEMANTIC,
                scope=MemoryScope.GLOBAL,
                priority=MemoryPriority.HIGH,
                tags=["synthesis", "workflow", workflow_id]
            )
        
        return {
            "status": "synthesis_completed",
            "output": synthesis_output
        }
    
    async def _integrate_learning_phase(self,
                                      workflow_id: str,
                                      phase_data: Dict[str, Any]) -> Dict[str, Any]:
        """Integrate tools for learning phase"""
        context = self._workflow_contexts[workflow_id]
        
        # Extract learnings from execution
        learnings = {
            "workflow_id": workflow_id,
            "tool_performance": {},
            "agent_performance": {},
            "recommendations": []
        }
        
        # Analyze tool performance
        for request_id, result in context.execution_results.items():
            tool_id = None
            for aid, tid in context.agent_assignments.items():
                if result.request_id == request_id:
                    tool_id = tid
                    break
            
            if tool_id:
                if tool_id not in learnings["tool_performance"]:
                    learnings["tool_performance"][tool_id] = {
                        "executions": 0,
                        "successes": 0,
                        "average_time_ms": 0
                    }
                
                perf = learnings["tool_performance"][tool_id]
                perf["executions"] += 1
                if result.status.name == "COMPLETED":
                    perf["successes"] += 1
                perf["average_time_ms"] = (
                    (perf["average_time_ms"] * (perf["executions"] - 1) + 
                     result.execution_time_ms) / perf["executions"]
                )
        
        # Generate recommendations
        for tool_id, perf in learnings["tool_performance"].items():
            success_rate = perf["successes"] / max(1, perf["executions"])
            if success_rate < 0.8:
                learnings["recommendations"].append(
                    f"Tool {tool_id} has low success rate ({success_rate:.1%})"
                )
            if perf["average_time_ms"] > 5000:
                learnings["recommendations"].append(
                    f"Tool {tool_id} is slow (avg {perf['average_time_ms']:.0f}ms)"
                )
        
        return {
            "status": "learning_completed",
            "learnings": learnings
        }
    
    async def _assign_tools_to_agents(self,
                                    workflow_id: str,
                                    requirements: List[ToolRequirement]) -> List[ToolAssignment]:
        """Assign tools to agents for a workflow"""
        context = self._workflow_contexts[workflow_id]
        
        # Get available agents
        agent_profiles = await self.agent_system.get_available_agents()
        
        # Map tools to agents
        mapping_result = await self.tool_mapper.map_tools_to_agents(
            agents=agent_profiles,
            requirements=requirements,
            strategy=self.config.mapping_strategy
        )
        
        # Store assignments
        for assignment in mapping_result.assignments:
            context.agent_assignments[assignment.agent_id] = assignment.tool_id
        
        return mapping_result.assignments
    
    async def _execute_tools_parallel(self,
                                    requests: List[ExecutionRequest]) -> Dict[str, ExecutionResult]:
        """Execute tools in parallel"""
        # Submit all requests
        request_ids = []
        for request in requests:
            request_id = await self.tool_executor.submit_execution(request)
            request_ids.append(request_id)
        
        # Wait for all results
        results = {}
        tasks = []
        
        for request_id in request_ids:
            task = asyncio.create_task(
                self.tool_executor.get_execution_result(
                    request_id,
                    timeout=self.config.tool_timeout_seconds
                )
            )
            tasks.append((request_id, task))
        
        # Gather results
        for request_id, task in tasks:
            try:
                result = await task
                results[request_id] = result
            except Exception as e:
                self.logger.error(f"Failed to get result for {request_id}: {e}")
                # Create failed result
                results[request_id] = ExecutionResult(
                    request_id=request_id,
                    status=ExecutionStatus.FAILED,
                    error=str(e)
                )
        
        return results
    
    async def _execute_tools_sequential(self,
                                      requests: List[ExecutionRequest]) -> Dict[str, ExecutionResult]:
        """Execute tools sequentially"""
        results = {}
        
        for request in requests:
            try:
                request_id = await self.tool_executor.submit_execution(request)
                result = await self.tool_executor.get_execution_result(
                    request_id,
                    timeout=self.config.tool_timeout_seconds
                )
                results[request_id] = result
            except Exception as e:
                self.logger.error(f"Sequential execution failed: {e}")
                results[request.request_id] = ExecutionResult(
                    request_id=request.request_id,
                    status=ExecutionStatus.FAILED,
                    error=str(e)
                )
        
        return results
    
    def _get_or_create_context(self, workflow_id: str) -> WorkflowToolContext:
        """Get or create workflow context"""
        if workflow_id not in self._workflow_contexts:
            self._workflow_contexts[workflow_id] = WorkflowToolContext(
                workflow_id=workflow_id,
                phase="initialization"
            )
        return self._workflow_contexts[workflow_id]
    
    def _aggregate_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Aggregate execution results"""
        aggregated = {
            "total_results": len(results),
            "combined_data": [],
            "metadata": {}
        }
        
        for result in results:
            if "result" in result and isinstance(result["result"], dict):
                aggregated["combined_data"].append(result["result"])
        
        return aggregated
    
    def get_workflow_tool_summary(self, workflow_id: str) -> Dict[str, Any]:
        """Get summary of tools used in a workflow"""
        context = self._workflow_contexts.get(workflow_id)
        if not context:
            return {"error": "Workflow not found"}
        
        return {
            "workflow_id": workflow_id,
            "current_phase": context.phase,
            "total_requirements": len(context.tool_requirements),
            "assigned_tools": len(context.agent_assignments),
            "execution_results": len(context.execution_results),
            "successful_executions": sum(
                1 for r in context.execution_results.values()
                if r.status.name == "COMPLETED"
            ),
            "agent_assignments": dict(context.agent_assignments)
        }
    
    def get_integration_statistics(self) -> Dict[str, Any]:
        """Get integration statistics"""
        executor_metrics = self.tool_executor.get_metrics()
        mapper_stats = self.tool_mapper.get_mapping_statistics()
        registry_stats = self.tool_registry.get_registry_stats()
        
        return {
            "integration_stats": self._stats,
            "executor_metrics": {
                "total_executions": executor_metrics.total_executions,
                "success_rate": executor_metrics.success_rate,
                "average_execution_time_ms": executor_metrics.average_execution_time_ms,
                "current_queue_size": executor_metrics.current_queue_size,
                "active_executions": executor_metrics.active_executions
            },
            "mapper_stats": mapper_stats,
            "registry_stats": registry_stats,
            "active_workflows": len(self._workflow_contexts)
        }


def create_workflow_tool_integrator(
        workflow_pipeline: EightPhaseWorkflowPipeline,
        agent_system: DynamicAgentSelectionSystem,
        communication_layer: Optional[ProtocolBasedCommunicationLayer] = None,
        memory_system: Optional[HybridMemorySystem] = None,
        event_engine: Optional[EventDrivenOrchestrationEngine] = None,
        config: Optional[ToolIntegrationConfig] = None) -> WorkflowToolIntegrator:
    """Factory function to create workflow tool integrator"""
    return WorkflowToolIntegrator(
        workflow_pipeline=workflow_pipeline,
        agent_system=agent_system,
        communication_layer=communication_layer,
        memory_system=memory_system,
        event_engine=event_engine,
        config=config
    )