"""
AiCan Integrations Module

External service integrations following industry best practices:
- GitHub: Issue-based bus (AWS EventBridge pattern)
- Future: Slack, Discord, email notifications
"""

from .github_bus import GitHubBusClient

__all__ = ['GitHubBusClient']
