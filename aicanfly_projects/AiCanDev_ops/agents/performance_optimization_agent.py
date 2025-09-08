#!/usr/bin/env python3
"""
Performance Optimization Agent - Model Routing & System Performance Manager
Tu Agent Deployment - Specialized Agent for Performance Critical Gaps

Responsibilities:
- Optimize model routing and cascade decisions
- Monitor and tune system response times
- Implement intelligent caching strategies
- Analyze cost/performance trade-offs
- Generate performance improvement recommendations
"""

import asyncio
import json
import logging
import os
import statistics
import time
from collections import defaultdict, deque
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psutil
import redis.asyncio as redis

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MetricType(Enum):
    LATENCY = "latency"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    COST = "cost"
    CACHE_HIT_RATE = "cache_hit_rate"


class OptimizationStrategy(Enum):
    MODEL_CASCADE = "model_cascade"
    CACHING = "caching"
    LOAD_BALANCING = "load_balancing"
    CIRCUIT_BREAKER = "circuit_breaker"
    REQUEST_BATCHING = "request_batching"


@dataclass
class PerformanceMetric:
    metric_type: MetricType
    value: float
    timestamp: str
    context: Dict[str, Any]
    tags: Dict[str, str]


@dataclass
class RoutingMetrics:
    total_requests: int
    avg_response_time_ms: float
    p95_response_time_ms: float
    p99_response_time_ms: float
    error_rate: float
    cost_per_request: float
    model_usage_distribution: Dict[str, int]
    cache_hit_rate: float
    timestamp: str


@dataclass
class OptimizationRecommendation:
    strategy: OptimizationStrategy
    description: str
    expected_improvement: str
    implementation_effort: str
    priority: int
    estimated_savings: Dict[str, float]  # cost, latency, etc.


@dataclass
class CacheStrategy:
    cache_type: str
    ttl_seconds: int
    max_size: int
    eviction_policy: str
    hit_rate_target: float


@dataclass
class OptimizationPlan:
    recommendations: List[OptimizationRecommendation]
    current_performance: RoutingMetrics
    target_performance: RoutingMetrics
    implementation_timeline: str
    cost_impact: Dict[str, float]


class PerformanceMonitor:
    """Real-time performance monitoring with sliding windows"""

    def __init__(self, window_size: int = 1000):
        self.window_size = window_size
        self.metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=window_size))
        self.start_time = time.time()

    def record_metric(
        self, metric_name: str, value: float, tags: Dict[str, str] = None
    ):
        """Record a performance metric"""
        metric = PerformanceMetric(
            metric_type=MetricType(metric_name)
            if metric_name in [m.value for m in MetricType]
            else MetricType.LATENCY,
            value=value,
            timestamp=datetime.now().isoformat(),
            context={},
            tags=tags or {},
        )

        self.metrics[metric_name].append(metric)

    def get_statistics(
        self, metric_name: str, time_window_seconds: int = 300
    ) -> Dict[str, float]:
        """Get statistical summary of metrics within time window"""
        cutoff_time = datetime.now() - timedelta(seconds=time_window_seconds)

        recent_values = []
        for metric in self.metrics[metric_name]:
            if datetime.fromisoformat(metric.timestamp) >= cutoff_time:
                recent_values.append(metric.value)

        if not recent_values:
            return {}

        return {
            "count": len(recent_values),
            "mean": statistics.mean(recent_values),
            "median": statistics.median(recent_values),
            "std_dev": statistics.stdev(recent_values) if len(recent_values) > 1 else 0,
            "min": min(recent_values),
            "max": max(recent_values),
            "p95": self._percentile(recent_values, 0.95),
            "p99": self._percentile(recent_values, 0.99),
        }

    def _percentile(self, values: List[float], percentile: float) -> float:
        """Calculate percentile of values"""
        if not values:
            return 0

        sorted_values = sorted(values)
        index = int(percentile * (len(sorted_values) - 1))
        return sorted_values[index]


