#!/usr/bin/env python3
"""
Inter-Agent Communication Bus
Implements publish-subscribe pattern for agent coordination
"""

import asyncio
import json
import logging
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import uuid4


class MessagePriority(Enum):
    """Message priority levels"""
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4


class MessageType(Enum):
    """Types of inter-agent messages"""
    TASK_REQUEST = "task_request"
    TASK_RESPONSE = "task_response"
    STATUS_UPDATE = "status_update"
    RESOURCE_REQUEST = "resource_request"
    COORDINATION = "coordination"
    ALERT = "alert"
    HEARTBEAT = "heartbeat"
    BROADCAST = "broadcast"


@dataclass
class AgentMessage:
    """Message structure for inter-agent communication"""
    id: str = field(default_factory=lambda: str(uuid4()))
    sender: str = ""
    recipient: str = ""  # Empty for broadcast
    message_type: MessageType = MessageType.STATUS_UPDATE
    priority: MessagePriority = MessagePriority.MEDIUM
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    correlation_id: Optional[str] = None  # For request-response patterns
    ttl: int = 300  # Time to live in seconds
    
    def is_expired(self) -> bool:
        """Check if message has expired"""
        return time.time() - self.timestamp > self.ttl
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "sender": self.sender,
            "recipient": self.recipient,
            "message_type": self.message_type.value,
            "priority": self.priority.value,
            "payload": self.payload,
            "timestamp": self.timestamp,
            "correlation_id": self.correlation_id,
            "ttl": self.ttl
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentMessage':
        """Create from dictionary"""
        return cls(
            id=data.get("id", str(uuid4())),
            sender=data.get("sender", ""),
            recipient=data.get("recipient", ""),
            message_type=MessageType(data.get("message_type", "status_update")),
            priority=MessagePriority(data.get("priority", 3)),
            payload=data.get("payload", {}),
            timestamp=data.get("timestamp", time.time()),
            correlation_id=data.get("correlation_id"),
            ttl=data.get("ttl", 300)
        )


