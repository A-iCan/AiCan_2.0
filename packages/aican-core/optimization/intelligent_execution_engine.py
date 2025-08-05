"""
Intelligent Execution Engine for AiCan 2.0

This module provides advanced parallel execution capabilities with intelligent
task scheduling, resource optimization, and performance monitoring.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for execution optimization operations.
"""

import asyncio
import time
import threading
import psutil
from typing import Dict, List, Any, Optional, Callable, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from collections import defaultdict, deque
import weakref
import json
import logging
from enum import Enum


class ExecutionStrategy(Enum):
    """Execution strategies for different workload types"""
    SEQUENTIAL = "sequential"
    PARALLEL_THREADS = "parallel_threads"
    PARALLEL_PROCESSES = "parallel_processes"
    INTELLIGENT = "intelligent"
    ADAPTIVE = "adaptive"
    PRIORITY_BASED = "priority_based"


class TaskPriority(Enum):
    """Task priority levels"""
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4
    BACKGROUND = 5


@dataclass
class ExecutionTask:
    """Enhanced task definition for intelligent execution"""
    id: str
    name: str
    function: Callable
    args: tuple = field(default_factory=tuple)
    kwargs: Dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    estimated_duration: float = 1.0  # seconds
    resource_requirements: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    max_retries: int = 3
    timeout: Optional[float] = None
    cache_key: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    """Execution result with performance metrics"""
    task_id: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time: float = 0.0
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    retry_count: int = 0
    worker_id: Optional[str] = None


