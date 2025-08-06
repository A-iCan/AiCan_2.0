#!/usr/bin/env python3
"""
Multi-Claude Code Execution Orchestrator
Implements enterprise-grade parallel Claude code execution with safety, monitoring, and compliance
Chain of Command: Claude Code → Tu Agent → User
"""

import asyncio
import logging
import json
import time
import uuid
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import aiohttp
import hashlib

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from aican.security.constitutional_ai import SafetyConstraintEngine, ConstitutionalPrinciple
from aican.persistence.state_manager import PersistentStateManager as EnterpriseStateManager, StateType, PersistenceLevel

logger = logging.getLogger(__name__)

class ClaudeCodeStatus(Enum):
    """Status of Claude code instances"""
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    SAFETY_VIOLATION = "safety_violation"

class ExecutionMode(Enum):
    """Execution modes for Claude code instances"""
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"
    BATCH = "batch"
    PRIORITY_QUEUE = "priority_queue"

@dataclass
class ClaudeCodeTask:
    """Individual Claude code task definition"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content: str = ""
    priority: int = 1  # 1-10, 10 being highest
    timeout_seconds: int = 300
    max_retries: int = 3
    required_capabilities: List[str] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    assigned_instance: Optional[str] = None
    status: ClaudeCodeStatus = ClaudeCodeStatus.IDLE

@dataclass
class ClaudeCodeInstance:
    """Claude code instance configuration"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    port: int = 8000
    max_concurrent_tasks: int = 3
    capabilities: List[str] = field(default_factory=list)
    current_tasks: List[str] = field(default_factory=list)
    status: ClaudeCodeStatus = ClaudeCodeStatus.IDLE
    health_score: float = 1.0
    last_heartbeat: datetime = field(default_factory=datetime.utcnow)
    circuit_breaker_open: bool = False
    failure_count: int = 0

@dataclass
class ExecutionResult:
    """Result of Claude code execution"""
    task_id: str
    instance_id: str
    success: bool
    result: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    execution_time: float = 0.0
    safety_validated: bool = False
    tu_agent_approved: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)

