#!/usr/bin/env python3
"""
Anti-Silo Orchestration Hub
Prevents agent fragmentation and ensures unified communication across the enterprise
Following SOLID principles and enterprise integration patterns
"""

import asyncio
import logging
import uuid
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple


# Import core components
from shared_memory_layer import SharedMemoryLayer
from specialized_agents import ISpecializedAgent


class MessageType(Enum):
    """Types of inter-agent messages"""

    TASK_REQUEST = "task_request"
    TASK_RESPONSE = "task_response"
    RESOURCE_REQUEST = "resource_request"
    RESOURCE_RESPONSE = "resource_response"
    STATUS_UPDATE = "status_update"
    COORDINATION_REQUEST = "coordination_request"
    COORDINATION_RESPONSE = "coordination_response"
    BROADCAST = "broadcast"
    ERROR_NOTIFICATION = "error_notification"
    HEALTH_CHECK = "health_check"
    CONFIGURATION_UPDATE = "configuration_update"


class Priority(Enum):
    """Message priority levels"""

    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4
    EMERGENCY = 5


class CommunicationChannel(Enum):
    """Communication channels for different message types"""

    DIRECT = "direct"  # Point-to-point communication
    BROADCAST = "broadcast"  # One-to-many broadcasting
    MULTICAST = "multicast"  # Group communication
    PUBSUB = "pubsub"  # Publish-subscribe pattern
    QUEUE = "queue"  # Queued messaging
    STREAM = "stream"  # Streaming communication


@dataclass
class InterAgentMessage:
    """Represents a message between agents"""

    id: str
    sender_id: AgentId
    receiver_id: Optional[AgentId]  # None for broadcast messages
    message_type: MessageType
    channel: CommunicationChannel
    priority: Priority
    payload: Dict[str, Any]
    correlation_id: Optional[str] = None  # For request-response correlation
    ttl_seconds: Optional[int] = None
    created_at: float = field(default_factory=time.time)
    delivered_at: Optional[float] = None
    acknowledged_at: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 3
    tags: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result["message_type"] = self.message_type.value
        result["channel"] = self.channel.value
        result["priority"] = self.priority.value
        return result

    def is_expired(self) -> bool:
        """Check if message has expired"""
        if self.ttl_seconds is None:
            return False
        return time.time() > self.created_at + self.ttl_seconds


@dataclass
class AgentRegistry:
    """Registry information for an agent"""

    agent_id: AgentId
    agent_type: AgentType
    capabilities: List[str]
    status: str
    last_heartbeat: float
    endpoint: Optional[str] = None
    load_factor: float = 0.0  # 0.0 = idle, 1.0 = fully loaded
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_healthy(self, heartbeat_timeout: int = 300) -> bool:
        """Check if agent is healthy based on heartbeat"""
        return time.time() - self.last_heartbeat < heartbeat_timeout


class ResourceType(Enum):
    """Types of shared resources"""

    COMPUTE = "compute"
    MEMORY = "memory"
    STORAGE = "storage"
    NETWORK = "network"
    DATABASE = "database"
    API_QUOTA = "api_quota"
    LICENSE = "license"


@dataclass
class SharedResource:
    """Represents a shared resource"""

    resource_id: str
    resource_type: ResourceType
    total_capacity: float
    available_capacity: float
    allocated_to: Dict[AgentId, float] = field(default_factory=dict)
    allocation_policy: str = "fair_share"
    priority_weights: Dict[str, float] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def utilization_percentage(self) -> float:
        """Calculate resource utilization percentage"""
        if self.total_capacity == 0:
            return 100.0
        return (
            (self.total_capacity - self.available_capacity) / self.total_capacity
        ) * 100


# ===== COMMUNICATION INTERFACES =====


class IMessageBroker(ABC):
    """Interface for message broker implementations"""

    @abstractmethod
    async def send_message(self, message: InterAgentMessage) -> bool:
        """Send a message through the broker"""
        pass

    @abstractmethod
    async def receive_messages(
        self, agent_id: AgentId, filter_criteria: Optional[Dict[str, Any]] = None
    ) -> List[InterAgentMessage]:
        """Receive messages for an agent"""
        pass

    @abstractmethod
    async def subscribe_to_channel(
        self,
        agent_id: AgentId,
        channel: str,
        message_handler: Callable[[InterAgentMessage], None],
    ):
        """Subscribe to a communication channel"""
        pass

    @abstractmethod
    async def broadcast_message(self, message: InterAgentMessage) -> int:
        """Broadcast message to all eligible agents"""
        pass

    @abstractmethod
    async def get_message_statistics(self) -> Dict[str, Any]:
        """Get message broker statistics"""
        pass


