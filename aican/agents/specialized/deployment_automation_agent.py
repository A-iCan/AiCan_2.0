#!/usr/bin/env python3
"""
Enterprise Deployment Automation Agent

Implements advanced deployment strategies including canary deployments,
blue-green deployments, feature flags, and automated rollback capabilities
based on the code quality analysis findings.

Features:
- Progressive canary deployments with traffic shifting
- Blue-green deployment orchestration
- Feature flag management
- Automated rollback on metric degradation
- Health check automation
- A/B testing infrastructure
"""

import asyncio
import hashlib
import json
import logging
import os
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Protocol, Tuple

logger = logging.getLogger(__name__)


class DeploymentStrategy(Enum):
    """Deployment strategy types"""

    CANARY = "canary"
    BLUE_GREEN = "blue_green"
    ROLLING = "rolling"
    RECREATE = "recreate"
    A_B_TESTING = "a_b_testing"
    FEATURE_FLAG = "feature_flag"


class DeploymentStatus(Enum):
    """Deployment status"""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    CANARY_ANALYSIS = "canary_analysis"
    ROLLING_BACK = "rolling_back"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class HealthCheckType(Enum):
    """Health check types"""

    LIVENESS = "liveness"
    READINESS = "readiness"
    STARTUP = "startup"
    CUSTOM = "custom"


@dataclass
class CanaryConfig:
    """Canary deployment configuration"""

    initial_traffic_percentage: float = 5.0
    traffic_increment: float = 10.0
    increment_interval_seconds: int = 300
    max_traffic_percentage: float = 100.0
    analysis_duration_seconds: int = 600
    success_criteria: Dict[str, Any] = field(default_factory=dict)
    rollback_criteria: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BlueGreenConfig:
    """Blue-green deployment configuration"""

    switch_strategy: str = "immediate"  # immediate, gradual
    validation_period_seconds: int = 300
    rollback_on_failure: bool = True
    health_check_retries: int = 5
    health_check_interval: int = 30


@dataclass
class FeatureFlag:
    """Feature flag configuration"""

    name: str
    enabled: bool
    rollout_percentage: float
    user_segments: List[str]
    conditions: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any]


@dataclass
class DeploymentMetrics:
    """Deployment metrics"""

    success_rate: float
    latency_p50: float
    latency_p95: float
    latency_p99: float
    error_rate: float
    throughput: float
    cpu_usage: float
    memory_usage: float
    custom_metrics: Dict[str, float]


@dataclass
class HealthCheck:
    """Health check configuration"""

    name: str
    type: HealthCheckType
    endpoint: str
    interval_seconds: int
    timeout_seconds: int
    success_threshold: int
    failure_threshold: int
    custom_validators: List[callable]


# Protocol definitions for SOLID compliance
class IMetricsCollector(Protocol):
    """Metrics collector interface"""

    async def collect_metrics(self, deployment_id: str) -> DeploymentMetrics:
        """Collect deployment metrics"""
        ...


class IHealthChecker(Protocol):
    """Health checker interface"""

    async def check_health(self, endpoint: str) -> Tuple[bool, Dict[str, Any]]:
        """Check endpoint health"""
        ...


class ITrafficManager(Protocol):
    """Traffic management interface"""

    async def shift_traffic(self, percentage: float, target: str) -> bool:
        """Shift traffic to target"""
        ...


class IFeatureFlagManager(Protocol):
    """Feature flag management interface"""

    async def get_flag_status(self, flag_name: str, context: Dict[str, Any]) -> bool:
        """Get feature flag status"""
        ...


