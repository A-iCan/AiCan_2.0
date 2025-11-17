"""
AiCan N8N Integration Module

Centralized N8N workflow management and registry.
"""

from aican.n8n.workflow_registry import N8nWorkflowRegistry
from aican.n8n.webhook_manager import WebhookManager

__all__ = [
    "N8nWorkflowRegistry",
    "WebhookManager",
]