class InMemoryMessageBroker(IMessageBroker):
    """In-memory message broker implementation"""

    def __init__(self):
        self.message_queues: Dict[AgentId, deque] = defaultdict(deque)
        self.subscribers: Dict[str, List[Tuple[AgentId, Callable]]] = defaultdict(list)
        self.message_history: deque = deque(maxlen=10000)  # Keep last 10k messages
        self.statistics = {
            "messages_sent": 0,
            "messages_delivered": 0,
            "messages_failed": 0,
            "broadcasts_sent": 0,
            "active_subscriptions": 0,
        }
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._lock = asyncio.Lock()

    async def send_message(self, message: InterAgentMessage) -> bool:
        """Send message to specific agent or broadcast"""
        async with self._lock:
            try:
                if message.is_expired():
                    self.statistics["messages_failed"] += 1
                    return False

                if message.channel == CommunicationChannel.BROADCAST:
                    return await self._handle_broadcast(message)
                elif message.receiver_id:
                    return await self._handle_direct_message(message)
                else:
                    self.logger.warning(
                        f"Message {message.id} has no receiver and is not broadcast"
                    )
                    self.statistics["messages_failed"] += 1
                    return False

            except Exception as e:
                self.logger.error(f"Failed to send message {message.id}: {e}")
                self.statistics["messages_failed"] += 1
                return False

    async def receive_messages(
        self, agent_id: AgentId, filter_criteria: Optional[Dict[str, Any]] = None
    ) -> List[InterAgentMessage]:
        """Receive messages for an agent"""
        async with self._lock:
            messages = []
            queue = self.message_queues[agent_id]

            # Extract messages from queue
            remaining_messages = deque()

            while queue:
                message = queue.popleft()

                # Check if message matches filter criteria
                if self._message_matches_filter(message, filter_criteria):
                    if not message.is_expired():
                        message.delivered_at = time.time()
                        messages.append(message)
                        self.statistics["messages_delivered"] += 1
                    else:
                        self.statistics["messages_failed"] += 1
                else:
                    # Message doesn't match filter, put it back
                    remaining_messages.append(message)

            # Restore undelivered messages to queue
            self.message_queues[agent_id] = remaining_messages

            return messages

    async def subscribe_to_channel(
        self,
        agent_id: AgentId,
        channel: str,
        message_handler: Callable[[InterAgentMessage], None],
    ):
        """Subscribe agent to a communication channel"""
        async with self._lock:
            self.subscribers[channel].append((agent_id, message_handler))
            self.statistics["active_subscriptions"] += 1
            self.logger.info(f"Agent {agent_id} subscribed to channel {channel}")

    async def broadcast_message(self, message: InterAgentMessage) -> int:
        """Broadcast message to all registered agents"""
        async with self._lock:
            broadcasted_count = 0

            for agent_id in self.message_queues.keys():
                if agent_id != message.sender_id:  # Don't send to sender
                    broadcast_message = InterAgentMessage(
                        id=f"{message.id}_broadcast_{agent_id}",
                        sender_id=message.sender_id,
                        receiver_id=agent_id,
                        message_type=message.message_type,
                        channel=CommunicationChannel.BROADCAST,
                        priority=message.priority,
                        payload=message.payload,
                        correlation_id=message.correlation_id,
                        ttl_seconds=message.ttl_seconds,
                        tags=message.tags,
                    )

                    self.message_queues[agent_id].append(broadcast_message)
                    broadcasted_count += 1

            self.statistics["broadcasts_sent"] += 1
            self.message_history.append(message)

            return broadcasted_count

    async def get_message_statistics(self) -> Dict[str, Any]:
        """Get message broker statistics"""
        async with self._lock:
            return {
                **self.statistics,
                "queue_sizes": {
                    agent_id: len(queue)
                    for agent_id, queue in self.message_queues.items()
                },
                "total_subscribers": sum(
                    len(subs) for subs in self.subscribers.values()
                ),
                "channels": list(self.subscribers.keys()),
                "history_size": len(self.message_history),
            }

    async def _handle_direct_message(self, message: InterAgentMessage) -> bool:
        """Handle direct message delivery"""
        if message.receiver_id not in self.message_queues:
            self.message_queues[message.receiver_id] = deque()

        self.message_queues[message.receiver_id].append(message)
        self.message_history.append(message)
        self.statistics["messages_sent"] += 1

        # Notify channel subscribers
        await self._notify_channel_subscribers(message)

        return True

    async def _handle_broadcast(self, message: InterAgentMessage) -> bool:
        """Handle broadcast message"""
        count = await self.broadcast_message(message)
        return count > 0

    async def _notify_channel_subscribers(self, message: InterAgentMessage):
        """Notify channel subscribers about message"""
        channel_key = f"{message.channel.value}_{message.message_type.value}"

        if channel_key in self.subscribers:
            for agent_id, handler in self.subscribers[channel_key]:
                try:
                    await asyncio.create_task(asyncio.coroutine(handler)(message))
                except Exception as e:
                    self.logger.error(f"Subscriber {agent_id} handler failed: {e}")

    def _message_matches_filter(
        self, message: InterAgentMessage, filter_criteria: Optional[Dict[str, Any]]
    ) -> bool:
        """Check if message matches filter criteria"""
        if filter_criteria is None:
            return True

        for key, value in filter_criteria.items():
            if key == "message_type" and message.message_type.value != value:
                return False
            elif key == "sender_id" and message.sender_id != value:
                return False
            elif key == "priority" and message.priority.value < value:
                return False
            elif key == "min_timestamp" and message.created_at < value:
                return False
            elif key == "tags" and not all(
                message.tags.get(k) == v for k, v in value.items()
            ):
                return False

        return True


# ===== RESOURCE MANAGEMENT =====


class IResourceManager(ABC):
    """Interface for shared resource management"""

    @abstractmethod
    async def register_resource(self, resource: SharedResource) -> bool:
        """Register a new shared resource"""
        pass

    @abstractmethod
    async def allocate_resource(
        self,
        resource_id: str,
        agent_id: AgentId,
        amount: float,
        duration: Optional[int] = None,
    ) -> bool:
        """Allocate resource to an agent"""
        pass

    @abstractmethod
    async def release_resource(
        self, resource_id: str, agent_id: AgentId, amount: Optional[float] = None
    ) -> bool:
        """Release resource from an agent"""
        pass

    @abstractmethod
    async def get_resource_status(self, resource_id: str) -> Optional[SharedResource]:
        """Get current status of a resource"""
        pass

    @abstractmethod
    async def optimize_resource_allocation(self) -> Dict[str, Any]:
        """Optimize resource allocation across agents"""
        pass


