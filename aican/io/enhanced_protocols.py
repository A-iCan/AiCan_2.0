"""
Enhanced Protocol Adapters with Connection Management and Resilience

Provides improved protocol adapters with connection pooling, automatic
reconnection, and comprehensive error handling.
"""

import asyncio
import json
import logging
from typing import Any, Dict, Optional, AsyncIterator, List, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import aiohttp
import websockets
from abc import ABC, abstractmethod

# Import core components
from .core import IOContext, IOResult, IOType, IOMetadata
from .protocols import AIOProtocol, ProtocolAdapter
from .improvements import (
    ProtocolError, ConnectionPool, CircuitBreaker,
    async_retry, IOMetrics, AsyncCache
)
from ..communication.protocol_layer import (
    ProtocolType, MessageType, ProtocolMessage,
    MessagePriority, CommunicationStatus
)


@dataclass
class ConnectionConfig:
    """Configuration for protocol connections"""
    max_retries: int = 3
    retry_delay: float = 1.0
    timeout: float = 30.0
    keepalive_interval: float = 30.0
    max_connections: int = 10
    connection_ttl: float = 3600.0  # 1 hour
    

@dataclass 
class ConnectionInfo:
    """Information about a protocol connection"""
    protocol: str
    endpoint: str
    connected_at: datetime
    last_activity: datetime
    messages_sent: int = 0
    messages_received: int = 0
    errors: int = 0
    
    @property
    def is_stale(self) -> bool:
        """Check if connection is stale"""
        return datetime.now() - self.last_activity > timedelta(minutes=5)
    
    @property
    def uptime(self) -> timedelta:
        """Connection uptime"""
        return datetime.now() - self.connected_at


class EnhancedAIOProtocol(AIOProtocol):
    """Enhanced protocol with connection management and metrics"""
    
    def __init__(self, name: str, config: Optional[ConnectionConfig] = None):
        super().__init__(name)
        self.config = config or ConnectionConfig()
        self.metrics = IOMetrics()
        self.circuit_breaker = CircuitBreaker()
        self.connection_info: Optional[ConnectionInfo] = None
        self._reconnect_task: Optional[asyncio.Task] = None
        self._keepalive_task: Optional[asyncio.Task] = None
    
    async def connect(self, **kwargs) -> bool:
        """Connect with automatic retry and circuit breaker"""
        try:
            success = await self.circuit_breaker.call(
                self._connect_with_retry, **kwargs
            )
            
            if success:
                # Start keepalive
                self._keepalive_task = asyncio.create_task(
                    self._keepalive_loop()
                )
                
                # Initialize connection info
                self.connection_info = ConnectionInfo(
                    protocol=self.name,
                    endpoint=kwargs.get('endpoint', 'unknown'),
                    connected_at=datetime.now(),
                    last_activity=datetime.now()
                )
            
            return success
            
        except Exception as e:
            self.logger.error(f"Connection failed: {e}")
            self.metrics.record_request(False, error_type=type(e).__name__)
            return False
    
    @async_retry(max_attempts=3)
    async def _connect_with_retry(self, **kwargs) -> bool:
        """Connect with retry logic"""
        return await self._connect_impl(**kwargs)
    
    @abstractmethod
    async def _connect_impl(self, **kwargs) -> bool:
        """Actual connection implementation"""
        pass
    
    async def disconnect(self) -> None:
        """Disconnect and cleanup"""
        # Cancel tasks
        if self._keepalive_task:
            self._keepalive_task.cancel()
        if self._reconnect_task:
            self._reconnect_task.cancel()
        
        # Disconnect
        await self._disconnect_impl()
        self._connected = False
        self.connection_info = None
    
    @abstractmethod
    async def _disconnect_impl(self) -> None:
        """Actual disconnection implementation"""
        pass
    
    async def send(self, data: Any, context: IOContext) -> IOResult:
        """Send with automatic reconnection"""
        if not self._connected:
            # Try to reconnect
            if not await self.connect():
                return IOResult(
                    success=False,
                    error="Failed to establish connection",
                    metadata=context.metadata
                )
        
        try:
            start_time = asyncio.get_event_loop().time()
            result = await self._send_impl(data, context)
            
            # Update metrics
            if result.success:
                self.metrics.record_request(
                    True,
                    processing_time=asyncio.get_event_loop().time() - start_time
                )
                if self.connection_info:
                    self.connection_info.messages_sent += 1
                    self.connection_info.last_activity = datetime.now()
            else:
                self.metrics.record_request(False)
                if self.connection_info:
                    self.connection_info.errors += 1
            
            return result
            
        except Exception as e:
            self.logger.error(f"Send failed: {e}")
            self.metrics.record_request(False, error_type=type(e).__name__)
            
            # Schedule reconnection
            if not self._reconnect_task or self._reconnect_task.done():
                self._reconnect_task = asyncio.create_task(
                    self._reconnect_loop()
                )
            
            return IOResult(
                success=False,
                error=str(e),
                metadata=context.metadata
            )
    
    @abstractmethod
    async def _send_impl(self, data: Any, context: IOContext) -> IOResult:
        """Actual send implementation"""
        pass
    
    async def _keepalive_loop(self):
        """Keepalive loop to maintain connection"""
        while self._connected:
            try:
                await asyncio.sleep(self.config.keepalive_interval)
                await self._send_keepalive()
            except Exception as e:
                self.logger.warning(f"Keepalive failed: {e}")
    
    async def _send_keepalive(self):
        """Send keepalive message"""
        # Override in subclasses
        pass
    
    async def _reconnect_loop(self):
        """Automatic reconnection loop"""
        retry_count = 0
        
        while retry_count < self.config.max_retries:
            await asyncio.sleep(self.config.retry_delay * (2 ** retry_count))
            
            self.logger.info(f"Attempting reconnection ({retry_count + 1}/{self.config.max_retries})")
            
            if await self.connect():
                self.logger.info("Reconnection successful")
                return
            
            retry_count += 1
        
        self.logger.error("Max reconnection attempts reached")


