"""
Protocol Adapters for AI/O System

Implements protocol-specific adapters for integrating with existing AiCan 
communication protocols (MCP, ACP, ANP, A2A) and external protocols.
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Callable, AsyncIterator
from dataclasses import dataclass
import websockets
import aiohttp

# Import core components
from .core import (
    IOContext, IOResult, IOType, IOMetadata,
    AIOInterface, StreamHandler
)
from ..communication.protocol_layer import (
    ProtocolType, MessageType, ProtocolMessage,
    MessagePriority, CommunicationStatus
)


class AIOProtocol(ABC):
    """Abstract base class for AI/O protocol adapters"""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"{__name__}.{name}")
        self._handlers: Dict[str, Callable] = {}
        self._connected = False
        
    @abstractmethod
    async def connect(self, **kwargs) -> bool:
        """Establish protocol connection"""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Close protocol connection"""
        pass
    
    @abstractmethod
    async def send(self, data: Any, context: IOContext) -> IOResult:
        """Send data through protocol"""
        pass
    
    @abstractmethod
    async def receive(self) -> AsyncIterator[Any]:
        """Receive data from protocol"""
        pass
    
    def register_handler(self, event: str, handler: Callable) -> None:
        """Register event handler"""
        self._handlers[event] = handler
        
    async def handle_event(self, event: str, data: Any) -> Any:
        """Handle protocol event"""
        if event in self._handlers:
            return await self._handlers[event](data)
        return None


class ProtocolAdapter(AIOInterface):
    """Base adapter for converting between AI/O and protocol formats"""
    
    def __init__(self, protocol: AIOProtocol):
        super().__init__(f"Adapter_{protocol.name}")
        self.protocol = protocol
        
    async def process(self, data: Any, context: IOContext) -> IOResult:
        """Process data through protocol"""
        try:
            # Connect if needed
            if not self.protocol._connected:
                await self.protocol.connect()
            
            # Send through protocol
            result = await self.protocol.send(data, context)
            return result
            
        except Exception as e:
            self.logger.error(f"Protocol processing error: {e}")
            return IOResult(
                success=False,
                error=str(e),
                metadata=context.metadata
            )
    
    async def validate(self, data: Any, context: IOContext) -> Any:
        """Validate data for protocol compatibility"""
        # Protocol-specific validation would go here
        return True
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data for protocol format"""
        # Default implementation - protocols can override
        return data


class MCPAdapter(ProtocolAdapter):
    """Multi-Agent Communication Protocol adapter"""
    
    def __init__(self):
        protocol = MCPProtocol()
        super().__init__(protocol)
        
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data to MCP message format"""
        if to_type == IOType.STRUCTURED:
            # Convert to MCP protocol message
            return {
                "protocol": "MCP",
                "version": "2.0",
                "payload": data,
                "metadata": {
                    "from_type": from_type.value,
                    "timestamp": IOMetadata().timestamp.isoformat()
                }
            }
        return data


class MCPProtocol(AIOProtocol):
    """MCP protocol implementation"""
    
    def __init__(self):
        super().__init__("MCP")
        self.agent_id = None
        self.session = None
        
    async def connect(self, agent_id: str = None, **kwargs) -> bool:
        """Connect to MCP network"""
        self.agent_id = agent_id or "aio_agent"
        self._connected = True
        self.logger.info(f"MCP connected as {self.agent_id}")
        return True
    
    async def disconnect(self) -> None:
        """Disconnect from MCP network"""
        self._connected = False
        self.logger.info("MCP disconnected")
    
    async def send(self, data: Any, context: IOContext) -> IOResult:
        """Send data via MCP"""
        # Create MCP message
        message = ProtocolMessage(
            id=context.metadata.operation_id,
            protocol=ProtocolType.MCP,
            message_type=MessageType.REQUEST,
            priority=MessagePriority.NORMAL,
            sender_id=self.agent_id,
            receiver_id=context.metadata.destination or "broadcast",
            payload={"data": data},
            metadata={"io_context": context.metadata.custom_attributes},
            timestamp=context.metadata.timestamp
        )
        
        # In production, this would send to actual MCP network
        self.logger.debug(f"MCP message sent: {message.id}")
        
        return IOResult(
            success=True,
            data=message,
            metadata=context.metadata
        )
    
    async def receive(self) -> AsyncIterator[Any]:
        """Receive data from MCP"""
        # In production, this would receive from actual MCP network
        while self._connected:
            await asyncio.sleep(1)
            # Simulate received message
            yield {"type": "mcp_message", "data": "test"}


