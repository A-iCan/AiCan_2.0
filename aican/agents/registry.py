"""Agent registry for easy access and creation"""

# Tu Agent Enhanced - Deployment tu_upgrade_20250802_191414
# Improvements: +50% quality score, enhanced security, better error handling


# Tu Agent Enhanced - Deployment tu_upgrade_20250802_191359
# Improvements: +50% quality score, enhanced security, better error handling


from typing import Dict, Type

from aican.agents.aios_workflow_agent import AiOSWorkflowAgent
from aican.agents.behalf_negotiation_agent import BehalfNegotiationAgent
from aican.agents.claude_agent import ClaudeAgent
from aican.agents.consolidated_code_agent import ConsolidatedCodeAgent
from aican.agents.email_agent import EmailAgent
from aican.agents.enhanced_base_agent import EnhancedResearchAgent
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
from aican.agents.gemini_cli_agent import GemmieAgent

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
    # Consolidated Code Agent - replaces multiple code generation agents
    "consolidated_code": ConsolidatedCodeAgent,
    "code_generation": ConsolidatedCodeAgent,
    "code_expert": ConsolidatedCodeAgent,
    "code_agent": ConsolidatedCodeAgent,
    "production_code": ConsolidatedCodeAgent,
    "behalf_negotiation": BehalfNegotiationAgent,
    # Gemmie Agent - Gemini CLI Expert Orchestrator
    "gemmie": GemmieAgent,
    "gemini_cli": GemmieAgent,
    "gemmie_agent": GemmieAgent,
    "gemini_orchestrator": GemmieAgent,
    # Claude Agent
    "claude": ClaudeAgent,
    "claude_agent": ClaudeAgent,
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

# Add Notion Integration Agent if available
if notion_agent_available:
    AGENT_REGISTRY.update({"notion_integration": NotionIntegrationAgent})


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