class FairShareResourceManager(IResourceManager):
    """Fair share resource manager implementation"""

    def __init__(self):
        self.resources: Dict[str, SharedResource] = {}
        self.allocation_history: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._lock = asyncio.Lock()

    async def register_resource(self, resource: SharedResource) -> bool:
        """Register a new shared resource"""
        async with self._lock:
            try:
                self.resources[resource.resource_id] = resource
                self.logger.info(
                    f"Registered resource {resource.resource_id} of type {resource.resource_type.value}"
                )
                return True
            except Exception as e:
                self.logger.error(
                    f"Failed to register resource {resource.resource_id}: {e}"
                )
                return False

    async def allocate_resource(
        self,
        resource_id: str,
        agent_id: AgentId,
        amount: float,
        duration: Optional[int] = None,
    ) -> bool:
        """Allocate resource using fair share algorithm"""
        async with self._lock:
            resource = self.resources.get(resource_id)
            if not resource:
                self.logger.warning(f"Resource {resource_id} not found")
                return False

            if resource.available_capacity < amount:
                # Try to optimize allocation first
                await self._try_resource_optimization(resource_id)
                resource = self.resources[resource_id]  # Get updated resource

                if resource.available_capacity < amount:
                    self.logger.warning(
                        f"Insufficient capacity for resource {resource_id}: requested {amount}, available {resource.available_capacity}"
                    )
                    return False

            # Perform allocation
            resource.available_capacity -= amount
            resource.allocated_to[agent_id] = (
                resource.allocated_to.get(agent_id, 0) + amount
            )
            resource.updated_at = time.time()

            # Record allocation
            allocation_record = {
                "resource_id": resource_id,
                "agent_id": agent_id,
                "amount": amount,
                "duration": duration,
                "timestamp": time.time(),
                "action": "allocate",
            }
            self.allocation_history.append(allocation_record)

            # Set up auto-release if duration specified
            if duration:
                asyncio.create_task(
                    self._auto_release_resource(resource_id, agent_id, amount, duration)
                )

            self.logger.info(
                f"Allocated {amount} of resource {resource_id} to agent {agent_id}"
            )
            return True

    async def release_resource(
        self, resource_id: str, agent_id: AgentId, amount: Optional[float] = None
    ) -> bool:
        """Release resource from an agent"""
        async with self._lock:
            resource = self.resources.get(resource_id)
            if not resource:
                return False

            current_allocation = resource.allocated_to.get(agent_id, 0)
            if amount is None:
                amount = current_allocation
            else:
                amount = min(amount, current_allocation)

            if amount <= 0:
                return False

            # Perform release
            resource.available_capacity += amount
            resource.allocated_to[agent_id] -= amount

            if resource.allocated_to[agent_id] <= 0:
                del resource.allocated_to[agent_id]

            resource.updated_at = time.time()

            # Record release
            allocation_record = {
                "resource_id": resource_id,
                "agent_id": agent_id,
                "amount": amount,
                "timestamp": time.time(),
                "action": "release",
            }
            self.allocation_history.append(allocation_record)

            self.logger.info(
                f"Released {amount} of resource {resource_id} from agent {agent_id}"
            )
            return True

    async def get_resource_status(self, resource_id: str) -> Optional[SharedResource]:
        """Get current status of a resource"""
        return self.resources.get(resource_id)

    async def optimize_resource_allocation(self) -> Dict[str, Any]:
        """Optimize resource allocation using fair share principles"""
        async with self._lock:
            optimization_results = {
                "optimized_resources": [],
                "reallocations_made": 0,
                "improvement_percentage": 0.0,
                "timestamp": time.time(),
            }

            for resource_id, resource in self.resources.items():
                # Calculate fair share allocation
                total_agents = len(resource.allocated_to)
                if total_agents == 0:
                    continue

                fair_share = resource.total_capacity / total_agents

                # Find over-allocated and under-allocated agents
                over_allocated = {}
                under_allocated = {}

                for agent_id, allocation in resource.allocated_to.items():
                    if allocation > fair_share:
                        over_allocated[agent_id] = allocation - fair_share
                    elif allocation < fair_share:
                        under_allocated[agent_id] = fair_share - allocation

                # Perform reallocations
                reallocations = await self._perform_reallocations(
                    resource_id, over_allocated, under_allocated
                )

                if reallocations > 0:
                    optimization_results["optimized_resources"].append(resource_id)
                    optimization_results["reallocations_made"] += reallocations

            return optimization_results

    async def _try_resource_optimization(self, resource_id: str):
        """Try to free up resources through optimization"""
        resource = self.resources.get(resource_id)
        if not resource:
            return

        # Simple optimization: reduce allocations from over-allocated agents
        total_agents = len(resource.allocated_to)
        if total_agents > 0:
            average_allocation = sum(resource.allocated_to.values()) / total_agents

            for agent_id, allocation in list(resource.allocated_to.items()):
                if allocation > average_allocation * 1.5:  # 50% above average
                    reduction = min(
                        (allocation - average_allocation) * 0.1, allocation * 0.05
                    )  # Reduce by 10% of excess or 5% of total
                    resource.available_capacity += reduction
                    resource.allocated_to[agent_id] -= reduction

                    if resource.allocated_to[agent_id] <= 0:
                        del resource.allocated_to[agent_id]

    async def _perform_reallocations(
        self,
        resource_id: str,
        over_allocated: Dict[AgentId, float],
        under_allocated: Dict[AgentId, float],
    ) -> int:
        """Perform resource reallocations between agents"""
        reallocations = 0

        # Sort by amount for efficient matching
        over_agents = sorted(over_allocated.items(), key=lambda x: x[1], reverse=True)
        under_agents = sorted(under_allocated.items(), key=lambda x: x[1], reverse=True)

        for over_agent, over_amount in over_agents:
            for under_agent, under_amount in under_agents:
                if over_amount <= 0 or under_amount <= 0:
                    continue

                # Calculate transfer amount
                transfer_amount = min(over_amount, under_amount)

                # Perform transfer
                resource = self.resources[resource_id]
                resource.allocated_to[over_agent] -= transfer_amount
                resource.allocated_to[under_agent] += transfer_amount

                # Update amounts
                over_amount -= transfer_amount
                under_amount -= transfer_amount

                reallocations += 1

                # Record reallocation
                self.allocation_history.append(
                    {
                        "resource_id": resource_id,
                        "from_agent": over_agent,
                        "to_agent": under_agent,
                        "amount": transfer_amount,
                        "timestamp": time.time(),
                        "action": "reallocate",
                    }
                )

        return reallocations

    async def _auto_release_resource(
        self, resource_id: str, agent_id: AgentId, amount: float, duration: int
    ):
        """Automatically release resource after duration"""
        await asyncio.sleep(duration)
        await self.release_resource(resource_id, agent_id, amount)


# ===== COORDINATION SERVICES =====