class EnhancedWebSocketProtocol(EnhancedAIOProtocol):
    """Enhanced WebSocket protocol with heartbeat and compression"""
    
    def __init__(self, uri: str, config: Optional[ConnectionConfig] = None):
        super().__init__("WebSocket", config)
        self.uri = uri
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self._message_queue: asyncio.Queue = asyncio.Queue()
        self._receive_task: Optional[asyncio.Task] = None
    
    async def _connect_impl(self, **kwargs) -> bool:
        """Connect to WebSocket server"""
        try:
            # Connection options
            options = {
                'ping_interval': 20,
                'ping_timeout': 10,
                'compression': 'deflate',
                'max_size': 10 * 1024 * 1024,  # 10MB
            }
            options.update(kwargs)
            
            self.websocket = await asyncio.wait_for(
                websockets.connect(self.uri, **options),
                timeout=self.config.timeout
            )
            
            self._connected = True
            
            # Start receive task
            self._receive_task = asyncio.create_task(self._receive_loop())
            
            self.logger.info(f"WebSocket connected to {self.uri}")
            return True
            
        except Exception as e:
            self.logger.error(f"WebSocket connection failed: {e}")
            return False
    
    async def _disconnect_impl(self) -> None:
        """Disconnect from WebSocket"""
        if self._receive_task:
            self._receive_task.cancel()
        
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
    
    async def _send_impl(self, data: Any, context: IOContext) -> IOResult:
        """Send data via WebSocket"""
        if not self.websocket:
            raise ProtocolError("WebSocket not connected")
        
        # Prepare message
        if isinstance(data, dict):
            message = json.dumps(data)
        else:
            message = str(data)
        
        # Add metadata
        envelope = {
            'id': context.metadata.operation_id,
            'type': context.metadata.io_type.value,
            'timestamp': datetime.now().isoformat(),
            'data': message
        }
        
        await self.websocket.send(json.dumps(envelope))
        
        return IOResult(
            success=True,
            data={'sent': envelope},
            metadata=context.metadata
        )
    
    async def _send_keepalive(self):
        """Send WebSocket ping"""
        if self.websocket:
            await self.websocket.ping()
    
    async def _receive_loop(self):
        """Receive messages from WebSocket"""
        while self._connected and self.websocket:
            try:
                message = await self.websocket.recv()
                
                # Parse message
                try:
                    data = json.loads(message)
                except json.JSONDecodeError:
                    data = message
                
                # Update connection info
                if self.connection_info:
                    self.connection_info.messages_received += 1
                    self.connection_info.last_activity = datetime.now()
                
                # Queue message
                await self._message_queue.put(data)
                
                # Handle events
                if isinstance(data, dict) and 'event' in data:
                    await self.handle_event(data['event'], data.get('data'))
                    
            except websockets.exceptions.ConnectionClosed:
                self.logger.info("WebSocket connection closed")
                self._connected = False
                break
            except Exception as e:
                self.logger.error(f"WebSocket receive error: {e}")
    
    async def receive(self) -> AsyncIterator[Any]:
        """Receive data from WebSocket"""
        while self._connected:
            try:
                data = await asyncio.wait_for(
                    self._message_queue.get(),
                    timeout=1.0
                )
                yield data
            except asyncio.TimeoutError:
                continue


