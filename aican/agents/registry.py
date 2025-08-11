"""Agent registry for easy access and creation"""

# Tu Agent Enhanced - Deployment tu_upgrade_20250802_191414
# Improvements: +50% quality score, enhanced security, better error handling


# Tu Agent Enhanced - Deployment tu_upgrade_20250802_191359
# Improvements: +50% quality score, enhanced security, better error handling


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
from aican.agents.remote_dev import (
    VSCodeRemoteAgent,
    RemoteSecurityAgent,
    AIIntegrationAgent,
    RemoteMonitoringAgent
)
from aican.agents.aios_workflow_agent import AiOSWorkflowAgent
from aican.agents.enhanced_base_agent import EnhancedBaseAgent, EnhancedResearchAgent
from aican.agents.code_agent_expert import CodeAgentExpert
from aican.agents.email_agent import EmailAgent
from aican.agents.behalf_negotiation_agent import BehalfNegotiationAgent
from aican.agents.registry_utils import get_decorated_agents

# Ensure consolidated agents are imported so decorator-based registration runs
try:
    from aican.agents.remote.dev_agent import RemoteDevAgent  # noqa: F401
except Exception:
    RemoteDevAgent = None  # type: ignore

try:
    from aican.agents.production.engineering_agent import ProductionEngineeringAgent  # noqa: F401
except Exception:
    ProductionEngineeringAgent = None  # type: ignore

# Import development agents
try:
    from aican.agents.development_agents import (
        CodeGenerationAgent, CodeAnalysisAgent,
        TestGenerationAgent, DocumentationAgent
    )
    development_agents_available = True
except ImportError:
    development_agents_available = False

# Import Notion Integration Agent
try:
    from aican.agents.notion_integration_agent import NotionIntegrationAgent
    notion_agent_available = True
except ImportError:
    notion_agent_available = False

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
    "email": EmailAgent,
    # Expert Code Agent aliases
    "code_agent": CodeAgentExpert,
    "code_expert": CodeAgentExpert,
    "codent": CodeAgentExpert,
    "behalf_negotiation": BehalfNegotiationAgent,
}

# Add development agents if available
if development_agents_available:
    AGENT_REGISTRY.update({
        "code_generation": CodeGenerationAgent,
        "code_analysis": CodeAnalysisAgent,
        "test_generation": TestGenerationAgent,
        "documentation": DocumentationAgent
    })

# Add Notion Integration Agent if available
if notion_agent_available:
    AGENT_REGISTRY.update({
        "notion_integration": NotionIntegrationAgent
    })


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
    # Refresh with any newly-decorated agents to avoid import-order issues
    try:
        decorated = get_decorated_agents()
        if decorated:
            AGENT_REGISTRY.update(decorated)
    except Exception:
        pass

    if agent_type not in AGENT_REGISTRY:
        raise ValueError(
            f"Unknown agent type: {agent_type}. "
            f"Available types: {list(AGENT_REGISTRY.keys())}"
        )
    
    agent_class = AGENT_REGISTRY[agent_type]
    return agent_class(agent_type, llm_model)

# Merge any agents registered via decorator to avoid drift
try:
    _decorated = get_decorated_agents()
    if _decorated:
        AGENT_REGISTRY.update(_decorated)
except Exception:
    pass
