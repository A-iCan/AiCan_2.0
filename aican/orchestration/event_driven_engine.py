"""Event-driven engine for AiCan orchestration."""


class EventType:
    """Event types in the system."""

    WORKFLOW_START = "workflow_start"
    WORKFLOW_COMPLETE = "workflow_complete"
    WORKFLOW_ERROR = "workflow_error"
    TASK_START = "task_start"
    TASK_COMPLETE = "task_complete"
    TASK_ERROR = "task_error"
    AGENT_READY = "agent_ready"
    AGENT_BUSY = "agent_busy"
    SYSTEM_ALERT = "system_alert"

    @staticmethod
    def is_valid(event_type):
        """Check if event type is valid."""
        valid_types = [
            "workflow_start", "workflow_complete", "workflow_error",
            "task_start", "task_complete", "task_error",
            "agent_ready", "agent_busy", "system_alert"
        ]
        return event_type in valid_types


class EventPriority:
    """Priority levels for events."""

    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"

    @staticmethod
    def is_valid(priority):
        """Check if priority is valid."""
        valid_priorities = ["critical", "high", "normal", "low"]
        return priority in valid_priorities


class Event:
    """Represents an event in the system."""

    def __init__(self, event_type, data=None, source=None):
        self.event_type = event_type
        self.data = data or {}
        self.source = source
        self.timestamp = None

    def to_dict(self):
        """Convert event to dictionary."""
        return {
            "type": self.event_type,
            "data": self.data,
            "source": self.source
        }


class EventDrivenEngine:
    """Event-driven execution engine."""

    def __init__(self):
        self.event_handlers = {}

    def register_handler(self, event_type, handler):
        """Register event handler."""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)

    def emit(self, event_type, data=None):
        """Emit event."""
        results = []
        if event_type in self.event_handlers:
            for handler in self.event_handlers[event_type]:
                results.append(handler(data))
        return {"event": event_type, "handled": len(results)}

    def get_handlers(self, event_type):
        """Get handlers for event type."""
        return self.event_handlers.get(event_type, [])


class EventType:
    """Event type enumeration."""
    
    WORKFLOW_START = "workflow_start"
    WORKFLOW_COMPLETE = "workflow_complete"
    WORKFLOW_FAILED = "workflow_failed"
    TASK_START = "task_start"
    TASK_COMPLETE = "task_complete"
    TASK_FAILED = "task_failed"
    AGENT_MESSAGE = "agent_message"
    SYSTEM_EVENT = "system_event"
    
    @staticmethod
    def is_valid(event_type):
        """Check if event type is valid."""
        valid_types = [
            "workflow_start", "workflow_complete", "workflow_failed",
            "task_start", "task_complete", "task_failed",
            "agent_message", "system_event"
        ]
        return event_type in valid_types


class EventDrivenOrchestrationEngine:
    """Event-driven orchestration engine."""
    
    def __init__(self):
        self.events = []
        self.handlers = {}
    
    def register_handler(self, event_type, handler):
        """Register event handler."""
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        self.handlers[event_type].append(handler)
    
    async def emit_event(self, event):
        """Emit an event."""
        self.events.append(event)
        return {"emitted": True}
    
    async def process_event(self, event):
        """Process an event."""
        return {"processed": True}
