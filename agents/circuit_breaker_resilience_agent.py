"""
Circuit Breaker & Resilience Agent - Advanced Fault Tolerance System
Tu Master Orchestrator Agent Implementation

This agent implements 2025 research-backed resilience patterns including:
- Circuit Breaker Pattern for fault isolation
- Bulkhead Pattern for resource isolation  
- Timeout Pattern for response management
- Self-healing capabilities with automatic recovery
"""

import asyncio
import logging
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import uuid
import psutil
from concurrent.futures import ThreadPoolExecutor
import threading
import weakref
from functools import wraps
import inspect
import traceback

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, blocking requests
    HALF_OPEN = "half_open"  # Testing recovery

class FailureType(Enum):
    """Types of failures that can trigger circuit breaker"""
    TIMEOUT = "timeout"
    EXCEPTION = "exception"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    PERFORMANCE_DEGRADATION = "performance_degradation"

@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker behavior"""
    failure_threshold: int = 5
    recovery_timeout_seconds: int = 30
    success_threshold: int = 3
    timeout_seconds: float = 30.0
    monitoring_window_seconds: int = 300  # 5 minutes
    max_concurrent_requests: int = 100

@dataclass
class BulkheadConfig:
    """Configuration for bulkhead isolation"""
    max_concurrent_calls: int = 10
    queue_size: int = 50
    timeout_seconds: float = 30.0
    isolation_group: str = "default"

@dataclass
class ResilienceMetrics:
    """Resilience system metrics"""
    circuit_breaker_states: Dict[str, str]
    total_requests: int
    successful_requests: int
    failed_requests: int
    timeout_requests: int
    circuit_breaker_trips: int
    bulkhead_rejections: int
    recovery_successes: int
    average_response_time: float
    system_confidence: float
    timestamp: datetime

class CircuitBreaker:
    """
    Advanced Circuit Breaker implementation with intelligent failure detection
    and automatic recovery capabilities based on 2025 resilience research.
    """
    
    def __init__(self, name: str, config: CircuitBreakerConfig):
        self.name = name
        self.config = config
        self.state = CircuitState.CLOSED
        
        # Failure tracking
        self.failure_count = 0
        self.success_count = 0
        self.total_requests = 0
        self.last_failure_time = None
        self.state_changed_time = datetime.now()
        
        # Performance tracking
        self.response_times = []
        self.recent_failures = []
        
        # Concurrency control
        self.semaphore = asyncio.Semaphore(config.max_concurrent_requests)
        self.lock = asyncio.Lock()
        
        logger.info(f"Circuit breaker '{name}' initialized with threshold {config.failure_threshold}")
    
    async def call(self, func: Callable, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        async with self.lock:
            # Check circuit state
            if self.state == CircuitState.OPEN:
                if await self._should_attempt_reset():
                    self.state = CircuitState.HALF_OPEN
                    self.state_changed_time = datetime.now()
                    logger.info(f"Circuit breaker '{self.name}' moved to HALF_OPEN for testing")
                else:
                    raise CircuitBreakerOpenException(f"Circuit breaker '{self.name}' is OPEN")
        
        # Execute with concurrency control
        async with self.semaphore:
            return await self._execute_with_monitoring(func, *args, **kwargs)
    
    async def _execute_with_monitoring(self, func: Callable, *args, **kwargs):
        """Execute function with comprehensive monitoring"""
        start_time = time.time()
        self.total_requests += 1
        
        try:
            # Apply timeout
            if asyncio.iscoroutinefunction(func):
                result = await asyncio.wait_for(
                    func(*args, **kwargs), 
                    timeout=self.config.timeout_seconds
                )
            else:
                result = await asyncio.wait_for(
                    asyncio.to_thread(func, *args, **kwargs),
                    timeout=self.config.timeout_seconds
                )
            
            # Record success
            execution_time = time.time() - start_time
            await self._record_success(execution_time)
            
            return result
            
        except asyncio.TimeoutError:
            execution_time = time.time() - start_time
            await self._record_failure(FailureType.TIMEOUT, execution_time)
            raise TimeoutException(f"Function timed out after {self.config.timeout_seconds}s")
            
        except Exception as e:
            execution_time = time.time() - start_time
            await self._record_failure(FailureType.EXCEPTION, execution_time, str(e))
            raise
    
    async def _record_success(self, execution_time: float):
        """Record successful execution"""
        async with self.lock:
            self.success_count += 1
            self.response_times.append(execution_time)
            
            # Keep only recent response times
            if len(self.response_times) > 100:
                self.response_times = self.response_times[-100:]
            
            # Reset failure count in HALF_OPEN state
            if self.state == CircuitState.HALF_OPEN:
                if self.success_count >= self.config.success_threshold:
                    self.state = CircuitState.CLOSED
                    self.failure_count = 0
                    self.state_changed_time = datetime.now()
                    logger.info(f"Circuit breaker '{self.name}' recovered to CLOSED state")
    
    async def _record_failure(self, failure_type: FailureType, execution_time: float, error_msg: str = ""):
        """Record failed execution"""
        async with self.lock:
            self.failure_count += 1
            self.last_failure_time = datetime.now()
            
            # Track recent failures
            self.recent_failures.append({
                'type': failure_type.value,
                'time': self.last_failure_time,
                'execution_time': execution_time,
                'error': error_msg
            })
            
            # Keep only recent failures
            cutoff_time = datetime.now() - timedelta(seconds=self.config.monitoring_window_seconds)
            self.recent_failures = [
                f for f in self.recent_failures 
                if f['time'] > cutoff_time
            ]
            
            # Check if circuit should open
            if (self.state == CircuitState.CLOSED and 
                self.failure_count >= self.config.failure_threshold):
                
                self.state = CircuitState.OPEN
                self.state_changed_time = datetime.now()
                logger.warning(f"Circuit breaker '{self.name}' opened due to {self.failure_count} failures")
            
            elif self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.OPEN
                self.state_changed_time = datetime.now()
                logger.warning(f"Circuit breaker '{self.name}' reopened after failed recovery attempt")
    
    async def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt reset"""
        time_since_open = datetime.now() - self.state_changed_time
        return time_since_open.total_seconds() >= self.config.recovery_timeout_seconds
    
    def get_state(self) -> Dict[str, Any]:
        """Get current circuit breaker state"""
        return {
            'name': self.name,
            'state': self.state.value,
            'failure_count': self.failure_count,
            'success_count': self.success_count,
            'total_requests': self.total_requests,
            'failure_rate': self.failure_count / max(1, self.total_requests),
            'average_response_time': sum(self.response_times) / max(1, len(self.response_times)),
            'last_failure_time': self.last_failure_time.isoformat() if self.last_failure_time else None,
            'state_changed_time': self.state_changed_time.isoformat(),
            'recent_failures': len(self.recent_failures)
        }