class ICoordinationService(ABC):
    """Interface for agent coordination services"""

    @abstractmethod
    async def coordinate_task_execution(
        self, workflow_id: str, agents: List[AgentId]
    ) -> Dict[str, Any]:
        """Coordinate task execution across multiple agents"""
        pass

    @abstractmethod
    async def resolve_conflicts(
        self, conflicts: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Resolve conflicts between agents"""
        pass

    @abstractmethod
    async def synchronize_state(
        self, agents: List[AgentId], state_keys: List[str]
    ) -> bool:
        """Synchronize state across agents"""
        pass

    @abstractmethod
    async def negotiate_resources(
        self, requests: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Negotiate resource allocation between agents"""
        pass


class ConsensusCoordinationService(ICoordinationService):
    """Consensus-based coordination service"""

    def __init__(
        self, message_broker: IMessageBroker, resource_manager: IResourceManager
    ):
        self.message_broker = message_broker
        self.resource_manager = resource_manager
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.active_coordinations: Dict[str, Dict[str, Any]] = {}

    async def coordinate_task_execution(
        self, workflow_id: str, agents: List[AgentId]
    ) -> Dict[str, Any]:
        """Coordinate task execution using consensus protocol"""
        coordination_id = f"coord_{workflow_id}_{uuid.uuid4().hex[:8]}"

        coordination_request = {
            "coordination_id": coordination_id,
            "workflow_id": workflow_id,
            "participants": agents,
            "status": "initiating",
            "start_time": time.time(),
            "votes": {},
            "consensus_reached": False,
        }

        self.active_coordinations[coordination_id] = coordination_request

        try:
            # Phase 1: Request participation
            participation_responses = await self._request_participation(
                coordination_id, agents
            )

            # Phase 2: Gather execution plans
            execution_plans = await self._gather_execution_plans(
                coordination_id, agents
            )

            # Phase 3: Reach consensus on execution order
            consensus = await self._reach_execution_consensus(
                coordination_id, execution_plans
            )

            # Phase 4: Coordinate execution
            if consensus["reached"]:
                execution_result = await self._execute_coordinated_plan(
                    coordination_id, consensus["plan"]
                )

                coordination_request.update(
                    {
                        "status": "completed",
                        "consensus_reached": True,
                        "execution_result": execution_result,
                        "end_time": time.time(),
                    }
                )
            else:
                coordination_request.update(
                    {
                        "status": "failed",
                        "reason": "consensus_not_reached",
                        "end_time": time.time(),
                    }
                )

            return coordination_request

        except Exception as e:
            self.logger.error(f"Coordination {coordination_id} failed: {e}")
            coordination_request.update(
                {"status": "error", "error": str(e), "end_time": time.time()}
            )
            return coordination_request
        finally:
            # Cleanup
            if coordination_id in self.active_coordinations:
                del self.active_coordinations[coordination_id]

    async def resolve_conflicts(
        self, conflicts: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Resolve conflicts using priority-based resolution"""
        resolutions = []

        for conflict in conflicts:
            resolution = await self._resolve_single_conflict(conflict)
            resolutions.append(resolution)

        return resolutions

    async def synchronize_state(
        self, agents: List[AgentId], state_keys: List[str]
    ) -> bool:
        """Synchronize state across agents using distributed consensus"""
        sync_id = f"sync_{uuid.uuid4().hex[:8]}"

        try:
            # Gather current state from all agents
            states = await self._gather_agent_states(agents, state_keys)

            # Determine canonical state
            canonical_state = await self._determine_canonical_state(states)

            # Broadcast canonical state to all agents
            sync_success = await self._broadcast_canonical_state(
                agents, canonical_state
            )

            self.logger.info(
                f"State synchronization {sync_id} {'succeeded' if sync_success else 'failed'}"
            )
            return sync_success

        except Exception as e:
            self.logger.error(f"State synchronization {sync_id} failed: {e}")
            return False

    async def negotiate_resources(
        self, requests: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Negotiate resource allocation using auction-based mechanism"""
        negotiation_id = f"negotiate_{uuid.uuid4().hex[:8]}"

        negotiation_result = {
            "negotiation_id": negotiation_id,
            "total_requests": len(requests),
            "allocations_made": 0,
            "conflicts_resolved": 0,
            "start_time": time.time(),
        }

        try:
            # Group requests by resource type
            resource_groups = self._group_requests_by_resource(requests)

            # Negotiate each resource group
            for resource_id, group_requests in resource_groups.items():
                allocation_result = await self._negotiate_resource_group(
                    resource_id, group_requests
                )

                negotiation_result["allocations_made"] += allocation_result.get(
                    "allocations_made", 0
                )
                negotiation_result["conflicts_resolved"] += allocation_result.get(
                    "conflicts_resolved", 0
                )

            negotiation_result["status"] = "completed"
            negotiation_result["end_time"] = time.time()

        except Exception as e:
            self.logger.error(f"Resource negotiation {negotiation_id} failed: {e}")
            negotiation_result["status"] = "error"
            negotiation_result["error"] = str(e)
            negotiation_result["end_time"] = time.time()

        return negotiation_result

    async def _request_participation(
        self, coordination_id: str, agents: List[AgentId]
    ) -> Dict[AgentId, bool]:
        """Request participation from agents"""
        responses = {}

        for agent_id in agents:
            message = InterAgentMessage(
                id=f"participation_request_{coordination_id}_{agent_id}",
                sender_id="coordination_service",
                receiver_id=agent_id,
                message_type=MessageType.COORDINATION_REQUEST,
                channel=CommunicationChannel.DIRECT,
                priority=Priority.HIGH,
                payload={
                    "coordination_id": coordination_id,
                    "request_type": "participation",
                    "timeout_seconds": 30,
                },
                ttl_seconds=60,
            )

            success = await self.message_broker.send_message(message)
            responses[agent_id] = success

        return responses

    async def _gather_execution_plans(
        self, coordination_id: str, agents: List[AgentId]
    ) -> Dict[AgentId, Dict[str, Any]]:
        """Gather execution plans from participating agents"""
        plans = {}

        for agent_id in agents:
            message = InterAgentMessage(
                id=f"plan_request_{coordination_id}_{agent_id}",
                sender_id="coordination_service",
                receiver_id=agent_id,
                message_type=MessageType.COORDINATION_REQUEST,
                channel=CommunicationChannel.DIRECT,
                priority=Priority.HIGH,
                payload={
                    "coordination_id": coordination_id,
                    "request_type": "execution_plan",
                },
                ttl_seconds=120,
            )

            await self.message_broker.send_message(message)

            # In a real implementation, wait for response
            # For now, simulate a plan
            plans[agent_id] = {
                "estimated_duration": 60,
                "resource_requirements": {"cpu": 0.5, "memory": 1024},
                "dependencies": [],
                "priority": Priority.NORMAL.value,
            }

        return plans

    async def _reach_execution_consensus(
        self, coordination_id: str, plans: Dict[AgentId, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Reach consensus on execution plan"""

        # Simple consensus algorithm: order by priority and dependencies
        agents_by_priority = sorted(
            plans.keys(),
            key=lambda a: (
                plans[a].get("priority", 2),
                plans[a].get("estimated_duration", 0),
            ),
        )

        consensus_plan = {
            "execution_order": agents_by_priority,
            "total_estimated_duration": sum(
                p.get("estimated_duration", 0) for p in plans.values()
            ),
            "resource_requirements": self._aggregate_resource_requirements(plans),
            "coordination_id": coordination_id,
        }

        return {
            "reached": True,
            "plan": consensus_plan,
            "consensus_method": "priority_based",
        }

    async def _execute_coordinated_plan(
        self, coordination_id: str, plan: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute the coordinated plan"""
        execution_result = {
            "coordination_id": coordination_id,
            "agents_executed": 0,
            "total_agents": len(plan.get("execution_order", [])),
            "start_time": time.time(),
            "agent_results": {},
        }

        for agent_id in plan.get("execution_order", []):
            try:
                # Send execution command to agent
                message = InterAgentMessage(
                    id=f"execute_{coordination_id}_{agent_id}",
                    sender_id="coordination_service",
                    receiver_id=agent_id,
                    message_type=MessageType.TASK_REQUEST,
                    channel=CommunicationChannel.DIRECT,
                    priority=Priority.HIGH,
                    payload={
                        "coordination_id": coordination_id,
                        "action": "execute_coordinated_task",
                    },
                )

                success = await self.message_broker.send_message(message)

                execution_result["agent_results"][agent_id] = {
                    "success": success,
                    "timestamp": time.time(),
                }

                if success:
                    execution_result["agents_executed"] += 1

            except Exception as e:
                self.logger.error(
                    f"Failed to execute coordinated task for agent {agent_id}: {e}"
                )
                execution_result["agent_results"][agent_id] = {
                    "success": False,
                    "error": str(e),
                    "timestamp": time.time(),
                }

        execution_result["end_time"] = time.time()
        execution_result["success_rate"] = (
            execution_result["agents_executed"] / execution_result["total_agents"]
            if execution_result["total_agents"] > 0
            else 0
        )

        return execution_result

    async def _resolve_single_conflict(
        self, conflict: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Resolve a single conflict"""
        conflict_type = conflict.get("type", "unknown")

        resolution = {
            "conflict_id": conflict.get("id", "unknown"),
            "type": conflict_type,
            "resolution_method": "priority_based",
            "timestamp": time.time(),
        }

        if conflict_type == "resource_contention":
            # Resolve based on agent priority
            agents = conflict.get("agents", [])
            resource = conflict.get("resource", {})

            # Simple resolution: allocate to highest priority agent
            if agents:
                highest_priority_agent = max(agents, key=lambda a: a.get("priority", 0))
                resolution.update(
                    {
                        "winner": highest_priority_agent["agent_id"],
                        "action": "allocate_resource",
                        "resource": resource,
                    }
                )

        elif conflict_type == "task_dependency":
            # Resolve dependency conflicts by ordering
            tasks = conflict.get("tasks", [])
            ordered_tasks = sorted(
                tasks, key=lambda t: t.get("priority", 0), reverse=True
            )

            resolution.update(
                {
                    "action": "reorder_tasks",
                    "task_order": [t["id"] for t in ordered_tasks],
                }
            )

        return resolution

    async def _gather_agent_states(
        self, agents: List[AgentId], state_keys: List[str]
    ) -> Dict[AgentId, Dict[str, Any]]:
        """Gather current state from all agents"""
        states = {}

        for agent_id in agents:
            message = InterAgentMessage(
                id=f"state_request_{agent_id}_{uuid.uuid4().hex[:8]}",
                sender_id="coordination_service",
                receiver_id=agent_id,
                message_type=MessageType.STATUS_UPDATE,
                channel=CommunicationChannel.DIRECT,
                priority=Priority.NORMAL,
                payload={"request_type": "get_state", "state_keys": state_keys},
            )

            await self.message_broker.send_message(message)

            # In real implementation, wait for response
            # Simulate state for now
            states[agent_id] = {key: f"value_{key}_{agent_id}" for key in state_keys}

        return states

    async def _determine_canonical_state(
        self, states: Dict[AgentId, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Determine canonical state using majority consensus"""
        canonical_state = {}

        # Get all state keys
        all_keys = set()
        for state in states.values():
            all_keys.update(state.keys())

        # For each key, determine canonical value
        for key in all_keys:
            values = [state.get(key) for state in states.values() if key in state]

            # Simple majority vote
            if values:
                canonical_state[key] = max(set(values), key=values.count)

        return canonical_state

    async def _broadcast_canonical_state(
        self, agents: List[AgentId], canonical_state: Dict[str, Any]
    ) -> bool:
        """Broadcast canonical state to all agents"""
        success_count = 0

        for agent_id in agents:
            message = InterAgentMessage(
                id=f"state_sync_{agent_id}_{uuid.uuid4().hex[:8]}",
                sender_id="coordination_service",
                receiver_id=agent_id,
                message_type=MessageType.CONFIGURATION_UPDATE,
                channel=CommunicationChannel.DIRECT,
                priority=Priority.HIGH,
                payload={"action": "sync_state", "canonical_state": canonical_state},
            )

            if await self.message_broker.send_message(message):
                success_count += 1

        return success_count == len(agents)

    def _group_requests_by_resource(
        self, requests: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Group resource requests by resource ID"""
        groups = defaultdict(list)

        for request in requests:
            resource_id = request.get("resource_id", "unknown")
            groups[resource_id].append(request)

        return dict(groups)

    async def _negotiate_resource_group(
        self, resource_id: str, requests: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Negotiate allocation for a group of requests for the same resource"""
        result = {
            "resource_id": resource_id,
            "total_requests": len(requests),
            "allocations_made": 0,
            "conflicts_resolved": 0,
        }

        # Get resource status
        resource = await self.resource_manager.get_resource_status(resource_id)
        if not resource:
            return result

        # Sort requests by priority
        sorted_requests = sorted(
            requests, key=lambda r: r.get("priority", 2), reverse=True
        )

        # Allocate resources in priority order
        for request in sorted_requests:
            agent_id = request.get("agent_id")
            amount = request.get("amount", 0)

            if await self.resource_manager.allocate_resource(
                resource_id, agent_id, amount
            ):
                result["allocations_made"] += 1
            else:
                result["conflicts_resolved"] += 1

        return result

    def _aggregate_resource_requirements(
        self, plans: Dict[AgentId, Dict[str, Any]]
    ) -> Dict[str, float]:
        """Aggregate resource requirements from all plans"""
        aggregated = defaultdict(float)

        for plan in plans.values():
            requirements = plan.get("resource_requirements", {})
            for resource, amount in requirements.items():
                aggregated[resource] += amount

        return dict(aggregated)


# ===== ANTI-SILO ORCHESTRATION HUB =====


class AntiSiloOrchestrationHub:
    """
    Central orchestration hub that prevents agent fragmentation
    and ensures unified communication across the enterprise
    """

    def __init__(self, memory_layer: SharedMemoryLayer):
        self.memory_layer = memory_layer
        self.agent_registry: Dict[AgentId, AgentRegistry] = {}
        self.message_broker = InMemoryMessageBroker()
        self.resource_manager = FairShareResourceManager()
        self.coordination_service = ConsensusCoordinationService(
            self.message_broker, self.resource_manager
        )
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

        # Hub statistics
        self.statistics = {
            "agents_registered": 0,
            "messages_processed": 0,
            "resources_managed": 0,
            "coordinations_completed": 0,
            "conflicts_resolved": 0,
            "uptime_start": time.time(),
        }

        # Background tasks
        self._health_check_task: Optional[asyncio.Task] = None
        self._metrics_collection_task: Optional[asyncio.Task] = None
        self._resource_optimization_task: Optional[asyncio.Task] = None

        self._initialized = False

    async def initialize(self):
        """Initialize the orchestration hub"""
        if self._initialized:
            return

        try:
            # Initialize default resources
            await self._initialize_default_resources()

            # Start background tasks
            self._health_check_task = asyncio.create_task(self._periodic_health_check())
            self._metrics_collection_task = asyncio.create_task(
                self._periodic_metrics_collection()
            )
            self._resource_optimization_task = asyncio.create_task(
                self._periodic_resource_optimization()
            )

            self._initialized = True
            self.logger.info("Anti-Silo Orchestration Hub initialized")

        except Exception as e:
            self.logger.error(f"Hub initialization failed: {e}")
            raise

    async def shutdown(self):
        """Gracefully shutdown the orchestration hub"""
        if not self._initialized:
            return

        self.logger.info("Shutting down Anti-Silo Orchestration Hub")

        # Cancel background tasks
        for task in [
            self._health_check_task,
            self._metrics_collection_task,
            self._resource_optimization_task,
        ]:
            if task:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        # Store final statistics
        await self._store_statistics()

        self._initialized = False
        self.logger.info("Hub shutdown complete")

    async def register_agent(
        self,
        agent: ISpecializedAgent,
        capabilities: Optional[List[str]] = None,
        endpoint: Optional[str] = None,
    ) -> bool:
        """Register an agent with the orchestration hub"""
        try:
            if capabilities is None:
                capabilities = (
                    agent.capabilities if hasattr(agent, "capabilities") else []
                )

            registry_entry = AgentRegistry(
                agent_id=agent.agent_id,
                agent_type=agent.agent_type,
                capabilities=capabilities,
                status="active",
                last_heartbeat=time.time(),
                endpoint=endpoint,
                load_factor=0.0,
            )

            self.agent_registry[agent.agent_id] = registry_entry
            self.statistics["agents_registered"] += 1

            # Subscribe agent to relevant message channels
            await self._setup_agent_subscriptions(agent.agent_id, agent.agent_type)

            self.logger.info(
                f"Registered agent {agent.agent_id} of type {agent.agent_type.value}"
            )
            return True

        except Exception as e:
            self.logger.error(f"Failed to register agent {agent.agent_id}: {e}")
            return False

    async def unregister_agent(self, agent_id: AgentId) -> bool:
        """Unregister an agent from the orchestration hub"""
        try:
            if agent_id in self.agent_registry:
                # Release all resources allocated to this agent
                await self._release_agent_resources(agent_id)

                # Remove from registry
                del self.agent_registry[agent_id]

                self.logger.info(f"Unregistered agent {agent_id}")
                return True
            return False

        except Exception as e:
            self.logger.error(f"Failed to unregister agent {agent_id}: {e}")
            return False

    async def send_message(self, message: InterAgentMessage) -> bool:
        """Send message through the unified communication system"""
        try:
            # Validate sender is registered
            if (
                message.sender_id not in self.agent_registry
                and message.sender_id != "coordination_service"
            ):
                self.logger.warning(
                    f"Message from unregistered sender {message.sender_id}"
                )
                return False

            # Route message through broker
            success = await self.message_broker.send_message(message)

            if success:
                self.statistics["messages_processed"] += 1

            return success

        except Exception as e:
            self.logger.error(f"Failed to send message {message.id}: {e}")
            return False

    async def receive_messages(
        self, agent_id: AgentId, filter_criteria: Optional[Dict[str, Any]] = None
    ) -> List[InterAgentMessage]:
        """Receive messages for an agent"""
        try:
            # Validate agent is registered
            if agent_id not in self.agent_registry:
                self.logger.warning(
                    f"Message request from unregistered agent {agent_id}"
                )
                return []

            # Update last heartbeat
            self.agent_registry[agent_id].last_heartbeat = time.time()

            return await self.message_broker.receive_messages(agent_id, filter_criteria)

        except Exception as e:
            self.logger.error(f"Failed to receive messages for agent {agent_id}: {e}")
            return []

    async def allocate_resource(
        self,
        agent_id: AgentId,
        resource_type: ResourceType,
        amount: float,
        duration: Optional[int] = None,
    ) -> bool:
        """Allocate shared resource to an agent"""
        try:
            # Find appropriate resource
            resource_id = self._find_resource_by_type(resource_type)
            if not resource_id:
                self.logger.warning(
                    f"No resource of type {resource_type.value} available"
                )
                return False

            success = await self.resource_manager.allocate_resource(
                resource_id, agent_id, amount, duration
            )

            if success:
                # Update agent load factor
                await self._update_agent_load_factor(agent_id)

            return success

        except Exception as e:
            self.logger.error(f"Failed to allocate resource for agent {agent_id}: {e}")
            return False

    async def release_resource(
        self,
        agent_id: AgentId,
        resource_type: ResourceType,
        amount: Optional[float] = None,
    ) -> bool:
        """Release shared resource from an agent"""
        try:
            resource_id = self._find_resource_by_type(resource_type)
            if not resource_id:
                return False

            success = await self.resource_manager.release_resource(
                resource_id, agent_id, amount
            )

            if success:
                await self._update_agent_load_factor(agent_id)

            return success

        except Exception as e:
            self.logger.error(f"Failed to release resource for agent {agent_id}: {e}")
            return False

    async def coordinate_workflow(
        self, workflow_id: str, participating_agents: List[AgentId]
    ) -> Dict[str, Any]:
        """Coordinate workflow execution across multiple agents"""
        try:
            # Validate all agents are registered
            unregistered_agents = [
                aid for aid in participating_agents if aid not in self.agent_registry
            ]

            if unregistered_agents:
                return {
                    "status": "failed",
                    "reason": "unregistered_agents",
                    "unregistered_agents": unregistered_agents,
                }

            # Coordinate execution
            result = await self.coordination_service.coordinate_task_execution(
                workflow_id, participating_agents
            )

            if result.get("status") == "completed":
                self.statistics["coordinations_completed"] += 1

            return result

        except Exception as e:
            self.logger.error(f"Failed to coordinate workflow {workflow_id}: {e}")
            return {"status": "error", "error": str(e)}

    async def resolve_conflicts(
        self, conflicts: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Resolve conflicts between agents"""
        try:
            resolutions = await self.coordination_service.resolve_conflicts(conflicts)
            self.statistics["conflicts_resolved"] += len(resolutions)
            return resolutions

        except Exception as e:
            self.logger.error(f"Failed to resolve conflicts: {e}")
            return []

    async def get_hub_status(self) -> Dict[str, Any]:
        """Get comprehensive hub status"""
        try:
            # Agent statistics
            healthy_agents = sum(
                1 for agent in self.agent_registry.values() if agent.is_healthy()
            )
            agent_types = defaultdict(int)
            for agent in self.agent_registry.values():
                agent_types[agent.agent_type.value] += 1

            # Message broker statistics
            broker_stats = await self.message_broker.get_message_statistics()

            # Resource utilization
            resource_utilization = {}
            for resource_id, resource in self.resource_manager.resources.items():
                resource_utilization[resource_id] = {
                    "utilization_percentage": resource.utilization_percentage(),
                    "allocated_agents": len(resource.allocated_to),
                }

            return {
                "hub_status": "operational" if self._initialized else "not_initialized",
                "uptime_seconds": time.time() - self.statistics["uptime_start"],
                "statistics": self.statistics,
                "agents": {
                    "total_registered": len(self.agent_registry),
                    "healthy_agents": healthy_agents,
                    "agent_types": dict(agent_types),
                },
                "communication": broker_stats,
                "resources": {
                    "total_resources": len(self.resource_manager.resources),
                    "utilization": resource_utilization,
                },
                "timestamp": time.time(),
            }

        except Exception as e:
            self.logger.error(f"Failed to get hub status: {e}")
            return {"status": "error", "error": str(e)}

    async def optimize_system(self) -> Dict[str, Any]:
        """Perform system-wide optimization"""
        try:
            optimization_result = {
                "timestamp": time.time(),
                "optimizations_performed": [],
                "improvements": {},
            }

            # Optimize resource allocation
            resource_optimization = (
                await self.resource_manager.optimize_resource_allocation()
            )
            optimization_result["optimizations_performed"].append("resource_allocation")
            optimization_result["improvements"]["resource_reallocations"] = (
                resource_optimization.get("reallocations_made", 0)
            )

            # Optimize message routing (if applicable)
            # This could include optimizing message delivery paths, compression, etc.

            # Update load factors for all agents
            for agent_id in self.agent_registry.keys():
                await self._update_agent_load_factor(agent_id)

            optimization_result["optimizations_performed"].append("load_balancing")

            self.logger.info(
                f"System optimization completed: {len(optimization_result['optimizations_performed'])} optimizations"
            )
            return optimization_result

        except Exception as e:
            self.logger.error(f"System optimization failed: {e}")
            return {"status": "error", "error": str(e)}

    # Private helper methods

    async def _initialize_default_resources(self):
        """Initialize default shared resources"""
        default_resources = [
            SharedResource(
                resource_id="compute_pool",
                resource_type=ResourceType.COMPUTE,
                total_capacity=100.0,
                available_capacity=100.0,
                allocation_policy="fair_share",
            ),
            SharedResource(
                resource_id="memory_pool",
                resource_type=ResourceType.MEMORY,
                total_capacity=16384.0,  # MB
                available_capacity=16384.0,
                allocation_policy="fair_share",
            ),
            SharedResource(
                resource_id="storage_pool",
                resource_type=ResourceType.STORAGE,
                total_capacity=1000.0,  # GB
                available_capacity=1000.0,
                allocation_policy="fair_share",
            ),
        ]

        for resource in default_resources:
            await self.resource_manager.register_resource(resource)
            self.statistics["resources_managed"] += 1

    async def _setup_agent_subscriptions(
        self, agent_id: AgentId, agent_type: AgentType
    ):
        """Setup message subscriptions for an agent"""

        # Subscribe to broadcast messages
        await self.message_broker.subscribe_to_channel(
            agent_id,
            "broadcast_all",
            lambda msg: self._handle_agent_message(agent_id, msg),
        )

        # Subscribe to agent-type specific channels
        type_channel = f"type_{agent_type.value}"
        await self.message_broker.subscribe_to_channel(
            agent_id,
            type_channel,
            lambda msg: self._handle_agent_message(agent_id, msg),
        )

    async def _handle_agent_message(
        self, agent_id: AgentId, message: InterAgentMessage
    ):
        """Handle incoming message for an agent"""
        try:
            # Update agent's last activity
            if agent_id in self.agent_registry:
                self.agent_registry[agent_id].last_heartbeat = time.time()

            # Process message based on type
            if message.message_type == MessageType.HEALTH_CHECK:
                await self._handle_health_check_message(agent_id, message)
            elif message.message_type == MessageType.RESOURCE_REQUEST:
                await self._handle_resource_request_message(agent_id, message)

        except Exception as e:
            self.logger.error(f"Failed to handle message for agent {agent_id}: {e}")

    async def _handle_health_check_message(
        self, agent_id: AgentId, message: InterAgentMessage
    ):
        """Handle health check message from agent"""
        if agent_id in self.agent_registry:
            self.agent_registry[agent_id].last_heartbeat = time.time()
            self.agent_registry[agent_id].status = message.payload.get(
                "status", "active"
            )

    async def _handle_resource_request_message(
        self, agent_id: AgentId, message: InterAgentMessage
    ):
        """Handle resource request message from agent"""
        resource_type_str = message.payload.get("resource_type", "")
        amount = message.payload.get("amount", 0)
        duration = message.payload.get("duration")

        try:
            resource_type = ResourceType(resource_type_str)
            success = await self.allocate_resource(
                agent_id, resource_type, amount, duration
            )

            # Send response
            response = InterAgentMessage(
                id=f"resource_response_{message.id}",
                sender_id="orchestration_hub",
                receiver_id=agent_id,
                message_type=MessageType.RESOURCE_RESPONSE,
                channel=CommunicationChannel.DIRECT,
                priority=Priority.NORMAL,
                payload={
                    "request_id": message.id,
                    "success": success,
                    "resource_type": resource_type_str,
                    "allocated_amount": amount if success else 0,
                },
                correlation_id=message.correlation_id,
            )

            await self.send_message(response)

        except ValueError:
            self.logger.warning(f"Invalid resource type requested: {resource_type_str}")

    async def _periodic_health_check(self):
        """Periodic health check of registered agents"""
        while self._initialized:
            try:
                unhealthy_agents = []

                for agent_id, registry_entry in self.agent_registry.items():
                    if not registry_entry.is_healthy():
                        unhealthy_agents.append(agent_id)
                        registry_entry.status = "unhealthy"

                if unhealthy_agents:
                    self.logger.warning(
                        f"Unhealthy agents detected: {unhealthy_agents}"
                    )

                await asyncio.sleep(60)  # Check every minute

            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Health check failed: {e}")
                await asyncio.sleep(60)

    async def _periodic_metrics_collection(self):
        """Periodic collection of system metrics"""
        while self._initialized:
            try:
                # Store current statistics in memory layer
                await self.memory_layer.store_context(
                    agent_id="orchestration_hub",
                    context_id="system_metrics",
                    session_id="metrics",
                    data={
                        "statistics": self.statistics,
                        "agent_count": len(self.agent_registry),
                        "resource_count": len(self.resource_manager.resources),
                        "timestamp": time.time(),
                    },
                    ttl_seconds=3600,  # Keep for 1 hour
                )

                await asyncio.sleep(300)  # Collect every 5 minutes

            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Metrics collection failed: {e}")
                await asyncio.sleep(300)

    async def _periodic_resource_optimization(self):
        """Periodic resource optimization"""
        while self._initialized:
            try:
                await self.resource_manager.optimize_resource_allocation()
                await asyncio.sleep(1800)  # Optimize every 30 minutes

            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Resource optimization failed: {e}")
                await asyncio.sleep(1800)

    async def _release_agent_resources(self, agent_id: AgentId):
        """Release all resources allocated to an agent"""
        for resource_id, resource in self.resource_manager.resources.items():
            if agent_id in resource.allocated_to:
                await self.resource_manager.release_resource(resource_id, agent_id)

    def _find_resource_by_type(self, resource_type: ResourceType) -> Optional[str]:
        """Find a resource ID by resource type"""
        for resource_id, resource in self.resource_manager.resources.items():
            if resource.resource_type == resource_type:
                return resource_id
        return None

    async def _update_agent_load_factor(self, agent_id: AgentId):
        """Update agent load factor based on resource allocation"""
        if agent_id not in self.agent_registry:
            return

        total_load = 0.0
        resource_count = 0

        for resource in self.resource_manager.resources.values():
            if agent_id in resource.allocated_to:
                allocation_ratio = (
                    resource.allocated_to[agent_id] / resource.total_capacity
                )
                total_load += allocation_ratio
                resource_count += 1

        if resource_count > 0:
            self.agent_registry[agent_id].load_factor = total_load / resource_count
        else:
            self.agent_registry[agent_id].load_factor = 0.0

    async def _store_statistics(self):
        """Store final statistics in memory layer"""
        await self.memory_layer.store_context(
            agent_id="orchestration_hub",
            context_id="final_statistics",
            session_id="shutdown",
            data={
                "final_statistics": self.statistics,
                "shutdown_timestamp": time.time(),
                "agents_at_shutdown": len(self.agent_registry),
                "resources_at_shutdown": len(self.resource_manager.resources),
            },
            ttl_seconds=7 * 24 * 3600,  # Keep for a week
        )


# Factory for creating orchestration hub instances
class AntiSiloOrchestrationHubFactory:
    """Factory for creating Anti-Silo Orchestration Hub instances"""

    @staticmethod
    async def create_hub(
        memory_layer: Optional[SharedMemoryLayer] = None,
    ) -> AntiSiloOrchestrationHub:
        """Create and initialize orchestration hub"""
        if memory_layer is None:
            from shared_memory_layer import SharedMemoryFactory

            memory_layer = SharedMemoryFactory.create_sqlite_backend()
            await memory_layer.initialize()

        hub = AntiSiloOrchestrationHub(memory_layer)
        await hub.initialize()
        return hub

    @staticmethod
    @asynccontextmanager
    async def create_with_lifecycle(memory_layer: Optional[SharedMemoryLayer] = None):
        """Create hub with automatic lifecycle management"""
        hub = await AntiSiloOrchestrationHubFactory.create_hub(memory_layer)
        try:
            yield hub
        finally:
            await hub.shutdown()


if __name__ == "__main__":

    async def demo():
        """Demonstration of Anti-Silo Orchestration Hub"""

        async with AntiSiloOrchestrationHubFactory.create_with_lifecycle() as hub:
            # Create mock agents
            from shared_memory_layer import SharedMemoryFactory
            from specialized_agents import AgentType, SpecializedAgentFactory

            memory_layer = SharedMemoryFactory.create_sqlite_backend()
            async with memory_layer.context_manager():
                agents = SpecializedAgentFactory.create_all_agents(memory_layer)

                # Register agents with hub
                for agent_type, agent in agents.items():
                    success = await hub.register_agent(agent)
                    print(
                        f"Registered {agent_type.value}: {'Success' if success else 'Failed'}"
                    )

                # Test resource allocation
                planner_agent = agents[AgentType.PLANNER]
                allocation_success = await hub.allocate_resource(
                    planner_agent.agent_id, ResourceType.COMPUTE, 10.0, 300  # 5 minutes
                )
                print(
                    f"Resource allocation: {'Success' if allocation_success else 'Failed'}"
                )

                # Test message sending
                test_message = InterAgentMessage(
                    id="demo_message_001",
                    sender_id=planner_agent.agent_id,
                    receiver_id=None,  # Broadcast
                    message_type=MessageType.BROADCAST,
                    channel=CommunicationChannel.BROADCAST,
                    priority=Priority.NORMAL,
                    payload={"message": "Hello from planner agent"},
                )

                message_success = await hub.send_message(test_message)
                print(f"Message sending: {'Success' if message_success else 'Failed'}")

                # Test workflow coordination
                agent_ids = [agent.agent_id for agent in agents.values()]
                coordination_result = await hub.coordinate_workflow(
                    "demo_workflow", agent_ids[:3]
                )
                print(
                    f"Workflow coordination: {coordination_result.get('status', 'Unknown')}"
                )

                # Get hub status
                status = await hub.get_hub_status()
                print(f"Hub Status: {status['hub_status']}")
                print(f"Agents registered: {status['agents']['total_registered']}")
                print(
                    f"Messages processed: {status['statistics']['messages_processed']}"
                )

                # Perform optimization
                optimization_result = await hub.optimize_system()
                print(
                    f"System optimization: {len(optimization_result.get('optimizations_performed', []))} optimizations"
                )

    asyncio.run(demo())
