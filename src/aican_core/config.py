"""
Configuration module for ADSM framework

Provides centralized configuration management for:
- Experiment storage paths
- Statistical thresholds
- Guardrail settings
- Metrics collection parameters
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class ADSMConfig:
    """
    Configuration for [A]iCan Dev Scientific Method framework.

    Follows best practices from:
    - Google's 12-factor app methodology
    - AWS Systems Manager Parameter Store patterns
    - Microsoft's configuration management
    """

    # Experiment storage
    experiment_log_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("ADSM_EXPERIMENT_LOG", "DevAge/adsm/experiments.jsonl")
        )
    )
    metrics_log_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("ADSM_METRICS_LOG", "DevAge/adsm/metrics.jsonl")
        )
    )
    guardrail_log_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("ADSM_GUARDRAIL_LOG", "DevAge/adsm/guardrails.jsonl")
        )
    )

    # Statistical validation thresholds (industry standards)
    significance_level: float = field(
        default_factory=lambda: float(os.getenv("ADSM_SIGNIFICANCE_LEVEL", "0.05"))
    )  # p < 0.05 (standard)
    minimum_sample_size: int = field(
        default_factory=lambda: int(os.getenv("ADSM_MIN_SAMPLE_SIZE", "30"))
    )  # n >= 30 (CLT)
    minimum_effect_size: float = field(
        default_factory=lambda: float(os.getenv("ADSM_MIN_EFFECT_SIZE", "0.05"))
    )  # 5% improvement

    # Guardrail settings
    max_regression_tolerance: float = field(
        default_factory=lambda: float(os.getenv("ADSM_MAX_REGRESSION", "0.0"))
    )  # 0% regression (strict)
    guardrail_failure_action: str = field(
        default_factory=lambda: os.getenv("ADSM_GUARDRAIL_ACTION", "block")
    )  # block | warn | log

    # Experiment lifecycle
    experiment_timeout_seconds: int = field(
        default_factory=lambda: int(os.getenv("ADSM_EXPERIMENT_TIMEOUT", "3600"))
    )  # 1 hour default
    auto_cleanup_days: int = field(
        default_factory=lambda: int(os.getenv("ADSM_AUTO_CLEANUP_DAYS", "30"))
    )  # Keep experiments for 30 days

    # Metrics collection
    enable_real_time_metrics: bool = field(
        default_factory=lambda: os.getenv("ADSM_REAL_TIME_METRICS", "true").lower()
        == "true"
    )
    metrics_flush_interval_seconds: int = field(
        default_factory=lambda: int(os.getenv("ADSM_METRICS_FLUSH_INTERVAL", "60"))
    )  # Flush every minute

    # Bus integration (for coordination)
    bus_file_path: Optional[Path] = field(
        default_factory=lambda: Path(os.getenv("BUS_FILE", "DevAge/bus/message_bus.jsonl"))
        if os.getenv("BUS_FILE")
        else None
    )
    enable_bus_integration: bool = field(
        default_factory=lambda: os.getenv("ADSM_BUS_INTEGRATION", "true").lower()
        == "true"
    )

    def __post_init__(self):
        """Ensure directories exist for all log paths."""
        for path_field in [
            self.experiment_log_path,
            self.metrics_log_path,
            self.guardrail_log_path,
        ]:
            if path_field:
                path_field.parent.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls) -> "ADSMConfig":
        """Create configuration from environment variables."""
        return cls()

    def to_dict(self) -> dict:
        """Convert configuration to dictionary."""
        return {
            "experiment_log_path": str(self.experiment_log_path),
            "metrics_log_path": str(self.metrics_log_path),
            "guardrail_log_path": str(self.guardrail_log_path),
            "significance_level": self.significance_level,
            "minimum_sample_size": self.minimum_sample_size,
            "minimum_effect_size": self.minimum_effect_size,
            "max_regression_tolerance": self.max_regression_tolerance,
            "guardrail_failure_action": self.guardrail_failure_action,
            "experiment_timeout_seconds": self.experiment_timeout_seconds,
            "auto_cleanup_days": self.auto_cleanup_days,
            "enable_real_time_metrics": self.enable_real_time_metrics,
            "metrics_flush_interval_seconds": self.metrics_flush_interval_seconds,
            "bus_file_path": str(self.bus_file_path) if self.bus_file_path else None,
            "enable_bus_integration": self.enable_bus_integration,
        }


# Global configuration instance
ADSM_CONFIG = ADSMConfig.from_env()
