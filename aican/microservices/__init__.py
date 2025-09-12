"""
AiCan 2.0 Microservices Architecture
Based on Google's microservices patterns and AWS Bedrock architecture
"""

from .service_mesh import ServiceMesh, ServiceDiscovery
from .agent_mesh import AgentMesh, AgentService
from .resource_manager import ResourceManager, ResourceAllocator
from .event_bus import EventBus, EventPublisher, EventSubscriber

__all__ = [
    "ServiceMesh",
    "ServiceDiscovery", 
    "AgentMesh",
    "AgentService",
    "ResourceManager",
    "ResourceAllocator",
    "EventBus",
    "EventPublisher",
    "EventSubscriber"
]
