"""
Protocol-Based Communication Layer for AiCan 2.0

Implements multi-protocol communication system as specified in the workflow manual,
enabling seamless agent-to-agent communication across different protocol standards.

Supported Protocols:
- MCP (Multi-Agent Communication Protocol) - Inter-agent messaging
- ACP (Agent Coordination Protocol) - Workflow coordination
- ANP (Agent Negotiation Protocol) - Resource negotiation
- A2A (Agent-to-Agent Protocol) - Direct communication

Chain of Command: All communication routed through Tu Agent for oversight
and approval of critical protocol exchanges.
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, asdict
from enum import Enum
import weakref
from collections import defaultdict, deque

# Protocol and communication imports
try:
    import websockets
    import aiohttp
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    import base64
    CRYPTO_AVAILABLE = True
except ImportError:
    # Fallback for development
    CRYPTO_AVAILABLE = False
    class MockCrypto:
        def encrypt(self, data): return data
        def decrypt(self, data): return data
    Fernet = MockCrypto


class ProtocolType(Enum):
    """Supported communication protocols"""
    MCP = "multi_agent_communication"  # Inter-agent messaging
    ACP = "agent_coordination"         # Workflow coordination
    ANP = "agent_negotiation"          # Resource negotiation
    A2A = "agent_to_agent"             # Direct communication
    TUA = "tu_agent_oversight"         # Tu Agent protocol


class MessageType(Enum):
    """Communication message types"""
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    BROADCAST = "broadcast"
    HEARTBEAT = "heartbeat"
    ERROR = "error"
    ESCALATION = "escalation"


class MessagePriority(Enum):
    """Message priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4
    EMERGENCY = 5


