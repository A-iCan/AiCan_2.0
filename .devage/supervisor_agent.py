#!/usr/bin/env python3
"""
Supervisor Agent - Task Monitoring and Failure Recovery
Implements enterprise governance and resilience patterns
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel

app = FastAPI(title="Supervisor Agent", version="1.0.0")

class TaskExecution(BaseModel):
    execution_id: str
    task_id: str
    assigned_agent: str
    status: str = "pending"
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    retry_count: int = 0

class SupervisorMetrics(BaseModel):
    active_executions: int
    completed_executions: int
    failed_executions: int
    avg_execution_time_seconds: float
    error_rate_percent: float
    last_health_check: datetime

# Global state
active_executions: Dict[str, TaskExecution] = {}
execution_history: List[TaskExecution] = []
metrics = SupervisorMetrics(
    active_executions=0,
    completed_executions=0,
    failed_executions=0,
    avg_execution_time_seconds=0.0,
    error_rate_percent=0.0,
    last_health_check=datetime.now()
)

@app.post("/execute")
async def execute_task(task_data: Dict[str, Any], background_tasks: BackgroundTasks):
    """Execute task with monitoring and recovery"""
    execution_id = str(uuid.uuid4())
    
    execution = TaskExecution(
        execution_id=execution_id,
        task_id=task_data.get("task_id", "unknown"),
        assigned_agent=task_data.get("assigned_agent", "unknown"),
        start_time=datetime.now()
    )
    
    active_executions[execution_id] = execution
    
    # Start execution in background
    background_tasks.add_task(monitor_execution, execution_id, task_data)
    
    logger.info(f"🚀 Started execution {execution_id} for task {execution.task_id}")
    return {"execution_id": execution_id, "status": "started"}

@app.get("/status/{execution_id}")
async def get_execution_status(execution_id: str):
    """Get execution status"""
    if execution_id in active_executions:
        return active_executions[execution_id]
    
    # Check history
    for exec in execution_history:
        if exec.execution_id == execution_id:
            return exec
    
    raise HTTPException(status_code=404, detail="Execution not found")

@app.get("/metrics")
async def get_metrics():
    """Get supervisor metrics"""
    update_metrics()
    return metrics

async def monitor_execution(execution_id: str, task_data: Dict[str, Any]):
    """Monitor task execution with failure recovery"""
    execution = active_executions[execution_id]
    max_retries = 3
    timeout_seconds = 300
    
    while execution.retry_count < max_retries:
        try:
            # Simulate task execution
            logger.info(f"📊 Executing {execution.task_id} (attempt {execution.retry_count + 1})")
            
            # Simulate different execution outcomes
            await asyncio.sleep(2)  # Simulate work
            
            # Simulate success (80% success rate)
            if hash(execution_id) % 10 < 8:
                execution.status = "completed"
                execution.end_time = datetime.now()
                execution.result = {
                    "status": "success",
                    "output": f"Task {execution.task_id} completed successfully",
                    "execution_time_seconds": (execution.end_time - execution.start_time).total_seconds()
                }
                logger.info(f"✅ Execution {execution_id} completed successfully")
                break
            else:
                # Simulate failure
                raise Exception(f"Simulated failure for task {execution.task_id}")
                
        except Exception as e:
            execution.retry_count += 1
            execution.error = str(e)
            
            if execution.retry_count < max_retries:
                logger.warning(f"⚠️ Execution {execution_id} failed (attempt {execution.retry_count}), retrying...")
                await asyncio.sleep(5)  # Wait before retry
            else:
                execution.status = "failed"
                execution.end_time = datetime.now()
                logger.error(f"❌ Execution {execution_id} failed after {max_retries} attempts")
                break
    
    # Move to history
    execution_history.append(execution)
    del active_executions[execution_id]
    
    # Update metrics
    update_metrics()

def update_metrics():
    """Update supervisor metrics"""
    global metrics
    
    metrics.active_executions = len(active_executions)
    metrics.completed_executions = len([e for e in execution_history if e.status == "completed"])
    metrics.failed_executions = len([e for e in execution_history if e.status == "failed"])
    
    if execution_history:
        completed = [e for e in execution_history if e.status == "completed" and e.start_time and e.end_time]
        if completed:
            avg_time = sum((e.end_time - e.start_time).total_seconds() for e in completed) / len(completed)
            metrics.avg_execution_time_seconds = avg_time
        
        total_executions = len(execution_history)
        metrics.error_rate_percent = (metrics.failed_executions / total_executions) * 100 if total_executions > 0 else 0.0
    
    metrics.last_health_check = datetime.now()

if __name__ == "__main__":
    import uvicorn
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    uvicorn.run(app, host="localhost", port=8082, log_level="info")
