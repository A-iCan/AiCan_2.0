#!/usr/bin/env python3
"""
Model Context Protocol (MCP) Integration
Implements Anthropic's Model Context Protocol for enhanced agent communication
and long-term context management across distributed agent systems
"""

import asyncio
import json
import logging
import uuid
import time
from typing import Dict, List, Any, Optional, Union, Callable, AsyncIterator, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import weakref
import threading
from concurrent.futures import ThreadPoolExecutor
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

logger = logging.getLogger(__name__)

class MCPMessageType(Enum):
    """MCP message types"""
    CONTEXT_REQUEST = "context_request"
    CONTEXT_RESPONSE = "context_response"
    CONTEXT_UPDATE = "context_update"
    CONTEXT_SUBSCRIBE = "context_subscribe"
    CONTEXT_UNSUBSCRIBE = "context_unsubscribe"
    RESOURCE_REQUEST = "resource_request"
    RESOURCE_RESPONSE = "resource_response"
    TOOL_CALL = "tool_call"
    TOOL_RESPONSE = "tool_response"
    SESSION_START = "session_start"
    SESSION_END = "session_end"
    HEARTBEAT = "heartbeat"
    ERROR = "error"

class MCPContextScope(Enum):
    """Context scope levels"""
    SESSION = "session"
    AGENT = "agent"
    WORKFLOW = "workflow"
    GLOBAL = "global"

@dataclass
class MCPMessage:
    """MCP protocol message"""
    message_id: str
    message_type: MCPMessageType
    sender_id: str
    recipient_id: Optional[str]
    timestamp: datetime
    payload: Dict[str, Any]
    context_scope: MCPContextScope = MCPContextScope.SESSION
    correlation_id: Optional[str] = None
    session_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "message_id": self.message_id,
            "message_type": self.message_type.value,
            "sender_id": self.sender_id,
            "recipient_id": self.recipient_id,
            "timestamp": self.timestamp.isoformat(),
            "payload": self.payload,
            "context_scope": self.context_scope.value,
            "correlation_id": self.correlation_id,
            "session_id": self.session_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MCPMessage':
        return cls(
            message_id=data["message_id"],
            message_type=MCPMessageType(data["message_type"]),
            sender_id=data["sender_id"],
            recipient_id=data.get("recipient_id"),
            timestamp=datetime.fromisoformat(data["timestamp"]),
            payload=data["payload"],
            context_scope=MCPContextScope(data.get("context_scope", "session")),
            correlation_id=data.get("correlation_id"),
            session_id=data.get("session_id")
        )

@dataclass
class MCPContext:
    """MCP context container"""
    context_id: str
    scope: MCPContextScope
    data: Dict[str, Any]
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime] = None
    access_count: int = 0
    subscribers: Set[str] = field(default_factory=set)
    
    def update(self, data: Dict[str, Any], metadata: Dict[str, Any] = None):
        """Update context data"""
        self.data.update(data)
        if metadata:
            self.metadata.update(metadata)
        self.updated_at = datetime.now()
        self.access_count += 1
    
    def is_expired(self) -> bool:
        """Check if context is expired"""
        return self.expires_at and datetime.now() > self.expires_at
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "context_id": self.context_id,
            "scope": self.scope.value,
            "data": self.data,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "access_count": self.access_count,
            "subscribers": list(self.subscribers)
        }

class MCPResource:
    """MCP resource abstraction"""
    
    def __init__(self, resource_id: str, resource_type: str, data: Any, metadata: Dict[str, Any] = None):
        self.resource_id = resource_id
        self.resource_type = resource_type
        self.data = data
        self.metadata = metadata or {}
        self.created_at = datetime.now()
        self.access_count = 0
    
    async def read(self) -> Any:
        """Read resource data"""
        self.access_count += 1
        return self.data
    
    async def write(self, data: Any):
        """Write resource data"""
        self.data = data
        self.access_count += 1
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "resource_id": self.resource_id,
            "resource_type": self.resource_type,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "access_count": self.access_count
        }