class DefaultMetricsCollector:
    """Default implementation of metrics collector"""

    async def collect_metrics(self, deployment_id: str) -> DeploymentMetrics:
        """Collect deployment metrics (simulated)"""
        # Simulate metric collection
        await asyncio.sleep(0.1)

        return DeploymentMetrics(
            success_rate=99.5 + random.uniform(-0.5, 0.5),
            latency_p50=50 + random.uniform(-5, 5),
            latency_p95=150 + random.uniform(-10, 10),
            latency_p99=300 + random.uniform(-20, 20),
            error_rate=0.5 + random.uniform(-0.3, 0.3),
            throughput=1000 + random.uniform(-50, 50),
            cpu_usage=45 + random.uniform(-10, 10),
            memory_usage=60 + random.uniform(-5, 5),
            custom_metrics={},
        )


class DefaultHealthChecker:
    """Default implementation of health checker"""

    async def check_health(self, endpoint: str) -> Tuple[bool, Dict[str, Any]]:
        """Check endpoint health (simulated)"""
        await asyncio.sleep(0.05)

        # Simulate health check with 95% success rate
        is_healthy = random.random() > 0.05

        return is_healthy, {
            "endpoint": endpoint,
            "status": "healthy" if is_healthy else "unhealthy",
            "response_time": random.uniform(10, 100),
            "timestamp": datetime.now().isoformat(),
        }


class DefaultTrafficManager:
    """Default implementation of traffic manager"""

    def __init__(self):
        self.current_traffic_distribution = {"old": 100.0, "new": 0.0}

    async def shift_traffic(self, percentage: float, target: str) -> bool:
        """Shift traffic to target (simulated)"""
        await asyncio.sleep(0.1)

        if target == "new":
            self.current_traffic_distribution["new"] = percentage
            self.current_traffic_distribution["old"] = 100 - percentage
        else:
            self.current_traffic_distribution["old"] = percentage
            self.current_traffic_distribution["new"] = 100 - percentage

        logger.info(f"Traffic shifted: {self.current_traffic_distribution}")
        return True


class DefaultFeatureFlagManager:
    """Default implementation of feature flag manager"""

    def __init__(self):
        self.flags: Dict[str, FeatureFlag] = {}

    async def get_flag_status(self, flag_name: str, context: Dict[str, Any]) -> bool:
        """Get feature flag status"""
        if flag_name not in self.flags:
            return False

        flag = self.flags[flag_name]

        # Check if flag is enabled
        if not flag.enabled:
            return False

        # Check user segment
        user_segment = context.get("user_segment", "default")
        if flag.user_segments and user_segment not in flag.user_segments:
            return False

        # Check rollout percentage
        user_id = context.get("user_id", "")
        if user_id:
            hash_value = int(hashlib.sha256(user_id.encode()).hexdigest(), 16)
            user_percentage = (hash_value % 100) / 100.0
            if user_percentage > flag.rollout_percentage / 100.0:
                return False

        return True

    def add_flag(self, flag: FeatureFlag):
        """Add feature flag"""
        self.flags[flag.name] = flag


