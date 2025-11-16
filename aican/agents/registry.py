"""
Agent Registry - Central registry for all AiCan agents

This module provides a centralized registry for accessing existing agents
without creating new implementations. Follows the principle of code reuse
and zero regression.

Based on industry patterns:
- Salesforce Agentforce: Topic-Action registry with connector pattern
- Google Vertex AI: Agent Starter Pack with template registry
- AWS Bedrock: Infrastructure as Code with component reusability
- Microsoft Copilot: Cross-application agent orchestration

Author: AiCan Team
Date: 2025-11-16
Version: 2.0.0 (Enhanced for Sales Pipeline Integration)
"""

import logging
from typing import Any, Dict, Optional, Type

# Legacy imports (keep for backwards compatibility)
from aican.agents.aios_workflow_agent import AiOSWorkflowAgent
from aican.agents.behalf_negotiation_agent import BehalfNegotiationAgent
from aican.agents.claude_agent import ClaudeAgent
from aican.agents.consolidated_code_agent import ConsolidatedCodeAgent
from aican.agents.email_agent import EmailAgent
from aican.agents.enhanced_base_agent import EnhancedResearchAgent
from aican.agents.vscode import (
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

# Import sales/CRM agents for monetization
try:
    from aican.agents.gmail_product_agent import AgentConfig as GmailConfig
    from aican.agents.gmail_product_agent import GmailProductAgent

    gmail_agent_available = True
except ImportError:
    gmail_agent_available = False
    GmailProductAgent = None
    GmailConfig = None

try:
    from aican.agents.notion_integration_agent import NotionIntegrationAgent

    notion_agent_available = True
except ImportError:
    notion_agent_available = False
    NotionIntegrationAgent = None

try:
    from aican.agents.n8n_automation_agent import N8nAutomationAgent

    n8n_agent_available = True
except ImportError:
    n8n_agent_available = False
    N8nAutomationAgent = None

try:
    from aican.agents.product_agent_h59 import ProductAgentH59

    product_agent_available = True
except ImportError:
    product_agent_available = False
    ProductAgentH59 = None

try:
    from aican.agents.master_orchestrator_tu import MasterOrchestratorTu

    tu_orchestrator_available = True
except ImportError:
    tu_orchestrator_available = False
    MasterOrchestratorTu = None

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

logger = logging.getLogger(__name__)

# Legacy agent registry (backwards compatibility)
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
    "consolidated_code": ConsolidatedCodeAgent,
    "behalf_negotiation": BehalfNegotiationAgent,
    "gemmie": GemmieAgent,
    "gemini_cli": GemmieAgent,
    "gemmie_agent": GemmieAgent,
    "gemini_orchestrator": GemmieAgent,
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
    """Legacy factory function to create specialized agents (backwards compatibility)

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
            f"Unknown agent type: {agent_type}. Available types: {list(AGENT_REGISTRY.keys())}"
        )

    agent_class = AGENT_REGISTRY[agent_type]
    return agent_class(agent_type, llm_model)


# ============================================================================
# NEW SALES PIPELINE REGISTRY (v2.0)
# ============================================================================


class SalesPipelineRegistry:
    """
    Enhanced registry for sales/CRM agents

    Design Pattern: Service Locator + Factory + Singleton
    - Lazy initialization: Agents created only when needed
    - Singleton instances: Reuse agent instances for efficiency
    - Configuration injection: Support custom configs
    """

    _instances: Dict[str, Any] = {}
    _configs: Dict[str, Any] = {}

    @classmethod
    def configure(cls, agent_name: str, config: Dict[str, Any]) -> None:
        """
        Configure an agent before first use

        Args:
            agent_name: Name of agent to configure
            config: Configuration dictionary

        Example:
            SalesPipelineRegistry.configure("gmail_product", {
                "user_email": "user@example.com",
                "credentials_path": "config/gmail_credentials.json"
            })
        """
        cls._configs[agent_name] = config
        logger.info(f"Configured agent: {agent_name}")

    @classmethod
    def get_agent(cls, name: str, **kwargs) -> Any:
        """
        Get or create agent instance

        Args:
            name: Agent name (gmail_product, email, notion, n8n, product, tu_orchestrator, sales)
            **kwargs: Additional configuration parameters

        Returns:
            Agent instance

        Raises:
            ValueError: If agent name is unknown

        Example:
            gmail_agent = SalesPipelineRegistry.get_agent("gmail_product")
            notion_agent = SalesPipelineRegistry.get_agent("notion")
        """
        # Return cached instance if exists and no new kwargs
        if name in cls._instances and not kwargs:
            logger.debug(f"Returning cached instance: {name}")
            return cls._instances[name]

        # Merge default config with kwargs
        config = {**cls._configs.get(name, {}), **kwargs}

        # Create agent instance
        try:
            if name == "gmail_product":
                if not gmail_agent_available:
                    raise ImportError("GmailProductAgent not available")
                agent = cls._create_gmail_agent(config)
            elif name == "email":
                agent = cls._create_email_agent(config)
            elif name == "notion":
                if not notion_agent_available:
                    raise ImportError("NotionIntegrationAgent not available")
                agent = cls._create_notion_agent(config)
            elif name == "n8n":
                if not n8n_agent_available:
                    raise ImportError("N8nAutomationAgent not available")
                agent = cls._create_n8n_agent(config)
            elif name == "product":
                if not product_agent_available:
                    raise ImportError("ProductAgentH59 not available")
                agent = cls._create_product_agent(config)
            elif name == "tu_orchestrator":
                if not tu_orchestrator_available:
                    raise ImportError("MasterOrchestratorTu not available")
                agent = cls._create_tu_orchestrator(config)
            elif name == "sales":
                # SalesAgent is assembled from ProductAgentH59 components
                agent = cls._create_sales_agent(config)
            else:
                raise ValueError(f"Unknown agent: {name}")

            # Cache instance (unless explicitly disabled)
            if not kwargs.get("_no_cache", False):
                cls._instances[name] = agent

            logger.info(f"Created agent instance: {name}")
            return agent

        except Exception as e:
            logger.error(f"Failed to create agent '{name}': {e}")
            raise

    @classmethod
    def _create_gmail_agent(cls, config: Dict[str, Any]) -> Any:
        """Create GmailProductAgent instance"""
        if "user_email" in config:
            gmail_config = GmailConfig(**config)
        else:
            gmail_config = GmailConfig(
                user_email=config.get("user_email", "default@example.com"),
                credentials_path=config.get("credentials_path", "config/gmail_credentials.json"),
                token_path=config.get("token_path", "config/gmail_token.json"),
            )

        return GmailProductAgent(config=gmail_config)

    @classmethod
    def _create_email_agent(cls, config: Dict[str, Any]) -> EmailAgent:
        """Create EmailAgent instance"""
        agent_id = config.get("agent_id", "email_agent")
        llm_model = config.get("llm_model", None)
        return EmailAgent(agent_id=agent_id, llm_model=llm_model)

    @classmethod
    def _create_notion_agent(cls, config: Dict[str, Any]) -> Any:
        """Create NotionIntegrationAgent instance"""
        agent_id = config.get("agent_id", "notion_integration_agent")
        llm_model = config.get("llm_model", None)
        return NotionIntegrationAgent(agent_id=agent_id, llm_model=llm_model)

    @classmethod
    def _create_n8n_agent(cls, config: Dict[str, Any]) -> Any:
        """Create N8nAutomationAgent instance"""
        agent_id = config.get("agent_id", "n8n_automation")
        llm_model = config.get("llm_model", None)
        return N8nAutomationAgent(agent_id=agent_id, llm_model=llm_model)

    @classmethod
    def _create_product_agent(cls, config: Dict[str, Any]) -> Any:
        """Create ProductAgentH59 instance"""
        return ProductAgentH59()

    @classmethod
    def _create_tu_orchestrator(cls, config: Dict[str, Any]) -> Optional[Any]:
        """Create MasterOrchestratorTu instance"""
        agent_id = config.get("agent_id", "master_tu_orchestrator")
        return MasterOrchestratorTu(agent_id=agent_id)

    @classmethod
    def _create_sales_agent(cls, config: Dict[str, Any]) -> Any:
        """
        Create SalesAgent from ProductAgentH59 components

        Note: SalesAgent doesn't exist as a standalone class yet.
        For now, we return ProductAgentH59 which contains lead scoring logic.

        Future: Implement dedicated SalesAgent wrapper
        """
        logger.info("Creating SalesAgent from ProductAgentH59 components")
        return cls._create_product_agent(config)

    @classmethod
    def list_agents(cls) -> Dict[str, Dict[str, Any]]:
        """List all available sales pipeline agents with their capabilities"""
        return {
            "gmail_product": {
                "class": "GmailProductAgent",
                "module": "aican.agents.gmail_product_agent",
                "capabilities": [
                    "email_classification",
                    "response_generation",
                    "ml_style_learning",
                    "sentiment_analysis",
                    "auto_reply",
                ],
                "available": gmail_agent_available,
                "production_ready": True,
                "loc": 1046,
            },
            "notion": {
                "class": "NotionIntegrationAgent",
                "module": "aican.agents.notion_integration_agent",
                "capabilities": [
                    "page_creation",
                    "database_operations",
                    "workflow_sync",
                    "multi_llm_support",
                ],
                "available": notion_agent_available,
                "production_ready": True,
                "loc": 1030,
            },
            "n8n": {
                "class": "N8nAutomationAgent",
                "module": "aican.agents.n8n_automation_agent",
                "capabilities": [
                    "workflow_design",
                    "node_configuration",
                    "api_integration",
                    "monitoring_setup",
                ],
                "available": n8n_agent_available,
                "production_ready": True,
                "loc": 1096,
            },
            "product": {
                "class": "ProductAgentH59",
                "module": "aican.agents.product_agent_h59",
                "capabilities": [
                    "offer_generation",
                    "lead_scoring",
                    "tier_recommendation",
                    "roi_estimation",
                ],
                "available": product_agent_available,
                "production_ready": True,
                "loc": 100,
            },
            "tu_orchestrator": {
                "class": "MasterOrchestratorTu",
                "module": "aican.agents.master_orchestrator_tu",
                "capabilities": [
                    "ceo_task_handling",
                    "strategic_planning",
                    "agent_delegation",
                    "decision_making",
                ],
                "available": tu_orchestrator_available,
                "production_ready": True,
                "loc": 200,
            },
            "sales": {
                "class": "SalesAgent (via ProductAgentH59)",
                "module": "aican.agents.registry",
                "capabilities": [
                    "lead_qualification",
                    "bant_scoring",
                    "offer_recommendation",
                ],
                "available": product_agent_available,
                "production_ready": False,  # Needs dedicated wrapper
                "loc": 0,  # Uses ProductAgentH59
            },
        }

    @classmethod
    def reset(cls) -> None:
        """Reset all cached instances (useful for testing)"""
        cls._instances.clear()
        cls._configs.clear()
        logger.info("Sales pipeline registry reset")


# Convenience functions for sales pipeline agents
def get_sales_agent(name: str, **kwargs) -> Any:
    """Get sales pipeline agent instance"""
    return SalesPipelineRegistry.get_agent(name, **kwargs)


def configure_sales_agent(name: str, config: Dict[str, Any]) -> None:
    """Configure sales pipeline agent"""
    SalesPipelineRegistry.configure(name, config)


def list_sales_agents() -> Dict[str, Dict[str, Any]]:
    """List all available sales pipeline agents"""
    return SalesPipelineRegistry.list_agents()
