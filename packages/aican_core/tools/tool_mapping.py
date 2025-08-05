#!/usr/bin/env python3
"""
AiCan 2.0 Tool-Agent Capability Mapping System

Maps tool capabilities to agent requirements, enabling intelligent tool selection
and assignment during workflow execution.

Chain of Command: All mappings respect Tu Agent oversight requirements.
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
    ToolRegistry, BaseTool, ToolCategory, ToolCapability,
    ToolExecutionMode, ResourceRequirement
)
from aican.agents.dynamic_agent_system import AgentType, AgentProfile

# Configure logging
logger = logging.getLogger(__name__)


class MappingStrategy(Enum):
    """Strategies for mapping tools to agents"""
    CAPABILITY_MATCH = auto()      # Match based on capabilities
    RESOURCE_OPTIMIZATION = auto()  # Optimize for resource usage
    PERFORMANCE_BASED = auto()      # Based on historical performance
    LOAD_BALANCED = auto()         # Distribute load evenly
    PRIORITY_BASED = auto()        # Based on task priority
    HYBRID = auto()                # Combination of strategies


class CompatibilityLevel(Enum):
    """Level of compatibility between tool and agent"""
    PERFECT = 5      # Exact match of requirements
    HIGH = 4         # Most requirements met
    MEDIUM = 3       # Basic requirements met
    LOW = 2          # Minimal compatibility
    INCOMPATIBLE = 1 # Cannot use together


@dataclass
class ToolRequirement:
    """Requirements for a tool in a workflow"""
    capability_name: str
    required_inputs: List[str] = field(default_factory=list)
    required_outputs: List[str] = field(default_factory=list)
    resource_constraints: List[ResourceRequirement] = field(default_factory=list)
    execution_mode: Optional[ToolExecutionMode] = None
    timeout_seconds: Optional[int] = None
    priority: int = 5  # 1-10, higher is more important
    optional: bool = False
    alternatives: List[str] = field(default_factory=list)


@dataclass
class ToolAssignment:
    """Assignment of a tool to an agent"""
    assignment_id: str = field(default_factory=lambda: str(uuid4()))
    tool_id: str = ""
    agent_id: str = ""
    capability: str = ""
    compatibility_score: float = 0.0
    compatibility_level: CompatibilityLevel = CompatibilityLevel.MEDIUM
    resource_allocation: Dict[str, float] = field(default_factory=dict)
    estimated_duration_ms: int = 1000
    priority: int = 5
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "pending"
    execution_result: Optional[Dict[str, Any]] = None


@dataclass
class MappingResult:
    """Result of tool-agent mapping"""
    assignments: List[ToolAssignment] = field(default_factory=list)
    unmapped_requirements: List[ToolRequirement] = field(default_factory=list)
    total_score: float = 0.0
    strategy_used: MappingStrategy = MappingStrategy.CAPABILITY_MATCH
    mapping_time_ms: float = 0.0
    recommendations: List[str] = field(default_factory=list)


class ToolAgentMapper:
    """Maps tools to agents based on capabilities and requirements"""
    
    def __init__(self, tool_registry: ToolRegistry):
        self.logger = logging.getLogger(__name__)
        self.tool_registry = tool_registry
        self._mapping_cache: Dict[str, MappingResult] = {}
        self._performance_history: List[Dict[str, Any]] = []
        self._strategy_weights = {
            MappingStrategy.CAPABILITY_MATCH: 0.4,
            MappingStrategy.RESOURCE_OPTIMIZATION: 0.2,
            MappingStrategy.PERFORMANCE_BASED: 0.2,
            MappingStrategy.LOAD_BALANCED: 0.1,
            MappingStrategy.PRIORITY_BASED: 0.1
        }
        self._compatibility_thresholds = {
            CompatibilityLevel.PERFECT: 0.95,
            CompatibilityLevel.HIGH: 0.8,
            CompatibilityLevel.MEDIUM: 0.6,
            CompatibilityLevel.LOW: 0.4,
            CompatibilityLevel.INCOMPATIBLE: 0.0
        }
    
    async def map_tools_to_agents(self,
                                agents: List[AgentProfile],
                                requirements: List[ToolRequirement],
                                strategy: MappingStrategy = MappingStrategy.HYBRID) -> MappingResult:
        """Map tools to agents based on requirements and strategy"""
        start_time = datetime.now()
        
        self.logger.info(f"Mapping {len(requirements)} tool requirements to {len(agents)} agents")
        
        # Use cached result if available
        cache_key = self._generate_cache_key(agents, requirements, strategy)
        if cache_key in self._mapping_cache:
            cached_result = self._mapping_cache[cache_key]
            self.logger.info("Using cached mapping result")
            return cached_result
        
        # Perform mapping based on strategy
        if strategy == MappingStrategy.HYBRID:
            result = await self._hybrid_mapping(agents, requirements)
        elif strategy == MappingStrategy.CAPABILITY_MATCH:
            result = await self._capability_based_mapping(agents, requirements)
        elif strategy == MappingStrategy.RESOURCE_OPTIMIZATION:
            result = await self._resource_optimized_mapping(agents, requirements)
        elif strategy == MappingStrategy.PERFORMANCE_BASED:
            result = await self._performance_based_mapping(agents, requirements)
        elif strategy == MappingStrategy.LOAD_BALANCED:
            result = await self._load_balanced_mapping(agents, requirements)
        elif strategy == MappingStrategy.PRIORITY_BASED:
            result = await self._priority_based_mapping(agents, requirements)
        else:
            result = await self._capability_based_mapping(agents, requirements)
        
        # Calculate mapping time
        mapping_time = (datetime.now() - start_time).total_seconds() * 1000
        result.mapping_time_ms = mapping_time
        result.strategy_used = strategy
        
        # Generate recommendations
        result.recommendations = self._generate_recommendations(result, agents, requirements)
        
        # Cache result
        self._mapping_cache[cache_key] = result
        
        # Record mapping for performance tracking
        self._record_mapping(result, agents, requirements)
        
        self.logger.info(f"Mapping completed in {mapping_time:.2f}ms with {len(result.assignments)} assignments")
        
        return result
    
    async def _hybrid_mapping(self,
                            agents: List[AgentProfile],
                            requirements: List[ToolRequirement]) -> MappingResult:
        """Hybrid mapping using multiple strategies with weights"""
        # Get results from each strategy
        strategy_results = {}
        
        for strategy in [s for s in MappingStrategy if s != MappingStrategy.HYBRID]:
            if strategy == MappingStrategy.CAPABILITY_MATCH:
                strategy_results[strategy] = await self._capability_based_mapping(agents, requirements)
            elif strategy == MappingStrategy.RESOURCE_OPTIMIZATION:
                strategy_results[strategy] = await self._resource_optimized_mapping(agents, requirements)
            elif strategy == MappingStrategy.PERFORMANCE_BASED:
                strategy_results[strategy] = await self._performance_based_mapping(agents, requirements)
            elif strategy == MappingStrategy.LOAD_BALANCED:
                strategy_results[strategy] = await self._load_balanced_mapping(agents, requirements)
            elif strategy == MappingStrategy.PRIORITY_BASED:
                strategy_results[strategy] = await self._priority_based_mapping(agents, requirements)
        
        # Combine results based on weights
        combined_assignments = []
        requirement_scores = {}
        
        for requirement in requirements:
            best_assignment = None
            best_score = 0.0
            
            for strategy, result in strategy_results.items():
                weight = self._strategy_weights.get(strategy, 0.1)
                
                for assignment in result.assignments:
                    if assignment.capability == requirement.capability_name:
                        weighted_score = assignment.compatibility_score * weight
                        
                        if weighted_score > best_score:
                            best_score = weighted_score
                            best_assignment = assignment
            
            if best_assignment:
                combined_assignments.append(best_assignment)
                requirement_scores[requirement.capability_name] = best_score
        
        # Handle unmapped requirements
        mapped_capabilities = {a.capability for a in combined_assignments}
        unmapped = [r for r in requirements if r.capability_name not in mapped_capabilities]
        
        result = MappingResult(
            assignments=combined_assignments,
            unmapped_requirements=unmapped,
            total_score=sum(requirement_scores.values()) / max(1, len(requirements))
        )
        
        return result
    
    async def _capability_based_mapping(self,
                                      agents: List[AgentProfile],
                                      requirements: List[ToolRequirement]) -> MappingResult:
        """Map based on capability matching"""
        assignments = []
        unmapped = []
        
        # Sort requirements by priority
        sorted_requirements = sorted(requirements, key=lambda r: r.priority, reverse=True)
        
        # Track assigned tools to avoid duplication
        assigned_tools = set()
        
        for requirement in sorted_requirements:
            best_assignment = None
            best_score = 0.0
            
            # Find matching tools
            capability_req = {
                "capability_name": requirement.capability_name,
                "required_inputs": requirement.required_inputs,
                "required_outputs": requirement.required_outputs,
                "excluded_resources": requirement.resource_constraints
            }
            
            matching_tools = await self.tool_registry.find_tools_by_capability(
                capability_req, min_score=0.4
            )
            
            for tool, tool_score in matching_tools:
                if tool.metadata.tool_id in assigned_tools:
                    continue
                
                # Find best agent for this tool
                for agent in agents:
                    # Calculate compatibility
                    compatibility = self._calculate_compatibility(
                        agent, tool, requirement
                    )
                    
                    if compatibility > best_score:
                        best_score = compatibility
                        best_assignment = ToolAssignment(
                            tool_id=tool.metadata.tool_id,
                            agent_id=agent.agent_id,
                            capability=requirement.capability_name,
                            compatibility_score=compatibility,
                            compatibility_level=self._get_compatibility_level(compatibility),
                            priority=requirement.priority,
                            estimated_duration_ms=tool.metadata.capabilities[0].estimated_duration_ms
                        )
            
            if best_assignment and best_score >= 0.4:
                assignments.append(best_assignment)
                assigned_tools.add(best_assignment.tool_id)
            else:
                unmapped.append(requirement)
        
        return MappingResult(
            assignments=assignments,
            unmapped_requirements=unmapped,
            total_score=sum(a.compatibility_score for a in assignments) / max(1, len(requirements))
        )
    
    async def _resource_optimized_mapping(self,
                                        agents: List[AgentProfile],
                                        requirements: List[ToolRequirement]) -> MappingResult:
        """Map to optimize resource usage"""
        assignments = []
        unmapped = []
        
        # Calculate current resource usage for each agent
        agent_resources = {
            agent.agent_id: agent.resource_usage if hasattr(agent, 'resource_usage') else {
                'cpu': agent.current_load * 0.5,
                'memory': agent.current_load * 0.5
            }
            for agent in agents
        }
        
        for requirement in requirements:
            best_assignment = None
            min_resource_impact = float('inf')
            
            # Find matching tools
            matching_tools = await self.tool_registry.find_tools_by_capability(
                {"capability_name": requirement.capability_name}, min_score=0.4
            )
            
            for tool, _ in matching_tools:
                # Calculate resource requirements
                resource_needs = self._calculate_resource_needs(tool, requirement)
                
                # Find agent with best resource availability
                for agent in agents:
                    current_load = agent_resources[agent.agent_id]
                    
                    # Check if agent can handle the load
                    can_handle = all(
                        current_load.get(res, 0) + need <= agent.resource_limits.get(res, 1.0)
                        for res, need in resource_needs.items()
                    )
                    
                    if can_handle:
                        resource_impact = sum(resource_needs.values())
                        
                        if resource_impact < min_resource_impact:
                            min_resource_impact = resource_impact
                            best_assignment = ToolAssignment(
                                tool_id=tool.metadata.tool_id,
                                agent_id=agent.agent_id,
                                capability=requirement.capability_name,
                                compatibility_score=0.8,  # Base score for resource fit
                                resource_allocation=resource_needs,
                                priority=requirement.priority
                            )
            
            if best_assignment:
                assignments.append(best_assignment)
                # Update agent resource usage
                for res, need in best_assignment.resource_allocation.items():
                    agent_resources[best_assignment.agent_id][res] = (
                        agent_resources[best_assignment.agent_id].get(res, 0) + need
                    )
            else:
                unmapped.append(requirement)
        
        return MappingResult(
            assignments=assignments,
            unmapped_requirements=unmapped,
            total_score=len(assignments) / max(1, len(requirements))
        )
    
    async def _performance_based_mapping(self,
                                       agents: List[AgentProfile],
                                       requirements: List[ToolRequirement]) -> MappingResult:
        """Map based on historical performance"""
        assignments = []
        unmapped = []
        
        # Get performance metrics
        performance_metrics = self._get_performance_metrics()
        
        for requirement in requirements:
            best_assignment = None
            best_performance = 0.0
            
            matching_tools = await self.tool_registry.find_tools_by_capability(
                {"capability_name": requirement.capability_name}, min_score=0.4
            )
            
            for tool, _ in matching_tools:
                for agent in agents:
                    # Look up historical performance
                    perf_key = f"{agent.agent_id}:{tool.metadata.tool_id}"
                    performance = performance_metrics.get(perf_key, {
                        "success_rate": 0.5,
                        "average_time_ms": tool.metadata.average_execution_time_ms
                    })
                    
                    # Calculate performance score
                    perf_score = (
                        performance["success_rate"] * 0.7 +
                        (1.0 - min(performance["average_time_ms"] / 10000, 1.0)) * 0.3
                    )
                    
                    if perf_score > best_performance:
                        best_performance = perf_score
                        best_assignment = ToolAssignment(
                            tool_id=tool.metadata.tool_id,
                            agent_id=agent.agent_id,
                            capability=requirement.capability_name,
                            compatibility_score=perf_score,
                            priority=requirement.priority,
                            estimated_duration_ms=int(performance["average_time_ms"])
                        )
            
            if best_assignment:
                assignments.append(best_assignment)
            else:
                unmapped.append(requirement)
        
        return MappingResult(
            assignments=assignments,
            unmapped_requirements=unmapped,
            total_score=sum(a.compatibility_score for a in assignments) / max(1, len(requirements))
        )
    
    async def _load_balanced_mapping(self,
                                   agents: List[AgentProfile],
                                   requirements: List[ToolRequirement]) -> MappingResult:
        """Map to balance load across agents"""
        assignments = []
        unmapped = []
        
        # Track assignments per agent
        agent_load = {agent.agent_id: 0 for agent in agents}
        
        for requirement in requirements:
            best_assignment = None
            min_load_agent = None
            min_load = float('inf')
            
            # Find agent with minimum load
            for agent in agents:
                if agent_load[agent.agent_id] < min_load:
                    min_load = agent_load[agent.agent_id]
                    min_load_agent = agent
            
            if min_load_agent:
                # Find compatible tool
                matching_tools = await self.tool_registry.find_tools_by_capability(
                    {"capability_name": requirement.capability_name}, min_score=0.4
                )
                
                if matching_tools:
                    tool, score = matching_tools[0]
                    best_assignment = ToolAssignment(
                        tool_id=tool.metadata.tool_id,
                        agent_id=min_load_agent.agent_id,
                        capability=requirement.capability_name,
                        compatibility_score=score,
                        priority=requirement.priority
                    )
                    
                    assignments.append(best_assignment)
                    agent_load[min_load_agent.agent_id] += 1
                else:
                    unmapped.append(requirement)
            else:
                unmapped.append(requirement)
        
        return MappingResult(
            assignments=assignments,
            unmapped_requirements=unmapped,
            total_score=len(assignments) / max(1, len(requirements))
        )
    
    async def _priority_based_mapping(self,
                                    agents: List[AgentProfile],
                                    requirements: List[ToolRequirement]) -> MappingResult:
        """Map based on requirement priorities"""
        assignments = []
        unmapped = []
        
        # Sort by priority
        sorted_requirements = sorted(requirements, key=lambda r: r.priority, reverse=True)
        
        # Track best agents for high-priority tasks
        high_perf_agents = sorted(agents, key=lambda a: getattr(a, 'performance_score', a.average_success_rate * 100), reverse=True)
        
        for i, requirement in enumerate(sorted_requirements):
            # Assign better agents to higher priority tasks
            agent_pool = high_perf_agents[:max(1, len(agents) // 2)] if i < len(requirements) // 3 else agents
            
            best_assignment = None
            best_score = 0.0
            
            matching_tools = await self.tool_registry.find_tools_by_capability(
                {"capability_name": requirement.capability_name}, min_score=0.4
            )
            
            for tool, tool_score in matching_tools:
                for agent in agent_pool:
                    compatibility = self._calculate_compatibility(agent, tool, requirement)
                    
                    # Boost score for high-priority tasks on high-performance agents
                    agent_perf = getattr(agent, 'performance_score', agent.average_success_rate * 100)
                    priority_boost = (requirement.priority / 10.0) * (agent_perf / 100.0)
                    adjusted_score = compatibility + priority_boost * 0.2
                    
                    if adjusted_score > best_score:
                        best_score = adjusted_score
                        best_assignment = ToolAssignment(
                            tool_id=tool.metadata.tool_id,
                            agent_id=agent.agent_id,
                            capability=requirement.capability_name,
                            compatibility_score=adjusted_score,
                            priority=requirement.priority
                        )
            
            if best_assignment:
                assignments.append(best_assignment)
            else:
                unmapped.append(requirement)
        
        return MappingResult(
            assignments=assignments,
            unmapped_requirements=unmapped,
            total_score=sum(a.compatibility_score for a in assignments) / max(1, len(requirements))
        )
    
    def _calculate_compatibility(self,
                               agent: AgentProfile,
                               tool: BaseTool,
                               requirement: ToolRequirement) -> float:
        """Calculate compatibility between agent, tool, and requirement"""
        score = 0.0
        
        # Check capability match
        agent_caps = set(agent.capabilities.keys()) if isinstance(agent.capabilities, dict) else set(agent.capabilities)
        tool_caps = set(cap.name for cap in tool.metadata.capabilities)
        
        if requirement.capability_name in agent_caps and requirement.capability_name in tool_caps:
            score += 0.4
        elif requirement.capability_name in tool_caps:
            score += 0.2
        
        # Check resource compatibility
        resource_needs = self._calculate_resource_needs(tool, requirement)
        agent_resource_usage = agent.resource_usage if hasattr(agent, 'resource_usage') else {}
        can_handle = all(
            agent_resource_usage.get(res, 0) + need <= agent.resource_limits.get(res, 1.0)
            for res, need in resource_needs.items()
        )
        
        if can_handle:
            score += 0.3
        
        # Check execution mode compatibility
        if requirement.execution_mode:
            if tool.metadata.execution_mode == requirement.execution_mode:
                score += 0.2
        else:
            score += 0.1
        
        # Factor in agent performance
        # Use average_success_rate if performance_score is not available
        performance = getattr(agent, 'performance_score', agent.average_success_rate * 100)
        score += (performance / 100.0) * 0.1
        
        return min(score, 1.0)
    
    def _calculate_resource_needs(self,
                                tool: BaseTool,
                                requirement: ToolRequirement) -> Dict[str, float]:
        """Calculate resource needs for tool execution"""
        needs = {}
        
        # Base resource requirements from tool
        for cap in tool.metadata.capabilities:
            for res_req in cap.resource_requirements:
                if res_req == ResourceRequirement.CPU_INTENSIVE:
                    needs["cpu"] = needs.get("cpu", 0) + 0.3
                elif res_req == ResourceRequirement.MEMORY_INTENSIVE:
                    needs["memory"] = needs.get("memory", 0) + 0.4
                elif res_req == ResourceRequirement.IO_INTENSIVE:
                    needs["io"] = needs.get("io", 0) + 0.3
                elif res_req == ResourceRequirement.NETWORK_INTENSIVE:
                    needs["network"] = needs.get("network", 0) + 0.3
                elif res_req == ResourceRequirement.GPU_REQUIRED:
                    needs["gpu"] = needs.get("gpu", 0) + 0.5
                elif res_req == ResourceRequirement.MINIMAL:
                    needs["cpu"] = needs.get("cpu", 0) + 0.1
                    needs["memory"] = needs.get("memory", 0) + 0.1
        
        # Adjust based on requirement priority
        priority_factor = requirement.priority / 10.0
        for res in needs:
            needs[res] *= (1.0 + priority_factor * 0.2)
        
        return needs
    
    def _get_compatibility_level(self, score: float) -> CompatibilityLevel:
        """Get compatibility level from score"""
        for level, threshold in sorted(
            self._compatibility_thresholds.items(),
            key=lambda x: x[1],
            reverse=True
        ):
            if score >= threshold:
                return level
        return CompatibilityLevel.INCOMPATIBLE
    
    def _generate_cache_key(self,
                          agents: List[AgentProfile],
                          requirements: List[ToolRequirement],
                          strategy: MappingStrategy) -> str:
        """Generate cache key for mapping"""
        agent_ids = sorted([a.agent_id for a in agents])
        req_names = sorted([r.capability_name for r in requirements])
        return f"{':'.join(agent_ids)}|{':'.join(req_names)}|{strategy.name}"
    
    def _generate_recommendations(self,
                                result: MappingResult,
                                agents: List[AgentProfile],
                                requirements: List[ToolRequirement]) -> List[str]:
        """Generate recommendations based on mapping results"""
        recommendations = []
        
        # Check for unmapped requirements
        if result.unmapped_requirements:
            unmapped_names = [r.capability_name for r in result.unmapped_requirements]
            recommendations.append(
                f"Unable to map {len(result.unmapped_requirements)} requirements: {', '.join(unmapped_names)}"
            )
            recommendations.append("Consider adding more tools or agents with required capabilities")
        
        # Check for low compatibility assignments
        low_compat = [a for a in result.assignments if a.compatibility_level == CompatibilityLevel.LOW]
        if low_compat:
            recommendations.append(
                f"{len(low_compat)} assignments have low compatibility - consider alternatives"
            )
        
        # Check for overloaded agents
        agent_load = {}
        for assignment in result.assignments:
            agent_load[assignment.agent_id] = agent_load.get(assignment.agent_id, 0) + 1
        
        overloaded = [aid for aid, load in agent_load.items() if load > 5]
        if overloaded:
            recommendations.append(
                f"{len(overloaded)} agents are handling >5 tools - consider load balancing"
            )
        
        # Performance recommendations
        if result.total_score < 0.6:
            recommendations.append(
                "Overall mapping score is low - review tool and agent configurations"
            )
        
        return recommendations
    
    def _record_mapping(self,
                      result: MappingResult,
                      agents: List[AgentProfile],
                      requirements: List[ToolRequirement]) -> None:
        """Record mapping for performance tracking"""
        record = {
            "timestamp": datetime.now().isoformat(),
            "strategy": result.strategy_used.name,
            "total_score": result.total_score,
            "assignments": len(result.assignments),
            "unmapped": len(result.unmapped_requirements),
            "agents": len(agents),
            "requirements": len(requirements),
            "mapping_time_ms": result.mapping_time_ms
        }
        
        self._performance_history.append(record)
        
        # Keep only recent history
        if len(self._performance_history) > 1000:
            self._performance_history = self._performance_history[-1000:]
    
    def _get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for agent-tool combinations"""
        metrics = {}
        
        # Analyze historical data (simplified for example)
        # In production, this would query actual execution history
        for record in self._performance_history:
            # Simulate metrics based on historical mappings
            pass
        
        return metrics
    
    async def update_assignment_result(self,
                                     assignment_id: str,
                                     execution_result: Dict[str, Any]) -> None:
        """Update assignment with execution results"""
        # Find assignment in cache
        for result in self._mapping_cache.values():
            for assignment in result.assignments:
                if assignment.assignment_id == assignment_id:
                    assignment.execution_result = execution_result
                    assignment.status = execution_result.get("status", "completed")
                    
                    # Update performance metrics
                    if execution_result.get("status") == "success":
                        # Record successful execution
                        perf_key = f"{assignment.agent_id}:{assignment.tool_id}"
                        # Update metrics (simplified)
                    
                    break
    
    def get_mapping_statistics(self) -> Dict[str, Any]:
        """Get mapping statistics"""
        total_mappings = len(self._performance_history)
        
        if not total_mappings:
            return {
                "total_mappings": 0,
                "average_score": 0,
                "average_time_ms": 0,
                "strategies_used": {},
                "cache_size": len(self._mapping_cache)
            }
        
        strategy_counts = {}
        total_score = 0
        total_time = 0
        
        for record in self._performance_history:
            strategy = record["strategy"]
            strategy_counts[strategy] = strategy_counts.get(strategy, 0) + 1
            total_score += record["total_score"]
            total_time += record["mapping_time_ms"]
        
        return {
            "total_mappings": total_mappings,
            "average_score": total_score / total_mappings,
            "average_time_ms": total_time / total_mappings,
            "strategies_used": strategy_counts,
            "cache_size": len(self._mapping_cache),
            "average_assignments_per_mapping": sum(
                r["assignments"] for r in self._performance_history
            ) / total_mappings,
            "unmapped_rate": sum(
                r["unmapped"] for r in self._performance_history
            ) / sum(r["requirements"] for r in self._performance_history)
        }


def create_tool_agent_mapper(tool_registry: ToolRegistry) -> ToolAgentMapper:
    """Factory function to create a tool-agent mapper"""
    return ToolAgentMapper(tool_registry)