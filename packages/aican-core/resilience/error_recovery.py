"""
Comprehensive Error Recovery and Rollback System
Provides resilient operation handling with automatic recovery mechanisms
"""

import asyncio
import logging
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Callable, Union, Type
from contextlib import asynccontextmanager
import traceback
import json

class RecoveryStrategy(Enum):
    """Recovery strategy types"""
    RETRY = auto()
    FALLBACK = auto()
    ROLLBACK = auto()
    CIRCUIT_BREAK = auto()
    ESCALATE = auto()

class OperationState(Enum):
    """Operation execution states"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"
    ROLLED_BACK = "rolled_back"
    ESCALATED = "escalated"

@dataclass
class OperationSnapshot:
    """Snapshot of operation state for rollback"""
    operation_id: str
    timestamp: datetime
    state_data: Dict[str, Any]
    checksum: str
    
    def __post_init__(self):
        if not self.checksum:
            self.checksum = self._calculate_checksum()
    
    def _calculate_checksum(self) -> str:
        """Calculate checksum for state verification"""
        state_str = json.dumps(self.state_data, sort_keys=True, default=str)
        return str(hash(state_str))

@dataclass
class RecoveryConfig:
    """Configuration for error recovery"""
    max_retries: int = 3
    retry_delay: float = 1.0
    exponential_backoff: bool = True
    timeout_seconds: float = 30.0
    enable_rollback: bool = True
    enable_circuit_breaker: bool = True
    fallback_strategy: Optional[Callable] = None
    escalation_threshold: int = 5

@dataclass
class OperationResult:
    """Result of operation execution"""
    operation_id: str
    success: bool
    result: Any = None
    error: Optional[Exception] = None
    execution_time: float = 0.0
    retry_count: int = 0
    recovery_actions: List[str] = field(default_factory=list)
    final_state: OperationState = OperationState.PENDING

class CircuitBreaker:
    """Circuit breaker for preventing cascade failures"""
    
    def __init__(self, failure_threshold: int = 5, 
                 recovery_timeout: float = 60.0,
                 success_threshold: int = 3):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold
        
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        
        self.logger = logging.getLogger(__name__)
    
    def can_execute(self) -> bool:
        """Check if operation can execute"""
        if self.state == "CLOSED":
            return True
        elif self.state == "OPEN":
            if (time.time() - self.last_failure_time) >= self.recovery_timeout:
                self.state = "HALF_OPEN"
                self.success_count = 0
                self.logger.info("Circuit breaker transitioning to HALF_OPEN")
                return True
            return False
        elif self.state == "HALF_OPEN":
            return True
        
        return False
    
    def record_success(self):
        """Record successful execution"""
        if self.state == "HALF_OPEN":
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self.state = "CLOSED"
                self.failure_count = 0
                self.logger.info("Circuit breaker returning to CLOSED state")
        else:
            self.failure_count = max(0, self.failure_count - 1)
    
    def record_failure(self):
        """Record failed execution"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            self.logger.warning(f"Circuit breaker OPEN after {self.failure_count} failures")

