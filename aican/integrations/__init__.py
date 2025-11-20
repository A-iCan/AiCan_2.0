"""
AiCan Integrations Module

External service integrations following industry best practices:
- GitHub: Issue-based bus (AWS EventBridge pattern)
- Read: Story generation and pipeline orchestration
- Future: Slack, Discord, email notifications
"""

from .github_bus import GitHubBusClient
from .read_client import (
    ReadClient,
    StoryRequest,
    StoryResponse,
    StoryStyle,
    StoryManifest,
    SlideData,
    ServiceHealth,
    PipelineResponse,
    ReadAPIError,
    ReadConnectionError,
    ReadValidationError,
)

__all__ = [
    'GitHubBusClient',
    'ReadClient',
    'StoryRequest',
    'StoryResponse',
    'StoryStyle',
    'StoryManifest',
    'SlideData',
    'ServiceHealth',
    'PipelineResponse',
    'ReadAPIError',
    'ReadConnectionError',
    'ReadValidationError',
]
