#!/usr/bin/env python3
"""
PerformanceValidationAgent - Realistic Benchmarking and Performance Analysis

This agent provides realistic performance validation, benchmarking, and analysis
to replace unrealistic performance claims. Implements scientific methodology
for accurate performance measurement and validation.

SOLID Principles:
- Single Responsibility: Only handles performance validation and benchmarking
- Open/Closed: Extensible for new benchmark types and validation methods
- Liskov Substitution: Implements standard validation interfaces
- Interface Segregation: Separate interfaces for different validation aspects
- Dependency Inversion: Depends on benchmarking abstractions
"""

import asyncio
import json
import logging
import math
import resource
import statistics
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Protocol, Union

import aiohttp
import psutil

# from .base import BaseAgent
from ..monitoring.enhanced_observability import ObservabilityMixin


class BenchmarkType(Enum):
    """Types of benchmarks"""

    PERFORMANCE = "performance"
    LOAD = "load"
    STRESS = "stress"
    ENDURANCE = "endurance"
    SCALABILITY = "scalability"
    LATENCY = "latency"
    THROUGHPUT = "throughput"


class ValidationStatus(Enum):
    """Validation result status"""

    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"
    INCONCLUSIVE = "inconclusive"


@dataclass
class BenchmarkResult:
    """Result of a benchmark test"""

    benchmark_id: str
    benchmark_type: BenchmarkType
    name: str
    description: str
    start_time: datetime
    end_time: datetime
    duration: float
    status: ValidationStatus
    metrics: Dict[str, float]
    baseline: Optional[Dict[str, float]] = None
    improvement: Optional[Dict[str, float]] = None
    raw_data: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceMetric:
    """Performance metric definition"""

    name: str
    description: str
    unit: str
    higher_is_better: bool
    baseline_value: Optional[float] = None
    target_value: Optional[float] = None
    acceptable_variance: float = 0.1  # 10% variance


@dataclass
class LoadTestConfig:
    """Configuration for load testing"""

    concurrent_users: int
    ramp_up_duration: int  # seconds
    test_duration: int  # seconds
    target_url: str
    request_rate: Optional[int] = None  # requests per second
    payload: Optional[Dict[str, Any]] = None


class IBenchmarkRunner(Protocol):
    """Interface for benchmark runners"""

    async def run_benchmark(self, config: Dict[str, Any]) -> BenchmarkResult:
        """Run a benchmark with given configuration"""
        ...


class IPerformanceValidator(Protocol):
    """Interface for performance validation"""

    def validate_performance(
        self, result: BenchmarkResult, baseline: BenchmarkResult
    ) -> ValidationStatus:
        """Validate performance against baseline"""
        ...


class ILoadGenerator(Protocol):
    """Interface for load generation"""

    async def generate_load(self, config: LoadTestConfig) -> Dict[str, Any]:
        """Generate load according to configuration"""
        ...


