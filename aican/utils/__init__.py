"""
Common utilities for AiCan 2.0
Consolidated utilities to reduce code duplication
"""

from .common_patterns import BaseExecutor, StandardMainFunction, create_executor
from .logging_setup import setup_component_logging, setup_standard_logging

__all__ = [
    "BaseExecutor",
    "StandardMainFunction",
    "create_executor",
    "setup_standard_logging",
    "setup_component_logging",
]