class TransactionManager:
    """Manages transactional operations with rollback capability"""
    
    def __init__(self):
        self.snapshots: Dict[str, List[OperationSnapshot]] = {}
        self.rollback_handlers: Dict[str, List[Callable]] = {}
        self.logger = logging.getLogger(__name__)
    
    def create_snapshot(self, operation_id: str, state_data: Dict[str, Any]) -> str:
        """Create state snapshot for rollback"""
        snapshot = OperationSnapshot(
            operation_id=operation_id,
            timestamp=datetime.now(),
            state_data=state_data.copy(),
            checksum=""
        )
        
        if operation_id not in self.snapshots:
            self.snapshots[operation_id] = []
        
        self.snapshots[operation_id].append(snapshot)
        self.logger.debug(f"Created snapshot for operation {operation_id}")
        
        return snapshot.checksum
    
    def register_rollback_handler(self, operation_id: str, handler: Callable):
        """Register rollback handler"""
        if operation_id not in self.rollback_handlers:
            self.rollback_handlers[operation_id] = []
        
        self.rollback_handlers[operation_id].append(handler)
    
    async def rollback_operation(self, operation_id: str, 
                                target_snapshot: str = None) -> bool:
        """Rollback operation to previous state"""
        try:
            if operation_id not in self.snapshots:
                self.logger.error(f"No snapshots found for operation {operation_id}")
                return False
            
            snapshots = self.snapshots[operation_id]
            if not snapshots:
                return False
            
            # Find target snapshot
            target = None
            if target_snapshot:
                for snapshot in reversed(snapshots):
                    if snapshot.checksum == target_snapshot:
                        target = snapshot
                        break
            else:
                target = snapshots[-1]  # Latest snapshot
            
            if not target:
                self.logger.error(f"Target snapshot not found for operation {operation_id}")
                return False
            
            # Execute rollback handlers
            handlers = self.rollback_handlers.get(operation_id, [])
            for handler in reversed(handlers):  # Reverse order for proper rollback
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(target.state_data)
                    else:
                        handler(target.state_data)
                except Exception as e:
                    self.logger.error(f"Rollback handler failed: {e}")
            
            self.logger.info(f"Rolled back operation {operation_id} to snapshot {target.checksum}")
            return True
            
        except Exception as e:
            self.logger.error(f"Rollback failed for operation {operation_id}: {e}")
            return False
    
    def cleanup_snapshots(self, operation_id: str, keep_latest: int = 5):
        """Clean up old snapshots to prevent memory leaks"""
        if operation_id in self.snapshots:
            snapshots = self.snapshots[operation_id]
            if len(snapshots) > keep_latest:
                self.snapshots[operation_id] = snapshots[-keep_latest:]

