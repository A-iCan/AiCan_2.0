"""
Stub Agent Hub Client: In-memory implementation for POC.

This allows testing the BaseAgent lifecycle without a full hub service.
"""

from __future__ import annotations
from typing import List, Optional, Dict
from datetime import datetime, timezone
import uuid
from .schema import AgentEvent, EventType, Priority
from .client import AgentHubClient


class StubAgentHubClient(AgentHubClient):
    """
    In-memory stub implementation of AgentHubClient.
    
    Useful for:
    - Local development
    - Testing BaseAgent lifecycle
    - POC before building full hub service
    """

    def __init__(self):
        """Initialize in-memory event store."""
        super().__init__(hub_url=None)
        self._events: Dict[str, AgentEvent] = {}
        self._conversations: Dict[str, List[str]] = {}  # conversation_id -> [event_ids]

    def fetch_events_for_agent(
        self, agent_id: str, max_events: int = 10, state: Optional[str] = None
    ) -> List[AgentEvent]:
        """Fetch events targeted to this agent."""
        events = []
        for event in self._events.values():
            # Check if event targets this agent
            if agent_id in event.targets or "team:all" in event.targets:
                if state is None or event.state == state:
                    events.append(event)
                    if len(events) >= max_events:
                        break
        
        # Sort by priority (P0 first) and created_at
        events.sort(key=lambda e: (e.priority == "P0", e.created_at), reverse=True)
        return events[:max_events]

    def publish_event(self, event: AgentEvent) -> str:
        """Publish a new event."""
        if not event.event_id:
            event.event_id = f"evt_{uuid.uuid4().hex[:12]}"
        
        if not event.created_at:
            event.created_at = datetime.now(timezone.utc).isoformat()
        
        self._events[event.event_id] = event
        
        # Track conversation
        if event.conversation_id not in self._conversations:
            self._conversations[event.conversation_id] = []
        self._conversations[event.conversation_id].append(event.event_id)
        
        return event.event_id

    def ack_event(self, event_id: str, new_state: str, by: str) -> None:
        """Acknowledge an event and update its state."""
        if event_id in self._events:
            self._events[event_id].state = new_state
            # Update metadata with ack info
            if "acks" not in self._events[event_id].metadata:
                self._events[event_id].metadata["acks"] = []
            self._events[event_id].metadata["acks"].append({
                "by": by,
                "at": datetime.now(timezone.utc).isoformat(),
                "state": new_state
            })

    def update_event_metadata(self, event_id: str, metadata: dict) -> None:
        """Update event metadata."""
        if event_id in self._events:
            self._events[event_id].metadata.update(metadata)

    def get_event(self, event_id: str) -> Optional[AgentEvent]:
        """Get a specific event by ID."""
        return self._events.get(event_id)

    def list_events(
        self, conversation_id: Optional[str] = None, state: Optional[str] = None
    ) -> List[AgentEvent]:
        """List all events (optionally filtered)."""
        events = list(self._events.values())
        if conversation_id:
            events = [e for e in events if e.conversation_id == conversation_id]
        if state:
            events = [e for e in events if e.state == state]
        return sorted(events, key=lambda e: e.created_at)

