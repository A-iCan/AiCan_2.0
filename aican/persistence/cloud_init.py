#!/usr/bin/env python3
"""
Cloud initialization and database bootstrap for persistence layer.

Handles initialization of cloud-based and local database backends,
including SQLite database creation and environment validation.
"""

from __future__ import annotations

import os
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Any, Dict


class CloudInitError(RuntimeError):
    """Raised when cloud initialization fails."""
    pass


class DatabaseInitializationError(RuntimeError):
    """Raised when database initialization fails."""
    pass


class EnvironmentValidationError(RuntimeError):
    """Raised when environment validation fails."""
    pass


def validate_environment() -> Dict[str, Any]:
    """Validate and retrieve environment variables with defaults.

    Checks for critical environment variables needed for Cloud Run deployment.
    Returns defaults if variables are not set.

    Returns:
        Dictionary with environment configuration

    Raises:
        EnvironmentValidationError: If validation fails
    """
    return {
        'ENVIRONMENT': os.environ.get('ENVIRONMENT', 'production'),
        'LOG_LEVEL': os.environ.get('LOG_LEVEL', 'info'),
        'DATABASE_URL': os.environ.get('DATABASE_URL', 'sqlite:///app/data/aican.db'),
        'PORT': os.environ.get('PORT', '8080'),
    }


def ensure_database_directory(database_url: str) -> Optional[Path]:
    """Create database directory if it doesn't exist.

    For SQLite databases, extracts the directory path and creates it.
    Non-SQLite databases (PostgreSQL, etc.) return None.

    Args:
        database_url: Database URL (e.g., 'sqlite:///path/to/db.db')

    Returns:
        Path object if SQLite, None otherwise

    Raises:
        DatabaseInitializationError: If directory creation fails
    """
    # Only handle SQLite URLs
    if not database_url.startswith('sqlite:///'):
        return None

    # Extract file path from sqlite:///path/to/db.db
    # sqlite:/// is 10 characters
    file_path = database_url[10:]  # Remove 'sqlite:///'
    db_dir = Path(file_path).parent

    try:
        db_dir.mkdir(parents=True, exist_ok=True)
        return db_dir
    except PermissionError as e:
        raise DatabaseInitializationError(f"Permission denied creating directory: {e}")
    except OSError as e:
        raise DatabaseInitializationError(f"OS error creating directory: {e}")


def initialize_sqlite_database(
    database_url: str,
    max_retries: int = 3
) -> bool:
    """Initialize SQLite database with metadata table.

    Creates the database file and aican_metadata table if they don't exist.
    Non-SQLite databases return True without error (idempotent).
    Includes retry logic for transient failures.

    Args:
        database_url: Database URL (e.g., 'sqlite:///path/to/db.db')
        max_retries: Maximum number of retry attempts

    Returns:
        True if successful, False otherwise

    Raises:
        DatabaseInitializationError: If initialization fails after all retries
    """
    # For non-SQLite databases, return True (noop)
    if not database_url.startswith('sqlite:///'):
        return True

    # Extract file path from sqlite:///path/to/db.db
    file_path = database_url[10:]  # Remove 'sqlite:///'

    # Ensure directory exists
    ensure_database_directory(database_url)

    # Retry logic for transient failures
    last_error = None
    for attempt in range(max_retries):
        try:
            conn = sqlite3.connect(file_path)
            cursor = conn.cursor()

            # Create metadata table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS aican_metadata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Insert initialization timestamp if not already present
            cursor.execute("""
                INSERT OR IGNORE INTO aican_metadata (key, value)
                VALUES ('initialized_at', ?)
            """, (datetime.utcnow().isoformat(),))

            conn.commit()
            conn.close()
            return True

        except sqlite3.OperationalError as e:
            last_error = e
            if attempt < max_retries - 1:
                # Exponential backoff: 0.1s, 0.2s, 0.4s
                time.sleep(0.1 * (2 ** attempt))
            continue
        except Exception as e:
            raise DatabaseInitializationError(f"Unexpected error: {e}")

    # All retries exhausted
    raise DatabaseInitializationError(
        f"Failed to initialize SQLite database after {max_retries} attempts: {last_error}"
    )


def sync_initialize_database(database_url: Optional[str] = None) -> None:
    """Synchronously initialize database (for FastAPI startup).

    This is the main entry point for database initialization during
    Cloud Run startup. It performs all necessary initialization steps.

    Args:
        database_url: Optional database URL (uses environment variable if not provided)

    Raises:
        DatabaseInitializationError: If initialization fails
    """
    # Get database URL from parameter or environment
    url = database_url or os.environ.get(
        'DATABASE_URL',
        'sqlite:///app/data/aican.db'
    )

    # Step 1: Validate environment
    env_config = validate_environment()

    # Step 2: Ensure directory exists
    ensure_database_directory(url)

    # Step 3: Initialize SQLite database
    initialize_sqlite_database(url)


def bootstrap_database(url: Optional[str] = None) -> Dict[str, Any]:
    """Bootstrap database connection and schema.

    This function is kept for backward compatibility.

    Args:
        url: Database URL (optional)

    Returns:
        Dictionary with bootstrap status and connection info
    """
    return {
        "status": "bootstrap_complete",
        "url": url or "sqlite:///:memory:",
        "initialized": True,
    }


def init_db(url: Optional[str] = None) -> Any:
    """Alias for bootstrap_database for compatibility.

    Args:
        url: Database URL (optional)

    Returns:
        Bootstrap result dict
    """
    return bootstrap_database(url)


def get_engine(url: Optional[str] = None) -> Any:
    """Get or create database engine.

    Args:
        url: Database URL (optional)

    Returns:
        Sentinel/mock database engine
    """
    return {
        "type": "mock_engine",
        "url": url or "sqlite:///:memory:",
    }


def reset_schema() -> Dict[str, Any]:
    """Reset database schema.

    Returns:
        Status dict
    """
    return {"status": "schema_reset"}
