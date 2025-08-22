#!/usr/bin/env python3
"""
Enhanced Base Agent Implementation
Applying Agent 2's high-scoring patterns system-wide
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, TypeVar, Generic, Protocol
from dataclasses import dataclass, field
from enum import Enum
import json
import time

# Type definitions
T = TypeVar('T')
AgentResult = TypeVar('AgentResult')

class ApprovalLevel(Enum):
    """Security approval levels"""
    AUTOMATIC = "automatic"
    TU_AGENT = "tu_agent"
    USER = "user"

class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class RecoveryStrategy(Enum):
    """Error recovery strategies"""
    RETRY = "retry"
    FALLBACK = "fallback"
    ESCALATE = "escalate"
    ABORT = "abort"

@dataclass
class ApprovalRequest:
    """Standardized approval request structure"""
    request_id: str
    operation_type: str
    description: str
    requested_by: str
    details: Dict[str, Any]
    required_approval_level: ApprovalLevel
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class ErrorContext:
    """Comprehensive error context information"""
    error_id: str
    agent_id: str
    operation: str
    error_message: str
    error_type: str
    severity: ErrorSeverity
    context: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    retry_count: int = 0

@dataclass
class AgentMetrics:
    """Agent performance and health metrics"""
    agent_id: str
    operations_count: int = 0
    success_rate: float = 1.0
    average_response_time: float = 0.0
    error_count: int = 0
    last_activity: Optional[datetime] = None
    health_score: float = 1.0

class TuAgentApprovalManager:
    """Manages Tu Agent approval workflow"""
    
    def __init__(self):
        self.approval_cache: Dict[str, Dict[str, Any]] = {}
        self.approval_history: List[Dict[str, Any]] = []
        
    async def request_approval(self, request: ApprovalRequest) -> Dict[str, Any]:
        """Request approval from Tu Agent with context-aware decision making"""
        # Check cache for similar requests
        cache_key = self._generate_cache_key(request)
        if cache_key in self.approval_cache:
            cached_result = self.approval_cache[cache_key]
            if self._is_cache_valid(cached_result):
                return cached_result
        
        # Determine if automatic approval is possible
        if request.required_approval_level == ApprovalLevel.AUTOMATIC:
            result = await self._automatic_approval(request)
        elif request.required_approval_level == ApprovalLevel.TU_AGENT:
            result = await self._tu_agent_approval(request)
        else:
            result = await self._user_approval(request)
        
        # Cache result and update history
        self.approval_cache[cache_key] = result
        self.approval_history.append({
            "request": request.__dict__,
            "result": result,
            "processed_at": datetime.now().isoformat()
        })
        
        return result
    
    async def _automatic_approval(self, request: ApprovalRequest) -> Dict[str, Any]:
        """Handle automatic approvals for low-risk operations"""
        return {
            "approved": True,
            "approved_by": "system_auto",
            "approval_level": "automatic",
            "reason": "Low-risk operation approved automatically",
            "escalated": False
        }
    
    async def _tu_agent_approval(self, request: ApprovalRequest) -> Dict[str, Any]:
        """Handle Tu Agent approval with context analysis"""
        # Simulate Tu Agent decision-making process
        risk_score = self._calculate_risk_score(request)
        
        if risk_score < 0.3:
            return {
                "approved": True,
                "approved_by": "tu_agent",
                "approval_level": "tu_agent",
                "reason": f"Approved by Tu Agent (risk score: {risk_score:.2f})",
                "escalated": False
            }
        elif risk_score < 0.7:
            return {
                "approved": True,
                "approved_by": "tu_agent",
                "approval_level": "tu_agent_conditional",
                "reason": f"Conditionally approved with monitoring (risk score: {risk_score:.2f})",
                "escalated": False,
                "conditions": ["enhanced_monitoring", "progress_reporting"]
            }
        else:
            return {
                "approved": False,
                "approved_by": None,
                "approval_level": "escalated",
                "reason": f"High risk operation escalated to user (risk score: {risk_score:.2f})",
                "escalated": True
            }
    
    async def _user_approval(self, request: ApprovalRequest) -> Dict[str, Any]:
        """Handle user approval requirement"""
        return {
            "approved": False,
            "approved_by": None,
            "approval_level": "user_required",
            "reason": "Operation requires explicit user approval",
            "escalated": True
        }
    
    def _calculate_risk_score(self, request: ApprovalRequest) -> float:
        """Calculate risk score for approval decision"""
        base_risk = 0.2
        
        # Increase risk based on operation type
        high_risk_operations = ["deployment", "security", "data_modification"]
        if any(op in request.operation_type.lower() for op in high_risk_operations):
            base_risk += 0.3
        
        # Increase risk based on scope
        if request.details.get("affects_production", False):
            base_risk += 0.4
        
        return min(base_risk, 1.0)
    
    def _generate_cache_key(self, request: ApprovalRequest) -> str:
        """Generate cache key for approval request"""
        key_components = [
            request.operation_type,
            request.requested_by,
            str(request.required_approval_level.value)
        ]
        return "|".join(key_components)
    
    def _is_cache_valid(self, cached_result: Dict[str, Any]) -> bool:
        """Check if cached approval result is still valid"""
        cache_time = cached_result.get("cached_at", datetime.now())
        if isinstance(cache_time, str):
            cache_time = datetime.fromisoformat(cache_time)
        
        return datetime.now() - cache_time < timedelta(hours=1)

class ErrorHandler:
    """Comprehensive error handling with recovery strategies"""
    
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.error_history: List[ErrorContext] = []
        self.recovery_strategies: Dict[str, RecoveryStrategy] = {}
        
    async def handle_error(self, error: Exception, operation: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Handle errors with intelligent recovery strategies"""
        error_context = ErrorContext(
            error_id=f"{self.agent_id}_{int(time.time())}",
            agent_id=self.agent_id,
            operation=operation,
            error_message=str(error),
            error_type=type(error).__name__,
            severity=self._classify_error_severity(error),
            context=context or {}
        )
        
        self.error_history.append(error_context)
        
        # Determine recovery strategy
        strategy = self._select_recovery_strategy(error_context)
        
        # Execute recovery
        recovery_result = await self._execute_recovery(error_context, strategy)
        
        return {
            "error_id": error_context.error_id,
            "severity": error_context.severity.value,
            "strategy": strategy.value,
            "recovery_result": recovery_result,
            "timestamp": error_context.timestamp.isoformat()
        }
    
    def _classify_error_severity(self, error: Exception) -> ErrorSeverity:
        """Classify error severity based on type and context"""
        critical_errors = [ConnectionError, TimeoutError, MemoryError]
        high_errors = [ValueError, TypeError, AttributeError]
        
        if any(isinstance(error, err_type) for err_type in critical_errors):
            return ErrorSeverity.CRITICAL
        elif any(isinstance(error, err_type) for err_type in high_errors):
            return ErrorSeverity.HIGH
        else:
            return ErrorSeverity.MEDIUM
    
    def _select_recovery_strategy(self, error_context: ErrorContext) -> RecoveryStrategy:
        """Select appropriate recovery strategy based on error context"""
        if error_context.severity == ErrorSeverity.CRITICAL:
            return RecoveryStrategy.ESCALATE
        elif error_context.retry_count < 3:
            return RecoveryStrategy.RETRY
        else:
            return RecoveryStrategy.FALLBACK
    
    async def _execute_recovery(self, error_context: ErrorContext, strategy: RecoveryStrategy) -> Dict[str, Any]:
        """Execute the selected recovery strategy"""
        if strategy == RecoveryStrategy.RETRY:
            await asyncio.sleep(2 ** error_context.retry_count)  # Exponential backoff
            return {"action": "retry", "delay": 2 ** error_context.retry_count}
        elif strategy == RecoveryStrategy.FALLBACK:
            return {"action": "fallback", "mode": "degraded"}
        elif strategy == RecoveryStrategy.ESCALATE:
            return {"action": "escalate", "target": "tu_agent"}
        else:
            return {"action": "abort", "reason": "no_viable_recovery"}

