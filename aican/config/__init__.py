"""
AiCan 2.0 Configuration Module
Provides centralized, secure, and environment-aware configuration management
"""

from .configuration_manager import (
    AgentConfig,
    AiCanConfig,
    ConfigEnvironment,
    ConfigMetadata,
    ConfigSource,
    ConfigurationManager,
    ConfigValue,
    DatabaseConfig,
    SecurityConfig,
    WorkflowConfig,
    config_manager,
    get_agent_config,
    get_config,
    get_database_config,
    get_security_config,
    get_workflow_config,
    set_config,
)

__all__ = [
    "ConfigurationManager",
    "ConfigEnvironment",
    "ConfigSource",
    "ConfigValue",
    "ConfigMetadata",
    "DatabaseConfig",
    "SecurityConfig",
    "AgentConfig",
    "WorkflowConfig",
    "AiCanConfig",
    "config_manager",
    "get_config",
    "set_config",
    "get_database_config",
    "get_security_config",
    "get_agent_config",
    "get_workflow_config",
]
