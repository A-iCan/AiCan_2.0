"""
Portable, typed settings for AiCan 2.0
Uses pydantic-settings for environment-based configuration
"""
from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AiCanSettings(BaseSettings):
    """
    Centralized settings for AiCan 2.0
    All paths and configuration should go through this class
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Bus configuration
    bus_file: Path = Field(
        default=Path("./DevAge/bus/message_bus.jsonl"),
        description="Path to the main message bus JSONL file",
    )

    team_bus_issue: int = Field(
        default=525,
        description="GitHub issue number for team coordination bus",
    )

    team_bus_repo: str = Field(
        default="A-iCan/AiCan_2.0",
        description="GitHub repository for team coordination",
    )

    # Agent configuration
    agent_loop_interval: int = Field(
        default=30,
        description="Agent loop polling interval in seconds",
    )

    max_retries: int = Field(
        default=3,
        description="Maximum retries for transient failures",
    )

    # Observability
    otel_endpoint: Optional[str] = Field(
        default=None,
        description="OpenTelemetry collector endpoint (e.g., http://localhost:4318)",
    )

    enable_telemetry: bool = Field(
        default=True,
        description="Enable OpenTelemetry instrumentation",
    )

    # Security
    enable_guardrails: bool = Field(
        default=True,
        description="Enable AWS Bedrock Guardrails for safety checks",
    )

    guardrail_id: Optional[str] = Field(
        default=None,
        description="AWS Bedrock Guardrail ID",
    )

    guardrail_version: Optional[str] = Field(
        default=None,
        description="AWS Bedrock Guardrail version",
    )

    # Execution
    allowed_execution_modes: list[str] = Field(
        default=["local-shell", "gh"],
        description="Allowed execution modes for DIRECTIVE commands",
    )


# Global settings instance
settings = AiCanSettings()
