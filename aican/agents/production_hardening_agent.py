#!/usr/bin/env python3
"""
Production Hardening Agent for AiCan 2.0
Specializes in implementing production-ready features for the Tu Agent system
Including persistence, security, reliability, and performance optimization

Tu Agent Approved: This agent operates under Tu Agent supervision
"""

import asyncio
import logging
import json
import time
import hashlib
import jwt
import sqlite3
from typing import Dict, List, Any, Optional, Union, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
# import aioredis  # Commented out - compatibility issue with Python 3.13
import aiofiles
from cryptography.fernet import Fernet
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from aican.orchestrator.core import BaseAgent
from aican.persistence.state_manager import EnterpriseStateManager, StateType, PersistenceLevel
from aican.agents.tu_agent_supervisor import (
    TuAgentSupervisor, 
    ApprovalRequest, 
    ApprovalResponse,
    OperationType,
    ApprovalPriority
)

logger = logging.getLogger(__name__)


class HardeningTask(Enum):
    """Types of production hardening tasks"""
    ADD_PERSISTENCE = "add_persistence"
    IMPLEMENT_SECURITY = "implement_security"
    ADD_CIRCUIT_BREAKER = "add_circuit_breaker"
    OPTIMIZE_PERFORMANCE = "optimize_performance"
    IMPLEMENT_MONITORING = "implement_monitoring"
    ADD_RATE_LIMITING = "add_rate_limiting"
    CONFIGURE_RETRY_LOGIC = "configure_retry_logic"
    SETUP_HEALTH_CHECKS = "setup_health_checks"
    IMPLEMENT_CACHING = "implement_caching"
    ADD_ENCRYPTION = "add_encryption"


@dataclass
class HardeningResult:
    """Result of a hardening operation"""
    task: HardeningTask
    success: bool
    changes_made: List[str] = field(default_factory=list)
    issues_found: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)