class ResourceMonitor:
    """Real-time resource monitoring for optimal task allocation"""
    
    def __init__(self):
        self.cpu_usage_history = deque(maxlen=100)
        self.memory_usage_history = deque(maxlen=100)
        self.load_average_history = deque(maxlen=100)
        self.monitoring_active = False
        self._monitor_thread = None
    
    def start_monitoring(self):
        """Start resource monitoring"""
        self.monitoring_active = True
        self._monitor_thread = threading.Thread(target=self._monitor_resources, daemon=True)
        self._monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop resource monitoring"""
        self.monitoring_active = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=1.0)
    
    def _monitor_resources(self):
        """Monitor system resources continuously"""
        while self.monitoring_active:
            try:
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                load_avg = psutil.getloadavg()[0] if hasattr(psutil, 'getloadavg') else cpu_percent / 100
                
                self.cpu_usage_history.append(cpu_percent)
                self.memory_usage_history.append(memory.percent)
                self.load_average_history.append(load_avg)
                
                time.sleep(1)
            except Exception as e:
                logging.warning(f"Resource monitoring error: {e}")
                time.sleep(5)
    
    def get_current_load(self) -> Dict[str, float]:
        """Get current system load metrics"""
        return {
            "cpu_usage": self.cpu_usage_history[-1] if self.cpu_usage_history else 0.0,
            "memory_usage": self.memory_usage_history[-1] if self.memory_usage_history else 0.0,
            "load_average": self.load_average_history[-1] if self.load_average_history else 0.0
        }
    
    def get_load_trend(self, window_size: int = 10) -> Dict[str, float]:
        """Calculate load trend over specified window"""
        if len(self.cpu_usage_history) < window_size:
            return {"cpu_trend": 0.0, "memory_trend": 0.0, "load_trend": 0.0}
        
        recent_cpu = list(self.cpu_usage_history)[-window_size:]
        recent_memory = list(self.memory_usage_history)[-window_size:]
        recent_load = list(self.load_average_history)[-window_size:]
        
        cpu_trend = (recent_cpu[-1] - recent_cpu[0]) / window_size
        memory_trend = (recent_memory[-1] - recent_memory[0]) / window_size
        load_trend = (recent_load[-1] - recent_load[0]) / window_size
        
        return {
            "cpu_trend": cpu_trend,
            "memory_trend": memory_trend,
            "load_trend": load_trend
        }
    
    def recommend_execution_strategy(self) -> ExecutionStrategy:
        """Recommend optimal execution strategy based on current load"""
        current_load = self.get_current_load()
        load_trend = self.get_load_trend()
        
        cpu_usage = current_load["cpu_usage"]
        memory_usage = current_load["memory_usage"]
        
        # High load - use sequential execution
        if cpu_usage > 80 or memory_usage > 85:
            return ExecutionStrategy.SEQUENTIAL
        
        # Medium load with positive trend - use thread-based parallelism
        elif cpu_usage > 50 or load_trend["cpu_trend"] > 5:
            return ExecutionStrategy.PARALLEL_THREADS
        
        # Low load - use process-based parallelism for CPU-intensive tasks
        elif cpu_usage < 30 and memory_usage < 50:
            return ExecutionStrategy.PARALLEL_PROCESSES
        
        # Default to intelligent strategy
        return ExecutionStrategy.INTELLIGENT


class TaskScheduler:
    """Intelligent task scheduler with priority-based execution"""
    
    def __init__(self):
        self.task_queue = defaultdict(deque)  # Priority-based queues
        self.dependency_graph = {}
        self.completed_tasks = set()
        self.running_tasks = set()
        self.task_registry = {}
        self._lock = threading.Lock()
    
    def add_task(self, task: ExecutionTask):
        """Add task to scheduler"""
        with self._lock:
            self.task_registry[task.id] = task
            self.task_queue[task.priority].append(task)
            
            # Build dependency graph
            if task.dependencies:
                self.dependency_graph[task.id] = set(task.dependencies)
            else:
                self.dependency_graph[task.id] = set()
    
    def get_next_ready_task(self) -> Optional[ExecutionTask]:
        """Get next task that's ready to execute (dependencies satisfied)"""
        with self._lock:
            # Check queues in priority order
            for priority in TaskPriority:
                queue = self.task_queue[priority]
                
                # Find first task with satisfied dependencies
                for i, task in enumerate(queue):
                    if self._are_dependencies_satisfied(task.id):
                        # Remove from queue and mark as running
                        queue.remove(task)
                        self.running_tasks.add(task.id)
                        return task
            
            return None
    
    def _are_dependencies_satisfied(self, task_id: str) -> bool:
        """Check if all dependencies for a task are satisfied"""
        dependencies = self.dependency_graph.get(task_id, set())
        return dependencies.issubset(self.completed_tasks)
    
    def mark_task_completed(self, task_id: str):
        """Mark task as completed"""
        with self._lock:
            self.running_tasks.discard(task_id)
            self.completed_tasks.add(task_id)
    
    def mark_task_failed(self, task_id: str):
        """Mark task as failed and handle dependencies"""
        with self._lock:
            self.running_tasks.discard(task_id)
            # Could implement failure handling logic here
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status"""
        with self._lock:
            return {
                "total_tasks": len(self.task_registry),
                "completed_tasks": len(self.completed_tasks),
                "running_tasks": len(self.running_tasks),
                "pending_tasks": sum(len(queue) for queue in self.task_queue.values()),
                "queue_breakdown": {
                    priority.name: len(self.task_queue[priority])
                    for priority in TaskPriority
                }
            }


class IntelligentExecutionEngine:
    """Advanced execution engine with intelligent scheduling and optimization"""
    
    def __init__(self, max_workers: int = None):
        self.max_workers = max_workers or min(32, (psutil.cpu_count() or 1) + 4)
        self.resource_monitor = ResourceMonitor()
        self.task_scheduler = TaskScheduler()
        self.thread_executor = ThreadPoolExecutor(max_workers=self.max_workers)
        self.process_executor = ProcessPoolExecutor(max_workers=max(1, psutil.cpu_count() or 1))
        
        # Performance tracking
        self.execution_history = deque(maxlen=1000)
        self.performance_stats = defaultdict(list)
        
        # Cache for task results
        self.result_cache = {}
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Adaptive parameters
        self.adaptive_config = {
            "parallel_threshold": 0.5,  # CPU usage threshold for parallel execution
            "cache_ttl": 3600,  # Cache time-to-live in seconds
            "performance_window": 100,  # Number of executions to track for performance
        }
        
        self._shutdown = False
    
    def start(self):
        """Start the execution engine"""
        self.resource_monitor.start_monitoring()
        logging.info("Intelligent Execution Engine started")
    
    def shutdown(self):
        """Shutdown the execution engine"""
        self._shutdown = True
        self.resource_monitor.stop_monitoring()
        self.thread_executor.shutdown(wait=True)
        self.process_executor.shutdown(wait=True)
        logging.info("Intelligent Execution Engine shutdown")
    
    async def execute_task(self, task: ExecutionTask) -> ExecutionResult:
        """Execute a single task with intelligent optimization"""
        # Check cache first
        if task.cache_key and task.cache_key in self.result_cache:
            cached_result, timestamp = self.result_cache[task.cache_key]
            if time.time() - timestamp < self.adaptive_config["cache_ttl"]:
                self.cache_hits += 1
                return ExecutionResult(
                    task_id=task.id,
                    success=True,
                    result=cached_result,
                    execution_time=0.0,
                    start_time=datetime.now(),
                    end_time=datetime.now()
                )
        
        self.cache_misses += 1
        
        # Execute task
        start_time = datetime.now()
        start_resources = self.resource_monitor.get_current_load()
        
        try:
            # Determine execution strategy
            strategy = self._determine_execution_strategy(task)
            
            # Execute based on strategy
            if strategy == ExecutionStrategy.PARALLEL_PROCESSES:
                future = self.process_executor.submit(task.function, *task.args, **task.kwargs)
                result = await asyncio.wrap_future(future)
            else:
                future = self.thread_executor.submit(task.function, *task.args, **task.kwargs)
                result = await asyncio.wrap_future(future)
            
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            # Cache result if cacheable
            if task.cache_key:
                self.result_cache[task.cache_key] = (result, time.time())
            
            # Create execution result
            execution_result = ExecutionResult(
                task_id=task.id,
                success=True,
                result=result,
                execution_time=execution_time,
                start_time=start_time,
                end_time=end_time
            )
            
            # Track performance
            self._track_performance(task, execution_result, start_resources)
            
            return execution_result
            
        except Exception as e:
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            return ExecutionResult(
                task_id=task.id,
                success=False,
                error=str(e),
                execution_time=execution_time,
                start_time=start_time,
                end_time=end_time
            )
    
    async def execute_batch(self, tasks: List[ExecutionTask]) -> List[ExecutionResult]:
        """Execute a batch of tasks with intelligent scheduling"""
        # Add tasks to scheduler
        for task in tasks:
            self.task_scheduler.add_task(task)
        
        results = []
        active_executions = []
        
        while True:
            # Start new tasks if resources allow
            while len(active_executions) < self.max_workers:
                next_task = self.task_scheduler.get_next_ready_task()
                if not next_task:
                    break
                
                # Start task execution
                execution_future = asyncio.create_task(self.execute_task(next_task))
                active_executions.append((next_task, execution_future))
            
            # Check for completed executions
            if not active_executions:
                break
            
            # Wait for at least one task to complete
            done, pending = await asyncio.wait(
                [future for _, future in active_executions],
                return_when=asyncio.FIRST_COMPLETED
            )
            
            # Process completed tasks
            completed_executions = []
            for task, future in active_executions:
                if future in done:
                    result = await future
                    results.append(result)
                    
                    if result.success:
                        self.task_scheduler.mark_task_completed(task.id)
                    else:
                        self.task_scheduler.mark_task_failed(task.id)
                    
                    completed_executions.append((task, future))
            
            # Remove completed executions
            for completed in completed_executions:
                active_executions.remove(completed)
        
        return results
    
    def _determine_execution_strategy(self, task: ExecutionTask) -> ExecutionStrategy:
        """Determine optimal execution strategy for a task"""
        # Use resource monitor recommendation as base
        base_strategy = self.resource_monitor.recommend_execution_strategy()
        
        # Override based on task characteristics
        resource_reqs = task.resource_requirements
        
        # CPU-intensive tasks benefit from process parallelism when resources allow
        if resource_reqs.get("cpu_intensive", False) and base_strategy != ExecutionStrategy.SEQUENTIAL:
            return ExecutionStrategy.PARALLEL_PROCESSES
        
        # I/O-intensive tasks benefit from thread parallelism
        if resource_reqs.get("io_intensive", False):
            return ExecutionStrategy.PARALLEL_THREADS
        
        # Memory-intensive tasks should use sequential execution
        if resource_reqs.get("memory_intensive", False):
            return ExecutionStrategy.SEQUENTIAL
        
        return base_strategy
    
    def _track_performance(self, task: ExecutionTask, result: ExecutionResult, start_resources: Dict[str, float]):
        """Track performance metrics for adaptive optimization"""
        end_resources = self.resource_monitor.get_current_load()
        
        perf_data = {
            "task_id": task.id,
            "execution_time": result.execution_time,
            "estimated_duration": task.estimated_duration,
            "accuracy_ratio": result.execution_time / task.estimated_duration if task.estimated_duration > 0 else 1.0,
            "cpu_delta": end_resources["cpu_usage"] - start_resources["cpu_usage"],
            "memory_delta": end_resources["memory_usage"] - start_resources["memory_usage"],
            "timestamp": datetime.now()
        }
        
        self.execution_history.append(perf_data)
        self.performance_stats[task.name].append(perf_data)
        
        # Adaptive optimization
        self._update_adaptive_parameters()
    
    def _update_adaptive_parameters(self):
        """Update adaptive parameters based on performance history"""
        if len(self.execution_history) < 10:
            return
        
        recent_history = list(self.execution_history)[-50:]  # Last 50 executions
        
        # Calculate average accuracy
        accuracy_ratios = [h["accuracy_ratio"] for h in recent_history]
        avg_accuracy = sum(accuracy_ratios) / len(accuracy_ratios)
        
        # Adjust estimation accuracy if needed
        if avg_accuracy > 1.5:  # Tasks taking 50% longer than estimated
            # Could adjust scheduling parameters here
            pass
        
        # Calculate cache hit rate
        total_requests = self.cache_hits + self.cache_misses
        if total_requests > 0:
            hit_rate = self.cache_hits / total_requests
            
            # Adjust cache TTL based on hit rate
            if hit_rate < 0.3:  # Low hit rate
                self.adaptive_config["cache_ttl"] = min(7200, self.adaptive_config["cache_ttl"] * 1.2)
            elif hit_rate > 0.8:  # High hit rate
                self.adaptive_config["cache_ttl"] = max(1800, self.adaptive_config["cache_ttl"] * 0.9)
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report"""
        if not self.execution_history:
            return {"error": "No execution history available"}
        
        recent_history = list(self.execution_history)[-100:]
        
        # Calculate metrics
        total_executions = len(recent_history)
        avg_execution_time = sum(h["execution_time"] for h in recent_history) / total_executions
        avg_accuracy = sum(h["accuracy_ratio"] for h in recent_history) / total_executions
        
        # Cache metrics
        total_requests = self.cache_hits + self.cache_misses
        cache_hit_rate = self.cache_hits / total_requests if total_requests > 0 else 0
        
        # Resource utilization
        current_load = self.resource_monitor.get_current_load()
        
        return {
            "execution_metrics": {
                "total_executions": total_executions,
                "average_execution_time": avg_execution_time,
                "estimation_accuracy": avg_accuracy,
                "cache_hit_rate": cache_hit_rate,
                "active_workers": len(self.thread_executor._threads) if hasattr(self.thread_executor, '_threads') else 0
            },
            "resource_utilization": current_load,
            "adaptive_parameters": self.adaptive_config,
            "queue_status": self.task_scheduler.get_queue_status(),
            "performance_grade": self._calculate_performance_grade(avg_execution_time, avg_accuracy, cache_hit_rate)
        }
    
    def _calculate_performance_grade(self, avg_time: float, accuracy: float, cache_rate: float) -> str:
        """Calculate overall performance grade"""
        # Score components (0-100 each)
        time_score = max(0, 100 - (avg_time * 10))  # Penalize slow execution
        accuracy_score = max(0, 100 - abs(accuracy - 1.0) * 50)  # Perfect accuracy = 100
        cache_score = cache_rate * 100  # Cache hit rate as percentage
        
        overall_score = (time_score + accuracy_score + cache_score) / 3
        
        if overall_score >= 90:
            return "A+"
        elif overall_score >= 80:
            return "A"
        elif overall_score >= 70:
            return "B"
        elif overall_score >= 60:
            return "C"
        else:
            return "D"


