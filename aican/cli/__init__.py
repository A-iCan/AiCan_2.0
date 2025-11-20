"""AiCan CLI Module - Command Line Interface for AiCan System"""

from .cloud_detector import detect_cloud_provider
from .deploy import deploy_command

__all__ = ["detect_cloud_provider", "deploy_command"]
