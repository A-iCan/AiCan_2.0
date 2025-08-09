from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, SecretStr
from typing import Optional, List
import os


class Settings(BaseSettings):
    """Centralized application settings."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="AICAN_",
        case_sensitive=False,
        extra="allow"
    )
    
    # Core application settings
    app_env: str = Field(default="development", description="Application environment")
    debug: bool = Field(default=False, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Logging level")
    
    # API configuration
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    api_reload: bool = Field(default=False, description="Auto-reload API server")
    
    # Security settings
    secret_key: SecretStr = Field(
        default="dev-secret-key-change-in-production",
        description="Secret key for encryption"
    )
    allowed_hosts: List[str] = Field(
        default=["localhost", "127.0.0.1"],
        description="Allowed hosts for CORS"
    )
    
    # Provider settings
    openai_api_key: Optional[SecretStr] = Field(default=None, description="OpenAI API key")
    anthropic_api_key: Optional[SecretStr] = Field(default=None, description="Anthropic API key")
    
    # Database settings
    database_url: Optional[str] = Field(default=None, description="Database connection URL")
    redis_url: str = Field(default="redis://localhost:6379", description="Redis connection URL")
    
    # Storage settings
    checkpoint_storage_dir: str = Field(
        default="checkpoints",
        description="Directory for checkpoint storage"
    )
    recording_storage_dir: str = Field(
        default="llm_recordings",
        description="Directory for LLM recording storage"
    )
    
    # Workflow engine settings
    default_step_timeout: float = Field(default=300.0, description="Default step timeout in seconds")
    default_retry_attempts: int = Field(default=3, description="Default retry attempts")
    default_retry_base_delay: float = Field(default=1.0, description="Default retry base delay")
    
    # Budget settings
    default_max_tokens_per_hour: Optional[int] = Field(
        default=None,
        description="Default max tokens per hour limit"
    )
    default_max_cost_per_hour: Optional[float] = Field(
        default=None,
        description="Default max cost per hour limit (USD)"
    )
    default_max_requests_per_hour: Optional[int] = Field(
        default=None,
        description="Default max requests per hour limit"
    )
    
    # Observability settings
    enable_prometheus_metrics: bool = Field(default=True, description="Enable Prometheus metrics")
    metrics_port: int = Field(default=9090, description="Prometheus metrics port")
    enable_otel: bool = Field(default=False, description="Enable OpenTelemetry")
    otel_endpoint: Optional[str] = Field(default=None, description="OTEL collector endpoint")
    
    # Logging settings
    log_format: str = Field(default="json", description="Log format: json or console")
    log_file: Optional[str] = Field(default=None, description="Log file path")
    log_max_size: str = Field(default="10MB", description="Max log file size")
    log_backup_count: int = Field(default=5, description="Number of log backup files")
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.app_env.lower() in ("dev", "development", "local")
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.app_env.lower() in ("prod", "production")
    
    @property
    def is_testing(self) -> bool:
        """Check if running in test mode."""
        return self.app_env.lower() in ("test", "testing")


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings


def reload_settings() -> Settings:
    """Reload settings from environment."""
    global settings
    settings = Settings()
    return settings