"""
DevAge API: Agent Orchestration Endpoints
Session: AUTONOMOUS_MVP_20251001T171800Z
SOLID: Single Responsibility, Dependency Injection
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from uuid import UUID
from datetime import datetime

from mvp.shared.database.base import get_db
from mvp.devage.models.agent import Agent

router = APIRouter()


# Pydantic models
class AgentStatus(BaseModel):
    id: str
    name: str
    role: str
    description: Optional[str] = None
    status: str
    last_heartbeat: Optional[str] = None
    config: dict = {}
    capabilities: list = []
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class AgentHeartbeat(BaseModel):
    agent_id: UUID


@router.get("/agents/status", response_model=List[AgentStatus])
async def get_agents_status(db: Session = Depends(get_db)):
    """
    Get status of all agents in the system.

    Returns current state of P1, T1, T2, T5, T6 agents including:
    - Current status (idle, active, stopped, failed)
    - Last heartbeat timestamp
    - Agent capabilities
    """
    agents = db.query(Agent).all()
    return [agent.to_dict() for agent in agents]


@router.get("/agents/{agent_id}", response_model=AgentStatus)
async def get_agent(agent_id: UUID, db: Session = Depends(get_db)):
    """Get detailed status of a specific agent."""
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found"
        )
    return agent.to_dict()


@router.post("/agents/{agent_id}/heartbeat")
async def agent_heartbeat(agent_id: UUID, db: Session = Depends(get_db)):
    """
    Update agent heartbeat timestamp.

    Agents should call this endpoint periodically to indicate they're alive.
    """
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found"
        )

    agent.last_heartbeat = datetime.utcnow()
    agent.status = 'active'
    db.commit()

    return {
        "agent_id": str(agent.id),
        "status": "heartbeat_received",
        "timestamp": agent.last_heartbeat.isoformat()
    }


@router.post("/agents/{agent_id}/stop")
async def stop_agent(agent_id: UUID, db: Session = Depends(get_db)):
    """Stop a running agent."""
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {agent_id} not found"
        )

    agent.status = 'stopped'
    db.commit()

    return {
        "agent_id": str(agent.id),
        "status": "stopped",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/agents/orchestrate")
async def orchestrate_agents(db: Session = Depends(get_db)):
    """
    Start agent orchestration workflow.

    Triggers the multi-agent system to begin coordinated operation:
    - P1: Master orchestrator
    - T1: Metrics collector and validator
    - T2: Target system simulator
    - T5: Research and hypothesis generation
    - T6: Safe execution of approved changes
    """
    # Get all agents
    agents = db.query(Agent).all()

    # Update all to active status
    for agent in agents:
        agent.status = 'active'
        agent.last_heartbeat = datetime.utcnow()

    db.commit()

    return {
        "status": "orchestration_started",
        "agents_activated": len(agents),
        "agents": [
            {
                "id": str(agent.id),
                "name": agent.name,
                "role": agent.role
            }
            for agent in agents
        ],
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/agents/stop")
async def stop_all_agents(db: Session = Depends(get_db)):
    """Stop all running agents."""
    agents = db.query(Agent).all()

    for agent in agents:
        agent.status = 'stopped'

    db.commit()

    return {
        "status": "all_agents_stopped",
        "count": len(agents),
        "timestamp": datetime.utcnow().isoformat()
    }
