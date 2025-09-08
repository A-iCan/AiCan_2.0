#!/usr/bin/env python3
"""
Enhanced Tool Discovery and Efficiency Monitoring System
Intelligently matches agents with optimal tools and monitors resource efficiency
"""

import asyncio
import json
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

import numpy as np
import psutil

from aican.tools.tool_registry import (
    BaseTool,
    ToolCapability,
    ToolCategory,
    ToolRegistry,
)

logger = logging.getLogger(__name__)


@dataclass
class ToolEfficiencyMetrics:
    """Metrics for tool efficiency monitoring"""

    tool_name: str
    usage_count: int = 0
    avg_execution_time: float = 0.0
    success_rate: float = 100.0
    resource_usage: Dict[str, float] = field(default_factory=dict)
    performance_score: float = 100.0
    last_used: Optional[datetime] = None
    efficiency_trend: List[float] = field(default_factory=list)


@dataclass
class AgentToolMatch:
    """Represents an optimal agent-tool pairing"""

    agent_name: str
    tool_name: str
    compatibility_score: float
    expected_efficiency: float
    resource_requirements: Dict[str, float]
    recommended_use_cases: List[str]


@dataclass
class EfficiencyOptimization:
    """Optimization recommendation"""

    optimization_type: str
    target: str
    current_efficiency: float
    potential_improvement: float
    implementation_steps: List[str]
    estimated_impact: str


