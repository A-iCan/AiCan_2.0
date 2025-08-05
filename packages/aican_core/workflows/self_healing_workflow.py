"""
Self-Healing Workflow System

Provides automatic error recovery, retry logic, and workflow healing capabilities.
Integrates with the monitoring system to detect and fix workflow issues.
"""

import asyncio
import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable, Union
from collections import defaultdict
import traceback

logger = logging.getLogger(__name__)


class HealingStrategy(Enum):
    """Available healing strategies for workflows"""
    RETRY = "retry"
    RESTART = "restart"
    ROLLBACK = "rollback"
    SKIP = "skip"
    ALTERNATE_PATH = "alternate_path"
    ESCALATE = "escalate"


class WorkflowState(Enum):
    """Workflow execution states"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    HEALING = "healing"
    RECOVERED = "recovered"
    ESCALATED = "escalated"


@dataclass
class WorkflowError:
    """Represents a workflow error with context"""
    error_type: str
    message: str
    timestamp: datetime
    step_name: str
    traceback: str
    retry_count: int = 0
    is_recoverable: bool = True
    suggested_strategy: HealingStrategy = HealingStrategy.RETRY


@dataclass
class HealingContext:
    """Context for healing operations"""
    workflow_id: str
    error: WorkflowError
    previous_attempts: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowStep:
    """Individual workflow step with healing capabilities"""
    name: str
    function: Callable
    retry_limit: int = 3
    timeout: int = 300  # seconds
    healing_strategies: List[HealingStrategy] = field(default_factory=lambda: [HealingStrategy.RETRY])
    alternate_function: Optional[Callable] = None
    rollback_function: Optional[Callable] = None
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute the step with timeout"""
        try:
            return await asyncio.wait_for(
                self.function(context),
                timeout=self.timeout
            )
        except asyncio.TimeoutError:
            raise TimeoutError(f"Step {self.name} timed out after {self.timeout} seconds")


