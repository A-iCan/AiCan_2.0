#!/usr/bin/env python3
"""
Parallel Workflow Executor with Optimization Patterns
Implements hybrid orchestration for improved performance
"""

import asyncio
import logging
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from uuid import uuid4

from ..core.interfaces import (
    ITaskHandler,
    IWorkflowExecutor,
    WorkflowStatus,
)


class ExecutionStrategy(Enum):
    """Workflow execution strategies"""
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    ADAPTIVE = "adaptive"
    MESH = "mesh"
    HUB_SPOKE = "hub_spoke"


@dataclass
class TaskNode:
    """Represents a task in the workflow graph"""
    id: str
    name: str
    handler_type: str
    config: Dict[str, Any]
    dependencies: Set[str] = field(default_factory=set)
    status: str = "pending"
    result: Any = None
    error: Optional[str] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    
    @property
    def duration(self) -> float:
        """Calculate task duration"""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return 0.0
    
    @property
    def is_ready(self) -> bool:
        """Check if task is ready to execute"""
        return self.status == "pending"


@dataclass
class WorkflowGraph:
    """DAG representation of workflow tasks"""
    nodes: Dict[str, TaskNode] = field(default_factory=dict)
    edges: Dict[str, Set[str]] = field(default_factory=lambda: defaultdict(set))
    
    def add_node(self, node: TaskNode):
        """Add a task node to the graph"""
        self.nodes[node.id] = node
        for dep in node.dependencies:
            self.edges[dep].add(node.id)
    
    def get_ready_tasks(self, completed: Set[str]) -> List[TaskNode]:
        """Get tasks that are ready to execute"""
        ready = []
        for node_id, node in self.nodes.items():
            if node.is_ready and node.dependencies.issubset(completed):
                ready.append(node)
        return ready
    
    def get_parallel_groups(self) -> List[List[TaskNode]]:
        """Identify groups of tasks that can run in parallel"""
        groups = []
        completed = set()
        
        while len(completed) < len(self.nodes):
            ready = self.get_ready_tasks(completed)
            if not ready:
                break
            
            groups.append(ready)
            for task in ready:
                task.status = "scheduled"
                completed.add(task.id)
        
        return groups


