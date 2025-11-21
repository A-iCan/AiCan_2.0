"""
Database Connector Utility

Provides centralized database connection management for agent journaling.
Simplifies database access across all agent scripts.
"""
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

# Import the journal schema
from aican.orchestrator.agent_journal_schema import (
    init_db,
    get_session,
    AgentLog,
    log_agent_action,
    get_last_agent_state,
    get_experiment_logs,
    get_correlated_logs,
)


def get_db_path() -> str:
    """
    Get the default database path.
    
    Returns:
        SQLite database path string
    """
    log_dir = Path("DevAge/monetization/logs/journal")
    log_dir.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{log_dir}/aican_agent_journal.db"


def ensure_db_initialized(db_path: Optional[str] = None) -> Session:
    """
    Ensure database is initialized and return a session.
    
    Args:
        db_path: Optional custom database path
        
    Returns:
        SQLAlchemy Session
    """
    if db_path is None:
        db_path = get_db_path()
    
    return init_db(db_path)


# Re-export for convenience
__all__ = [
    "init_db",
    "get_session",
    "AgentLog",
    "log_agent_action",
    "get_last_agent_state",
    "get_experiment_logs",
    "get_correlated_logs",
    "get_db_path",
    "ensure_db_initialized",
]