class EnhancedHTTPProtocol(EnhancedAIOProtocol):
    """Enhanced HTTP protocol with connection pooling and caching"""
    
    def __init__(self, base_url: str, config: Optional[ConnectionConfig] = None):
        super().__init__("HTTP", config)
        self.base_url = base_url
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache = AsyncCache(max_size=100, default_ttl=300)
        self._connector: Optional[aiohttp.TCPConnector] = None
    
    async def _connect_impl(self, **kwargs) -> bool:
        """Create HTTP session with connection pooling"""
        try:
            # Create connector with connection pooling
            self._connector = aiohttp.TCPConnector(
                limit=self.config.max_connections,
                ttl_dns_cache=300,
                enable_cleanup_closed=True
            )
            
            # Session configuration
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            
            self.session = aiohttp.ClientSession(
                connector=self._connector,
                timeout=timeout,
                headers={
                    'User-Agent': 'AIOSystem/2.0',
                    'Accept': 'application/json',
                }
            )
            
            self._connected = True
            self.logger.info(f"HTTP session created for {self.base_url}")
            return True
            
        except Exception as e:
            self.logger.error(f"HTTP session creation failed: {e}")
            return False
    
    async def _disconnect_impl(self) -> None:
        """Close HTTP session"""
        if self.session:
            await self.session.close()
            self.session = None
        if self._connector:
            await self._connector.close()
            self._connector = None
    
    async def _send_impl(self, data: Any, context: IOContext) -> IOResult:
        """Send data via HTTP with caching"""
        if not self.session:
            raise ProtocolError("HTTP session not initialized")
        
        # Prepare request
        endpoint = context.metadata.destination or "/api/data"
        url = f"{self.base_url}{endpoint}"
        
        # Check cache for GET requests
        method = context.metadata.custom_attributes.get('method', 'POST')
        cache_key = None
        
        if method == 'GET':
            cache_key = f"{url}:{json.dumps(data, sort_keys=True)}"
            cached = await self.cache.get(cache_key)
            if cached:
                return cached
        
        # Prepare headers
        headers = {
            'X-Operation-ID': context.metadata.operation_id,
            'X-IO-Type': context.metadata.io_type.value,
        }
        
        # Add auth if available
        auth_token = context.metadata.custom_attributes.get('auth_token')
        if auth_token:
            headers['Authorization'] = f'Bearer {auth_token}'
        
        # Send request
        try:
            async with self.session.request(
                method=method,
                url=url,
                json=data if method != 'GET' else None,
                params=data if method == 'GET' else None,
                headers=headers
            ) as response:
                # Parse response
                if response.content_type == 'application/json':
                    response_data = await response.json()
                else:
                    response_data = await response.text()
                
                result = IOResult(
                    success=response.status < 400,
                    data=response_data,
                    metadata=context.metadata,
                    error=None if response.status < 400 else f"HTTP {response.status}"
                )
                
                # Cache successful GET responses
                if method == 'GET' and result.success and cache_key:
                    await self.cache.set(cache_key, result)
                
                return result
                
        except aiohttp.ClientError as e:
            raise ProtocolError(f"HTTP request failed: {e}")
    
    async def _send_keepalive(self):
        """Send HTTP keepalive (HEAD request)"""
        if self.session:
            try:
                async with self.session.head(self.base_url) as response:
                    pass
            except Exception:
                pass
    
    async def receive(self) -> AsyncIterator[Any]:
        """HTTP doesn't support traditional receiving"""
        # Could implement SSE or long-polling here
        yield None