class CircuitBreaker:
    """Circuit breaker implementation for Claude code instances"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half_open
    
    async def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half_open"
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        return (
            self.last_failure_time is not None and
            time.time() - self.last_failure_time >= self.recovery_timeout
        )
    
    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        self.state = "closed"
    
    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"

class MultiClaudeOrchestrator:
    """Enterprise multi-Claude code execution orchestrator"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.instances: Dict[str, ClaudeCodeInstance] = {}
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.task_queue = asyncio.Queue()
        self.results: Dict[str, ExecutionResult] = {}
        self.safety_engine = SafetyConstraintEngine()
        self.state_manager = EnterpriseStateManager()
        self.running = False
        self.workers: List[asyncio.Task] = []
        
        # Initialize monitoring
        self.metrics = {
            "total_tasks": 0,
            "successful_tasks": 0,
            "failed_tasks": 0,
            "safety_violations": 0,
            "average_execution_time": 0.0,
            "active_instances": 0
        }
        
        # Load enterprise configuration
        self._load_enterprise_config()
    
    def _load_enterprise_config(self):
        """Load enterprise configuration settings"""
        self.chain_of_command = "Claude Code → Tu Agent → User"
        self.compliance_mode = self.config.get("compliance_mode", "enterprise")
        self.max_parallel_tasks = self.config.get("max_parallel_tasks", 10)
        self.default_timeout = self.config.get("default_timeout", 300)
        self.enable_audit_logging = self.config.get("enable_audit_logging", True)
        
        logger.info(f"🔗 Chain of Command: {self.chain_of_command}")
        logger.info(f"🏢 Compliance Mode: {self.compliance_mode}")
    
    async def register_claude_instance(self, instance_config: Dict[str, Any]) -> str:
        """Register a new Claude code instance"""
        instance = ClaudeCodeInstance(
            name=instance_config.get("name", f"claude_{len(self.instances)}"),
            port=instance_config.get("port", 8000 + len(self.instances)),
            max_concurrent_tasks=instance_config.get("max_concurrent_tasks", 3),
            capabilities=instance_config.get("capabilities", [])
        )
        
        self.instances[instance.id] = instance
        self.circuit_breakers[instance.id] = CircuitBreaker()
        
        # Persist instance registration
        await self.state_manager.set_state(
            f"claude_instance_{instance.id}",
            {"instance": instance.__dict__},
            StateType.COMPONENT,
            PersistenceLevel.PERSISTENT
        )
        
        logger.info(f"✅ Registered Claude instance: {instance.name} (ID: {instance.id})")
        return instance.id
    
    async def submit_task(self, task_config: Dict[str, Any]) -> str:
        """Submit a task for Claude code execution"""
        task = ClaudeCodeTask(
            content=task_config.get("content", ""),
            priority=task_config.get("priority", 1),
            timeout_seconds=task_config.get("timeout_seconds", self.default_timeout),
            max_retries=task_config.get("max_retries", 3),
            required_capabilities=task_config.get("required_capabilities", []),
            context=task_config.get("context", {})
        )
        
        # Safety validation (Constitutional AI)
        safety_result = await self.safety_engine.validate_action({
            "content": task.content,
            "context": task.context
        }, {"execution_mode": "claude_code"})
        
        if not safety_result.get("safe", False):
            logger.warning(f"🛡️ Safety violation detected for task {task.id}")
            self.metrics["safety_violations"] += 1
            return task.id
        
        # Add to task queue
        await self.task_queue.put(task)
        self.metrics["total_tasks"] += 1
        
        # Persist task
        await self.state_manager.set_state(
            f"claude_task_{task.id}",
            {"task": task.__dict__},
            StateType.EXECUTION,
            PersistenceLevel.PERSISTENT
        )
        
        logger.info(f"📝 Task submitted: {task.id} (Priority: {task.priority})")
        return task.id
    
    async def submit_multiple_tasks(self, tasks: List[Dict[str, Any]], 
                                   execution_mode: ExecutionMode = ExecutionMode.PARALLEL) -> List[str]:
        """Submit multiple tasks with specified execution mode"""
        task_ids = []
        
        if execution_mode == ExecutionMode.PARALLEL:
            # Submit all tasks concurrently
            submission_tasks = [self.submit_task(task_config) for task_config in tasks]
            task_ids = await asyncio.gather(*submission_tasks)
            
        elif execution_mode == ExecutionMode.SEQUENTIAL:
            # Submit tasks one by one
            for task_config in tasks:
                task_id = await self.submit_task(task_config)
                task_ids.append(task_id)
                
        elif execution_mode == ExecutionMode.BATCH:
            # Submit in batches based on available instances
            batch_size = min(len(self.instances), len(tasks))
            for i in range(0, len(tasks), batch_size):
                batch = tasks[i:i + batch_size]
                batch_task_ids = await asyncio.gather(*[
                    self.submit_task(task_config) for task_config in batch
                ])
                task_ids.extend(batch_task_ids)
                
        elif execution_mode == ExecutionMode.PRIORITY_QUEUE:
            # Sort by priority before submission
            sorted_tasks = sorted(tasks, key=lambda x: x.get("priority", 1), reverse=True)
            for task_config in sorted_tasks:
                task_id = await self.submit_task(task_config)
                task_ids.append(task_id)
        
        logger.info(f"📋 Submitted {len(task_ids)} tasks in {execution_mode.value} mode")
        return task_ids
    
    async def _find_best_instance(self, task: ClaudeCodeTask) -> Optional[ClaudeCodeInstance]:
        """Find the best available instance for a task"""
        available_instances = []
        
        for instance in self.instances.values():
            # Check if instance is healthy
            if (instance.status == ClaudeCodeStatus.FAILED or 
                instance.circuit_breaker_open or
                len(instance.current_tasks) >= instance.max_concurrent_tasks):
                continue
            
            # Check capabilities
            if task.required_capabilities:
                if not all(cap in instance.capabilities for cap in task.required_capabilities):
                    continue
            
            available_instances.append(instance)
        
        if not available_instances:
            return None
        
        # Select instance with best health score and least load
        best_instance = min(available_instances, 
                           key=lambda x: (len(x.current_tasks), -x.health_score))
        
        return best_instance
    
    async def _execute_task_on_instance(self, task: ClaudeCodeTask, 
                                       instance: ClaudeCodeInstance) -> ExecutionResult:
        """Execute a task on a specific Claude instance"""
        start_time = time.time()
        
        try:
            # Update instance status
            instance.current_tasks.append(task.id)
            instance.status = ClaudeCodeStatus.RUNNING
            task.assigned_instance = instance.id
            task.status = ClaudeCodeStatus.RUNNING
            
            # Execute with circuit breaker protection
            result = await self.circuit_breakers[instance.id].call(
                self._simulate_claude_execution, task, instance
            )
            
            # Tu Agent approval step (simulated)
            tu_agent_approved = await self._request_tu_agent_approval(task, result)
            
            execution_result = ExecutionResult(
                task_id=task.id,
                instance_id=instance.id,
                success=result.get("success", False),
                result=result,
                execution_time=time.time() - start_time,
                safety_validated=True,
                tu_agent_approved=tu_agent_approved
            )
            
            # Update metrics
            if execution_result.success:
                self.metrics["successful_tasks"] += 1
            else:
                self.metrics["failed_tasks"] += 1
            
            # Update average execution time
            total_completed = self.metrics["successful_tasks"] + self.metrics["failed_tasks"]
            if total_completed > 0:
                current_avg = self.metrics["average_execution_time"]
                self.metrics["average_execution_time"] = (
                    (current_avg * (total_completed - 1) + execution_result.execution_time) / total_completed
                )
            
            return execution_result
            
        except Exception as e:
            logger.error(f"❌ Task execution failed: {e}")
            return ExecutionResult(
                task_id=task.id,
                instance_id=instance.id,
                success=False,
                error=str(e),
                execution_time=time.time() - start_time
            )
        
        finally:
            # Cleanup
            if task.id in instance.current_tasks:
                instance.current_tasks.remove(task.id)
            
            if not instance.current_tasks:
                instance.status = ClaudeCodeStatus.IDLE
    
    async def _simulate_claude_execution(self, task: ClaudeCodeTask, 
                                        instance: ClaudeCodeInstance) -> Dict[str, Any]:
        """Simulate Claude code execution (replace with actual Claude API calls)"""
        # Simulate processing time
        processing_time = min(task.timeout_seconds, 5)  # Max 5 seconds for simulation
        await asyncio.sleep(processing_time * 0.1)  # Reduced for demo
        
        # Simulate different outcomes based on task content
        if "error" in task.content.lower():
            raise Exception("Simulated execution error")
        
        if "timeout" in task.content.lower():
            await asyncio.sleep(task.timeout_seconds + 1)
        
        # Successful execution simulation
        return {
            "success": True,
            "output": f"Claude code executed successfully on {instance.name}",
            "task_content": task.content[:100],  # Truncated for demo
            "execution_context": task.context,
            "instance_capabilities": instance.capabilities,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _request_tu_agent_approval(self, task: ClaudeCodeTask, 
                                        result: Dict[str, Any]) -> bool:
        """Request Tu Agent approval (Chain of Command: Claude Code → Tu Agent → User)"""
        # Simulate Tu Agent review process
        await asyncio.sleep(0.1)  # Simulate review time
        
        # Tu Agent approval logic (simplified)
        approval_criteria = {
            "safety_validated": True,
            "result_reasonable": result.get("success", False),
            "no_sensitive_data": "password" not in str(result).lower(),
            "follows_chain_of_command": True
        }
        
        approved = all(approval_criteria.values())
        
        if approved:
            logger.info(f"✅ Tu Agent approved task {task.id}")
        else:
            logger.warning(f"❌ Tu Agent rejected task {task.id}")
        
        return approved
    
    async def _worker(self, worker_id: int):
        """Worker coroutine for processing tasks"""
        logger.info(f"🔄 Worker {worker_id} started")
        
        while self.running:
            try:
                # Get task from queue with timeout
                task = await asyncio.wait_for(self.task_queue.get(), timeout=1.0)
                
                # Find best instance for task
                instance = await self._find_best_instance(task)
                
                if not instance:
                    # No available instance, put task back in queue
                    await self.task_queue.put(task)
                    await asyncio.sleep(1)
                    continue
                
                # Execute task
                result = await self._execute_task_on_instance(task, instance)
                self.results[task.id] = result
                
                # Persist result
                await self.state_manager.set_state(
                    f"claude_result_{task.id}",
                    {"result": result.__dict__},
                    StateType.EXECUTION,
                    PersistenceLevel.PERSISTENT
                )
                
                # Mark task as done
                self.task_queue.task_done()
                
            except asyncio.TimeoutError:
                # No tasks available, continue
                continue
            except Exception as e:
                logger.error(f"❌ Worker {worker_id} error: {e}")
                await asyncio.sleep(1)
        
        logger.info(f"🛑 Worker {worker_id} stopped")
    
    async def start(self, num_workers: int = 5):
        """Start the orchestrator with specified number of workers"""
        if self.running:
            logger.warning("⚠️ Orchestrator already running")
            return
        
        self.running = True
        self.metrics["active_instances"] = len(self.instances)
        
        # Start worker tasks
        self.workers = [
            asyncio.create_task(self._worker(i)) 
            for i in range(num_workers)
        ]
        
        # Start health monitoring
        asyncio.create_task(self._health_monitor())
        
        logger.info(f"🚀 Multi-Claude Orchestrator started with {num_workers} workers")
        logger.info(f"📊 Registered instances: {len(self.instances)}")
    
    async def stop(self):
        """Stop the orchestrator gracefully"""
        logger.info("🛑 Stopping Multi-Claude Orchestrator...")
        
        self.running = False
        
        # Wait for workers to complete
        if self.workers:
            await asyncio.gather(*self.workers, return_exceptions=True)
        
        # Wait for remaining tasks
        await self.task_queue.join()
        
        logger.info("✅ Multi-Claude Orchestrator stopped")
    
    async def _health_monitor(self):
        """Monitor health of Claude instances"""
        while self.running:
            try:
                for instance in self.instances.values():
                    # Update heartbeat
                    instance.last_heartbeat = datetime.utcnow()
                    
                    # Check if circuit breaker should be updated
                    breaker = self.circuit_breakers[instance.id]
                    instance.circuit_breaker_open = (breaker.state == "open")
                    
                    # Update health score based on recent performance
                    if instance.failure_count > 0:
                        instance.health_score = max(0.1, 1.0 - (instance.failure_count * 0.1))
                    else:
                        instance.health_score = min(1.0, instance.health_score + 0.01)
                
                await asyncio.sleep(30)  # Health check every 30 seconds
                
            except Exception as e:
                logger.error(f"❌ Health monitor error: {e}")
                await asyncio.sleep(5)
    
    async def get_metrics(self) -> Dict[str, Any]:
        """Get current orchestrator metrics"""
        return {
            **self.metrics,
            "queue_size": self.task_queue.qsize(),
            "completed_results": len(self.results),
            "instances": {
                instance_id: {
                    "name": instance.name,
                    "status": instance.status.value,
                    "current_tasks": len(instance.current_tasks),
                    "health_score": instance.health_score,
                    "circuit_breaker_open": instance.circuit_breaker_open
                }
                for instance_id, instance in self.instances.items()
            }
        }
    
    async def get_task_result(self, task_id: str) -> Optional[ExecutionResult]:
        """Get result for a specific task"""
        return self.results.get(task_id)
    
    async def get_all_results(self) -> Dict[str, ExecutionResult]:
        """Get all task results"""
        return self.results.copy()
    
    def generate_status_report(self) -> str:
        """Generate a comprehensive status report"""
        report = f"""
🔗 Multi-Claude Code Execution Status Report
Chain of Command: {self.chain_of_command}
Generated: {datetime.utcnow().isoformat()}

📊 Metrics:
  • Total Tasks: {self.metrics['total_tasks']}
  • Successful: {self.metrics['successful_tasks']}
  • Failed: {self.metrics['failed_tasks']}
  • Safety Violations: {self.metrics['safety_violations']}
  • Average Execution Time: {self.metrics['average_execution_time']:.2f}s
  • Active Instances: {self.metrics['active_instances']}
  • Queue Size: {self.task_queue.qsize()}

🤖 Claude Instances:
"""
        
        for instance_id, instance in self.instances.items():
            report += f"""
  • {instance.name} (ID: {instance_id[:8]})
    - Status: {instance.status.value}
    - Port: {instance.port}
    - Health Score: {instance.health_score:.2f}
    - Current Tasks: {len(instance.current_tasks)}/{instance.max_concurrent_tasks}
    - Circuit Breaker: {'OPEN' if instance.circuit_breaker_open else 'CLOSED'}
    - Capabilities: {', '.join(instance.capabilities) if instance.capabilities else 'None'}
"""
        
        return report

# Example usage and testing
async def main():
    """Example usage of the Multi-Claude Orchestrator"""
    print("🚀 Multi-Claude Code Execution System")
    print("=====================================")
    
    # Initialize orchestrator
    config = {
        "compliance_mode": "enterprise",
        "max_parallel_tasks": 10,
        "default_timeout": 300,
        "enable_audit_logging": True
    }
    
    orchestrator = MultiClaudeOrchestrator(config)
    
    # Register Claude instances
    instances = [
        {
            "name": "claude-code-1",
            "port": 8001,
            "max_concurrent_tasks": 5,
            "capabilities": ["code_generation", "analysis", "debugging"]
        },
        {
            "name": "claude-code-2", 
            "port": 8002,
            "max_concurrent_tasks": 3,
            "capabilities": ["documentation", "testing", "optimization"]
        },
        {
            "name": "claude-code-3",
            "port": 8003,
            "max_concurrent_tasks": 4,
            "capabilities": ["security_analysis", "code_review", "refactoring"]
        }
    ]
    
    print("📝 Registering Claude instances...")
    for instance_config in instances:
        instance_id = await orchestrator.register_claude_instance(instance_config)
        print(f"  ✅ {instance_config['name']}: {instance_id[:8]}")
    
    # Start orchestrator
    await orchestrator.start(num_workers=3)
    
    # Submit test tasks
    print("\n📋 Submitting test tasks...")
    tasks = [
        {
            "content": "Generate a Python function to calculate fibonacci numbers",
            "priority": 5,
            "required_capabilities": ["code_generation"],
            "context": {"language": "python", "complexity": "medium"}
        },
        {
            "content": "Analyze this code for security vulnerabilities",
            "priority": 8,
            "required_capabilities": ["security_analysis"],
            "context": {"scan_type": "comprehensive"}
        },
        {
            "content": "Create unit tests for the authentication module",
            "priority": 6,
            "required_capabilities": ["testing"],
            "context": {"framework": "pytest", "coverage_target": "90%"}
        },
        {
            "content": "Optimize database query performance",
            "priority": 7,
            "required_capabilities": ["optimization"],
            "context": {"database": "postgresql", "query_type": "complex_join"}
        }
    ]
    
    # Submit tasks in parallel mode
    task_ids = await orchestrator.submit_multiple_tasks(tasks, ExecutionMode.PARALLEL)
    print(f"  ✅ Submitted {len(task_ids)} tasks")
    
    # Wait for tasks to complete
    print("\n⏳ Waiting for tasks to complete...")
    max_wait = 30  # seconds
    start_time = time.time()
    
    while time.time() - start_time < max_wait:
        metrics = await orchestrator.get_metrics()
        completed = len(orchestrator.results)
        
        if completed >= len(task_ids):
            break
        
        print(f"  📊 Progress: {completed}/{len(task_ids)} tasks completed")
        await asyncio.sleep(2)
    
    # Display results
    print("\n📊 Final Results:")
    results = await orchestrator.get_all_results()
    for task_id, result in results.items():
        status = "✅ SUCCESS" if result.success else "❌ FAILED"
        print(f"  {status} Task {task_id[:8]}: {result.execution_time:.2f}s")
        if result.tu_agent_approved:
            print(f"    🔗 Tu Agent Approved")
    
    # Display status report
    print("\n" + orchestrator.generate_status_report())
    
    # Stop orchestrator
    await orchestrator.stop()
    print("\n✅ Demo completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
