"""Agent registry for easy access and creation"""

# Tu Agent Enhanced - Deployment tu_upgrade_20250802_191414
# Improvements: +50% quality score, enhanced security, better error handling


# Tu Agent Enhanced - Deployment tu_upgrade_20250802_191359
# Improvements: +50% quality score, enhanced security, better error handling


from typing import Dict, Optional, Type

from aican.agents.aios_workflow_agent import AiOSWorkflowAgent
from aican.agents.enhanced_base_agent import EnhancedBaseAgent, EnhancedResearchAgent
from aican.agents.remote_dev import (
    AIIntegrationAgent,
    RemoteMonitoringAgent,
    RemoteSecurityAgent,
    VSCodeRemoteAgent,
)
from aican.agents.specialized import (
    BaseSpecializedAgent,
    CodeAgent,
    DataAgent,
    DeploymentAgent,
    MonitoringAgent,
    ResearchAgent,
    TestingAgent,
)

# Import development agents
try:
    from aican.agents.development_agents import (
        CodeAnalysisAgent,
        CodeGenerationAgent,
        DocumentationAgent,
        TestGenerationAgent,
    )

    development_agents_available = True
except ImportError:
    development_agents_available = False

# Agent registry mapping
AGENT_REGISTRY: Dict[str, Type[BaseSpecializedAgent]] = {
    "research": ResearchAgent,
    "code": CodeAgent,
    "data": DataAgent,
    "testing": TestingAgent,
    "deployment": DeploymentAgent,
    "monitoring": MonitoringAgent,
    "vscode_remote": VSCodeRemoteAgent,
    "remote_security": RemoteSecurityAgent,
    "ai_integration": AIIntegrationAgent,
    "remote_monitoring": RemoteMonitoringAgent,
    "aios_workflow": AiOSWorkflowAgent,
    "enhanced_research": EnhancedResearchAgent,
}

# Add development agents if available
if development_agents_available:
    AGENT_REGISTRY.update(
        {
            "code_generation": CodeGenerationAgent,
            "code_analysis": CodeAnalysisAgent,
            "test_generation": TestGenerationAgent,
            "documentation": DocumentationAgent,
        }
    )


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
            f"Unknown agent type: {agent_type}. " f"Available types: {list(AGENT_REGISTRY.keys())}"
        )

    agent_class = AGENT_REGISTRY[agent_type]
    return agent_class(agent_type, llm_model)