class ProtocolManager:
    """Manages multiple protocol connections with health monitoring"""
    
    def __init__(self):
        self.protocols: Dict[str, EnhancedAIOProtocol] = {}
        self.connection_pool = ConnectionPool()
        self.logger = logging.getLogger(f"{__name__}.ProtocolManager")
        self._health_check_task: Optional[asyncio.Task] = None
    
    def register_protocol(self, name: str, protocol: EnhancedAIOProtocol):
        """Register a protocol"""
        self.protocols[name] = protocol
        self.logger.info(f"Registered protocol: {name}")
    
    async def start(self):
        """Start protocol manager"""
        # Connect all protocols
        connect_tasks = [
            protocol.connect() 
            for protocol in self.protocols.values()
        ]
        await asyncio.gather(*connect_tasks, return_exceptions=True)
        
        # Start health monitoring
        self._health_check_task = asyncio.create_task(
            self._health_check_loop()
        )
    
    async def stop(self):
        """Stop protocol manager"""
        # Cancel health check
        if self._health_check_task:
            self._health_check_task.cancel()
        
        # Disconnect all protocols
        disconnect_tasks = [
            protocol.disconnect() 
            for protocol in self.protocols.values()
        ]
        await asyncio.gather(*disconnect_tasks, return_exceptions=True)
    
    async def send(self, protocol_name: str, data: Any, 
                   context: IOContext) -> IOResult:
        """Send data through specified protocol"""
        if protocol_name not in self.protocols:
            return IOResult(
                success=False,
                error=f"Unknown protocol: {protocol_name}",
                metadata=context.metadata
            )
        
        protocol = self.protocols[protocol_name]
        return await protocol.send(data, context)
    
    async def broadcast(self, data: Any, context: IOContext) -> Dict[str, IOResult]:
        """Broadcast to all protocols"""
        tasks = {
            name: protocol.send(data, context)
            for name, protocol in self.protocols.items()
        }
        
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        
        return {
            name: result if not isinstance(result, Exception) 
                  else IOResult(success=False, error=str(result))
            for name, result in zip(tasks.keys(), results)
        }
    
    async def _health_check_loop(self):
        """Monitor protocol health"""
        while True:
            await asyncio.sleep(60)  # Check every minute
            
            for name, protocol in self.protocols.items():
                if protocol.connection_info:
                    info = protocol.connection_info
                    
                    # Check if connection is stale
                    if info.is_stale:
                        self.logger.warning(
                            f"Protocol {name} appears stale, last activity: {info.last_activity}"
                        )
                    
                    # Log metrics
                    self.logger.info(
                        f"Protocol {name} - Uptime: {info.uptime}, "
                        f"Sent: {info.messages_sent}, Received: {info.messages_received}, "
                        f"Errors: {info.errors}"
                    )
    
    def get_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all protocols"""
        status = {}
        
        for name, protocol in self.protocols.items():
            if protocol.connection_info:
                info = protocol.connection_info
                status[name] = {
                    'connected': protocol._connected,
                    'endpoint': info.endpoint,
                    'uptime': str(info.uptime),
                    'messages_sent': info.messages_sent,
                    'messages_received': info.messages_received,
                    'errors': info.errors,
                    'last_activity': info.last_activity.isoformat(),
                    'metrics': {
                        'success_rate': protocol.metrics.success_rate,
                        'avg_processing_time': protocol.metrics.avg_processing_time
                    }
                }
            else:
                status[name] = {'connected': False}
        
        return status