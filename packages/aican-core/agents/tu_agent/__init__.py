"""
Tu Agent - Modular Master Orchestrator Package

This package provides a comprehensive, modular implementation of the Tu Agent
with enhanced capabilities for workflow orchestration, Notion integration,
security management, and performance optimization.

Architecture:
- core: Main Tu Agent logic and orchestration
- workflow: Workflow management and execution
- notion_integration: Notion API integration and synchronization
- security: Credential management and security utilities
- cache: Intelligent caching system
- config: Configuration and utility functions

Usage:
    from aican.agents.tu_agent import TuAgent, create_tu_agent
    
    # Create agent with default configuration
    tu = create_tu_agent()
    
    # Create agent with custom configuration
    tu = create_tu_agent(
        agent_id="custom_tu",
        custom_config={"cache_ttl": 600}
    )
"""

from typing import Dict, Any, Optional

from .core import TuAgent, create_tu_agent
from .workflow import (
    WorkflowOrchestrator, 
    WorkflowExecution, 
    PhaseExecution,
    WorkflowStatus,
    PhaseStatus,
    create_workflow_orchestrator
)
from .notion_integration import (
    NotionIntegrationEngine,
    create_notion_integration_engine
)
from .security import (
    SecureCredentialManager,
    SecurityValidator,
    create_credential_manager,
    create_security_validator
)
from .cache import (
    CacheManager,
    CacheEntry,
    CacheStats,
    create_cache_manager
)
from .config import (
    Config,
    TuAgentError,
    NotionAPIError,
    ValidationError,
    WorkflowError,
    NotionPage,
    WorkflowTemplate,
    LoggerMixin
)
from .deployment import (
    TuDeploymentManager,
    deploy_tu_workflow,
    get_deployment_manager,
    quick_deploy
)

# Package metadata
__version__ = "2.0.0"
__author__ = "Tu Agent Development Team"
__description__ = "Modular Master Orchestrator with enhanced capabilities"

# Convenience imports for common use cases
__all__ = [
    # Core classes
    "TuAgent",
    "create_tu_agent",
    
    # Workflow management
    "WorkflowOrchestrator",
    "WorkflowExecution", 
    "PhaseExecution",
    "WorkflowStatus",
    "PhaseStatus",
    "create_workflow_orchestrator",
    
    # Notion integration
    "NotionIntegrationEngine",
    "create_notion_integration_engine",
    
    # Security management
    "SecureCredentialManager",
    "SecurityValidator", 
    "create_credential_manager",
    "create_security_validator",
    
    # Cache management
    "CacheManager",
    "CacheEntry",
    "CacheStats",
    "create_cache_manager",
    
    # Configuration and utilities
    "Config",
    "TuAgentError",
    "NotionAPIError", 
    "ValidationError",
    "WorkflowError",
    "NotionPage",
    "WorkflowTemplate",
    "LoggerMixin",
    
    # Deployment utilities
    "TuDeploymentManager",
    "deploy_tu_workflow",
    "get_deployment_manager", 
    "quick_deploy",
    
    # Package metadata
    "__version__",
    "__author__",
    "__description__"
]

# The deploy_tu_workflow function is now imported from .deployment module


def get_package_info() -> Dict[str, Any]:
    """
    Get comprehensive package information.
    
    Returns:
        Package information including version, components, and capabilities
    """
    return {
        "version": __version__,
        "author": __author__,
        "description": __description__,
        "components": [
            "core - Main Tu Agent logic",
            "workflow - Workflow orchestration",
            "notion_integration - Notion API integration",
            "security - Credential and security management", 
            "cache - Intelligent caching system",
            "config - Configuration and utilities"
        ],
        "capabilities": [
            "Multi-agent coordination",
            "Workflow management",
            "Notion integration",
            "Security compliance",
            "Performance optimization",
            "Real-time monitoring",
            "Error recovery",
            "Modular architecture"
        ],
        "architecture_benefits": [
            "Single responsibility principle",
            "Enhanced maintainability",
            "Improved testability",
            "Better error isolation",
            "Flexible configuration",
            "Easier debugging"
        ]
    }