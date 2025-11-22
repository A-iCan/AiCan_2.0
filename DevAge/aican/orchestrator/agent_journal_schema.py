"""
Agent Journaling Schema - Persistent State for Agent Autonomy

Implements CQRS pattern: Central log is the single source of truth for agent state.
Enables agent recovery, scientific rigor, and zero-regression enforcement.

Critical for:
- Agent autonomy (recovery from failure, progress tracking)
- Scientific method (auditable log of all tests/outcomes)
- Monetization orchestration (track EV, prune low-value work)
"""
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, JSON, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any
import json as json_lib

# Base class for declarative class definitions
Base = declarative_base()


class AgentLog(Base):
    """
    Agent Journal Model - The Source of Truth for Agent State
    
    Every agent action, decision, and outcome is logged here.
    This enables:
    - Agent recovery (read last state on restart)
    - Scientific rigor (auditable trail)
    - Zero regression (track all changes)
    """
    __tablename__ = 'agent_journal'

    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    
    # Agent identification
    agent_id = Column(String(100), nullable=False, index=True)  # TAA_AGENT_001, MERGEPROOF_EVAL, ORCHESTRATOR_001
    experiment_id = Column(String(100), index=True)  # MP-2025-11-001, OS-2025-11-002
    action_type = Column(String(100), nullable=False, index=True)  # HYPOTHESIS_GENERATED, METRIC_COLLECTED, DECISION_PRUNED, EVALUATION_COMPLETE
    
    # Action details (flexible JSON payload)
    action_detail = Column(JSON)  # Raw metric payload, outcome of a check, config, etc.
    
    # Status tracking
    status = Column(String(50), nullable=False, index=True)  # SUCCESS, FAILED, PENDING, ROLLED_BACK
    
    # Critical for Scientific Method/Monetization Orchestration
    monetization_impact = Column(Float)  # Estimated $ value of the action/result (can be negative for costs)
    technical_metric = Column(JSON)  # Structured JSON for key metrics (LCP, precision, recall, HMR, etc.)
    
    # Correlation (links related actions)
    correlation_id = Column(String(100), index=True)  # Links actions (e.g., Lead ID, PR SHA, Run ID)
    parent_log_id = Column(Integer)  # Links to parent action (for action chains)
    
    # Additional context
    notes = Column(Text)  # Human-readable notes/description
    error_message = Column(Text)  # Error details if status=FAILED

    def __repr__(self):
        return (
            f"<AgentLog(id={self.id}, agent='{self.agent_id}', "
            f"action='{self.action_type}', status='{self.status}', "
            f"timestamp='{self.timestamp}')>"
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert log entry to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "agent_id": self.agent_id,
            "experiment_id": self.experiment_id,
            "action_type": self.action_type,
            "action_detail": self.action_detail,
            "status": self.status,
            "monetization_impact": self.monetization_impact,
            "technical_metric": self.technical_metric,
            "correlation_id": self.correlation_id,
            "parent_log_id": self.parent_log_id,
            "notes": self.notes,
            "error_message": self.error_message,
        }


# Database connection management
_engine = None
_Session = None


def init_db(db_path: Optional[str] = None) -> Session:
    """
    Initialize the agent journal database.
    
    Args:
        db_path: Database connection string (default: SQLite in DevAge/monetization/logs/journal/)
        
    Returns:
        SQLAlchemy Session object
    """
    global _engine, _Session
    
    if db_path is None:
        # Default: SQLite database in logs directory
        log_dir = Path("DevAge/monetization/logs/journal")
        log_dir.mkdir(parents=True, exist_ok=True)
        db_path = f"sqlite:///{log_dir}/aican_agent_journal.db"
    
    if _engine is None:
        _engine = create_engine(db_path, echo=False)  # Set echo=True for SQL debugging
        Base.metadata.create_all(_engine)
        _Session = sessionmaker(bind=_engine)
    
    return _Session()


def get_session() -> Session:
    """Get a database session (creates DB if needed)."""
    if _Session is None:
        return init_db()
    return _Session()


def log_agent_action(
    agent_id: str,
    action_type: str,
    status: str = "SUCCESS",
    experiment_id: Optional[str] = None,
    action_detail: Optional[Dict[str, Any]] = None,
    monetization_impact: Optional[float] = None,
    technical_metric: Optional[Dict[str, Any]] = None,
    correlation_id: Optional[str] = None,
    parent_log_id: Optional[int] = None,
    notes: Optional[str] = None,
    error_message: Optional[str] = None,
) -> AgentLog:
    """
    Convenience function to log an agent action.
    
    Args:
        agent_id: ID of the agent (e.g., "MERGEPROOF_EVAL", "TAA_AGENT_001")
        action_type: Type of action (e.g., "METRIC_COLLECTED", "HYPOTHESIS_GENERATED")
        status: SUCCESS, FAILED, PENDING, ROLLED_BACK
        experiment_id: Link to experiment (e.g., "MP-2025-11-001")
        action_detail: Raw payload (dict, will be JSON-serialized)
        monetization_impact: Estimated $ value
        technical_metric: Structured metrics (dict, will be JSON-serialized)
        correlation_id: Links to related actions (PR SHA, Lead ID, etc.)
        parent_log_id: Links to parent action
        notes: Human-readable description
        error_message: Error details if status=FAILED
        
    Returns:
        Created AgentLog entry
    """
    session = get_session()
    
    log_entry = AgentLog(
        agent_id=agent_id,
        action_type=action_type,
        status=status,
        experiment_id=experiment_id,
        action_detail=action_detail,
        monetization_impact=monetization_impact,
        technical_metric=technical_metric,
        correlation_id=correlation_id,
        parent_log_id=parent_log_id,
        notes=notes,
        error_message=error_message,
    )
    
    session.add(log_entry)
    session.commit()
    session.refresh(log_entry)
    
    return log_entry


def get_last_agent_state(agent_id: str, status: str = "SUCCESS") -> Optional[AgentLog]:
    """
    Get the last successful state for an agent (for recovery/autonomy).
    
    Args:
        agent_id: ID of the agent
        status: Filter by status (default: SUCCESS)
        
    Returns:
        Last AgentLog entry or None
    """
    session = get_session()
    return (
        session.query(AgentLog)
        .filter(AgentLog.agent_id == agent_id)
        .filter(AgentLog.status == status)
        .order_by(AgentLog.timestamp.desc())
        .first()
    )


def get_experiment_logs(experiment_id: str) -> list[AgentLog]:
    """
    Get all logs for a specific experiment.
    
    Args:
        experiment_id: Experiment ID (e.g., "MP-2025-11-001")
        
    Returns:
        List of AgentLog entries
    """
    session = get_session()
    return (
        session.query(AgentLog)
        .filter(AgentLog.experiment_id == experiment_id)
        .order_by(AgentLog.timestamp.asc())
        .all()
    )


def get_correlated_logs(correlation_id: str) -> list[AgentLog]:
    """
    Get all logs with the same correlation_id (linked actions).
    
    Args:
        correlation_id: Correlation ID (e.g., PR SHA, Lead ID)
        
    Returns:
        List of AgentLog entries
    """
    session = get_session()
    return (
        session.query(AgentLog)
        .filter(AgentLog.correlation_id == correlation_id)
        .order_by(AgentLog.timestamp.asc())
        .all()
    )

