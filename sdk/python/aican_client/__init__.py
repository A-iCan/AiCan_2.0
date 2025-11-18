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
AiCan Python Client Library

Official Python SDK for the AiCan API.

Example:
    >>> from aican_client import AiCanClient
    >>> client = AiCanClient(base_url="https://aican-api-XXX.run.app")
    >>> health = client.health()
    >>> print(health["status"])
    ok
"""

from .client import AiCanClient, AiCanException, WorkflowRequest, AgentRequest

__version__ = "0.1.0"
__all__ = ["AiCanClient", "AiCanException", "WorkflowRequest", "AgentRequest"]
