"""
Secrets Management
==================

Simple secrets management using environment variables.
For production, use AWS Secrets Manager, GCP Secret Manager, or HashiCorp Vault.
"""

import os
from typing import Optional

def get_secret(key: str, default: Optional[str] = None) -> str:
    """Get secret from environment"""
    value = os.getenv(key, default)
    if value is None:
        raise ValueError(f"Secret not found: {key}")
    return value

def set_secret(key: str, value: str):
    """Set secret (for testing only)"""
    os.environ[key] = value

# Common secrets
def get_anthropic_key() -> str:
    return get_secret("ANTHROPIC_API_KEY")

def get_openai_key() -> str:
    return get_secret("OPENAI_API_KEY")

def get_google_key() -> str:
    return get_secret("GOOGLE_API_KEY")

def get_postgres_url() -> str:
    return get_secret("POSTGRES_URL", "postgresql://localhost/aican")

def get_redis_url() -> str:
    return get_secret("REDIS_URL", "redis://localhost:6379")
