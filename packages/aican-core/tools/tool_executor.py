#!/usr/bin/env python3
"""
AiCan 2.0 Tool Execution Framework

Manages the execution of tools within workflows, handling parallelization,
error recovery, result validation, and integration with the workflow pipeline.

Chain of Command: All executions maintain Tu Agent oversight for sensitive operations.
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Set, Callable, Tuple
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
import traceback

from aican.tools.tool_registry import ToolRegistry, BaseTool, ToolStatus
from aican.tools.tool_mapping import ToolAssignment, ToolAgentMapper
from aican.communication.protocol_layer import (
    ProtocolBasedCommunicationLayer, ProtocolType, MessageType, MessagePriority
)
from aican.memory.hybrid_memory_system import (
    HybridMemorySystem, MemoryType, MemoryScope, MemoryPriority
)

# Configure logging
logger = logging.getLogger(__name__)


class ExecutionStatus(Enum):
    """Status of tool execution"""
    PENDING = auto()
    QUEUED = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    CANCELLED = auto()
    TIMEOUT = auto()
    RETRY = auto()


class ExecutionPriority(Enum):
    """Priority levels for tool execution"""
    CRITICAL = 5
    HIGH = 4
    NORMAL = 3
    LOW = 2
    BACKGROUND = 1


class RetryStrategy(Enum):
    """Retry strategies for failed executions"""
    EXPONENTIAL_BACKOFF = auto()
    LINEAR_BACKOFF = auto()
    IMMEDIATE = auto()
    NO_RETRY = auto()


@dataclass
class ExecutionContext:
    """Context for tool execution"""
    workflow_id: str
    phase: str
    agent_id: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    tu_agent_approved: bool = False
    timeout_override: Optional[int] = None
    priority_override: Optional[ExecutionPriority] = None


@dataclass
class ExecutionRequest:
    """Request for tool execution"""
    request_id: str = field(default_factory=lambda: str(uuid4()))
    assignment: ToolAssignment = field(default_factory=ToolAssignment)
    parameters: Dict[str, Any] = field(default_factory=dict)
    context: ExecutionContext = field(default_factory=ExecutionContext)
    priority: ExecutionPriority = ExecutionPriority.NORMAL
    retry_strategy: RetryStrategy = RetryStrategy.EXPONENTIAL_BACKOFF
    max_retries: int = 3
    timeout_seconds: Optional[int] = None
    dependencies: List[str] = field(default_factory=list)  # Other request IDs
    created_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    """Result of tool execution"""
    request_id: str
    status: ExecutionStatus
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    execution_time_ms: float = 0.0
    retry_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionMetrics:
    """Metrics for execution monitoring"""
    total_executions: int = 0
    successful_executions: int = 0
    failed_executions: int = 0
    timeout_executions: int = 0
    cancelled_executions: int = 0
    average_execution_time_ms: float = 0.0
    current_queue_size: int = 0
    active_executions: int = 0
    retry_rate: float = 0.0
    success_rate: float = 0.0


class ExecutionValidator(ABC):
    """Base class for execution validators"""
    
    @abstractmethod
    async def validate_pre_execution(self, 
                                   request: ExecutionRequest,
                                   tool: BaseTool) -> Tuple[bool, Optional[str]]:
        """Validate before execution"""
        pass
    
    @abstractmethod
    async def validate_post_execution(self,
                                    request: ExecutionRequest,
                                    result: ExecutionResult) -> Tuple[bool, Optional[str]]:
        """Validate after execution"""
        pass


class DefaultExecutionValidator(ExecutionValidator):
    """Default implementation of execution validator"""
    
    async def validate_pre_execution(self,
                                   request: ExecutionRequest,
                                   tool: BaseTool) -> Tuple[bool, Optional[str]]:
        """Default pre-execution validation"""
        # Check tool status
        if tool.get_status() != ToolStatus.AVAILABLE:
            return False, f"Tool not available: {tool.get_status()}"
        
        # Validate input parameters
        if not tool.validate_input(**request.parameters):
            return False, "Invalid input parameters"
        
        # Check Tu Agent approval if required
        if tool.metadata.tu_agent_approval_required and not request.context.tu_agent_approved:
            return False, "Tu Agent approval required"
        
        return True, None
    
    async def validate_post_execution(self,
                                    request: ExecutionRequest,
                                    result: ExecutionResult) -> Tuple[bool, Optional[str]]:
        """Default post-execution validation"""
        if result.status == ExecutionStatus.COMPLETED and result.result is None:
            return False, "Execution completed but no result returned"
        
        return True, None


class ToolExecutor:
    """Manages tool execution with queuing, parallelization, and error handling"""
    
    def __init__(self,
                 tool_registry: ToolRegistry,
                 communication_layer: Optional[ProtocolBasedCommunicationLayer] = None,
                 memory_system: Optional[HybridMemorySystem] = None,
                 max_concurrent_executions: int = 10,
                 max_queue_size: int = 1000):
        self.logger = logging.getLogger(__name__)
        self.tool_registry = tool_registry
        self.communication_layer = communication_layer
        self.memory_system = memory_system
        self.max_concurrent_executions = max_concurrent_executions
        self.max_queue_size = max_queue_size
        
        # Execution management
        self._execution_queue: asyncio.Queue = asyncio.Queue(maxsize=max_queue_size)
        self._active_executions: Dict[str, ExecutionRequest] = {}
        self._execution_results: Dict[str, ExecutionResult] = {}
        self._execution_futures: Dict[str, asyncio.Future] = {}
        
        # Validators
        self._validators: List[ExecutionValidator] = [DefaultExecutionValidator()]
        
        # Metrics
        self._metrics = ExecutionMetrics()
        
        # Thread pool for CPU-bound operations
        self._thread_pool = ThreadPoolExecutor(max_workers=max_concurrent_executions // 2)
        
        # Background tasks
        self._workers: List[asyncio.Task] = []
        self._monitor_task: Optional[asyncio.Task] = None
        self._running = False
    
    async def start(self) -> None:
        """Start the executor"""
        if self._running:
            return
        
        self._running = True
        
        # Start worker tasks
        for i in range(min(self.max_concurrent_executions, 5)):
            worker = asyncio.create_task(self._execution_worker(i))
            self._workers.append(worker)
        
        # Start monitoring task
        self._monitor_task = asyncio.create_task(self._monitor_executions())
        
        self.logger.info(f"Tool executor started with {len(self._workers)} workers")
    
    async def stop(self) -> None:
        """Stop the executor"""
        if not self._running:
            return
        
        self._running = False
        
        # Cancel workers
        for worker in self._workers:
            worker.cancel()
        
        # Cancel monitor
        if self._monitor_task:
            self._monitor_task.cancel()
        
        # Wait for tasks to complete
        await asyncio.gather(*self._workers, self._monitor_task, return_exceptions=True)
        
        # Shutdown thread pool
        self._thread_pool.shutdown(wait=True)
        
        self.logger.info("Tool executor stopped")
    
    async def submit_execution(self, request: ExecutionRequest) -> str:
        """Submit a tool execution request"""
        if not self._running:
            raise RuntimeError("Executor not running")
        
        # Create future for result
        future = asyncio.Future()
        self._execution_futures[request.request_id] = future
        
        # Add to queue
        try:
            await self._execution_queue.put(request)
            self._metrics.current_queue_size = self._execution_queue.qsize()
            
            self.logger.info(f"Execution request submitted: {request.request_id}")
            
            # Store request in memory if available
            if self.memory_system:
                await self.memory_system.store_memory(
                    agent_id=request.context.agent_id,
                    content={
                        "type": "execution_request",
                        "request_id": request.request_id,
                        "tool_id": request.assignment.tool_id,
                        "parameters": request.parameters,
                        "context": request.context.__dict__
                    },
                    memory_type=MemoryType.WORKING,
                    scope=MemoryScope.PRIVATE,
                    priority=MemoryPriority.NORMAL,
                    tags=["execution", "request"]
                )
            
            return request.request_id
            
        except asyncio.QueueFull:
            raise RuntimeError("Execution queue is full")
    
    async def get_execution_result(self, 
                                 request_id: str,
                                 timeout: Optional[float] = None) -> ExecutionResult:
        """Get execution result, waiting if necessary"""
        # Check if already completed
        if request_id in self._execution_results:
            return self._execution_results[request_id]
        
        # Wait for future
        future = self._execution_futures.get(request_id)
        if not future:
            raise ValueError(f"Unknown request ID: {request_id}")
        
        try:
            result = await asyncio.wait_for(future, timeout=timeout)
            return result
        except asyncio.TimeoutError:
            raise TimeoutError(f"Execution timeout for request: {request_id}")
    
    async def cancel_execution(self, request_id: str) -> bool:
        """Cancel an execution request"""
        # Check if in queue
        queue_items = []
        cancelled = False
        
        while not self._execution_queue.empty():
            try:
                item = self._execution_queue.get_nowait()
                if item.request_id == request_id:
                    cancelled = True
                    # Create cancelled result
                    result = ExecutionResult(
                        request_id=request_id,
                        status=ExecutionStatus.CANCELLED,
                        metadata={"cancelled_at": datetime.now().isoformat()}
                    )
                    self._complete_execution(request_id, result)
                else:
                    queue_items.append(item)
            except asyncio.QueueEmpty:
                break
        
        # Re-add non-cancelled items
        for item in queue_items:
            await self._execution_queue.put(item)
        
        # Check if currently executing
        if request_id in self._active_executions:
            # Mark for cancellation (actual cancellation happens in worker)
            self._active_executions[request_id].metadata["cancel_requested"] = True
            cancelled = True
        
        if cancelled:
            self._metrics.cancelled_executions += 1
            self.logger.info(f"Execution cancelled: {request_id}")
        
        return cancelled
    
    async def _execution_worker(self, worker_id: int) -> None:
        """Worker task for processing execution requests"""
        self.logger.info(f"Execution worker {worker_id} started")
        
        while self._running:
            try:
                # Get request from queue with timeout
                request = await asyncio.wait_for(
                    self._execution_queue.get(),
                    timeout=1.0
                )
                
                self._metrics.current_queue_size = self._execution_queue.qsize()
                
                # Check dependencies
                if not await self._check_dependencies(request):
                    # Re-queue if dependencies not met
                    await self._execution_queue.put(request)
                    await asyncio.sleep(0.5)
                    continue
                
                # Execute request
                await self._execute_request(request)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"Worker {worker_id} error: {e}")
                await asyncio.sleep(1.0)
    
    async def _execute_request(self, request: ExecutionRequest) -> None:
        """Execute a single request"""
        request_id = request.request_id
        self._active_executions[request_id] = request
        self._metrics.active_executions = len(self._active_executions)
        
        start_time = datetime.now()
        result = ExecutionResult(
            request_id=request_id,
            status=ExecutionStatus.RUNNING,
            start_time=start_time
        )
        
        try:
            # Get tool
            tool = await self.tool_registry.get_tool(request.assignment.tool_id)
            if not tool:
                raise ValueError(f"Tool not found: {request.assignment.tool_id}")
            
            # Pre-execution validation
            for validator in self._validators:
                valid, error = await validator.validate_pre_execution(request, tool)
                if not valid:
                    raise ValueError(f"Validation failed: {error}")
            
            # Send execution start notification
            if self.communication_layer:
                await self._send_execution_notification(
                    request, "execution_started", {"tool_id": request.assignment.tool_id}
                )
            
            # Determine timeout
            timeout = request.timeout_seconds or tool.metadata.timeout_seconds
            
            # Execute tool with timeout
            self.logger.info(f"Executing tool {request.assignment.tool_id} for request {request_id}")
            
            try:
                # Check for cancellation
                if request.metadata.get("cancel_requested"):
                    raise asyncio.CancelledError("Execution cancelled")
                
                # Execute
                exec_result = await asyncio.wait_for(
                    self.tool_registry.execute_tool(
                        tool_id=request.assignment.tool_id,
                        parameters=request.parameters,
                        agent_id=request.context.agent_id,
                        context=request.context.metadata
                    ),
                    timeout=timeout
                )
                
                # Update result
                result.status = ExecutionStatus.COMPLETED
                result.result = exec_result
                
            except asyncio.TimeoutError:
                result.status = ExecutionStatus.TIMEOUT
                result.error = f"Execution timeout after {timeout}s"
                self._metrics.timeout_executions += 1
                
            except asyncio.CancelledError:
                result.status = ExecutionStatus.CANCELLED
                result.error = "Execution cancelled"
                
            # Post-execution validation
            if result.status == ExecutionStatus.COMPLETED:
                for validator in self._validators:
                    valid, error = await validator.validate_post_execution(request, result)
                    if not valid:
                        result.status = ExecutionStatus.FAILED
                        result.error = f"Post-validation failed: {error}"
                        break
            
        except Exception as e:
            result.status = ExecutionStatus.FAILED
            result.error = str(e)
            result.error_details = {
                "type": type(e).__name__,
                "traceback": traceback.format_exc()
            }
            self.logger.error(f"Execution failed for {request_id}: {e}")
        
        finally:
            # Calculate execution time
            result.end_time = datetime.now()
            result.execution_time_ms = (result.end_time - start_time).total_seconds() * 1000
            
            # Handle retry if needed
            if (result.status == ExecutionStatus.FAILED and 
                request.retry_strategy != RetryStrategy.NO_RETRY and
                result.retry_count < request.max_retries):
                
                result.retry_count += 1
                await self._handle_retry(request, result)
            else:
                # Complete execution
                self._complete_execution(request_id, result)
                
                # Update metrics
                self._update_metrics(result)
                
                # Send completion notification
                if self.communication_layer:
                    await self._send_execution_notification(
                        request, "execution_completed", {
                            "status": result.status.name,
                            "execution_time_ms": result.execution_time_ms
                        }
                    )
                
                # Store result in memory
                if self.memory_system:
                    await self.memory_system.store_memory(
                        agent_id=request.context.agent_id,
                        content={
                            "type": "execution_result",
                            "request_id": request_id,
                            "result": result.__dict__
                        },
                        memory_type=MemoryType.EPISODIC,
                        scope=MemoryScope.SHARED,
                        priority=MemoryPriority.NORMAL,
                        tags=["execution", "result", result.status.name.lower()]
                    )
            
            # Remove from active executions
            self._active_executions.pop(request_id, None)
            self._metrics.active_executions = len(self._active_executions)
    
    async def _check_dependencies(self, request: ExecutionRequest) -> bool:
        """Check if dependencies are satisfied"""
        if not request.dependencies:
            return True
        
        for dep_id in request.dependencies:
            if dep_id not in self._execution_results:
                return False
            
            dep_result = self._execution_results[dep_id]
            if dep_result.status not in [ExecutionStatus.COMPLETED, ExecutionStatus.FAILED]:
                return False
        
        return True
    
    async def _handle_retry(self, request: ExecutionRequest, result: ExecutionResult) -> None:
        """Handle execution retry"""
        retry_delay = self._calculate_retry_delay(
            request.retry_strategy,
            result.retry_count
        )
        
        self.logger.info(
            f"Retrying execution {request.request_id} "
            f"(attempt {result.retry_count + 1}/{request.max_retries}) "
            f"after {retry_delay}s"
        )
        
        # Update request metadata
        request.metadata["retry_count"] = result.retry_count
        request.metadata["last_error"] = result.error
        
        # Schedule retry
        await asyncio.sleep(retry_delay)
        await self._execution_queue.put(request)
    
    def _calculate_retry_delay(self, strategy: RetryStrategy, retry_count: int) -> float:
        """Calculate retry delay based on strategy"""
        if strategy == RetryStrategy.IMMEDIATE:
            return 0.0
        elif strategy == RetryStrategy.LINEAR_BACKOFF:
            return min(retry_count * 2.0, 60.0)
        elif strategy == RetryStrategy.EXPONENTIAL_BACKOFF:
            return min(2 ** retry_count, 60.0)
        else:
            return 0.0
    
    def _complete_execution(self, request_id: str, result: ExecutionResult) -> None:
        """Complete an execution and notify waiters"""
        self._execution_results[request_id] = result
        
        # Complete future
        future = self._execution_futures.get(request_id)
        if future and not future.done():
            future.set_result(result)
    
    def _update_metrics(self, result: ExecutionResult) -> None:
        """Update execution metrics"""
        self._metrics.total_executions += 1
        
        if result.status == ExecutionStatus.COMPLETED:
            self._metrics.successful_executions += 1
        elif result.status == ExecutionStatus.FAILED:
            self._metrics.failed_executions += 1
        
        # Update average execution time
        if result.execution_time_ms > 0:
            current_avg = self._metrics.average_execution_time_ms
            new_avg = (
                (current_avg * (self._metrics.total_executions - 1) + result.execution_time_ms) /
                self._metrics.total_executions
            )
            self._metrics.average_execution_time_ms = new_avg
        
        # Update rates
        if self._metrics.total_executions > 0:
            self._metrics.success_rate = (
                self._metrics.successful_executions / self._metrics.total_executions
            )
            self._metrics.retry_rate = (
                sum(1 for r in self._execution_results.values() if r.retry_count > 0) /
                self._metrics.total_executions
            )
    
    async def _send_execution_notification(self,
                                         request: ExecutionRequest,
                                         event_type: str,
                                         data: Dict[str, Any]) -> None:
        """Send execution notification via communication layer"""
        if not self.communication_layer:
            return
        
        try:
            await self.communication_layer.send_message(
                sender_id=f"executor_{request.context.agent_id}",
                receiver_id=request.context.agent_id,
                protocol=ProtocolType.ACP,
                message_type=MessageType.NOTIFICATION,
                payload={
                    "event": event_type,
                    "request_id": request.request_id,
                    "workflow_id": request.context.workflow_id,
                    "data": data
                },
                priority=MessagePriority.NORMAL
            )
        except Exception as e:
            self.logger.warning(f"Failed to send execution notification: {e}")
    
    async def _monitor_executions(self) -> None:
        """Monitor executions and handle timeouts"""
        while self._running:
            try:
                # Check for stuck executions
                current_time = datetime.now()
                
                for request_id, request in list(self._active_executions.items()):
                    if request_id in self._execution_results:
                        continue
                    
                    # Check if execution is taking too long
                    start_time = request.created_at
                    max_duration = timedelta(seconds=request.timeout_seconds or 300)
                    
                    if current_time - start_time > max_duration * 2:
                        self.logger.warning(f"Force-completing stuck execution: {request_id}")
                        
                        result = ExecutionResult(
                            request_id=request_id,
                            status=ExecutionStatus.TIMEOUT,
                            error="Execution stuck - force timeout",
                            start_time=start_time,
                            end_time=current_time,
                            execution_time_ms=(current_time - start_time).total_seconds() * 1000
                        )
                        
                        self._complete_execution(request_id, result)
                        self._active_executions.pop(request_id, None)
                
                # Clean up old results
                if len(self._execution_results) > 10000:
                    # Keep only recent results
                    sorted_results = sorted(
                        self._execution_results.items(),
                        key=lambda x: x[1].end_time or datetime.min
                    )
                    
                    to_remove = len(sorted_results) - 5000
                    for request_id, _ in sorted_results[:to_remove]:
                        self._execution_results.pop(request_id, None)
                        self._execution_futures.pop(request_id, None)
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                self.logger.error(f"Monitor error: {e}")
                await asyncio.sleep(30)
    
    def add_validator(self, validator: ExecutionValidator) -> None:
        """Add a custom validator"""
        self._validators.append(validator)
    
    def get_metrics(self) -> ExecutionMetrics:
        """Get current execution metrics"""
        return self._metrics
    
    async def get_execution_history(self,
                                  agent_id: Optional[str] = None,
                                  limit: int = 100) -> List[ExecutionResult]:
        """Get execution history"""
        results = list(self._execution_results.values())
        
        # Filter by agent if specified
        if agent_id:
            results = [
                r for r in results
                if r.request_id in self._execution_futures and
                self._active_executions.get(r.request_id, ExecutionRequest()).context.agent_id == agent_id
            ]
        
        # Sort by end time
        results.sort(key=lambda x: x.end_time or datetime.min, reverse=True)
        
        return results[:limit]


def create_tool_executor(tool_registry: ToolRegistry,
                        communication_layer: Optional[ProtocolBasedCommunicationLayer] = None,
                        memory_system: Optional[HybridMemorySystem] = None,
                        max_concurrent_executions: int = 10) -> ToolExecutor:
    """Factory function to create a tool executor"""
    return ToolExecutor(
        tool_registry=tool_registry,
        communication_layer=communication_layer,
        memory_system=memory_system,
        max_concurrent_executions=max_concurrent_executions
    )