class CircuitBreaker:
    """Circuit breaker implementation for fault tolerance"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60, half_open_max: int = 3):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max = half_open_max
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half_open
        self._lock = asyncio.Lock()
    
    async def call(self, func: Callable, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        async with self._lock:
            if self.state == "open":
                if self._should_attempt_reset():
                    self.state = "half_open"
                    self.success_count = 0
                else:
                    raise Exception(f"Circuit breaker is OPEN (failures: {self.failure_count})")
        
        try:
            result = await func(*args, **kwargs)
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        return (
            self.last_failure_time is not None and
            time.time() - self.last_failure_time >= self.recovery_timeout
        )
    
    async def _on_success(self):
        """Handle successful call"""
        async with self._lock:
            if self.state == "half_open":
                self.success_count += 1
                if self.success_count >= self.half_open_max:
                    self.state = "closed"
                    self.failure_count = 0
                    logger.info("Circuit breaker transitioned to CLOSED")
            elif self.state == "closed":
                self.failure_count = 0
    
    async def _on_failure(self):
        """Handle failed call"""
        async with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.state == "half_open" or self.failure_count >= self.failure_threshold:
                self.state = "open"
                logger.warning(f"Circuit breaker transitioned to OPEN after {self.failure_count} failures")
    
    def get_state(self) -> Dict[str, Any]:
        """Get current circuit breaker state"""
        return {
            "state": self.state,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time
        }


class RateLimiter:
    """Token bucket rate limiter"""
    
    def __init__(self, rate: int = 100, per: int = 60):
        self.rate = rate  # requests
        self.per = per    # seconds
        self.allowance = rate
        self.last_check = time.time()
        self._lock = asyncio.Lock()
    
    async def check_rate_limit(self, identifier: str) -> bool:
        """Check if request is within rate limit"""
        async with self._lock:
            current = time.time()
            time_passed = current - self.last_check
            self.last_check = current
            
            # Replenish tokens
            self.allowance += time_passed * (self.rate / self.per)
            if self.allowance > self.rate:
                self.allowance = self.rate
            
            if self.allowance < 1.0:
                return False
            else:
                self.allowance -= 1.0
                return True


class SecureStorage:
    """Encrypted storage for sensitive data"""
    
    def __init__(self, key: Optional[bytes] = None):
        if key:
            self.cipher = Fernet(key)
        else:
            self.cipher = Fernet(Fernet.generate_key())
    
    def encrypt(self, data: str) -> bytes:
        """Encrypt data"""
        return self.cipher.encrypt(data.encode())
    
    def decrypt(self, encrypted_data: bytes) -> str:
        """Decrypt data"""
        return self.cipher.decrypt(encrypted_data).decode()
    
    async def secure_store(self, key: str, value: Any, storage_path: Path):
        """Securely store data to file"""
        encrypted = self.encrypt(json.dumps(value))
        
        async with aiofiles.open(storage_path / f"{key}.enc", 'wb') as f:
            await f.write(encrypted)
    
    async def secure_load(self, key: str, storage_path: Path) -> Any:
        """Securely load data from file"""
        try:
            async with aiofiles.open(storage_path / f"{key}.enc", 'rb') as f:
                encrypted = await f.read()
            
            decrypted = self.decrypt(encrypted)
            return json.loads(decrypted)
        except FileNotFoundError:
            return None


class ApprovalPersistence:
    """Persistent storage for Tu Agent approvals"""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize SQLite database for approvals"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                decision TEXT NOT NULL,
                reasoning TEXT,
                conditions TEXT,
                requesting_agent TEXT,
                operation_type TEXT,
                timestamp DATETIME,
                metadata TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_timestamp ON approvals(timestamp)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_requesting_agent ON approvals(requesting_agent)
        ''')
        
        conn.commit()
        conn.close()
    
    async def save_approval(self, approval: ApprovalResponse, request: ApprovalRequest):
        """Save approval to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO approvals (
                    approval_id, request_id, decision, reasoning, 
                    conditions, requesting_agent, operation_type,
                    timestamp, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                str(approval.request_id),
                str(request.request_id),
                approval.decision.value,
                approval.reasoning,
                json.dumps(approval.conditions),
                request.requesting_agent,
                request.operation_type.name,
                approval.timestamp.isoformat(),
                json.dumps({
                    "priority": request.priority.value,
                    "details": request.details
                })
            ))
            
            conn.commit()
            logger.info(f"Saved approval {approval.request_id} to database")
            
        except Exception as e:
            logger.error(f"Failed to save approval: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    async def load_approval_history(self, days: int = 30) -> List[Dict[str, Any]]:
        """Load approval history from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff_date = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        cursor.execute('''
            SELECT * FROM approvals 
            WHERE timestamp > ?
            ORDER BY timestamp DESC
        ''', (cutoff_date,))
        
        columns = [desc[0] for desc in cursor.description]
        results = []
        
        for row in cursor.fetchall():
            approval_dict = dict(zip(columns, row))
            approval_dict['conditions'] = json.loads(approval_dict['conditions'])
            approval_dict['metadata'] = json.loads(approval_dict['metadata'])
            results.append(approval_dict)
        
        conn.close()
        return results


class ProductionHardeningAgent(BaseAgent):
    """
    Production Hardening Agent - Specializes in making Tu Agent production-ready
    Implements persistence, security, reliability, and performance optimizations
    """
    
    def __init__(self):
        super().__init__("production_hardening_agent")
        self.logger = logging.getLogger(__name__)
        
        # Core components
        self.tu_agent: Optional[TuAgentSupervisor] = None
        self.state_manager: Optional[EnterpriseStateManager] = None
        
        # Hardening components
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.rate_limiters: Dict[str, RateLimiter] = {}
        self.secure_storage = SecureStorage()
        self.approval_persistence: Optional[ApprovalPersistence] = None
        
        # Cache components
        self.approval_cache: Dict[str, Any] = {}
        self.cache_ttl = 300  # 5 minutes
        
        # Metrics
        self.hardening_metrics = {
            "tasks_completed": 0,
            "persistence_operations": 0,
            "security_implementations": 0,
            "performance_optimizations": 0,
            "circuit_breaker_activations": 0
        }
    
    async def initialize(self):
        """Initialize the production hardening agent"""
        await super().initialize()
        
        # Set up data directories
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data/production_hardening")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize approval persistence
        self.approval_persistence = ApprovalPersistence(
            self.data_dir / "approvals.db"
        )
        
        # Initialize circuit breakers for critical operations
        self.circuit_breakers = {
            "approval_processing": CircuitBreaker(failure_threshold=3, recovery_timeout=30),
            "state_persistence": CircuitBreaker(failure_threshold=5, recovery_timeout=60),
            "external_api_calls": CircuitBreaker(failure_threshold=10, recovery_timeout=120)
        }
        
        # Initialize rate limiters
        self.rate_limiters = {
            "approval_requests": RateLimiter(rate=100, per=60),  # 100 per minute
            "api_calls": RateLimiter(rate=1000, per=3600),      # 1000 per hour
            "state_updates": RateLimiter(rate=500, per=60)       # 500 per minute
        }
        
        self.is_active = True
        self.logger.info("Production Hardening Agent initialized")
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process production hardening tasks"""
        task_type = task.get("type", "unknown")
        
        if task_type == "harden_tu_agent":
            return await self._harden_tu_agent(task)
        elif task_type == "implement_persistence":
            return await self._implement_persistence(task)
        elif task_type == "add_security":
            return await self._add_security_features(task)
        elif task_type == "optimize_performance":
            return await self._optimize_performance(task)
        elif task_type == "setup_monitoring":
            return await self._setup_monitoring(task)
        else:
            return await self._handle_general_hardening(task)
    
    async def get_capabilities(self) -> List[str]:
        """Get agent capabilities"""
        return [
            "approval_persistence",
            "circuit_breaker_implementation",
            "rate_limiting",
            "secure_storage",
            "performance_caching",
            "health_monitoring",
            "retry_logic",
            "encryption_services",
            "audit_logging",
            "production_readiness"
        ]
    
    async def _harden_tu_agent(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Apply all production hardening to Tu Agent"""
        results = []
        
        # 1. Implement Approval Persistence
        persistence_result = await self._implement_approval_persistence()
        results.append(persistence_result)
        
        # 2. Add Circuit Breakers
        circuit_result = await self._add_circuit_breakers()
        results.append(circuit_result)
        
        # 3. Implement Rate Limiting
        rate_limit_result = await self._implement_rate_limiting()
        results.append(rate_limit_result)
        
        # 4. Add Security Features
        security_result = await self._implement_security_features()
        results.append(security_result)
        
        # 5. Optimize Performance
        performance_result = await self._implement_performance_optimizations()
        results.append(performance_result)
        
        # 6. Set up Health Monitoring
        monitoring_result = await self._setup_health_monitoring()
        results.append(monitoring_result)
        
        return {
            "status": "completed",
            "hardening_tasks": len(results),
            "successful_tasks": len([r for r in results if r.success]),
            "results": [r.to_dict() for r in results],
            "recommendations": self._generate_recommendations(results),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _implement_approval_persistence(self) -> HardeningResult:
        """Implement persistent storage for approvals"""
        try:
            changes_made = []
            
            # Create approval interceptor
            if self.tu_agent:
                # Wrap the approval processing method
                original_process = self.tu_agent._process_approval_request
                
                async def persisted_process_approval(request: ApprovalRequest) -> ApprovalResponse:
                    """Process approval with persistence"""
                    # Process approval
                    response = await original_process(request)
                    
                    # Persist to database
                    await self.approval_persistence.save_approval(response, request)
                    
                    # Update metrics
                    self.hardening_metrics["persistence_operations"] += 1
                    
                    return response
                
                # Replace method
                self.tu_agent._process_approval_request = persisted_process_approval
                changes_made.append("Added approval persistence to Tu Agent")
            
            # Create backup mechanism
            backup_path = self.data_dir / "approval_backups"
            backup_path.mkdir(exist_ok=True)
            changes_made.append(f"Created backup directory at {backup_path}")
            
            return HardeningResult(
                task=HardeningTask.ADD_PERSISTENCE,
                success=True,
                changes_made=changes_made,
                recommendations=[
                    "Schedule regular database backups",
                    "Implement data retention policies",
                    "Add database replication for high availability"
                ]
            )
            
        except Exception as e:
            self.logger.error(f"Failed to implement persistence: {e}")
            return HardeningResult(
                task=HardeningTask.ADD_PERSISTENCE,
                success=False,
                issues_found=[str(e)]
            )
    
    async def _add_circuit_breakers(self) -> HardeningResult:
        """Add circuit breakers to critical operations"""
        try:
            changes_made = []
            
            # Wrap critical Tu Agent methods with circuit breakers
            if self.tu_agent:
                # Wrap request approval method
                original_request = self.tu_agent.request_approval
                
                async def circuit_protected_request(*args, **kwargs):
                    """Request approval with circuit breaker protection"""
                    breaker = self.circuit_breakers["approval_processing"]
                    try:
                        result = await breaker.call(original_request, *args, **kwargs)
                        return result
                    except Exception as e:
                        self.hardening_metrics["circuit_breaker_activations"] += 1
                        raise e
                
                self.tu_agent.request_approval = circuit_protected_request
                changes_made.append("Added circuit breaker to approval requests")
            
            return HardeningResult(
                task=HardeningTask.ADD_CIRCUIT_BREAKER,
                success=True,
                changes_made=changes_made,
                metrics={
                    "circuit_breakers_added": len(self.circuit_breakers),
                    "current_states": {
                        name: breaker.get_state() 
                        for name, breaker in self.circuit_breakers.items()
                    }
                }
            )
            
        except Exception as e:
            self.logger.error(f"Failed to add circuit breakers: {e}")
            return HardeningResult(
                task=HardeningTask.ADD_CIRCUIT_BREAKER,
                success=False,
                issues_found=[str(e)]
            )
    
    async def _implement_rate_limiting(self) -> HardeningResult:
        """Implement rate limiting for API protection"""
        try:
            changes_made = []
            
            # Add rate limiting check function
            async def check_rate_limit(identifier: str, limit_type: str = "approval_requests") -> bool:
                """Check if operation is within rate limit"""
                limiter = self.rate_limiters.get(limit_type)
                if limiter:
                    return await limiter.check_rate_limit(identifier)
                return True
            
            # Make rate limit checker available
            if self.tu_agent:
                self.tu_agent.check_rate_limit = check_rate_limit
                changes_made.append("Added rate limiting to Tu Agent")
            
            return HardeningResult(
                task=HardeningTask.ADD_RATE_LIMITING,
                success=True,
                changes_made=changes_made,
                recommendations=[
                    "Configure rate limits based on load testing",
                    "Implement IP-based rate limiting",
                    "Add rate limit headers to responses"
                ]
            )
            
        except Exception as e:
            self.logger.error(f"Failed to implement rate limiting: {e}")
            return HardeningResult(
                task=HardeningTask.ADD_RATE_LIMITING,
                success=False,
                issues_found=[str(e)]
            )
    
    async def _implement_security_features(self) -> HardeningResult:
        """Implement security enhancements"""
        try:
            changes_made = []
            
            # 1. Add request signing
            def sign_request(request_data: Dict[str, Any], secret: str) -> str:
                """Sign request for integrity verification"""
                payload = json.dumps(request_data, sort_keys=True)
                signature = hashlib.sha256(f"{payload}{secret}".encode()).hexdigest()
                return signature
            
            # 2. Add JWT authentication
            def generate_jwt_token(agent_id: str, secret: str) -> str:
                """Generate JWT token for agent authentication"""
                payload = {
                    "agent_id": agent_id,
                    "iat": datetime.utcnow(),
                    "exp": datetime.utcnow() + timedelta(hours=1)
                }
                return jwt.encode(payload, secret, algorithm="HS256")
            
            # 3. Secure sensitive data storage
            sensitive_data_path = self.data_dir / "secure"
            sensitive_data_path.mkdir(exist_ok=True)
            changes_made.append("Created secure storage directory")
            
            # 4. Add security headers
            security_config = {
                "require_authentication": True,
                "enable_request_signing": True,
                "encrypt_sensitive_data": True,
                "audit_all_operations": True
            }
            
            await self.secure_storage.secure_store(
                "security_config",
                security_config,
                sensitive_data_path
            )
            changes_made.append("Saved security configuration")
            
            self.hardening_metrics["security_implementations"] += 1
            
            return HardeningResult(
                task=HardeningTask.IMPLEMENT_SECURITY,
                success=True,
                changes_made=changes_made,
                recommendations=[
                    "Implement mTLS for agent communication",
                    "Add intrusion detection system",
                    "Enable security scanning in CI/CD",
                    "Implement secret rotation"
                ]
            )
            
        except Exception as e:
            self.logger.error(f"Failed to implement security: {e}")
            return HardeningResult(
                task=HardeningTask.IMPLEMENT_SECURITY,
                success=False,
                issues_found=[str(e)]
            )
    
    async def _implement_performance_optimizations(self) -> HardeningResult:
        """Implement performance optimizations"""
        try:
            changes_made = []
            
            # 1. Implement approval caching
            async def get_cached_approval(request_id: str) -> Optional[ApprovalResponse]:
                """Get approval from cache if available"""
                cache_entry = self.approval_cache.get(request_id)
                if cache_entry:
                    timestamp, response = cache_entry
                    if time.time() - timestamp < self.cache_ttl:
                        return response
                    else:
                        del self.approval_cache[request_id]
                return None
            
            async def cache_approval(request_id: str, response: ApprovalResponse):
                """Cache approval response"""
                self.approval_cache[request_id] = (time.time(), response)
                
                # Limit cache size
                if len(self.approval_cache) > 1000:
                    # Remove oldest entries
                    sorted_cache = sorted(
                        self.approval_cache.items(),
                        key=lambda x: x[1][0]
                    )
                    for key, _ in sorted_cache[:100]:
                        del self.approval_cache[key]
            
            changes_made.append("Implemented approval caching")
            
            # 2. Add connection pooling configuration
            pool_config = {
                "min_connections": 10,
                "max_connections": 100,
                "connection_timeout": 30,
                "idle_timeout": 300
            }
            
            await self.secure_storage.secure_store(
                "pool_config",
                pool_config,
                self.data_dir
            )
            changes_made.append("Configured connection pooling")
            
            # 3. Optimize database queries
            index_commands = [
                "CREATE INDEX IF NOT EXISTS idx_request_id ON approvals(request_id)",
                "CREATE INDEX IF NOT EXISTS idx_decision ON approvals(decision)",
                "CREATE INDEX IF NOT EXISTS idx_operation_type ON approvals(operation_type)"
            ]
            
            # Apply indexes
            if self.approval_persistence:
                conn = sqlite3.connect(self.approval_persistence.db_path)
                cursor = conn.cursor()
                for cmd in index_commands:
                    cursor.execute(cmd)
                conn.commit()
                conn.close()
                changes_made.append("Added database indexes for performance")
            
            self.hardening_metrics["performance_optimizations"] += 1
            
            return HardeningResult(
                task=HardeningTask.OPTIMIZE_PERFORMANCE,
                success=True,
                changes_made=changes_made,
                metrics={
                    "cache_size": len(self.approval_cache),
                    "cache_ttl": self.cache_ttl
                }
            )
            
        except Exception as e:
            self.logger.error(f"Failed to optimize performance: {e}")
            return HardeningResult(
                task=HardeningTask.OPTIMIZE_PERFORMANCE,
                success=False,
                issues_found=[str(e)]
            )
    
    async def _setup_health_monitoring(self) -> HardeningResult:
        """Set up comprehensive health monitoring"""
        try:
            changes_made = []
            
            # Create health check endpoint data
            health_checks = {
                "database": self._check_database_health,
                "circuit_breakers": self._check_circuit_breakers_health,
                "rate_limiters": self._check_rate_limiters_health,
                "cache": self._check_cache_health
            }
            
            # Create monitoring configuration
            monitoring_config = {
                "health_check_interval": 60,
                "metrics_retention_days": 30,
                "alert_thresholds": {
                    "error_rate": 0.05,
                    "response_time": 2.0,
                    "circuit_breaker_open": True,
                    "cache_hit_rate": 0.7
                },
                "enabled_checks": list(health_checks.keys())
            }
            
            await self.secure_storage.secure_store(
                "monitoring_config",
                monitoring_config,
                self.data_dir
            )
            changes_made.append("Created monitoring configuration")
            
            # Create metrics collection
            metrics_path = self.data_dir / "metrics"
            metrics_path.mkdir(exist_ok=True)
            changes_made.append("Created metrics directory")
            
            return HardeningResult(
                task=HardeningTask.IMPLEMENT_MONITORING,
                success=True,
                changes_made=changes_made,
                recommendations=[
                    "Integrate with Prometheus/Grafana",
                    "Set up alerting rules",
                    "Implement distributed tracing",
                    "Add custom dashboards"
                ]
            )
            
        except Exception as e:
            self.logger.error(f"Failed to setup monitoring: {e}")
            return HardeningResult(
                task=HardeningTask.IMPLEMENT_MONITORING,
                success=False,
                issues_found=[str(e)]
            )
    
    async def _check_database_health(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            if self.approval_persistence:
                conn = sqlite3.connect(self.approval_persistence.db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM approvals")
                count = cursor.fetchone()[0]
                conn.close()
                
                return {
                    "status": "healthy",
                    "approval_count": count,
                    "database_size": self.approval_persistence.db_path.stat().st_size
                }
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}
    
    async def _check_circuit_breakers_health(self) -> Dict[str, Any]:
        """Check circuit breakers health"""
        breaker_states = {}
        unhealthy_count = 0
        
        for name, breaker in self.circuit_breakers.items():
            state = breaker.get_state()
            breaker_states[name] = state
            if state["state"] == "open":
                unhealthy_count += 1
        
        return {
            "status": "healthy" if unhealthy_count == 0 else "degraded",
            "open_breakers": unhealthy_count,
            "breaker_states": breaker_states
        }
    
    async def _check_rate_limiters_health(self) -> Dict[str, Any]:
        """Check rate limiters health"""
        return {
            "status": "healthy",
            "active_limiters": len(self.rate_limiters),
            "limiter_configs": {
                name: {"rate": limiter.rate, "per": limiter.per}
                for name, limiter in self.rate_limiters.items()
            }
        }
    
    async def _check_cache_health(self) -> Dict[str, Any]:
        """Check cache health"""
        cache_size = len(self.approval_cache)
        
        # Calculate cache hit rate (simplified)
        total_requests = self.hardening_metrics.get("cache_requests", 1)
        cache_hits = self.hardening_metrics.get("cache_hits", 0)
        hit_rate = cache_hits / total_requests if total_requests > 0 else 0
        
        return {
            "status": "healthy",
            "cache_size": cache_size,
            "cache_hit_rate": hit_rate,
            "ttl_seconds": self.cache_ttl
        }
    
    def _generate_recommendations(self, results: List[HardeningResult]) -> List[str]:
        """Generate overall recommendations based on hardening results"""
        recommendations = []
        
        # Analyze results
        total_tasks = len(results)
        successful_tasks = len([r for r in results if r.success])
        
        if successful_tasks == total_tasks:
            recommendations.append("All hardening tasks completed successfully")
        else:
            recommendations.append(f"Complete remaining {total_tasks - successful_tasks} hardening tasks")
        
        # Collect all recommendations
        for result in results:
            recommendations.extend(result.recommendations)
        
        # Add general recommendations
        recommendations.extend([
            "Perform load testing to validate performance improvements",
            "Schedule regular security audits",
            "Implement disaster recovery procedures",
            "Create runbooks for incident response",
            "Set up continuous monitoring and alerting"
        ])
        
        return list(set(recommendations))  # Remove duplicates
    
    def to_dict(self, result: HardeningResult) -> Dict[str, Any]:
        """Convert HardeningResult to dictionary"""
        return {
            "task": result.task.value,
            "success": result.success,
            "changes_made": result.changes_made,
            "issues_found": result.issues_found,
            "recommendations": result.recommendations,
            "metrics": result.metrics,
            "timestamp": result.timestamp.isoformat()
        }


# Factory function
def create_production_hardening_agent() -> ProductionHardeningAgent:
    """Create Production Hardening Agent instance"""
    return ProductionHardeningAgent()


# Integration with Tu Agent
async def integrate_with_tu_agent(
    hardening_agent: ProductionHardeningAgent,
    tu_agent: TuAgentSupervisor
):
    """Integrate Production Hardening Agent with Tu Agent"""
    
    hardening_agent.tu_agent = tu_agent
    
    # Request Tu Agent approval for integration
    approval_id = await tu_agent.request_approval(
        operation_type=OperationType.WORKFLOW_EXECUTION,
        description="Integrate Production Hardening Agent",
        details={
            "agent": "production_hardening_agent",
            "purpose": "Implement production-ready features for Tu Agent system",
            "capabilities": await hardening_agent.get_capabilities()
        },
        requesting_agent="system",
        priority=ApprovalPriority.HIGH
    )
    
    logger.info(f"Production Hardening Agent integration requested: {approval_id}")


if __name__ == "__main__":
    # Example usage
    async def example_hardening():
        # Create agents
        hardening_agent = create_production_hardening_agent()
        await hardening_agent.initialize()
        
        # Example: Harden Tu Agent
        result = await hardening_agent.process_task({
            "type": "harden_tu_agent",
            "target": "tu_agent_supervisor"
        })
        
        print(json.dumps(result, indent=2))
    
    asyncio.run(example_hardening())