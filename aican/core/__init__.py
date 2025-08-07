#!/usr/bin/env python3
"""
AiCan Core Module
Efficient, consolidated core functionality for the AiCan 2.0 system
"""

from .efficient_base_agent import (
    EfficientBaseAgent,
    AgentConfig,
    TaskResult,
    AgentFactory,
    monitor_performance
)

from .agent_registry import (
    AgentRegistry,
    global_agent_registry,
    get_agent,
    create_agent,
    shutdown_all_agents
)

from .unified_orchestrator import (
    UnifiedOrchestrator,
    OrchestrationTask,
    TaskPriority,
    TaskStatus,
    global_orchestrator,
    start_orchestrator,
    stop_orchestrator,
    submit_task,
    get_system_status
)

from .performance_optimizer import (
    PerformanceOptimizer,
    ResourceMonitor,
    MemoryOptimizer,
    ConnectionPool,
    global_performance_optimizer,
    start_performance_optimization,
    stop_performance_optimization,
    get_performance_summary,
    create_connection_pool
)

from .config_manager import (
    ConfigManager,
    AiCanConfig,
    Environment,
    global_config_manager,
    load_config,
    get_config,
    save_config,
    validate_config,
    create_example_configs
)

__all__ = [
    # Base Agent
    'EfficientBaseAgent',
    'AgentConfig', 
    'TaskResult',
    'AgentFactory',
    'monitor_performance',
    
    # Agent Registry
    'AgentRegistry',
    'global_agent_registry',
    'get_agent',
    'create_agent',
    'shutdown_all_agents',
    
    # Orchestration
    'UnifiedOrchestrator',
    'OrchestrationTask',
    'TaskPriority',
    'TaskStatus',
    'global_orchestrator',
    'start_orchestrator',
    'stop_orchestrator',
    'submit_task',
    'get_system_status',
    
    # Performance
    'PerformanceOptimizer',
    'ResourceMonitor',
    'MemoryOptimizer',
    'ConnectionPool',
    'global_performance_optimizer',
    'start_performance_optimization',
    'stop_performance_optimization',
    'get_performance_summary',
    'create_connection_pool',
    
    # Configuration
    'ConfigManager',
    'AiCanConfig',
    'Environment',
    'global_config_manager',
    'load_config',
    'get_config',
    'save_config',
    'validate_config',
    'create_example_configs'
]

# Version info
__version__ = "2.0.0"
__author__ = "AiCan Team"
__email__ = "team@aican.ai"

# Initialize the core system
async def initialize_aican_core(config_file: str = None, environment: Environment = None):
    """Initialize the AiCan core system with configuration"""
    
    # Load configuration
    config = load_config(config_file, environment)
    
    # Validate configuration
    validation_issues = validate_config(config)
    if validation_issues:
        raise ValueError(f"Configuration validation failed: {validation_issues}")
    
    # Start performance optimization
    await start_performance_optimization()
    
    # Start orchestrator
    await start_orchestrator()
    
    return config

async def shutdown_aican_core():
    """Shutdown the AiCan core system"""
    
    # Stop orchestrator
    await stop_orchestrator()
    
    # Shutdown all agents
    await shutdown_all_agents()
    
    # Stop performance optimization
    await stop_performance_optimization()

# Quick start function for development
async def quick_start(environment: Environment = Environment.DEVELOPMENT):
    """Quick start with default configuration"""
    config = await initialize_aican_core(environment=environment)
    
    # Create some default agents for testing
    create_agent("research")
    create_agent("code")
    create_agent("data")
    create_agent("monitoring")
    
    return config

# System health check
def health_check():
    """Quick system health check"""
    try:
        config = get_config()
        system_status = get_system_status()
        performance_summary = get_performance_summary()
        
        return {
            'status': 'healthy',
            'config_loaded': config is not None,
            'orchestrator_running': system_status.get('orchestrator_running', False),
            'agent_count': system_status.get('agent_health', {}).get('total_agents', 0),
            'performance': performance_summary.get('current_metrics', {}),
            'memory_optimization': performance_summary.get('optimization_status', 'inactive')
        }
    except Exception as e:
        return {
            'status': 'unhealthy',
            'error': str(e)
        }