class MCPSession:
    """MCP session management"""
    
    def __init__(self, session_id: str, agent_id: str):
        self.session_id = session_id
        self.agent_id = agent_id
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        self.contexts: Dict[str, MCPContext] = {}
        self.resources: Dict[str, MCPResource] = {}
        self.message_history: List[MCPMessage] = []
        self.active = True
        
    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = datetime.now()
    
    def add_context(self, context: MCPContext):
        """Add context to session"""
        self.contexts[context.context_id] = context
        self.update_activity()
    
    def get_context(self, context_id: str) -> Optional[MCPContext]:
        """Get context by ID"""
        context = self.contexts.get(context_id)
        if context and not context.is_expired():
            context.access_count += 1
            self.update_activity()
            return context
        return None
    
    def add_message(self, message: MCPMessage):
        """Add message to history"""
        self.message_history.append(message)
        # Keep only recent messages
        if len(self.message_history) > 1000:
            self.message_history = self.message_history[-500:]
        self.update_activity()
    
    def is_expired(self, timeout_hours: int = 24) -> bool:
        """Check if session is expired"""
        return datetime.now() - self.last_activity > timedelta(hours=timeout_hours)

class MCPHandler:
    """Base MCP message handler"""
    
    async def handle(self, message: MCPMessage, session: MCPSession) -> Optional[MCPMessage]:
        """Handle MCP message"""
        handler_name = f"handle_{message.message_type.value}"
        handler = getattr(self, handler_name, None)
        
        if handler:
            return await handler(message, session)
        else:
            logger.warning(f"No handler for message type: {message.message_type.value}")
            return None

