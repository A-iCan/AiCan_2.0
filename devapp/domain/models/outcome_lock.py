"""
DevAge Models: Outcome Locks
Session: AUTONOMOUS_MVP_20251001T171800Z
SOLID: Single Responsibility - Immutable experiment outcomes
Research: S²3G JSON metadata format, TOC (Truth Over Claims)
"""

from sqlalchemy import Column, String, TIMESTAMP, ForeignKey, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import JSON
from sqlalchemy.sql import func
import uuid

from mvp.shared.database.base import Base


class OutcomeLock(Base):
    """
    Outcome Lock Model

    Represents an immutable record of an experiment's outcome.
    Follows S²3G JSON metadata format with full reproducibility data.
    RESTRICT on delete ensures locks are never lost.
    """
    __tablename__ = "outcome_locks"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Foreign key to experiment (RESTRICT prevents deletion)
    experiment_id = Column(
        String(255),
        ForeignKey('experiments.experiment_id', ondelete='RESTRICT'),
        unique=True,
        nullable=False
    )

    # Decision
    decision = Column(String(50), nullable=False)

    # Complete outcome data (S²3G JSON format)
    outcome_data = Column(JSON, nullable=False)

    # Reproducibility data
    file_path = Column(String(500), nullable=True)
    git_commit = Column(String(100), nullable=True)
    environment = Column(JSON, default={}, nullable=False)  # Platform, Python version, etc.
    research_alignment = Column(JSON, default={}, nullable=False)

    # Immutability timestamps
    created_at = Column(TIMESTAMP, default=func.current_timestamp(), nullable=False)
    locked_at = Column(TIMESTAMP, default=func.current_timestamp(), nullable=False)

    # Relationships
    # experiment = relationship("Experiment", backref="outcome_lock", uselist=False)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "decision IN ('PASS', 'ROLLBACK', 'FAIL')",
            name='valid_outcome_decision'
        ),
        Index('idx_outcome_locks_decision', 'decision'),
        Index('idx_outcome_locks_created_at', 'created_at', postgresql_ops={'created_at': 'DESC'}),
    )

    def __repr__(self) -> str:
        return f"<OutcomeLock(id={self.id}, experiment_id='{self.experiment_id}', decision='{self.decision}')>"

    def to_dict(self) -> dict:
        """Convert model to dictionary for JSON serialization."""
        return {
            'id': str(self.id),
            'experiment_id': self.experiment_id,
            'decision': self.decision,
            'outcome_data': self.outcome_data,
            'file_path': self.file_path,
            'git_commit': self.git_commit,
            'environment': self.environment,
            'research_alignment': self.research_alignment,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'locked_at': self.locked_at.isoformat() if self.locked_at else None
        }
