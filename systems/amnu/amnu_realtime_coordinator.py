#!/usr/bin/env python3
"""
AMNU Real-time Coordinator

Advanced real-time workflow coordination system with WebSocket support,
event streaming, and live collaboration features.
"""

import asyncio
import json
import logging
import websockets
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Callable
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor
import threading
import uuid
from enum import Enum
import aiohttp
from aiohttp import web, WSMsgType
import socketio


class CoordinationMode(Enum):
    BROADCAST = "broadcast"
    TARGETED = "targeted"
    ROUND_ROBIN = "round_robin"
    PRIORITY_BASED = "priority_based"


class EventType(Enum):
    WORKFLOW_STARTED = "workflow_started"
    WORKFLOW_COMPLETED = "workflow_completed"
    WORKFLOW_FAILED = "workflow_failed"
    RESOURCE_ALERT = "resource_alert"
    SYSTEM_STATUS = "system_status"
    USER_ACTION = "user_action"
    COORDINATION_REQUEST = "coordination_request"


@dataclass
class RealtimeEvent:
    """Real-time event structure"""
    id: str
    type: EventType
    source: str
    target: Optional[str]
    priority: int
    data: Dict[str, Any]
    timestamp: datetime
    correlation_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type.value,
            "source": self.source,
            "target": self.target,
            "priority": self.priority,
            "data": self.data,
            "timestamp": self.timestamp.isoformat(),
            "correlation_id": self.correlation_id
        }


@dataclass
class ClientConnection:
    """Client connection information"""
    id: str
    websocket: websockets.WebSocketServerProtocol
    user_id: str
    connection_time: datetime
    last_activity: datetime
    subscriptions: Set[str]
    permissions: List[str]


