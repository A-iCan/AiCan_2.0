from __future__ import annotations

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Production-grade configuration management."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Core application settings
    app_env: str = Field(default="dev", description="Application environment")
    log_level: str = Field(default="INFO", description="Logging level")
    debug: bool = Field(default=False, description="Debug mode")

    # API settings
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    api_workers: int = Field(default=1, description="Number of API workers")

    # Provider settings
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")
    openai_base_url: Optional[str] = Field(default=None, description="OpenAI base URL")
    openai_organization: Optional[str] = Field(
        default=None, description="OpenAI organization"
    )

    # Provider budget settings
    provider_budget_enabled: bool = Field(
        default=True, description="Enable provider budget tracking"
    )
    provider_max_cost_usd: float = Field(
        default=100.0, description="Maximum cost in USD"
    )
    provider_record_enabled: bool = Field(
        default=True, description="Enable provider record/replay"
    )

    # Database settings
    database_url: Optional[str] = Field(default=None, description="Database URL")
    redis_url: Optional[str] = Field(
        default="redis://localhost:6379", description="Redis URL"
    )

    # Observability settings
    metrics_port: int = Field(default=8001, description="Metrics server port")
    metrics_enabled: bool = Field(default=True, description="Enable metrics")
    tracing_enabled: bool = Field(default=False, description="Enable tracing")

    # Workflow settings
    workflow_max_retries: int = Field(default=3, description="Maximum workflow retries")
    workflow_timeout_seconds: int = Field(
        default=300, description="Workflow timeout in seconds"
    )
    workflow_checkpoint_enabled: bool = Field(
        default=True, description="Enable workflow checkpoints"
    )

    # Agent settings
    agent_max_concurrent: int = Field(
        default=10, description="Maximum concurrent agents"
    )
    agent_timeout_seconds: int = Field(
        default=120, description="Agent timeout in seconds"
    )

    # Security settings
    secret_key: str = Field(
        default="dev-secret-key", description="Secret key for encryption"
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_expires_minutes: int = Field(
        default=60, description="JWT expiration in minutes"
    )

    # Development settings
    reload: bool = Field(default=False, description="Enable auto-reload")
    profile: bool = Field(default=False, description="Enable profiling")


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings


def update_settings(**kwargs) -> None:
    """Update settings for testing."""
    global settings
    for key, value in kwargs.items():
        if hasattr(settings, key):
            setattr(settings, key, value)
