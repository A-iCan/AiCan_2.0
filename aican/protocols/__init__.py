"""
AiCan Protocol Implementations

Provides standardized protocol support for ecosystem interoperability:
- A2A (Agent-to-Agent): Cross-platform agent communication
- MCP (Model Context Protocol): Universal LLM model access
- Native: Direct integration with Anthropic, OpenAI, etc.
"""

from aican.protocols.a2a_client import A2AProtocol, AgentMetadata
from aican.protocols.mcp_client import MCPClient, ModelMetadata
from aican.protocols.model_registry import ModelRegistry

__all__ = [
    "A2AProtocol",
    "AgentMetadata",
    "MCPClient",
    "ModelMetadata",
    "ModelRegistry",
]