class AmmuRealtimeCoordinator:
    """
    AMNU Real-time Coordination System
    
    Provides real-time coordination capabilities including:
    1. WebSocket-based real-time communication
    2. Event streaming and broadcasting
    3. Live workflow monitoring and collaboration
    4. Dynamic resource coordination
    5. Multi-client synchronization
    6. Real-time dashboards and notifications
    """
    
    def __init__(self, host: str = "localhost", port: int = 8765, data_dir: str = "data/amnu"):
        self.host = host
        self.port = port
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Real-time connections
        self.clients: Dict[str, ClientConnection] = {}
        self.event_subscribers: Dict[str, Set[str]] = {}  # event_type -> client_ids
        
        # Event management
        self.event_queue = asyncio.Queue()
        self.event_history: List[RealtimeEvent] = []
        self.coordination_lock = asyncio.Lock()
        
        # WebSocket server
        self.ws_server = None
        self.http_server = None
        self.socketio_server = None
        
        # Coordination modes
        self.coordination_mode = CoordinationMode.BROADCAST
        self.load_balancer_state = {"current_index": 0, "targets": []}
        
        # Performance tracking
        self.metrics = {
            "total_events": 0,
            "active_connections": 0,
            "events_per_second": 0.0,
            "average_latency": 0.0,
            "peak_connections": 0,
            "coordination_requests": 0
        }
        
        # Real-time features
        self.collaboration_sessions: Dict[str, Dict[str, Any]] = {}
        self.resource_watchers: Dict[str, Callable] = {}
        
        self.logger = logging.getLogger(__name__)
        
    async def initialize(self) -> Dict[str, Any]:
        """Initialize real-time coordinator"""
        self.logger.info("Initializing AMNU Real-time Coordinator...")
        
        try:
            # Start WebSocket server
            await self._start_websocket_server()
            
            # Start HTTP server for REST API
            await self._start_http_server()
            
            # Start Socket.IO server for enhanced real-time features
            await self._start_socketio_server()
            
            # Start background tasks
            await self._start_background_tasks()
            
            return {
                "status": "initialized",
                "websocket_server": f"ws://{self.host}:{self.port}",
                "http_server": f"http://{self.host}:{self.port + 1}",
                "socketio_server": f"http://{self.host}:{self.port + 2}",
                "features": [
                    "real_time_communication",
                    "event_streaming",
                    "live_collaboration",
                    "resource_coordination",
                    "multi_client_sync"
                ]
            }
            
        except Exception as e:
            self.logger.error(f"Real-time coordinator initialization failed: {e}")
            raise
    
    async def _start_websocket_server(self):
        """Start WebSocket server for real-time communication"""
        async def handle_client(websocket, path):
            client_id = str(uuid.uuid4())
            
            try:
                # Register client
                client = ClientConnection(
                    id=client_id,
                    websocket=websocket,
                    user_id="anonymous",
                    connection_time=datetime.now(),
                    last_activity=datetime.now(),
                    subscriptions=set(),
                    permissions=[]
                )
                
                self.clients[client_id] = client
                self.metrics["active_connections"] = len(self.clients)
                self.metrics["peak_connections"] = max(
                    self.metrics["peak_connections"],
                    self.metrics["active_connections"]
                )
                
                self.logger.info(f"Client {client_id} connected from {websocket.remote_address}")
                
                # Send welcome message
                await self._send_to_client(client_id, {
                    "type": "connection_established",
                    "client_id": client_id,
                    "server_time": datetime.now().isoformat(),
                    "capabilities": [
                        "event_subscription",
                        "workflow_monitoring",
                        "real_time_collaboration"
                    ]
                })
                
                # Handle client messages
                async for message in websocket:
                    await self._handle_client_message(client_id, message)
                    
            except websockets.exceptions.ConnectionClosed:
                self.logger.info(f"Client {client_id} disconnected")
            except Exception as e:
                self.logger.error(f"Error handling client {client_id}: {e}")
            finally:
                # Cleanup client
                if client_id in self.clients:
                    del self.clients[client_id]
                    self.metrics["active_connections"] = len(self.clients)
        
        # Start WebSocket server
        self.ws_server = await websockets.serve(
            handle_client,
            self.host,
            self.port,
            ping_interval=30,
            ping_timeout=10
        )
        
        self.logger.info(f"WebSocket server started on ws://{self.host}:{self.port}")
    
    async def _start_http_server(self):
        """Start HTTP server for REST API"""
        app = web.Application()
        
        # REST API routes
        app.router.add_get('/api/status', self._handle_status)
        app.router.add_get('/api/events', self._handle_events)
        app.router.add_post('/api/events', self._handle_post_event)
        app.router.add_get('/api/clients', self._handle_clients)
        app.router.add_get('/api/metrics', self._handle_metrics)
        
        # Static files for dashboard
        app.router.add_static('/', path=str(self.data_dir / 'static'), name='static')
        
        # Start HTTP server
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, self.host, self.port + 1)
        await site.start()
        
        self.logger.info(f"HTTP server started on http://{self.host}:{self.port + 1}")
    
    async def _start_socketio_server(self):
        """Start Socket.IO server for enhanced real-time features"""
        self.socketio_server = socketio.AsyncServer(cors_allowed_origins="*")
        
        @self.socketio_server.event
        async def connect(sid, environ):
            self.logger.info(f"Socket.IO client {sid} connected")
            await self.socketio_server.emit('connection_established', {
                'client_id': sid,
                'server_time': datetime.now().isoformat()
            }, room=sid)
        
        @self.socketio_server.event
        async def disconnect(sid):
            self.logger.info(f"Socket.IO client {sid} disconnected")
        
        @self.socketio_server.event
        async def subscribe_events(sid, data):
            event_types = data.get('event_types', [])
            for event_type in event_types:
                if event_type not in self.event_subscribers:
                    self.event_subscribers[event_type] = set()
                self.event_subscribers[event_type].add(sid)
            
            await self.socketio_server.emit('subscription_confirmed', {
                'event_types': event_types
            }, room=sid)
        
        @self.socketio_server.event
        async def coordination_request(sid, data):
            await self._handle_coordination_request(sid, data)
        
        # Create Socket.IO app
        socketio_app = web.Application()
        self.socketio_server.attach(socketio_app)
        
        # Start Socket.IO server
        socketio_runner = web.AppRunner(socketio_app)
        await socketio_runner.setup()
        socketio_site = web.TCPSite(socketio_runner, self.host, self.port + 2)
        await socketio_site.start()
        
        self.logger.info(f"Socket.IO server started on http://{self.host}:{self.port + 2}")
    
    async def _start_background_tasks(self):
        """Start background coordination tasks"""
        # Event processing task
        asyncio.create_task(self._process_event_queue())
        
        # Metrics collection task
        asyncio.create_task(self._collect_metrics())
        
        # Client health monitoring
        asyncio.create_task(self._monitor_client_health())
        
        # Coordination optimization
        asyncio.create_task(self._optimize_coordination())
        
        self.logger.info("Background coordination tasks started")
    
    async def _handle_client_message(self, client_id: str, message: str):
        """Handle WebSocket client message"""
        try:
            data = json.loads(message)
            message_type = data.get('type')
            
            # Update client activity
            if client_id in self.clients:
                self.clients[client_id].last_activity = datetime.now()
            
            if message_type == 'authenticate':
                await self._handle_authentication(client_id, data)
                
            elif message_type == 'subscribe':
                await self._handle_subscription(client_id, data)
                
            elif message_type == 'publish_event':
                await self._handle_event_publication(client_id, data)
                
            elif message_type == 'coordination_request':
                await self._handle_coordination_request(client_id, data)
                
            elif message_type == 'ping':
                await self._send_to_client(client_id, {'type': 'pong'})
                
            else:
                self.logger.warning(f"Unknown message type: {message_type}")
                
        except json.JSONDecodeError:
            self.logger.error(f"Invalid JSON from client {client_id}")
        except Exception as e:
            self.logger.error(f"Error handling message from client {client_id}: {e}")
    
    async def _handle_authentication(self, client_id: str, data: Dict[str, Any]):
        """Handle client authentication"""
        user_id = data.get('user_id', 'anonymous')
        permissions = data.get('permissions', [])
        
        if client_id in self.clients:
            self.clients[client_id].user_id = user_id
            self.clients[client_id].permissions = permissions
            
            await self._send_to_client(client_id, {
                'type': 'authentication_success',
                'user_id': user_id,
                'permissions': permissions
            })
    
    async def _handle_subscription(self, client_id: str, data: Dict[str, Any]):
        """Handle event subscription"""
        event_types = data.get('event_types', [])
        
        for event_type in event_types:
            if event_type not in self.event_subscribers:
                self.event_subscribers[event_type] = set()
            self.event_subscribers[event_type].add(client_id)
            
            if client_id in self.clients:
                self.clients[client_id].subscriptions.add(event_type)
        
        await self._send_to_client(client_id, {
            'type': 'subscription_confirmed',
            'event_types': event_types
        })
    
    async def _handle_event_publication(self, client_id: str, data: Dict[str, Any]):
        """Handle event publication from client"""
        event = RealtimeEvent(
            id=str(uuid.uuid4()),
            type=EventType(data['event_type']),
            source=client_id,
            target=data.get('target'),
            priority=data.get('priority', 1),
            data=data.get('event_data', {}),
            timestamp=datetime.now(),
            correlation_id=data.get('correlation_id')
        )
        
        await self.publish_event(event)
    
    async def _handle_coordination_request(self, client_id: str, data: Dict[str, Any]):
        """Handle coordination request"""
        self.metrics["coordination_requests"] += 1
        
        request_type = data.get('request_type')
        
        if request_type == 'resource_allocation':
            await self._coordinate_resource_allocation(client_id, data)
        elif request_type == 'workflow_scheduling':
            await self._coordinate_workflow_scheduling(client_id, data)
        elif request_type == 'load_balancing':
            await self._coordinate_load_balancing(client_id, data)
        else:
            await self._send_to_client(client_id, {
                'type': 'coordination_error',
                'error': f'Unknown coordination request type: {request_type}'
            })
    
    async def publish_event(self, event: RealtimeEvent):
        """Publish event to real-time system"""
        async with self.coordination_lock:
            # Add to event queue
            await self.event_queue.put(event)
            
            # Add to history
            self.event_history.append(event)
            if len(self.event_history) > 10000:  # Keep last 10k events
                self.event_history = self.event_history[-10000:]
            
            # Update metrics
            self.metrics["total_events"] += 1
    
    async def _process_event_queue(self):
        """Process event queue and distribute to subscribers"""
        while True:
            try:
                event = await self.event_queue.get()
                
                # Distribute to WebSocket subscribers
                if event.type.value in self.event_subscribers:
                    subscribers = self.event_subscribers[event.type.value].copy()
                    
                    for client_id in subscribers:
                        if client_id in self.clients:
                            await self._send_to_client(client_id, {
                                'type': 'event_notification',
                                'event': event.to_dict()
                            })
                
                # Distribute to Socket.IO clients
                if self.socketio_server:
                    await self.socketio_server.emit('event_notification', {
                        'event': event.to_dict()
                    })
                
                # Handle targeted events
                if event.target and event.target in self.clients:
                    await self._send_to_client(event.target, {
                        'type': 'targeted_event',
                        'event': event.to_dict()
                    })
                
            except Exception as e:
                self.logger.error(f"Error processing event queue: {e}")
                await asyncio.sleep(1)
    
    async def _send_to_client(self, client_id: str, message: Dict[str, Any]):
        """Send message to specific client"""
        if client_id in self.clients:
            try:
                client = self.clients[client_id]
                await client.websocket.send(json.dumps(message))
            except websockets.exceptions.ConnectionClosed:
                # Client disconnected, remove from clients
                if client_id in self.clients:
                    del self.clients[client_id]
                    self.metrics["active_connections"] = len(self.clients)
            except Exception as e:
                self.logger.error(f"Error sending to client {client_id}: {e}")
    
    async def broadcast_message(self, message: Dict[str, Any], exclude: Optional[Set[str]] = None):
        """Broadcast message to all connected clients"""
        exclude = exclude or set()
        
        for client_id, client in self.clients.items():
            if client_id not in exclude:
                await self._send_to_client(client_id, message)
    
    async def _coordinate_resource_allocation(self, client_id: str, data: Dict[str, Any]):
        """Coordinate resource allocation"""
        requested_resources = data.get('resources', {})
        
        # Simulate resource allocation logic
        allocated_resources = {}
        for resource, amount in requested_resources.items():
            # Simple allocation logic
            allocated_resources[resource] = min(amount, 100)  # Max 100 units per resource
        
        await self._send_to_client(client_id, {
            'type': 'resource_allocation_response',
            'allocated_resources': allocated_resources,
            'allocation_id': str(uuid.uuid4())
        })
    
    async def _coordinate_workflow_scheduling(self, client_id: str, data: Dict[str, Any]):
        """Coordinate workflow scheduling"""
        workflows = data.get('workflows', [])
        
        # Schedule workflows based on priority and resources
        scheduled_workflows = []
        for workflow in workflows:
            scheduled_time = datetime.now() + timedelta(seconds=len(scheduled_workflows) * 5)
            scheduled_workflows.append({
                'workflow_id': workflow.get('id'),
                'scheduled_time': scheduled_time.isoformat(),
                'estimated_duration': workflow.get('estimated_duration', 60)
            })
        
        await self._send_to_client(client_id, {
            'type': 'workflow_scheduling_response',
            'scheduled_workflows': scheduled_workflows
        })
    
    async def _coordinate_load_balancing(self, client_id: str, data: Dict[str, Any]):
        """Coordinate load balancing"""
        targets = data.get('targets', [])
        
        if self.coordination_mode == CoordinationMode.ROUND_ROBIN:
            if not self.load_balancer_state['targets']:
                self.load_balancer_state['targets'] = targets
            
            current_index = self.load_balancer_state['current_index']
            selected_target = targets[current_index % len(targets)] if targets else None
            self.load_balancer_state['current_index'] = (current_index + 1) % len(targets)
            
        else:
            # Simple random selection for other modes
            import random
            selected_target = random.choice(targets) if targets else None
        
        await self._send_to_client(client_id, {
            'type': 'load_balancing_response',
            'selected_target': selected_target,
            'coordination_mode': self.coordination_mode.value
        })
    
    async def _collect_metrics(self):
        """Collect real-time metrics"""
        last_event_count = 0
        
        while True:
            try:
                # Calculate events per second
                current_events = self.metrics["total_events"]
                events_delta = current_events - last_event_count
                self.metrics["events_per_second"] = events_delta / 5.0  # 5-second intervals
                last_event_count = current_events
                
                # Update connection metrics
                self.metrics["active_connections"] = len(self.clients)
                
                await asyncio.sleep(5)
                
            except Exception as e:
                self.logger.error(f"Error collecting metrics: {e}")
                await asyncio.sleep(10)
    
    async def _monitor_client_health(self):
        """Monitor client connection health"""
        while True:
            try:
                current_time = datetime.now()
                inactive_clients = []
                
                for client_id, client in self.clients.items():
                    # Check for inactive clients (no activity in 5 minutes)
                    if current_time - client.last_activity > timedelta(minutes=5):
                        inactive_clients.append(client_id)
                
                # Clean up inactive clients
                for client_id in inactive_clients:
                    if client_id in self.clients:
                        self.logger.info(f"Removing inactive client {client_id}")
                        del self.clients[client_id]
                        self.metrics["active_connections"] = len(self.clients)
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                self.logger.error(f"Error monitoring client health: {e}")
                await asyncio.sleep(120)
    
    async def _optimize_coordination(self):
        """Optimize coordination based on current load"""
        while True:
            try:
                active_connections = len(self.clients)
                events_per_second = self.metrics["events_per_second"]
                
                # Optimize coordination mode based on load
                if events_per_second > 10 and active_connections > 5:
                    self.coordination_mode = CoordinationMode.PRIORITY_BASED
                elif active_connections > 10:
                    self.coordination_mode = CoordinationMode.ROUND_ROBIN
                else:
                    self.coordination_mode = CoordinationMode.BROADCAST
                
                await asyncio.sleep(30)  # Optimize every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error optimizing coordination: {e}")
                await asyncio.sleep(60)
    
    # HTTP API handlers
    async def _handle_status(self, request):
        """Handle status API request"""
        status = {
            "system": "AMNU Real-time Coordinator",
            "status": "operational",
            "metrics": self.metrics.copy(),
            "coordination_mode": self.coordination_mode.value,
            "active_connections": len(self.clients),
            "event_subscribers": {k: len(v) for k, v in self.event_subscribers.items()},
            "uptime": "operational"
        }
        return web.json_response(status)
    
    async def _handle_events(self, request):
        """Handle events API request"""
        limit = int(request.query.get('limit', 100))
        events = [event.to_dict() for event in self.event_history[-limit:]]
        return web.json_response({"events": events})
    
    async def _handle_post_event(self, request):
        """Handle POST event API request"""
        data = await request.json()
        
        event = RealtimeEvent(
            id=str(uuid.uuid4()),
            type=EventType(data['type']),
            source="api",
            target=data.get('target'),
            priority=data.get('priority', 1),
            data=data.get('data', {}),
            timestamp=datetime.now(),
            correlation_id=data.get('correlation_id')
        )
        
        await self.publish_event(event)
        return web.json_response({"event_id": event.id})
    
    async def _handle_clients(self, request):
        """Handle clients API request"""
        clients_info = []
        for client in self.clients.values():
            clients_info.append({
                "id": client.id,
                "user_id": client.user_id,
                "connection_time": client.connection_time.isoformat(),
                "last_activity": client.last_activity.isoformat(),
                "subscriptions": list(client.subscriptions),
                "permissions": client.permissions
            })
        return web.json_response({"clients": clients_info})
    
    async def _handle_metrics(self, request):
        """Handle metrics API request"""
        return web.json_response(self.metrics)
    
    async def get_status(self) -> Dict[str, Any]:
        """Get coordinator status"""
        return {
            "system": "AMNU Real-time Coordinator",
            "active_connections": len(self.clients),
            "total_events": self.metrics["total_events"],
            "events_per_second": self.metrics["events_per_second"],
            "coordination_mode": self.coordination_mode.value,
            "servers": {
                "websocket": f"ws://{self.host}:{self.port}",
                "http": f"http://{self.host}:{self.port + 1}",
                "socketio": f"http://{self.host}:{self.port + 2}"
            }
        }


