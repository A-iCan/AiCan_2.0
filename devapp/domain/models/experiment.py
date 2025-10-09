"""
DevAge Models: Experiments
Session: AUTONOMOUS_MVP_20251001T171800Z
SOLID: Single Responsibility - H0M experiment data model
"""

from sqlalchemy import Column, String, Text, TIMESTAMP, ForeignKey, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from mvp.shared.database.base import Base


class Experiment(Base):
    """
    Experiment Model

    Represents an H0M protocol experiment with hypothesis testing.
    Each experiment tests one variable change with control/treatment comparison.
    """
    __tablename__ = "experiments"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Experiment identity
    experiment_id = Column(String(255), unique=True, nullable=False)  # H0M_{type}_{timestamp}

    # Hypothesis
    hypothesis = Column(Text, nullable=False)
    methodology = Column(String(100), nullable=False)  # H0M, A/B, canary, etc.

    # Status tracking
    status = Column(String(50), default='pending', nullable=False)

    # Configurations
    control_config = Column(JSON, nullable=True)
    treatment_config = Column(JSON, nullable=True)

    # Results
    result = Column(JSON, nullable=True)
    decision = Column(String(50), nullable=True)  # PASS, ROLLBACK, FAIL

    # Timestamps
    created_at = Column(TIMESTAMP, default=func.current_timestamp(), nullable=False)
    started_at = Column(TIMESTAMP, nullable=True)
    completed_at = Column(TIMESTAMP, nullable=True)

    # Foreign key to agent (who created experiment)
    created_by_agent = Column(
        UUID(as_uuid=True),
        ForeignKey('agents.id'),
        nullable=True
    )

    # Relationships
    # agent = relationship("Agent", backref="experiments")
    # metrics = relationship("Metric", backref="experiment")

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'rollback', 'failed')",
            name='valid_exp_status'
        ),
        CheckConstraint(
            "decision IS NULL OR decision IN ('PASS', 'ROLLBACK', 'FAIL')",
            name='valid_decision'
        ),
        Index('idx_experiments_status', 'status'),
        Index('idx_experiments_created_at', 'created_at', postgresql_ops={'created_at': 'DESC'}),
        Index('idx_experiments_decision', 'decision'),
    )

    def __repr__(self) -> str:
        return f"<Experiment(id={self.id}, experiment_id='{self.experiment_id}', status='{self.status}')>"

    def to_dict(self) -> dict:
        """Convert model to dictionary for JSON serialization."""
        return {
            'id': str(self.id),
            'experiment_id': self.experiment_id,
            'hypothesis': self.hypothesis,
            'methodology': self.methodology,
            'status': self.status,
            'control_config': self.control_config,
            'treatment_config': self.treatment_config,
            'result': self.result,
            'decision': self.decision,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'created_by_agent': str(self.created_by_agent) if self.created_by_agent else None
        }