class DeploymentAutomationAgent:
    """
    Enterprise-grade deployment automation agent implementing
    advanced deployment strategies and quality gates.

    This agent follows SOLID principles with dependency injection
    and interface segregation.
    """

    def __init__(
        self,
        metrics_collector: Optional[IMetricsCollector] = None,
        health_checker: Optional[IHealthChecker] = None,
        traffic_manager: Optional[ITrafficManager] = None,
        feature_flag_manager: Optional[IFeatureFlagManager] = None,
    ):
        # Use dependency injection for testability
        self.metrics_collector = metrics_collector or DefaultMetricsCollector()
        self.health_checker = health_checker or DefaultHealthChecker()
        self.traffic_manager = traffic_manager or DefaultTrafficManager()
        self.feature_flag_manager = feature_flag_manager or DefaultFeatureFlagManager()

        # Deployment tracking
        self.active_deployments: Dict[str, Dict[str, Any]] = {}
        self.deployment_history: List[Dict[str, Any]] = []

        # Quality gates configuration
        self.quality_gates = {
            "min_success_rate": 99.0,
            "max_error_rate": 1.0,
            "max_latency_p99": 500,
            "min_health_check_pass_rate": 95.0,
            "required_test_coverage": 90.0,
        }

        # Canary analysis thresholds
        self.canary_thresholds = {
            "error_rate_increase": 0.5,  # Max 0.5% increase
            "latency_increase_percentage": 10.0,  # Max 10% increase
            "success_rate_decrease": 1.0,  # Max 1% decrease
        }

    async def deploy(
        self,
        deployment_id: str,
        application: str,
        version: str,
        strategy: DeploymentStrategy,
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Execute deployment with specified strategy.

        Args:
            deployment_id: Unique deployment identifier
            application: Application name
            version: Version to deploy
            strategy: Deployment strategy
            config: Strategy-specific configuration

        Returns:
            Deployment result with status and metrics
        """
        logger.info(
            f"Starting deployment {deployment_id} with strategy {strategy.value}"
        )

        # Create deployment record
        deployment = {
            "id": deployment_id,
            "application": application,
            "version": version,
            "strategy": strategy.value,
            "status": DeploymentStatus.PENDING.value,
            "started_at": datetime.now().isoformat(),
            "config": config or {},
            "metrics": {},
            "events": [],
        }

        self.active_deployments[deployment_id] = deployment

        try:
            # Execute deployment based on strategy
            if strategy == DeploymentStrategy.CANARY:
                result = await self._deploy_canary(deployment)
            elif strategy == DeploymentStrategy.BLUE_GREEN:
                result = await self._deploy_blue_green(deployment)
            elif strategy == DeploymentStrategy.FEATURE_FLAG:
                result = await self._deploy_with_feature_flags(deployment)
            elif strategy == DeploymentStrategy.A_B_TESTING:
                result = await self._deploy_ab_testing(deployment)
            else:
                result = await self._deploy_standard(deployment)

            # Update deployment status
            deployment["status"] = DeploymentStatus.COMPLETED.value
            deployment["completed_at"] = datetime.now().isoformat()
            deployment["result"] = result

            # Archive to history
            self.deployment_history.append(deployment)
            del self.active_deployments[deployment_id]

            logger.info(f"Deployment {deployment_id} completed successfully")
            return result

        except Exception as e:
            logger.error(f"Deployment {deployment_id} failed: {e}")

            # Trigger rollback
            await self._rollback_deployment(deployment, str(e))

            deployment["status"] = DeploymentStatus.FAILED.value
            deployment["error"] = str(e)
            deployment["failed_at"] = datetime.now().isoformat()

            raise

    async def _deploy_canary(self, deployment: Dict[str, Any]) -> Dict[str, Any]:
        """Execute canary deployment with progressive traffic shifting"""
        config = CanaryConfig(**deployment.get("config", {}))

        logger.info(f"Starting canary deployment for {deployment['id']}")

        # Phase 1: Deploy canary instance
        deployment["status"] = DeploymentStatus.IN_PROGRESS.value
        await self._deploy_instance(
            deployment["application"], deployment["version"], "canary"
        )

        # Phase 2: Initial traffic shift
        current_traffic = config.initial_traffic_percentage
        await self.traffic_manager.shift_traffic(current_traffic, "new")

        deployment["events"].append(
            {
                "type": "traffic_shifted",
                "percentage": current_traffic,
                "timestamp": datetime.now().isoformat(),
            }
        )

        # Phase 3: Progressive traffic increase with analysis
        deployment["status"] = DeploymentStatus.CANARY_ANALYSIS.value

        baseline_metrics = await self.metrics_collector.collect_metrics(
            deployment["id"]
        )

        while current_traffic < config.max_traffic_percentage:
            # Wait for increment interval
            await asyncio.sleep(config.increment_interval_seconds)

            # Collect and analyze metrics
            current_metrics = await self.metrics_collector.collect_metrics(
                deployment["id"]
            )

            # Check rollback criteria
            if await self._should_rollback(baseline_metrics, current_metrics):
                logger.warning(
                    f"Canary analysis failed for {deployment['id']}, rolling back"
                )
                await self._rollback_deployment(
                    deployment, "Canary metrics degradation"
                )
                return {"status": "rolled_back", "reason": "metrics_degradation"}

            # Check success criteria
            if self._meets_success_criteria(current_metrics, config.success_criteria):
                # Increase traffic
                current_traffic = min(
                    current_traffic + config.traffic_increment,
                    config.max_traffic_percentage,
                )
                await self.traffic_manager.shift_traffic(current_traffic, "new")

                deployment["events"].append(
                    {
                        "type": "traffic_increased",
                        "percentage": current_traffic,
                        "metrics": current_metrics.__dict__,
                        "timestamp": datetime.now().isoformat(),
                    }
                )

                logger.info(f"Canary traffic increased to {current_traffic}%")
            else:
                # Hold current traffic level
                logger.info(f"Holding canary traffic at {current_traffic}%")

        # Phase 4: Full promotion
        logger.info(
            f"Canary deployment {deployment['id']} successful, promoting to 100%"
        )

        return {
            "status": "success",
            "strategy": "canary",
            "final_metrics": current_metrics.__dict__,
            "traffic_progression": deployment["events"],
        }

    async def _deploy_blue_green(self, deployment: Dict[str, Any]) -> Dict[str, Any]:
        """Execute blue-green deployment with instant switchover"""
        config = BlueGreenConfig(**deployment.get("config", {}))

        logger.info(f"Starting blue-green deployment for {deployment['id']}")

        # Phase 1: Deploy green environment
        deployment["status"] = DeploymentStatus.IN_PROGRESS.value
        await self._deploy_instance(
            deployment["application"], deployment["version"], "green"
        )

        # Phase 2: Health checks on green
        health_passed = await self._validate_health(
            f"{deployment['application']}-green",
            config.health_check_retries,
            config.health_check_interval,
        )

        if not health_passed:
            raise Exception("Green environment health checks failed")

        deployment["events"].append(
            {"type": "green_validated", "timestamp": datetime.now().isoformat()}
        )

        # Phase 3: Switch traffic to green
        if config.switch_strategy == "immediate":
            await self.traffic_manager.shift_traffic(100.0, "new")
        else:
            # Gradual switch
            for percentage in [25, 50, 75, 100]:
                await self.traffic_manager.shift_traffic(percentage, "new")
                await asyncio.sleep(60)  # Monitor for 1 minute at each level

                metrics = await self.metrics_collector.collect_metrics(deployment["id"])
                if not self._meets_quality_gates(metrics):
                    if config.rollback_on_failure:
                        await self._rollback_deployment(
                            deployment, "Quality gate failure"
                        )
                        return {
                            "status": "rolled_back",
                            "reason": "quality_gate_failure",
                        }

        deployment["events"].append(
            {"type": "traffic_switched", "timestamp": datetime.now().isoformat()}
        )

        # Phase 4: Validation period
        await asyncio.sleep(config.validation_period_seconds)

        final_metrics = await self.metrics_collector.collect_metrics(deployment["id"])

        if self._meets_quality_gates(final_metrics):
            # Phase 5: Decommission blue environment
            await self._decommission_instance(deployment["application"], "blue")

            return {
                "status": "success",
                "strategy": "blue_green",
                "final_metrics": final_metrics.__dict__,
            }
        else:
            if config.rollback_on_failure:
                await self._rollback_deployment(
                    deployment, "Post-switch validation failed"
                )
                return {"status": "rolled_back", "reason": "validation_failed"}
            else:
                return {
                    "status": "completed_with_warnings",
                    "warnings": ["Quality gates not met but rollback disabled"],
                }

    async def _deploy_with_feature_flags(
        self, deployment: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Deploy with feature flag control"""
        logger.info(f"Starting feature flag deployment for {deployment['id']}")

        # Create feature flags for new features
        features = deployment.get("config", {}).get("features", [])

        for feature_config in features:
            flag = FeatureFlag(
                name=feature_config["name"],
                enabled=feature_config.get("enabled", False),
                rollout_percentage=feature_config.get("rollout_percentage", 0.0),
                user_segments=feature_config.get("user_segments", []),
                conditions=feature_config.get("conditions", {}),
                created_at=datetime.now(),
                updated_at=datetime.now(),
                metadata=feature_config.get("metadata", {}),
            )

            if isinstance(self.feature_flag_manager, DefaultFeatureFlagManager):
                self.feature_flag_manager.add_flag(flag)

            deployment["events"].append(
                {
                    "type": "feature_flag_created",
                    "flag_name": flag.name,
                    "rollout_percentage": flag.rollout_percentage,
                    "timestamp": datetime.now().isoformat(),
                }
            )

        # Deploy application
        await self._deploy_instance(
            deployment["application"], deployment["version"], "production"
        )

        # Progressive feature enablement
        for feature_config in features:
            if feature_config.get("progressive_rollout", False):
                await self._progressive_feature_rollout(
                    feature_config["name"], deployment["id"]
                )

        return {
            "status": "success",
            "strategy": "feature_flag",
            "deployed_features": [f["name"] for f in features],
        }

    async def _deploy_ab_testing(self, deployment: Dict[str, Any]) -> Dict[str, Any]:
        """Deploy with A/B testing configuration"""
        logger.info(f"Starting A/B testing deployment for {deployment['id']}")

        # Configure A/B test variants
        variants = deployment.get("config", {}).get("variants", [])

        for variant in variants:
            await self._deploy_instance(
                deployment["application"], variant["version"], variant["name"]
            )

            # Set traffic allocation
            await self.traffic_manager.shift_traffic(
                variant["traffic_percentage"], variant["name"]
            )

            deployment["events"].append(
                {
                    "type": "variant_deployed",
                    "variant": variant["name"],
                    "traffic": variant["traffic_percentage"],
                    "timestamp": datetime.now().isoformat(),
                }
            )

        # Monitor and collect metrics for analysis
        test_duration = deployment.get("config", {}).get("test_duration_seconds", 3600)
        await asyncio.sleep(test_duration)

        # Analyze results
        variant_metrics = {}
        for variant in variants:
            metrics = await self.metrics_collector.collect_metrics(
                f"{deployment['id']}_{variant['name']}"
            )
            variant_metrics[variant["name"]] = metrics

        # Determine winner
        winner = self._determine_ab_winner(variant_metrics)

        # Promote winner to 100% traffic
        await self.traffic_manager.shift_traffic(100.0, winner)

        return {
            "status": "success",
            "strategy": "a_b_testing",
            "winner": winner,
            "variant_metrics": {k: v.__dict__ for k, v in variant_metrics.items()},
        }

    async def _deploy_standard(self, deployment: Dict[str, Any]) -> Dict[str, Any]:
        """Standard deployment without advanced strategies"""
        logger.info(f"Starting standard deployment for {deployment['id']}")

        await self._deploy_instance(
            deployment["application"], deployment["version"], "production"
        )

        # Validate deployment
        health_passed = await self._validate_health(
            deployment["application"], retries=5, interval=30
        )

        if not health_passed:
            raise Exception("Deployment health checks failed")

        metrics = await self.metrics_collector.collect_metrics(deployment["id"])

        if self._meets_quality_gates(metrics):
            return {
                "status": "success",
                "strategy": "standard",
                "metrics": metrics.__dict__,
            }
        else:
            raise Exception("Quality gates not met")

    async def _should_rollback(
        self, baseline: DeploymentMetrics, current: DeploymentMetrics
    ) -> bool:
        """Determine if rollback is needed based on metrics"""
        # Check error rate increase
        error_rate_increase = current.error_rate - baseline.error_rate
        if error_rate_increase > self.canary_thresholds["error_rate_increase"]:
            logger.warning(f"Error rate increased by {error_rate_increase}%")
            return True

        # Check latency increase
        latency_increase = (
            (current.latency_p99 - baseline.latency_p99) / baseline.latency_p99
        ) * 100
        if latency_increase > self.canary_thresholds["latency_increase_percentage"]:
            logger.warning(f"Latency increased by {latency_increase}%")
            return True

        # Check success rate decrease
        success_rate_decrease = baseline.success_rate - current.success_rate
        if success_rate_decrease > self.canary_thresholds["success_rate_decrease"]:
            logger.warning(f"Success rate decreased by {success_rate_decrease}%")
            return True

        return False

    def _meets_success_criteria(
        self, metrics: DeploymentMetrics, criteria: Dict[str, Any]
    ) -> bool:
        """Check if metrics meet success criteria"""
        # Use configured criteria or defaults
        min_success_rate = criteria.get(
            "min_success_rate", self.quality_gates["min_success_rate"]
        )
        max_error_rate = criteria.get(
            "max_error_rate", self.quality_gates["max_error_rate"]
        )
        max_latency = criteria.get(
            "max_latency_p99", self.quality_gates["max_latency_p99"]
        )

        return (
            metrics.success_rate >= min_success_rate
            and metrics.error_rate <= max_error_rate
            and metrics.latency_p99 <= max_latency
        )

    def _meets_quality_gates(self, metrics: DeploymentMetrics) -> bool:
        """Check if metrics meet quality gates"""
        return self._meets_success_criteria(metrics, self.quality_gates)

    def _determine_ab_winner(
        self, variant_metrics: Dict[str, DeploymentMetrics]
    ) -> str:
        """Determine A/B test winner based on metrics"""
        best_variant = None
        best_score = float("-inf")

        for variant, metrics in variant_metrics.items():
            # Calculate composite score (customize based on business goals)
            score = (
                metrics.success_rate * 2
                + (100 - metrics.error_rate)  # Weight success rate higher
                + (1000 / metrics.latency_p99) * 10
                + metrics.throughput / 100  # Lower latency is better
            )

            if score > best_score:
                best_score = score
                best_variant = variant

        return best_variant

    async def _progressive_feature_rollout(self, feature_name: str, deployment_id: str):
        """Progressive rollout of a feature flag"""
        rollout_stages = [10, 25, 50, 75, 100]  # Percentage stages

        for percentage in rollout_stages:
            # Update flag rollout percentage
            if isinstance(self.feature_flag_manager, DefaultFeatureFlagManager):
                if feature_name in self.feature_flag_manager.flags:
                    flag = self.feature_flag_manager.flags[feature_name]
                    flag.rollout_percentage = percentage
                    flag.updated_at = datetime.now()

            logger.info(f"Feature {feature_name} rolled out to {percentage}%")

            # Monitor for issues
            await asyncio.sleep(300)  # 5 minutes per stage

            metrics = await self.metrics_collector.collect_metrics(deployment_id)
            if not self._meets_quality_gates(metrics):
                logger.warning(
                    f"Feature {feature_name} rollout halted at {percentage}%"
                )
                break

    async def _validate_health(
        self, endpoint: str, retries: int, interval: int
    ) -> bool:
        """Validate endpoint health with retries"""
        for attempt in range(retries):
            is_healthy, details = await self.health_checker.check_health(endpoint)

            if is_healthy:
                return True

            logger.warning(f"Health check attempt {attempt + 1} failed: {details}")

            if attempt < retries - 1:
                await asyncio.sleep(interval)

        return False

    async def _deploy_instance(self, application: str, version: str, environment: str):
        """Deploy application instance (simulated)"""
        logger.info(f"Deploying {application}:{version} to {environment}")
        await asyncio.sleep(2)  # Simulate deployment time

    async def _decommission_instance(self, application: str, environment: str):
        """Decommission application instance (simulated)"""
        logger.info(f"Decommissioning {application} from {environment}")
        await asyncio.sleep(1)

    async def _rollback_deployment(self, deployment: Dict[str, Any], reason: str):
        """Rollback deployment"""
        deployment["status"] = DeploymentStatus.ROLLING_BACK.value
        deployment["rollback_reason"] = reason
        deployment["rollback_started_at"] = datetime.now().isoformat()

        logger.info(f"Rolling back deployment {deployment['id']}: {reason}")

        # Shift all traffic back to old version
        await self.traffic_manager.shift_traffic(100.0, "old")

        # Decommission new instances
        await self._decommission_instance(deployment["application"], "new")

        deployment["status"] = DeploymentStatus.ROLLED_BACK.value
        deployment["rollback_completed_at"] = datetime.now().isoformat()

        deployment["events"].append(
            {
                "type": "rollback_completed",
                "reason": reason,
                "timestamp": datetime.now().isoformat(),
            }
        )

    def get_deployment_status(self, deployment_id: str) -> Optional[Dict[str, Any]]:
        """Get current deployment status"""
        if deployment_id in self.active_deployments:
            return self.active_deployments[deployment_id]

        # Check history
        for deployment in self.deployment_history:
            if deployment["id"] == deployment_id:
                return deployment

        return None

    def get_active_deployments(self) -> List[Dict[str, Any]]:
        """Get all active deployments"""
        return list(self.active_deployments.values())

    def get_deployment_metrics(self) -> Dict[str, Any]:
        """Get overall deployment metrics"""
        total = len(self.deployment_history)
        if total == 0:
            return {"total_deployments": 0, "success_rate": 0, "average_duration": 0}

        successful = sum(
            1
            for d in self.deployment_history
            if d["status"] == DeploymentStatus.COMPLETED.value
        )

        durations = []
        for deployment in self.deployment_history:
            if "completed_at" in deployment and "started_at" in deployment:
                start = datetime.fromisoformat(deployment["started_at"])
                end = datetime.fromisoformat(deployment["completed_at"])
                durations.append((end - start).total_seconds())

        return {
            "total_deployments": total,
            "successful_deployments": successful,
            "failed_deployments": total - successful,
            "success_rate": (successful / total) * 100,
            "average_duration_seconds": sum(durations) / len(durations)
            if durations
            else 0,
            "active_deployments": len(self.active_deployments),
            "deployment_strategies_used": list(
                set(d.get("strategy", "unknown") for d in self.deployment_history)
            ),
        }


# Example usage and testing
async def example_deployment():
    """Example deployment scenarios"""
    agent = DeploymentAutomationAgent()

    # Example 1: Canary deployment
    canary_config = {
        "initial_traffic_percentage": 5.0,
        "traffic_increment": 20.0,
        "increment_interval_seconds": 60,  # Fast for demo
        "success_criteria": {"min_success_rate": 98.0, "max_error_rate": 2.0},
    }

    try:
        result = await agent.deploy(
            deployment_id="deploy-001",
            application="api-service",
            version="v2.0.0",
            strategy=DeploymentStrategy.CANARY,
            config=canary_config,
        )
        print(f"Canary deployment result: {json.dumps(result, indent=2)}")
    except Exception as e:
        print(f"Deployment failed: {e}")

    # Example 2: Blue-green deployment
    blue_green_config = {
        "switch_strategy": "gradual",
        "validation_period_seconds": 60,
        "rollback_on_failure": True,
    }

    try:
        result = await agent.deploy(
            deployment_id="deploy-002",
            application="web-frontend",
            version="v3.1.0",
            strategy=DeploymentStrategy.BLUE_GREEN,
            config=blue_green_config,
        )
        print(f"Blue-green deployment result: {json.dumps(result, indent=2)}")
    except Exception as e:
        print(f"Deployment failed: {e}")

    # Get deployment metrics
    metrics = agent.get_deployment_metrics()
    print(f"Deployment metrics: {json.dumps(metrics, indent=2)}")


if __name__ == "__main__":
    # Run example
    asyncio.run(example_deployment())