class ParallelWorkflowExecutor:
    """
    Advanced workflow executor with parallel processing capabilities
    Implements multiple orchestration patterns for optimization
    """
    
    def __init__(
        self,
        task_registry,
        max_workers: int = 10,
        strategy: ExecutionStrategy = ExecutionStrategy.ADAPTIVE
    ):
        """Initialize parallel executor"""
        self.task_registry = task_registry
        self.max_workers = max_workers
        self.strategy = strategy
        self.logger = logging.getLogger(__name__)
        
        # Performance tracking
        self.metrics = defaultdict(lambda: {
            "executions": 0,
            "total_duration": 0.0,
            "avg_duration": 0.0,
            "success_rate": 0.0,
            "failures": 0
        })
        
        # Resource management
        self.semaphore = asyncio.Semaphore(max_workers)
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        
        # Adaptive learning
        self.task_history = defaultdict(list)
        self.optimization_cache = {}
    
    async def execute_workflow(
        self,
        workflow_id: str,
        tasks: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute workflow with selected strategy
        """
        start_time = time.time()
        context = context or {}
        
        try:
            # Build workflow graph
            graph = self._build_graph(tasks)
            
            # Select execution strategy
            if self.strategy == ExecutionStrategy.ADAPTIVE:
                strategy = self._select_adaptive_strategy(graph)
            else:
                strategy = self.strategy
            
            # Execute with selected strategy
            if strategy == ExecutionStrategy.SEQUENTIAL:
                result = await self._execute_sequential(graph, context)
            elif strategy == ExecutionStrategy.PARALLEL:
                result = await self._execute_parallel(graph, context)
            elif strategy == ExecutionStrategy.HUB_SPOKE:
                result = await self._execute_hub_spoke(graph, context)
            elif strategy == ExecutionStrategy.MESH:
                result = await self._execute_mesh(graph, context)
            else:
                result = await self._execute_adaptive(graph, context)
            
            # Update metrics
            duration = time.time() - start_time
            self._update_metrics(workflow_id, duration, True)
            
            return {
                "workflow_id": workflow_id,
                "status": WorkflowStatus.COMPLETED,
                "duration": duration,
                "strategy": strategy.value,
                "results": result
            }
            
        except Exception as e:
            duration = time.time() - start_time
            self._update_metrics(workflow_id, duration, False)
            
            self.logger.error(f"Workflow {workflow_id} failed: {e}")
            return {
                "workflow_id": workflow_id,
                "status": WorkflowStatus.FAILED,
                "duration": duration,
                "error": str(e)
            }
    
    def _build_graph(self, tasks: List[Dict[str, Any]]) -> WorkflowGraph:
        """Build DAG from task list"""
        graph = WorkflowGraph()
        
        for task_config in tasks:
            node = TaskNode(
                id=task_config.get("id", str(uuid4())),
                name=task_config.get("name", "unnamed"),
                handler_type=task_config.get("type", "shell_command"),
                config=task_config.get("config", {}),
                dependencies=set(task_config.get("depends_on", []))
            )
            graph.add_node(node)
        
        return graph
    
    def _select_adaptive_strategy(self, graph: WorkflowGraph) -> ExecutionStrategy:
        """
        Adaptively select best execution strategy based on workflow characteristics
        """
        node_count = len(graph.nodes)
        max_parallelism = len(max(graph.get_parallel_groups(), key=len))
        avg_dependencies = sum(len(n.dependencies) for n in graph.nodes.values()) / node_count
        
        # Decision tree for strategy selection
        if node_count < 5:
            return ExecutionStrategy.SEQUENTIAL
        elif max_parallelism > node_count * 0.5:
            return ExecutionStrategy.PARALLEL
        elif avg_dependencies > 2:
            return ExecutionStrategy.HUB_SPOKE
        else:
            return ExecutionStrategy.MESH
    
    async def _execute_sequential(
        self,
        graph: WorkflowGraph,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute tasks sequentially"""
        results = {}
        
        for node_id in self._topological_sort(graph):
            node = graph.nodes[node_id]
            node.start_time = time.time()
            
            try:
                handler = self.task_registry.get_handler(node.handler_type)
                result = await self._execute_task(handler, node, context)
                
                node.status = "completed"
                node.result = result
                results[node_id] = result
                
                # Update context with result
                context[f"task_{node_id}_result"] = result
                
            except Exception as e:
                node.status = "failed"
                node.error = str(e)
                raise
            
            finally:
                node.end_time = time.time()
        
        return results
    
    async def _execute_parallel(
        self,
        graph: WorkflowGraph,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute tasks in parallel groups"""
        results = {}
        completed = set()
        
        # Get parallel execution groups
        groups = graph.get_parallel_groups()
        
        for group in groups:
            # Execute group in parallel
            group_tasks = []
            for node in group:
                task = self._execute_task_async(node, context, completed)
                group_tasks.append(task)
            
            # Wait for group completion
            group_results = await asyncio.gather(*group_tasks, return_exceptions=True)
            
            # Process results
            for node, result in zip(group, group_results):
                if isinstance(result, Exception):
                    node.status = "failed"
                    node.error = str(result)
                    self.logger.error(f"Task {node.id} failed: {result}")
                else:
                    node.status = "completed"
                    node.result = result
                    results[node.id] = result
                    completed.add(node.id)
                    context[f"task_{node.id}_result"] = result
        
        return results
    
    async def _execute_hub_spoke(
        self,
        graph: WorkflowGraph,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute with hub-and-spoke pattern
        Central coordinator manages task distribution
        """
        results = {}
        task_queue = asyncio.Queue()
        completed = set()
        
        # Initialize task queue
        ready_tasks = graph.get_ready_tasks(completed)
        for task in ready_tasks:
            await task_queue.put(task)
        
        # Worker coroutine
        async def worker(worker_id: int):
            while True:
                try:
                    task = await asyncio.wait_for(task_queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    break
                
                # Execute task
                result = await self._execute_task_async(task, context, completed)
                results[task.id] = result
                completed.add(task.id)
                
                # Add newly ready tasks
                for next_task in graph.get_ready_tasks(completed):
                    if next_task.status == "pending":
                        next_task.status = "scheduled"
                        await task_queue.put(next_task)
        
        # Create worker pool
        workers = [worker(i) for i in range(min(self.max_workers, len(graph.nodes)))]
        await asyncio.gather(*workers)
        
        return results
    
    async def _execute_mesh(
        self,
        graph: WorkflowGraph,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute with mesh pattern
        Tasks communicate directly without central coordination
        """
        results = {}
        
        # Create communication channels
        channels = defaultdict(asyncio.Queue)
        
        async def task_executor(node: TaskNode):
            # Wait for dependencies
            for dep_id in node.dependencies:
                dep_result = await channels[dep_id].get()
                context[f"dep_{dep_id}"] = dep_result
            
            # Execute task
            node.start_time = time.time()
            try:
                handler = self.task_registry.get_handler(node.handler_type)
                result = await self._execute_task(handler, node, context)
                
                node.status = "completed"
                node.result = result
                
                # Broadcast result to dependent tasks
                for dependent_id in graph.edges[node.id]:
                    await channels[node.id].put(result)
                
                return node.id, result
                
            except Exception as e:
                node.status = "failed"
                node.error = str(e)
                raise
            finally:
                node.end_time = time.time()
        
        # Execute all tasks concurrently
        tasks = [task_executor(node) for node in graph.nodes.values()]
        task_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for item in task_results:
            if not isinstance(item, Exception):
                node_id, result = item
                results[node_id] = result
        
        return results
    
    async def _execute_adaptive(
        self,
        graph: WorkflowGraph,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Adaptive execution with dynamic strategy switching
        Implements Plan-Do-Check-Act (PDCA) cycle
        """
        results = {}
        completed = set()
        
        while len(completed) < len(graph.nodes):
            # Plan: Identify ready tasks and optimal strategy
            ready_tasks = graph.get_ready_tasks(completed)
            if not ready_tasks:
                break
            
            # Do: Execute tasks with selected strategy
            if len(ready_tasks) == 1:
                # Single task - execute directly
                task = ready_tasks[0]
                result = await self._execute_task_async(task, context, completed)
                results[task.id] = result
                completed.add(task.id)
            else:
                # Multiple tasks - use parallel execution
                batch_results = await self._execute_batch_adaptive(
                    ready_tasks, context, completed
                )
                results.update(batch_results)
                completed.update(batch_results.keys())
            
            # Check: Analyze performance
            self._analyze_execution_performance(ready_tasks)
            
            # Act: Adjust strategy if needed
            self._adjust_execution_strategy(graph, completed)
        
        return results
    
    async def _execute_batch_adaptive(
        self,
        tasks: List[TaskNode],
        context: Dict[str, Any],
        completed: Set[str]
    ) -> Dict[str, Any]:
        """Execute batch of tasks with adaptive concurrency"""
        results = {}
        
        # Determine optimal concurrency
        optimal_concurrency = self._calculate_optimal_concurrency(tasks)
        
        # Execute with controlled concurrency
        semaphore = asyncio.Semaphore(optimal_concurrency)
        
        async def execute_with_limit(task):
            async with semaphore:
                return await self._execute_task_async(task, context, completed)
        
        # Execute all tasks
        task_futures = [execute_with_limit(task) for task in tasks]
        task_results = await asyncio.gather(*task_futures, return_exceptions=True)
        
        # Process results
        for task, result in zip(tasks, task_results):
            if not isinstance(result, Exception):
                results[task.id] = result
            else:
                self.logger.error(f"Task {task.id} failed: {result}")
        
        return results
    
    async def _execute_task_async(
        self,
        node: TaskNode,
        context: Dict[str, Any],
        completed: Set[str]
    ) -> Any:
        """Execute a single task asynchronously"""
        async with self.semaphore:
            node.start_time = time.time()
            
            try:
                handler = self.task_registry.get_handler(node.handler_type)
                result = await self._execute_task(handler, node, context)
                
                node.status = "completed"
                node.result = result
                
                # Record performance
                self.task_history[node.handler_type].append(node.duration)
                
                return result
                
            except Exception as e:
                node.status = "failed"
                node.error = str(e)
                raise
            
            finally:
                node.end_time = time.time()
    
    async def _execute_task(
        self,
        handler: ITaskHandler,
        node: TaskNode,
        context: Dict[str, Any]
    ) -> Any:
        """Execute task with handler"""
        # Merge node config with context
        task_context = {**context, **node.config}
        
        # Execute handler
        return await handler.execute(task_context)
    
    def _topological_sort(self, graph: WorkflowGraph) -> List[str]:
        """Perform topological sort on graph"""
        visited = set()
        stack = []
        
        def visit(node_id):
            if node_id in visited:
                return
            
            visited.add(node_id)
            for dependent in graph.edges[node_id]:
                visit(dependent)
            stack.append(node_id)
        
        for node_id in graph.nodes:
            visit(node_id)
        
        return stack[::-1]
    
    def _calculate_optimal_concurrency(self, tasks: List[TaskNode]) -> int:
        """Calculate optimal concurrency level based on task characteristics"""
        # Analyze task types and historical performance
        io_bound_count = sum(
            1 for task in tasks
            if task.handler_type in ["api_call", "shell_command", "wait"]
        )
        cpu_bound_count = len(tasks) - io_bound_count
        
        # Calculate optimal concurrency
        if io_bound_count > cpu_bound_count:
            # More I/O bound - higher concurrency
            return min(self.max_workers, io_bound_count)
        else:
            # More CPU bound - limit to CPU cores
            import multiprocessing
            return min(multiprocessing.cpu_count(), len(tasks))
    
    def _analyze_execution_performance(self, tasks: List[TaskNode]):
        """Analyze task execution performance"""
        for task in tasks:
            if task.duration > 0:
                metrics = self.metrics[task.handler_type]
                metrics["executions"] += 1
                metrics["total_duration"] += task.duration
                metrics["avg_duration"] = metrics["total_duration"] / metrics["executions"]
                
                if task.status == "failed":
                    metrics["failures"] += 1
                
                metrics["success_rate"] = (
                    (metrics["executions"] - metrics["failures"]) / metrics["executions"]
                )
    
    def _adjust_execution_strategy(self, graph: WorkflowGraph, completed: Set[str]):
        """Dynamically adjust execution strategy based on performance"""
        # Calculate remaining work
        remaining = len(graph.nodes) - len(completed)
        
        # Analyze performance trends
        avg_duration = sum(
            node.duration for node in graph.nodes.values()
            if node.duration > 0
        ) / max(1, len(completed))
        
        # Adjust worker count if needed
        if avg_duration > 5.0 and self.max_workers < 20:
            self.max_workers += 2
            self.semaphore = asyncio.Semaphore(self.max_workers)
            self.logger.info(f"Increased max workers to {self.max_workers}")
        elif avg_duration < 1.0 and self.max_workers > 5:
            self.max_workers -= 1
            self.semaphore = asyncio.Semaphore(self.max_workers)
            self.logger.info(f"Decreased max workers to {self.max_workers}")
    
    def _update_metrics(self, workflow_id: str, duration: float, success: bool):
        """Update workflow execution metrics"""
        metrics = self.metrics[workflow_id]
        metrics["executions"] += 1
        metrics["total_duration"] += duration
        metrics["avg_duration"] = metrics["total_duration"] / metrics["executions"]
        
        if not success:
            metrics["failures"] += 1
        
        metrics["success_rate"] = (
            (metrics["executions"] - metrics["failures"]) / metrics["executions"]
        )
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Generate performance report"""
        return {
            "total_workflows": sum(m["executions"] for m in self.metrics.values()),
            "avg_duration": sum(m["avg_duration"] for m in self.metrics.values()) / len(self.metrics),
            "success_rate": sum(m["success_rate"] for m in self.metrics.values()) / len(self.metrics),
            "task_metrics": dict(self.metrics),
            "optimization_suggestions": self._generate_optimization_suggestions()
        }
    
    def _generate_optimization_suggestions(self) -> List[str]:
        """Generate optimization suggestions based on metrics"""
        suggestions = []
        
        # Analyze task performance
        for task_type, metrics in self.metrics.items():
            if metrics["avg_duration"] > 10.0:
                suggestions.append(f"Consider optimizing {task_type} - avg duration {metrics['avg_duration']:.2f}s")
            
            if metrics["success_rate"] < 0.9:
                suggestions.append(f"Investigate failures in {task_type} - success rate {metrics['success_rate']:.1%}")
        
        # Resource utilization
        if self.max_workers < 5:
            suggestions.append("Consider increasing max workers for better parallelism")
        elif self.max_workers > 15:
            suggestions.append("Consider reducing max workers to conserve resources")
        
        return suggestions