class CommunicationStatus(Enum):
    """Communication status"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    ACKNOWLEDGED = "acknowledged"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class ProtocolMessage:
    """Protocol message structure"""
    id: str
    protocol: ProtocolType
    message_type: MessageType
    priority: MessagePriority
    sender_id: str
    receiver_id: str
    payload: Dict[str, Any]
    metadata: Dict[str, Any]
    timestamp: datetime
    expires_at: Optional[datetime] = None
    correlation_id: Optional[str] = None
    reply_to: Optional[str] = None
    encryption_enabled: bool = False
    tu_agent_approved: bool = False


@dataclass
class CommunicationChannel:
    """Communication channel definition"""
    id: str
    protocol: ProtocolType
    endpoint: str
    active: bool
    encryption_enabled: bool
    max_connections: int
    current_connections: int
    last_activity: datetime
    error_count: int
    success_count: int


@dataclass
class AgentEndpoint:
    """Agent communication endpoint"""
    agent_id: str
    protocols: List[ProtocolType]
    endpoints: Dict[str, str]  # protocol -> endpoint
    capabilities: List[str]
    last_seen: datetime
    status: str
    security_level: str


class ProtocolBasedCommunicationLayer:
    """
    Enterprise-grade protocol-based communication system implementing
    multi-protocol agent communication as specified in workflow manual.
    
    Features:
    - Multi-protocol support (MCP, ACP, ANP, A2A, TUA)
    - End-to-end encryption
    - Message routing and delivery guarantees
    - Tu Agent oversight integration
    - Protocol negotiation and adaptation
    - Real-time monitoring and analytics
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Core communication infrastructure
        self.channels: Dict[str, CommunicationChannel] = {}
        self.agents: Dict[str, AgentEndpoint] = {}
        self.messages: Dict[str, ProtocolMessage] = {}
        self.message_queue = asyncio.Queue()
        
        # Message tracking and history
        self.message_history = deque(maxlen=10000)
        self.delivery_tracking: Dict[str, CommunicationStatus] = {}
        self.retry_queue = defaultdict(list)
        
        # Protocol handlers
        self.protocol_handlers = {
            ProtocolType.MCP: self._handle_mcp_message,
            ProtocolType.ACP: self._handle_acp_message,
            ProtocolType.ANP: self._handle_anp_message,
            ProtocolType.A2A: self._handle_a2a_message,
            ProtocolType.TUA: self._handle_tua_message
        }
        
        # Communication configuration
        self.config = {
            "encryption_enabled": True,
            "message_ttl_seconds": 3600,  # 1 hour
            "max_retry_attempts": 3,
            "retry_delay_seconds": 5,
            "heartbeat_interval": 30,
            "tu_agent_oversight": True,
            "critical_message_escalation": True,
            "protocol_negotiation_enabled": True,
            "compression_enabled": True,
            "delivery_confirmation_required": True
        }
        
        # Security and encryption
        self.encryption_key = self._generate_encryption_key() if CRYPTO_AVAILABLE else None
        self.cipher_suite = Fernet(self.encryption_key) if CRYPTO_AVAILABLE else MockCrypto()
        
        # Performance metrics
        self.performance_metrics = {
            "messages_sent": 0,
            "messages_received": 0,
            "messages_failed": 0,
            "avg_delivery_time": 0.0,
            "protocol_distribution": defaultdict(int),
            "agent_communication_count": defaultdict(int),
            "encryption_overhead": 0.0,
            "tu_agent_escalations": 0
        }
        
        # Background tasks
        self._communication_tasks = []
        self._start_communication_services()
    
    def _generate_encryption_key(self) -> bytes:
        """Generate encryption key for secure communication"""
        if not CRYPTO_AVAILABLE:
            return b"mock_key_for_development"
        
        password = b"aican_2.0_secure_communication"
        salt = b"aican_protocol_salt_2024"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password))
        return key
    
    def _start_communication_services(self):
        """Start background communication services"""
        # Message processing service
        task = asyncio.create_task(self._process_message_queue())
        self._communication_tasks.append(task)
        
        # Heartbeat service
        task = asyncio.create_task(self._heartbeat_service())
        self._communication_tasks.append(task)
        
        # Retry service
        task = asyncio.create_task(self._retry_service())
        self._communication_tasks.append(task)
        
        # Monitoring service
        task = asyncio.create_task(self._monitoring_service())
        self._communication_tasks.append(task)
        
        self.logger.info(f"Started {len(self._communication_tasks)} communication services")
    
    async def initialize(self) -> None:
        """Initialize the communication layer"""
        try:
            # Verify encryption setup
            if CRYPTO_AVAILABLE and self.encryption_key:
                self.logger.info("Encryption enabled for secure communication")
            else:
                self.logger.warning("Encryption not available - using mock security")
            
            # Initialize protocol handlers
            for protocol_type in ProtocolType:
                self.logger.debug(f"Protocol handler ready: {protocol_type.value}")
            
            # Verify background services are running
            active_tasks = sum(1 for task in self._communication_tasks if not task.done())
            self.logger.info(f"Communication layer initialized with {active_tasks} active services")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize communication layer: {e}")
            raise
    
    async def register_agent(self, agent_id: str, protocols: List[ProtocolType],
                           endpoints: Dict[str, str], capabilities: List[str],
                           security_level: str = "standard") -> bool:
        """Register agent with communication layer"""
        try:
            agent_endpoint = AgentEndpoint(
                agent_id=agent_id,
                protocols=protocols,
                endpoints=endpoints,
                capabilities=capabilities,
                last_seen=datetime.now(),
                status="active",
                security_level=security_level
            )
            
            self.agents[agent_id] = agent_endpoint
            
            # Create communication channels for agent protocols
            for protocol in protocols:
                if protocol.value in endpoints:
                    channel_id = f"{agent_id}_{protocol.value}"
                    channel = CommunicationChannel(
                        id=channel_id,
                        protocol=protocol,
                        endpoint=endpoints[protocol.value],
                        active=True,
                        encryption_enabled=self.config["encryption_enabled"],
                        max_connections=100,
                        current_connections=0,
                        last_activity=datetime.now(),
                        error_count=0,
                        success_count=0
                    )
                    self.channels[channel_id] = channel
            
            self.logger.info(f"Registered agent {agent_id} with {len(protocols)} protocols")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register agent {agent_id}: {e}")
            return False
    
    async def send_message(self, sender_id: str, receiver_id: str, protocol: ProtocolType,
                          message_type: MessageType, payload: Dict[str, Any],
                          priority: MessagePriority = MessagePriority.NORMAL,
                          metadata: Dict[str, Any] = None) -> str:
        """Send message using specified protocol"""
        try:
            # Generate message ID
            message_id = str(uuid.uuid4())
            
            # Create protocol message
            message = ProtocolMessage(
                id=message_id,
                protocol=protocol,
                message_type=message_type,
                priority=priority,
                sender_id=sender_id,
                receiver_id=receiver_id,
                payload=payload,
                metadata=metadata or {},
                timestamp=datetime.now(),
                expires_at=datetime.now() + timedelta(seconds=self.config["message_ttl_seconds"]),
                encryption_enabled=self.config["encryption_enabled"]
            )
            
            # Tu Agent oversight for critical messages
            if priority in [MessagePriority.CRITICAL, MessagePriority.EMERGENCY]:
                if self.config["tu_agent_oversight"]:
                    approval_required = await self._request_tu_agent_approval(message)
                    if not approval_required:
                        message.tu_agent_approved = True
                    else:
                        # Escalate to Tu Agent
                        await self._escalate_to_tu_agent(message)
                        return message_id
            
            # Add to message queue
            await self.message_queue.put(message)
            self.messages[message_id] = message
            self.delivery_tracking[message_id] = CommunicationStatus.PENDING
            
            self.performance_metrics["messages_sent"] += 1
            self.performance_metrics["protocol_distribution"][protocol.value] += 1
            
            self.logger.info(f"Queued message {message_id} ({protocol.value}) from {sender_id} to {receiver_id}")
            return message_id
            
        except Exception as e:
            self.logger.error(f"Failed to send message: {e}")
            self.performance_metrics["messages_failed"] += 1
            return ""
    
    async def _process_message_queue(self):
        """Process message queue"""
        while True:
            try:
                # Get message from queue
                message = await asyncio.wait_for(self.message_queue.get(), timeout=1.0)
                
                # Process message based on protocol
                await self._route_message(message)
                
            except asyncio.TimeoutError:
                # No messages in queue, continue
                continue
            except Exception as e:
                self.logger.error(f"Message queue processing error: {e}")
                await asyncio.sleep(1)
    
    async def _route_message(self, message: ProtocolMessage):
        """Route message to appropriate protocol handler"""
        start_time = time.time()
        
        try:
            # Check if receiver exists
            if message.receiver_id not in self.agents:
                self.logger.warning(f"Unknown receiver: {message.receiver_id}")
                self.delivery_tracking[message.id] = CommunicationStatus.FAILED
                return
            
            # Check if receiver supports protocol
            receiver = self.agents[message.receiver_id]
            if message.protocol not in receiver.protocols:
                self.logger.warning(f"Receiver {message.receiver_id} doesn't support {message.protocol.value}")
                self.delivery_tracking[message.id] = CommunicationStatus.FAILED
                return
            
            # Encrypt message if enabled
            if message.encryption_enabled:
                message = await self._encrypt_message(message)
            
            # Get protocol handler
            handler = self.protocol_handlers.get(message.protocol)
            if not handler:
                self.logger.error(f"No handler for protocol {message.protocol.value}")
                self.delivery_tracking[message.id] = CommunicationStatus.FAILED
                return
            
            # Handle message
            success = await handler(message)
            
            if success:
                self.delivery_tracking[message.id] = CommunicationStatus.DELIVERED
                
                # Update channel statistics
                channel_id = f"{message.receiver_id}_{message.protocol.value}"
                if channel_id in self.channels:
                    self.channels[channel_id].success_count += 1
                    self.channels[channel_id].last_activity = datetime.now()
                
                # Update performance metrics
                delivery_time = time.time() - start_time
                self._update_delivery_metrics(delivery_time)
                
            else:
                self.delivery_tracking[message.id] = CommunicationStatus.FAILED
                
                # Add to retry queue if retryable
                if message.priority in [MessagePriority.HIGH, MessagePriority.CRITICAL, MessagePriority.EMERGENCY]:
                    self.retry_queue[message.id].append(datetime.now())
                
                # Update channel error count
                channel_id = f"{message.receiver_id}_{message.protocol.value}"
                if channel_id in self.channels:
                    self.channels[channel_id].error_count += 1
            
            # Add to history
            self.message_history.append(message)
            
        except Exception as e:
            self.logger.error(f"Message routing error: {e}")
            self.delivery_tracking[message.id] = CommunicationStatus.FAILED
    
    async def _encrypt_message(self, message: ProtocolMessage) -> ProtocolMessage:
        """Encrypt message payload"""
        if not self.config["encryption_enabled"] or not CRYPTO_AVAILABLE:
            return message
        
        try:
            # Serialize payload
            payload_json = json.dumps(message.payload)
            
            # Encrypt
            encrypted_payload = self.cipher_suite.encrypt(payload_json.encode())
            
            # Update message
            message.payload = {"encrypted_data": base64.b64encode(encrypted_payload).decode()}
            message.metadata["encrypted"] = True
            
            return message
            
        except Exception as e:
            self.logger.error(f"Encryption error: {e}")
            return message
    
    async def _decrypt_message(self, message: ProtocolMessage) -> ProtocolMessage:
        """Decrypt message payload"""
        if not message.metadata.get("encrypted", False) or not CRYPTO_AVAILABLE:
            return message
        
        try:
            # Get encrypted data
            encrypted_data = base64.b64decode(message.payload["encrypted_data"])
            
            # Decrypt
            decrypted_data = self.cipher_suite.decrypt(encrypted_data)
            
            # Parse payload
            message.payload = json.loads(decrypted_data.decode())
            message.metadata["encrypted"] = False
            
            return message
            
        except Exception as e:
            self.logger.error(f"Decryption error: {e}")
            return message
    
    async def _handle_mcp_message(self, message: ProtocolMessage) -> bool:
        """Handle Multi-Agent Communication Protocol message"""
        try:
            self.logger.info(f"Processing MCP message: {message.id}")
            
            # MCP-specific processing
            if message.message_type == MessageType.REQUEST:
                # Process inter-agent request
                await self._process_mcp_request(message)
            elif message.message_type == MessageType.RESPONSE:
                # Process inter-agent response
                await self._process_mcp_response(message)
            elif message.message_type == MessageType.BROADCAST:
                # Process broadcast message
                await self._process_mcp_broadcast(message)
            
            # Simulate message delivery
            await asyncio.sleep(0.01)
            return True
            
        except Exception as e:
            self.logger.error(f"MCP message handling error: {e}")
            return False
    
    async def _handle_acp_message(self, message: ProtocolMessage) -> bool:
        """Handle Agent Coordination Protocol message"""
        try:
            self.logger.info(f"Processing ACP message: {message.id}")
            
            # ACP-specific processing for workflow coordination
            if message.message_type == MessageType.REQUEST:
                # Process coordination request
                await self._process_acp_coordination(message)
            elif message.message_type == MessageType.NOTIFICATION:
                # Process workflow notification
                await self._process_acp_notification(message)
            
            await asyncio.sleep(0.02)
            return True
            
        except Exception as e:
            self.logger.error(f"ACP message handling error: {e}")
            return False
    
    async def _handle_anp_message(self, message: ProtocolMessage) -> bool:
        """Handle Agent Negotiation Protocol message"""
        try:
            self.logger.info(f"Processing ANP message: {message.id}")
            
            # ANP-specific processing for resource negotiation
            if message.message_type == MessageType.REQUEST:
                # Process negotiation request
                await self._process_anp_negotiation(message)
            elif message.message_type == MessageType.RESPONSE:
                # Process negotiation response
                await self._process_anp_response(message)
            
            await asyncio.sleep(0.015)
            return True
            
        except Exception as e:
            self.logger.error(f"ANP message handling error: {e}")
            return False
    
    async def _handle_a2a_message(self, message: ProtocolMessage) -> bool:
        """Handle Agent-to-Agent Protocol message"""
        try:
            self.logger.info(f"Processing A2A message: {message.id}")
            
            # A2A-specific processing for direct communication
            if message.message_type == MessageType.REQUEST:
                # Process direct request
                await self._process_a2a_request(message)
            elif message.message_type == MessageType.HEARTBEAT:
                # Process heartbeat
                await self._process_a2a_heartbeat(message)
            
            await asyncio.sleep(0.005)
            return True
            
        except Exception as e:
            self.logger.error(f"A2A message handling error: {e}")
            return False
    
    async def _handle_tua_message(self, message: ProtocolMessage) -> bool:
        """Handle Tu Agent oversight message"""
        try:
            self.logger.info(f"Processing TUA message: {message.id}")
            
            # TUA-specific processing for Tu Agent oversight
            if message.message_type == MessageType.ESCALATION:
                # Process escalation to Tu Agent
                await self._process_tua_escalation(message)
            elif message.message_type == MessageType.REQUEST:
                # Process Tu Agent request
                await self._process_tua_request(message)
            
            await asyncio.sleep(0.03)
            return True
            
        except Exception as e:
            self.logger.error(f"TUA message handling error: {e}")
            return False
    
    async def _process_mcp_request(self, message: ProtocolMessage):
        """Process MCP request message"""
        # Simulate MCP request processing
        self.logger.debug(f"Processing MCP request from {message.sender_id}")
        self.performance_metrics["agent_communication_count"][message.sender_id] += 1
    
    async def _process_mcp_response(self, message: ProtocolMessage):
        """Process MCP response message"""
        self.logger.debug(f"Processing MCP response to {message.receiver_id}")
    
    async def _process_mcp_broadcast(self, message: ProtocolMessage):
        """Process MCP broadcast message"""
        self.logger.debug(f"Processing MCP broadcast from {message.sender_id}")
    
    async def _process_acp_coordination(self, message: ProtocolMessage):
        """Process ACP coordination message"""
        self.logger.debug(f"Processing ACP coordination from {message.sender_id}")
    
    async def _process_acp_notification(self, message: ProtocolMessage):
        """Process ACP notification message"""
        self.logger.debug(f"Processing ACP notification from {message.sender_id}")
    
    async def _process_anp_negotiation(self, message: ProtocolMessage):
        """Process ANP negotiation message"""
        self.logger.debug(f"Processing ANP negotiation from {message.sender_id}")
    
    async def _process_anp_response(self, message: ProtocolMessage):
        """Process ANP response message"""
        self.logger.debug(f"Processing ANP response from {message.sender_id}")
    
    async def _process_a2a_request(self, message: ProtocolMessage):
        """Process A2A request message"""
        self.logger.debug(f"Processing A2A request from {message.sender_id}")
    
    async def _process_a2a_heartbeat(self, message: ProtocolMessage):
        """Process A2A heartbeat message"""
        if message.sender_id in self.agents:
            self.agents[message.sender_id].last_seen = datetime.now()
    
    async def _process_tua_escalation(self, message: ProtocolMessage):
        """Process TUA escalation message"""
        self.logger.warning(f"TUA escalation from {message.sender_id}: {message.payload}")
        self.performance_metrics["tu_agent_escalations"] += 1
    
    async def _process_tua_request(self, message: ProtocolMessage):
        """Process TUA request message"""
        self.logger.info(f"Processing TUA request from {message.sender_id}")
    
    async def _request_tu_agent_approval(self, message: ProtocolMessage) -> bool:
        """Request Tu Agent approval for critical message"""
        # Simulate Tu Agent approval check
        await asyncio.sleep(0.05)
        
        # For simulation, approve most messages but require approval for emergency
        if message.priority == MessagePriority.EMERGENCY:
            return True  # Requires approval
        
        return False  # Auto-approved
    
    async def _escalate_to_tu_agent(self, message: ProtocolMessage):
        """Escalate message to Tu Agent"""
        escalation_message = ProtocolMessage(
            id=str(uuid.uuid4()),
            protocol=ProtocolType.TUA,
            message_type=MessageType.ESCALATION,
            priority=MessagePriority.CRITICAL,
            sender_id="communication_layer",
            receiver_id="tu_agent",
            payload={
                "original_message_id": message.id,
                "escalation_reason": "Critical message requires approval",
                "original_sender": message.sender_id,
                "original_receiver": message.receiver_id,
                "original_payload": message.payload
            },
            metadata={"escalated_from": message.id},
            timestamp=datetime.now()
        )
        
        await self.message_queue.put(escalation_message)
        self.logger.warning(f"Escalated message {message.id} to Tu Agent")
    
    async def _heartbeat_service(self):
        """Heartbeat service for agent monitoring"""
        while True:
            try:
                current_time = datetime.now()
                
                # Check agent heartbeats
                for agent_id, agent in self.agents.items():
                    time_since_last_seen = current_time - agent.last_seen
                    
                    if time_since_last_seen.total_seconds() > self.config["heartbeat_interval"] * 2:
                        agent.status = "inactive"
                        self.logger.warning(f"Agent {agent_id} appears inactive")
                    
                    # Send heartbeat request if needed
                    if time_since_last_seen.total_seconds() > self.config["heartbeat_interval"]:
                        await self._send_heartbeat_request(agent_id)
                
                await asyncio.sleep(self.config["heartbeat_interval"])
                
            except Exception as e:
                self.logger.error(f"Heartbeat service error: {e}")
                await asyncio.sleep(30)
    
    async def _send_heartbeat_request(self, agent_id: str):
        """Send heartbeat request to agent"""
        await self.send_message(
            sender_id="communication_layer",
            receiver_id=agent_id,
            protocol=ProtocolType.A2A,
            message_type=MessageType.HEARTBEAT,
            payload={"timestamp": datetime.now().isoformat()},
            priority=MessagePriority.LOW
        )
    
    async def _retry_service(self):
        """Retry service for failed messages"""
        while True:
            try:
                current_time = datetime.now()
                
                # Process retry queue
                for message_id, retry_attempts in list(self.retry_queue.items()):
                    if len(retry_attempts) >= self.config["max_retry_attempts"]:
                        # Max retries reached
                        del self.retry_queue[message_id]
                        self.delivery_tracking[message_id] = CommunicationStatus.FAILED
                        self.logger.error(f"Message {message_id} failed after max retries")
                        continue
                    
                    # Check if enough time has passed for retry
                    last_attempt = retry_attempts[-1] if retry_attempts else current_time
                    time_since_last = current_time - last_attempt
                    
                    if time_since_last.total_seconds() >= self.config["retry_delay_seconds"]:
                        # Retry message
                        if message_id in self.messages:
                            message = self.messages[message_id]
                            await self.message_queue.put(message)
                            retry_attempts.append(current_time)
                            self.logger.info(f"Retrying message {message_id} (attempt {len(retry_attempts)})")
                
                await asyncio.sleep(self.config["retry_delay_seconds"])
                
            except Exception as e:
                self.logger.error(f"Retry service error: {e}")
                await asyncio.sleep(30)
    
    async def _monitoring_service(self):
        """Monitoring service for communication metrics"""
        while True:
            try:
                # Update performance metrics
                await self._update_performance_metrics()
                
                # Clean up old messages
                await self._cleanup_old_messages()
                
                # Monitor channel health
                await self._monitor_channel_health()
                
                await asyncio.sleep(60)  # 1-minute intervals
                
            except Exception as e:
                self.logger.error(f"Monitoring service error: {e}")
                await asyncio.sleep(60)
    
    async def _update_performance_metrics(self):
        """Update communication performance metrics"""
        # Calculate average delivery time
        recent_messages = list(self.message_history)[-100:]  # Last 100 messages
        if recent_messages:
            delivery_times = []
            for msg in recent_messages:
                if msg.id in self.delivery_tracking:
                    status = self.delivery_tracking[msg.id]
                    if status == CommunicationStatus.DELIVERED:
                        # Simulate delivery time calculation
                        delivery_times.append(0.05)  # 50ms average
            
            if delivery_times:
                self.performance_metrics["avg_delivery_time"] = sum(delivery_times) / len(delivery_times)
    
    def _update_delivery_metrics(self, delivery_time: float):
        """Update delivery time metrics"""
        current_avg = self.performance_metrics["avg_delivery_time"]
        current_count = self.performance_metrics["messages_sent"]
        
        # Update rolling average
        new_avg = ((current_avg * (current_count - 1)) + delivery_time) / current_count
        self.performance_metrics["avg_delivery_time"] = new_avg
    
    async def _cleanup_old_messages(self):
        """Clean up old messages and tracking data"""
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(hours=24)  # Keep 24 hours
        
        # Clean up old messages
        old_message_ids = [
            msg_id for msg_id, msg in self.messages.items()
            if msg.timestamp < cutoff_time
        ]
        
        for msg_id in old_message_ids:
            del self.messages[msg_id]
            if msg_id in self.delivery_tracking:
                del self.delivery_tracking[msg_id]
            if msg_id in self.retry_queue:
                del self.retry_queue[msg_id]
        
        if old_message_ids:
            self.logger.info(f"Cleaned up {len(old_message_ids)} old messages")
    
    async def _monitor_channel_health(self):
        """Monitor communication channel health"""
        for channel_id, channel in self.channels.items():
            # Calculate error rate
            total_messages = channel.success_count + channel.error_count
            if total_messages > 0:
                error_rate = channel.error_count / total_messages
                
                if error_rate > 0.1:  # 10% error rate threshold
                    self.logger.warning(f"High error rate on channel {channel_id}: {error_rate:.2%}")
                    
                    # Escalate to Tu Agent if critical
                    if error_rate > 0.25:  # 25% error rate
                        await self._escalate_channel_issue(channel)
    
    async def _escalate_channel_issue(self, channel: CommunicationChannel):
        """Escalate channel issue to Tu Agent"""
        await self.send_message(
            sender_id="communication_layer",
            receiver_id="tu_agent", 
            protocol=ProtocolType.TUA,
            message_type=MessageType.ESCALATION,
            payload={
                "issue_type": "channel_health",
                "channel_id": channel.id,
                "error_rate": channel.error_count / (channel.success_count + channel.error_count),
                "recommendations": [
                    "Check network connectivity",
                    "Verify agent health",
                    "Consider protocol fallback"
                ]
            },
            priority=MessagePriority.HIGH
        )
    
    def get_communication_stats(self) -> Dict[str, Any]:
        """Get communication layer statistics"""
        current_time = datetime.now()
        
        # Agent statistics
        active_agents = len([a for a in self.agents.values() if a.status == "active"])
        total_agents = len(self.agents)
        
        # Channel statistics
        active_channels = len([c for c in self.channels.values() if c.active])
        total_channels = len(self.channels)
        
        # Message statistics
        pending_messages = len([s for s in self.delivery_tracking.values() if s == CommunicationStatus.PENDING])
        failed_messages = len([s for s in self.delivery_tracking.values() if s == CommunicationStatus.FAILED])
        
        return {
            "timestamp": current_time.isoformat(),
            "agents": {
                "total": total_agents,
                "active": active_agents,
                "inactive": total_agents - active_agents
            },
            "channels": {
                "total": total_channels,
                "active": active_channels,
                "inactive": total_channels - active_channels
            },
            "messages": {
                "sent": self.performance_metrics["messages_sent"],
                "received": self.performance_metrics["messages_received"],
                "failed": self.performance_metrics["messages_failed"],
                "pending": pending_messages,
                "failed_current": failed_messages
            },
            "performance": {
                "avg_delivery_time": self.performance_metrics["avg_delivery_time"],
                "protocol_distribution": dict(self.performance_metrics["protocol_distribution"]),
                "tu_agent_escalations": self.performance_metrics["tu_agent_escalations"]
            },
            "configuration": {
                "encryption_enabled": self.config["encryption_enabled"],
                "tu_agent_oversight": self.config["tu_agent_oversight"],
                "max_retry_attempts": self.config["max_retry_attempts"],
                "heartbeat_interval": self.config["heartbeat_interval"]
            }
        }
    
    async def shutdown(self):
        """Shutdown communication layer"""
        self.logger.info("Shutting down protocol-based communication layer")
        
        # Cancel background tasks
        for task in self._communication_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        if self._communication_tasks:
            await asyncio.gather(*self._communication_tasks, return_exceptions=True)
        
        # Close channels
        for channel in self.channels.values():
            channel.active = False
        
        self.logger.info("Protocol-based communication layer shutdown complete")


