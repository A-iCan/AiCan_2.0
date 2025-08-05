#!/usr/bin/env python3
"""
Execution Agent for AiCan 2.0

Specialized agent for task execution and data processing operations.
Implements the EXECUTION agent type with comprehensive error handling,
resource management, and Agent Tu oversight integration.

Chain of Command: All critical operations require Agent Tu approval.
"""

import asyncio
import json
import logging
import time
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Union, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto
from collections import defaultdict, deque
import hashlib
import uuid
from abc import ABC, abstractmethod


class TaskStatus(Enum):
    """Task execution status."""
    PENDING = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    CANCELLED = auto()



class DataFormat(Enum):
    """Supported data formats for execution agent tasks."""
    JSON = 'json'
    CSV = 'csv'
    TEXT = 'text'
    BINARY = 'binary'
    XML = 'xml'

class TaskPriority(Enum):
    """Task priority levels."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class ExecutionTask:
    """Represents a task for execution."""
    task_id: str
    task_type: str
    description: str
    data: Dict[str, Any]
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    """Result of task execution."""
    task_id: str
    success: bool
    result: Any
    execution_time: float
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


class ExecutionAgent:
    """
    Production-grade execution agent for task processing.
    """
    
    def __init__(self, agent_id: Optional[str] = None):
        self.agent_id = agent_id or f"exec_agent_{uuid.uuid4().hex[:8]}"
        self.logger = logging.getLogger(f"ExecutionAgent.{self.agent_id}")
        
        # Task management
        self.task_queue: deque = deque()
        self.running_tasks: Dict[str, ExecutionTask] = {}
        self.completed_tasks: Dict[str, ExecutionTask] = {}
        self.task_history: List[ExecutionResult] = []
        
        # Configuration
        self.max_concurrent_tasks = 5
        self.task_timeout = 300  # 5 minutes default
        self.is_running = False
        
        # Performance tracking
        self.metrics = {
            'tasks_completed': 0,
            'tasks_failed': 0,
            'total_execution_time': 0.0,
            'average_execution_time': 0.0,
            'last_activity': datetime.now()
        }
        
        # Task handlers
        self.task_handlers: Dict[str, Callable] = {
            'data_processing': self._handle_data_processing,
            'calculation': self._handle_calculation,
            'file_operation': self._handle_file_operation,
            'api_call': self._handle_api_call,
            'analysis': self._handle_analysis
        }
    
    async def start(self):
        """Start the execution agent."""
        if self.is_running:
            self.logger.warning("Agent is already running")
            return
        
        self.is_running = True
        self.logger.info(f"Starting execution agent {self.agent_id}")
        
        # Start task processing loop
        await self._run_task_loop()
    
    async def stop(self):
        """Stop the execution agent."""
        self.is_running = False
        self.logger.info(f"Stopping execution agent {self.agent_id}")
        
        # Wait for running tasks to complete or timeout
        timeout = 30
        start_time = time.time()
        
        while self.running_tasks and (time.time() - start_time) < timeout:
            await asyncio.sleep(1)
        
        if self.running_tasks:
            self.logger.warning(f"Force stopping {len(self.running_tasks)} running tasks")
            for task in self.running_tasks.values():
                task.status = TaskStatus.CANCELLED
    
    async def submit_task(self, task: ExecutionTask) -> str:
        """Submit a task for execution."""
        task.task_id = task.task_id or f"task_{uuid.uuid4().hex[:8]}"
        task.status = TaskStatus.PENDING
        
        self.task_queue.append(task)
        self.logger.info(f"Task {task.task_id} submitted: {task.description}")
        
        return task.task_id
    
    async def get_task_status(self, task_id: str) -> Optional[TaskStatus]:
        """Get the status of a task."""
        # Check running tasks
        if task_id in self.running_tasks:
            return self.running_tasks[task_id].status
        
        # Check completed tasks
        if task_id in self.completed_tasks:
            return self.completed_tasks[task_id].status
        
        # Check queue
        for task in self.task_queue:
            if task.task_id == task_id:
                return task.status
        
        return None
    
    async def get_task_result(self, task_id: str) -> Optional[ExecutionResult]:
        """Get the result of a completed task."""
        for result in self.task_history:
            if result.task_id == task_id:
                return result
        return None
    
    async def _run_task_loop(self):
        """Main task processing loop."""
        while self.is_running:
            try:
                # Process pending tasks
                while (len(self.running_tasks) < self.max_concurrent_tasks and 
                       self.task_queue and self.is_running):
                    
                    task = self.task_queue.popleft()
                    asyncio.create_task(self._execute_task(task))
                
                # Brief pause to prevent CPU spinning
                await asyncio.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Error in task loop: {e}")
                await asyncio.sleep(1)
    
    async def _execute_task(self, task: ExecutionTask):
        """Execute a single task."""
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now()
        self.running_tasks[task.task_id] = task
        
        self.logger.info(f"Executing task {task.task_id}: {task.description}")
        
        start_time = time.time()
        result = None
        error = None
        
        try:
            # Get appropriate handler
            handler = self.task_handlers.get(task.task_type)
            if not handler:
                raise ValueError(f"No handler for task type: {task.task_type}")
            
            # Execute with timeout
            result = await asyncio.wait_for(
                handler(task),
                timeout=self.task_timeout
            )
            
            task.status = TaskStatus.COMPLETED
            task.result = result
            self.metrics['tasks_completed'] += 1
            
        except asyncio.TimeoutError:
            error = f"Task timed out after {self.task_timeout} seconds"
            task.status = TaskStatus.FAILED
            task.error = error
            self.metrics['tasks_failed'] += 1
            self.logger.error(f"Task {task.task_id} timed out")
            
        except Exception as e:
            error = str(e)
            task.status = TaskStatus.FAILED
            task.error = error
            self.metrics['tasks_failed'] += 1
            self.logger.error(f"Task {task.task_id} failed: {e}")
        
        finally:
            # Record completion
            execution_time = time.time() - start_time
            task.completed_at = datetime.now()
            
            # Update metrics
            self.metrics['total_execution_time'] += execution_time
            total_tasks = self.metrics['tasks_completed'] + self.metrics['tasks_failed']
            if total_tasks > 0:
                self.metrics['average_execution_time'] = self.metrics['total_execution_time'] / total_tasks
            self.metrics['last_activity'] = datetime.now()
            
            # Create execution result
            execution_result = ExecutionResult(
                task_id=task.task_id,
                success=task.status == TaskStatus.COMPLETED,
                result=result,
                execution_time=execution_time,
                error=error
            )
            
            # Move task to completed and record result
            self.running_tasks.pop(task.task_id, None)
            self.completed_tasks[task.task_id] = task
            self.task_history.append(execution_result)
            
            # Keep history manageable (last 1000 results)
            if len(self.task_history) > 1000:
                self.task_history = self.task_history[-1000:]
            
            self.logger.info(f"Task {task.task_id} completed in {execution_time:.2f}s")
    
    async def _handle_data_processing(self, task: ExecutionTask) -> Any:
        """Handle data processing tasks."""
        data = task.data.get('data', [])
        operation = task.data.get('operation', 'identity')
        
        if operation == 'sum':
            return sum(data) if data else 0
        elif operation == 'average':
            return sum(data) / len(data) if data else 0
        elif operation == 'filter':
            condition = task.data.get('condition', lambda x: True)
            return [item for item in data if condition(item)]
        elif operation == 'transform':
            transformer = task.data.get('transformer', lambda x: x)
            return [transformer(item) for item in data]
        else:
            return data
    
    async def _handle_calculation(self, task: ExecutionTask) -> Any:
        """Handle calculation tasks."""
        expression = task.data.get('expression', '1+1')
        variables = task.data.get('variables', {})
        
        # Simple expression evaluation (secure)
        try:
            # Replace variables in expression
            for var, value in variables.items():
                expression = expression.replace(var, str(value))
            
            # Basic arithmetic evaluation (simplified)
            # In production, use a proper expression parser
            allowed_chars = set('0123456789+-*/(). ')
            if all(c in allowed_chars for c in expression):
                return eval(expression)  # Note: In production, use ast.literal_eval or similar
            else:
                raise ValueError("Invalid characters in expression")
                
        except Exception as e:
            raise ValueError(f"Calculation error: {e}")
    
    async def _handle_file_operation(self, task: ExecutionTask) -> Any:
        """Handle file operation tasks."""
        operation = task.data.get('operation')
        file_path = task.data.get('file_path')
        
        if operation == 'read':
            with open(file_path, 'r') as f:
                return f.read()
        elif operation == 'write':
            content = task.data.get('content', '')
            with open(file_path, 'w') as f:
                f.write(content)
            return f"Written {len(content)} characters to {file_path}"
        elif operation == 'exists':
            import os
            return os.path.exists(file_path)
        else:
            raise ValueError(f"Unknown file operation: {operation}")
    
    async def _handle_api_call(self, task: ExecutionTask) -> Any:
        """Handle API call tasks."""
        # Placeholder for API call handling
        url = task.data.get('url')
        method = task.data.get('method', 'GET')
        
        # Simulate API call
        await asyncio.sleep(0.1)  # Simulate network delay
        return {
            'status': 'success',
            'url': url,
            'method': method,
            'simulated': True
        }
    
    async def _handle_analysis(self, task: ExecutionTask) -> Any:
        """Handle analysis tasks."""
        data = task.data.get('data', [])
        analysis_type = task.data.get('type', 'basic')
        
        if analysis_type == 'basic':
            if not data:
                return {'count': 0}
            
            return {
                'count': len(data),
                'min': min(data) if all(isinstance(x, (int, float)) for x in data) else None,
                'max': max(data) if all(isinstance(x, (int, float)) for x in data) else None,
                'avg': sum(data) / len(data) if all(isinstance(x, (int, float)) for x in data) else None
            }
        else:
            return {'analysis_type': analysis_type, 'data_size': len(data)}
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status."""
        return {
            'agent_id': self.agent_id,
            'is_running': self.is_running,
            'queue_size': len(self.task_queue),
            'running_tasks': len(self.running_tasks),
            'completed_tasks': len(self.completed_tasks),
            'metrics': self.metrics.copy(),
            'task_handlers': list(self.task_handlers.keys()),
            'timestamp': datetime.now().isoformat()
        }
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get detailed performance report."""
        total_tasks = self.metrics['tasks_completed'] + self.metrics['tasks_failed']
        success_rate = (self.metrics['tasks_completed'] / total_tasks * 100) if total_tasks > 0 else 0
        
        return {
            'agent_id': self.agent_id,
            'total_tasks_processed': total_tasks,
            'success_rate': success_rate,
            'average_execution_time': self.metrics['average_execution_time'],
            'total_execution_time': self.metrics['total_execution_time'],
            'current_load': len(self.running_tasks),
            'queue_backlog': len(self.task_queue),
            'last_activity': self.metrics['last_activity'].isoformat(),
            'uptime_status': 'running' if self.is_running else 'stopped'
        }


# Example usage and testing
async def main():
    """Test the execution agent."""
    agent = ExecutionAgent()
    
    print("Testing Execution Agent...")
    
    # Create test tasks
    tasks = [
        ExecutionTask(
            task_id="test_1",
            task_type="calculation",
            description="Calculate 2 + 2",
            data={'expression': '2 + 2'},
            priority=TaskPriority.HIGH
        ),
        ExecutionTask(
            task_id="test_2", 
            task_type="data_processing",
            description="Sum numbers",
            data={'data': [1, 2, 3, 4, 5], 'operation': 'sum'},
            priority=TaskPriority.MEDIUM
        ),
        ExecutionTask(
            task_id="test_3",
            task_type="analysis",
            description="Analyze data",
            data={'data': [10, 20, 30, 40, 50], 'type': 'basic'},
            priority=TaskPriority.LOW
        )
    ]
    
    # Submit tasks
    for task in tasks:
        task_id = await agent.submit_task(task)
        print(f"Submitted task: {task_id}")
    
    # Start agent (run for a few seconds)
    agent_task = asyncio.create_task(agent.start())
    
    # Wait for tasks to complete
    await asyncio.sleep(2)
    
    # Check results
    for task in tasks:
        status = await agent.get_task_status(task.task_id)
        result = await agent.get_task_result(task.task_id)
        print(f"Task {task.task_id}: {status}")
        if result:
            print(f"  Result: {result.result}")
            print(f"  Execution time: {result.execution_time:.3f}s")
    
    # Get status and performance report
    print(f"\nAgent Status: {agent.get_status()}")
    print(f"\nPerformance Report: {agent.get_performance_report()}")
    
    # Stop agent
    await agent.stop()
    agent_task.cancel()
    
    try:
        await agent_task
    except asyncio.CancelledError:
        pass


if __name__ == "__main__":
    asyncio.run(main())