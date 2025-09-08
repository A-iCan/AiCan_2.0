#!/usr/bin/env python3
"""
Simple FastAPI service to expose the Notion Integration Agent via HTTP.
This service wraps the AiCan NotionIntegrationAgent so it can be triggered
externally (e.g. from an n8n workflow) with a JSON payload.
"""

import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from aican.agents.notion_integration_agent import create_notion_integration_agent
from aican.state.models import (
    TaskPriority,
    TaskStatus,
    add_task_to_state,
    create_initial_state,
)

app = FastAPI(title="AiCan Notion Integration Service")

# Instantiate the agent once at startup
agent = create_notion_integration_agent()


class IntegrationRequest(BaseModel):
    description: str
    llm_provider: Optional[str] = None
    operation_type: Optional[str] = None
    tools_required: Optional[List[str]] = None
    priority: Optional[int] = 5


@app.post("/notion/integrate")
async def notion_integrate(req: IntegrationRequest):
    """Endpoint to trigger the Notion Integration Agent.
    Accepts a JSON payload describing the content to process and optional
    metadata. Returns the agent's response.
    """
    # Create an initial state for the workflow
    state = create_initial_state(
        workflow_id=f"notion_workflow_{uuid.uuid4().hex}",
        initial_task=req.description,
    )

    # Build a task and add to the state
    task = {
        "id": f"task_{uuid.uuid4().hex}",
        "description": req.description,
        "priority": TaskPriority.MEDIUM,
        "status": TaskStatus.PENDING,
        "assigned_to": None,
        "dependencies": [],
        "artifacts": [],
        "metrics": {},
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
        "error_log": [],
    }

    # Add the task to the state (TypedDict requires ignoring type for mypy)
    state = add_task_to_state(state, task)  # type: ignore

    try:
        # Execute the agent asynchronously
        result = await agent.execute(state)  # type: ignore
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