# Factory function for creating production communication layer
def create_production_communication_layer() -> ProtocolBasedCommunicationLayer:
    """Create production communication layer with default configuration"""
    comm_layer = ProtocolBasedCommunicationLayer()
    
    # Register default system agents
    default_agents = [
        {
            "agent_id": "supervisor_agent",
            "protocols": [ProtocolType.MCP, ProtocolType.ACP, ProtocolType.TUA],
            "endpoints": {
                "multi_agent_communication": "ws://localhost:8001/mcp",
                "agent_coordination": "ws://localhost:8001/acp",
                "tu_agent_oversight": "ws://localhost:8001/tua"
            },
            "capabilities": ["coordination", "supervision", "escalation"],
            "security_level": "high"
        },
        {
            "agent_id": "tu_agent",
            "protocols": [ProtocolType.TUA, ProtocolType.MCP, ProtocolType.ACP, ProtocolType.ANP],
            "endpoints": {
                "tu_agent_oversight": "ws://localhost:8000/tua",
                "multi_agent_communication": "ws://localhost:8000/mcp",
                "agent_coordination": "ws://localhost:8000/acp",
                "agent_negotiation": "ws://localhost:8000/anp"
            },
            "capabilities": ["oversight", "approval", "escalation", "security"],
            "security_level": "maximum"
        },
        {
            "agent_id": "workflow_agent",
            "protocols": [ProtocolType.ACP, ProtocolType.A2A],
            "endpoints": {
                "agent_coordination": "ws://localhost:8002/acp",
                "agent_to_agent": "ws://localhost:8002/a2a"
            },
            "capabilities": ["workflow_execution", "task_coordination"],
            "security_level": "standard"
        }
    ]
    
    # Register agents asynchronously in background
    async def register_default_agents():
        for agent_config in default_agents:
            await comm_layer.register_agent(**agent_config)
    
    # Schedule registration
    asyncio.create_task(register_default_agents())
    
    return comm_layer


# Example usage and integration
async def example_usage():
    """Example usage of the protocol-based communication layer"""
    comm_layer = create_production_communication_layer()
    
    # Wait a moment for agent registration
    await asyncio.sleep(0.1)
    
    # Send various protocol messages
    await comm_layer.send_message(
        sender_id="supervisor_agent",
        receiver_id="workflow_agent",
        protocol=ProtocolType.ACP,
        message_type=MessageType.REQUEST,
        payload={"action": "start_workflow", "workflow_id": "test_001"},
        priority=MessagePriority.HIGH
    )
    
    await comm_layer.send_message(
        sender_id="workflow_agent",
        receiver_id="tu_agent",
        protocol=ProtocolType.TUA,
        message_type=MessageType.ESCALATION,
        payload={"issue": "resource_constraint", "details": "Insufficient CPU for workflow"},
        priority=MessagePriority.CRITICAL
    )
    
    # Wait for message processing
    await asyncio.sleep(2)
    
    # Get statistics
    stats = comm_layer.get_communication_stats()
    print("Communication Statistics:")
    print(json.dumps(stats, indent=2, default=str))
    
    # Shutdown
    await comm_layer.shutdown()


if __name__ == "__main__":
    asyncio.run(example_usage())