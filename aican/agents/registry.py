"""Agent registry for easy access and creation"""

from typing import Dict, Type, Optional
from aican.agents.specialized import (
    BaseSpecializedAgent,
    ResearchAgent,
    CodeAgent,
    DataAgent,
    TestingAgent,
    DeploymentAgent,
    MonitoringAgent
)

# Agent registry mapping
AGENT_REGISTRY: Dict[str, Type[BaseSpecializedAgent]] = {
    "research": ResearchAgent,
    "code": CodeAgent,
    "data": DataAgent,
    "testing": TestingAgent,
    "deployment": DeploymentAgent,
    "monitoring": MonitoringAgent
}


def create_agent(agent_type: str, llm_model=None) -> BaseSpecializedAgent:
    """Factory function to create specialized agents
    
    Args:
        agent_type: Type of agent to create (must be in AGENT_REGISTRY)
        llm_model: Optional LLM model to use
        
    Returns:
        Instance of the requested agent
        
    Raises:
        ValueError: If agent_type is not recognized
    """
    if agent_type not in AGENT_REGISTRY:
        raise ValueError(
            f"Unknown agent type: {agent_type}. "
            f"Available types: {list(AGENT_REGISTRY.keys())}"
        )
    
    agent_class = AGENT_REGISTRY[agent_type]
    return agent_class(agent_type, llm_model)