async def demo_realtime_coordinator():
    """Demo the real-time coordinator"""
    print("🌐 AMNU Real-time Coordinator Demo")
    print("=" * 40)
    
    # Initialize coordinator
    coordinator = AmmuRealtimeCoordinator()
    
    print("🚀 Initializing real-time coordinator...")
    init_result = await coordinator.initialize()
    
    print(f"✅ Real-time coordinator initialized:")
    for key, value in init_result.items():
        if key != "features":
            print(f"   • {key}: {value}")
    
    print(f"\n🎯 Available Features:")
    for feature in init_result["features"]:
        print(f"   • {feature.replace('_', ' ').title()}")
    
    # Simulate some events
    print(f"\n📡 Publishing test events...")
    
    test_events = [
        RealtimeEvent(
            id=str(uuid.uuid4()),
            type=EventType.WORKFLOW_STARTED,
            source="demo",
            target=None,
            priority=2,
            data={"workflow_name": "Test Workflow", "user": "demo_user"},
            timestamp=datetime.now()
        ),
        RealtimeEvent(
            id=str(uuid.uuid4()),
            type=EventType.SYSTEM_STATUS,
            source="system",
            target=None,
            priority=1,
            data={"status": "healthy", "cpu_usage": 45.2, "memory_usage": 67.8},
            timestamp=datetime.now()
        ),
        RealtimeEvent(
            id=str(uuid.uuid4()),
            type=EventType.RESOURCE_ALERT,
            source="resource_monitor",
            target=None,
            priority=3,
            data={"alert": "high_memory_usage", "threshold": 80, "current": 87.5},
            timestamp=datetime.now()
        )
    ]
    
    for event in test_events:
        await coordinator.publish_event(event)
        print(f"   📨 Published: {event.type.value}")
    
    # Wait for event processing
    await asyncio.sleep(1)
    
    # Get status
    status = await coordinator.get_status()
    
    print(f"\n📊 Coordinator Status:")
    print(f"   • System: {status['system']}")
    print(f"   • Active Connections: {status['active_connections']}")
    print(f"   • Total Events: {status['total_events']}")
    print(f"   • Events/Second: {status['events_per_second']:.2f}")
    print(f"   • Coordination Mode: {status['coordination_mode']}")
    
    print(f"\n🌐 Server Endpoints:")
    for server_type, url in status['servers'].items():
        print(f"   • {server_type.title()}: {url}")
    
    print(f"\n💡 Usage Examples:")
    print(f"   • WebSocket: ws://{coordinator.host}:{coordinator.port}")
    print(f"   • REST API: http://{coordinator.host}:{coordinator.port + 1}/api/status")
    print(f"   • Socket.IO: http://{coordinator.host}:{coordinator.port + 2}")
    
    print(f"\n⏱️  Coordinator will run for 5 seconds for demonstration...")
    await asyncio.sleep(5)
    
    print(f"\n✨ Real-time Coordinator Demo Complete!")
    return status


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(demo_realtime_coordinator())