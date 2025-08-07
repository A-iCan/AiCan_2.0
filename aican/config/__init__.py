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

# SOLID-compliant configuration system
from .solid_config import (
    SOLIDConfigurationManager,
    JSONConfigurationProvider,
    SOLIDDependencyConfigurator,
    get_config_manager,
    initialize_solid_system,
    ConfigurationError,
)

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
    # SOLID configuration
    'SOLIDConfigurationManager',
    'JSONConfigurationProvider',
    'SOLIDDependencyConfigurator',
    'get_config_manager',
    'initialize_solid_system',
    'ConfigurationError',
]