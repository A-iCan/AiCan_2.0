"""
Prometheus Integration Bridge
Connects agent metrics to exporter's registry

This solves the registry separation issue where agents create their own
Prometheus metrics that don't appear in the exporter.

Usage:
    # In agent initialization:
    from aican.agents.prometheus_integration import use_exporter_metrics
    
    agent = InstrumentedResearchAgent()
    use_exporter_metrics(agent, exporter_host='localhost', exporter_port=9104)
"""

import sys
from pathlib import Path

# Try to import exporter's metrics
try:
    sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'tools'))
    from agent_metrics_exporter import (
        record_agent_execution,
        record_agent_tokens,
        record_agent_completion,
        set_agent_status,
        AGENT_EXECUTION_TIME,
        AGENT_TOKENS_GENERATED,
        AGENT_TASK_COMPLETIONS,
        AGENT_ERRORS,
        AGENT_STATUS
    )
    EXPORTER_AVAILABLE = True
except ImportError:
    EXPORTER_AVAILABLE = False


def use_exporter_metrics(agent, exporter_host='localhost', exporter_port=9104):
    """
    Configure agent to use exporter's Prometheus registry.
    
    This replaces the agent's own metric objects with the exporter's
    shared metrics, ensuring metrics appear in the exporter endpoint.
    
    Args:
        agent: Agent instance with PrometheusMixin
        exporter_host: Exporter hostname (default: localhost)
        exporter_port: Exporter port (default: 9104)
    
    Returns:
        bool: True if successfully configured, False otherwise
    """
    if not EXPORTER_AVAILABLE:
        print(f"⚠️  Exporter metrics not available, agent using own registry")
        return False
    
    if not hasattr(agent, 'agent_name'):
        print(f"⚠️  Agent doesn't have agent_name, cannot configure")
        return False
    
    agent_name = agent.agent_name
    
    # Replace agent's metric objects with exporter's shared ones
    if hasattr(agent, 'execution_histogram'):
        agent.execution_histogram = AGENT_EXECUTION_TIME
    
    if hasattr(agent, 'task_counter'):
        agent.task_counter = AGENT_TASK_COMPLETIONS
    
    if hasattr(agent, 'error_counter'):
        agent.error_counter = AGENT_ERRORS
    
    if hasattr(agent, 'active_tasks_gauge'):
        agent.active_tasks_gauge = AGENT_STATUS
    
    if hasattr(agent, 'token_counter'):
        agent.token_counter = AGENT_TOKENS_GENERATED
    
    print(f"✅ Agent '{agent_name}' now using exporter's shared metrics")
    print(f"   Metrics will appear at: http://{exporter_host}:{exporter_port}/metrics")
    
    return True


def get_exporter_metrics():
    """
    Get references to exporter's metric objects.
    
    Returns:
        dict: Metric objects from exporter, or None if not available
    """
    if not EXPORTER_AVAILABLE:
        return None
    
    return {
        'execution_time': AGENT_EXECUTION_TIME,
        'tokens_generated': AGENT_TOKENS_GENERATED,
        'task_completions': AGENT_TASK_COMPLETIONS,
        'errors': AGENT_ERRORS,
        'status': AGENT_STATUS,
    }