class SystemBenchmarkRunner:
    """System-level benchmark runner"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    async def run_benchmark(self, config: Dict[str, Any]) -> BenchmarkResult:
        """Run system benchmark"""
        benchmark_type = BenchmarkType(config.get("type", "performance"))
        start_time = datetime.now()

        try:
            if benchmark_type == BenchmarkType.PERFORMANCE:
                metrics = await self._run_performance_benchmark(config)
            elif benchmark_type == BenchmarkType.LOAD:
                metrics = await self._run_load_benchmark(config)
            elif benchmark_type == BenchmarkType.STRESS:
                metrics = await self._run_stress_benchmark(config)
            elif benchmark_type == BenchmarkType.LATENCY:
                metrics = await self._run_latency_benchmark(config)
            elif benchmark_type == BenchmarkType.THROUGHPUT:
                metrics = await self._run_throughput_benchmark(config)
            else:
                metrics = {"error": f"Unsupported benchmark type: {benchmark_type}"}

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            status = (
                ValidationStatus.PASS
                if "error" not in metrics
                else ValidationStatus.FAIL
            )

            return BenchmarkResult(
                benchmark_id=f"{benchmark_type.value}_{int(start_time.timestamp())}",
                benchmark_type=benchmark_type,
                name=config.get("name", f"{benchmark_type.value} benchmark"),
                description=config.get("description", "System benchmark"),
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                status=status,
                metrics=metrics,
                metadata=config,
            )

        except Exception as e:
            self.logger.error(f"Benchmark failed: {e}")
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            return BenchmarkResult(
                benchmark_id=f"failed_{int(start_time.timestamp())}",
                benchmark_type=benchmark_type,
                name=config.get("name", "Failed benchmark"),
                description=str(e),
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                status=ValidationStatus.FAIL,
                metrics={"error": str(e)},
            )

    async def _run_performance_benchmark(
        self, config: Dict[str, Any]
    ) -> Dict[str, float]:
        """Run performance benchmark"""
        metrics = {}

        # CPU benchmark
        cpu_start = time.time()
        cpu_usage_samples = []

        # Run CPU-intensive task
        for _ in range(10):
            start = time.time()
            # Simple CPU-bound calculation
            result = sum(i * i for i in range(100000))
            cpu_usage_samples.append(time.time() - start)
            await asyncio.sleep(0.1)

        metrics["cpu_calculation_time_avg"] = statistics.mean(cpu_usage_samples)
        metrics["cpu_calculation_time_std"] = (
            statistics.stdev(cpu_usage_samples) if len(cpu_usage_samples) > 1 else 0
        )
        metrics["cpu_usage_percent"] = psutil.cpu_percent(interval=1)

        # Memory benchmark
        memory_start = time.time()
        memory_info = psutil.virtual_memory()

        # Allocate and release memory
        test_data = []
        for i in range(1000):
            test_data.append([0] * 1000)  # Allocate memory

        memory_after_alloc = psutil.virtual_memory()
        del test_data  # Release memory

        metrics["memory_usage_percent"] = memory_info.percent
        metrics["memory_available_gb"] = memory_info.available / (1024**3)
        metrics["memory_allocation_time"] = time.time() - memory_start

        # Disk I/O benchmark
        disk_start = time.time()
        disk_stats_before = psutil.disk_io_counters()

        # Simple disk I/O test
        test_file = Path("/tmp/benchmark_test.txt")
        test_data = "x" * 10000  # 10KB

        write_times = []
        read_times = []

        for i in range(10):
            # Write test
            write_start = time.time()
            with open(test_file, "w") as f:
                f.write(test_data)
            write_times.append(time.time() - write_start)

            # Read test
            read_start = time.time()
            with open(test_file, "r") as f:
                content = f.read()
            read_times.append(time.time() - read_start)

        test_file.unlink()  # Clean up

        metrics["disk_write_time_avg"] = statistics.mean(write_times)
        metrics["disk_read_time_avg"] = statistics.mean(read_times)
        metrics["disk_io_time_total"] = time.time() - disk_start

        # Network benchmark (if applicable)
        try:
            network_start = time.time()
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "http://httpbin.org/get", timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    await response.text()
            metrics["network_latency"] = time.time() - network_start
        except:
            metrics["network_latency"] = -1  # Failed

        return metrics

    async def _run_load_benchmark(self, config: Dict[str, Any]) -> Dict[str, float]:
        """Run load benchmark"""
        concurrent_requests = config.get("concurrent_requests", 10)
        total_requests = config.get("total_requests", 100)
        target_url = config.get("target_url", "http://localhost:8000/health")

        metrics = {}
        request_times = []
        errors = 0

        async def make_request(session):
            try:
                start_time = time.time()
                async with session.get(
                    target_url, timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    await response.text()
                    return time.time() - start_time, response.status
            except Exception as e:
                return -1, 0

        start_test = time.time()

        # Run concurrent requests
        async with aiohttp.ClientSession() as session:
            tasks = []
            for _ in range(total_requests):
                task = asyncio.create_task(make_request(session))
                tasks.append(task)

                # Limit concurrency
                if len(tasks) >= concurrent_requests:
                    done, pending = await asyncio.wait(
                        tasks, return_when=asyncio.FIRST_COMPLETED
                    )

                    for task in done:
                        request_time, status_code = await task
                        if request_time > 0:
                            request_times.append(request_time)
                        else:
                            errors += 1

                    tasks = list(pending)

            # Wait for remaining tasks
            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for result in results:
                    if isinstance(result, tuple):
                        request_time, status_code = result
                        if request_time > 0:
                            request_times.append(request_time)
                        else:
                            errors += 1

        total_test_time = time.time() - start_test

        if request_times:
            metrics["response_time_avg"] = statistics.mean(request_times)
            metrics["response_time_p50"] = statistics.median(request_times)
            metrics["response_time_p95"] = self._percentile(request_times, 95)
            metrics["response_time_p99"] = self._percentile(request_times, 99)
            metrics["response_time_min"] = min(request_times)
            metrics["response_time_max"] = max(request_times)
        else:
            metrics["response_time_avg"] = -1

        metrics["total_requests"] = total_requests
        metrics["successful_requests"] = len(request_times)
        metrics["failed_requests"] = errors
        metrics["error_rate"] = errors / total_requests if total_requests > 0 else 0
        metrics["requests_per_second"] = (
            total_requests / total_test_time if total_test_time > 0 else 0
        )
        metrics["test_duration"] = total_test_time

        return metrics

    async def _run_stress_benchmark(self, config: Dict[str, Any]) -> Dict[str, float]:
        """Run stress benchmark"""
        duration = config.get("duration", 30)  # seconds
        cpu_stress = config.get("cpu_stress", True)
        memory_stress = config.get("memory_stress", True)

        metrics = {}
        start_time = time.time()

        # Monitor system during stress
        cpu_samples = []
        memory_samples = []

        async def monitor_system():
            while time.time() - start_time < duration:
                cpu_samples.append(psutil.cpu_percent())
                memory_samples.append(psutil.virtual_memory().percent)
                await asyncio.sleep(0.5)

        async def cpu_stress_task():
            """CPU stress task"""
            end_time = time.time() + duration
            while time.time() < end_time:
                # CPU-intensive calculation
                [i**2 for i in range(10000)]
                await asyncio.sleep(0.001)  # Allow other tasks to run

        async def memory_stress_task():
            """Memory stress task"""
            memory_hog = []
            end_time = time.time() + duration
            while time.time() < end_time:
                # Gradually allocate memory
                memory_hog.append([0] * 10000)
                if len(memory_hog) > 100:
                    memory_hog.pop(0)  # Release some memory
                await asyncio.sleep(0.1)

        # Run stress tasks
        tasks = [monitor_system()]

        if cpu_stress:
            tasks.append(cpu_stress_task())

        if memory_stress:
            tasks.append(memory_stress_task())

        await asyncio.gather(*tasks)

        # Calculate metrics
        if cpu_samples:
            metrics["cpu_usage_avg"] = statistics.mean(cpu_samples)
            metrics["cpu_usage_max"] = max(cpu_samples)
            metrics["cpu_usage_std"] = (
                statistics.stdev(cpu_samples) if len(cpu_samples) > 1 else 0
            )

        if memory_samples:
            metrics["memory_usage_avg"] = statistics.mean(memory_samples)
            metrics["memory_usage_max"] = max(memory_samples)
            metrics["memory_usage_std"] = (
                statistics.stdev(memory_samples) if len(memory_samples) > 1 else 0
            )

        metrics["stress_duration"] = time.time() - start_time
        metrics["system_stable"] = (
            1 if max(cpu_samples) < 95 and max(memory_samples) < 95 else 0
        )

        return metrics

    async def _run_latency_benchmark(self, config: Dict[str, Any]) -> Dict[str, float]:
        """Run latency benchmark"""
        target_url = config.get("target_url", "http://localhost:8000/health")
        num_requests = config.get("num_requests", 100)

        metrics = {}
        latencies = []

        async with aiohttp.ClientSession() as session:
            for _ in range(num_requests):
                start_time = time.time()
                try:
                    async with session.get(
                        target_url, timeout=aiohttp.ClientTimeout(total=5)
                    ) as response:
                        await response.text()
                        latency = (
                            time.time() - start_time
                        ) * 1000  # Convert to milliseconds
                        latencies.append(latency)
                except Exception as e:
                    latencies.append(-1)  # Error

                await asyncio.sleep(0.1)  # Small delay between requests

        successful_requests = [l for l in latencies if l > 0]

        if successful_requests:
            metrics["latency_avg_ms"] = statistics.mean(successful_requests)
            metrics["latency_p50_ms"] = self._percentile(successful_requests, 50)
            metrics["latency_p95_ms"] = self._percentile(successful_requests, 95)
            metrics["latency_p99_ms"] = self._percentile(successful_requests, 99)
            metrics["latency_min_ms"] = min(successful_requests)
            metrics["latency_max_ms"] = max(successful_requests)
            metrics["latency_std_ms"] = (
                statistics.stdev(successful_requests)
                if len(successful_requests) > 1
                else 0
            )
        else:
            metrics["latency_avg_ms"] = -1

        metrics["total_requests"] = num_requests
        metrics["successful_requests"] = len(successful_requests)
        metrics["error_rate"] = (num_requests - len(successful_requests)) / num_requests

        return metrics

    async def _run_throughput_benchmark(
        self, config: Dict[str, Any]
    ) -> Dict[str, float]:
        """Run throughput benchmark"""
        target_url = config.get("target_url", "http://localhost:8000/health")
        duration = config.get("duration", 30)  # seconds
        concurrent_requests = config.get("concurrent_requests", 10)

        metrics = {}
        completed_requests = 0
        errors = 0
        start_time = time.time()

        async def worker(session):
            nonlocal completed_requests, errors
            while time.time() - start_time < duration:
                try:
                    async with session.get(
                        target_url, timeout=aiohttp.ClientTimeout(total=5)
                    ) as response:
                        await response.text()
                        completed_requests += 1
                except Exception as e:
                    errors += 1

        # Run concurrent workers
        async with aiohttp.ClientSession() as session:
            workers = [worker(session) for _ in range(concurrent_requests)]
            await asyncio.gather(*workers)

        actual_duration = time.time() - start_time

        metrics["total_requests"] = completed_requests + errors
        metrics["successful_requests"] = completed_requests
        metrics["failed_requests"] = errors
        metrics["requests_per_second"] = (
            completed_requests / actual_duration if actual_duration > 0 else 0
        )
        metrics["error_rate"] = (
            errors / (completed_requests + errors)
            if (completed_requests + errors) > 0
            else 0
        )
        metrics["test_duration"] = actual_duration

        return metrics

    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile of data"""
        if not data:
            return 0
        sorted_data = sorted(data)
        index = (percentile / 100) * (len(sorted_data) - 1)
        if index.is_integer():
            return sorted_data[int(index)]
        else:
            lower = sorted_data[int(index)]
            upper = sorted_data[int(index) + 1]
            return lower + (upper - lower) * (index - int(index))


