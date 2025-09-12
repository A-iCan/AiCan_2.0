#!/usr/bin/env python3
"""
Planner Agent - Task Decomposition and Workflow Planning
Implements enterprise patterns from Azure AI Foundry and GoalfyMax
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Planner Agent", version="1.0.0")

class TaskRequest(BaseModel):
    task_description: str
    context: Dict[str, Any] = {}
    priority: int = 5
    trace_token: Dict[str, Any] = {}

class SubTask(BaseModel):
    subtask_id: str
    subtask_type: str
    description: str
    assigned_agent: str
    dependencies: List[str] = []
    estimated_duration_seconds: int = 60

class TaskPlan(BaseModel):
    plan_id: str
    original_task: str
    orchestration_mode: str
    subtasks: List[SubTask]
    execution_order: List[str]
    total_estimated_duration: int

@app.post("/plan", response_model=TaskPlan)
async def create_task_plan(request: TaskRequest):
    """Decompose task into executable subtasks"""
    logger.info(f"Planning task: {request.task_description}")
    
    # Generate unique plan ID
    plan_id = str(uuid.uuid4())
    
    # Analyze task and decompose (simplified for demonstration)
    subtasks = await decompose_task(request.task_description, request.context)
    
    # Determine orchestration mode
    orchestration_mode = determine_orchestration_mode(subtasks)
    
    # Create execution order
    execution_order = create_execution_order(subtasks, orchestration_mode)
    
    # Calculate total duration
    total_duration = sum(task.estimated_duration_seconds for task in subtasks)
    
    plan = TaskPlan(
        plan_id=plan_id,
        original_task=request.task_description,
        orchestration_mode=orchestration_mode,
        subtasks=subtasks,
        execution_order=execution_order,
        total_estimated_duration=total_duration
    )
    
    logger.info(f"✅ Task plan created: {plan_id} with {len(subtasks)} subtasks")
    return plan

async def decompose_task(task_description: str, context: Dict[str, Any]) -> List[SubTask]:
    """Decompose high-level task into specific subtasks"""
    subtasks = []
    
    # Example decomposition logic
    if "code" in task_description.lower():
        subtasks.append(SubTask(
            subtask_id=str(uuid.uuid4()),
            subtask_type="code_analysis",
            description="Analyze existing code structure",
            assigned_agent="code_worker",
            estimated_duration_seconds=120
        ))
        subtasks.append(SubTask(
            subtask_id=str(uuid.uuid4()),
            subtask_type="code_generation", 
            description="Generate new code following SOLID principles",
            assigned_agent="code_worker",
            dependencies=[subtasks[0].subtask_id],
            estimated_duration_seconds=300
        ))
    
    if "data" in task_description.lower():
        subtasks.append(SubTask(
            subtask_id=str(uuid.uuid4()),
            subtask_type="data_fetch",
            description="Fetch required data from sources",
            assigned_agent="data_worker",
            estimated_duration_seconds=90
        ))
    
    if "search" in task_description.lower():
        subtasks.append(SubTask(
            subtask_id=str(uuid.uuid4()),
            subtask_type="information_search",
            description="Search for relevant information",
            assigned_agent="search_worker", 
            estimated_duration_seconds=60
        ))
    
    return subtasks

def determine_orchestration_mode(subtasks: List[SubTask]) -> str:
    """Determine optimal orchestration mode based on subtasks"""
    # Check for dependencies
    has_dependencies = any(task.dependencies for task in subtasks)
    
    if has_dependencies:
        return "sequential"
    elif len(subtasks) > 1:
        return "concurrent"
    else:
        return "sequential"

def create_execution_order(subtasks: List[SubTask], mode: str) -> List[str]:
    """Create execution order based on dependencies and mode"""
    if mode == "concurrent":
        return [task.subtask_id for task in subtasks]
    else:
        # Sort by dependencies for sequential execution
        ordered = []
        remaining = subtasks.copy()
        
        while remaining:
            for task in remaining:
                if not task.dependencies or all(dep in ordered for dep in task.dependencies):
                    ordered.append(task.subtask_id)
                    remaining.remove(task)
                    break
        
        return ordered

if __name__ == "__main__":
    import uvicorn
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    uvicorn.run(app, host="localhost", port=8081, log_level="info")
