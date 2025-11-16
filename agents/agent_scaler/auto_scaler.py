"""
AutoScaler (H68): Automatic scaling based on queue depth and latency metrics.

Design Pattern: Google Vertex AI Auto-Scaling + AWS Auto Scaling Groups
Reference:
- Google: https://cloud.google.com/agent-builder/agent-engine/optimize-runtime
- AWS: https://aws.amazon.com/autoscaling/

Key Features:
- Queue-based scaling (add agents when queue depth high)
- Latency-based scaling (add agents when P95 latency degrades)
- Cool-down periods to prevent thrashing
- Integration with H67 SLI metrics

Scaling Rules:
- Scale Up: queue_depth > threshold OR p95_latency > SLO
- Scale Down: queue_depth < threshold AND p95_latency < SLO * 0.7
- Cool-down: 60s after scale up, 180s after scale down
"""

import asyncio
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

@dataclass
class AutoScalingPolicy:
    """Auto-scaling policy configuration"""
    # Queue-based scaling
    target_queue_depth: int = 10  # Scale up if queue > this
    min_queue_depth: int = 2  # Scale down if queue < this

    # Latency-based scaling
    target_p95_latency_ms: float = 2000.0  # 2s SLO
    scale_down_latency_factor: float = 0.7  # Scale down if latency < 70% of SLO

    # Pool size limits
    min_pool_size: int = 2
    max_pool_size: int = 10

    # Cool-down periods (prevent thrashing)
    scale_up_cooldown_seconds: int = 60
    scale_down_cooldown_seconds: int = 180

    # Scaling increments
    scale_up_increment: int = 2  # Add 2 agents at a time
    scale_down_increment: int = 1  # Remove 1 agent at a time


class AutoScaler:
    """
    Automatic scaling controller for agent pools.

    Pattern: Google Vertex AI Auto-Scaling + AWS Auto Scaling Groups

    Scaling Logic:
    1. Monitor queue depth and P95 latency
    2. Scale up if either metric exceeds threshold
    3. Scale down if both metrics are well below threshold
    4. Respect cool-down periods to prevent oscillation
    """

    def __init__(self, policy: Optional[AutoScalingPolicy] = None):
        """
        Initialize auto-scaler.

        Args:
            policy: Auto-scaling policy (uses defaults if None)
        """
        self.policy = policy or AutoScalingPolicy()

        # Scaling state
        self.last_scale_up_time: Optional[datetime] = None
        self.last_scale_down_time: Optional[datetime] = None

        # Metrics history (for trend analysis)
        self.queue_depth_history = []
        self.latency_history = []
        self.max_history_size = 100

        print(f"[AutoScaler] Initialized with policy:")
        print(f"  Target queue depth: {self.policy.target_queue_depth}")
        print(f"  Target P95 latency: {self.policy.target_p95_latency_ms}ms")
        print(f"  Pool size: {self.policy.min_pool_size}-{self.policy.max_pool_size}")

    def evaluate_scaling_decision(
        self,
        current_pool_size: int,
        queue_depth: int,
        p95_latency_ms: float,
    ) -> int:
        """
        Determine if scaling is needed.

        Args:
            current_pool_size: Current number of agent instances
            queue_depth: Current queue depth (pending requests)
            p95_latency_ms: Current P95 latency

        Returns:
            Delta for pool size (+2 = scale up by 2, -1 = scale down by 1, 0 = no change)
        """
        now = datetime.utcnow()

        # Record metrics
        self.queue_depth_history.append(queue_depth)
        self.latency_history.append(p95_latency_ms)

        # Trim history
        if len(self.queue_depth_history) > self.max_history_size:
            self.queue_depth_history.pop(0)
            self.latency_history.pop(0)

        # Check cool-down periods
        in_scale_up_cooldown = (
            self.last_scale_up_time and
            (now - self.last_scale_up_time).total_seconds() < self.policy.scale_up_cooldown_seconds
        )

        in_scale_down_cooldown = (
            self.last_scale_down_time and
            (now - self.last_scale_down_time).total_seconds() < self.policy.scale_down_cooldown_seconds
        )

        # Evaluate scale up conditions
        should_scale_up = (
            queue_depth > self.policy.target_queue_depth or
            p95_latency_ms > self.policy.target_p95_latency_ms
        )

        if should_scale_up and not in_scale_up_cooldown:
            if current_pool_size < self.policy.max_pool_size:
                self.last_scale_up_time = now
                scale_delta = min(
                    self.policy.scale_up_increment,
                    self.policy.max_pool_size - current_pool_size
                )
                print(f"[AutoScaler] 📈 Scale UP decision: +{scale_delta} agents")
                print(f"  Reason: queue_depth={queue_depth} (target={self.policy.target_queue_depth}), "
                      f"p95_latency={p95_latency_ms:.0f}ms (target={self.policy.target_p95_latency_ms:.0f}ms)")
                return scale_delta

        # Evaluate scale down conditions
        scale_down_latency_threshold = self.policy.target_p95_latency_ms * self.policy.scale_down_latency_factor

        should_scale_down = (
            queue_depth < self.policy.min_queue_depth and
            p95_latency_ms < scale_down_latency_threshold
        )

        if should_scale_down and not in_scale_down_cooldown:
            if current_pool_size > self.policy.min_pool_size:
                self.last_scale_down_time = now
                scale_delta = -min(
                    self.policy.scale_down_increment,
                    current_pool_size - self.policy.min_pool_size
                )
                print(f"[AutoScaler] 📉 Scale DOWN decision: {scale_delta} agents")
                print(f"  Reason: queue_depth={queue_depth} (min={self.policy.min_queue_depth}), "
                      f"p95_latency={p95_latency_ms:.0f}ms (threshold={scale_down_latency_threshold:.0f}ms)")
                return scale_delta

        # No scaling needed
        return 0

    def get_metrics(self) -> dict:
        """Get auto-scaler metrics for H67 monitoring"""
        if not self.queue_depth_history:
            return {
                "avg_queue_depth": 0,
                "avg_p95_latency_ms": 0,
                "last_scale_up": None,
                "last_scale_down": None,
            }

        return {
            "avg_queue_depth": sum(self.queue_depth_history) / len(self.queue_depth_history),
            "avg_p95_latency_ms": sum(self.latency_history) / len(self.latency_history),
            "last_scale_up": self.last_scale_up_time.isoformat() if self.last_scale_up_time else None,
            "last_scale_down": self.last_scale_down_time.isoformat() if self.last_scale_down_time else None,
            "history_size": len(self.queue_depth_history),
        }


