"""
Agent Registry - Service locator for agent creation
"""

# Agent registry mapping
AGENT_REGISTRY = {
    'research': 'ResearchAgent',
    'code': 'CodeAgent',
    'data': 'DataAgent',
    'testing': 'TestingAgent',
    'deployment': 'DeploymentAgent',
}

def create_agent(agent_name: str):
    """Create an agent by name from registry"""
    from aican.agents.base_agent import BaseAgent
    
    if agent_name not in AGENT_REGISTRY:
        raise ValueError(f"Unknown agent: {agent_name}")
    
    # For now, return base agent with agent_name as ID
    return BaseAgent(agent_id=agent_name)

def register_agent(name: str, agent_class):
    """Register a new agent class"""
    AGENT_REGISTRY[name] = agent_class.__name__
