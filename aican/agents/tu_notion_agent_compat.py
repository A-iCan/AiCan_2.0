"""
Backward compatibility layer for Tu Agent.

This module provides backward compatibility for code that imports
from the original tu_notion_agent.py file.
"""

import warnings

from aican.agents.tu_agent import (
    CacheManager,
    Config,
    NotionAPIError,
    NotionIntegrationEngine,
    NotionPage,
    SecureCredentialManager,
    TuAgent,
    TuAgentError,
    ValidationError,
    WorkflowError,
    WorkflowOrchestrator,
    WorkflowTemplate,
    create_tu_agent,
    deploy_tu_workflow,
)

# Issue deprecation warning
warnings.warn(
    "Importing from tu_notion_agent is deprecated. "
    "Please use 'from aican.agents.tu_agent import ...' instead.",
    DeprecationWarning,
    stacklevel=2,
)

# Maintain backward compatibility for main classes and functions
__all__ = [
    "TuAgent",
    "create_tu_agent",
    "NotionIntegrationEngine",
    "SecureCredentialManager",
    "CacheManager",
    "WorkflowOrchestrator",
    "deploy_tu_workflow",
    "Config",
    "TuAgentError",
    "NotionAPIError",
    "ValidationError",
    "WorkflowError",
    "NotionPage",
    "WorkflowTemplate",
]
