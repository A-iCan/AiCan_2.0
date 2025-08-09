"""
AiCan 2.0 Configuration Module
Provides centralized, secure, and environment-aware configuration management
"""

from .configuration_manager import (
    ConfigurationManager,
    ConfigEnvironment,
    ConfigSource,
    ConfigValue,
    ConfigMetadata,
    DatabaseConfig,
    SecurityConfig,
    AgentConfig,
    WorkflowConfig,
    AiCanConfig,
    config_manager,
    get_config,
    set_config,
    get_database_config,
    get_security_config,
    get_agent_config,
    get_workflow_config
)

# Production-ready settings for agents and workflows
from .settings import Settings, settings, get_settings, reload_settings

__all__ = [
    'ConfigurationManager',
    'ConfigEnvironment',
    'ConfigSource',
    'ConfigValue',
    'ConfigMetadata',
    'DatabaseConfig',
    'SecurityConfig',
    'AgentConfig',
    'WorkflowConfig',
    'AiCanConfig',
    'config_manager',
    'get_config',
    'set_config',
    'get_database_config',
    'get_security_config',
    'get_agent_config',
    'get_workflow_config',
    # Production settings
    'Settings',
    'settings',
    'get_settings',
    'reload_settings'
]