"""
AgentPoolManager (H68): Manages pool of agent instances with round-robin load balancing.

Design Pattern: Azure OpenAI Pool Management + AWS ELB Round-Robin
Reference:
- Azure: https://learn.microsoft.com/en-us/samples/azure-samples/shared-azure-openai-tpm/
- AWS: https://aws.amazon.com/blogs/networking-and-content-delivery/scaling-strategies-for-elastic-load-balancing/

Key Features:
- Round-robin load balancing across agent instances
- Health checking with automatic instance removal
- Concurrent request handling
- Integration with H67 monitoring

Experiment: H68-AGENT-SCALING
Hypothesis: Horizontal scaling increases throughput by ≥300% (1 → 4 agents)
Target: P95 latency <2s under 100 req/s load
"""

import asyncio
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, TypeVar, Generic

T = TypeVar('T')  # Generic agent type


class AgentHealth(str, Enum):
    """Agent instance health status"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    DRAINING = "draining"  # Graceful shutdown in progress


@dataclass
class AgentInstance(Generic[T]):
    """Single agent instance in the pool"""
    instance_id: str
    agent: T
    health: AgentHealth = AgentHealth.HEALTHY
    total_requests: int = 0
    failed_requests: int = 0
    avg_latency_ms: float = 0.0
    last_health_check: datetime = field(default_factory=datetime.utcnow)
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def error_rate(self) -> float:
        """Calculate error rate for this instance"""
        if self.total_requests == 0:
            return 0.0
        return self.failed_requests / self.total_requests

    @property
    def is_available(self) -> bool:
        """Check if instance can handle requests"""
        return self.health in [AgentHealth.HEALTHY, AgentHealth.DEGRADED]


class AgentPoolManager(Generic[T]):
    """
    Manages pool of agent instances with round-robin load balancing.

    Pattern: Azure API Management Pool + AWS ELB Round-Robin

    Features:
    - Round-robin distribution (fair load balancing)
    - Health checking (remove unhealthy instances)
    - Graceful draining (zero-downtime updates)
    - Concurrent execution (async request handling)
    """

    def __init__(
        self,
        agent_factory: Callable[[], T],
        initial_pool_size: int = 4,
        max_pool_size: int = 10,
        health_check_interval_seconds: int = 30,
        max_error_rate: float = 0.10,  # 10% error threshold
    ):
        """
        Initialize agent pool manager.

        Args:
            agent_factory: Function to create new agent instances
            initial_pool_size: Starting number of agents (default: 4)
            max_pool_size: Maximum number of agents (default: 10)
            health_check_interval_seconds: Health check frequency
            max_error_rate: Error rate threshold for marking unhealthy
        """
        self.agent_factory = agent_factory
        self.initial_pool_size = initial_pool_size
        self.max_pool_size = max_pool_size
        self.health_check_interval = health_check_interval_seconds
        self.max_error_rate = max_error_rate

        # Pool state
        self.instances: List[AgentInstance[T]] = []
        self.current_index = 0  # Round-robin counter
        self.lock = asyncio.Lock()  # Thread-safe operations

        # Metrics
        self.total_requests_routed = 0
        self.total_requests_failed = 0
        self.pool_start_time = time.time()

        print(f"[AgentPoolManager] Initializing with pool size: {initial_pool_size}")

    async def initialize(self):
        """Initialize agent pool with initial instances"""
        print(f"[AgentPoolManager] Creating {self.initial_pool_size} agent instances...")

        for i in range(self.initial_pool_size):
            instance_id = f"agent-{i+1:03d}"
            agent = self.agent_factory()

            instance = AgentInstance(
                instance_id=instance_id,
                agent=agent,
            )

            self.instances.append(instance)
            print(f"  ✅ Created {instance_id}")

        print(f"[AgentPoolManager] ✅ Pool initialized with {len(self.instances)} agents")

    async def get_next_agent(self) -> Optional[AgentInstance[T]]:
        """
        Get next available agent using round-robin strategy.

        Pattern: Azure round-robin distribution

        Returns:
            AgentInstance or None if no healthy agents available
        """
        async with self.lock:
            if not self.instances:
                return None

            # Filter available instances
            available = [inst for inst in self.instances if inst.is_available]

            if not available:
                print("[AgentPoolManager] ⚠️ No healthy agents available!")
                return None

            # Round-robin selection
            instance = available[self.current_index % len(available)]
            self.current_index += 1

            return instance

    async def execute_on_agent(
        self,
        task: Callable[[T], Any],
        timeout_seconds: float = 30.0
    ) -> Dict[str, Any]:
        """
        Execute task on next available agent with metrics tracking.

        Args:
            task: Async function to execute on agent
            timeout_seconds: Maximum execution time

        Returns:
            Result dictionary with success status and data
        """
        start_time = time.time()
        instance = await self.get_next_agent()

        if not instance:
            self.total_requests_failed += 1
            return {
                "success": False,
                "error": "No healthy agents available",
                "latency_ms": (time.time() - start_time) * 1000,
            }

        self.total_requests_routed += 1
        instance.total_requests += 1

        try:
            # Execute with timeout
            result = await asyncio.wait_for(
                task(instance.agent),
                timeout=timeout_seconds
            )

            latency_ms = (time.time() - start_time) * 1000

            # Update instance metrics (exponential moving average)
            alpha = 0.2  # Smoothing factor
            instance.avg_latency_ms = (
                alpha * latency_ms + (1 - alpha) * instance.avg_latency_ms
            )

            return {
                "success": True,
                "result": result,
                "latency_ms": latency_ms,
                "instance_id": instance.instance_id,
            }

        except asyncio.TimeoutError:
            instance.failed_requests += 1
            self.total_requests_failed += 1

            return {
                "success": False,
                "error": "Request timeout",
                "latency_ms": (time.time() - start_time) * 1000,
                "instance_id": instance.instance_id,
            }

        except Exception as e:
            instance.failed_requests += 1
            self.total_requests_failed += 1

            return {
                "success": False,
                "error": str(e),
                "latency_ms": (time.time() - start_time) * 1000,
                "instance_id": instance.instance_id,
            }

    async def health_check(self):
        """
        Perform health checks on all instances.

        Pattern: AWS ELB Health Checks

        Marks instances as unhealthy if error rate exceeds threshold.
        """
        print("\n[AgentPoolManager] Running health checks...")

        for instance in self.instances:
            error_rate = instance.error_rate

            if error_rate > self.max_error_rate:
                instance.health = AgentHealth.UNHEALTHY
                print(f"  ❌ {instance.instance_id}: UNHEALTHY (error rate: {error_rate:.1%})")
            elif error_rate > self.max_error_rate / 2:
                instance.health = AgentHealth.DEGRADED
                print(f"  ⚠️  {instance.instance_id}: DEGRADED (error rate: {error_rate:.1%})")
            else:
                instance.health = AgentHealth.HEALTHY
                print(f"  ✅ {instance.instance_id}: HEALTHY (error rate: {error_rate:.1%})")

            instance.last_health_check = datetime.utcnow()

    async def scale_up(self, count: int = 1):
        """
        Add new agent instances to the pool.

        Args:
            count: Number of instances to add
        """
        if len(self.instances) + count > self.max_pool_size:
            print(f"[AgentPoolManager] ⚠️ Cannot scale up: would exceed max pool size ({self.max_pool_size})")
            return

        print(f"[AgentPoolManager] Scaling up by {count} instance(s)...")

        for i in range(count):
            instance_id = f"agent-{len(self.instances)+1:03d}"
            agent = self.agent_factory()

            instance = AgentInstance(
                instance_id=instance_id,
                agent=agent,
            )

            async with self.lock:
                self.instances.append(instance)

            print(f"  ✅ Added {instance_id}")

        print(f"[AgentPoolManager] ✅ Pool scaled to {len(self.instances)} agents")

    async def scale_down(self, count: int = 1):
        """
        Remove agent instances from the pool (graceful draining).

        Args:
            count: Number of instances to remove
        """
        async with self.lock:
            # Mark instances for draining (oldest first)
            drained = 0
            for instance in self.instances:
                if drained >= count:
                    break

                if instance.health != AgentHealth.DRAINING:
                    instance.health = AgentHealth.DRAINING
                    drained += 1
                    print(f"  🔄 {instance.instance_id}: Draining...")

            # Remove drained instances with no active requests
            # (In production: wait for requests to complete)
            self.instances = [
                inst for inst in self.instances
                if inst.health != AgentHealth.DRAINING
            ]

            print(f"[AgentPoolManager] ✅ Pool scaled down to {len(self.instances)} agents")

    def get_pool_metrics(self) -> Dict[str, Any]:
        """Get comprehensive pool metrics for H67 monitoring"""
        uptime_seconds = time.time() - self.pool_start_time

        healthy_count = len([i for i in self.instances if i.health == AgentHealth.HEALTHY])
        degraded_count = len([i for i in self.instances if i.health == AgentHealth.DEGRADED])
        unhealthy_count = len([i for i in self.instances if i.health == AgentHealth.UNHEALTHY])

        avg_latency = sum(i.avg_latency_ms for i in self.instances) / max(len(self.instances), 1)
        overall_error_rate = self.total_requests_failed / max(self.total_requests_routed, 1)

        return {
            "pool_size": len(self.instances),
            "healthy_count": healthy_count,
            "degraded_count": degraded_count,
            "unhealthy_count": unhealthy_count,
            "total_requests": self.total_requests_routed,
            "total_failures": self.total_requests_failed,
            "error_rate": overall_error_rate,
            "avg_latency_ms": avg_latency,
            "uptime_seconds": uptime_seconds,
            "throughput_rps": self.total_requests_routed / max(uptime_seconds, 1),
        }


if __name__ == "__main__":
    """Self-test: Verify agent pool manager works"""
    import asyncio

    # Mock agent for testing
    class MockAgent:
        def __init__(self):
            self.id = id(self)

        async def execute(self, x: int) -> int:
            await asyncio.sleep(0.01)  # Simulate work
            return x * 2

    async def test_pool_manager():
        print("\n" + "=" * 60)
        print("AgentPoolManager Self-Test")
        print("=" * 60)

        # Create pool
        pool = AgentPoolManager(
            agent_factory=MockAgent,
            initial_pool_size=4,
            max_pool_size=8,
        )

        await pool.initialize()

        # Test round-robin execution
        print("\n[Test] Executing 10 tasks across pool...")
        tasks = []
        for i in range(10):
            task = pool.execute_on_agent(
                lambda agent: agent.execute(i),
                timeout_seconds=5.0
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks)

        success_count = sum(1 for r in results if r["success"])
        print(f"  ✅ {success_count}/10 tasks completed successfully")

        # Test health check
        await pool.health_check()

        # Test scaling
        print("\n[Test] Scaling up pool...")
        await pool.scale_up(count=2)

        # Get metrics
        print("\n[Test] Pool Metrics:")
        metrics = pool.get_pool_metrics()
        for key, value in metrics.items():
            if isinstance(value, float):
                print(f"  {key}: {value:.2f}")
            else:
                print(f"  {key}: {value}")

        print("\n✅ [Self-Test Complete]")

    asyncio.run(test_pool_manager())