class AsyncResourceManager:
    """Manages async resources with intelligent caching and monitoring"""
    
    def __init__(self, max_concurrent: int = 10):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.cache: Dict[str, Any] = {}
        self.cache_ttl: Dict[str, datetime] = {}
        self.metrics = {"cache_hits": 0, "cache_misses": 0}
        
    async def get_resource(self, key: str, factory_func, ttl_seconds: int = 300):
        """Get resource with caching and concurrency control"""
        async with self.semaphore:
            # Check cache first
            if key in self.cache and self._is_cache_valid(key):
                self.metrics["cache_hits"] += 1
                return self.cache[key]
            
            # Create new resource
            self.metrics["cache_misses"] += 1
            resource = await factory_func()
            
            # Cache with TTL
            self.cache[key] = resource
            self.cache_ttl[key] = datetime.now() + timedelta(seconds=ttl_seconds)
            
            return resource
    
    def _is_cache_valid(self, key: str) -> bool:
        """Check if cached resource is still valid"""
        return key in self.cache_ttl and datetime.now() < self.cache_ttl[key]
    
    async def cleanup_expired(self):
        """Clean up expired cache entries"""
        now = datetime.now()
        expired_keys = [key for key, ttl in self.cache_ttl.items() if now >= ttl]
        
        for key in expired_keys:
            self.cache.pop(key, None)
            self.cache_ttl.pop(key, None)

