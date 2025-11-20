"""
Agent Hub Client: Thin client for the Agent Hub service.

This abstracts away the transport layer (HTTP, DB, Redis, etc.)
and provides a clean interface for agents to interact with the hub.
"""

from __future__ import annotations
from typing import List, Optional
from .schema import AgentEvent


class AgentHubClient:
    """
    Thin client for the Agent Hub service.
    
    TODO: implement HTTP / DB / Redis calls as needed.
    For now, this is a stub that can be backed by:
    - In-memory store (for POC)
    - SQLite (for local dev)
    - Postgres/Redis (for production)
    - HTTP API (for distributed hub)
    """

    def __init__(self, hub_url: Optional[str] = None):
        """
        Initialize client.
        
        Args:
            hub_url: URL of Agent Hub service (None = use in-memory stub)
        """
        self.hub_url = hub_url
        # TODO: Initialize connection based on hub_url

    def fetch_events_for_agent(
        self, agent_id: str, max_events: int = 10, state: Optional[str] = None
    ) -> List[AgentEvent]:
        """
        Fetch events targeted to this agent.
        
        Args:
            agent_id: Agent identifier (e.g., "agent:planner", "agent:cu3")
            max_events: Maximum number of events to return
            state: Optional state filter (e.g., "NEW", "CLAIMED")
        
        Returns:
            List of AgentEvent objects
        """
        raise NotImplementedError(
            "Subclass or configure AgentHubClient with a concrete implementation"
        )

    def publish_event(self, event: AgentEvent) -> str:
        """
        Publish a new event to the hub.
        
        Args:
            event: AgentEvent to publish
        
        Returns:
            event_id (may be generated if not set)
        """
        raise NotImplementedError(
            "Subclass or configure AgentHubClient with a concrete implementation"
        )

    def ack_event(self, event_id: str, new_state: str, by: str) -> None:
        """
        Acknowledge an event and update its state.
        
        Args:
            event_id: ID of event to acknowledge
            new_state: New state (e.g., "CLAIMED", "IN_PROGRESS", "DONE")
            by: Agent ID claiming/updating the event
        """
        raise NotImplementedError(
            "Subclass or configure AgentHubClient with a concrete implementation"
        )

    def update_event_metadata(self, event_id: str, metadata: dict) -> None:
        """
        Update event metadata (e.g., progress, metrics).
        
        Args:
            event_id: ID of event to update
            metadata: Metadata dict to merge
        """
        raise NotImplementedError(
            "Subclass or configure AgentHubClient with a concrete implementation"
        )