class EnhancedToolDiscovery:
    """
    Advanced tool discovery system with intelligent agent-tool matching
    and real-time efficiency monitoring
    """

    def __init__(self, tool_registry: Optional[ToolRegistry] = None):
        self.tool_registry = tool_registry or ToolRegistry()
        self.efficiency_metrics: Dict[str, ToolEfficiencyMetrics] = {}
        self.agent_tool_matches: List[AgentToolMatch] = []
        self.optimization_history: List[EfficiencyOptimization] = []

        # Performance tracking
        self.performance_baseline = {}
        self.resource_monitor = ResourceMonitor()
        self.efficiency_threshold = 80.0  # Minimum efficiency percentage

    async def discover_optimal_tools(
        self, agent_capabilities: Dict[str, Any], task_requirements: Dict[str, Any]
    ) -> List[AgentToolMatch]:
        """Discover optimal tools for an agent based on capabilities and task requirements"""
        logger.info(f"🔍 Discovering optimal tools for agent capabilities...")

        matches = []
        # Get available tools (placeholder - in production would use actual registry)
        available_tools = {
            "data_transformer": type(
                "Tool",
                (),
                {
                    "metadata": type(
                        "Metadata",
                        (),
                        {
                            "name": "data_transformer",
                            "description": "Transform data between formats",
                            "category": type(
                                "Category", (), {"name": "DATA_PROCESSING"}
                            )(),
                            "capabilities": [
                                type(
                                    "Cap",
                                    (),
                                    {
                                        "name": "data_processing",
                                        "description": "Process data",
                                    },
                                )()
                            ],
                        },
                    )()
                },
            )(),
            "analyzer": type(
                "Tool",
                (),
                {
                    "metadata": type(
                        "Metadata",
                        (),
                        {
                            "name": "analyzer",
                            "description": "Analyze data patterns",
                            "category": type(
                                "Category", (), {"name": "DATA_PROCESSING"}
                            )(),
                            "capabilities": [
                                type(
                                    "Cap",
                                    (),
                                    {"name": "analysis", "description": "Analyze data"},
                                )()
                            ],
                        },
                    )()
                },
            )(),
        }

        for tool_name, tool in available_tools.items():
            compatibility_score = await self._calculate_compatibility(
                agent_capabilities, tool, task_requirements
            )

            if compatibility_score > 0.6:  # 60% compatibility threshold
                efficiency_estimate = await self._estimate_efficiency(
                    agent_capabilities, tool, task_requirements
                )

                resource_reqs = await self._calculate_resource_requirements(
                    tool, task_requirements
                )
                use_cases = await self._identify_use_cases(agent_capabilities, tool)

                match = AgentToolMatch(
                    agent_name=agent_capabilities.get("name", "Unknown"),
                    tool_name=tool_name,
                    compatibility_score=compatibility_score,
                    expected_efficiency=efficiency_estimate,
                    resource_requirements=resource_reqs,
                    recommended_use_cases=use_cases,
                )
                matches.append(match)

        # Sort by efficiency and compatibility
        matches.sort(
            key=lambda x: (x.expected_efficiency, x.compatibility_score), reverse=True
        )

        logger.info(f"✅ Found {len(matches)} optimal tool matches")
        return matches[:10]  # Return top 10 matches

    async def monitor_tool_efficiency(
        self,
        tool_name: str,
        execution_time: float,
        success: bool,
        resource_usage: Dict[str, float],
    ) -> ToolEfficiencyMetrics:
        """Monitor and update tool efficiency metrics"""

        if tool_name not in self.efficiency_metrics:
            self.efficiency_metrics[tool_name] = ToolEfficiencyMetrics(
                tool_name=tool_name
            )

        metrics = self.efficiency_metrics[tool_name]

        # Update usage statistics
        metrics.usage_count += 1
        metrics.last_used = datetime.now()

        # Update execution time (rolling average)
        if metrics.avg_execution_time == 0:
            metrics.avg_execution_time = execution_time
        else:
            metrics.avg_execution_time = (metrics.avg_execution_time * 0.8) + (
                execution_time * 0.2
            )

        # Update success rate
        if success:
            metrics.success_rate = (metrics.success_rate * 0.9) + (100.0 * 0.1)
        else:
            metrics.success_rate = (metrics.success_rate * 0.9) + (0.0 * 0.1)

        # Update resource usage
        for resource, usage in resource_usage.items():
            if resource not in metrics.resource_usage:
                metrics.resource_usage[resource] = usage
            else:
                metrics.resource_usage[resource] = (
                    metrics.resource_usage[resource] * 0.8
                ) + (usage * 0.2)

        # Calculate performance score
        metrics.performance_score = await self._calculate_performance_score(metrics)

        # Update efficiency trend
        metrics.efficiency_trend.append(metrics.performance_score)
        if len(metrics.efficiency_trend) > 100:  # Keep last 100 measurements
            metrics.efficiency_trend = metrics.efficiency_trend[-100:]

        return metrics

    async def identify_efficiency_opportunities(self) -> List[EfficiencyOptimization]:
        """Identify opportunities for efficiency improvements"""
        logger.info("🎯 Identifying efficiency optimization opportunities...")

        opportunities = []

        # Analyze tool efficiency
        for tool_name, metrics in self.efficiency_metrics.items():
            if metrics.performance_score < self.efficiency_threshold:
                opportunity = EfficiencyOptimization(
                    optimization_type="tool_efficiency",
                    target=tool_name,
                    current_efficiency=metrics.performance_score,
                    potential_improvement=self.efficiency_threshold
                    - metrics.performance_score,
                    implementation_steps=[
                        f"Analyze {tool_name} performance bottlenecks",
                        f"Optimize resource usage for {tool_name}",
                        f"Consider alternative tool implementations",
                        f"Update tool configuration parameters",
                    ],
                    estimated_impact="Medium",
                )
                opportunities.append(opportunity)

        # Identify underutilized tools
        total_usage = sum(m.usage_count for m in self.efficiency_metrics.values())
        for tool_name, metrics in self.efficiency_metrics.items():
            usage_percentage = (metrics.usage_count / max(total_usage, 1)) * 100

            if usage_percentage < 5 and metrics.performance_score > 90:
                opportunity = EfficiencyOptimization(
                    optimization_type="underutilized_tool",
                    target=tool_name,
                    current_efficiency=usage_percentage,
                    potential_improvement=20.0,  # Estimated improvement
                    implementation_steps=[
                        f"Promote {tool_name} to relevant agents",
                        f"Create usage examples for {tool_name}",
                        f"Integrate {tool_name} into common workflows",
                        f"Update agent training to include {tool_name}",
                    ],
                    estimated_impact="High",
                )
                opportunities.append(opportunity)

        # Resource usage optimization
        high_resource_tools = [
            tool_name
            for tool_name, metrics in self.efficiency_metrics.items()
            if metrics.resource_usage.get("memory", 0) > 500  # > 500MB
        ]

        if high_resource_tools:
            opportunity = EfficiencyOptimization(
                optimization_type="resource_optimization",
                target=", ".join(high_resource_tools),
                current_efficiency=70.0,  # Estimated
                potential_improvement=20.0,
                implementation_steps=[
                    "Implement memory pooling for high-usage tools",
                    "Add lazy loading for tool resources",
                    "Optimize data structures and algorithms",
                    "Consider tool clustering for resource sharing",
                ],
                estimated_impact="High",
            )
            opportunities.append(opportunity)

        logger.info(f"💡 Identified {len(opportunities)} efficiency opportunities")
        return opportunities

    async def create_intelligent_tool_selector(self) -> Callable[[Dict[str, Any]], str]:
        """Create an intelligent tool selector function based on efficiency data"""

        async def select_optimal_tool(task_context: Dict[str, Any]) -> str:
            """Select the most efficient tool for a given task context"""

            task_type = task_context.get("type", "general")
            urgency = task_context.get("urgency", "normal")
            resource_constraints = task_context.get("constraints", {})

            # Get candidate tools
            candidates = []
            for tool_name, metrics in self.efficiency_metrics.items():
                if metrics.success_rate > 80 and metrics.performance_score > 70:
                    # Calculate suitability score
                    suitability = await self._calculate_task_suitability(
                        tool_name, task_context, metrics
                    )
                    candidates.append((tool_name, suitability))

            # Sort by suitability
            candidates.sort(key=lambda x: x[1], reverse=True)

            if candidates:
                selected_tool = candidates[0][0]
                logger.info(
                    f"🎯 Selected optimal tool: {selected_tool} (suitability: {candidates[0][1]:.2f})"
                )
                return selected_tool
            else:
                logger.warning("⚠️ No suitable tools found, using default")
                return "default_tool"

        return select_optimal_tool

    async def generate_efficiency_dashboard_data(self) -> Dict[str, Any]:
        """Generate data for efficiency monitoring dashboard"""

        # Overall system efficiency
        avg_performance = np.mean(
            [m.performance_score for m in self.efficiency_metrics.values()]
        )

        # Top performing tools
        top_tools = sorted(
            self.efficiency_metrics.items(),
            key=lambda x: x[1].performance_score,
            reverse=True,
        )[:5]

        # Resource usage summary
        total_memory = sum(
            m.resource_usage.get("memory", 0) for m in self.efficiency_metrics.values()
        )
        total_cpu = sum(
            m.resource_usage.get("cpu", 0) for m in self.efficiency_metrics.values()
        )

        # Efficiency trends
        recent_trends = {}
        for tool_name, metrics in self.efficiency_metrics.items():
            if len(metrics.efficiency_trend) >= 10:
                recent_avg = np.mean(metrics.efficiency_trend[-10:])
                older_avg = (
                    np.mean(metrics.efficiency_trend[-20:-10])
                    if len(metrics.efficiency_trend) >= 20
                    else recent_avg
                )
                trend = (
                    "improving"
                    if recent_avg > older_avg
                    else "declining"
                    if recent_avg < older_avg
                    else "stable"
                )
                recent_trends[tool_name] = trend

        return {
            "timestamp": datetime.now().isoformat(),
            "overall_efficiency": avg_performance,
            "total_tools_monitored": len(self.efficiency_metrics),
            "top_performing_tools": [
                {"name": name, "score": metrics.performance_score}
                for name, metrics in top_tools
            ],
            "resource_usage": {
                "total_memory_mb": total_memory,
                "total_cpu_percent": total_cpu,
                "avg_memory_per_tool": total_memory
                / max(len(self.efficiency_metrics), 1),
                "avg_cpu_per_tool": total_cpu / max(len(self.efficiency_metrics), 1),
            },
            "efficiency_trends": recent_trends,
            "optimization_opportunities": len(
                await self.identify_efficiency_opportunities()
            ),
            "system_health": (
                "excellent"
                if avg_performance > 90
                else "good"
                if avg_performance > 80
                else "needs_attention"
            ),
        }

    # Private helper methods

    async def _calculate_compatibility(
        self,
        agent_capabilities: Dict[str, Any],
        tool: BaseTool,
        task_requirements: Dict[str, Any],
    ) -> float:
        """Calculate compatibility score between agent and tool"""

        score = 0.0
        factors = 0

        # Check capability overlap
        agent_caps = set(agent_capabilities.get("capabilities", []))
        tool_caps = set([cap.name for cap in tool.metadata.capabilities])

        if agent_caps and tool_caps:
            overlap = len(agent_caps & tool_caps) / len(agent_caps | tool_caps)
            score += overlap * 40
            factors += 40

        # Check category match
        agent_category = agent_capabilities.get("category", "")
        tool_category = tool.metadata.category.name if tool.metadata.category else ""

        if agent_category == tool_category:
            score += 30
        elif agent_category in tool_category or tool_category in agent_category:
            score += 15
        factors += 30

        # Check task requirements compatibility
        task_type = task_requirements.get("type", "")
        tool_desc = tool.metadata.description.lower()

        if task_type.lower() in tool_desc:
            score += 20
        factors += 20

        # Resource requirements fit
        available_resources = agent_capabilities.get("resources", {})
        required_resources = getattr(tool.metadata, "resource_requirements", {})

        if self._resources_compatible(available_resources, required_resources):
            score += 10
        factors += 10

        return score / max(factors, 1) if factors > 0 else 0.0

    async def _estimate_efficiency(
        self,
        agent_capabilities: Dict[str, Any],
        tool: BaseTool,
        task_requirements: Dict[str, Any],
    ) -> float:
        """Estimate efficiency of agent-tool combination"""

        base_efficiency = 70.0  # Base efficiency score

        # Historical performance
        if tool.metadata.name in self.efficiency_metrics:
            metrics = self.efficiency_metrics[tool.metadata.name]
            base_efficiency = metrics.performance_score

        # Adjust for task complexity
        complexity = task_requirements.get("complexity", "medium")
        if complexity == "low":
            base_efficiency += 10
        elif complexity == "high":
            base_efficiency -= 10

        # Adjust for agent experience
        experience = agent_capabilities.get("experience_level", "medium")
        if experience == "expert":
            base_efficiency += 15
        elif experience == "novice":
            base_efficiency -= 15

        return min(max(base_efficiency, 0), 100)

    async def _calculate_resource_requirements(
        self, tool: BaseTool, task_requirements: Dict[str, Any]
    ) -> Dict[str, float]:
        """Calculate resource requirements for tool usage"""

        base_requirements = {
            "memory": 100.0,  # MB
            "cpu": 10.0,  # % CPU
            "disk": 50.0,  # MB
            "network": 1.0,  # Mbps
        }

        # Adjust based on tool complexity
        if hasattr(tool.metadata, "resource_requirements"):
            base_requirements.update(tool.metadata.resource_requirements)

        # Scale based on task size
        scale_factor = task_requirements.get("scale_factor", 1.0)

        return {
            resource: value * scale_factor
            for resource, value in base_requirements.items()
        }

    async def _identify_use_cases(
        self, agent_capabilities: Dict[str, Any], tool: BaseTool
    ) -> List[str]:
        """Identify recommended use cases for agent-tool combination"""

        use_cases = []

        # Based on tool capabilities
        for capability in tool.metadata.capabilities:
            use_cases.append(f"Use for {capability.description}")

        # Based on agent capabilities
        agent_strengths = agent_capabilities.get("strengths", [])
        for strength in agent_strengths:
            if strength.lower() in tool.metadata.description.lower():
                use_cases.append(f"Leverage {strength} capabilities")

        # Common patterns
        tool_category = tool.metadata.category.name if tool.metadata.category else ""
        if tool_category == "DATA_PROCESSING":
            use_cases.extend(
                [
                    "Data transformation and analysis",
                    "Batch processing operations",
                    "Real-time data streaming",
                ]
            )
        elif tool_category == "CODE_GENERATION":
            use_cases.extend(
                [
                    "Automated code generation",
                    "Code refactoring and optimization",
                    "Template-based development",
                ]
            )

        return use_cases[:5]  # Return top 5 use cases

    async def _calculate_performance_score(
        self, metrics: ToolEfficiencyMetrics
    ) -> float:
        """Calculate overall performance score for a tool"""

        # Weighted combination of metrics
        efficiency_score = (
            metrics.success_rate * 0.4
            + max(100 - (metrics.avg_execution_time * 10), 0) * 0.3  # Faster = better
            + min(100, max(100 - metrics.resource_usage.get("memory", 0) / 10, 0))
            * 0.2  # Less memory = better
            + min(100, metrics.usage_count / 10)
            * 0.1  # More usage = better (up to a point)
        )

        return min(max(efficiency_score, 0), 100)

    async def _calculate_task_suitability(
        self,
        tool_name: str,
        task_context: Dict[str, Any],
        metrics: ToolEfficiencyMetrics,
    ) -> float:
        """Calculate how suitable a tool is for a specific task"""

        base_score = metrics.performance_score

        # Adjust for urgency
        urgency = task_context.get("urgency", "normal")
        if urgency == "high" and metrics.avg_execution_time > 5.0:
            base_score -= 20  # Penalize slow tools for urgent tasks
        elif urgency == "low":
            base_score += 5  # Slightly favor for low-urgency tasks

        # Adjust for resource constraints
        constraints = task_context.get("constraints", {})
        if "memory_limit" in constraints:
            memory_limit = constraints["memory_limit"]
            tool_memory = metrics.resource_usage.get("memory", 100)
            if tool_memory > memory_limit:
                base_score -= 30  # Heavy penalty for exceeding memory limit

        # Recent performance trend
        if len(metrics.efficiency_trend) >= 5:
            recent_avg = np.mean(metrics.efficiency_trend[-5:])
            if recent_avg > metrics.performance_score:
                base_score += 5  # Bonus for improving tools
            elif recent_avg < metrics.performance_score - 10:
                base_score -= 10  # Penalty for declining tools

        return min(max(base_score, 0), 100)

    def _resources_compatible(
        self, available: Dict[str, float], required: Dict[str, float]
    ) -> bool:
        """Check if available resources meet requirements"""

        for resource, requirement in required.items():
            if available.get(resource, 0) < requirement:
                return False
        return True