class AgentMessageBus:
    """
    Central message bus for inter-agent communication
    Implements pub-sub pattern with priority queues
    """
    
    def __init__(self, persist_path: Optional[Path] = None):
        """Initialize message bus"""
        self.logger = logging.getLogger(__name__)
        self.persist_path = persist_path or Path("/tmp") / "agent_message_bus"
        if not self.persist_path.exists():
            self.persist_path.mkdir(parents=True, exist_ok=True)
        
        # Message storage
        self.message_queues = defaultdict(lambda: asyncio.PriorityQueue())
        self.broadcast_queue = asyncio.Queue()
        self.message_history = deque(maxlen=1000)
        
        # Subscribers
        self.subscribers = defaultdict(set)
        self.topic_subscribers = defaultdict(set)
        self.message_handlers = defaultdict(list)
        
        # Metrics
        self.metrics = defaultdict(lambda: {
            "sent": 0,
            "received": 0,
            "failed": 0,
            "expired": 0
        })
        
        # Coordination
        self.agent_registry = {}
        self.agent_capabilities = defaultdict(set)
        self.locks = defaultdict(asyncio.Lock)
        
        # Background tasks
        self.tasks = []
        self.running = False
    
    async def start(self):
        """Start the message bus"""
        if self.running:
            return
        
        self.running = True
        
        # Start background tasks
        self.tasks = [
            asyncio.create_task(self._message_router()),
            asyncio.create_task(self._broadcast_handler()),
            asyncio.create_task(self._cleanup_expired()),
            asyncio.create_task(self._persist_messages()),
            asyncio.create_task(self._heartbeat_monitor())
        ]
        
        # Load persisted messages
        await self._load_persisted_messages()
        
        self.logger.info("Agent Message Bus started")
    
    async def stop(self):
        """Stop the message bus"""
        self.running = False
        
        # Cancel background tasks
        for task in self.tasks:
            task.cancel()
        
        await asyncio.gather(*self.tasks, return_exceptions=True)
        
        self.logger.info("Agent Message Bus stopped")
    
    async def register_agent(
        self,
        agent_id: str,
        capabilities: Set[str],
        handler: Optional[Callable] = None
    ):
        """Register an agent with the message bus"""
        self.agent_registry[agent_id] = {
            "registered_at": time.time(),
            "last_heartbeat": time.time(),
            "status": "active",
            "capabilities": capabilities
        }
        
        for capability in capabilities:
            self.agent_capabilities[capability].add(agent_id)
        
        if handler:
            self.message_handlers[agent_id].append(handler)
        
        self.logger.info(f"Agent {agent_id} registered with capabilities: {capabilities}")
    
    async def unregister_agent(self, agent_id: str):
        """Unregister an agent"""
        if agent_id in self.agent_registry:
            # Remove from capabilities
            for capability in self.agent_registry[agent_id]["capabilities"]:
                self.agent_capabilities[capability].discard(agent_id)
            
            del self.agent_registry[agent_id]
            
            # Clear handlers
            if agent_id in self.message_handlers:
                del self.message_handlers[agent_id]
            
            self.logger.info(f"Agent {agent_id} unregistered")
    
    async def send_message(self, message: AgentMessage) -> bool:
        """Send a message to an agent or broadcast"""
        try:
            # Add to history
            self.message_history.append(message)
            
            # Update metrics
            self.metrics[message.sender]["sent"] += 1
            
            if message.recipient:
                # Direct message
                queue = self.message_queues[message.recipient]
                await queue.put((message.priority.value, message.timestamp, message))
                self.logger.debug(f"Message {message.id} sent from {message.sender} to {message.recipient}")
            else:
                # Broadcast
                await self.broadcast_queue.put(message)
                self.logger.debug(f"Broadcast message {message.id} from {message.sender}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send message: {e}")
            self.metrics[message.sender]["failed"] += 1
            return False
    
    async def receive_message(
        self,
        agent_id: str,
        timeout: Optional[float] = None
    ) -> Optional[AgentMessage]:
        """Receive next message for an agent"""
        try:
            queue = self.message_queues[agent_id]
            
            if timeout:
                priority, timestamp, message = await asyncio.wait_for(
                    queue.get(), timeout=timeout
                )
            else:
                priority, timestamp, message = await queue.get()
            
            # Check expiration
            if message.is_expired():
                self.metrics[agent_id]["expired"] += 1
                return None
            
            self.metrics[agent_id]["received"] += 1
            return message
            
        except asyncio.TimeoutError:
            return None
        except Exception as e:
            self.logger.error(f"Error receiving message for {agent_id}: {e}")
            return None
    
    async def request_response(
        self,
        request: AgentMessage,
        timeout: float = 30.0
    ) -> Optional[AgentMessage]:
        """Send request and wait for response"""
        correlation_id = request.correlation_id or str(uuid4())
        request.correlation_id = correlation_id
        
        # Set up response listener
        response_future = asyncio.Future()
        
        async def response_handler(message: AgentMessage):
            if message.correlation_id == correlation_id:
                response_future.set_result(message)
        
        # Register temporary handler
        self.message_handlers[request.sender].append(response_handler)
        
        try:
            # Send request
            await self.send_message(request)
            
            # Wait for response
            response = await asyncio.wait_for(response_future, timeout=timeout)
            return response
            
        except asyncio.TimeoutError:
            self.logger.warning(f"Request {correlation_id} timed out")
            return None
        finally:
            # Remove handler
            self.message_handlers[request.sender].remove(response_handler)
    
    async def subscribe_to_topic(self, agent_id: str, topic: str):
        """Subscribe agent to a topic"""
        self.topic_subscribers[topic].add(agent_id)
        self.logger.debug(f"Agent {agent_id} subscribed to topic {topic}")
    
    async def unsubscribe_from_topic(self, agent_id: str, topic: str):
        """Unsubscribe agent from a topic"""
        self.topic_subscribers[topic].discard(agent_id)
        self.logger.debug(f"Agent {agent_id} unsubscribed from topic {topic}")
    
    async def publish_to_topic(self, topic: str, message: AgentMessage):
        """Publish message to all subscribers of a topic"""
        subscribers = self.topic_subscribers.get(topic, set())
        
        for subscriber in subscribers:
            topic_message = AgentMessage(
                sender=message.sender,
                recipient=subscriber,
                message_type=message.message_type,
                priority=message.priority,
                payload={**message.payload, "topic": topic},
                correlation_id=message.correlation_id
            )
            await self.send_message(topic_message)
    
    async def find_agent_with_capability(self, capability: str) -> Optional[str]:
        """Find an available agent with a specific capability"""
        agents = self.agent_capabilities.get(capability, set())
        
        # Find active agent with lowest load
        active_agents = [
            agent_id for agent_id in agents
            if self.agent_registry.get(agent_id, {}).get("status") == "active"
        ]
        
        if not active_agents:
            return None
        
        # Return agent with smallest queue
        return min(
            active_agents,
            key=lambda a: self.message_queues[a].qsize()
        )
    
    async def coordinate_task(
        self,
        task: Dict[str, Any],
        required_capabilities: Set[str]
    ) -> Dict[str, Any]:
        """Coordinate task execution across multiple agents"""
        results = {}
        
        for capability in required_capabilities:
            agent_id = await self.find_agent_with_capability(capability)
            
            if not agent_id:
                self.logger.warning(f"No agent found with capability: {capability}")
                continue
            
            # Send task request
            request = AgentMessage(
                sender="coordinator",
                recipient=agent_id,
                message_type=MessageType.TASK_REQUEST,
                priority=MessagePriority.HIGH,
                payload={"task": task, "capability": capability}
            )
            
            response = await self.request_response(request, timeout=60.0)
            
            if response:
                results[capability] = response.payload
            else:
                results[capability] = {"error": "No response received"}
        
        return results
    
    async def _message_router(self):
        """Route messages to handlers"""
        while self.running:
            try:
                # Process messages for each agent
                for agent_id, handlers in self.message_handlers.items():
                    message = await self.receive_message(agent_id, timeout=0.1)
                    
                    if message:
                        for handler in handlers:
                            try:
                                if asyncio.iscoroutinefunction(handler):
                                    await handler(message)
                                else:
                                    handler(message)
                            except Exception as e:
                                self.logger.error(f"Handler error for {agent_id}: {e}")
                
                await asyncio.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Message router error: {e}")
                await asyncio.sleep(1)
    
    async def _broadcast_handler(self):
        """Handle broadcast messages"""
        while self.running:
            try:
                message = await asyncio.wait_for(
                    self.broadcast_queue.get(), timeout=1.0
                )
                
                # Send to all registered agents
                for agent_id in self.agent_registry.keys():
                    if agent_id != message.sender:
                        broadcast_copy = AgentMessage(
                            sender=message.sender,
                            recipient=agent_id,
                            message_type=message.message_type,
                            priority=message.priority,
                            payload=message.payload,
                            correlation_id=message.correlation_id
                        )
                        await self.send_message(broadcast_copy)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"Broadcast handler error: {e}")
    
    async def _cleanup_expired(self):
        """Clean up expired messages"""
        while self.running:
            try:
                for agent_id, queue in self.message_queues.items():
                    # Check and remove expired messages
                    temp_messages = []
                    
                    while not queue.empty():
                        try:
                            priority, timestamp, message = queue.get_nowait()
                            if not message.is_expired():
                                temp_messages.append((priority, timestamp, message))
                            else:
                                self.metrics[agent_id]["expired"] += 1
                        except asyncio.QueueEmpty:
                            break
                    
                    # Re-add non-expired messages
                    for item in temp_messages:
                        await queue.put(item)
                
                await asyncio.sleep(30)  # Cleanup every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Cleanup error: {e}")
                await asyncio.sleep(30)
    
    async def _persist_messages(self):
        """Persist message history to disk"""
        while self.running:
            try:
                if self.message_history:
                    # Save recent messages
                    history_file = self.persist_path / "message_history.json"
                    
                    with open(history_file, 'w') as f:
                        messages = [
                            msg.to_dict() for msg in list(self.message_history)[-100:]
                        ]
                        json.dump(messages, f, indent=2, default=str)
                
                # Save metrics
                metrics_file = self.persist_path / "bus_metrics.json"
                with open(metrics_file, 'w') as f:
                    json.dump(dict(self.metrics), f, indent=2)
                
                await asyncio.sleep(60)  # Persist every minute
                
            except Exception as e:
                self.logger.error(f"Persistence error: {e}")
                await asyncio.sleep(60)
    
    async def _load_persisted_messages(self):
        """Load persisted messages on startup"""
        try:
            history_file = self.persist_path / "message_history.json"
            
            if history_file.exists():
                with open(history_file, 'r') as f:
                    messages_data = json.load(f)
                    
                for msg_data in messages_data:
                    message = AgentMessage.from_dict(msg_data)
                    if not message.is_expired():
                        self.message_history.append(message)
                
                self.logger.info(f"Loaded {len(self.message_history)} persisted messages")
                
        except Exception as e:
            self.logger.warning(f"Could not load persisted messages: {e}")
    
    async def _heartbeat_monitor(self):
        """Monitor agent heartbeats"""
        while self.running:
            try:
                current_time = time.time()
                
                for agent_id, info in self.agent_registry.items():
                    # Check last heartbeat
                    last_heartbeat = info.get("last_heartbeat", 0)
                    
                    if current_time - last_heartbeat > 120:  # 2 minutes
                        if info["status"] == "active":
                            info["status"] = "inactive"
                            self.logger.warning(f"Agent {agent_id} marked inactive - no heartbeat")
                            
                            # Send alert
                            alert = AgentMessage(
                                sender="message_bus",
                                recipient="",
                                message_type=MessageType.ALERT,
                                priority=MessagePriority.HIGH,
                                payload={
                                    "alert": "agent_inactive",
                                    "agent_id": agent_id,
                                    "last_seen": last_heartbeat
                                }
                            )
                            await self.broadcast_queue.put(alert)
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Heartbeat monitor error: {e}")
                await asyncio.sleep(30)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get message bus metrics"""
        return {
            "agents": len(self.agent_registry),
            "active_agents": sum(
                1 for info in self.agent_registry.values()
                if info["status"] == "active"
            ),
            "total_messages": len(self.message_history),
            "queued_messages": sum(q.qsize() for q in self.message_queues.values()),
            "message_metrics": dict(self.metrics),
            "capabilities": {
                cap: list(agents) for cap, agents in self.agent_capabilities.items()
            }
        }