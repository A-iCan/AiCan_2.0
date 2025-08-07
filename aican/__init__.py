"""
AiCan Agent System

A production-ready multi-agent orchestration system implementing 
research-backed patterns from industry leaders.
"""

__version__ = "2.0.0"
__author__ = "AiCan Team"

# Import efficient core modules first
try:
    from aican.core import (
        initialize_aican_core,
        shutdown_aican_core,
        health_check,
        get_system_status,
        get_performance_summary,
        submit_task,
        create_agent,
        get_agent
    )
    CORE_AVAILABLE = True
    
    __all__ = [
        "initialize_aican_core",
        "shutdown_aican_core", 
        "health_check",
        "get_system_status",
        "get_performance_summary",
        "submit_task",
        "create_agent",
        "get_agent"
    ]
except ImportError as e:
    CORE_AVAILABLE = False
    __all__ = []

# Legacy imports for backward compatibility
try:
    from aican.orchestrator.core import AiCanOrchestrator
    from aican.agents.registry import AGENT_REGISTRY
    LEGACY_AVAILABLE = True
    
    if not CORE_AVAILABLE:
        __all__.extend([
            "AiCanOrchestrator",
            "AGENT_REGISTRY"
        ])
except ImportError:
    LEGACY_AVAILABLE = False

# State models if available
try:
    from aican.state.models import AiCanAgentState, create_initial_state
    STATE_AVAILABLE = True
    
    if not CORE_AVAILABLE:
        __all__.extend([
            "AiCanAgentState", 
            "create_initial_state"
        ])
except ImportError:
    STATE_AVAILABLE = False

# Provide fallback functionality if core is not available
if not CORE_AVAILABLE:
    def health_check():
        """Fallback health check"""
        return {
            'status': 'legacy_mode',
            'core_available': False,
            'legacy_available': LEGACY_AVAILABLE,
            'state_available': STATE_AVAILABLE
        }