class ResourceMonitor:
    """Monitor system resource usage"""

    def __init__(self):
        self.monitoring = False
        self.resource_history = defaultdict(list)

    async def start_monitoring(self):
        """Start resource monitoring"""
        self.monitoring = True

        while self.monitoring:
            # Get current resource usage
            memory_usage = psutil.virtual_memory().percent
            cpu_usage = psutil.cpu_percent(interval=1)
            disk_usage = psutil.disk_usage("/").percent

            # Store in history
            timestamp = time.time()
            self.resource_history["memory"].append((timestamp, memory_usage))
            self.resource_history["cpu"].append((timestamp, cpu_usage))
            self.resource_history["disk"].append((timestamp, disk_usage))

            # Keep only last 1000 measurements
            for resource in self.resource_history:
                if len(self.resource_history[resource]) > 1000:
                    self.resource_history[resource] = self.resource_history[resource][
                        -1000:
                    ]

            await asyncio.sleep(10)  # Monitor every 10 seconds

    def stop_monitoring(self):
        """Stop resource monitoring"""
        self.monitoring = False

    def get_resource_summary(self) -> Dict[str, Any]:
        """Get resource usage summary"""
        summary = {}

        for resource, history in self.resource_history.items():
            if history:
                values = [value for _, value in history[-100:]]  # Last 100 measurements
                summary[resource] = {
                    "current": values[-1] if values else 0,
                    "average": np.mean(values) if values else 0,
                    "max": np.max(values) if values else 0,
                    "min": np.min(values) if values else 0,
                }

        return summary


