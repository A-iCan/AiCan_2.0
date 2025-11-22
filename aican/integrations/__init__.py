"""
AiCan Integrations Module

External service integrations following industry best practices:
- GitHub: Issue-based bus (AWS EventBridge pattern)
- Read: Storybook generation (type-safe SDK)
- Future: Slack, Discord, email notifications
"""

from .github_bus import GitHubBusClient
from .read_client import ReadClient, StoryRequest, StoryResponse, StoryStyle

__all__ = ['GitHubBusClient', 'ReadClient', 'StoryRequest', 'StoryResponse', 'StoryStyle']
