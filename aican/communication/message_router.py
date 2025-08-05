"""
Agent Communication Protocol and Message Router

This module provides the communication infrastructure for the AiCan 2.0 multi-agent system,
enabling reliable message routing, delivery, and coordination between agents.
"""

import asyncio
import json
import redis
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Set
from enum import Enum
import uuid
from pathlib import Path

from aican.agents.base_specialized_agent import AgentMessage, MessagePriority
from aican.utils.logger import get_logger


class MessageStatus(Enum):
    """Message delivery status"""
    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    EXPIRED = "expired"
    ACKNOWLEDGED = "acknowledged"


class DeliveryMode(Enum):
    """Message delivery modes"""
    DIRECT = "direct"          # Direct agent-to-agent
    BROADCAST = "broadcast"    # One-to-many
    QUEUE = "queue"           # Persistent queue
    PUBLISH = "publish"       # Pub/Sub pattern


class MessageEnvelope:
    """Message envelope with routing and delivery information"""
    
    def __init__(
        self,
        message: AgentMessage,
        delivery_mode: DeliveryMode = DeliveryMode.DIRECT,
        ttl: int = 300,
        retry_count: int = 3
    ):
        self.envelope_id = str(uuid.uuid4())
        self.message = message
        self.delivery_mode = delivery_mode
        self.ttl = ttl
        self.retry_count = retry_count
        self.created_at = datetime.utcnow()
        self.status = MessageStatus.PENDING
        self.attempts = 0
        self.last_attempt = None
        self.delivery_path = []
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert envelope to dictionary"""
        return {
            "envelope_id": self.envelope_id,
            "message": self.message.to_dict(),
            "delivery_mode": self.delivery_mode.value,
            "ttl": self.ttl,
            "retry_count": self.retry_count,
            "created_at": self.created_at.isoformat(),
            "status": self.status.value,
            "attempts": self.attempts,
            "last_attempt": self.last_attempt.isoformat() if self.last_attempt else None,
            "delivery_path": self.delivery_path
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MessageEnvelope':
        """Create envelope from dictionary"""
        message = AgentMessage.from_dict(data["message"])
        envelope = cls(
            message=message,
            delivery_mode=DeliveryMode(data["delivery_mode"]),
            ttl=data["ttl"],
            retry_count=data["retry_count"]
        )
        envelope.envelope_id = data["envelope_id"]
        envelope.created_at = datetime.fromisoformat(data["created_at"])
        envelope.status = MessageStatus(data["status"])
        envelope.attempts = data["attempts"]
        envelope.last_attempt = datetime.fromisoformat(data["last_attempt"]) if data["last_attempt"] else None
        envelope.delivery_path = data["delivery_path"]
        return envelope
    
    def is_expired(self) -> bool:
        """Check if message has expired"""
        return datetime.utcnow() > self.created_at + timedelta(seconds=self.ttl)


class MessageRouter:
    """Central message router for agent communication"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize message router"""
        self.config = config
        self.logger = get_logger("MessageRouter")
        
        # Redis connection for message persistence
        redis_config = config.get("redis", {})
        self.redis_client = redis.Redis(
            host=redis_config.get("host", "localhost"),
            port=redis_config.get("port", 6379),
            db=redis_config.get("db", 0),
            decode_responses=True
        )
        
        # Agent registry
        self.registered_agents: Dict[str, Dict[str, Any]] = {}
        self.agent_callbacks: Dict[str, Callable] = {}
        
        # Message tracking
        self.pending_messages: Dict[str, MessageEnvelope] = {}
        self.message_history: List[MessageEnvelope] = []
        self.max_history_size = config.get("max_history_size", 1000)
        
        # Routing rules
        self.routing_rules: Dict[str, Dict[str, Any]] = {}
        self.subscription_patterns: Dict[str, Set[str]] = {}
        
        # Performance metrics
        self.metrics = {
            "messages_routed": 0,
            "messages_delivered": 0,
            "messages_failed": 0,
            "average_delivery_time": 0,
            "active_routes": 0
        }
        
        # Background tasks
        self._background_tasks: List[asyncio.Task] = []
        self._running = False
        
        self.logger.info("Message router initialized")
    
    async def start(self) -> None:
        """Start the message router"""
        self._running = True
        
        # Start background tasks
        self._background_tasks = [
            asyncio.create_task(self._process_message_queue()),
            asyncio.create_task(self._cleanup_expired_messages()),
            asyncio.create_task(self._retry_failed_messages()),
            asyncio.create_task(self._update_metrics())
        ]
        
        self.logger.info("Message router started")
    
    async def stop(self) -> None:
        """Stop the message router"""
        self._running = False
        
        # Cancel background tasks
        for task in self._background_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        await asyncio.gather(*self._background_tasks, return_exceptions=True)
        
        self.logger.info("Message router stopped")
    
    def register_agent(
        self,
        agent_id: str,
        agent_type: str,
        callback: Callable,
        capabilities: List[str] = None,
        routing_rules: Dict[str, Any] = None
    ) -> bool:
        """Register an agent with the router"""
        try:
            agent_info = {
                "agent_id": agent_id,
                "agent_type": agent_type,
                "capabilities": capabilities or [],
                "routing_rules": routing_rules or {},
                "registered_at": datetime.utcnow().isoformat(),
                "message_count": 0
            }
            
            self.registered_agents[agent_id] = agent_info
            self.agent_callbacks[agent_id] = callback
            
            # Apply routing rules
            if routing_rules:
                self.routing_rules[agent_id] = routing_rules
            
            self.logger.info(f"Registered agent: {agent_id} ({agent_type})")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register agent {agent_id}: {e}")
            return False
    
    def unregister_agent(self, agent_id: str) -> bool:
        """Unregister an agent"""
        try:
            if agent_id in self.registered_agents:
                del self.registered_agents[agent_id]
                del self.agent_callbacks[agent_id]
                
                if agent_id in self.routing_rules:
                    del self.routing_rules[agent_id]
                
                self.logger.info(f"Unregistered agent: {agent_id}")
                return True
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to unregister agent {agent_id}: {e}")
            return False
    
    async def route_message(
        self,
        message: AgentMessage,
        delivery_mode: DeliveryMode = DeliveryMode.DIRECT,
        ttl: int = 300,
        retry_count: int = 3
    ) -> str:
        """Route a message to its destination"""
        try:
            # Create message envelope
            envelope = MessageEnvelope(
                message=message,
                delivery_mode=delivery_mode,
                ttl=ttl,
                retry_count=retry_count
            )
            
            # Validate recipients
            if delivery_mode == DeliveryMode.DIRECT:
                if message.recipient not in self.registered_agents:
                    raise ValueError(f"Unknown recipient: {message.recipient}")
            
            # Store in pending messages
            self.pending_messages[envelope.envelope_id] = envelope
            
            # Queue for processing
            await self._queue_message(envelope)
            
            self.metrics["messages_routed"] += 1
            
            self.logger.debug(f"Routed message: {envelope.envelope_id}")
            return envelope.envelope_id
            
        except Exception as e:
            self.logger.error(f"Failed to route message: {e}")
            raise
    
    async def _queue_message(self, envelope: MessageEnvelope) -> None:
        """Queue message for delivery"""
        try:
            # Serialize envelope
            envelope_data = json.dumps(envelope.to_dict())
            
            # Queue in Redis based on priority
            queue_name = f"message_queue_{envelope.message.priority.value}"
            await asyncio.to_thread(
                self.redis_client.lpush,
                queue_name,
                envelope_data
            )
            
        except Exception as e:
            self.logger.error(f"Failed to queue message: {e}")
            envelope.status = MessageStatus.FAILED
    
    async def _process_message_queue(self) -> None:
        """Process queued messages"""
        while self._running:
            try:
                # Process messages by priority
                for priority in MessagePriority:
                    queue_name = f"message_queue_{priority.value}"
                    
                    # Get message from queue
                    message_data = await asyncio.to_thread(
                        self.redis_client.brpop,
                        queue_name,
                        timeout=1
                    )
                    
                    if message_data:
                        _, envelope_json = message_data
                        envelope = MessageEnvelope.from_dict(json.loads(envelope_json))
                        
                        # Deliver message
                        await self._deliver_message(envelope)
                        
                        # Break to process highest priority first
                        break
                
            except Exception as e:
                self.logger.error(f"Error processing message queue: {e}")
                await asyncio.sleep(1)
    
    async def _deliver_message(self, envelope: MessageEnvelope) -> None:
        """Deliver a message to its recipient(s)"""
        try:
            envelope.attempts += 1
            envelope.last_attempt = datetime.utcnow()
            
            # Check if expired
            if envelope.is_expired():
                envelope.status = MessageStatus.EXPIRED
                self._move_to_history(envelope)
                return
            
            message = envelope.message
            
            if envelope.delivery_mode == DeliveryMode.DIRECT:
                await self._deliver_direct(envelope)
            elif envelope.delivery_mode == DeliveryMode.BROADCAST:
                await self._deliver_broadcast(envelope)
            elif envelope.delivery_mode == DeliveryMode.QUEUE:
                await self._deliver_queue(envelope)
            elif envelope.delivery_mode == DeliveryMode.PUBLISH:
                await self._deliver_publish(envelope)
            
        except Exception as e:
            self.logger.error(f"Failed to deliver message {envelope.envelope_id}: {e}")
            envelope.status = MessageStatus.FAILED
            
            # Retry if attempts remaining
            if envelope.attempts < envelope.retry_count:
                await asyncio.sleep(2 ** envelope.attempts)  # Exponential backoff
                await self._queue_message(envelope)
            else:
                self.metrics["messages_failed"] += 1
                self._move_to_history(envelope)
    
    async def _deliver_direct(self, envelope: MessageEnvelope) -> None:
        """Deliver message directly to recipient"""
        message = envelope.message
        recipient_id = message.recipient
        
        if recipient_id not in self.agent_callbacks:
            raise Exception(f"Agent not available: {recipient_id}")
        
        # Get agent callback
        callback = self.agent_callbacks[recipient_id]
        
        # Deliver message
        await callback(message)
        
        # Update status
        envelope.status = MessageStatus.DELIVERED
        envelope.delivery_path.append(f"direct:{recipient_id}")
        
        # Update metrics
        self.metrics["messages_delivered"] += 1
        self.registered_agents[recipient_id]["message_count"] += 1
        
        # Move to history
        self._move_to_history(envelope)
        
        self.logger.debug(f"Delivered message {envelope.envelope_id} to {recipient_id}")
    
    async def _deliver_broadcast(self, envelope: MessageEnvelope) -> None:
        """Broadcast message to multiple recipients"""
        message = envelope.message
        delivered_count = 0
        
        # Determine recipients based on broadcast criteria
        recipients = self._get_broadcast_recipients(envelope)
        
        # Deliver to each recipient
        for recipient_id in recipients:
            if recipient_id in self.agent_callbacks:
                try:
                    callback = self.agent_callbacks[recipient_id]
                    await callback(message)
                    delivered_count += 1
                    envelope.delivery_path.append(f"broadcast:{recipient_id}")
                except Exception as e:
                    self.logger.warning(f"Failed to deliver broadcast to {recipient_id}: {e}")
        
        # Update status
        if delivered_count > 0:
            envelope.status = MessageStatus.DELIVERED
            self.metrics["messages_delivered"] += delivered_count
        else:
            envelope.status = MessageStatus.FAILED
        
        self._move_to_history(envelope)
    
    async def _deliver_queue(self, envelope: MessageEnvelope) -> None:
        """Deliver message via persistent queue"""
        # Store in persistent queue
        queue_key = f"persistent_queue:{envelope.message.recipient}"
        envelope_data = json.dumps(envelope.to_dict())
        
        await asyncio.to_thread(
            self.redis_client.lpush,
            queue_key,
            envelope_data
        )
        
        envelope.status = MessageStatus.DELIVERED
        envelope.delivery_path.append(f"queue:{envelope.message.recipient}")
        self._move_to_history(envelope)
    
    async def _deliver_publish(self, envelope: MessageEnvelope) -> None:
        """Publish message to subscribers"""
        channel = envelope.message.recipient
        envelope_data = json.dumps(envelope.to_dict())
        
        subscribers = await asyncio.to_thread(
            self.redis_client.publish,
            channel,
            envelope_data
        )
        
        envelope.status = MessageStatus.DELIVERED
        envelope.delivery_path.append(f"publish:{channel}:{subscribers}")
        self._move_to_history(envelope)
    
    def _get_broadcast_recipients(self, envelope: MessageEnvelope) -> List[str]:
        """Get recipients for broadcast message"""
        recipients = []
        
        # Broadcast to all agents of specific type
        target_type = envelope.message.payload.get("target_type")
        if target_type:
            recipients = [
                agent_id for agent_id, info in self.registered_agents.items()
                if info["agent_type"] == target_type
            ]
        else:
            # Broadcast to all agents
            recipients = list(self.registered_agents.keys())
        
        # Exclude sender
        if envelope.message.sender in recipients:
            recipients.remove(envelope.message.sender)
        
        return recipients
    
    def _move_to_history(self, envelope: MessageEnvelope) -> None:
        """Move envelope to history"""
        # Remove from pending
        if envelope.envelope_id in self.pending_messages:
            del self.pending_messages[envelope.envelope_id]
        
        # Add to history
        self.message_history.append(envelope)
        
        # Trim history if needed
        if len(self.message_history) > self.max_history_size:
            self.message_history = self.message_history[-self.max_history_size:]
    
    async def _cleanup_expired_messages(self) -> None:
        """Clean up expired messages"""
        while self._running:
            try:
                expired_envelopes = [
                    envelope for envelope in self.pending_messages.values()
                    if envelope.is_expired()
                ]
                
                for envelope in expired_envelopes:
                    envelope.status = MessageStatus.EXPIRED
                    self._move_to_history(envelope)
                    self.logger.debug(f"Expired message: {envelope.envelope_id}")
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                self.logger.error(f"Error cleaning expired messages: {e}")
                await asyncio.sleep(10)
    
    async def _retry_failed_messages(self) -> None:
        """Retry failed messages"""
        while self._running:
            try:
                # Find messages ready for retry
                now = datetime.utcnow()
                retry_envelopes = [
                    envelope for envelope in self.pending_messages.values()
                    if (envelope.status == MessageStatus.FAILED and
                        envelope.attempts < envelope.retry_count and
                        envelope.last_attempt and
                        now > envelope.last_attempt + timedelta(seconds=2 ** envelope.attempts))
                ]
                
                for envelope in retry_envelopes:
                    await self._queue_message(envelope)
                    self.logger.debug(f"Retrying message: {envelope.envelope_id}")
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error retrying messages: {e}")
                await asyncio.sleep(10)
    
    async def _update_metrics(self) -> None:
        """Update routing metrics"""
        while self._running:
            try:
                # Calculate average delivery time
                recent_messages = [
                    envelope for envelope in self.message_history[-100:]
                    if envelope.status == MessageStatus.DELIVERED and envelope.last_attempt
                ]
                
                if recent_messages:
                    total_time = sum(
                        (envelope.last_attempt - envelope.created_at).total_seconds()
                        for envelope in recent_messages
                    )
                    self.metrics["average_delivery_time"] = total_time / len(recent_messages)
                
                # Update active routes
                self.metrics["active_routes"] = len(self.pending_messages)
                
                await asyncio.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error updating metrics: {e}")
                await asyncio.sleep(10)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get routing metrics"""
        return {
            **self.metrics,
            "registered_agents": len(self.registered_agents),
            "pending_messages": len(self.pending_messages),
            "history_size": len(self.message_history)
        }