# Example usage
async def main():
    """Example usage of enhanced tool discovery"""
    discovery = EnhancedToolDiscovery()

    # Example agent capabilities
    agent_capabilities = {
        "name": "DataAnalysisAgent",
        "capabilities": ["data_processing", "analysis", "visualization"],
        "category": "DATA_PROCESSING",
        "experience_level": "expert",
        "resources": {"memory": 1000, "cpu": 50},
    }

    # Example task requirements
    task_requirements = {
        "type": "data_analysis",
        "complexity": "medium",
        "urgency": "normal",
        "scale_factor": 1.5,
    }

    # Discover optimal tools
    matches = await discovery.discover_optimal_tools(
        agent_capabilities, task_requirements
    )

    print(f"🔍 Found {len(matches)} optimal tool matches:")
    for match in matches[:3]:
        print(
            f"   - {match.tool_name}: {match.compatibility_score:.1f}% compatible, {match.expected_efficiency:.1f}% efficient"
        )

    # Generate efficiency dashboard
    dashboard_data = await discovery.generate_efficiency_dashboard_data()
    print(f"\n📊 System Efficiency: {dashboard_data['overall_efficiency']:.1f}%")
    print(f"   - Tools Monitored: {dashboard_data['total_tools_monitored']}")
    print(f"   - System Health: {dashboard_data['system_health']}")


if __name__ == "__main__":
    asyncio.run(main())
