"""
Enable Prometheus Instrumentation for Core Agents
CU1 Phase 2 Task: R1.1 - Agent Instrumentation

This script enables Prometheus metrics for core agents without breaking changes.
It wraps existing agents with the PrometheusMetricsMixin.

Usage:
    # In your agent initialization code, replace:
    from aican.agents.registry import create_agent
    agent = create_agent("research")
    
    # With:
    from aican.agents.enable_instrumentation import create_instrumented_agent
    agent = create_instrumented_agent("research")

Supported agents:
- research, code, data, testing, deployment, monitoring
- All agents in AGENT_REGISTRY can be instrumented

Environment variable:
    ENABLE_AGENT_METRICS=1  # Enable metrics (default: disabled for backward compat)
"""

import os
from typing import Optional, Type

from aican.agents.prometheus_mixin import PrometheusMetricsMixin
from aican.agents.registry import AGENT_REGISTRY, BaseSpecializedAgent


def _create_instrumented_class(base_class: Type[BaseSpecializedAgent], agent_name: str):
    """
    Dynamically create an instrumented version of an agent class.
    
    Args:
        base_class: The base agent class to instrument
        agent_name: Name for metrics (e.g., "research_agent")
    
    Returns:
        New class that inherits from PrometheusMetricsMixin + base_class
    """
    
    class InstrumentedAgent(PrometheusMetricsMixin, base_class):
        """Dynamically created instrumented agent"""
        
        def __init__(self, agent_id: str = None, llm_model=None):
            # Initialize parent
            base_class.__init__(self, agent_id=agent_id or agent_name, llm_model=llm_model)
            
            # Initialize metrics
            self.init_metrics(agent_name=agent_name)
        
        # The execute method from base_class will be automatically tracked
        # if we decorate it (but that requires code modification)
        # For now, agents can manually use self.track_execution()
    
    InstrumentedAgent.__name__ = f"Instrumented{base_class.__name__}"
    InstrumentedAgent.__module__ = base_class.__module__
    
    return InstrumentedAgent


def create_instrumented_agent(agent_type: str, llm_model=None, force_enable: bool = False) -> BaseSpecializedAgent:
    """
    Create an instrumented version of an agent.
    
    Args:
        agent_type: Agent type from AGENT_REGISTRY (e.g., "research", "code")
        llm_model: LLM model to use
        force_enable: Force enable metrics even if env var not set
    
    Returns:
        Instrumented agent instance
    
    Raises:
        KeyError: If agent_type not in registry
    """
    # Check if metrics are enabled
    metrics_enabled = force_enable or os.getenv("ENABLE_AGENT_METRICS", "0") == "1"
    
    if not metrics_enabled:
        # Return vanilla agent (backward compatible)
        from aican.agents.registry import create_agent
        return create_agent(agent_type, llm_model=llm_model)
    
    # Get base class
    if agent_type not in AGENT_REGISTRY:
        raise KeyError(f"Unknown agent type: {agent_type}. Available: {list(AGENT_REGISTRY.keys())}")
    
    base_class = AGENT_REGISTRY[agent_type]
    
    # Create instrumented class
    agent_name = f"{agent_type}_agent"
    instrumented_class = _create_instrumented_class(base_class, agent_name)
    
    # Instantiate and return
    return instrumented_class(llm_model=llm_model)


def instrument_all_agents(registry: dict = None) -> dict:
    """
    Create instrumented versions of all agents in registry.
    
    Args:
        registry: Agent registry dict (default: AGENT_REGISTRY)
    
    Returns:
        New registry with all agents instrumented
    """
    if registry is None:
        registry = AGENT_REGISTRY
    
    instrumented_registry = {}
    
    for agent_type, agent_class in registry.items():
        agent_name = f"{agent_type}_agent"
        instrumented_registry[agent_type] = _create_instrumented_class(agent_class, agent_name)
    
    return instrumented_registry


# Example: Enable metrics for all agents globally
def enable_global_instrumentation():
    """
    Replace all agents in registry with instrumented versions.
    
    Usage:
        from aican.agents.enable_instrumentation import enable_global_instrumentation
        enable_global_instrumentation()
        
        # Now all agents created via create_agent() will have metrics
        from aican.agents.registry import create_agent
        agent = create_agent("research")  # Automatically instrumented!
    """
    global AGENT_REGISTRY
    AGENT_REGISTRY.update(instrument_all_agents())
    print(f"✅ Instrumented {len(AGENT_REGISTRY)} agent types")

