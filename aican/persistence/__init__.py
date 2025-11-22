"""
MergeProof Persistence Layer

Provides SQLAlchemy ORM models and database management for MergeProof evaluation results.
Supports SQLite for development and PostgreSQL for production.
"""

from aican.persistence.models import (
    Base,
    Evaluation,
    EvaluationResult,
    Customer,
    EvaluationMetric,
)
from aican.persistence.database import (
    DatabaseManager,
    get_session,
    init_db,
    get_db_manager,
    get_database_url,
    get_session_context,
)

__all__ = [
    "Base",
    "Evaluation",
    "EvaluationResult",
    "Customer",
    "EvaluationMetric",
    "DatabaseManager",
    "get_session",
    "init_db",
    "get_db_manager",
    "get_database_url",
    "get_session_context",
]
