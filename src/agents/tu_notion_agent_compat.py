#!/usr/bin/env python3
"""
Compatibility Layer for Refactored Architecture

Provides backward compatibility during migration period.
"""

from tu_agent_refactored import TuMasterOrchestrator
from notion_integration_agent import NotionIntegrationAgent

# Compatibility aliases
TuNotionAgent = TuMasterOrchestrator
NotionIntegrationEngine = NotionIntegrationAgent

# Compatibility warning
import warnings

def compatibility_warning():
    warnings.warn(
        "Using compatibility layer for refactored architecture. "
        "Please update your code to use TuMasterOrchestrator and NotionIntegrationAgent directly.",
        DeprecationWarning,
        stacklevel=2
    )

# Show warning when imported
compatibility_warning()
