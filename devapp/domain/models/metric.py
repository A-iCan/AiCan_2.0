"""
DevAge Models: Metrics
Session: AUTONOMOUS_MVP_20251001T171800Z
SOLID: Single Responsibility - Golden Signals metrics data model
Research: Google SRE (latency, errors, traffic, saturation)
"""

from sqlalchemy import Column, String, Float, Integer, TIMESTAMP, ForeignKey, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from mvp.shared.database.base import Base


class Metric(Base):
    """
    Metric Model

    Represents Golden Signals metrics (Google SRE framework).
    Metrics include: latency_p95, error_rate, throughput, saturation_cpu
    """
    __tablename__ = "metrics"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Foreign key to experiment
    experiment_id = Column(
        String(255),
        ForeignKey('experiments.experiment_id', ondelete='CASCADE'),
        nullable=True
    )

    # Experiment phase
    phase = Column(String(50), nullable=True)  # baseline, control, treatment, validation

    # Timestamp
    timestamp = Column(TIMESTAMP, default=func.current_timestamp(), nullable=False)

    # Golden Signals (Google SRE)
    latency_p95_ms = Column(Float, nullable=True)
    latency_avg_ms = Column(Float, nullable=True)
    error_rate = Column(Float, nullable=True)  # 0.0 to 1.0
    throughput_rps = Column(Float, nullable=True)
    saturation_cpu = Column(Float, nullable=True)  # 0.0 to 1.0

    # Additional metrics
    extra_data = Column(JSON, default={}, nullable=False)  # Renamed from metadata (reserved)
    sample_count = Column(Integer, default=1, nullable=False)

    # Relationships
    # experiment = relationship("Experiment", backref="metrics")

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "error_rate >= 0 AND error_rate <= 1",
            name='valid_error_rate'
        ),
        CheckConstraint(
            "saturation_cpu >= 0 AND saturation_cpu <= 1",
            name='valid_saturation'
        ),
        CheckConstraint(
            "phase IN ('baseline', 'control', 'treatment', 'validation')",
            name='valid_phase'
        ),
        Index('idx_metrics_experiment', 'experiment_id'),
        Index('idx_metrics_phase', 'phase'),
        Index('idx_metrics_timestamp', 'timestamp', postgresql_ops={'timestamp': 'DESC'}),
    )

    def __repr__(self) -> str:
        return f"<Metric(id={self.id}, experiment_id='{self.experiment_id}', phase='{self.phase}')>"

    def to_dict(self) -> dict:
        """Convert model to dictionary for JSON serialization."""
        return {
            'id': str(self.id),
            'experiment_id': self.experiment_id,
            'phase': self.phase,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'latency_p95_ms': self.latency_p95_ms,
            'latency_avg_ms': self.latency_avg_ms,
            'error_rate': self.error_rate,
            'throughput_rps': self.throughput_rps,
            'saturation_cpu': self.saturation_cpu,
            'extra_data': self.extra_data,
            'sample_count': self.sample_count
        }
