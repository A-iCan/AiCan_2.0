"""
Team Bus Schema v2.0
SSOT for all bus message structures and validation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

try:
    from pydantic import BaseModel, Field, validator
    PYDANTIC_AVAILABLE = True
except ImportError:
    # Fallback to dataclasses if pydantic not available
    PYDANTIC_AVAILABLE = False
    # Create minimal BaseModel-like class using dataclasses
    from dataclasses import dataclass as _dataclass
    class BaseModel:
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)
        def dict(self):
            return {k: v for k, v in self.__dict__.items() if not k.startswith('_')}
    Field = lambda **kwargs: None
    validator = lambda *args, **kwargs: lambda f: f


class MessageType(str, Enum):
    """Bus message types."""
    TASK = "TASK"
    FYI = "FYI"
    STATUS = "STATUS"
    DIRECTIVE = "DIRECTIVE"
    QUESTION = "QUESTION"
    ACK = "ACK"


class MessageState(str, Enum):
    """Message lifecycle states."""
    NEW = "NEW"
    CLAIMED = "CLAIMED"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"
    CLOSED = "CLOSED"
    BLOCKED = "BLOCKED"


class Priority(str, Enum):
    """Task priority levels."""
    P0 = "P0"  # Critical, blocking
    P1 = "P1"  # High priority
    P2 = "P2"  # Normal priority
    P3 = "P3"  # Low priority


class StateTransition:
    """Valid state transitions."""
    VALID_TRANSITIONS = {
        MessageState.NEW: [MessageState.CLAIMED, MessageState.BLOCKED],
        MessageState.CLAIMED: [MessageState.IN_PROGRESS, MessageState.NEW],
        MessageState.IN_PROGRESS: [MessageState.DONE, MessageState.BLOCKED, MessageState.CLAIMED],
        MessageState.DONE: [MessageState.CLOSED, MessageState.IN_PROGRESS],
        MessageState.BLOCKED: [MessageState.NEW, MessageState.CLAIMED],
        MessageState.CLOSED: [],  # Terminal state
    }

    @classmethod
    def is_valid(cls, from_state: MessageState, to_state: MessageState) -> bool:
        """Check if state transition is valid."""
        return to_state in cls.VALID_TRANSITIONS.get(from_state, [])


@dataclass
class MessageHistory:
    """History entry for a message state change."""
    by: str  # agent_id or user
    at: str  # ISO timestamp
    action: str  # State name or action
    note: Optional[str] = None


@dataclass
class MessageMetadata:
    """Metadata for bus messages."""
    priority: Priority = Priority.P2
    due: Optional[str] = None  # ISO timestamp
    tags: List[str] = field(default_factory=list)
    correlation_id: Optional[str] = None
    parent_message_id: Optional[str] = None


@dataclass
class BusMessage:
    """
    Team Bus Message Schema v2.0
    
    This is the canonical structure for all bus-fenced messages in Issue #525.
    """
    bus_version: str = "2.0"
    message_id: str = ""
    thread_id: Optional[str] = None  # For threading related messages
    sender: str = ""  # "teano" | "system" | "agent:planner" | "agent:coder" | etc.
    targets: List[str] = field(default_factory=list)  # ["agent:planner", "team:all"]
    type: str = ""  # MessageType enum value as string
    title: str = ""
    body: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    state: str = MessageState.NEW.value  # MessageState enum value as string
    assignee: Optional[str] = None
    history: List[Dict[str, Any]] = field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    def __post_init__(self):
        """Validate and set defaults after initialization."""
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        if not self.updated_at:
            self.updated_at = self.created_at
        # Convert enum types to strings if needed
        if isinstance(self.type, MessageType):
            self.type = self.type.value
        if isinstance(self.state, MessageState):
            self.state = self.state.value

    def add_history(self, by: str, action: str, note: Optional[str] = None):
        """Add a history entry."""
        entry = {
            "by": by,
            "at": datetime.utcnow().isoformat() + "Z",
            "action": action,
        }
        if note:
            entry["note"] = note
        self.history.append(entry)
        self.updated_at = datetime.utcnow().isoformat() + "Z"

    def transition_state(self, new_state: MessageState, by: str, note: Optional[str] = None) -> bool:
        """Attempt to transition to a new state. Returns True if successful."""
        current_state = MessageState(self.state) if isinstance(self.state, str) else self.state
        if not StateTransition.is_valid(current_state, new_state):
            return False
        old_state_str = current_state.value if isinstance(current_state, MessageState) else str(current_state)
        new_state_str = new_state.value if isinstance(new_state, MessageState) else str(new_state)
        self.add_history(by, f"{old_state_str} -> {new_state_str}", note)
        self.state = new_state_str
        return True

    def is_actionable_for(self, agent_id: str) -> bool:
        """Check if this message is actionable for the given agent."""
        state_val = self.state if isinstance(self.state, str) else self.state.value
        if state_val not in (MessageState.NEW.value, MessageState.IN_PROGRESS.value):
            return False
        if "team:all" in self.targets:
            return True
        if agent_id in self.targets:
            return True
        if self.assignee == agent_id:
            return True
        return False

    def to_bus_fence(self) -> str:
        """Convert to bus-fenced JSON string for GitHub comments."""
        import json
        payload = {
            "bus_version": self.bus_version,
            "message_id": self.message_id,
            "thread_id": self.thread_id,
            "sender": self.sender,
            "targets": self.targets,
            "type": self.type,
            "title": self.title,
            "body": self.body,
            "metadata": self.metadata,
            "state": self.state,
            "assignee": self.assignee,
            "history": self.history,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
        return f"```team-bus\n{json.dumps(payload, indent=2)}\n```"

    @classmethod
    def from_bus_fence(cls, fence_content: str) -> "BusMessage":
        """Parse a bus-fenced JSON block into a BusMessage."""
        import json
        data = json.loads(fence_content)
        return cls(**data)


@dataclass
class StatusMessage:
    """Structured STATUS message for agent reporting."""
    agent: str = ""
    phase: str = ""  # "ACK" | "STATUS" | "DIRECTIVE" | "ERROR"
    timestamp: str = ""
    execution_report: Dict[str, Any] = field(default_factory=dict)
    extra_report: Optional[Dict[str, Any]] = None
    tasks_touched: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    correlation_id: Optional[str] = None

    def to_bus_fence(self) -> str:
        """Convert to bus-fenced JSON string."""
        import json
        payload = {
            "agent": self.agent,
            "phase": self.phase,
            "timestamp": self.timestamp,
            "execution_report": self.execution_report,
            "extra_report": self.extra_report,
            "tasks_touched": self.tasks_touched,
            "errors": self.errors,
            "correlation_id": self.correlation_id,
        }
        return f"```team-bus-status\n{json.dumps(payload, indent=2)}\n```"