class MCPServerCore:
    """Core MCP server implementation"""
    
    def __init__(self, server_id: str = None):
        self.server_id = server_id or f"mcp-server-{uuid.uuid4().hex[:8]}"
        self.sessions: Dict[str, MCPSession] = {}
        self.global_contexts: Dict[str, MCPContext] = {}
        self.global_resources: Dict[str, MCPResource] = {}
        self.handlers: List[MCPHandler] = []
        self.subscribers: Dict[str, Set[str]] = {}  # context_id -> agent_ids
        self.running = False
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=10, thread_name_prefix="MCP")
        
        # Statistics
        self.messages_processed = 0
        self.contexts_created = 0
        self.sessions_created = 0
        
        logger.info(f"MCP server initialized: {self.server_id}")
    
    def add_handler(self, handler: MCPHandler):
        """Add message handler"""
        self.handlers.append(handler)
        logger.debug(f"Added MCP handler: {handler.__class__.__name__}")
    
    async def start_session(self, agent_id: str) -> str:
        """Start new MCP session"""
        session_id = f"session-{uuid.uuid4().hex}"
        session = MCPSession(session_id, agent_id)
        
        with self._lock:
            self.sessions[session_id] = session
            self.sessions_created += 1
        
        logger.info(f"Started MCP session {session_id} for agent {agent_id}")
        return session_id
    
    async def end_session(self, session_id: str):
        """End MCP session"""
        with self._lock:
            session = self.sessions.pop(session_id, None)
        
        if session:
            session.active = False
            logger.info(f"Ended MCP session {session_id}")
    
    async def process_message(self, message: MCPMessage) -> Optional[MCPMessage]:
        """Process incoming MCP message"""
        try:
            # Get session
            session = None
            if message.session_id:
                session = self.sessions.get(message.session_id)
                if session:
                    session.add_message(message)
            
            # Process with handlers
            response = None
            for handler in self.handlers:
                try:
                    response = await handler.handle(message, session)
                    if response:
                        break
                except Exception as e:
                    logger.error(f"Handler {handler.__class__.__name__} failed: {e}")
            
            # Default handling if no handler processed it
            if not response:
                response = await self._default_handle(message, session)
            
            self.messages_processed += 1
            return response
            
        except Exception as e:
            logger.error(f"Error processing MCP message: {e}")
            return MCPMessage(
                message_id=str(uuid.uuid4()),
                message_type=MCPMessageType.ERROR,
                sender_id=self.server_id,
                recipient_id=message.sender_id,
                timestamp=datetime.now(),
                payload={"error": str(e), "original_message_id": message.message_id}
            )
    
    async def _default_handle(self, message: MCPMessage, session: Optional[MCPSession]) -> Optional[MCPMessage]:
        """Default message handling"""
        
        if message.message_type == MCPMessageType.CONTEXT_REQUEST:
            return await self._handle_context_request(message, session)
        elif message.message_type == MCPMessageType.CONTEXT_UPDATE:
            return await self._handle_context_update(message, session)
        elif message.message_type == MCPMessageType.CONTEXT_SUBSCRIBE:
            return await self._handle_context_subscribe(message, session)
        elif message.message_type == MCPMessageType.RESOURCE_REQUEST:
            return await self._handle_resource_request(message, session)
        elif message.message_type == MCPMessageType.HEARTBEAT:
            return await self._handle_heartbeat(message, session)
        else:
            logger.warning(f"Unhandled message type: {message.message_type.value}")
            return None
    
    async def _handle_context_request(self, message: MCPMessage, session: Optional[MCPSession]) -> MCPMessage:
        """Handle context request"""
        context_id = message.payload.get("context_id")
        
        # Try session context first
        context = None
        if session and context_id in session.contexts:
            context = session.get_context(context_id)
        
        # Try global context
        if not context and context_id in self.global_contexts:
            context = self.global_contexts[context_id]
            if not context.is_expired():
                context.access_count += 1
            else:
                context = None
        
        if context:
            payload = {
                "context_id": context_id,
                "context": context.to_dict(),
                "success": True
            }
        else:
            payload = {
                "context_id": context_id,
                "success": False,
                "error": "Context not found"
            }
        
        return MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MCPMessageType.CONTEXT_RESPONSE,
            sender_id=self.server_id,
            recipient_id=message.sender_id,
            timestamp=datetime.now(),
            payload=payload,
            correlation_id=message.message_id
        )
    
    async def _handle_context_update(self, message: MCPMessage, session: Optional[MCPSession]) -> MCPMessage:
        """Handle context update"""
        context_id = message.payload.get("context_id")
        context_data = message.payload.get("data", {})
        context_metadata = message.payload.get("metadata", {})
        scope = MCPContextScope(message.payload.get("scope", "session"))
        
        # Find or create context
        context = None
        
        if scope == MCPContextScope.SESSION and session:
            context = session.contexts.get(context_id)
        elif scope in [MCPContextScope.GLOBAL, MCPContextScope.WORKFLOW]:
            context = self.global_contexts.get(context_id)
        
        if context:
            # Update existing context
            context.update(context_data, context_metadata)
        else:
            # Create new context
            context = MCPContext(
                context_id=context_id,
                scope=scope,
                data=context_data,
                metadata=context_metadata,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            if scope == MCPContextScope.SESSION and session:
                session.add_context(context)
            else:
                self.global_contexts[context_id] = context
            
            self.contexts_created += 1
        
        # Notify subscribers
        await self._notify_subscribers(context_id, context)
        
        return MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MCPMessageType.CONTEXT_RESPONSE,
            sender_id=self.server_id,
            recipient_id=message.sender_id,
            timestamp=datetime.now(),
            payload={
                "context_id": context_id,
                "success": True,
                "updated": True
            },
            correlation_id=message.message_id
        )
    
    async def _handle_context_subscribe(self, message: MCPMessage, session: Optional[MCPSession]) -> MCPMessage:
        """Handle context subscription"""
        context_id = message.payload.get("context_id")
        subscribe = message.payload.get("subscribe", True)
        
        with self._lock:
            if subscribe:
                if context_id not in self.subscribers:
                    self.subscribers[context_id] = set()
                self.subscribers[context_id].add(message.sender_id)
                success = True
                action = "subscribed"
            else:
                if context_id in self.subscribers:
                    self.subscribers[context_id].discard(message.sender_id)
                    if not self.subscribers[context_id]:
                        del self.subscribers[context_id]
                success = True
                action = "unsubscribed"
            
        return MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MCPMessageType.CONTEXT_RESPONSE,
            sender_id=self.server_id,
            recipient_id=message.sender_id,
            timestamp=datetime.now(),
            payload={
                "context_id": context_id,
                "success": success,
                "action": action
            },
            correlation_id=message.message_id
        )
    
    async def _handle_resource_request(self, message: MCPMessage, session: Optional[MCPSession]) -> MCPMessage:
        """Handle resource request"""
        resource_id = message.payload.get("resource_id")
        operation = message.payload.get("operation", "read")  # read, write, list
        
        resource = None
        if session and resource_id in session.resources:
            resource = session.resources[resource_id]
        elif resource_id in self.global_resources:
            resource = self.global_resources[resource_id]
        
        if operation == "read" and resource:
            data = await resource.read()
            payload = {
                "resource_id": resource_id,
                "success": True,
                "data": data,
                "metadata": resource.metadata
            }
        elif operation == "list":
            # List available resources
            resources = []
            if session:
                resources.extend([r.to_dict() for r in session.resources.values()])
            resources.extend([r.to_dict() for r in self.global_resources.values()])
            
            payload = {
                "success": True,
                "resources": resources
            }
        else:
            payload = {
                "resource_id": resource_id,
                "success": False,
                "error": "Resource not found or operation not supported"
            }
        
        return MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MCPMessageType.RESOURCE_RESPONSE,
            sender_id=self.server_id,
            recipient_id=message.sender_id,
            timestamp=datetime.now(),
            payload=payload,
            correlation_id=message.message_id
        )
    
    async def _handle_heartbeat(self, message: MCPMessage, session: Optional[MCPSession]) -> MCPMessage:
        """Handle heartbeat"""
        if session:
            session.update_activity()
        
        return MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MCPMessageType.HEARTBEAT,
            sender_id=self.server_id,
            recipient_id=message.sender_id,
            timestamp=datetime.now(),
            payload={"status": "alive"},
            correlation_id=message.message_id
        )
    
    async def _notify_subscribers(self, context_id: str, context: MCPContext):
        """Notify context subscribers"""
        subscribers = self.subscribers.get(context_id, set())
        
        for subscriber_id in subscribers:
            try:
                notification = MCPMessage(
                    message_id=str(uuid.uuid4()),
                    message_type=MCPMessageType.CONTEXT_UPDATE,
                    sender_id=self.server_id,
                    recipient_id=subscriber_id,
                    timestamp=datetime.now(),
                    payload={
                        "context_id": context_id,
                        "context": context.to_dict(),
                        "notification": True
                    }
                )
                
                # In a real implementation, this would send to the subscriber
                logger.debug(f"Notifying subscriber {subscriber_id} of context update: {context_id}")
                
            except Exception as e:
                logger.error(f"Failed to notify subscriber {subscriber_id}: {e}")
    
    async def cleanup_expired(self):
        """Clean up expired sessions and contexts"""
        now = datetime.now()
        
        # Clean up expired sessions
        expired_sessions = [
            sid for sid, session in self.sessions.items()
            if session.is_expired()
        ]
        
        for session_id in expired_sessions:
            await self.end_session(session_id)
        
        # Clean up expired contexts
        expired_contexts = [
            cid for cid, context in self.global_contexts.items()
            if context.is_expired()
        ]
        
        for context_id in expired_contexts:
            del self.global_contexts[context_id]
            if context_id in self.subscribers:
                del self.subscribers[context_id]
        
        if expired_sessions or expired_contexts:
            logger.info(f"Cleaned up {len(expired_sessions)} sessions and {len(expired_contexts)} contexts")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get server statistics"""
        active_sessions = sum(1 for s in self.sessions.values() if s.active)
        
        return {
            "server_id": self.server_id,
            "messages_processed": self.messages_processed,
            "active_sessions": active_sessions,
            "total_sessions": len(self.sessions),
            "sessions_created": self.sessions_created,
            "global_contexts": len(self.global_contexts),
            "contexts_created": self.contexts_created,
            "global_resources": len(self.global_resources),
            "subscribers": {cid: len(subs) for cid, subs in self.subscribers.items()},
            "handlers": len(self.handlers)
        }

class MCPClient:
    """MCP client for agents"""
    
    def __init__(self, agent_id: str, server: MCPServerCore):
        self.agent_id = agent_id
        self.server = server
        self.session_id: Optional[str] = None
        self.subscriptions: Set[str] = set()
        
    async def connect(self) -> str:
        """Connect to MCP server"""
        self.session_id = await self.server.start_session(self.agent_id)
        logger.info(f"Agent {self.agent_id} connected to MCP server with session {self.session_id}")
        return self.session_id
    
    async def disconnect(self):
        """Disconnect from MCP server"""
        if self.session_id:
            await self.server.end_session(self.session_id)
            self.session_id = None
            self.subscriptions.clear()
    
    async def get_context(self, context_id: str) -> Optional[Dict[str, Any]]:
        """Get context from server"""
        message = MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MCPMessageType.CONTEXT_REQUEST,
            sender_id=self.agent_id,
            recipient_id=None,
            timestamp=datetime.now(),
            payload={"context_id": context_id},
            session_id=self.session_id
        )
        
        response = await self.server.process_message(message)
        if response and response.payload.get("success"):
            return response.payload.get("context")
        return None
    
    async def update_context(self, context_id: str, data: Dict[str, Any], 
                           metadata: Dict[str, Any] = None, 
                           scope: MCPContextScope = MCPContextScope.SESSION) -> bool:
        """Update context on server"""
        message = MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MCPMessageType.CONTEXT_UPDATE,
            sender_id=self.agent_id,
            recipient_id=None,
            timestamp=datetime.now(),
            payload={
                "context_id": context_id,
                "data": data,
                "metadata": metadata or {},
                "scope": scope.value
            },
            session_id=self.session_id
        )
        
        response = await self.server.process_message(message)
        return response and response.payload.get("success", False)
    
    async def subscribe_context(self, context_id: str) -> bool:
        """Subscribe to context updates"""
        message = MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MCPMessageType.CONTEXT_SUBSCRIBE,
            sender_id=self.agent_id,
            recipient_id=None,
            timestamp=datetime.now(),
            payload={"context_id": context_id, "subscribe": True},
            session_id=self.session_id
        )
        
        response = await self.server.process_message(message)
        if response and response.payload.get("success"):
            self.subscriptions.add(context_id)
            return True
        return False
    
    async def get_resource(self, resource_id: str) -> Optional[Any]:
        """Get resource from server"""
        message = MCPMessage(
            message_id=str(uuid.uuid4()),
            message_type=MCPMessageType.RESOURCE_REQUEST,
            sender_id=self.agent_id,
            recipient_id=None,
            timestamp=datetime.now(),
            payload={"resource_id": resource_id, "operation": "read"},
            session_id=self.session_id
        )
        
        response = await self.server.process_message(message)
        if response and response.payload.get("success"):
            return response.payload.get("data")
        return None

# Global MCP server instance
_mcp_server = None

def get_mcp_server() -> MCPServerCore:
    """Get global MCP server instance"""
    global _mcp_server
    if _mcp_server is None:
        _mcp_server = MCPServerCore()
    return _mcp_server

async def create_mcp_client(agent_id: str) -> MCPClient:
    """Create MCP client for agent"""
    server = get_mcp_server()
    client = MCPClient(agent_id, server)
    await client.connect()
    return client

async def main():
    """Demo and testing of MCP integration"""
    logging.basicConfig(level=logging.INFO)
    
    # Create server
    server = MCPServerCore("test-server")
    
    # Create clients
    client1 = MCPClient("agent-1", server)
    client2 = MCPClient("agent-2", server)
    
    await client1.connect()
    await client2.connect()
    
    print("MCP Integration Demo")
    print("=" * 50)
    
    # Test context sharing
    context_data = {
        "workflow_state": "processing",
        "current_step": 3,
        "parameters": {"batch_size": 100}
    }
    
    print("Agent 1 updating shared context...")
    success = await client1.update_context(
        "workflow-123", 
        context_data, 
        {"created_by": "agent-1"},
        MCPContextScope.GLOBAL
    )
    print(f"Context update success: {success}")
    
    print("\nAgent 2 subscribing to context...")
    sub_success = await client2.subscribe_context("workflow-123")
    print(f"Subscription success: {sub_success}")
    
    print("\nAgent 2 retrieving context...")
    context = await client2.get_context("workflow-123")
    print(f"Retrieved context: {context}")
    
    # Show server stats
    print("\n" + "=" * 50)
    stats = server.get_stats()
    print("Server Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Cleanup
    await client1.disconnect()
    await client2.disconnect()
    
    print("\nMCP Demo completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())