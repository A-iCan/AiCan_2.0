"""
DevAge Models: Agents
Session: AUTONOMOUS_MVP_20251001T171800Z
SOLID: Single Responsibility - Agent lifecycle data model
"""

from sqlalchemy import Column, String, Text, TIMESTAMP, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import JSON
from sqlalchemy.sql import func
import uuid

from mvp.shared.database.base import Base


class Agent(Base):
    """
    Agent Model

    Represents an autonomous agent in the DevAge multi-agent system.
    Agents include: P1 (orchestrator), T1 (validator), T2 (simulator),
    T5 (research), T6 (execution)
    """
    __tablename__ = "agents"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Agent identity
    name = Column(String(100), nullable=False, unique=True)
    role = Column(String(50), nullable=False)  # P1, T1, T2, T5, T6
    description = Column(Text, nullable=True)

    # Agent state
    status = Column(String(50), default='idle', nullable=False)
    last_heartbeat = Column(TIMESTAMP, nullable=True)

    # Configuration
    config = Column(JSON, default={}, nullable=False)
    capabilities = Column(JSON, default=[], nullable=False)

    # Timestamps
    created_at = Column(TIMESTAMP, default=func.current_timestamp(), nullable=False)
    updated_at = Column(TIMESTAMP, default=func.current_timestamp(), nullable=False)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "role IN ('P1', 'T1', 'T2', 'T5', 'T6')",
            name='valid_role'
        ),
        CheckConstraint(
            "status IN ('idle', 'active', 'stopped', 'failed')",
            name='valid_agent_status'
        ),
        Index('idx_agents_role', 'role'),
        Index('idx_agents_status', 'status'),
        Index('idx_agents_heartbeat', 'last_heartbeat', postgresql_ops={'last_heartbeat': 'DESC'}),
    )

    def __repr__(self) -> str:
        return f"<Agent(id={self.id}, name='{self.name}', role='{self.role}', status='{self.status}')>"

    def to_dict(self) -> dict:
        """Convert model to dictionary for JSON serialization."""
        return {
            'id': str(self.id),
            'name': self.name,
            'role': self.role,
            'description': self.description,
            'status': self.status,
            'last_heartbeat': self.last_heartbeat.isoformat() if self.last_heartbeat else None,
            'config': self.config,
            'capabilities': self.capabilities,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
