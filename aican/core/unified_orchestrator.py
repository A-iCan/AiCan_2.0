#!/usr/bin/env python3
"""
Efficient Unified Orchestration System
Consolidates multiple orchestrators into a single, optimized system
"""

import asyncio
import logging
import time
from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from contextlib import asynccontextmanager
import json
import uuid

from .efficient_base_agent import EfficientBaseAgent, TaskResult, AgentConfig
from .agent_registry import global_agent_registry

class TaskPriority(Enum):
    """Task priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4

class TaskStatus(Enum):
    """Task execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class OrchestrationTask:
    """Unified task structure for orchestration"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_type: str = ""
    operation: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    result: Optional[TaskResult] = None
    dependencies: List[str] = field(default_factory=list)
    timeout_seconds: int = 300
    retry_count: int = 0
    max_retries: int = 3
    metadata: Dict[str, Any] = field(default_factory=dict)

class TaskQueue:
    """Efficient priority-based task queue with dependency resolution"""
    
    def __init__(self):
        self._tasks: Dict[str, OrchestrationTask] = {}
        self._queue = asyncio.PriorityQueue()
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._completed_tasks: Dict[str, OrchestrationTask] = {}
        self._failed_tasks: Dict[str, OrchestrationTask] = {}
        self._lock = asyncio.Lock()
    
    async def add_task(self, task: OrchestrationTask) -> str:
        """Add task to queue"""
        async with self._lock:
            self._tasks[task.id] = task
            
            # Check if dependencies are satisfied
            if await self._dependencies_satisfied(task):
                priority = task.priority.value
                await self._queue.put((priority, task.created_at, task.id))
            
            return task.id
    
    async def get_next_task(self) -> Optional[OrchestrationTask]:
        """Get next available task"""
        try:
            priority, created_at, task_id = await asyncio.wait_for(
                self._queue.get(), timeout=1.0
            )
            
            async with self._lock:
                if task_id in self._tasks:
                    task = self._tasks[task_id]
                    task.status = TaskStatus.RUNNING
                    task.started_at = time.time()
                    return task
                    
        except asyncio.TimeoutError:
            pass
        
        return None
    
    async def complete_task(self, task_id: str, result: TaskResult):
        """Mark task as completed and trigger dependent tasks"""
        async with self._lock:
            if task_id in self._tasks:
                task = self._tasks[task_id]
                task.status = TaskStatus.COMPLETED if result.success else TaskStatus.FAILED
                task.completed_at = time.time()
                task.result = result
                
                if result.success:
                    self._completed_tasks[task_id] = task
                else:
                    self._failed_tasks[task_id] = task
                
                # Remove from running tasks
                if task_id in self._running_tasks:
                    del self._running_tasks[task_id]
                
                # Check for dependent tasks that can now run
                await self._check_dependent_tasks(task_id)
    
    async def _dependencies_satisfied(self, task: OrchestrationTask) -> bool:
        """Check if all task dependencies are satisfied"""
        for dep_id in task.dependencies:
            if dep_id not in self._completed_tasks:
                return False
        return True
    
    async def _check_dependent_tasks(self, completed_task_id: str):
        """Check and queue tasks that depend on the completed task"""
        for task in self._tasks.values():
            if (task.status == TaskStatus.PENDING and 
                completed_task_id in task.dependencies and
                await self._dependencies_satisfied(task)):
                
                priority = task.priority.value
                await self._queue.put((priority, task.created_at, task.id))
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status"""
        return {
            'pending_tasks': len([t for t in self._tasks.values() if t.status == TaskStatus.PENDING]),
            'running_tasks': len(self._running_tasks),
            'completed_tasks': len(self._completed_tasks),
            'failed_tasks': len(self._failed_tasks),
            'total_tasks': len(self._tasks)
        }