class Bulkhead:
    """
    Bulkhead pattern implementation for resource isolation.
    Prevents resource exhaustion in one area from affecting the entire system.
    """
    
    def __init__(self, name: str, config: BulkheadConfig):
        self.name = name
        self.config = config
        
        # Resource isolation
        self.semaphore = asyncio.Semaphore(config.max_concurrent_calls)
        self.queue = asyncio.Queue(maxsize=config.queue_size)
        self.active_calls = 0
        self.total_calls = 0
        self.rejected_calls = 0
        
        # Performance tracking
        self.lock = threading.Lock()
        
        logger.info(f"Bulkhead '{name}' initialized: {config.max_concurrent_calls} concurrent, {config.queue_size} queue")
    
    async def execute(self, func: Callable, *args, **kwargs):
        """Execute function with bulkhead protection"""
        self.total_calls += 1
        
        try:
            # Try to acquire resource
            async with asyncio.wait_for(self.semaphore.acquire(), timeout=1.0):
                self.active_calls += 1
                
                try:
                    # Execute with timeout
                    if asyncio.iscoroutinefunction(func):
                        result = await asyncio.wait_for(
                            func(*args, **kwargs),
                            timeout=self.config.timeout_seconds
                        )
                    else:
                        result = await asyncio.wait_for(
                            asyncio.to_thread(func, *args, **kwargs),
                            timeout=self.config.timeout_seconds
                        )
                    
                    return result
                    
                finally:
                    self.active_calls -= 1
                    self.semaphore.release()
                    
        except asyncio.TimeoutError:
            self.rejected_calls += 1
            raise BulkheadRejectedException(f"Bulkhead '{self.name}' rejected call - resource exhausted")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get bulkhead metrics"""
        return {
            'name': self.name,
            'isolation_group': self.config.isolation_group,
            'active_calls': self.active_calls,
            'total_calls': self.total_calls,
            'rejected_calls': self.rejected_calls,
            'rejection_rate': self.rejected_calls / max(1, self.total_calls),
            'resource_utilization': self.active_calls / self.config.max_concurrent_calls
        }

class CircuitBreakerResilienceAgent:
    """
    Advanced Resilience Agent implementing comprehensive fault tolerance patterns:
    - Circuit Breaker for intelligent failure handling
    - Bulkhead for resource isolation
    - Timeout management for response control
    - Self-healing with automatic recovery
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize resilience agent with comprehensive fault tolerance"""
        self.config = config or {}
        
        # Circuit breakers for different system components
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.bulkheads: Dict[str, Bulkhead] = {}
        
        # Default configurations
        self.default_circuit_config = CircuitBreakerConfig(
            failure_threshold=self.config.get("failure_threshold", 5),
            recovery_timeout_seconds=self.config.get("recovery_timeout", 30),
            success_threshold=self.config.get("success_threshold", 3),
            timeout_seconds=self.config.get("timeout_seconds", 30.0)
        )
        
        self.default_bulkhead_config = BulkheadConfig(
            max_concurrent_calls=self.config.get("max_concurrent_calls", 10),
            queue_size=self.config.get("queue_size", 50),
            timeout_seconds=self.config.get("bulkhead_timeout", 30.0)
        )
        
        # System monitoring
        self.metrics_history: List[ResilienceMetrics] = []
        self.running = False
        self.confidence_score = 0.5  # Start with medium confidence
        
        # Initialize core system circuit breakers
        self._initialize_core_circuit_breakers()
        self._initialize_core_bulkheads()
        
        logger.info("Circuit Breaker & Resilience Agent initialized with fault tolerance patterns")
    
    def _initialize_core_circuit_breakers(self):
        """Initialize circuit breakers for core system components"""
        core_components = [
            "memory_optimization",
            "cpu_load_balancing", 
            "agent_orchestration",
            "workflow_execution",
            "health_monitoring",
            "task_processing"
        ]
        
        for component in core_components:
            self.circuit_breakers[component] = CircuitBreaker(
                name=component,
                config=self.default_circuit_config
            )
    
    def _initialize_core_bulkheads(self):
        """Initialize bulkheads for resource isolation"""
        bulkhead_groups = [
            {"name": "high_priority_tasks", "max_calls": 20, "group": "priority"},
            {"name": "medium_priority_tasks", "max_calls": 15, "group": "priority"},
            {"name": "low_priority_tasks", "max_calls": 10, "group": "priority"},
            {"name": "system_monitoring", "max_calls": 5, "group": "monitoring"},
            {"name": "health_checks", "max_calls": 5, "group": "monitoring"}
        ]
        
        for bulkhead_info in bulkhead_groups:
            config = BulkheadConfig(
                max_concurrent_calls=bulkhead_info["max_calls"],
                isolation_group=bulkhead_info["group"]
            )
            self.bulkheads[bulkhead_info["name"]] = Bulkhead(
                name=bulkhead_info["name"],
                config=config
            )
    
    async def start_resilience_monitoring(self):
        """Start comprehensive resilience monitoring and self-healing"""
        self.running = True
        
        # Start resilience monitoring tasks
        monitoring_tasks = [
            asyncio.create_task(self._monitor_circuit_breakers()),
            asyncio.create_task(self._monitor_system_health()),
            asyncio.create_task(self._self_healing_monitor()),
            asyncio.create_task(self._collect_resilience_metrics()),
            asyncio.create_task(self._optimize_resilience_parameters()),
            asyncio.create_task(self._update_confidence_score())
        ]
        
        logger.info("Resilience monitoring started with self-healing capabilities")
        
        try:
            await asyncio.gather(*monitoring_tasks)
        except Exception as e:
            logger.error(f"Resilience monitoring error: {e}")
        finally:
            self.running = False
    
    async def _monitor_circuit_breakers(self):
        """Monitor circuit breaker states and trigger recovery actions"""
        while self.running:
            try:
                open_breakers = []
                
                for name, breaker in self.circuit_breakers.items():
                    state = breaker.get_state()
                    
                    if state['state'] == 'open':
                        open_breakers.append(name)
                        logger.warning(f"Circuit breaker '{name}' is OPEN - {state['failure_count']} failures")
                    
                    elif state['state'] == 'half_open':
                        logger.info(f"Circuit breaker '{name}' is testing recovery")
                
                # Trigger system-wide recovery if multiple breakers are open
                if len(open_breakers) >= 3:
                    logger.critical(f"Multiple circuit breakers open: {open_breakers}")
                    await self._trigger_system_recovery()
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Circuit breaker monitoring error: {e}")
                await asyncio.sleep(10)
    
    async def _monitor_system_health(self):
        """Monitor overall system health and adjust resilience parameters"""
        while self.running:
            try:
                # Collect system metrics
                cpu_percent = psutil.cpu_percent()
                memory_percent = psutil.virtual_memory().percent
                
                # Adjust circuit breaker sensitivity based on system load
                if cpu_percent > 90 or memory_percent > 90:
                    # More aggressive circuit breaking under high load
                    await self._increase_circuit_sensitivity()
                elif cpu_percent < 50 and memory_percent < 70:
                    # More lenient under low load
                    await self._decrease_circuit_sensitivity()
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"System health monitoring error: {e}")
                await asyncio.sleep(30)
    
    async def _self_healing_monitor(self):
        """Self-healing system that automatically recovers from failures"""
        while self.running:
            try:
                # Check for components that need healing
                healing_actions = await self._identify_healing_opportunities()
                
                for action in healing_actions:
                    try:
                        await self._execute_healing_action(action)
                    except Exception as e:
                        logger.error(f"Healing action failed: {action['type']} - {e}")
                
                await asyncio.sleep(120)  # Healing cycle every 2 minutes
                
            except Exception as e:
                logger.error(f"Self-healing monitor error: {e}")
                await asyncio.sleep(60)
    
    async def _identify_healing_opportunities(self) -> List[Dict[str, Any]]:
        """Identify opportunities for system self-healing"""
        healing_actions = []
        
        try:
            # Check circuit breaker states
            for name, breaker in self.circuit_breakers.items():
                state = breaker.get_state()
                
                if state['state'] == 'open':
                    time_open = datetime.now() - datetime.fromisoformat(state['state_changed_time'])
                    
                    if time_open.total_seconds() > 300:  # Open for 5+ minutes
                        healing_actions.append({
                            'type': 'force_circuit_reset',
                            'component': name,
                            'reason': 'prolonged_open_state'
                        })
            
            # Check system resource usage
            memory_percent = psutil.virtual_memory().percent
            if memory_percent > 85:
                healing_actions.append({
                    'type': 'emergency_memory_cleanup',
                    'component': 'memory_management',
                    'reason': 'high_memory_usage'
                })
            
            # Check bulkhead utilization
            for name, bulkhead in self.bulkheads.items():
                metrics = bulkhead.get_metrics()
                if metrics['rejection_rate'] > 0.5:  # 50% rejection rate
                    healing_actions.append({
                        'type': 'increase_bulkhead_capacity',
                        'component': name,
                        'reason': 'high_rejection_rate'
                    })
            
        except Exception as e:
            logger.error(f"Failed to identify healing opportunities: {e}")
        
        return healing_actions
    
    async def _execute_healing_action(self, action: Dict[str, Any]):
        """Execute specific healing action"""
        try:
            action_type = action['type']
            component = action['component']
            
            if action_type == 'force_circuit_reset':
                # Force circuit breaker reset
                if component in self.circuit_breakers:
                    breaker = self.circuit_breakers[component]
                    async with breaker.lock:
                        breaker.state = CircuitState.HALF_OPEN
                        breaker.failure_count = 0
                        breaker.state_changed_time = datetime.now()
                    
                    logger.info(f"Forced reset of circuit breaker '{component}'")
            
            elif action_type == 'emergency_memory_cleanup':
                # Trigger emergency memory cleanup
                await self._trigger_emergency_memory_cleanup()
                
            elif action_type == 'increase_bulkhead_capacity':
                # Temporarily increase bulkhead capacity
                if component in self.bulkheads:
                    bulkhead = self.bulkheads[component]
                    # Double the semaphore capacity temporarily
                    original_capacity = bulkhead.config.max_concurrent_calls
                    new_capacity = min(50, original_capacity * 2)
                    
                    # Create new semaphore with higher capacity
                    bulkhead.semaphore = asyncio.Semaphore(new_capacity)
                    
                    logger.info(f"Increased bulkhead '{component}' capacity: {original_capacity} -> {new_capacity}")
            
        except Exception as e:
            logger.error(f"Failed to execute healing action {action['type']}: {e}")
    
    async def _trigger_emergency_memory_cleanup(self):
        """Trigger emergency memory cleanup via memory optimization agent"""
        try:
            # This would integrate with the memory optimization agent
            import gc
            
            # Force garbage collection
            collected = gc.collect()
            logger.info(f"Emergency memory cleanup collected {collected} objects")
            
            # Clear any temporary caches
            temp_dirs = ["/tmp", "/var/tmp"]
            for temp_dir in temp_dirs:
                try:
                    import shutil
                    import os
                    if os.path.exists(temp_dir):
                        # Clean old temporary files
                        pass  # Implement safe cleanup
                except:
                    pass
            
        except Exception as e:
            logger.error(f"Emergency memory cleanup failed: {e}")
    
    async def _collect_resilience_metrics(self):
        """Collect comprehensive resilience metrics"""
        while self.running:
            try:
                # Collect circuit breaker metrics
                cb_states = {}
                total_requests = 0
                successful_requests = 0
                failed_requests = 0
                timeout_requests = 0
                cb_trips = 0
                
                for name, breaker in self.circuit_breakers.items():
                    state = breaker.get_state()
                    cb_states[name] = state['state']
                    total_requests += state['total_requests']
                    successful_requests += state['success_count']
                    failed_requests += state['failure_count']
                    
                    if state['state'] == 'open':
                        cb_trips += 1
                
                # Collect bulkhead metrics
                bulkhead_rejections = 0
                for name, bulkhead in self.bulkheads.items():
                    metrics = bulkhead.get_metrics()
                    bulkhead_rejections += metrics['rejected_calls']
                
                # Calculate system confidence
                await self._calculate_system_confidence()
                
                # Create metrics record
                metrics = ResilienceMetrics(
                    circuit_breaker_states=cb_states,
                    total_requests=total_requests,
                    successful_requests=successful_requests,
                    failed_requests=failed_requests,
                    timeout_requests=timeout_requests,
                    circuit_breaker_trips=cb_trips,
                    bulkhead_rejections=bulkhead_rejections,
                    recovery_successes=0,  # Track this separately
                    average_response_time=0.0,  # Calculate from circuit breakers
                    system_confidence=self.confidence_score,
                    timestamp=datetime.now()
                )
                
                self.metrics_history.append(metrics)
                
                # Keep only last 24 hours of metrics
                cutoff_time = datetime.now() - timedelta(hours=24)
                self.metrics_history = [
                    m for m in self.metrics_history 
                    if m.timestamp > cutoff_time
                ]
                
                # Save metrics
                await self._save_resilience_metrics(metrics)
                
                await asyncio.sleep(300)  # Collect every 5 minutes
                
            except Exception as e:
                logger.error(f"Resilience metrics collection error: {e}")
                await asyncio.sleep(60)
    
    async def _calculate_system_confidence(self):
        """Calculate system confidence score based on resilience metrics"""
        try:
            # Base confidence factors
            confidence_factors = []
            
            # Circuit breaker factor
            open_breakers = sum(1 for cb in self.circuit_breakers.values() 
                              if cb.state == CircuitState.OPEN)
            total_breakers = len(self.circuit_breakers)
            cb_factor = max(0.1, 1.0 - (open_breakers / total_breakers))
            confidence_factors.append(cb_factor)
            
            # System resource factor  
            cpu_percent = psutil.cpu_percent()
            memory_percent = psutil.virtual_memory().percent
            resource_factor = max(0.1, 1.0 - max(cpu_percent, memory_percent) / 100.0)
            confidence_factors.append(resource_factor)
            
            # Recent failure rate factor
            if self.metrics_history:
                recent_metrics = self.metrics_history[-10:]  # Last 10 measurements
                total_requests = sum(m.total_requests for m in recent_metrics)
                failed_requests = sum(m.failed_requests for m in recent_metrics)
                
                if total_requests > 0:
                    failure_rate = failed_requests / total_requests
                    failure_factor = max(0.1, 1.0 - failure_rate)
                    confidence_factors.append(failure_factor)
            
            # Calculate weighted confidence
            self.confidence_score = sum(confidence_factors) / len(confidence_factors)
            
        except Exception as e:
            logger.error(f"Failed to calculate system confidence: {e}")
            self.confidence_score = 0.5  # Default to medium confidence
    
    async def _save_resilience_metrics(self, metrics: ResilienceMetrics):
        """Save resilience metrics to monitoring system"""
        try:
            # Update enhanced monitor
            monitor_file = "/Users/nguythe/AiCan_2.0/data/enhanced_monitor/current_state.json"
            
            if os.path.exists(monitor_file):
                with open(monitor_file, 'r') as f:
                    monitor_data = json.load(f)
                
                monitor_data.update({
                    "circuit_state": "closed" if self.confidence_score > 0.7 else "open",
                    "confidence_score": self.confidence_score,
                    "last_updated": datetime.now().isoformat(),
                    "resilience_active": True
                })
                
                with open(monitor_file, 'w') as f:
                    json.dump(monitor_data, f, indent=2)
            
            # Update production status
            status_file = "/Users/nguythe/AiCan_2.0/data/production_status.json"
            
            if os.path.exists(status_file):
                with open(status_file, 'r') as f:
                    status_data = json.load(f)
                
                # Calculate health improvement from resilience
                resilience_boost = (self.confidence_score - 0.5) * 20  # Convert to percentage
                old_health = status_data.get("health_score", 0)
                new_health = min(100, max(0, old_health + resilience_boost))
                
                status_data.update({
                    "health_score": new_health,
                    "resilience_enabled": True,
                    "system_confidence": self.confidence_score,
                    "circuit_breakers_active": len(self.circuit_breakers),
                    "bulkheads_active": len(self.bulkhead
),
                    "last_resilience_update": datetime.now().isoformat()
                })
                
                with open(status_file, 'w') as f:
                    json.dump(status_data, f, indent=2)
                
                logger.debug(f"Resilience updated health: {old_health:.1f}% -> {new_health:.1f}%")
        
        except Exception as e:
            logger.error(f"Failed to save resilience metrics: {e}")
    
    # Decorator methods for applying resilience patterns
    def circuit_breaker(self, name: str = None, config: CircuitBreakerConfig = None):
        """Decorator to apply circuit breaker pattern to functions"""
        def decorator(func):
            cb_name = name or func.__name__ 
            cb_config = config or self.default_circuit_config
            
            if cb_name not in self.circuit_breakers:
                self.circuit_breakers[cb_name] = CircuitBreaker(cb_name, cb_config)
            
            @wraps(func)
            async def wrapper(*args, **kwargs):
                return await self.circuit_breakers[cb_name].call(func, *args, **kwargs)
            
            return wrapper
        return decorator
    
    def bulkhead(self, name: str = None, config: BulkheadConfig = None):
        """Decorator to apply bulkhead pattern to functions"""
        def decorator(func):
            bh_name = name or func.__name__
            bh_config = config or self.default_bulkhead_config
            
            if bh_name not in self.bulkheads:
                self.bulkheads[bh_name] = Bulkhead(bh_name, bh_config)
            
            @wraps(func)
            async def wrapper(*args, **kwargs):
                return await self.bulkheads[bh_name].execute(func, *args, **kwargs)
            
            return wrapper
        return decorator
    
    async def get_resilience_report(self) -> Dict[str, Any]:
        """Generate comprehensive resilience report"""
        try:
            # Collect circuit breaker states
            circuit_breaker_report = {}
            for name, breaker in self.circuit_breakers.items():
                circuit_breaker_report[name] = breaker.get_state()
            
            # Collect bulkhead metrics
            bulkhead_report = {}
            for name, bulkhead in self.bulkheads.items():
                bulkhead_report[name] = bulkhead.get_metrics()
            
            # System health summary
            cpu_percent = psutil.cpu_percent()
            memory_percent = psutil.virtual_memory().percent
            
            report = {
                "system_health": {
                    "confidence_score": self.confidence_score,
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory_percent,
                    "resilience_active": self.running
                },
                "circuit_breakers": circuit_breaker_report,
                "bulkheads": bulkhead_report,
                "metrics_summary": {
                    "total_metrics_collected": len(self.metrics_history),
                    "monitoring_duration_hours": len(self.metrics_history) * 5 / 60  # 5-minute intervals
                },
                "recommendations": self._generate_resilience_recommendations(),
                "generated_at": datetime.now().isoformat()
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate resilience report: {e}")
            return {"error": str(e)}
    
    def _generate_resilience_recommendations(self) -> List[str]:
        """Generate resilience improvement recommendations"""
        recommendations = []
        
        try:
            # Check circuit breaker states
            open_breakers = [name for name, cb in self.circuit_breakers.items() 
                           if cb.state == CircuitState.OPEN]
            
            if open_breakers:
                recommendations.append(f"CRITICAL: {len(open_breakers)} circuit breakers are open: {', '.join(open_breakers)}")
                recommendations.append("Consider implementing manual intervention or increasing failure thresholds")
            
            # Check system resources
            cpu_percent = psutil.cpu_percent()
            memory_percent = psutil.virtual_memory().percent
            
            if cpu_percent > 80:
                recommendations.append("HIGH CPU usage detected - consider scaling or load balancing")
            
            if memory_percent > 80:
                recommendations.append("HIGH memory usage detected - implement memory optimization")
            
            # Check confidence score
            if self.confidence_score < 0.5:
                recommendations.append("LOW system confidence - investigate recent failures and optimize resilience parameters")
            elif self.confidence_score > 0.9:
                recommendations.append("EXCELLENT system resilience - consider relaxing some thresholds for better performance")
            
            if not recommendations:
                recommendations.append("System resilience is operating within optimal parameters")
            
        except Exception as e:
            logger.error(f"Failed to generate recommendations: {e}")
            recommendations.append("Unable to generate recommendations due to monitoring error")
        
        return recommendations
    
    async def stop_resilience_monitoring(self):
        """Stop resilience monitoring and cleanup resources"""
        self.running = False
        logger.info("Circuit Breaker & Resilience Agent stopped")

# Custom exceptions
class CircuitBreakerOpenException(Exception):
    """Exception raised when circuit breaker is open"""
    pass

class BulkheadRejectedException(Exception):
    """Exception raised when bulkhead rejects a call"""
    pass

class TimeoutException(Exception):
    """Exception raised when operation times out"""
    pass

# Singleton instance for global access
resilience_agent = CircuitBreakerResilienceAgent()

async def main():
    """Main execution for standalone testing"""
    logger.info("Starting Circuit Breaker & Resilience Agent...")
    
    try:
        await resilience_agent.start_resilience_monitoring()
    except KeyboardInterrupt:
        logger.info("Stopping resilience monitoring...")
        await resilience_agent.stop_resilience_monitoring()

if __name__ == "__main__":
    asyncio.run(main())