class ErrorRecoverySystem:
    """Main error recovery and resilience system"""
    
    def __init__(self):
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.transaction_manager = TransactionManager()
        self.recovery_configs: Dict[str, RecoveryConfig] = {}
        self.operation_states: Dict[str, OperationState] = {}
        self.escalation_count: Dict[str, int] = {}
        
        self.logger = logging.getLogger(__name__)
    
    def register_operation(self, operation_name: str, config: RecoveryConfig):
        """Register operation with recovery configuration"""
        self.recovery_configs[operation_name] = config
        
        if config.enable_circuit_breaker:
            self.circuit_breakers[operation_name] = CircuitBreaker()
    
    @asynccontextmanager
    async def resilient_operation(self, operation_name: str, 
                                 operation_id: str = None,
                                 initial_state: Dict[str, Any] = None):
        """Context manager for resilient operation execution"""
        if not operation_id:
            operation_id = str(uuid.uuid4())
        
        config = self.recovery_configs.get(operation_name, RecoveryConfig())
        self.operation_states[operation_id] = OperationState.PENDING
        
        # Create initial snapshot if rollback enabled
        snapshot_id = None
        if config.enable_rollback and initial_state:
            snapshot_id = self.transaction_manager.create_snapshot(
                operation_id, initial_state
            )
        
        try:
            self.operation_states[operation_id] = OperationState.RUNNING
            yield operation_id
            self.operation_states[operation_id] = OperationState.SUCCESS
            
        except Exception as e:
            self.operation_states[operation_id] = OperationState.FAILED
            self.logger.error(f"Operation {operation_id} failed: {e}")
            
            # Attempt recovery
            recovery_result = await self._attempt_recovery(
                operation_name, operation_id, e, config
            )
            
            if not recovery_result.success:
                # Final rollback if configured
                if config.enable_rollback and snapshot_id:
                    await self.transaction_manager.rollback_operation(
                        operation_id, snapshot_id
                    )
                    self.operation_states[operation_id] = OperationState.ROLLED_BACK
                raise e
        
        finally:
            # Cleanup
            self.transaction_manager.cleanup_snapshots(operation_id)
    
    async def execute_with_recovery(self, operation_name: str,
                                   operation_func: Callable,
                                   *args, **kwargs) -> OperationResult:
        """Execute operation with automatic recovery"""
        operation_id = str(uuid.uuid4())
        config = self.recovery_configs.get(operation_name, RecoveryConfig())
        
        start_time = time.time()
        retry_count = 0
        recovery_actions = []
        
        circuit_breaker = self.circuit_breakers.get(operation_name)
        
        while retry_count <= config.max_retries:
            try:
                # Check circuit breaker
                if circuit_breaker and not circuit_breaker.can_execute():
                    recovery_actions.append("circuit_breaker_blocked")
                    raise Exception("Circuit breaker is OPEN")
                
                # Execute operation with timeout
                if asyncio.iscoroutinefunction(operation_func):
                    result = await asyncio.wait_for(
                        operation_func(*args, **kwargs),
                        timeout=config.timeout_seconds
                    )
                else:
                    result = operation_func(*args, **kwargs)
                
                # Success
                if circuit_breaker:
                    circuit_breaker.record_success()
                
                execution_time = time.time() - start_time
                
                return OperationResult(
                    operation_id=operation_id,
                    success=True,
                    result=result,
                    execution_time=execution_time,
                    retry_count=retry_count,
                    recovery_actions=recovery_actions,
                    final_state=OperationState.SUCCESS
                )
                
            except Exception as e:
                retry_count += 1
                
                if circuit_breaker:
                    circuit_breaker.record_failure()
                
                # Check if we should retry
                if retry_count <= config.max_retries:
                    recovery_actions.append(f"retry_{retry_count}")
                    
                    # Calculate retry delay
                    delay = config.retry_delay
                    if config.exponential_backoff:
                        delay *= (2 ** (retry_count - 1))
                    
                    self.logger.warning(
                        f"Operation {operation_name} failed, retrying in {delay}s "
                        f"(attempt {retry_count}/{config.max_retries}): {e}"
                    )
                    
                    await asyncio.sleep(delay)
                else:
                    # All retries exhausted
                    execution_time = time.time() - start_time
                    
                    # Try fallback strategy
                    if config.fallback_strategy:
                        try:
                            recovery_actions.append("fallback_strategy")
                            fallback_result = await self._execute_fallback(
                                config.fallback_strategy, *args, **kwargs
                            )
                            
                            return OperationResult(
                                operation_id=operation_id,
                                success=True,
                                result=fallback_result,
                                execution_time=execution_time,
                                retry_count=retry_count,
                                recovery_actions=recovery_actions,
                                final_state=OperationState.SUCCESS
                            )
                        except Exception as fallback_error:
                            self.logger.error(f"Fallback strategy failed: {fallback_error}")
                    
                    # Check escalation
                    if self._should_escalate(operation_name, config):
                        recovery_actions.append("escalated")
                        await self._escalate_error(operation_name, operation_id, e)
                        
                        return OperationResult(
                            operation_id=operation_id,
                            success=False,
                            error=e,
                            execution_time=execution_time,
                            retry_count=retry_count,
                            recovery_actions=recovery_actions,
                            final_state=OperationState.ESCALATED
                        )
                    
                    # Final failure
                    return OperationResult(
                        operation_id=operation_id,
                        success=False,
                        error=e,
                        execution_time=execution_time,
                        retry_count=retry_count,
                        recovery_actions=recovery_actions,
                        final_state=OperationState.FAILED
                    )
    
    async def _attempt_recovery(self, operation_name: str, operation_id: str,
                               error: Exception, config: RecoveryConfig) -> OperationResult:
        """Attempt to recover from operation failure"""
        recovery_actions = []
        
        # Try fallback first
        if config.fallback_strategy:
            try:
                recovery_actions.append("fallback_attempted")
                result = await self._execute_fallback(config.fallback_strategy)
                
                return OperationResult(
                    operation_id=operation_id,
                    success=True,
                    result=result,
                    recovery_actions=recovery_actions,
                    final_state=OperationState.SUCCESS
                )
            except Exception as e:
                self.logger.error(f"Fallback recovery failed: {e}")
        
        # Check for escalation
        if self._should_escalate(operation_name, config):
            recovery_actions.append("escalated")
            await self._escalate_error(operation_name, operation_id, error)
            
            return OperationResult(
                operation_id=operation_id,
                success=False,
                error=error,
                recovery_actions=recovery_actions,
                final_state=OperationState.ESCALATED
            )
        
        return OperationResult(
            operation_id=operation_id,
            success=False,
            error=error,
            recovery_actions=recovery_actions,
            final_state=OperationState.FAILED
        )
    
    async def _execute_fallback(self, fallback_strategy: Callable, *args, **kwargs):
        """Execute fallback strategy"""
        if asyncio.iscoroutinefunction(fallback_strategy):
            return await fallback_strategy(*args, **kwargs)
        else:
            return fallback_strategy(*args, **kwargs)
    
    def _should_escalate(self, operation_name: str, config: RecoveryConfig) -> bool:
        """Check if error should be escalated"""
        if operation_name not in self.escalation_count:
            self.escalation_count[operation_name] = 0
        
        self.escalation_count[operation_name] += 1
        return self.escalation_count[operation_name] >= config.escalation_threshold
    
    async def _escalate_error(self, operation_name: str, operation_id: str, error: Exception):
        """Escalate error to higher level system"""
        escalation_data = {
            "operation_name": operation_name,
            "operation_id": operation_id,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "traceback": traceback.format_exc(),
            "timestamp": datetime.now().isoformat(),
            "escalation_count": self.escalation_count.get(operation_name, 0)
        }
        
        self.logger.critical(f"ESCALATION: {operation_name} - {escalation_data}")
        
        # Could integrate with alerting system here
        # await alerting_system.send_alert(escalation_data)
    
    def get_operation_state(self, operation_id: str) -> Optional[OperationState]:
        """Get current operation state"""
        return self.operation_states.get(operation_id)
    
    def get_circuit_breaker_status(self, operation_name: str) -> Dict[str, Any]:
        """Get circuit breaker status"""
        breaker = self.circuit_breakers.get(operation_name)
        if not breaker:
            return {"status": "not_configured"}
        
        return {
            "state": breaker.state,
            "failure_count": breaker.failure_count,
            "success_count": breaker.success_count,
            "last_failure_time": breaker.last_failure_time
        }
    
    def reset_circuit_breaker(self, operation_name: str):
        """Reset circuit breaker to closed state"""
        if operation_name in self.circuit_breakers:
            breaker = self.circuit_breakers[operation_name]
            breaker.state = "CLOSED"
            breaker.failure_count = 0
            breaker.success_count = 0
            breaker.last_failure_time = None
            self.logger.info(f"Reset circuit breaker for {operation_name}")

# Global error recovery system instance
error_recovery_system = ErrorRecoverySystem()

# Convenience decorators
def resilient(operation_name: str, config: RecoveryConfig = None):
    """Decorator for resilient function execution"""
    if config:
        error_recovery_system.register_operation(operation_name, config)
    
    def decorator(func):
        async def wrapper(*args, **kwargs):
            result = await error_recovery_system.execute_with_recovery(
                operation_name, func, *args, **kwargs
            )
            
            if not result.success:
                raise result.error
            
            return result.result
        
        return wrapper
    return decorator

def with_rollback(initial_state_func: Callable = None):
    """Decorator for operations with rollback capability"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            operation_name = func.__name__
            initial_state = {}
            
            if initial_state_func:
                if asyncio.iscoroutinefunction(initial_state_func):
                    initial_state = await initial_state_func(*args, **kwargs)
                else:
                    initial_state = initial_state_func(*args, **kwargs)
            
            async with error_recovery_system.resilient_operation(
                operation_name, initial_state=initial_state
            ) as operation_id:
                return await func(*args, **kwargs)
        
        return wrapper
    return decorator