class UnifiedOrchestrator:
    """
    Unified orchestration system that consolidates all orchestration functionality
    Replaces multiple competing orchestrators with a single, efficient system
    """
    
    def __init__(self, max_concurrent_tasks: int = 10):
        self.max_concurrent_tasks = max_concurrent_tasks
        self.task_queue = TaskQueue()
        self.logger = logging.getLogger("aican.orchestrator")
        
        # Worker management
        self._workers: List[asyncio.Task] = []
        self._running = False
        self._semaphore = asyncio.Semaphore(max_concurrent_tasks)
        
        # Performance tracking
        self._metrics = {
            'tasks_processed': 0,
            'tasks_failed': 0,
            'avg_execution_time': 0.0,
            'total_execution_time': 0.0
        }
        
        # Workflow registry
        self._workflows: Dict[str, Callable] = {}
        
        # Health monitoring
        self._health_check_interval = 60  # seconds
        self._last_health_check = time.time()
    
    async def start(self):
        """Start the orchestrator"""
        if self._running:
            return
        
        self._running = True
        self.logger.info("Starting unified orchestrator")
        
        # Start worker tasks
        for i in range(self.max_concurrent_tasks):
            worker = asyncio.create_task(self._worker_loop(f"worker_{i}"))
            self._workers.append(worker)
        
        # Start health monitoring
        health_monitor = asyncio.create_task(self._health_monitor_loop())
        self._workers.append(health_monitor)
    
    async def stop(self):
        """Stop the orchestrator"""
        if not self._running:
            return
        
        self._running = False
        self.logger.info("Stopping unified orchestrator")
        
        # Cancel all workers
        for worker in self._workers:
            worker.cancel()
        
        # Wait for workers to finish
        if self._workers:
            await asyncio.gather(*self._workers, return_exceptions=True)
        
        self._workers.clear()
    
    async def _worker_loop(self, worker_name: str):
        """Main worker loop for processing tasks"""
        self.logger.info(f"Starting worker: {worker_name}")
        
        while self._running:
            try:
                # Get next task
                task = await self.task_queue.get_next_task()
                if not task:
                    continue
                
                async with self._semaphore:
                    # Execute task
                    result = await self._execute_task(task)
                    
                    # Update metrics
                    self._update_metrics(task, result)
                    
                    # Complete task in queue
                    await self.task_queue.complete_task(task.id, result)
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Worker {worker_name} error: {str(e)}")
                await asyncio.sleep(1)  # Brief pause before continuing
    
    async def _execute_task(self, task: OrchestrationTask) -> TaskResult:
        """Execute a single task"""
        start_time = time.time()
        
        try:
            # Get or create agent
            agent = global_agent_registry.get_agent(task.agent_type)
            if not agent:
                agent = global_agent_registry.create_agent(task.agent_type)
            
            # Prepare request
            request = {
                'operation': task.operation,
                'data': task.data,
                'metadata': task.metadata
            }
            
            # Execute with timeout
            result = await asyncio.wait_for(
                agent.process_request(request),
                timeout=task.timeout_seconds
            )
            
            execution_time = time.time() - start_time
            result.execution_time = execution_time
            
            return result
            
        except asyncio.TimeoutError:
            return TaskResult(
                success=False,
                error=f"Task timed out after {task.timeout_seconds} seconds",
                execution_time=time.time() - start_time
            )
        except Exception as e:
            return TaskResult(
                success=False,
                error=str(e),
                execution_time=time.time() - start_time
            )
    
    def _update_metrics(self, task: OrchestrationTask, result: TaskResult):
        """Update performance metrics"""
        self._metrics['tasks_processed'] += 1
        
        if not result.success:
            self._metrics['tasks_failed'] += 1
        
        # Update execution time metrics
        execution_time = result.execution_time
        self._metrics['total_execution_time'] += execution_time
        self._metrics['avg_execution_time'] = (
            self._metrics['total_execution_time'] / self._metrics['tasks_processed']
        )
    
    async def _health_monitor_loop(self):
        """Monitor system health and performance"""
        while self._running:
            try:
                current_time = time.time()
                if current_time - self._last_health_check >= self._health_check_interval:
                    await self._perform_health_check()
                    self._last_health_check = current_time
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Health monitor error: {str(e)}")
    
    async def _perform_health_check(self):
        """Perform system health check"""
        try:
            # Check agent registry health
            registry_health = global_agent_registry.get_system_health()
            
            # Check queue status
            queue_status = self.task_queue.get_queue_status()
            
            # Log health status
            self.logger.info(f"Health Check - Agents: {registry_health['healthy_agents']}/{registry_health['total_agents']}, "
                           f"Queue: {queue_status['pending_tasks']} pending, {queue_status['running_tasks']} running")
            
            # Check for potential issues
            if queue_status['pending_tasks'] > 100:
                self.logger.warning("High number of pending tasks detected")
            
            if registry_health['health_percentage'] < 80:
                self.logger.warning("System health below 80%")
                
        except Exception as e:
            self.logger.error(f"Health check failed: {str(e)}")
    
    # Public API methods
    async def submit_task(self, agent_type: str, operation: str, data: Dict[str, Any], 
                         priority: TaskPriority = TaskPriority.NORMAL,
                         dependencies: List[str] = None) -> str:
        """Submit a task for execution"""
        task = OrchestrationTask(
            agent_type=agent_type,
            operation=operation,
            data=data,
            priority=priority,
            dependencies=dependencies or []
        )
        
        task_id = await self.task_queue.add_task(task)
        self.logger.info(f"Submitted task {task_id}: {agent_type}.{operation}")
        return task_id
    
    async def submit_workflow(self, workflow_name: str, workflow_data: Dict[str, Any]) -> List[str]:
        """Submit a complete workflow"""
        if workflow_name not in self._workflows:
            raise ValueError(f"Unknown workflow: {workflow_name}")
        
        workflow_func = self._workflows[workflow_name]
        tasks = await workflow_func(workflow_data)
        
        task_ids = []
        for task in tasks:
            task_id = await self.task_queue.add_task(task)
            task_ids.append(task_id)
        
        self.logger.info(f"Submitted workflow {workflow_name} with {len(task_ids)} tasks")
        return task_ids
    
    def register_workflow(self, name: str, workflow_func: Callable):
        """Register a workflow function"""
        self._workflows[name] = workflow_func
        self.logger.info(f"Registered workflow: {name}")
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific task"""
        if task_id in self.task_queue._tasks:
            task = self.task_queue._tasks[task_id]
            return {
                'id': task.id,
                'status': task.status.value,
                'agent_type': task.agent_type,
                'operation': task.operation,
                'created_at': task.created_at,
                'started_at': task.started_at,
                'completed_at': task.completed_at,
                'execution_time': task.result.execution_time if task.result else None,
                'success': task.result.success if task.result else None
            }
        return None
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        queue_status = self.task_queue.get_queue_status()
        registry_health = global_agent_registry.get_system_health()
        
        return {
            'orchestrator_running': self._running,
            'worker_count': len(self._workers),
            'max_concurrent_tasks': self.max_concurrent_tasks,
            'queue_status': queue_status,
            'agent_health': registry_health,
            'performance_metrics': self._metrics,
            'registered_workflows': list(self._workflows.keys())
        }

# Global orchestrator instance
global_orchestrator = UnifiedOrchestrator()

# Convenience functions
async def start_orchestrator():
    """Start the global orchestrator"""
    await global_orchestrator.start()

async def stop_orchestrator():
    """Stop the global orchestrator"""
    await global_orchestrator.stop()

async def submit_task(agent_type: str, operation: str, data: Dict[str, Any], 
                     priority: TaskPriority = TaskPriority.NORMAL) -> str:
    """Submit task to global orchestrator"""
    return await global_orchestrator.submit_task(agent_type, operation, data, priority)

def get_system_status() -> Dict[str, Any]:
    """Get system status from global orchestrator"""
    return global_orchestrator.get_system_status()

# Pre-defined common workflows
async def research_workflow(data: Dict[str, Any]) -> List[OrchestrationTask]:
    """Standard research workflow"""
    tasks = [
        OrchestrationTask(
            agent_type="research",
            operation="search",
            data={"query": data.get("query", "")},
            priority=TaskPriority.HIGH
        ),
        OrchestrationTask(
            agent_type="data",
            operation="analyze",
            data={"research_results": "pending"},
            priority=TaskPriority.NORMAL,
            dependencies=[]  # Will be set after first task is created
        )
    ]
    
    # Set dependency relationship
    tasks[1].dependencies = [tasks[0].id]
    
    return tasks

async def deployment_workflow(data: Dict[str, Any]) -> List[OrchestrationTask]:
    """Standard deployment workflow"""
    tasks = [
        OrchestrationTask(
            agent_type="code",
            operation="test",
            data=data,
            priority=TaskPriority.CRITICAL
        ),
        OrchestrationTask(
            agent_type="security",
            operation="scan",
            data=data,
            priority=TaskPriority.CRITICAL,
            dependencies=[]
        ),
        OrchestrationTask(
            agent_type="deployment",
            operation="deploy",
            data=data,
            priority=TaskPriority.HIGH,
            dependencies=[]
        )
    ]
    
    # Set dependencies
    tasks[1].dependencies = [tasks[0].id]
    tasks[2].dependencies = [tasks[0].id, tasks[1].id]
    
    return tasks

# Register common workflows
global_orchestrator.register_workflow("research", research_workflow)
global_orchestrator.register_workflow("deployment", deployment_workflow)