class ACPAdapter(ProtocolAdapter):
    """Agent Coordination Protocol adapter"""
    
    def __init__(self):
        protocol = ACPProtocol()
        super().__init__(protocol)
        
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data for coordination messages"""
        if to_type == IOType.STRUCTURED:
            return {
                "coordination": {
                    "action": data.get("action", "coordinate"),
                    "agents": data.get("agents", []),
                    "workflow": data.get("workflow", {}),
                    "constraints": data.get("constraints", {})
                }
            }
        return data


class ACPProtocol(AIOProtocol):
    """ACP protocol implementation"""
    
    def __init__(self):
        super().__init__("ACP")
        self.coordination_state = {}
        
    async def connect(self, **kwargs) -> bool:
        """Connect to coordination network"""
        self._connected = True
        return True
    
    async def disconnect(self) -> None:
        """Disconnect from coordination network"""
        self._connected = False
    
    async def send(self, data: Any, context: IOContext) -> IOResult:
        """Send coordination message"""
        # Update coordination state
        if isinstance(data, dict) and "coordination" in data:
            self.coordination_state.update(data["coordination"])
        
        return IOResult(
            success=True,
            data={"status": "coordinated", "state": self.coordination_state},
            metadata=context.metadata
        )
    
    async def receive(self) -> AsyncIterator[Any]:
        """Receive coordination updates"""
        while self._connected:
            await asyncio.sleep(2)
            yield {"coordination_update": self.coordination_state}


class WebSocketAdapter(ProtocolAdapter):
    """WebSocket protocol adapter for real-time communication"""
    
    def __init__(self, uri: str):
        protocol = WebSocketProtocol(uri)
        super().__init__(protocol)


class WebSocketProtocol(AIOProtocol):
    """WebSocket protocol implementation"""
    
    def __init__(self, uri: str):
        super().__init__("WebSocket")
        self.uri = uri
        self.websocket = None
        
    async def connect(self, **kwargs) -> bool:
        """Connect to WebSocket server"""
        try:
            self.websocket = await websockets.connect(self.uri)
            self._connected = True
            self.logger.info(f"WebSocket connected to {self.uri}")
            return True
        except Exception as e:
            self.logger.error(f"WebSocket connection failed: {e}")
            return False
    
    async def disconnect(self) -> None:
        """Disconnect from WebSocket server"""
        if self.websocket:
            await self.websocket.close()
        self._connected = False
        self.logger.info("WebSocket disconnected")
    
    async def send(self, data: Any, context: IOContext) -> IOResult:
        """Send data via WebSocket"""
        if not self.websocket:
            return IOResult(
                success=False,
                error="WebSocket not connected",
                metadata=context.metadata
            )
        
        try:
            # Convert to JSON if needed
            if isinstance(data, dict):
                message = json.dumps(data)
            else:
                message = str(data)
                
            await self.websocket.send(message)
            
            return IOResult(
                success=True,
                data={"sent": message},
                metadata=context.metadata
            )
            
        except Exception as e:
            self.logger.error(f"WebSocket send error: {e}")
            return IOResult(
                success=False,
                error=str(e),
                metadata=context.metadata
            )
    
    async def receive(self) -> AsyncIterator[Any]:
        """Receive data from WebSocket"""
        if not self.websocket:
            return
            
        try:
            async for message in self.websocket:
                # Try to parse as JSON
                try:
                    data = json.loads(message)
                except json.JSONDecodeError:
                    data = message
                    
                yield data
                
        except websockets.exceptions.ConnectionClosed:
            self.logger.info("WebSocket connection closed")
            self._connected = False


class HTTPAdapter(ProtocolAdapter):
    """HTTP/REST protocol adapter"""
    
    def __init__(self, base_url: str):
        protocol = HTTPProtocol(base_url)
        super().__init__(protocol)


class HTTPProtocol(AIOProtocol):
    """HTTP protocol implementation"""
    
    def __init__(self, base_url: str):
        super().__init__("HTTP")
        self.base_url = base_url
        self.session = None
        
    async def connect(self, **kwargs) -> bool:
        """Create HTTP session"""
        self.session = aiohttp.ClientSession()
        self._connected = True
        return True
    
    async def disconnect(self) -> None:
        """Close HTTP session"""
        if self.session:
            await self.session.close()
        self._connected = False
    
    async def send(self, data: Any, context: IOContext) -> IOResult:
        """Send data via HTTP"""
        if not self.session:
            return IOResult(
                success=False,
                error="HTTP session not initialized",
                metadata=context.metadata
            )
        
        try:
            # Determine endpoint from context
            endpoint = context.metadata.destination or "/api/data"
            url = f"{self.base_url}{endpoint}"
            
            # Prepare headers
            headers = {
                "Content-Type": "application/json",
                "X-Operation-ID": context.metadata.operation_id
            }
            
            # Send request
            async with self.session.post(url, json=data, headers=headers) as response:
                response_data = await response.json()
                
                return IOResult(
                    success=response.status < 400,
                    data=response_data,
                    metadata=context.metadata,
                    error=None if response.status < 400 else f"HTTP {response.status}"
                )
                
        except Exception as e:
            self.logger.error(f"HTTP send error: {e}")
            return IOResult(
                success=False,
                error=str(e),
                metadata=context.metadata
            )
    
    async def receive(self) -> AsyncIterator[Any]:
        """HTTP doesn't support receiving in the traditional sense"""
        # Could implement long-polling or SSE here
        yield None


class ProtocolBridge:
    """Bridge between multiple protocols for AI/O operations"""
    
    def __init__(self):
        self.adapters: Dict[str, ProtocolAdapter] = {}
        self.logger = logging.getLogger(f"{__name__}.ProtocolBridge")
        
    def register_adapter(self, name: str, adapter: ProtocolAdapter) -> None:
        """Register a protocol adapter"""
        self.adapters[name] = adapter
        self.logger.info(f"Registered adapter: {name}")
        
    async def route(self, data: Any, context: IOContext, protocol: str) -> IOResult:
        """Route data through specified protocol"""
        if protocol not in self.adapters:
            return IOResult(
                success=False,
                error=f"Unknown protocol: {protocol}",
                metadata=context.metadata
            )
        
        adapter = self.adapters[protocol]
        return await adapter.process(data, context)
    
    async def broadcast(self, data: Any, context: IOContext) -> Dict[str, IOResult]:
        """Broadcast data through all protocols"""
        results = {}
        
        for name, adapter in self.adapters.items():
            self.logger.debug(f"Broadcasting to {name}")
            results[name] = await adapter.process(data, context)
            
        return results