# Example usage and testing functions
async def example_cpu_intensive_task(duration: float = 1.0) -> str:
    """Example CPU-intensive task"""
    import math
    start = time.time()
    result = 0
    while time.time() - start < duration:
        result += math.sqrt(time.time())
    return f"CPU task completed: {result}"


async def example_io_intensive_task(duration: float = 1.0) -> str:
    """Example I/O-intensive task"""
    await asyncio.sleep(duration)
    return f"I/O task completed after {duration}s"


async def demonstration():
    """Demonstrate intelligent execution engine capabilities"""
    engine = IntelligentExecutionEngine(max_workers=4)
    engine.start()
    
    try:
        # Create sample tasks
        tasks = [
            ExecutionTask(
                id="cpu_task_1",
                name="CPU Intensive",
                function=example_cpu_intensive_task,
                kwargs={"duration": 0.5},
                priority=TaskPriority.HIGH,
                resource_requirements={"cpu_intensive": True}
            ),
            ExecutionTask(
                id="io_task_1",
                name="I/O Intensive",
                function=example_io_intensive_task,
                kwargs={"duration": 1.0},
                priority=TaskPriority.NORMAL,
                resource_requirements={"io_intensive": True}
            ),
            ExecutionTask(
                id="io_task_2",
                name="I/O Intensive 2",
                function=example_io_intensive_task,
                kwargs={"duration": 0.8},
                priority=TaskPriority.NORMAL,
                resource_requirements={"io_intensive": True},
                dependencies=["io_task_1"]
            )
        ]
        
        print("🚀 Starting intelligent task execution...")
        start_time = time.time()
        
        # Execute tasks
        results = await engine.execute_batch(tasks)
        
        execution_time = time.time() - start_time
        print(f"✅ Batch execution completed in {execution_time:.2f}s")
        
        # Print results
        for result in results:
            status = "✅" if result.success else "❌"
            print(f"{status} Task {result.task_id}: {result.execution_time:.2f}s")
        
        # Generate performance report
        report = engine.get_performance_report()
        print(f"\n📊 Performance Grade: {report['performance_grade']}")
        print(f"🎯 Cache Hit Rate: {report['execution_metrics']['cache_hit_rate']:.1%}")
        print(f"⚡ Average Execution Time: {report['execution_metrics']['average_execution_time']:.2f}s")
        
    finally:
        engine.shutdown()


if __name__ == "__main__":
    asyncio.run(demonstration())