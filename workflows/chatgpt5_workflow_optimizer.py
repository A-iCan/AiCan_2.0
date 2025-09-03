#!/usr/bin/env python3
"""
ChatGPT-5 Workflow Optimization and Analysis Engine

This engine provides advanced workflow analysis, optimization recommendations,
and performance improvements using ChatGPT-5's enhanced reasoning capabilities.

Features:
- Deep workflow performance analysis
- Intelligent optimization recommendations
- Resource utilization optimization
- Bottleneck identification and resolution
- Predictive performance modeling
- Automated optimization implementation
"""

import asyncio
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import statistics
import numpy as np
from pathlib import Path

from chatgpt5_workflow_agent import (
    ChatGPT5WorkflowAgent,
    WorkflowComplexity,
    DecisionConfidence,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class OptimizationType(Enum):
    """Types of workflow optimizations"""

    PERFORMANCE = "performance"
    RESOURCE = "resource"
    COST = "cost"
    RELIABILITY = "reliability"
    SECURITY = "security"
    SCALABILITY = "scalability"


class PerformanceMetric(Enum):
    """Performance metrics for analysis"""

    EXECUTION_TIME = "execution_time"
    THROUGHPUT = "throughput"
    CPU_USAGE = "cpu_usage"
    MEMORY_USAGE = "memory_usage"
    NETWORK_IO = "network_io"
    DISK_IO = "disk_io"
    ERROR_RATE = "error_rate"
    COST_PER_EXECUTION = "cost_per_execution"


@dataclass
class PerformanceData:
    """Performance data for a workflow"""

    workflow_id: str
    timestamp: datetime
    execution_time: float
    cpu_usage: float
    memory_usage: float
    throughput: float
    error_rate: float
    resource_utilization: Dict[str, float]
    bottlenecks: List[str]
    custom_metrics: Dict[str, Any]


@dataclass
class OptimizationRecommendation:
    """Optimization recommendation from ChatGPT-5"""

    id: str
    optimization_type: OptimizationType
    title: str
    description: str
    expected_improvement: Dict[str, float]
    implementation_effort: str  # low, medium, high
    risk_level: str  # low, medium, high
    priority: int  # 1-10
    implementation_steps: List[str]
    validation_criteria: List[str]
    rollback_plan: str
    estimated_impact_time: str


@dataclass
class BottleneckAnalysis:
    """Bottleneck analysis result"""

    bottleneck_type: str
    location: str
    severity: str  # low, medium, high, critical
    impact_on_performance: float
    recommended_solutions: List[str]
    complexity_to_fix: str


class ChatGPT5WorkflowOptimizer:
    """
    Advanced workflow optimization engine powered by ChatGPT-5
    """

    def __init__(self, chatgpt5_agent: Optional[ChatGPT5WorkflowAgent] = None):
        """
        Initialize the workflow optimizer

        Args:
            chatgpt5_agent: ChatGPT-5 agent instance, creates new if None
        """
        self.name = "ChatGPT-5 Workflow Optimizer"
        self.chatgpt5_agent = chatgpt5_agent or ChatGPT5WorkflowAgent(temperature=0.2)

        # Performance tracking
        self.performance_history: Dict[str, List[PerformanceData]] = {}
        self.optimization_history: List[OptimizationRecommendation] = []
        self.applied_optimizations: List[str] = []

        # Optimization settings
        self.analysis_window_days = 7
        self.min_data_points = 10
        self.optimization_threshold = 0.15  # 15% improvement threshold

        # Optimization prompts
        self.optimization_prompts = self._load_optimization_prompts()

        logger.info(f"Initialized {self.name}")

    def _load_optimization_prompts(self) -> Dict[str, str]:
        """Load specialized prompts for different optimization types"""
        return {
            "performance_analysis": """
You are an expert workflow performance analyst with deep expertise in system optimization,
bottleneck identification, and performance engineering. Analyze the provided workflow 
performance data using advanced analytical techniques:

1. PERFORMANCE PATTERN ANALYSIS:
   - Identify trends, anomalies, and patterns in execution time, resource usage, and throughput
   - Use statistical analysis to detect performance degradation or improvement
   - Correlate different metrics to identify root causes

2. BOTTLENECK IDENTIFICATION:
   - Analyze resource utilization patterns to identify constraints
   - Identify steps or components causing performance degradation
   - Assess the impact of each bottleneck on overall workflow performance

3. OPTIMIZATION OPPORTUNITIES:
   - Identify specific areas for improvement with quantified impact
   - Consider parallel processing, caching, resource scaling, and algorithmic improvements
   - Evaluate cost-benefit trade-offs for each optimization

4. PREDICTIVE INSIGHTS:
   - Forecast future performance based on current trends
   - Identify potential issues before they become critical
   - Suggest proactive optimizations

Provide detailed JSON response with analysis, bottlenecks, and optimization recommendations.
""",
            "resource_optimization": """
You are a resource optimization expert specializing in efficient resource allocation
and utilization in distributed systems. Analyze resource usage patterns and provide
optimization strategies:

1. RESOURCE UTILIZATION ANALYSIS:
   - Analyze CPU, memory, network, and storage utilization patterns
   - Identify over-provisioned and under-utilized resources
   - Calculate resource efficiency metrics

2. SCALING STRATEGIES:
   - Recommend horizontal vs vertical scaling approaches
   - Design auto-scaling policies based on workload patterns
   - Optimize resource allocation for different workflow phases

3. COST OPTIMIZATION:
   - Identify opportunities to reduce resource costs without impacting performance
   - Suggest alternative resource configurations
   - Calculate potential cost savings

Provide specific resource optimization recommendations with implementation details.
""",
            "bottleneck_resolution": """
You are a system architecture expert specializing in bottleneck identification
and resolution. Analyze the identified bottlenecks and provide detailed solutions:

1. ROOT CAUSE ANALYSIS:
   - Deep dive into the underlying causes of each bottleneck
   - Analyze dependencies and interactions between components
   - Consider both technical and architectural factors

2. SOLUTION DESIGN:
   - Design specific solutions for each identified bottleneck
   - Consider multiple solution approaches with pros/cons
   - Prioritize solutions based on impact and implementation complexity

3. IMPLEMENTATION STRATEGY:
   - Provide step-by-step implementation plans
   - Include testing and validation procedures
   - Design rollback strategies for each solution

Provide comprehensive bottleneck resolution plans with detailed implementation guidance.
""",
        }

    async def initialize(self) -> bool:
        """Initialize the optimizer"""
        try:
            if not await self.chatgpt5_agent.initialize():
                logger.error("Failed to initialize ChatGPT-5 agent")
                return False

            logger.info("ChatGPT-5 Workflow Optimizer initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Error initializing optimizer: {e}")
            return False

    async def analyze_workflow_performance(
        self, workflow_id: str, performance_data: List[PerformanceData]
    ) -> Dict[str, Any]:
        """
        Analyze workflow performance using ChatGPT-5 insights

        Args:
            workflow_id: Workflow identifier
            performance_data: Historical performance data

        Returns:
            Comprehensive performance analysis with insights and recommendations
        """
        try:
            logger.info(f"Analyzing performance for workflow {workflow_id}")

            # Store performance data
            self.performance_history[workflow_id] = performance_data

            # Prepare performance summary for analysis
            performance_summary = self._summarize_performance_data(performance_data)

            # Create analysis prompt
            analysis_prompt = f"""
{self.optimization_prompts["performance_analysis"]}

WORKFLOW ID: {workflow_id}
ANALYSIS PERIOD: {self.analysis_window_days} days
DATA POINTS: {len(performance_data)}

PERFORMANCE SUMMARY:
{json.dumps(performance_summary, indent=2)}

DETAILED PERFORMANCE DATA:
{json.dumps([asdict(pd) for pd in performance_data[-20:]], indent=2, default=str)}

Provide comprehensive analysis in JSON format:
{{
    "overall_performance_score": 0.85,
    "performance_trends": {{
        "execution_time": "improving|stable|degrading",
        "resource_utilization": "efficient|moderate|inefficient",
        "error_rate": "low|medium|high"
    }},
    "identified_bottlenecks": [
        {{
            "type": "cpu_bound|memory_bound|io_bound|network_bound",
            "location": "specific step or component",
            "severity": "low|medium|high|critical",
            "impact_percentage": 25.5,
            "description": "detailed description"
        }}
    ],
    "optimization_opportunities": [
        {{
            "type": "performance|resource|cost|reliability",
            "priority": 1-10,
            "expected_improvement": {{
                "execution_time": "-25%",
                "resource_usage": "-15%",
                "cost": "-10%"
            }},
            "description": "detailed description",
            "complexity": "low|medium|high"
        }}
    ],
    "performance_predictions": {{
        "next_30_days": "performance forecast",
        "potential_issues": ["list of potential problems"],
        "recommended_actions": ["proactive measures"]
    }},
    "key_insights": ["list of important findings"]
}}
"""

            response = await self.chatgpt5_agent.client.chat.completions.create(
                model=self.chatgpt5_agent.model,
                messages=[{"role": "user", "content": analysis_prompt}],
                temperature=0.2,
                max_tokens=3000,
            )

            analysis_result = json.loads(response.choices[0].message.content)

            # Add metadata
            analysis_result["analysis_metadata"] = {
                "workflow_id": workflow_id,
                "analyzed_at": datetime.now().isoformat(),
                "data_points_analyzed": len(performance_data),
                "analysis_period_days": self.analysis_window_days,
            }

            logger.info(f"Performance analysis completed for {workflow_id}")
            return analysis_result

        except Exception as e:
            logger.error(f"Error in performance analysis: {e}")
            return self._create_fallback_analysis(workflow_id, performance_data)

    async def generate_optimization_recommendations(
        self,
        workflow_id: str,
        performance_analysis: Dict[str, Any],
        workflow_definition: Dict[str, Any],
    ) -> List[OptimizationRecommendation]:
        """
        Generate detailed optimization recommendations using ChatGPT-5

        Args:
            workflow_id: Workflow identifier
            performance_analysis: Results from performance analysis
            workflow_definition: Current workflow definition

        Returns:
            List of optimization recommendations
        """
        try:
            logger.info(f"Generating optimization recommendations for {workflow_id}")

            optimization_prompt = f"""
{self.optimization_prompts["resource_optimization"]}

WORKFLOW DEFINITION:
{json.dumps(workflow_definition, indent=2)}

PERFORMANCE ANALYSIS:
{json.dumps(performance_analysis, indent=2)}

Generate detailed optimization recommendations in JSON format:
{{
    "recommendations": [
        {{
            "id": "opt_001",
            "type": "performance|resource|cost|reliability|security|scalability",
            "title": "Short descriptive title",
            "description": "Detailed description of the optimization",
            "expected_improvement": {{
                "execution_time": "-25%",
                "cpu_usage": "-15%",
                "memory_usage": "-10%",
                "cost": "-20%",
                "throughput": "+30%"
            }},
            "implementation_effort": "low|medium|high",
            "risk_level": "low|medium|high",
            "priority": 8,
            "implementation_steps": [
                "Step 1: Detailed implementation step",
                "Step 2: Another implementation step"
            ],
            "validation_criteria": [
                "Performance improvement of at least 20%",
                "No increase in error rate"
            ],
            "rollback_plan": "Detailed rollback procedure",
            "estimated_impact_time": "2-4 weeks"
        }}
    ]
}}
"""

            response = await self.chatgpt5_agent.client.chat.completions.create(
                model=self.chatgpt5_agent.model,
                messages=[{"role": "user", "content": optimization_prompt}],
                temperature=0.2,
                max_tokens=4000,
            )

            recommendations_data = json.loads(response.choices[0].message.content)

            # Convert to OptimizationRecommendation objects
            recommendations = []
            for rec in recommendations_data["recommendations"]:
                recommendation = OptimizationRecommendation(
                    id=rec["id"],
                    optimization_type=OptimizationType(rec["type"]),
                    title=rec["title"],
                    description=rec["description"],
                    expected_improvement=rec["expected_improvement"],
                    implementation_effort=rec["implementation_effort"],
                    risk_level=rec["risk_level"],
                    priority=rec["priority"],
                    implementation_steps=rec["implementation_steps"],
                    validation_criteria=rec["validation_criteria"],
                    rollback_plan=rec["rollback_plan"],
                    estimated_impact_time=rec["estimated_impact_time"],
                )
                recommendations.append(recommendation)

            # Store recommendations
            self.optimization_history.extend(recommendations)

            # Sort by priority (highest first)
            recommendations.sort(key=lambda x: x.priority, reverse=True)

            logger.info(
                f"Generated {len(recommendations)} optimization recommendations"
            )
            return recommendations

        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            return []

    async def identify_and_resolve_bottlenecks(
        self, workflow_id: str, bottlenecks: List[Dict[str, Any]]
    ) -> List[BottleneckAnalysis]:
        """
        Identify and provide solutions for workflow bottlenecks

        Args:
            workflow_id: Workflow identifier
            bottlenecks: Identified bottlenecks from performance analysis

        Returns:
            List of bottleneck analyses with solutions
        """
        try:
            logger.info(f"Analyzing bottlenecks for workflow {workflow_id}")

            bottleneck_prompt = f"""
{self.optimization_prompts["bottleneck_resolution"]}

WORKFLOW ID: {workflow_id}
IDENTIFIED BOTTLENECKS:
{json.dumps(bottlenecks, indent=2)}

For each bottleneck, provide detailed analysis and solutions in JSON format:
{{
    "bottleneck_analyses": [
        {{
            "bottleneck_type": "cpu_bound|memory_bound|io_bound|network_bound|algorithmic|architectural",
            "location": "specific component or step",
            "severity": "low|medium|high|critical",
            "impact_on_performance": 35.5,
            "root_causes": [
                "Primary cause of the bottleneck",
                "Secondary contributing factors"
            ],
            "recommended_solutions": [
                {{
                    "solution": "Detailed solution description",
                    "complexity": "low|medium|high",
                    "expected_improvement": 40.0,
                    "implementation_time": "1-2 weeks",
                    "risks": ["potential risks"],
                    "dependencies": ["required changes or resources"]
                }}
            ],
            "monitoring_recommendations": [
                "Key metrics to monitor for this bottleneck"
            ],
            "prevention_strategies": [
                "How to prevent this bottleneck in the future"
            ]
        }}
    ]
}}
"""

            response = await self.chatgpt5_agent.client.chat.completions.create(
                model=self.chatgpt5_agent.model,
                messages=[{"role": "user", "content": bottleneck_prompt}],
                temperature=0.2,
                max_tokens=3500,
            )

            bottleneck_data = json.loads(response.choices[0].message.content)

            # Convert to BottleneckAnalysis objects
            analyses = []
            for analysis in bottleneck_data["bottleneck_analyses"]:
                bottleneck_analysis = BottleneckAnalysis(
                    bottleneck_type=analysis["bottleneck_type"],
                    location=analysis["location"],
                    severity=analysis["severity"],
                    impact_on_performance=analysis["impact_on_performance"],
                    recommended_solutions=[
                        sol["solution"] for sol in analysis["recommended_solutions"]
                    ],
                    complexity_to_fix=(
                        analysis["recommended_solutions"][0]["complexity"]
                        if analysis["recommended_solutions"]
                        else "unknown"
                    ),
                )
                analyses.append(bottleneck_analysis)

            logger.info(f"Analyzed {len(analyses)} bottlenecks")
            return analyses

        except Exception as e:
            logger.error(f"Error in bottleneck analysis: {e}")
            return []

    async def optimize_resource_allocation(
        self,
        workflow_id: str,
        current_resources: Dict[str, Any],
        performance_data: List[PerformanceData],
    ) -> Dict[str, Any]:
        """
        Optimize resource allocation using ChatGPT-5 analysis

        Args:
            workflow_id: Workflow identifier
            current_resources: Current resource allocation
            performance_data: Historical performance data

        Returns:
            Optimized resource allocation recommendations
        """
        try:
            logger.info(f"Optimizing resource allocation for {workflow_id}")

            # Calculate resource utilization statistics
            resource_stats = self._calculate_resource_statistics(performance_data)

            resource_prompt = f"""
Analyze the current resource allocation and usage patterns to provide optimal 
resource configuration recommendations:

CURRENT RESOURCE ALLOCATION:
{json.dumps(current_resources, indent=2)}

RESOURCE UTILIZATION STATISTICS:
{json.dumps(resource_stats, indent=2)}

PERFORMANCE DATA SAMPLE:
{json.dumps([asdict(pd) for pd in performance_data[-10:]], indent=2, default=str)}

Provide optimized resource allocation in JSON format:
{{
    "optimized_resources": {{
        "cpu": {{
            "current": "4 cores",
            "recommended": "6 cores",
            "justification": "Peak usage consistently above 80%"
        }},
        "memory": {{
            "current": "8GB",
            "recommended": "6GB", 
            "justification": "Average usage only 60%, can reduce allocation"
        }},
        "storage": {{
            "current": "100GB",
            "recommended": "80GB",
            "justification": "Peak usage never exceeds 70%"
        }}
    }},
    "scaling_recommendations": {{
        "auto_scaling": {{
            "enabled": true,
            "min_replicas": 2,
            "max_replicas": 10,
            "scale_up_threshold": 70,
            "scale_down_threshold": 30
        }},
        "resource_limits": {{
            "cpu_limit": "80%",
            "memory_limit": "85%"
        }}
    }},
    "cost_impact": {{
        "current_monthly_cost": 250.00,
        "optimized_monthly_cost": 180.00,
        "savings_percentage": 28.0
    }},
    "performance_impact": {{
        "expected_performance_change": "+15%",
        "risk_assessment": "low"
    }}
}}
"""

            response = await self.chatgpt5_agent.client.chat.completions.create(
                model=self.chatgpt5_agent.model,
                messages=[{"role": "user", "content": resource_prompt}],
                temperature=0.2,
                max_tokens=2500,
            )

            optimization_result = json.loads(response.choices[0].message.content)

            logger.info("Resource allocation optimization completed")
            return optimization_result

        except Exception as e:
            logger.error(f"Error in resource optimization: {e}")
            return {"error": str(e), "fallback": "manual_optimization_required"}

    def _summarize_performance_data(
        self, performance_data: List[PerformanceData]
    ) -> Dict[str, Any]:
        """Summarize performance data for analysis"""
        if not performance_data:
            return {"error": "No performance data available"}

        execution_times = [pd.execution_time for pd in performance_data]
        cpu_usage = [pd.cpu_usage for pd in performance_data]
        memory_usage = [pd.memory_usage for pd in performance_data]
        error_rates = [pd.error_rate for pd in performance_data]

        return {
            "execution_time": {
                "mean": statistics.mean(execution_times),
                "median": statistics.median(execution_times),
                "std_dev": (
                    statistics.stdev(execution_times) if len(execution_times) > 1 else 0
                ),
                "min": min(execution_times),
                "max": max(execution_times),
                "trend": self._calculate_trend(execution_times),
            },
            "cpu_usage": {
                "mean": statistics.mean(cpu_usage),
                "median": statistics.median(cpu_usage),
                "peak": max(cpu_usage),
                "trend": self._calculate_trend(cpu_usage),
            },
            "memory_usage": {
                "mean": statistics.mean(memory_usage),
                "median": statistics.median(memory_usage),
                "peak": max(memory_usage),
                "trend": self._calculate_trend(memory_usage),
            },
            "error_rate": {
                "mean": statistics.mean(error_rates),
                "total_errors": sum(error_rates) * len(error_rates),
                "trend": self._calculate_trend(error_rates),
            },
            "data_points": len(performance_data),
            "time_range": {
                "start": min(pd.timestamp for pd in performance_data).isoformat(),
                "end": max(pd.timestamp for pd in performance_data).isoformat(),
            },
        }

    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend direction for a series of values"""
        if len(values) < 2:
            return "insufficient_data"

        # Simple linear regression to determine trend
        x = list(range(len(values)))
        slope = np.polyfit(x, values, 1)[0]

        if slope > 0.01:
            return "increasing"
        elif slope < -0.01:
            return "decreasing"
        else:
            return "stable"

    def _calculate_resource_statistics(
        self, performance_data: List[PerformanceData]
    ) -> Dict[str, Any]:
        """Calculate resource utilization statistics"""
        if not performance_data:
            return {}

        resource_usage = {}
        for metric in ["cpu_usage", "memory_usage"]:
            values = [getattr(pd, metric) for pd in performance_data]
            resource_usage[metric] = {
                "average": statistics.mean(values),
                "peak": max(values),
                "minimum": min(values),
                "95th_percentile": np.percentile(values, 95),
                "utilization_efficiency": (
                    statistics.mean(values) / max(values) if max(values) > 0 else 0
                ),
            }

        return resource_usage

    def _create_fallback_analysis(
        self, workflow_id: str, performance_data: List[PerformanceData]
    ) -> Dict[str, Any]:
        """Create fallback analysis when ChatGPT-5 analysis fails"""
        summary = self._summarize_performance_data(performance_data)

        return {
            "overall_performance_score": 0.7,
            "performance_trends": {
                "execution_time": summary.get("execution_time", {}).get(
                    "trend", "unknown"
                ),
                "resource_utilization": "moderate",
                "error_rate": (
                    "medium"
                    if summary.get("error_rate", {}).get("mean", 0) > 0.05
                    else "low"
                ),
            },
            "identified_bottlenecks": [],
            "optimization_opportunities": [
                {
                    "type": "performance",
                    "priority": 5,
                    "expected_improvement": {"execution_time": "-10%"},
                    "description": "General performance optimization needed",
                    "complexity": "medium",
                }
            ],
            "performance_predictions": {
                "next_30_days": "Stable performance expected",
                "potential_issues": ["Analysis system unavailable"],
                "recommended_actions": ["Fix analysis system", "Manual review"],
            },
            "key_insights": ["Fallback analysis - manual review recommended"],
            "analysis_metadata": {
                "workflow_id": workflow_id,
                "analyzed_at": datetime.now().isoformat(),
                "data_points_analyzed": len(performance_data),
                "analysis_type": "fallback",
            },
        }

    def get_optimization_metrics(self) -> Dict[str, Any]:
        """Get optimization engine metrics"""
        return {
            "workflows_analyzed": len(self.performance_history),
            "total_recommendations": len(self.optimization_history),
            "applied_optimizations": len(self.applied_optimizations),
            "average_recommendations_per_workflow": (
                len(self.optimization_history) / len(self.performance_history)
                if self.performance_history
                else 0
            ),
            "optimization_types_distribution": self._get_optimization_type_distribution(),
            "performance_data_points": sum(
                len(data) for data in self.performance_history.values()
            ),
        }

    def _get_optimization_type_distribution(self) -> Dict[str, int]:
        """Get distribution of optimization types"""
        distribution = {}
        for opt in self.optimization_history:
            opt_type = opt.optimization_type.value
            distribution[opt_type] = distribution.get(opt_type, 0) + 1
        return distribution

    async def shutdown(self):
        """Shutdown the optimizer"""
        logger.info("Shutting down ChatGPT-5 Workflow Optimizer")

        # Save optimization history
        if self.optimization_history:
            history_file = Path("optimization_history.json")
            with open(history_file, "w") as f:
                json.dump(
                    [asdict(opt) for opt in self.optimization_history],
                    f,
                    indent=2,
                    default=str,
                )
            logger.info(f"Saved optimization history to {history_file}")

        # Shutdown ChatGPT-5 agent if we own it
        if hasattr(self, "chatgpt5_agent"):
            await self.chatgpt5_agent.shutdown()

        logger.info("ChatGPT-5 Workflow Optimizer shutdown complete")


# Example usage and testing
async def main():
    """Example usage of the ChatGPT-5 Workflow Optimizer"""
    optimizer = ChatGPT5WorkflowOptimizer()

    if not await optimizer.initialize():
        print("Failed to initialize optimizer")
        return

    # Generate sample performance data
    sample_data = []
    base_time = datetime.now()
    for i in range(20):
        data = PerformanceData(
            workflow_id="sample_workflow",
            timestamp=base_time - timedelta(days=i),
            execution_time=300 + (i * 5) + (i % 3) * 20,  # Increasing trend with noise
            cpu_usage=60 + (i * 2) + (i % 4) * 10,  # Increasing CPU usage
            memory_usage=45 + (i % 5) * 8,  # Variable memory usage
            throughput=100 - (i * 1.5),  # Decreasing throughput
            error_rate=0.02 + (i * 0.001),  # Increasing error rate
            resource_utilization={"cpu": 65, "memory": 50, "network": 30},
            bottlenecks=["cpu_intensive_step"] if i > 10 else [],
            custom_metrics={"user_satisfaction": 8.5 - (i * 0.1)},
        )
        sample_data.append(data)

    # Analyze performance
    print("Analyzing workflow performance...")
    analysis = await optimizer.analyze_workflow_performance(
        "sample_workflow", sample_data
    )
    print(f"Performance score: {analysis.get('overall_performance_score', 'N/A')}")
    print(f"Identified {len(analysis.get('identified_bottlenecks', []))} bottlenecks")

    # Generate optimization recommendations
    sample_workflow = {
        "name": "sample-data-pipeline",
        "steps": [
            {
                "name": "extract",
                "action": "data_extraction",
                "resources": {"cpu": "2", "memory": "4GB"},
            },
            {
                "name": "transform",
                "action": "data_transformation",
                "resources": {"cpu": "4", "memory": "8GB"},
            },
            {
                "name": "load",
                "action": "data_loading",
                "resources": {"cpu": "1", "memory": "2GB"},
            },
        ],
    }

    print("\nGenerating optimization recommendations...")
    recommendations = await optimizer.generate_optimization_recommendations(
        "sample_workflow", analysis, sample_workflow
    )

    for rec in recommendations[:3]:  # Show top 3 recommendations
        print(
            f"- {rec.title} (Priority: {rec.priority}, Type: {rec.optimization_type.value})"
        )
        print(f"  Expected improvement: {rec.expected_improvement}")

    # Optimize resource allocation
    current_resources = {
        "cpu": "4 cores",
        "memory": "8GB",
        "storage": "100GB",
        "network": "1Gbps",
    }

    print("\nOptimizing resource allocation...")
    resource_optimization = await optimizer.optimize_resource_allocation(
        "sample_workflow", current_resources, sample_data
    )

    if "optimized_resources" in resource_optimization:
        print("Resource optimization recommendations:")
        for resource, config in resource_optimization["optimized_resources"].items():
            print(f"- {resource}: {config['current']} → {config['recommended']}")

    # Get optimizer metrics
    metrics = optimizer.get_optimization_metrics()
    print(f"\nOptimizer metrics: {metrics}")

    await optimizer.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