class EnhancedBaseAgent(ABC):
    """Enhanced base agent implementing all high-scoring patterns from Agent 2"""
    
    def __init__(self, agent_id: str, agent_type: str):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.logger = logging.getLogger(f"agent.{agent_id}")
        
        # Initialize core components
        self.approval_manager = TuAgentApprovalManager()
        self.error_handler = ErrorHandler(agent_id)
        self.resource_manager = AsyncResourceManager()
        self.metrics = AgentMetrics(agent_id=agent_id)
        
        # Agent state
        self.is_initialized = False
        self.last_health_check = datetime.now()
        
    async def initialize(self) -> Dict[str, Any]:
        """Initialize agent with Tu Agent approval"""
        approval_request = ApprovalRequest(
            request_id=f"init_{self.agent_id}_{int(time.time())}",
            operation_type="agent_initialization",
            description=f"Initialize {self.agent_type} agent",
            requested_by="system",
            details={"agent_id": self.agent_id, "agent_type": self.agent_type},
            required_approval_level=ApprovalLevel.TU_AGENT
        )
        
        approval_result = await self.approval_manager.request_approval(approval_request)
        
        if not approval_result["approved"]:
            raise RuntimeError(f"Agent initialization not approved: {approval_result['reason']}")
        
        try:
            await self._initialize_agent()
            self.is_initialized = True
            self.logger.info(f"Agent {self.agent_id} initialized successfully")
            
            return {
                "success": True,
                "agent_id": self.agent_id,
                "approved_by": approval_result["approved_by"]
            }
        except Exception as e:
            error_result = await self.error_handler.handle_error(e, "initialization")
            raise RuntimeError(f"Agent initialization failed: {error_result}")
    
    @abstractmethod
    async def _initialize_agent(self):
        """Agent-specific initialization logic (must be implemented by subclasses)"""
        pass
    
    @abstractmethod
    async def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute agent-specific task (must be implemented by subclasses)"""
        pass
    
    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check with metrics"""
        self.last_health_check = datetime.now()
        
        health_data = {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "status": "healthy" if self.is_initialized else "not_initialized",
            "metrics": {
                "operations_count": self.metrics.operations_count,
                "success_rate": self.metrics.success_rate,
                "error_count": self.metrics.error_count,
                "health_score": self.metrics.health_score
            },
            "last_activity": self.metrics.last_activity.isoformat() if self.metrics.last_activity else None,
            "timestamp": self.last_health_check.isoformat()
        }
        
        return health_data
    
    async def shutdown(self) -> Dict[str, Any]:
        """Graceful shutdown with resource cleanup"""
        try:
            await self.resource_manager.cleanup_expired()
            await self._shutdown_agent()
            
            self.logger.info(f"Agent {self.agent_id} shutdown successfully")
            return {"success": True, "agent_id": self.agent_id}
        except Exception as e:
            error_result = await self.error_handler.handle_error(e, "shutdown")
            return {"success": False, "error": error_result}
    
    async def _shutdown_agent(self):
        """Agent-specific shutdown logic (can be overridden by subclasses)"""
        pass
    
    def _update_metrics(self, success: bool, response_time: float):
        """Update agent performance metrics"""
        alpha = 0.1  # Exponential moving average factor
        
        self.metrics.operations_count += 1
        self.metrics.last_activity = datetime.now()
        
        if success:
            # Update success rate using exponential moving average
            self.metrics.success_rate = (1 - alpha) * self.metrics.success_rate + alpha * 1.0
        else:
            self.metrics.error_count += 1
            self.metrics.success_rate = (1 - alpha) * self.metrics.success_rate + alpha * 0.0
        
        # Update average response time
        if self.metrics.operations_count == 1:
            self.metrics.average_response_time = response_time
        else:
            self.metrics.average_response_time = (1 - alpha) * self.metrics.average_response_time + alpha * response_time
        
        # Calculate health score
        self.metrics.health_score = (
            self.metrics.success_rate * 0.6 +
            min(1.0, 1.0 / max(self.metrics.average_response_time, 0.1)) * 0.3 +
            min(1.0, 1.0 / max(self.metrics.error_count, 1)) * 0.1
        )

