"""
AiCan Python SDK Client

Minimal client library for interacting with the AiCan API.
Provides type-safe interfaces for:
- Health checks
- Master workflow execution
- Social media publishing
- Product/sales agent operations

Example:
    >>> from aican_client import AicanClient
    >>> client = AicanClient(base_url="https://aican-api.run.app")
    >>> print(client.health())
    {'status': 'healthy'}
"""

from .client import AicanClient

__all__ = ["AicanClient"]
__version__ = "0.1.0"

__version__ = "0.1.0"
__all__ = ["AiCanClient", "AiCanException", "WorkflowRequest", "AgentRequest"]
