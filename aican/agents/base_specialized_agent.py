"""
Base Specialized Agent Class for AiCan 2.0 Multi-Agent System

This module provides the foundation for all specialized agents in the system,
implementing common functionality for communication, health monitoring, and lifecycle management.
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Callable
from enum import Enum
import uuid
from pathlib import Path

from aican.agents.base_agent import BaseAgent
from aican.utils.logger import get_logger


class AgentStatus(Enum):
    """Agent operational status"""
    INITIALIZING = "initializing"
    READY = "ready"
    BUSY = "busy"
    ERROR = "error"
    SHUTTING_DOWN = "shutting_down"
    OFFLINE = "offline"


class MessagePriority(Enum):
    """Message priority levels"""
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4
    INFO = 5


class AgentMessage:
    """Standardized message format for inter-agent communication"""
    
    def __init__(
        self,
        sender: str,
        recipient: str,
        action: str,
        payload: Dict[str, Any],
        priority: MessagePriority = MessagePriority.MEDIUM,
        correlation_id: Optional[str] = None
    ):
        self.id = str(uuid.uuid4())
        self.sender = sender
        self.recipient = recipient
        self.action = action
        self.payload = payload
        self.priority = priority
        self.correlation_id = correlation_id or self.id
        self.timestamp = datetime.utcnow()
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary"""
        return {
            "id": self.id,
            "sender": self.sender,
            "recipient": self.recipient,
            "action": self.action,
            "payload": self.payload,
            "priority": self.priority.value,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentMessage':
        """Create message from dictionary"""
        return cls(
            sender=data["sender"],
            recipient=data["recipient"],
            action=data["action"],
            payload=data["payload"],
            priority=MessagePriority(data.get("priority", MessagePriority.MEDIUM.value)),
            correlation_id=data.get("correlation_id")
        )


class BaseSpecializedAgent(BaseAgent, ABC):
    """
    Base class for all specialized agents in the AiCan 2.0 system.
    Provides common functionality for health monitoring, communication, and lifecycle management.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize specialized agent"""
        super().__init__(config)
        self.agent_type = config.get("agent_type", self.__class__.__name__)
        self.agent_id = config.get("agent_id", f"{self.agent_type}_{uuid.uuid4().hex[:8]}")
        self.status = AgentStatus.INITIALIZING
        self.logger = get_logger(self.agent_id)
        
        # Communication setup
        self.message_queue: asyncio.Queue = asyncio.Queue()
        self.message_handlers: Dict[str, Callable] = {}
        self.orchestrator_callback: Optional[Callable] = None
        
        # Health monitoring
        self.health_check_interval = config.get("health_check_interval", 30)
        self.last_health_check = datetime.utcnow()
        self.health_metrics = {
            "uptime": 0,
            "messages_processed": 0,
            "errors_encountered": 0,
            "last_error": None,
            "performance_metrics": {}
        }
        
        # Persistence
        self.state_file = Path(config.get("state_dir", "data/agents")) / f"{self.agent_id}_state.json"
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        
    async def initialize(self) -> None:
        """Initialize the agent"""
        try:
            self.logger.info(f"Initializing {self.agent_type} agent: {self.agent_id}")
            
            # Load previous state if exists
            await self._load_state()
            
            # Register default message handlers
            self._register_default_handlers()
            
            # Perform agent-specific initialization
            await self._agent_specific_init()
            
            # Start background tasks
            self._background_tasks = [
                asyncio.create_task(self._process_messages()),
                asyncio.create_task(self._health_monitor())
            ]
            
            self.status = AgentStatus.READY
            self.logger.info(f"{self.agent_type} agent initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize agent: {e}")
            self.status = AgentStatus.ERROR
            raise
    
    @abstractmethod
    async def _agent_specific_init(self) -> None:
        """Agent-specific initialization logic"""
        pass
    
    def _register_default_handlers(self) -> None:
        """Register default message handlers"""
        self.register_handler("ping", self._handle_ping)
        self.register_handler("health_check", self._handle_health_check)
        self.register_handler("status", self._handle_status)
        self.register_handler("shutdown", self._handle_shutdown)
    
    def register_handler(self, action: str, handler: Callable) -> None:
        """Register a message handler for a specific action"""
        self.message_handlers[action] = handler
        self.logger.debug(f"Registered handler for action: {action}")
    
    async def send_message(
        self,
        recipient: str,
        action: str,
        payload: Dict[str, Any],
        priority: MessagePriority = MessagePriority.MEDIUM
    ) -> AgentMessage:
        """Send a message to another agent"""
        message = AgentMessage(
            sender=self.agent_id,
            recipient=recipient,
            action=action,
            payload=payload,
            priority=priority
        )
        
        if self.orchestrator_callback:
            await self.orchestrator_callback(message)
        else:
            self.logger.warning(f"No orchestrator callback set, message not sent: {message.id}")
            
        return message
    
    async def receive_message(self, message: AgentMessage) -> None:
        """Receive a message from another agent"""
        await self.message_queue.put(message)
    
    async def _process_messages(self) -> None:
        """Process incoming messages"""
        while self.status != AgentStatus.SHUTTING_DOWN:
            try:
                # Get message with timeout to allow periodic checks
                message = await asyncio.wait_for(
                    self.message_queue.get(),
                    timeout=1.0
                )
                
                self.logger.debug(f"Processing message: {message.action} from {message.sender}")
                
                # Find and execute handler
                handler = self.message_handlers.get(message.action)
                if handler:
                    await handler(message)
                    self.health_metrics["messages_processed"] += 1
                else:
                    self.logger.warning(f"No handler for action: {message.action}")
                    
            except asyncio.TimeoutError:
                # Normal timeout, continue loop
                continue
            except Exception as e:
                self.logger.error(f"Error processing message: {e}")
                self.health_metrics["errors_encountered"] += 1
                self.health_metrics["last_error"] = str(e)
    
    async def _health_monitor(self) -> None:
        """Monitor agent health"""
        start_time = datetime.utcnow()
        
        while self.status != AgentStatus.SHUTTING_DOWN:
            try:
                await asyncio.sleep(self.health_check_interval)
                
                # Update uptime
                uptime = (datetime.utcnow() - start_time).total_seconds()
                self.health_metrics["uptime"] = uptime
                
                # Perform health check
                await self._perform_health_check()
                
                # Save state periodically
                await self._save_state()
                
            except Exception as e:
                self.logger.error(f"Health monitor error: {e}")
    
    async def _perform_health_check(self) -> Dict[str, Any]:
        """Perform agent health check"""
        health_status = {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "status": self.status.value,
            "timestamp": datetime.utcnow().isoformat(),
            "metrics": self.health_metrics
        }
        
        # Perform agent-specific health checks
        agent_health = await self._agent_specific_health_check()
        health_status.update(agent_health)
        
        self.last_health_check = datetime.utcnow()
        return health_status
    
    @abstractmethod
    async def _agent_specific_health_check(self) -> Dict[str, Any]:
        """Agent-specific health check logic"""
        pass
    
    async def _handle_ping(self, message: AgentMessage) -> None:
        """Handle ping message"""
        await self.send_message(
            recipient=message.sender,
            action="pong",
            payload={"timestamp": datetime.utcnow().isoformat()}
        )
    
    async def _handle_health_check(self, message: AgentMessage) -> None:
        """Handle health check request"""
        health_status = await self._perform_health_check()
        await self.send_message(
            recipient=message.sender,
            action="health_report",
            payload=health_status
        )
    
    async def _handle_status(self, message: AgentMessage) -> None:
        """Handle status request"""
        await self.send_message(
            recipient=message.sender,
            action="status_report",
            payload={
                "status": self.status.value,
                "agent_id": self.agent_id,
                "agent_type": self.agent_type
            }
        )
    
    async def _handle_shutdown(self, message: AgentMessage) -> None:
        """Handle shutdown request"""
        self.logger.info(f"Shutdown requested by {message.sender}")
        await self.shutdown()
    
    async def _save_state(self) -> None:
        """Save agent state to disk"""
        try:
            state = {
                "agent_id": self.agent_id,
                "agent_type": self.agent_type,
                "status": self.status.value,
                "health_metrics": self.health_metrics,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Add agent-specific state
            agent_state = await self._get_agent_state()
            state["agent_state"] = agent_state
            
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Failed to save state: {e}")
    
    async def _load_state(self) -> None:
        """Load agent state from disk"""
        try:
            if self.state_file.exists():
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    
                # Restore health metrics
                self.health_metrics.update(state.get("health_metrics", {}))
                
                # Restore agent-specific state
                agent_state = state.get("agent_state", {})
                await self._restore_agent_state(agent_state)
                
                self.logger.info("Previous state restored")
                
        except Exception as e:
            self.logger.warning(f"Failed to load state: {e}")
    
    @abstractmethod
    async def _get_agent_state(self) -> Dict[str, Any]:
        """Get agent-specific state for persistence"""
        pass
    
    @abstractmethod
    async def _restore_agent_state(self, state: Dict[str, Any]) -> None:
        """Restore agent-specific state"""
        pass
    
    async def shutdown(self) -> None:
        """Shutdown the agent gracefully"""
        self.logger.info(f"Shutting down {self.agent_type} agent")
        self.status = AgentStatus.SHUTTING_DOWN
        
        # Save final state
        await self._save_state()
        
        # Cancel background tasks
        for task in self._background_tasks:
            task.cancel()
            
        # Wait for tasks to complete
        await asyncio.gather(*self._background_tasks, return_exceptions=True)
        
        # Perform agent-specific shutdown
        await self._agent_specific_shutdown()
        
        self.status = AgentStatus.OFFLINE
        self.logger.info("Agent shutdown complete")
    
    @abstractmethod
    async def _agent_specific_shutdown(self) -> None:
        """Agent-specific shutdown logic"""
        pass
    
    def set_orchestrator_callback(self, callback: Callable) -> None:
        """Set the callback for sending messages to the orchestrator"""
        self.orchestrator_callback = callback