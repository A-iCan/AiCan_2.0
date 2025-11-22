"""
Database models and initialization for MergeProof SaaS.

v1: PostgreSQL with connection pooling (production)
    - Supports 50+ concurrent connections
    - Automatic connection pooling via QueuePool
    - Fallback to SQLite for local development

Database URL format:
    PostgreSQL: postgresql://user:password@localhost:5432/mergeproof
    SQLite:     sqlite:///./mergeproof_saas.db
"""

import os
from datetime import datetime
from typing import Optional

from sqlalchemy import Column, DateTime, String, Integer, Boolean, Text, create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool, StaticPool

# Database URL (prefer PostgreSQL for production, SQLite for development)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://mergeproof:mergeproof@localhost:5432/mergeproof_saas"
)

# Determine if using SQLite or PostgreSQL
IS_SQLITE = "sqlite" in DATABASE_URL.lower()
IS_POSTGRES = "postgresql" in DATABASE_URL.lower()

# Create engine with appropriate connection pooling
if IS_SQLITE:
    # SQLite: Use StaticPool for file-based database
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # No pooling for SQLite
        echo=False,  # Set to True for SQL debugging
    )
elif IS_POSTGRES:
    # PostgreSQL: Use QueuePool for connection pooling
    engine = create_engine(
        DATABASE_URL,
        poolclass=QueuePool,
        pool_size=20,  # Connections to maintain in pool
        max_overflow=10,  # Additional connections when pool exhausted
        pool_recycle=3600,  # Recycle connections after 1 hour (prevent stale connections)
        pool_pre_ping=True,  # Test connections before using (verify still alive)
        echo=False,  # Set to True for SQL debugging
    )
else:
    # Fallback for other database types
    engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


# ============================================================================
# ORM MODELS
# ============================================================================

class Tenant(Base):
    """
    v0: Single tenant (your own repo).
    v1: Multiple tenants (GitHub org + repo)
    """
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, index=True)  # e.g., "your-org/your-repo"
    api_key = Column(String(255), unique=True, index=True)  # Randomly generated
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    # GitHub integration (v1)
    github_org: Optional[str] = Column(String(255), nullable=True)
    github_repo: Optional[str] = Column(String(255), nullable=True)
    github_webhook_secret: Optional[str] = Column(String(255), nullable=True)

    # Metadata
    description: Optional[str] = Column(Text, nullable=True)
    contact_email: Optional[str] = Column(String(255), nullable=True)


class CiEvaluation(Base):
    """
    Stores the result of each MergeProof evaluation.
    """
    __tablename__ = "ci_evaluations"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, index=True)  # FK to Tenant

    # CI context
    repo_name = Column(String(255), index=True)
    commit_sha = Column(String(40), index=True)
    branch = Column(String(255), nullable=True)
    pull_request_number: Optional[int] = Column(Integer, nullable=True)

    # Evaluation results
    decision = Column(String(50))  # "allow" | "block" | "review"
    confidence = Column(Integer)  # 0-100%

    # Structured signals (JSON string for now, migrate to JSONB in v1)
    signals_json = Column(Text)  # JSON serialized
    recommendations_json = Column(Text)  # JSON serialized

    # Metadata
    evaluation_time_ms = Column(Integer)  # How long the eval took
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Error handling
    error_message: Optional[str] = Column(Text, nullable=True)
    error_type: Optional[str] = Column(String(100), nullable=True)


class ApiLog(Base):
    """
    Audit log for all API calls (for monitoring + compliance).
    """
    __tablename__ = "api_logs"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, index=True)

    # Request
    endpoint = Column(String(255))  # e.g., "/v1/mergeproof/evaluate-ci"
    method = Column(String(10))  # GET, POST, etc.
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6

    # Response
    status_code = Column(Integer)
    response_time_ms = Column(Integer)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    error_message: Optional[str] = Column(Text, nullable=True)


# ============================================================================
# INITIALIZATION
# ============================================================================

def init_db(db_engine=None):
    """Create all tables (idempotent).

    Args:
        db_engine: Optional SQLAlchemy engine. If None, uses the global engine.
    """
    if db_engine is None:
        db_engine = engine
    Base.metadata.create_all(bind=db_engine)


def get_db() -> Session:
    """Dependency injection for FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_tenant(db: Session, name: str, api_key: str, **kwargs) -> Tenant:
    """Create a new tenant."""
    tenant = Tenant(name=name, api_key=api_key, **kwargs)
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


def get_tenant_by_api_key(db: Session, api_key: str) -> Optional[Tenant]:
    """Fetch tenant by API key."""
    return db.query(Tenant).filter(
        Tenant.api_key == api_key,
        Tenant.is_active == True
    ).first()


def log_api_call(
    db: Session,
    tenant_id: int,
    endpoint: str,
    method: str,
    status_code: int,
    response_time_ms: int,
    ip_address: Optional[str] = None,
    error_message: Optional[str] = None,
):
    """Log an API call for audit + monitoring."""
    log = ApiLog(
        tenant_id=tenant_id,
        endpoint=endpoint,
        method=method,
        ip_address=ip_address,
        status_code=status_code,
        response_time_ms=response_time_ms,
        error_message=error_message,
    )
    db.add(log)
    db.commit()


if __name__ == "__main__":
    # Create tables on first run
    init_db()
    print("✅ Database initialized")
