"""
Performance and Load Testing for AiCan 2.0 Scalability Validation

Comprehensive performance tests covering load testing, scalability validation,
resource utilization monitoring, and performance benchmarking under realistic conditions.
"""

import pytest
import asyncio
import time
import psutil
import threading
import statistics
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from typing import Dict, Any, List, Tuple
from unittest.mock import Mock, AsyncMock, patch
from dataclasses import dataclass, field

from aican.orchestrator.core import AiCanOrchestrator, create_orchestrator
from aican.agents.tu_agent.core import TuAgent, create_tu_agent
from tests.conftest import (
    PerformanceMetrics, assert_performance_metrics,
    create_test_artifact, wait_for_workflow_completion
)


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


@dataclass
class ScalabilityTestResult:
    """Results from scalability testing"""
    test_name: str
    load_levels: List[int]
    throughput_results: List[float]
    response_time_results: List[float]
    error_rate_results: List[float]
    resource_utilization: List[Dict[str, float]]
    scalability_score: float  # 0-100 scale
    breaking_point: int  # Load level where system breaks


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
            "max_cpu_percent": max(m["cpu_percent"] for m in self.metrics)
        }
    
    def _monitor_loop(self):
        """Monitor loop running in separate thread"""
        while self.monitoring:
            try:
                process = psutil.Process()
                memory_info = process.memory_info()
                cpu_percent = process.cpu_percent()
                
                self.metrics.append({
                    "timestamp": time.time(),
                    "memory_mb": memory_info.rss / 1024 / 1024,
                    "cpu_percent": cpu_percent
                })
                
                time.sleep(0.1)  # Sample every 100ms
            except Exception:
                # Continue monitoring even if we can't get metrics
                pass


