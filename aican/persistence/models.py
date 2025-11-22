"""
SQLAlchemy ORM Models for MergeProof Persistence

Provides database models for storing evaluation results, customer information,
and evaluation metrics with full relational support.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, JSON, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()


class Customer(Base):
    """Customer model for managing API keys and subscription information"""
    __tablename__ = "customers"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    api_key = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    plan = Column(String(50), default="standard", nullable=False)
    monthly_allocation = Column(Integer, default=10000000)  # 10M tokens
    usage_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    evaluations = relationship("Evaluation", back_populates="customer", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "api_key": self.api_key,
            "name": self.name,
            "email": self.email,
            "plan": self.plan,
            "usage_count": self.usage_count,
            "created_at": self.created_at.isoformat(),
        }


class Evaluation(Base):
    """Evaluation model for storing code evaluation requests and results"""
    __tablename__ = "evaluations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String(36), ForeignKey("customers.id"), nullable=False, index=True)
    code = Column(Text, nullable=False)
    language = Column(String(50), nullable=False, index=True)
    overall_score = Column(Float, nullable=False)
    status = Column(String(50), default="completed", index=True)
    criteria = Column(JSON, nullable=True)
    context = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    customer = relationship("Customer", back_populates="evaluations")
    result = relationship("EvaluationResult", uselist=False, back_populates="evaluation", cascade="all, delete-orphan")
    metrics = relationship("EvaluationMetric", back_populates="evaluation", cascade="all, delete-orphan")

    # Indices for common queries
    __table_args__ = (
        Index("idx_customer_created", "customer_id", "created_at"),
        Index("idx_language_status", "language", "status"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "code": self.code[:500] if self.code else None,
            "language": self.language,
            "overall_score": self.overall_score,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "result": self.result.to_dict() if self.result else None,
            "metrics": [m.to_dict() for m in self.metrics],
        }


class EvaluationResult(Base):
    """Evaluation result model for storing detailed evaluation metrics and recommendations"""
    __tablename__ = "evaluation_results"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    evaluation_id = Column(String(36), ForeignKey("evaluations.id"), nullable=False, unique=True, index=True)
    metrics = Column(JSON, nullable=False)
    issues = Column(JSON, nullable=False)
    recommendations = Column(JSON, nullable=False)
    execution_time_ms = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    evaluation = relationship("Evaluation", back_populates="result")

    def to_dict(self):
        return {
            "id": self.id,
            "evaluation_id": self.evaluation_id,
            "metrics": self.metrics,
            "issues": self.issues,
            "recommendations": self.recommendations,
            "execution_time_ms": self.execution_time_ms,
            "created_at": self.created_at.isoformat(),
        }


class EvaluationMetric(Base):
    """Individual metric for an evaluation"""
    __tablename__ = "evaluation_metrics"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    evaluation_id = Column(String(36), ForeignKey("evaluations.id"), nullable=False, index=True)
    metric_name = Column(String(255), nullable=False)
    metric_value = Column(Float, nullable=False)
    threshold = Column(Float, nullable=True)
    status = Column(String(50), nullable=True)  # pass, fail, warning
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    evaluation = relationship("Evaluation", back_populates="metrics")

    # Indices for common queries
    __table_args__ = (
        Index("idx_evaluation_metric_name", "evaluation_id", "metric_name"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "evaluation_id": self.evaluation_id,
            "metric_name": self.metric_name,
            "metric_value": self.metric_value,
            "threshold": self.threshold,
            "status": self.status,
        }