# Example implementation of an enhanced specialized agent
class EnhancedResearchAgent(EnhancedBaseAgent):
    """Enhanced research agent implementing the new base patterns"""
    
    async def _initialize_agent(self):
        """Initialize research-specific components"""
        self.search_cache = {}
        self.knowledge_base = {}
    
    async def execute(self, state) -> Dict[str, Any]:
        """Execute method for compatibility with BaseSpecializedAgent interface"""
        # Convert state to task format if needed
        task = state if isinstance(state, dict) else {"query": "research task"}
        return await self.execute_task(task)
    
    async def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute research task with full error handling and metrics"""
        start_time = time.time()
        
        try:
            # Validate task
            if "query" not in task:
                raise ValueError("Research task must include 'query' parameter")
            
            # Execute research
            result = await self._perform_research(task["query"])
            
            # Update metrics
            response_time = time.time() - start_time
            self._update_metrics(True, response_time)
            
            return {
                "success": True,
                "result": result,
                "agent_id": self.agent_id,
                "response_time": response_time
            }
            
        except Exception as e:
            response_time = time.time() - start_time
            self._update_metrics(False, response_time)
            
            error_result = await self.error_handler.handle_error(e, "research_task", task)
            return {
                "success": False,
                "error": error_result,
                "agent_id": self.agent_id,
                "response_time": response_time
            }
    
    async def _perform_research(self, query: str) -> Dict[str, Any]:
        """Perform research with caching and resource management"""
        return await self.resource_manager.get_resource(
            f"research_{hash(query)}",
            lambda: self._execute_research(query),
            ttl_seconds=3600
        )
    
    async def _execute_research(self, query: str) -> Dict[str, Any]:
        """Execute actual research operation"""
        # Simulate research operation
        await asyncio.sleep(0.5)
        return {
            "query": query,
            "findings": f"Research results for: {query}",
            "sources": ["source1", "source2"],
            "confidence": 0.85
        }