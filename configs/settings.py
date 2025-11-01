from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field(default="dev")
    log_level: str = Field(default="INFO")

    # Providers
    openai_api_key: str | None = Field(default=None)
    anthropic_api_key: str | None = Field(default=None)
    google_api_key: str | None = Field(default=None)
    provider_mode: str = Field(default="live", pattern="^(live|record|replay)$")
    provider_cassette_path: str = Field(default=".artifacts/cassettes")

    # Observability
    otel_exporter_otlp_endpoint: str | None = Field(default=None)
    prometheus_port: int = Field(default=9090)

    # Budgets
    run_token_budget: int = Field(default=200_000)
    run_cost_budget_usd: float = Field(default=2.50)


settings = Settings()