if __name__ == "__main__":
    """Self-test: Verify auto-scaler logic"""
    print("\n" + "=" * 60)
    print("AutoScaler Self-Test")
    print("=" * 60)

    # Create auto-scaler
    scaler = AutoScaler()

    # Test scaling up scenario
    print("\n[Test 1] High queue depth triggers scale up:")
    decision = scaler.evaluate_scaling_decision(
        current_pool_size=4,
        queue_depth=25,  # Above target of 10
        p95_latency_ms=1500.0,  # Below target
    )
    assert decision > 0, "Should scale up when queue depth high"
    print(f"  ✅ Decision: {decision:+d} agents")

    # Test scaling down scenario (after cool-down)
    print("\n[Test 2] Low metrics trigger scale down:")
    scaler.last_scale_down_time = datetime.utcnow() - timedelta(seconds=200)  # Past cool-down

    decision = scaler.evaluate_scaling_decision(
        current_pool_size=6,
        queue_depth=1,  # Below minimum of 2
        p95_latency_ms=800.0,  # Well below target
    )
    assert decision < 0, "Should scale down when metrics low"
    print(f"  ✅ Decision: {decision:+d} agents")

    # Test no change scenario
    print("\n[Test 3] Optimal metrics maintain pool size:")
    decision = scaler.evaluate_scaling_decision(
        current_pool_size=4,
        queue_depth=5,  # Within range
        p95_latency_ms=1200.0,  # Within range
    )
    assert decision == 0, "Should not scale when metrics optimal"
    print(f"  ✅ Decision: {decision:+d} agents (no change)")

    # Test cool-down prevents thrashing
    print("\n[Test 4] Cool-down prevents immediate re-scaling:")
    scaler.last_scale_up_time = datetime.utcnow()  # Just scaled up

    decision = scaler.evaluate_scaling_decision(
        current_pool_size=4,
        queue_depth=25,  # Would normally trigger scale up
        p95_latency_ms=1500.0,
    )
    assert decision == 0, "Should not scale during cool-down"
    print(f"  ✅ Decision: {decision:+d} agents (cool-down active)")

    # Test metrics
    print("\n[Test 5] Metrics tracking:")
    metrics = scaler.get_metrics()
    print(f"  Avg queue depth: {metrics['avg_queue_depth']:.1f}")
    print(f"  Avg P95 latency: {metrics['avg_p95_latency_ms']:.0f}ms")
    print(f"  History size: {metrics['history_size']}")

    print("\n✅ [Self-Test Complete]")