class LoadTestExecutor:
    """Execute load tests with various patterns"""
    
    def __init__(self):
        self.monitor = PerformanceMonitor()
    
    async def execute_constant_load_test(self, 
                                       target_function,
                                       concurrent_users: int,
                                       duration_seconds: int,
                                       **kwargs) -> LoadTestResult:
        """Execute constant load test"""
        self.monitor.start_monitoring()
        
        start_time = time.time()
        end_time = start_time + duration_seconds
        
        response_times = []
        successful_operations = 0
        failed_operations = 0
        
        async def user_simulation():
            """Simulate a single user's operations"""
            nonlocal successful_operations, failed_operations, response_times
            
            while time.time() < end_time:
                operation_start = time.time()
                try:
                    await target_function(**kwargs)
                    successful_operations += 1
                except Exception:
                    failed_operations += 1
                
                operation_time = time.time() - operation_start
                response_times.append(operation_time)
                
                # Small delay to prevent overwhelming
                await asyncio.sleep(0.01)
        
        # Start all concurrent users
        tasks = [user_simulation() for _ in range(concurrent_users)]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        actual_duration = time.time() - start_time
        resource_metrics = self.monitor.stop_monitoring()
        
        total_operations = successful_operations + failed_operations
        
        return LoadTestResult(
            test_name="constant_load",
            duration=actual_duration,
            total_operations=total_operations,
            successful_operations=successful_operations,
            failed_operations=failed_operations,
            operations_per_second=total_operations / actual_duration if actual_duration > 0 else 0,
            average_response_time=statistics.mean(response_times) if response_times else 0,
            median_response_time=statistics.median(response_times) if response_times else 0,
            p95_response_time=self._percentile(response_times, 95),
            p99_response_time=self._percentile(response_times, 99),
            max_response_time=max(response_times) if response_times else 0,
            min_response_time=min(response_times) if response_times else 0,
            error_rate=failed_operations / total_operations if total_operations > 0 else 0,
            memory_usage_mb=resource_metrics.get("memory_mb", 0),
            cpu_usage_percent=resource_metrics.get("cpu_percent", 0),
            concurrent_users=concurrent_users,
            response_times=response_times
        )
    
    async def execute_ramp_up_test(self,
                                 target_function,
                                 max_users: int,
                                 ramp_duration: int,
                                 hold_duration: int,
                                 **kwargs) -> LoadTestResult:
        """Execute ramp-up load test"""
        self.monitor.start_monitoring()
        
        start_time = time.time()
        response_times = []
        successful_operations = 0
        failed_operations = 0
        
        # Calculate ramp-up schedule
        ramp_step_duration = ramp_duration / max_users
        active_tasks = []
        
        async def user_simulation(user_id: int):
            """Individual user simulation"""
            nonlocal successful_operations, failed_operations, response_times
            
            # Calculate when this user should start
            start_delay = user_id * ramp_step_duration
            await asyncio.sleep(start_delay)
            
            # Run until test ends
            test_end_time = start_time + ramp_duration + hold_duration
            while time.time() < test_end_time:
                operation_start = time.time()
                try:
                    await target_function(**kwargs)
                    successful_operations += 1
                except Exception:
                    failed_operations += 1
                
                operation_time = time.time() - operation_start
                response_times.append(operation_time)
                
                await asyncio.sleep(0.01)
        
        # Start all users with staggered timing
        tasks = [user_simulation(i) for i in range(max_users)]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        actual_duration = time.time() - start_time
        resource_metrics = self.monitor.stop_monitoring()
        
        total_operations = successful_operations + failed_operations
        
        return LoadTestResult(
            test_name="ramp_up",
            duration=actual_duration,
            total_operations=total_operations,
            successful_operations=successful_operations,
            failed_operations=failed_operations,
            operations_per_second=total_operations / actual_duration if actual_duration > 0 else 0,
            average_response_time=statistics.mean(response_times) if response_times else 0,
            median_response_time=statistics.median(response_times) if response_times else 0,
            p95_response_time=self._percentile(response_times, 95),
            p99_response_time=self._percentile(response_times, 99),
            max_response_time=max(response_times) if response_times else 0,
            min_response_time=min(response_times) if response_times else 0,
            error_rate=failed_operations / total_operations if total_operations > 0 else 0,
            memory_usage_mb=resource_metrics.get("memory_mb", 0),
            cpu_usage_percent=resource_metrics.get("cpu_percent", 0),
            concurrent_users=max_users,
            response_times=response_times
        )
    
    async def execute_scalability_test(self,
                                     target_function,
                                     load_levels: List[int],
                                     duration_per_level: int,
                                     **kwargs) -> ScalabilityTestResult:
        """Execute scalability test across multiple load levels"""
        throughput_results = []
        response_time_results = []
        error_rate_results = []
        resource_utilization = []
        
        for load_level in load_levels:
            print(f"Testing load level: {load_level} concurrent users")
            
            result = await self.execute_constant_load_test(
                target_function=target_function,
                concurrent_users=load_level,
                duration_seconds=duration_per_level,
                **kwargs
            )
            
            throughput_results.append(result.operations_per_second)
            response_time_results.append(result.average_response_time)
            error_rate_results.append(result.error_rate)
            resource_utilization.append({
                "memory_mb": result.memory_usage_mb,
                "cpu_percent": result.cpu_usage_percent
            })
            
            # Break if error rate becomes too high
            if result.error_rate > 0.1:  # 10% error rate threshold
                break
            
            # Cool down between levels
            await asyncio.sleep(2)
        
        # Calculate scalability score
        scalability_score = self._calculate_scalability_score(
            load_levels[:len(throughput_results)],
            throughput_results,
            error_rate_results
        )
        
        # Find breaking point
        breaking_point = self._find_breaking_point(
            load_levels[:len(error_rate_results)],
            error_rate_results
        )
        
        return ScalabilityTestResult(
            test_name="scalability",
            load_levels=load_levels[:len(throughput_results)],
            throughput_results=throughput_results,
            response_time_results=response_time_results,
            error_rate_results=error_rate_results,
            resource_utilization=resource_utilization,
            scalability_score=scalability_score,
            breaking_point=breaking_point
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
    
    def _calculate_scalability_score(self, 
                                   load_levels: List[int],
                                   throughput_results: List[float],
                                   error_rates: List[float]) -> float:
        """Calculate scalability score (0-100)"""
        if len(throughput_results) < 2:
            return 0.0
        
        # Ideal throughput would be linear scaling
        base_throughput = throughput_results[0]
        base_load = load_levels[0]
        
        score = 0.0
        for i, (load, throughput, error_rate) in enumerate(zip(load_levels, throughput_results, error_rates)):
            if i == 0:
                continue
            
            expected_throughput = base_throughput * (load / base_load)
            actual_ratio = throughput / expected_throughput if expected_throughput > 0 else 0
            
            # Penalize for high error rates
            error_penalty = 1.0 - min(error_rate * 2, 1.0)  # Max 50% penalty
            
            level_score = actual_ratio * error_penalty
            score += level_score
        
        # Normalize to 0-100 scale
        max_possible_score = len(load_levels) - 1
        return min(100.0, (score / max_possible_score) * 100) if max_possible_score > 0 else 0.0
    
    def _find_breaking_point(self, load_levels: List[int], error_rates: List[float]) -> int:
        """Find the load level where system starts breaking"""
        breaking_threshold = 0.05  # 5% error rate
        
        for load, error_rate in zip(load_levels, error_rates):
            if error_rate > breaking_threshold:
                return load
        
        return load_levels[-1] if load_levels else 0


@pytest.mark.performance
class TestOrchestatorPerformance:
    """Test orchestrator performance under load"""
    
    @pytest.fixture
    async def performance_orchestrator(self):
        """Create orchestrator optimized for performance testing"""
        orchestrator = create_orchestrator()
        await orchestrator.initialize()
        return orchestrator
    
    @pytest.mark.asyncio
    async def test_workflow_execution_throughput(self, performance_orchestrator):
        """Test workflow execution throughput"""
        load_executor = LoadTestExecutor()
        
        # Simple workflow for throughput testing
        simple_workflow = {
            "execution_strategy": "sequential",
            "type": "workflow",
            "steps": [
                {
                    "id": "simple_step",
                    "type": "data_processing",
                    "timeout": 1
                }
            ]
        }
        
        async def execute_workflow():
            workflow_config = simple_workflow.copy()
            workflow_config["workflow_id"] = f"throughput_test_{time.time()}"
            return await performance_orchestrator.execute(workflow_config)
        
        # Execute constant load test
        result = await load_executor.execute_constant_load_test(
            target_function=execute_workflow,
            concurrent_users=10,
            duration_seconds=30
        )
        
        # Performance assertions
        assert result.operations_per_second > 5, f"Throughput too low: {result.operations_per_second} ops/sec"
        assert result.error_rate < 0.05, f"Error rate too high: {result.error_rate * 100}%"
        assert result.average_response_time < 2.0, f"Response time too high: {result.average_response_time}s"
        
        print(f"Workflow Throughput Test Results:")
        print(f"  Operations/sec: {result.operations_per_second:.2f}")
        print(f"  Average response time: {result.average_response_time:.3f}s")
        print(f"  Error rate: {result.error_rate * 100:.2f}%")
        print(f"  Memory usage: {result.memory_usage_mb:.1f} MB")
    
    @pytest.mark.asyncio
    async def test_orchestrator_scalability(self, performance_orchestrator):
        """Test orchestrator scalability across different load levels"""
        load_executor = LoadTestExecutor()
        
        simple_workflow = {
            "execution_strategy": "sequential",
            "type": "workflow",
            "steps": [
                {
                    "id": "scalability_step",
                    "type": "data_processing",
                    "timeout": 1
                }
            ]
        }
        
        async def execute_workflow():
            workflow_config = simple_workflow.copy()
            workflow_config["workflow_id"] = f"scalability_test_{time.time()}"
            return await performance_orchestrator.execute(workflow_config)
        
        # Test different load levels
        load_levels = [1, 5, 10, 20, 30]
        
        result = await load_executor.execute_scalability_test(
            target_function=execute_workflow,
            load_levels=load_levels,
            duration_per_level=15
        )
        
        # Scalability assertions
        assert result.scalability_score > 60, f"Scalability score too low: {result.scalability_score}"
        assert result.breaking_point >= 20, f"Breaking point too low: {result.breaking_point}"
        
        print(f"Orchestrator Scalability Test Results:")
        print(f"  Scalability score: {result.scalability_score:.1f}/100")
        print(f"  Breaking point: {result.breaking_point} concurrent users")
        print(f"  Load levels tested: {result.load_levels}")
        print(f"  Throughput results: {[f'{t:.2f}' for t in result.throughput_results]}")
    
    @pytest.mark.asyncio
    async def test_complex_workflow_performance(self, performance_orchestrator):
        """Test performance with complex workflows"""
        load_executor = LoadTestExecutor()
        
        complex_workflow = {
            "execution_strategy": "parallel",
            "type": "workflow",
            "max_parallel_steps": 3,
            "steps": [
                {
                    "id": f"parallel_step_{i}",
                    "type": "data_processing",
                    "timeout": 2
                }
                for i in range(5)
            ]
        }
        
        async def execute_complex_workflow():
            workflow_config = complex_workflow.copy()
            workflow_config["workflow_id"] = f"complex_test_{time.time()}"
            return await performance_orchestrator.execute(workflow_config)
        
        result = await load_executor.execute_constant_load_test(
            target_function=execute_complex_workflow,
            concurrent_users=5,
            duration_seconds=20
        )
        
        # Complex workflow should still perform reasonably
        assert result.operations_per_second > 1, f"Complex workflow throughput too low: {result.operations_per_second}"
        assert result.error_rate < 0.1, f"Complex workflow error rate too high: {result.error_rate * 100}%"
        
        print(f"Complex Workflow Performance Results:")
        print(f"  Operations/sec: {result.operations_per_second:.2f}")
        print(f"  P95 response time: {result.p95_response_time:.3f}s")
        print(f"  Memory usage: {result.memory_usage_mb:.1f} MB")
    
    @pytest.mark.asyncio
    async def test_memory_and_resource_efficiency(self, performance_orchestrator):
        """Test memory and resource efficiency under sustained load"""
        load_executor = LoadTestExecutor()
        
        # Long-running test to check for memory leaks
        async def execute_workflow():
            workflow_config = {
                "workflow_id": f"memory_test_{time.time()}",
                "execution_strategy": "sequential",
                "type": "workflow",
                "steps": [
                    {
                        "id": "memory_step",
                        "type": "data_processing",
                        "timeout": 0.5
                    }
                ]
            }
            return await performance_orchestrator.execute(workflow_config)
        
        # Run for extended period
        result = await load_executor.execute_constant_load_test(
            target_function=execute_workflow,
            concurrent_users=5,
            duration_seconds=60  # 1 minute sustained load
        )
        
        # Memory efficiency assertions
        assert result.memory_usage_mb < 200, f"Memory usage too high: {result.memory_usage_mb} MB"
        assert result.cpu_usage_percent < 80, f"CPU usage too high: {result.cpu_usage_percent}%"
        
        print(f"Resource Efficiency Test Results:")
        print(f"  Average memory usage: {result.memory_usage_mb:.1f} MB")
        print(f"  Average CPU usage: {result.cpu_usage_percent:.1f}%")
        print(f"  Total operations: {result.total_operations}")


@pytest.mark.performance
class TestTuAgentPerformance:
    """Test Tu Agent performance under load"""
    
    @pytest.fixture
    async def performance_tu_agent(self):
        """Create Tu Agent optimized for performance testing"""
        agent = create_tu_agent("performance_tu_agent")
        await agent.initialize()
        
        # Mock heavy operations for controlled testing
        with patch.object(agent.workflow_orchestrator, 'start_workflow') as mock_start:
            mock_start.return_value = "perf_workflow"
            
            with patch.object(agent.workflow_orchestrator, 'get_workflow_status') as mock_status:
                mock_status.return_value = {
                    "is_active": False,
                    "status": "completed",
                    "phases": [],
                    "duration_seconds": 0.1,
                    "success_rate": 1.0
                }
                
                with patch.object(agent, '_sync_workflow_to_notion'):
                    yield agent
    
    @pytest.mark.asyncio
    async def test_tu_agent_execution_throughput(self, performance_tu_agent):
        """Test Tu Agent execution throughput"""
        load_executor = LoadTestExecutor()
        
        test_state = {
            "session_id": "performance_test",
            "tasks": [
                {
                    "id": "perf_task",
                    "description": "Performance test workflow",
                    "priority": "normal"
                }
            ]
        }
        
        async def execute_tu_agent():
            return await performance_tu_agent.execute(test_state.copy())
        
        result = await load_executor.execute_constant_load_test(
            target_function=execute_tu_agent,
            concurrent_users=8,
            duration_seconds=30
        )
        
        # Tu Agent should handle high throughput
        assert result.operations_per_second > 10, f"Tu Agent throughput too low: {result.operations_per_second}"
        assert result.error_rate < 0.02, f"Tu Agent error rate too high: {result.error_rate * 100}%"
        
        print(f"Tu Agent Throughput Test Results:")
        print(f"  Operations/sec: {result.operations_per_second:.2f}")
        print(f"  Average response time: {result.average_response_time:.3f}s")
        print(f"  P99 response time: {result.p99_response_time:.3f}s")
    
    @pytest.mark.asyncio
    async def test_tu_agent_concurrent_workflows(self, performance_tu_agent):
        """Test Tu Agent handling concurrent workflows"""
        load_executor = LoadTestExecutor()
        
        # Different workflow types
        workflow_types = [
            "notion_integration",
            "remote_development", 
            "comprehensive_development",
            "custom"
        ]
        
        async def execute_varied_workflow():
            import random
            workflow_type = random.choice(workflow_types)
            
            test_state = {
                "session_id": f"concurrent_test_{time.time()}",
                "tasks": [
                    {
                        "id": f"concurrent_task_{workflow_type}",
                        "description": f"Execute {workflow_type} workflow",
                        "priority": "normal"
                    }
                ]
            }
            return await performance_tu_agent.execute(test_state)
        
        result = await load_executor.execute_constant_load_test(
            target_function=execute_varied_workflow,
            concurrent_users=12,
            duration_seconds=25
        )
        
        # Should handle variety of concurrent workflows
        assert result.operations_per_second > 8, f"Varied workflow throughput too low: {result.operations_per_second}"
        assert result.error_rate < 0.05, f"Varied workflow error rate too high: {result.error_rate * 100}%"
        
        print(f"Tu Agent Concurrent Workflows Test Results:")
        print(f"  Operations/sec: {result.operations_per_second:.2f}")
        print(f"  Error rate: {result.error_rate * 100:.2f}%")
        print(f"  Memory usage: {result.memory_usage_mb:.1f} MB")
    
    @pytest.mark.asyncio
    async def test_tu_agent_ramp_up_performance(self, performance_tu_agent):
        """Test Tu Agent performance during load ramp-up"""
        load_executor = LoadTestExecutor()
        
        test_state = {
            "session_id": "ramp_up_test",
            "tasks": [
                {
                    "id": "ramp_task",
                    "description": "Ramp up performance test",
                    "priority": "normal"
                }
            ]
        }
        
        async def execute_tu_agent():
            return await performance_tu_agent.execute(test_state.copy())
        
        result = await load_executor.execute_ramp_up_test(
            target_function=execute_tu_agent,
            max_users=15,
            ramp_duration=20,
            hold_duration=15
        )
        
        # Should handle gradual load increase well
        assert result.operations_per_second > 5, f"Ramp-up throughput too low: {result.operations_per_second}"
        assert result.error_rate < 0.08, f"Ramp-up error rate too high: {result.error_rate * 100}%"
        
        print(f"Tu Agent Ramp-up Test Results:")
        print(f"  Final operations/sec: {result.operations_per_second:.2f}")
        print(f"  Max response time: {result.max_response_time:.3f}s")
        print(f"  CPU usage: {result.cpu_usage_percent:.1f}%")


@pytest.mark.performance
@pytest.mark.load
class TestSystemLoadLimits:
    """Test system behavior at load limits"""
    
    @pytest.mark.asyncio
    async def test_breaking_point_identification(self, load_test_scenarios):
        """Test system breaking point identification"""
        orchestrator = create_orchestrator()
        await orchestrator.initialize()
        
        load_executor = LoadTestExecutor()
        
        async def stress_test_operation():
            workflow_config = {
                "workflow_id": f"stress_test_{time.time()}",
                "execution_strategy": "parallel",
                "type": "workflow",
                "max_parallel_steps": 5,
                "steps": [
                    {
                        "id": f"stress_step_{i}",
                        "type": "data_processing",
                        "timeout": 1
                    }
                    for i in range(10)  # Many parallel steps
                ]
            }
            return await orchestrator.execute(workflow_config)
        
        # Progressive load testing to find breaking point
        load_levels = [5, 10, 20, 40, 60, 80, 100]
        
        result = await load_executor.execute_scalability_test(
            target_function=stress_test_operation,
            load_levels=load_levels,
            duration_per_level=10
        )
        
        print(f"Breaking Point Test Results:")
        print(f"  Breaking point: {result.breaking_point} concurrent users")
        print(f"  Scalability score: {result.scalability_score:.1f}/100")
        print(f"  Error rates by load: {[f'{e*100:.1f}%' for e in result.error_rate_results]}")
        
        # System should have reasonable breaking point
        assert result.breaking_point >= 20, f"Breaking point too low: {result.breaking_point}"
    
    @pytest.mark.asyncio
    async def test_recovery_after_overload(self):
        """Test system recovery after overload conditions"""
        orchestrator = create_orchestrator()
        await orchestrator.initialize()
        
        load_executor = LoadTestExecutor()
        
        async def recovery_test_operation():
            workflow_config = {
                "workflow_id": f"recovery_test_{time.time()}",
                "execution_strategy": "sequential",
                "type": "workflow",
                "steps": [
                    {
                        "id": "recovery_step",
                        "type": "data_processing",
                        "timeout": 0.5
                    }
                ]
            }
            return await orchestrator.execute(workflow_config)
        
        # Phase 1: Normal load
        normal_result = await load_executor.execute_constant_load_test(
            target_function=recovery_test_operation,
            concurrent_users=10,
            duration_seconds=10
        )
        
        # Phase 2: Overload
        overload_result = await load_executor.execute_constant_load_test(
            target_function=recovery_test_operation,
            concurrent_users=50,  # High load
            duration_seconds=10
        )
        
        # Phase 3: Recovery
        await asyncio.sleep(5)  # Cool down period
        
        recovery_result = await load_executor.execute_constant_load_test(
            target_function=recovery_test_operation,
            concurrent_users=10,  # Back to normal
            duration_seconds=10
        )
        
        print(f"Recovery Test Results:")
        print(f"  Normal load throughput: {normal_result.operations_per_second:.2f} ops/sec")
        print(f"  Overload throughput: {overload_result.operations_per_second:.2f} ops/sec")
        print(f"  Recovery throughput: {recovery_result.operations_per_second:.2f} ops/sec")
        print(f"  Recovery ratio: {recovery_result.operations_per_second / normal_result.operations_per_second:.2f}")
        
        # System should recover to near-normal performance
        recovery_ratio = recovery_result.operations_per_second / normal_result.operations_per_second
        assert recovery_ratio > 0.8, f"Poor recovery: {recovery_ratio:.2f} ratio"
    
    @pytest.mark.asyncio
    async def test_long_duration_stability(self):
        """Test system stability over extended periods"""
        orchestrator = create_orchestrator()
        await orchestrator.initialize()
        
        load_executor = LoadTestExecutor()
        
        async def stability_test_operation():
            workflow_config = {
                "workflow_id": f"stability_test_{time.time()}",
                "execution_strategy": "sequential", 
                "type": "workflow",
                "steps": [
                    {
                        "id": "stability_step",
                        "type": "data_processing",
                        "timeout": 1
                    }
                ]
            }
            return await orchestrator.execute(workflow_config)
        
        # Extended duration test
        result = await load_executor.execute_constant_load_test(
            target_function=stability_test_operation,
            concurrent_users=8,
            duration_seconds=120  # 2 minutes
        )
        
        print(f"Long Duration Stability Test Results:")
        print(f"  Duration: {result.duration:.1f} seconds")
        print(f"  Total operations: {result.total_operations}")
        print(f"  Error rate: {result.error_rate * 100:.2f}%")
        print(f"  Average memory usage: {result.memory_usage_mb:.1f} MB")
        
        # Should maintain stability over time
        assert result.error_rate < 0.05, f"Stability error rate too high: {result.error_rate * 100}%"
        assert result.operations_per_second > 3, f"Stability throughput degraded: {result.operations_per_second}"


@pytest.mark.performance
class TestPerformanceBenchmarks:
    """Establish performance benchmarks for the system"""
    
    @pytest.mark.asyncio
    async def test_baseline_performance_benchmark(self):
        """Establish baseline performance benchmarks"""
        orchestrator = create_orchestrator()
        await orchestrator.initialize()
        
        load_executor = LoadTestExecutor()
        
        # Benchmark workflow
        benchmark_workflow = {
            "execution_strategy": "sequential",
            "type": "workflow",
            "steps": [
                {
                    "id": "benchmark_step_1",
                    "type": "data_processing",
                    "timeout": 1
                },
                {
                    "id": "benchmark_step_2", 
                    "type": "analysis",
                    "timeout": 1,
                    "dependencies": ["benchmark_step_1"]
                }
            ]
        }
        
        async def benchmark_operation():
            workflow_config = benchmark_workflow.copy()
            workflow_config["workflow_id"] = f"benchmark_{time.time()}"
            return await orchestrator.execute(workflow_config)
        
        # Multiple test runs for statistical significance
        benchmark_results = []
        
        for run in range(3):
            result = await load_executor.execute_constant_load_test(
                target_function=benchmark_operation,
                concurrent_users=10,
                duration_seconds=20
            )
            benchmark_results.append(result)
            await asyncio.sleep(2)  # Cool down between runs
        
        # Calculate benchmark statistics
        avg_throughput = statistics.mean(r.operations_per_second for r in benchmark_results)
        avg_response_time = statistics.mean(r.average_response_time for r in benchmark_results)
        avg_memory = statistics.mean(r.memory_usage_mb for r in benchmark_results)
        max_error_rate = max(r.error_rate for r in benchmark_results)
        
        print(f"Performance Benchmark Results:")
        print(f"  Average throughput: {avg_throughput:.2f} ops/sec")
        print(f"  Average response time: {avg_response_time:.3f}s")
        print(f"  Average memory usage: {avg_memory:.1f} MB")
        print(f"  Maximum error rate: {max_error_rate * 100:.2f}%")
        
        # Establish benchmark thresholds
        benchmarks = {
            "min_throughput": avg_throughput * 0.8,  # 80% of average
            "max_response_time": avg_response_time * 1.5,  # 150% of average
            "max_memory_usage": avg_memory * 1.3,  # 130% of average
            "max_error_rate": 0.05  # 5% absolute
        }
        
        print(f"Established Benchmarks:")
        for key, value in benchmarks.items():
            print(f"  {key}: {value:.3f}")
        
        # Validate benchmark quality
        assert avg_throughput > 5, "Baseline throughput too low for meaningful benchmarks"
        assert max_error_rate < 0.05, "Baseline error rate too high"
        assert avg_response_time < 5.0, "Baseline response time too high"