class RealisticPerformanceValidator:
    """Realistic performance validator with scientific methodology"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # Define realistic baselines for different metrics
        self.realistic_baselines = {
            "response_time_avg": {"value": 0.1, "unit": "seconds", "tolerance": 0.5},
            "throughput": {"value": 100, "unit": "req/s", "tolerance": 0.2},
            "cpu_usage_avg": {"value": 50, "unit": "percent", "tolerance": 0.3},
            "memory_usage_avg": {"value": 60, "unit": "percent", "tolerance": 0.2},
            "error_rate": {"value": 0.01, "unit": "percent", "tolerance": 0.005},
        }

    def validate_performance(
        self, result: BenchmarkResult, baseline: Optional[BenchmarkResult] = None
    ) -> ValidationStatus:
        """Validate performance against realistic expectations"""
        if result.status == ValidationStatus.FAIL:
            return ValidationStatus.FAIL

        # Check for unrealistic claims
        unrealistic_flags = self._detect_unrealistic_claims(result)
        if unrealistic_flags:
            self.logger.warning(
                f"Unrealistic performance claims detected: {unrealistic_flags}"
            )
            return ValidationStatus.WARNING

        # Validate against baseline if provided
        if baseline:
            return self._validate_against_baseline(result, baseline)

        # Validate against realistic expectations
        return self._validate_against_realistic_expectations(result)

    def _detect_unrealistic_claims(self, result: BenchmarkResult) -> List[str]:
        """Detect unrealistic performance claims"""
        flags = []
        metrics = result.metrics

        # Check for impossible performance improvements
        if "improvement" in metrics:
            improvement = metrics["improvement"]
            if isinstance(improvement, dict):
                for metric, value in improvement.items():
                    if value > 10.0:  # >1000% improvement is unrealistic
                        flags.append(
                            f"Unrealistic improvement claim: {metric} improved by {value*100:.1f}%"
                        )

        # Check for impossible response times
        if (
            "response_time_avg" in metrics and metrics["response_time_avg"] < 0.001
        ):  # <1ms average
            flags.append(
                "Unrealistic response time: <1ms average is unlikely for complex operations"
            )

        # Check for impossible throughput
        if (
            "requests_per_second" in metrics and metrics["requests_per_second"] > 100000
        ):  # >100k RPS
            flags.append(
                "Unrealistic throughput: >100k RPS is unlikely without massive infrastructure"
            )

        # Check for impossible efficiency
        if (
            "cpu_usage_avg" in metrics and metrics["cpu_usage_avg"] < 1.0
        ):  # <1% CPU for active system
            flags.append("Unrealistic CPU usage: <1% for active system is unlikely")

        # Check for impossible error rates
        if (
            "error_rate" in metrics
            and metrics["error_rate"] == 0
            and "total_requests" in metrics
            and metrics["total_requests"] > 1000
        ):
            flags.append(
                "Unrealistic error rate: 0% errors over 1000+ requests is unlikely"
            )

        return flags

    def _validate_against_baseline(
        self, result: BenchmarkResult, baseline: BenchmarkResult
    ) -> ValidationStatus:
        """Validate performance against baseline"""
        improvement_threshold = 0.05  # 5% improvement required to be significant
        degradation_threshold = 0.1  # 10% degradation triggers warning

        significant_improvements = 0
        significant_degradations = 0

        for metric, current_value in result.metrics.items():
            if metric in baseline.metrics:
                baseline_value = baseline.metrics[metric]

                if baseline_value > 0:  # Avoid division by zero
                    change = (current_value - baseline_value) / baseline_value

                    # Determine if metric improvement means higher or lower values
                    higher_is_better = self._is_higher_better(metric)

                    if higher_is_better and change > improvement_threshold:
                        significant_improvements += 1
                    elif not higher_is_better and change < -improvement_threshold:
                        significant_improvements += 1
                    elif higher_is_better and change < -degradation_threshold:
                        significant_degradations += 1
                    elif not higher_is_better and change > degradation_threshold:
                        significant_degradations += 1

        if significant_degradations > 0:
            return ValidationStatus.WARNING
        elif significant_improvements > 0:
            return ValidationStatus.PASS
        else:
            return ValidationStatus.PASS  # No significant change

    def _validate_against_realistic_expectations(
        self, result: BenchmarkResult
    ) -> ValidationStatus:
        """Validate against realistic performance expectations"""
        violations = 0
        total_checks = 0

        for metric, current_value in result.metrics.items():
            if metric in self.realistic_baselines:
                baseline_info = self.realistic_baselines[metric]
                expected_value = baseline_info["value"]
                tolerance = baseline_info["tolerance"]

                total_checks += 1

                # Check if value is within reasonable range
                if self._is_higher_better(metric):
                    # For metrics where higher is better, check if we're not unrealistically high
                    if current_value > expected_value * (
                        1 + tolerance * 10
                    ):  # 10x tolerance for upper bound
                        violations += 1
                else:
                    # For metrics where lower is better, check if we're within acceptable range
                    if current_value > expected_value * (1 + tolerance):
                        violations += 1

        if total_checks == 0:
            return ValidationStatus.INCONCLUSIVE

        violation_rate = violations / total_checks

        if violation_rate > 0.5:  # More than 50% of metrics are problematic
            return ValidationStatus.FAIL
        elif violation_rate > 0.2:  # More than 20% of metrics are problematic
            return ValidationStatus.WARNING
        else:
            return ValidationStatus.PASS

    def _is_higher_better(self, metric: str) -> bool:
        """Determine if higher values are better for a metric"""
        higher_is_better_metrics = [
            "throughput",
            "requests_per_second",
            "successful_requests",
            "availability",
            "uptime",
            "bandwidth",
        ]

        lower_is_better_metrics = [
            "response_time",
            "latency",
            "error_rate",
            "cpu_usage",
            "memory_usage",
            "failed_requests",
            "duration",
        ]

        metric_lower = metric.lower()

        if any(pattern in metric_lower for pattern in higher_is_better_metrics):
            return True
        elif any(pattern in metric_lower for pattern in lower_is_better_metrics):
            return False
        else:
            # Default assumption: higher is better unless it's obviously a negative metric
            return not any(
                negative in metric_lower
                for negative in ["error", "fail", "time", "latency", "usage"]
            )


class PerformanceValidationAgent(ObservabilityMixin):
    """
    Realistic performance validation and benchmarking agent.

    Capabilities:
    - Realistic performance benchmarking
    - Scientific methodology for performance validation
    - Detection of unrealistic performance claims
    - Comprehensive performance analysis
    - Load testing and stress testing
    - Performance regression detection
    """

    def __init__(
        self,
        benchmark_runner: Optional[IBenchmarkRunner] = None,
        validator: Optional[IPerformanceValidator] = None,
        results_dir: str = "/Users/nguythe/AiCan_2.0/.aican/performance",
    ):
        super().__init__()

        # Initialize components
        self.benchmark_runner = benchmark_runner or SystemBenchmarkRunner()
        self.validator = validator or RealisticPerformanceValidator()

        # Storage
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)

        # State
        self.benchmark_history: List[BenchmarkResult] = []
        self.baselines: Dict[str, BenchmarkResult] = {}
        self.performance_metrics: List[PerformanceMetric] = []

        # Configuration
        self.benchmark_config = {
            "max_history": 100,
            "baseline_retention_days": 30,
            "performance_thresholds": {
                "response_time_p95": 500,  # 500ms
                "error_rate": 0.01,  # 1%
                "cpu_usage_avg": 80,  # 80%
                "memory_usage_avg": 85,  # 85%
                "throughput_min": 10,  # 10 req/s
            },
        }

        # Initialize performance metrics
        self._initialize_performance_metrics()

    def _initialize_performance_metrics(self):
        """Initialize standard performance metrics"""
        standard_metrics = [
            PerformanceMetric(
                name="response_time_avg",
                description="Average response time",
                unit="seconds",
                higher_is_better=False,
                target_value=0.1,
                acceptable_variance=0.2,
            ),
            PerformanceMetric(
                name="throughput",
                description="Requests processed per second",
                unit="req/s",
                higher_is_better=True,
                target_value=100,
                acceptable_variance=0.1,
            ),
            PerformanceMetric(
                name="error_rate",
                description="Percentage of failed requests",
                unit="percent",
                higher_is_better=False,
                target_value=0.01,
                acceptable_variance=0.005,
            ),
            PerformanceMetric(
                name="cpu_usage_avg",
                description="Average CPU usage during test",
                unit="percent",
                higher_is_better=False,
                target_value=50,
                acceptable_variance=0.2,
            ),
            PerformanceMetric(
                name="memory_usage_avg",
                description="Average memory usage during test",
                unit="percent",
                higher_is_better=False,
                target_value=60,
                acceptable_variance=0.15,
            ),
        ]

        self.performance_metrics.extend(standard_metrics)

    async def run_comprehensive_benchmark(
        self, config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Run comprehensive performance benchmark"""
        config = config or {}
        start_time = datetime.now()

        try:
            self.logger.info("Starting comprehensive performance benchmark")

            # Run different types of benchmarks
            benchmark_results = []

            # 1. Performance benchmark
            perf_config = {
                "type": "performance",
                "name": "System Performance Benchmark",
            }
            perf_result = await self.benchmark_runner.run_benchmark(perf_config)
            benchmark_results.append(perf_result)

            # 2. Load benchmark
            load_config = {
                "type": "load",
                "name": "Load Test Benchmark",
                "concurrent_requests": config.get("concurrent_requests", 10),
                "total_requests": config.get("total_requests", 100),
                "target_url": config.get("target_url", "http://localhost:8000/health"),
            }
            load_result = await self.benchmark_runner.run_benchmark(load_config)
            benchmark_results.append(load_result)

            # 3. Latency benchmark
            latency_config = {
                "type": "latency",
                "name": "Latency Benchmark",
                "num_requests": config.get("latency_requests", 50),
                "target_url": config.get("target_url", "http://localhost:8000/health"),
            }
            latency_result = await self.benchmark_runner.run_benchmark(latency_config)
            benchmark_results.append(latency_result)

            # 4. Stress test (optional)
            if config.get("include_stress", False):
                stress_config = {
                    "type": "stress",
                    "name": "Stress Test Benchmark",
                    "duration": config.get("stress_duration", 30),
                }
                stress_result = await self.benchmark_runner.run_benchmark(stress_config)
                benchmark_results.append(stress_result)

            # Store results
            self.benchmark_history.extend(benchmark_results)

            # Validate performance
            validation_results = []
            for result in benchmark_results:
                baseline = self._get_baseline(result.benchmark_type)
                validation_status = self.validator.validate_performance(
                    result, baseline
                )
                validation_results.append(
                    {
                        "benchmark": result.name,
                        "status": validation_status.value,
                        "metrics": result.metrics,
                    }
                )

            # Generate analysis
            analysis = await self._analyze_performance(benchmark_results)

            # Save results
            await self._save_benchmark_results(benchmark_results)

            execution_time = (datetime.now() - start_time).total_seconds()

            self.logger.info(
                f"Comprehensive benchmark completed in {execution_time:.2f}s"
            )

            return {
                "status": "completed",
                "execution_time": execution_time,
                "benchmark_count": len(benchmark_results),
                "validation_results": validation_results,
                "analysis": analysis,
                "results_file": self.results_dir
                / f"benchmark_{start_time.strftime('%Y%m%d_%H%M%S')}.json",
            }

        except Exception as e:
            self.logger.error(f"Comprehensive benchmark failed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "execution_time": (datetime.now() - start_time).total_seconds(),
            }

    async def validate_performance_claims(
        self, claims: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate performance claims against realistic benchmarks"""
        try:
            self.logger.info("Validating performance claims")

            validation_results = {
                "overall_status": "unknown",
                "validated_claims": [],
                "violations": [],
                "recommendations": [],
            }

            for claim_name, claim_value in claims.items():
                if isinstance(claim_value, (int, float)):
                    # Create a mock benchmark result for validation
                    mock_result = BenchmarkResult(
                        benchmark_id=f"claim_{claim_name}",
                        benchmark_type=BenchmarkType.PERFORMANCE,
                        name=f"Claim Validation: {claim_name}",
                        description=f"Validation of claimed {claim_name}",
                        start_time=datetime.now(),
                        end_time=datetime.now(),
                        duration=0,
                        status=ValidationStatus.PASS,
                        metrics={claim_name: claim_value},
                    )

                    # Validate claim
                    status = self.validator.validate_performance(mock_result)

                    validation_result = {
                        "claim": claim_name,
                        "claimed_value": claim_value,
                        "validation_status": status.value,
                        "realistic": status
                        in [ValidationStatus.PASS, ValidationStatus.WARNING],
                    }

                    if status == ValidationStatus.FAIL:
                        validation_results["violations"].append(
                            {
                                "claim": claim_name,
                                "issue": "Unrealistic performance claim",
                                "claimed_value": claim_value,
                            }
                        )
                    elif status == ValidationStatus.WARNING:
                        validation_results["recommendations"].append(
                            {
                                "claim": claim_name,
                                "recommendation": "Performance claim may be optimistic, verify with realistic testing",
                            }
                        )

                    validation_results["validated_claims"].append(validation_result)

            # Determine overall status
            if validation_results["violations"]:
                validation_results["overall_status"] = "unrealistic_claims_detected"
            elif validation_results["recommendations"]:
                validation_results["overall_status"] = "claims_need_verification"
            else:
                validation_results["overall_status"] = "claims_appear_realistic"

            return validation_results

        except Exception as e:
            self.logger.error(f"Performance claim validation failed: {e}")
            return {"error": str(e), "overall_status": "validation_failed"}

    async def run_load_test(self, config: LoadTestConfig) -> BenchmarkResult:
        """Run comprehensive load test"""
        try:
            self.logger.info(
                f"Starting load test: {config.concurrent_users} users, {config.test_duration}s"
            )

            benchmark_config = {
                "type": "load",
                "name": f"Load Test - {config.concurrent_users} users",
                "concurrent_requests": config.concurrent_users,
                "total_requests": config.concurrent_users
                * (config.test_duration // 2),  # Rough estimate
                "target_url": config.target_url,
                "duration": config.test_duration,
            }

            result = await self.benchmark_runner.run_benchmark(benchmark_config)

            # Store result
            self.benchmark_history.append(result)

            return result

        except Exception as e:
            self.logger.error(f"Load test failed: {e}")
            raise

    async def establish_performance_baseline(
        self, benchmark_type: BenchmarkType, config: Optional[Dict[str, Any]] = None
    ) -> BenchmarkResult:
        """Establish performance baseline for future comparisons"""
        try:
            self.logger.info(f"Establishing baseline for {benchmark_type.value}")

            baseline_config = config or {
                "type": benchmark_type.value,
                "name": f"Baseline - {benchmark_type.value}",
            }

            # Run benchmark multiple times for statistical significance
            baseline_runs = []
            num_runs = 3  # Run 3 times to get average

            for i in range(num_runs):
                result = await self.benchmark_runner.run_benchmark(baseline_config)
                baseline_runs.append(result)
                await asyncio.sleep(5)  # Cool down between runs

            # Calculate averaged baseline
            baseline_metrics = self._calculate_average_metrics(baseline_runs)

            # Create baseline result
            baseline = BenchmarkResult(
                benchmark_id=f"baseline_{benchmark_type.value}_{int(datetime.now().timestamp())}",
                benchmark_type=benchmark_type,
                name=f"Performance Baseline - {benchmark_type.value}",
                description=f"Baseline established from {num_runs} runs",
                start_time=baseline_runs[0].start_time,
                end_time=baseline_runs[-1].end_time,
                duration=sum(r.duration for r in baseline_runs) / num_runs,
                status=ValidationStatus.PASS,
                metrics=baseline_metrics,
                raw_data=[r.metrics for r in baseline_runs],
            )

            # Store baseline
            self.baselines[benchmark_type.value] = baseline
            await self._save_baseline(baseline)

            self.logger.info(f"Baseline established for {benchmark_type.value}")

            return baseline

        except Exception as e:
            self.logger.error(f"Failed to establish baseline: {e}")
            raise

    def _calculate_average_metrics(
        self, results: List[BenchmarkResult]
    ) -> Dict[str, float]:
        """Calculate average metrics from multiple benchmark results"""
        if not results:
            return {}

        # Collect all metric names
        all_metrics = set()
        for result in results:
            all_metrics.update(result.metrics.keys())

        # Calculate averages
        averaged_metrics = {}
        for metric in all_metrics:
            values = []
            for result in results:
                if metric in result.metrics and isinstance(
                    result.metrics[metric], (int, float)
                ):
                    values.append(result.metrics[metric])

            if values:
                averaged_metrics[metric] = statistics.mean(values)
                averaged_metrics[f"{metric}_std"] = (
                    statistics.stdev(values) if len(values) > 1 else 0
                )

        return averaged_metrics

    def _get_baseline(self, benchmark_type: BenchmarkType) -> Optional[BenchmarkResult]:
        """Get baseline for benchmark type"""
        return self.baselines.get(benchmark_type.value)

    async def _analyze_performance(
        self, results: List[BenchmarkResult]
    ) -> Dict[str, Any]:
        """Analyze performance results and provide insights"""
        analysis = {
            "summary": {},
            "trends": {},
            "recommendations": [],
            "performance_score": 0,
        }

        if not results:
            return analysis

        # Calculate summary statistics
        all_metrics = {}
        for result in results:
            for metric, value in result.metrics.items():
                if isinstance(value, (int, float)):
                    if metric not in all_metrics:
                        all_metrics[metric] = []
                    all_metrics[metric].append(value)

        for metric, values in all_metrics.items():
            if values:
                analysis["summary"][metric] = {
                    "avg": statistics.mean(values),
                    "min": min(values),
                    "max": max(values),
                    "std": statistics.stdev(values) if len(values) > 1 else 0,
                }

        # Performance score calculation
        score = 100

        # Deduct points for poor performance
        if "response_time_avg" in analysis["summary"]:
            avg_response_time = analysis["summary"]["response_time_avg"]["avg"]
            if avg_response_time > 1.0:  # >1s is poor
                score -= 30
            elif avg_response_time > 0.5:  # >500ms is concerning
                score -= 15

        if "error_rate" in analysis["summary"]:
            avg_error_rate = analysis["summary"]["error_rate"]["avg"]
            if avg_error_rate > 0.05:  # >5% is poor
                score -= 25
            elif avg_error_rate > 0.01:  # >1% is concerning
                score -= 10

        if "cpu_usage_avg" in analysis["summary"]:
            avg_cpu = analysis["summary"]["cpu_usage_avg"]["avg"]
            if avg_cpu > 90:  # >90% is concerning
                score -= 20
            elif avg_cpu > 80:  # >80% is noteworthy
                score -= 10

        analysis["performance_score"] = max(0, score)

        # Generate recommendations
        if (
            "response_time_avg" in analysis["summary"]
            and analysis["summary"]["response_time_avg"]["avg"] > 0.5
        ):
            analysis["recommendations"].append(
                "Consider optimizing response times - average is above 500ms"
            )

        if (
            "error_rate" in analysis["summary"]
            and analysis["summary"]["error_rate"]["avg"] > 0.01
        ):
            analysis["recommendations"].append(
                "Investigate error causes - error rate is above 1%"
            )

        if (
            "cpu_usage_avg" in analysis["summary"]
            and analysis["summary"]["cpu_usage_avg"]["avg"] > 80
        ):
            analysis["recommendations"].append(
                "Consider CPU optimization or scaling - usage is above 80%"
            )

        return analysis

    async def _save_benchmark_results(self, results: List[BenchmarkResult]):
        """Save benchmark results to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = self.results_dir / f"benchmark_{timestamp}.json"

        results_data = {
            "timestamp": datetime.now().isoformat(),
            "results": [
                {
                    "benchmark_id": r.benchmark_id,
                    "type": r.benchmark_type.value,
                    "name": r.name,
                    "description": r.description,
                    "start_time": r.start_time.isoformat(),
                    "end_time": r.end_time.isoformat(),
                    "duration": r.duration,
                    "status": r.status.value,
                    "metrics": r.metrics,
                    "metadata": r.metadata,
                }
                for r in results
            ],
        }

        with open(results_file, "w") as f:
            json.dump(results_data, f, indent=2)

    async def _save_baseline(self, baseline: BenchmarkResult):
        """Save baseline to file"""
        baseline_file = (
            self.results_dir / f"baseline_{baseline.benchmark_type.value}.json"
        )

        baseline_data = {
            "benchmark_id": baseline.benchmark_id,
            "type": baseline.benchmark_type.value,
            "name": baseline.name,
            "description": baseline.description,
            "start_time": baseline.start_time.isoformat(),
            "end_time": baseline.end_time.isoformat(),
            "duration": baseline.duration,
            "status": baseline.status.value,
            "metrics": baseline.metrics,
            "raw_data": baseline.raw_data,
            "established_at": datetime.now().isoformat(),
        }

        with open(baseline_file, "w") as f:
            json.dump(baseline_data, f, indent=2)

    async def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report"""
        try:
            recent_results = (
                self.benchmark_history[-10:] if self.benchmark_history else []
            )

            analysis = await self._analyze_performance(recent_results)

            # Performance trends
            trends = self._calculate_performance_trends()

            # Current status
            current_status = self._assess_current_performance()

            report = {
                "timestamp": datetime.now().isoformat(),
                "performance_score": analysis.get("performance_score", 0),
                "current_status": current_status,
                "recent_benchmarks": len(recent_results),
                "analysis": analysis,
                "trends": trends,
                "baselines": {k: v.metrics for k, v in self.baselines.items()},
                "recommendations": analysis.get("recommendations", []),
                "next_actions": [
                    "Run regular performance benchmarks to track trends",
                    "Establish baselines for all critical workflows",
                    "Set up automated performance alerts",
                    "Review and optimize poor-performing components",
                ],
            }

            # Save report
            report_file = (
                self.results_dir
                / f"performance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )
            with open(report_file, "w") as f:
                json.dump(report, f, indent=2)

            return report

        except Exception as e:
            self.logger.error(f"Error generating performance report: {e}")
            return {"error": str(e), "timestamp": datetime.now().isoformat()}

    def _calculate_performance_trends(self) -> Dict[str, Any]:
        """Calculate performance trends over time"""
        trends = {}

        if len(self.benchmark_history) < 2:
            return trends

        # Group by metric and calculate trends
        metric_history = {}
        for result in self.benchmark_history[-20:]:  # Last 20 results
            for metric, value in result.metrics.items():
                if isinstance(value, (int, float)):
                    if metric not in metric_history:
                        metric_history[metric] = []
                    metric_history[metric].append(
                        {"value": value, "timestamp": result.start_time}
                    )

        # Calculate trends
        for metric, history in metric_history.items():
            if len(history) >= 3:
                values = [h["value"] for h in history]

                # Simple linear trend
                n = len(values)
                x_sum = sum(range(n))
                y_sum = sum(values)
                xy_sum = sum(i * values[i] for i in range(n))
                x2_sum = sum(i * i for i in range(n))

                if n * x2_sum - x_sum * x_sum != 0:
                    slope = (n * xy_sum - x_sum * y_sum) / (n * x2_sum - x_sum * x_sum)
                    trends[metric] = {
                        "direction": (
                            "improving"
                            if slope < 0
                            else "degrading"
                            if slope > 0
                            else "stable"
                        ),
                        "slope": slope,
                        "latest_value": values[-1],
                        "data_points": len(values),
                    }

        return trends

    def _assess_current_performance(self) -> str:
        """Assess current performance status"""
        if not self.benchmark_history:
            return "no_data"

        latest_result = self.benchmark_history[-1]

        if latest_result.status == ValidationStatus.FAIL:
            return "poor"
        elif latest_result.status == ValidationStatus.WARNING:
            return "concerning"
        else:
            # Check specific metrics
            metrics = latest_result.metrics

            # Response time check
            if "response_time_avg" in metrics and metrics["response_time_avg"] > 1.0:
                return "poor"
            elif "response_time_avg" in metrics and metrics["response_time_avg"] > 0.5:
                return "concerning"

            # Error rate check
            if "error_rate" in metrics and metrics["error_rate"] > 0.05:
                return "poor"
            elif "error_rate" in metrics and metrics["error_rate"] > 0.01:
                return "concerning"

            # Resource usage check
            if "cpu_usage_avg" in metrics and metrics["cpu_usage_avg"] > 90:
                return "concerning"

            return "good"


# Factory function for dependency injection
def create_performance_validation_agent(
    config: Optional[Dict[str, Any]] = None,
) -> PerformanceValidationAgent:
    """Create configured performance validation agent"""
    config = config or {}

    # Create benchmark runner
    benchmark_runner = SystemBenchmarkRunner()

    # Create validator
    validator = RealisticPerformanceValidator()

    return PerformanceValidationAgent(
        benchmark_runner=benchmark_runner,
        validator=validator,
        results_dir=config.get(
            "results_dir", "/Users/nguythe/AiCan_2.0/.aican/performance"
        ),
    )


async def main():
    """Test the performance validation agent"""
    agent = create_performance_validation_agent()

    # Run comprehensive benchmark
    result = await agent.run_comprehensive_benchmark()
    print("Benchmark result:", json.dumps(result, indent=2, default=str))

    # Validate some performance claims
    claims = {
        "response_time_avg": 0.1,  # 100ms - realistic
        "throughput": 1000,  # 1000 RPS - may be optimistic
        "error_rate": 0.0,  # 0% errors - unrealistic for high volume
        "cpu_usage_avg": 0.5,  # 0.5% CPU - unrealistic for active system
    }

    validation = await agent.validate_performance_claims(claims)
    print("Claim validation:", json.dumps(validation, indent=2))

    # Generate performance report
    report = await agent.get_performance_report()
    print("Performance report:", json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(main())
