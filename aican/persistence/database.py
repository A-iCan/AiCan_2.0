"""
Database Management for MergeProof Persistence

Handles database initialization, session management, and connection pooling
for SQLAlchemy ORM models. Supports SQLite for development and PostgreSQL for production.
"""

import os
from typing import Optional
from contextlib import contextmanager
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool, QueuePool
from aican.persistence.models import Base

# Global session factory
_SessionLocal = None
_engine = None


def get_database_url() -> str:
    """Get database URL from environment or use SQLite default"""
    # Check for PostgreSQL URL first (production)
    postgres_url = os.environ.get("DATABASE_URL")
    if postgres_url:
        # Convert postgres:// to postgresql:// for SQLAlchemy 1.4+
        if postgres_url.startswith("postgres://"):
            postgres_url = postgres_url.replace("postgres://", "postgresql://", 1)
        return postgres_url
    
    # Fall back to SQLite (development)
    db_path = os.environ.get("MERGEPROOF_DB_PATH", "/tmp/mergeproof.db")
    return f"sqlite:///{db_path}"


def init_db(database_url: Optional[str] = None) -> None:
    """Initialize database and create all tables"""
    global _engine, _SessionLocal
    
    if database_url is None:
        database_url = get_database_url()
    
    # Create engine with appropriate pool settings
    if database_url.startswith("sqlite"):
        # SQLite: use NullPool to avoid threading issues in development
        _engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            poolclass=NullPool,
        )
        # Enable foreign keys for SQLite
        @event.listens_for(_engine, "connect")
        def set_sqlite_pragma(dbapi_conn, connection_record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    else:
        # PostgreSQL: use QueuePool for connection pooling
        _engine = create_engine(
            database_url,
            poolclass=QueuePool,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
        )
    
    # Create session factory
    _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
    
    # Create all tables
    Base.metadata.create_all(bind=_engine)


def get_session() -> Session:
    """Get a new database session"""
    global _SessionLocal
    
    if _SessionLocal is None:
        init_db()
    
    return _SessionLocal()


@contextmanager
def get_session_context():
    """Context manager for database sessions with automatic cleanup"""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


class DatabaseManager:
    """Manager class for database operations"""
    
    def __init__(self, database_url: Optional[str] = None):
        """Initialize database manager"""
        self.database_url = database_url or get_database_url()
        self.engine = None
        self.SessionLocal = None
        self.init_db()
    
    def init_db(self) -> None:
        """Initialize the database"""
        if self.database_url.startswith("sqlite"):
            self.engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False},
                poolclass=NullPool,
            )
            @event.listens_for(self.engine, "connect")
            def set_sqlite_pragma(dbapi_conn, connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
        else:
            self.engine = create_engine(
                self.database_url,
                poolclass=QueuePool,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
            )
        
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self) -> Session:
        """Get a new database session"""
        return self.SessionLocal()
    
    @contextmanager
    def get_session_context(self):
        """Context manager for database sessions"""
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def drop_all(self) -> None:
        """Drop all tables (use with caution!)"""
        Base.metadata.drop_all(bind=self.engine)
    
    def get_engine(self):
        """Get the SQLAlchemy engine"""
        return self.engine


# Global database manager instance
_db_manager = None


def get_db_manager() -> DatabaseManager:
    """Get global database manager instance"""
    global _db_manager
    
    if _db_manager is None:
        _db_manager = DatabaseManager()
    
    return _db_manager