class SelfHealingWorkflow:
    """Base class for self-healing workflows"""
    
    def __init__(self, workflow_id: str):
        self.workflow_id = workflow_id
        self.steps: List[WorkflowStep] = []
        self.state = WorkflowState.PENDING
        self.context: Dict[str, Any] = {}
        self.errors: List[WorkflowError] = []
        self.healing_history: List[HealingContext] = []
        self.checkpoint_path = Path(f"/Users/nguythe/AiCan_2.0/data/workflows/checkpoints/{workflow_id}")
        self.checkpoint_path.mkdir(parents=True, exist_ok=True)
        
    def add_step(self, step: WorkflowStep):
        """Add a step to the workflow"""
        self.steps.append(step)
        
    async def execute(self, initial_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the workflow with self-healing capabilities"""
        self.context = initial_context or {}
        self.state = WorkflowState.RUNNING
        
        try:
            for i, step in enumerate(self.steps):
                logger.info(f"Executing step {i+1}/{len(self.steps)}: {step.name}")
                
                # Save checkpoint before each step
                await self.save_checkpoint(i)
                
                # Execute step with healing
                result = await self.execute_step_with_healing(step, i)
                
                # Update context with result
                self.context[f"{step.name}_result"] = result
                
            self.state = WorkflowState.COMPLETED
            logger.info(f"Workflow {self.workflow_id} completed successfully")
            
        except Exception as e:
            self.state = WorkflowState.FAILED
            logger.error(f"Workflow {self.workflow_id} failed: {e}")
            raise
            
        return self.context
        
    async def execute_step_with_healing(self, step: WorkflowStep, step_index: int) -> Any:
        """Execute a step with automatic healing on failure"""
        retry_count = 0
        last_error = None
        
        while retry_count <= step.retry_limit:
            try:
                # Execute the step
                result = await step.execute(self.context)
                
                # If we recovered from an error, log it
                if retry_count > 0:
                    logger.info(f"Step {step.name} recovered after {retry_count} attempts")
                    self.state = WorkflowState.RECOVERED
                    
                return result
                
            except Exception as e:
                last_error = e
                error = WorkflowError(
                    error_type=type(e).__name__,
                    message=str(e),
                    timestamp=datetime.now(),
                    step_name=step.name,
                    traceback=traceback.format_exc(),
                    retry_count=retry_count
                )
                
                self.errors.append(error)
                
                # Attempt healing
                healing_result = await self.heal_step(step, error, step_index)
                
                if healing_result:
                    logger.info(f"Healing successful for step {step.name}")
                    return healing_result
                    
                retry_count += 1
                
                if retry_count <= step.retry_limit:
                    wait_time = min(2 ** retry_count, 30)  # Exponential backoff
                    logger.warning(f"Retrying step {step.name} in {wait_time} seconds...")
                    await asyncio.sleep(wait_time)
                    
        # All retries exhausted
        logger.error(f"Step {step.name} failed after {retry_count} attempts")
        raise last_error
        
    async def heal_step(self, step: WorkflowStep, error: WorkflowError, step_index: int) -> Optional[Any]:
        """Attempt to heal a failed step"""
        self.state = WorkflowState.HEALING
        
        healing_context = HealingContext(
            workflow_id=self.workflow_id,
            error=error,
            metadata={
                "step_index": step_index,
                "step_name": step.name
            }
        )
        
        self.healing_history.append(healing_context)
        
        # Try each healing strategy
        for strategy in step.healing_strategies:
            logger.info(f"Attempting healing strategy: {strategy.value}")
            
            try:
                if strategy == HealingStrategy.RETRY:
                    # Retry is handled by the calling function
                    continue
                    
                elif strategy == HealingStrategy.RESTART:
                    # Restart from checkpoint
                    checkpoint_data = await self.load_checkpoint(max(0, step_index - 1))
                    if checkpoint_data:
                        self.context = checkpoint_data
                        logger.info(f"Restored from checkpoint {step_index - 1}")
                        
                elif strategy == HealingStrategy.ROLLBACK:
                    # Execute rollback function if available
                    if step.rollback_function:
                        await step.rollback_function(self.context)
                        logger.info(f"Rollback completed for step {step.name}")
                        
                elif strategy == HealingStrategy.SKIP:
                    # Skip the failing step
                    logger.warning(f"Skipping step {step.name} due to error")
                    return None
                    
                elif strategy == HealingStrategy.ALTERNATE_PATH:
                    # Try alternate function if available
                    if step.alternate_function:
                        result = await step.alternate_function(self.context)
                        logger.info(f"Alternate path successful for step {step.name}")
                        return result
                        
                elif strategy == HealingStrategy.ESCALATE:
                    # Escalate to human operator
                    await self.escalate_error(healing_context)
                    self.state = WorkflowState.ESCALATED
                    raise Exception(f"Error escalated for manual intervention: {error.message}")
                    
            except Exception as e:
                logger.error(f"Healing strategy {strategy.value} failed: {e}")
                continue
                
        return None
        
    async def save_checkpoint(self, step_index: int):
        """Save workflow state checkpoint"""
        checkpoint_file = self.checkpoint_path / f"checkpoint_{step_index}.json"
        
        checkpoint_data = {
            "workflow_id": self.workflow_id,
            "step_index": step_index,
            "timestamp": datetime.now().isoformat(),
            "context": self.context,
            "state": self.state.value
        }
        
        with open(checkpoint_file, 'w') as f:
            json.dump(checkpoint_data, f, indent=2)
            
    async def load_checkpoint(self, step_index: int) -> Optional[Dict[str, Any]]:
        """Load workflow state from checkpoint"""
        checkpoint_file = self.checkpoint_path / f"checkpoint_{step_index}.json"
        
        if checkpoint_file.exists():
            with open(checkpoint_file, 'r') as f:
                data = json.load(f)
                return data.get("context", {})
                
        return None
        
    async def escalate_error(self, healing_context: HealingContext):
        """Escalate error for manual intervention"""
        escalation_file = Path("/Users/nguythe/AiCan_2.0/data/workflows/escalations") / f"{self.workflow_id}_escalation.json"
        escalation_file.parent.mkdir(parents=True, exist_ok=True)
        
        escalation_data = {
            "workflow_id": self.workflow_id,
            "timestamp": datetime.now().isoformat(),
            "error": {
                "type": healing_context.error.error_type,
                "message": healing_context.error.message,
                "step": healing_context.error.step_name,
                "retry_count": healing_context.error.retry_count
            },
            "context": self.context,
            "healing_attempts": len(self.healing_history)
        }
        
        with open(escalation_file, 'w') as f:
            json.dump(escalation_data, f, indent=2)
            
        logger.warning(f"Error escalated to file: {escalation_file}")


class WorkflowMonitor:
    """Monitors running workflows and triggers healing when needed"""
    
    def __init__(self):
        self.active_workflows: Dict[str, SelfHealingWorkflow] = {}
        self.metrics: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "total_runs": 0,
            "successful_runs": 0,
            "failed_runs": 0,
            "healed_runs": 0,
            "avg_healing_time": 0
        })
        self.monitoring = False
        
    async def register_workflow(self, workflow: SelfHealingWorkflow):
        """Register a workflow for monitoring"""
        self.active_workflows[workflow.workflow_id] = workflow
        logger.info(f"Registered workflow {workflow.workflow_id} for monitoring")
        
    async def start_monitoring(self):
        """Start continuous workflow monitoring"""
        self.monitoring = True
        logger.info("Workflow monitor started")
        
        while self.monitoring:
            try:
                # Check all active workflows
                for workflow_id, workflow in list(self.active_workflows.items()):
                    await self.check_workflow_health(workflow)
                    
                # Update metrics
                await self.update_metrics()
                
                # Save metrics report
                await self.save_metrics_report()
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"Error in workflow monitoring: {e}")
                
    async def check_workflow_health(self, workflow: SelfHealingWorkflow):
        """Check health of a specific workflow"""
        if workflow.state == WorkflowState.FAILED:
            # Attempt automatic recovery
            logger.warning(f"Workflow {workflow.workflow_id} is in failed state, attempting recovery")
            
            # Check if there are checkpoints
            checkpoints = list(workflow.checkpoint_path.glob("checkpoint_*.json"))
            if checkpoints:
                latest_checkpoint = max(checkpoints, key=lambda p: p.stat().st_mtime)
                # Could implement automatic restart from checkpoint here
                
        elif workflow.state == WorkflowState.ESCALATED:
            # Check escalation timeout
            escalation_file = Path(f"/Users/nguythe/AiCan_2.0/data/workflows/escalations/{workflow.workflow_id}_escalation.json")
            if escalation_file.exists():
                # Check if escalation is too old
                age = time.time() - escalation_file.stat().st_mtime
                if age > 3600:  # 1 hour timeout
                    logger.warning(f"Escalation for {workflow.workflow_id} timed out")
                    
    async def update_metrics(self):
        """Update workflow metrics"""
        for workflow_id, workflow in self.active_workflows.items():
            metrics = self.metrics[workflow_id]
            
            if workflow.state == WorkflowState.COMPLETED:
                metrics["successful_runs"] += 1
            elif workflow.state == WorkflowState.FAILED:
                metrics["failed_runs"] += 1
            elif workflow.state == WorkflowState.RECOVERED:
                metrics["healed_runs"] += 1
                
            metrics["total_runs"] = (
                metrics["successful_runs"] + 
                metrics["failed_runs"] + 
                metrics["healed_runs"]
            )
            
    async def save_metrics_report(self):
        """Save workflow metrics report"""
        report_file = Path("/Users/nguythe/AiCan_2.0/data/workflows/metrics_report.json")
        
        report_data = {
            "timestamp": datetime.now().isoformat(),
            "active_workflows": len(self.active_workflows),
            "workflow_metrics": dict(self.metrics)
        }
        
        with open(report_file, 'w') as f:
            json.dump(report_data, f, indent=2)


# Example self-healing workflow implementations
class DataProcessingWorkflow(SelfHealingWorkflow):
    """Example data processing workflow with self-healing"""
    
    def __init__(self):
        super().__init__("data_processing")
        
        # Define workflow steps
        self.add_step(WorkflowStep(
            name="load_data",
            function=self.load_data_step,
            retry_limit=3,
            healing_strategies=[HealingStrategy.RETRY, HealingStrategy.ALTERNATE_PATH],
            alternate_function=self.load_data_from_cache
        ))
        
        self.add_step(WorkflowStep(
            name="validate_data",
            function=self.validate_data_step,
            retry_limit=2,
            healing_strategies=[HealingStrategy.RETRY, HealingStrategy.SKIP]
        ))
        
        self.add_step(WorkflowStep(
            name="process_data",
            function=self.process_data_step,
            retry_limit=3,
            healing_strategies=[HealingStrategy.RETRY, HealingStrategy.ROLLBACK],
            rollback_function=self.rollback_processing
        ))
        
    async def load_data_step(self, context: Dict[str, Any]) -> Any:
        """Load data from source"""
        # Simulated data loading
        return {"data": "sample_data"}
        
    async def load_data_from_cache(self, context: Dict[str, Any]) -> Any:
        """Alternative: Load data from cache"""
        logger.info("Loading data from cache as fallback")
        return {"data": "cached_data"}
        
    async def validate_data_step(self, context: Dict[str, Any]) -> bool:
        """Validate loaded data"""
        data = context.get("load_data_result", {})
        return data.get("data") is not None
        
    async def process_data_step(self, context: Dict[str, Any]) -> Any:
        """Process the data"""
        data = context.get("load_data_result", {})
        # Simulated processing
        return {"processed": True, "result": f"Processed: {data}"}
        
    async def rollback_processing(self, context: Dict[str, Any]):
        """Rollback processing changes"""
        logger.info("Rolling back data processing")
        context["rollback_executed"] = True


# Global workflow monitor instance
workflow_monitor = WorkflowMonitor()


async def initialize_self_healing_workflows():
    """Initialize the self-healing workflow system"""
    await workflow_monitor.start_monitoring()
    logger.info("Self-healing workflow system initialized")