class ModelCascadeOptimizer:
    """Intelligent model cascade routing optimization"""

    def __init__(self):
        self.model_performance: Dict[str, Dict[str, float]] = {}
        self.cost_matrix: Dict[str, float] = {}
        self.quality_thresholds: Dict[str, float] = {}
        self.routing_history: deque = deque(maxlen=10000)

    def analyze_routing_efficiency(self, routing_data: List[Dict]) -> Dict[str, Any]:
        """Analyze current routing efficiency and identify bottlenecks"""

        # Analyze model selection patterns
        model_usage = defaultdict(int)
        total_cost = 0
        total_latency = 0
        success_by_model = defaultdict(list)

        for request in routing_data:
            model = request.get("selected_model")
            if model:
                model_usage[model] += 1
                total_cost += request.get("cost", 0)
                total_latency += request.get("latency", 0)
                success_by_model[model].append(request.get("success", True))

        # Calculate efficiency metrics
        total_requests = len(routing_data)
        if total_requests == 0:
            return {}

        efficiency_analysis = {
            "model_distribution": dict(model_usage),
            "avg_cost_per_request": total_cost / total_requests,
            "avg_latency_per_request": total_latency / total_requests,
            "model_success_rates": {
                model: sum(successes) / len(successes) if successes else 0
                for model, successes in success_by_model.items()
            },
            "cascade_efficiency": self._calculate_cascade_efficiency(routing_data),
            "cost_optimization_potential": self._estimate_cost_savings_potential(
                routing_data
            ),
        }

        return efficiency_analysis

    def _calculate_cascade_efficiency(self, routing_data: List[Dict]) -> float:
        """Calculate how efficiently the cascade is working"""

        # Look for patterns where expensive models are used unnecessarily
        unnecessary_expensive_calls = 0
        total_calls = len(routing_data)

        model_costs = {
            "gpt-3.5-turbo": 0.001,
            "gpt-4": 0.03,
            "claude-3-sonnet": 0.003,
            "claude-3-opus": 0.015,
            "gemini-pro": 0.0005,
        }

        for request in routing_data:
            model = request.get("selected_model")
            complexity = request.get("complexity", "medium")

            if model in model_costs:
                # Check if a cheaper model could have handled this
                if complexity == "simple" and model_costs[model] > 0.002:
                    unnecessary_expensive_calls += 1

        efficiency = (
            1.0 - (unnecessary_expensive_calls / total_calls)
            if total_calls > 0
            else 1.0
        )
        return efficiency

    def _estimate_cost_savings_potential(
        self, routing_data: List[Dict]
    ) -> Dict[str, float]:
        """Estimate potential cost savings from better routing"""

        current_cost = sum(req.get("cost", 0) for req in routing_data)

        # Simulate optimal routing
        optimized_cost = 0
        for request in routing_data:
            complexity = request.get("complexity", "medium")

            # Select cheapest appropriate model
            if complexity == "simple":
                optimized_cost += 0.0005  # gemini-pro
            elif complexity == "medium":
                optimized_cost += 0.001  # gpt-3.5-turbo
            else:
                optimized_cost += 0.003  # claude-3-sonnet

        potential_savings = current_cost - optimized_cost
        savings_percentage = (
            (potential_savings / current_cost * 100) if current_cost > 0 else 0
        )

        return {
            "current_cost": current_cost,
            "optimized_cost": optimized_cost,
            "potential_savings": potential_savings,
            "savings_percentage": savings_percentage,
        }

    def generate_routing_recommendations(
        self, analysis: Dict[str, Any]
    ) -> List[OptimizationRecommendation]:
        """Generate specific routing optimization recommendations"""
        recommendations = []

        # Model distribution optimization
        model_dist = analysis.get("model_distribution", {})
        total_requests = sum(model_dist.values())

        if total_requests > 0:
            expensive_model_usage = sum(
                count
                for model, count in model_dist.items()
                if model in ["gpt-4", "claude-3-opus"]
            )

            if expensive_model_usage / total_requests > 0.3:
                recommendations.append(
                    OptimizationRecommendation(
                        strategy=OptimizationStrategy.MODEL_CASCADE,
                        description="Reduce expensive model usage by improving complexity detection",
                        expected_improvement="25-40% cost reduction",
                        implementation_effort="Medium (2-3 days)",
                        priority=9,
                        estimated_savings={
                            "cost": analysis.get("cost_optimization_potential", {}).get(
                                "potential_savings", 0
                            )
                        },
                    )
                )

        # Cache optimization
        cache_hit_rate = analysis.get("cache_hit_rate", 0)
        if cache_hit_rate < 0.7:
            recommendations.append(
                OptimizationRecommendation(
                    strategy=OptimizationStrategy.CACHING,
                    description="Implement intelligent caching for repeated queries",
                    expected_improvement="30-50% latency reduction",
                    implementation_effort="Low (1-2 days)",
                    priority=8,
                    estimated_savings={"latency": 0.4, "cost": 0.2},
                )
            )

        # Cascade efficiency
        efficiency = analysis.get("cascade_efficiency", 1.0)
        if efficiency < 0.8:
            recommendations.append(
                OptimizationRecommendation(
                    strategy=OptimizationStrategy.MODEL_CASCADE,
                    description="Improve cascade decision logic with better complexity analysis",
                    expected_improvement="15-25% cost optimization",
                    implementation_effort="High (5-7 days)",
                    priority=7,
                    estimated_savings={"cost": 0.2},
                )
            )

        return sorted(recommendations, key=lambda r: r.priority, reverse=True)


