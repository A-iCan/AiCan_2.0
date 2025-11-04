"""
Performance Benchmark for Game Simulation

This test measures the performance of simulating 10,000 games,
ensuring it completes within 30 seconds and monitoring memory usage.
"""

import asyncio
import json
import statistics
import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List

import psutil
import pytest


@dataclass
class LoadTestResult:
    """Results from a load test execution"""

    test_name: str
    duration: float
    total_operations: int
    successful_operations: int
    failed_operations: int
    operations_per_second: float
    average_response_time: float
    median_response_time: float
    p95_response_time: float
    p99_response_time: float
    max_response_time: float
    min_response_time: float
    error_rate: float
    memory_usage_mb: float
    cpu_usage_percent: float
    concurrent_users: int
    response_times: List[float] = field(default_factory=list)


class PerformanceMonitor:
    """Monitor system performance during tests"""

    def __init__(self):
        self.monitoring = False
        self.metrics = []
        self.monitor_thread = None

    def start_monitoring(self):
        """Start performance monitoring"""
        self.monitoring = True
        self.metrics = []
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.start()

    def stop_monitoring(self) -> Dict[str, float]:
        """Stop monitoring and return average metrics"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join()

        if not self.metrics:
            return {"memory_mb": 0, "cpu_percent": 0}

        return {
            "memory_mb": statistics.mean(m["memory_mb"] for m in self.metrics),
            "cpu_percent": statistics.mean(m["cpu_percent"] for m in self.metrics),
            "max_memory_mb": max(m["memory_mb"] for m in self.metrics),
            "max_cpu_percent": max(m["cpu_percent"] for m in self.metrics),
        }

    def _monitor_loop(self):
        """Monitor loop running in separate thread"""
        while self.monitoring:
            try:
                process = psutil.Process()
                memory_info = process.memory_info()
                cpu_percent = process.cpu_percent()

                self.metrics.append(
                    {
                        "timestamp": time.time(),
                        "memory_mb": memory_info.rss / 1024 / 1024,
                        "cpu_percent": cpu_percent,
                    }
                )
                time.sleep(0.1)
            except Exception:
                pass


class LoadTestExecutor:
    """Execute load tests with various patterns"""

    def __init__(self):
        self.monitor = PerformanceMonitor()

    async def execute_operations_test(
        self, target_function, num_operations: int, concurrent_users: int, **kwargs
    ) -> LoadTestResult:
        """Execute a fixed number of operations"""
        self.monitor.start_monitoring()

        start_time = time.time()
        response_times = []
        successful_operations = 0
        failed_operations = 0
        operations_lock = asyncio.Lock()
        operations_count = 0

        async def user_simulation():
            nonlocal successful_operations, failed_operations, response_times, operations_count
            while True:
                async with operations_lock:
                    if operations_count >= num_operations:
                        break
                    operations_count += 1

                operation_start = time.time()
                try:
                    await target_function(**kwargs)
                    successful_operations += 1
                except Exception:
                    failed_operations += 1
                response_times.append(time.time() - operation_start)

        tasks = [user_simulation() for _ in range(concurrent_users)]
        await asyncio.gather(*tasks, return_exceptions=True)

        actual_duration = time.time() - start_time
        resource_metrics = self.monitor.stop_monitoring()
        total_operations = successful_operations + failed_operations

        return LoadTestResult(
            test_name="fixed_operations",
            duration=actual_duration,
            total_operations=total_operations,
            successful_operations=successful_operations,
            failed_operations=failed_operations,
            operations_per_second=(total_operations / actual_duration if actual_duration > 0 else 0),
            average_response_time=(statistics.mean(response_times) if response_times else 0),
            median_response_time=(statistics.median(response_times) if response_times else 0),
            p95_response_time=self._percentile(response_times, 95),
            p99_response_time=self._percentile(response_times, 99),
            max_response_time=(max(response_times) if response_times else 0),
            min_response_time=(min(response_times) if response_times else 0),
            error_rate=(failed_operations / total_operations if total_operations > 0 else 0),
            memory_usage_mb=resource_metrics.get("memory_mb", 0),
            cpu_usage_percent=resource_metrics.get("cpu_percent", 0),
            concurrent_users=concurrent_users,
            response_times=response_times,
        )

    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile of data"""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        index = (percentile / 100) * (len(sorted_data) - 1)
        if index == int(index):
            return sorted_data[int(index)]
        else:
            lower = sorted_data[int(index)]
            upper = sorted_data[int(index) + 1]
            return lower + (upper - lower) * (index - int(index))


async def simulate_game():
    """Mock function to simulate a single game"""
    await asyncio.sleep(0.001)


@pytest.mark.performance
class TestGameSimulationPerformance:
    """Performance tests for game simulation"""

    @pytest.mark.asyncio
    async def test_10000_games_performance(self):
        """
        Simulate 10,000 games and measure performance.
        The test should complete in under 30 seconds.
        """
        load_executor = LoadTestExecutor()
        num_games = 10000

        result = await load_executor.execute_operations_test(
            target_function=simulate_game,
            num_operations=num_games,
            concurrent_users=50,
        )

        output_data = {
            "test_name": "game_simulation_performance",
            "duration_seconds": result.duration,
            "total_games_simulated": result.total_operations,
            "successful_simulations": result.successful_operations,
            "failed_simulations": result.failed_operations,
            "games_per_second": result.operations_per_second,
            "average_response_time_ms": result.average_response_time * 1000,
            "median_response_time_ms": result.median_response_time * 1000,
            "p95_response_time_ms": result.p95_response_time * 1000,
            "p99_response_time_ms": result.p99_response_time * 1000,
            "max_response_time_ms": result.max_response_time * 1000,
            "min_response_time_ms": result.min_response_time * 1000,
            "error_rate": result.error_rate,
            "average_memory_usage_mb": result.memory_usage_mb,
            "average_cpu_usage_percent": result.cpu_usage_percent,
        }

        with open("binh0-results-performance.json", "w") as f:
            json.dump(output_data, f, indent=4)

        assert result.duration < 30, f"Game simulation took too long: {result.duration:.2f}s"
        assert result.memory_usage_mb < 500, f"Memory usage too high: {result.memory_usage_mb:.2f} MB"
        assert result.total_operations == num_games, "Not all games were simulated"