class CacheOptimizer:
    """Intelligent caching strategy optimization"""

    def __init__(self, redis_client: Optional[redis.Redis] = None):
        self.redis_client = redis_client
        self.cache_stats: Dict[str, Dict[str, int]] = defaultdict(
            lambda: defaultdict(int)
        )

    async def analyze_cache_patterns(self) -> Dict[str, Any]:
        """Analyze current cache usage patterns"""

        if not self.redis_client:
            return {"error": "Redis client not available"}

        try:
            # Get Redis info
            info = await self.redis_client.info()

            # Analyze key patterns
            keys = await self.redis_client.keys("*")
            key_patterns = defaultdict(int)

            for key in keys:
                # Group by prefix
                prefix = key.split(":")[0] if ":" in key else "other"
                key_patterns[prefix] += 1

            # Calculate cache efficiency
            hits = info.get("keyspace_hits", 0)
            misses = info.get("keyspace_misses", 0)
            hit_rate = hits / (hits + misses) if (hits + misses) > 0 else 0

            analysis = {
                "hit_rate": hit_rate,
                "total_keys": len(keys),
                "key_patterns": dict(key_patterns),
                "memory_usage": info.get("used_memory_human", "0B"),
                "connected_clients": info.get("connected_clients", 0),
                "cache_efficiency_score": self._calculate_cache_efficiency(
                    hit_rate, len(keys)
                ),
            }

            return analysis

        except Exception as e:
            logger.error(f"Cache analysis failed: {e}")
            return {"error": str(e)}

    def _calculate_cache_efficiency(self, hit_rate: float, key_count: int) -> float:
        """Calculate overall cache efficiency score"""

        # Factors: hit rate (70%), key distribution (20%), utilization (10%)
        hit_score = hit_rate * 0.7

        # Optimal key count is between 1000-10000
        utilization_score = min(key_count / 10000, 1.0) * 0.1

        # Key distribution score (simplified)
        distribution_score = 0.2  # Would need more detailed analysis

        return hit_score + utilization_score + distribution_score

    def recommend_cache_strategies(
        self, analysis: Dict[str, Any]
    ) -> List[CacheStrategy]:
        """Recommend optimal cache strategies"""
        strategies = []

        hit_rate = analysis.get("hit_rate", 0)
        key_patterns = analysis.get("key_patterns", {})

        # Model response caching
        if hit_rate < 0.6:
            strategies.append(
                CacheStrategy(
                    cache_type="model_responses",
                    ttl_seconds=3600,  # 1 hour
                    max_size=10000,
                    eviction_policy="LRU",
                    hit_rate_target=0.75,
                )
            )

        # Flight search result caching
        if "flight_search" in key_patterns:
            strategies.append(
                CacheStrategy(
                    cache_type="flight_results",
                    ttl_seconds=1800,  # 30 minutes
                    max_size=5000,
                    eviction_policy="TTL",
                    hit_rate_target=0.60,
                )
            )

        # API authentication token caching
        strategies.append(
            CacheStrategy(
                cache_type="auth_tokens",
                ttl_seconds=3000,  # 50 minutes (tokens typically expire in 1 hour)
                max_size=100,
                eviction_policy="TTL",
                hit_rate_target=0.95,
            )
        )

        return strategies


class PerformanceOptimizationAgent:
    """
    Specialized agent for system performance optimization and model routing tuning.
    Implements Tu Agent's research findings for enterprise-grade performance.
    """

    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_client: Optional[redis.Redis] = None
        self.redis_url = redis_url

        self.performance_monitor = PerformanceMonitor()
        self.cascade_optimizer = ModelCascadeOptimizer()
        self.cache_optimizer: Optional[CacheOptimizer] = None

        # Performance targets (from Tu Agent research)
        self.performance_targets = {
            "p95_latency_ms": 1500,
            "error_rate": 0.001,
            "cost_per_request": 0.05,
            "cache_hit_rate": 0.75,
            "availability": 0.999,
        }

    async def __aenter__(self):
        """Async context manager entry"""
        await self._initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self._cleanup()

    async def _initialize(self):
        """Initialize Redis connection and cache optimizer"""
        try:
            self.redis_client = redis.from_url(self.redis_url, decode_responses=True)
            await self.redis_client.ping()
            self.cache_optimizer = CacheOptimizer(self.redis_client)
            logger.info("✅ Performance optimization agent initialized")
        except Exception as e:
            logger.warning(
                f"⚠️  Redis connection failed, running without cache optimization: {e}"
            )

    async def _cleanup(self):
        """Cleanup connections"""
        if self.redis_client:
            await self.redis_client.close()

    async def optimize_model_routing(
        self, routing_metrics: RoutingMetrics
    ) -> OptimizationPlan:
        """
        Analyze current routing performance and generate optimization plan
        """
        logger.info("🚀 Analyzing model routing performance")

        # Simulate routing data for analysis (in production, this would come from actual metrics)
        routing_data = self._generate_sample_routing_data(routing_metrics)

        # Analyze routing efficiency
        analysis = self.cascade_optimizer.analyze_routing_efficiency(routing_data)

        # Generate recommendations
        recommendations = self.cascade_optimizer.generate_routing_recommendations(
            analysis
        )

        # Add cache optimization recommendations
        if self.cache_optimizer:
            cache_analysis = await self.cache_optimizer.analyze_cache_patterns()
            cache_strategies = self.cache_optimizer.recommend_cache_strategies(
                cache_analysis
            )

            for strategy in cache_strategies:
                recommendations.append(
                    OptimizationRecommendation(
                        strategy=OptimizationStrategy.CACHING,
                        description=f"Implement {strategy.cache_type} caching strategy",
                        expected_improvement=f"Target {strategy.hit_rate_target:.0%} hit rate",
                        implementation_effort="Medium (2-3 days)",
                        priority=6,
                        estimated_savings={"latency": 0.3, "cost": 0.15},
                    )
                )

        # Calculate target performance
        target_performance = self._calculate_target_performance(
            routing_metrics, recommendations
        )

        # Create optimization plan
        plan = OptimizationPlan(
            recommendations=recommendations,
            current_performance=routing_metrics,
            target_performance=target_performance,
            implementation_timeline="2-3 weeks",
            cost_impact=self._calculate_cost_impact(recommendations),
        )

        # Save optimization plan
        await self._save_optimization_plan(plan)

        logger.info(
            f"📊 Optimization plan generated with {len(recommendations)} recommendations"
        )

        return plan

    def _generate_sample_routing_data(self, metrics: RoutingMetrics) -> List[Dict]:
        """Generate sample routing data based on current metrics"""
        routing_data = []

        # Distribute requests based on model usage
        for model, count in metrics.model_usage_distribution.items():
            for _ in range(count):
                # Simulate request data
                complexity = (
                    "simple" if model in ["gemini-pro", "gpt-3.5-turbo"] else "complex"
                )

                request = {
                    "selected_model": model,
                    "complexity": complexity,
                    "latency": metrics.avg_response_time_ms + (hash(model) % 500),
                    "cost": self._get_model_cost(model),
                    "success": True
                    if hash(model) % 10 > 0
                    else False,  # 90% success rate
                }
                routing_data.append(request)

        return routing_data

    def _get_model_cost(self, model: str) -> float:
        """Get cost per request for model"""
        cost_map = {
            "gpt-3.5-turbo": 0.001,
            "gpt-4-turbo": 0.03,
            "claude-3-sonnet": 0.003,
            "claude-3-opus": 0.015,
            "gemini-pro": 0.0005,
            "gemini-ultra": 0.002,
        }
        return cost_map.get(model, 0.005)  # default cost

    def _calculate_target_performance(
        self, current: RoutingMetrics, recommendations: List[OptimizationRecommendation]
    ) -> RoutingMetrics:
        """Calculate target performance after optimizations"""

        # Apply improvements from recommendations
        latency_improvement = sum(
            rec.estimated_savings.get("latency", 0) for rec in recommendations
        )
        cost_improvement = sum(
            rec.estimated_savings.get("cost", 0) for rec in recommendations
        )

        target = RoutingMetrics(
            total_requests=current.total_requests,
            avg_response_time_ms=current.avg_response_time_ms
            * (1 - latency_improvement),
            p95_response_time_ms=current.p95_response_time_ms
            * (1 - latency_improvement),
            p99_response_time_ms=current.p99_response_time_ms
            * (1 - latency_improvement),
            error_rate=min(current.error_rate, 0.001),  # Target error rate
            cost_per_request=current.cost_per_request * (1 - cost_improvement),
            model_usage_distribution=self._optimize_model_distribution(
                current.model_usage_distribution
            ),
            cache_hit_rate=min(
                0.85, current.cache_hit_rate + 0.2
            ),  # Improve cache hit rate
            timestamp=datetime.now().isoformat(),
        )

        return target

    def _optimize_model_distribution(
        self, current_dist: Dict[str, int]
    ) -> Dict[str, int]:
        """Optimize model usage distribution"""
        optimized = current_dist.copy()
        total_requests = sum(optimized.values())

        # Shift some requests from expensive to cheaper models
        if "gpt-4" in optimized and "gpt-3.5-turbo" in optimized:
            # Move 20% of GPT-4 requests to GPT-3.5
            shift_amount = int(optimized["gpt-4"] * 0.2)
            optimized["gpt-4"] -= shift_amount
            optimized["gpt-3.5-turbo"] += shift_amount

        if "claude-3-opus" in optimized and "claude-3-sonnet" in optimized:
            # Move 30% of Opus requests to Sonnet
            shift_amount = int(optimized["claude-3-opus"] * 0.3)
            optimized["claude-3-opus"] -= shift_amount
            optimized["claude-3-sonnet"] += shift_amount

        return optimized

    def _calculate_cost_impact(
        self, recommendations: List[OptimizationRecommendation]
    ) -> Dict[str, float]:
        """Calculate overall cost impact of recommendations"""
        return {
            "implementation_cost": len(recommendations)
            * 2000,  # $2000 per recommendation
            "monthly_savings": sum(
                rec.estimated_savings.get("cost", 0) * 1000 for rec in recommendations
            ),
            "roi_months": 3,  # Expected ROI timeframe
            "total_savings_annual": sum(
                rec.estimated_savings.get("cost", 0) * 12000 for rec in recommendations
            ),
        }

    async def tune_response_times(
        self, performance_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze performance data and provide tuning recommendations
        """
        logger.info("⚡ Analyzing response time performance")

        # Analyze current performance
        current_p95 = performance_data.get("p95_latency_ms", 2000)
        current_avg = performance_data.get("avg_latency_ms", 1200)
        error_rate = performance_data.get("error_rate", 0.01)

        tuning_recommendations = []

        # Latency optimization
        if current_p95 > self.performance_targets["p95_latency_ms"]:
            tuning_recommendations.extend(
                [
                    {
                        "category": "Model Routing",
                        "issue": "High p95 latency",
                        "recommendation": "Implement model cascade with faster fallbacks",
                        "expected_improvement": "30-50% p95 reduction",
                    },
                    {
                        "category": "Caching",
                        "issue": "Cache miss penalty",
                        "recommendation": "Pre-warm cache for common queries",
                        "expected_improvement": "20-30% average latency reduction",
                    },
                ]
            )

        # Error rate optimization
        if error_rate > self.performance_targets["error_rate"]:
            tuning_recommendations.extend(
                [
                    {
                        "category": "Resilience",
                        "issue": "High error rate",
                        "recommendation": "Implement circuit breakers and retries",
                        "expected_improvement": "90% error reduction",
                    }
                ]
            )

        # System resource optimization
        cpu_usage = psutil.cpu_percent()
        memory_usage = psutil.virtual_memory().percent

        if cpu_usage > 80:
            tuning_recommendations.append(
                {
                    "category": "System Resources",
                    "issue": "High CPU usage",
                    "recommendation": "Implement request queuing and load balancing",
                    "expected_improvement": "Stable CPU under 70%",
                }
            )

        if memory_usage > 85:
            tuning_recommendations.append(
                {
                    "category": "System Resources",
                    "issue": "High memory usage",
                    "recommendation": "Optimize cache size and implement memory monitoring",
                    "expected_improvement": "Memory usage under 80%",
                }
            )

        tuning_result = {
            "current_performance": performance_data,
            "target_performance": self.performance_targets,
            "recommendations": tuning_recommendations,
            "priority_actions": [
                rec
                for rec in tuning_recommendations
                if "High" in rec.get("category", "")
            ],
            "system_health": {
                "cpu_usage": cpu_usage,
                "memory_usage": memory_usage,
                "disk_usage": psutil.disk_usage("/").percent,
            },
        }

        return tuning_result

    async def implement_caching(self, cache_strategy: CacheStrategy) -> Dict[str, Any]:
        """
        Implement intelligent caching strategy
        """
        logger.info(f"💾 Implementing caching strategy: {cache_strategy.cache_type}")

        if not self.redis_client:
            return {"error": "Redis client not available"}

        try:
            # Configure cache settings
            cache_key_prefix = f"aicans:{cache_strategy.cache_type}"

            # Set up cache configuration
            cache_config = {
                "type": cache_strategy.cache_type,
                "ttl": cache_strategy.ttl_seconds,
                "max_size": cache_strategy.max_size,
                "eviction_policy": cache_strategy.eviction_policy,
                "hit_rate_target": cache_strategy.hit_rate_target,
            }

            # Save cache configuration
            await self.redis_client.set(
                f"{cache_key_prefix}:config",
                json.dumps(cache_config),
                ex=86400,  # Config expires in 24 hours
            )

            # Initialize cache monitoring
            await self.redis_client.set(f"{cache_key_prefix}:stats:hits", 0)
            await self.redis_client.set(f"{cache_key_prefix}:stats:misses", 0)

            implementation_result = {
                "status": "success",
                "cache_type": cache_strategy.cache_type,
                "configuration": cache_config,
                "monitoring_keys": [
                    f"{cache_key_prefix}:stats:hits",
                    f"{cache_key_prefix}:stats:misses",
                ],
            }

            logger.info(f"✅ Cache strategy implemented: {cache_strategy.cache_type}")
            return implementation_result

        except Exception as e:
            logger.error(f"❌ Cache implementation failed: {e}")
            return {"error": str(e)}

    async def _save_optimization_plan(self, plan: OptimizationPlan):
        """Save optimization plan to artifacts"""
        artifacts_dir = Path(os.getcwd()) / "artifacts"
        artifacts_dir.mkdir(exist_ok=True)

        plan_path = (
            artifacts_dir
            / f"optimization_plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

        # Convert plan to JSON-serializable format
        plan_data = {
            "recommendations": [
                {
                    "strategy": rec.strategy.value,
                    "description": rec.description,
                    "expected_improvement": rec.expected_improvement,
                    "implementation_effort": rec.implementation_effort,
                    "priority": rec.priority,
                    "estimated_savings": rec.estimated_savings,
                }
                for rec in plan.recommendations
            ],
            "current_performance": asdict(plan.current_performance),
            "target_performance": asdict(plan.target_performance),
            "implementation_timeline": plan.implementation_timeline,
            "cost_impact": plan.cost_impact,
            "generated_at": datetime.now().isoformat(),
        }

        with open(plan_path, "w", encoding="utf-8") as f:
            json.dump(plan_data, f, indent=2, ensure_ascii=False)

        logger.info(f"📄 Optimization plan saved: {plan_path}")


async def main():
    """Main execution for Performance Optimization Agent"""
    print("⚡ Performance Optimization Agent - Tu Agent Deployment")
    print("=" * 60)

    async with PerformanceOptimizationAgent() as agent:
        try:
            # Create sample routing metrics for demonstration
            sample_metrics = RoutingMetrics(
                total_requests=1000,
                avg_response_time_ms=1800,
                p95_response_time_ms=2500,
                p99_response_time_ms=4000,
                error_rate=0.02,
                cost_per_request=0.08,
                model_usage_distribution={
                    "gpt-4": 300,
                    "gpt-3.5-turbo": 400,
                    "claude-3-sonnet": 200,
                    "gemini-pro": 100,
                },
                cache_hit_rate=0.45,
                timestamp=datetime.now().isoformat(),
            )

            # Generate optimization plan
            plan = await agent.optimize_model_routing(sample_metrics)

            print(f"\n📊 Performance Optimization Analysis:")
            print(f"Current Performance:")
            print(f"  • P95 Latency: {sample_metrics.p95_response_time_ms}ms")
            print(f"  • Error Rate: {sample_metrics.error_rate:.1%}")
            print(f"  • Cost per Request: ${sample_metrics.cost_per_request:.3f}")
            print(f"  • Cache Hit Rate: {sample_metrics.cache_hit_rate:.1%}")

            print(f"\nTarget Performance:")
            print(
                f"  • P95 Latency: {plan.target_performance.p95_response_time_ms:.0f}ms"
            )
            print(f"  • Error Rate: {plan.target_performance.error_rate:.1%}")
            print(
                f"  • Cost per Request: ${plan.target_performance.cost_per_request:.3f}"
            )
            print(f"  • Cache Hit Rate: {plan.target_performance.cache_hit_rate:.1%}")

            print(f"\n🔧 Top Optimization Recommendations:")
            for i, rec in enumerate(plan.recommendations[:3], 1):
                print(f"   {i}. {rec.description}")
                print(f"      Strategy: {rec.strategy.value}")
                print(f"      Expected: {rec.expected_improvement}")
                print(f"      Effort: {rec.implementation_effort}")
                print(f"      Priority: {rec.priority}/10")

            print(f"\n💰 Cost Impact:")
            print(
                f"  • Implementation Cost: ${plan.cost_impact['implementation_cost']:,.0f}"
            )
            print(
                f"  • Annual Savings: ${plan.cost_impact['total_savings_annual']:,.0f}"
            )
            print(f"  • ROI Timeline: {plan.cost_impact['roi_months']} months")

            print(f"\n✅ Performance Optimization Agent deployment complete")

        except Exception as e:
            logger.error(f"❌ Performance Optimization Agent failed: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(main())
