"""
Agent Scaler Package (H68): Horizontal scaling infrastructure for H59/H60 agents.

Implements production-grade scaling patterns from:
- Azure: Round-robin pool management
- AWS Bedrock: Exponential backoff throttling
- Google Vertex AI: Auto-scaling with queue depth
- Salesforce AgentForce: Circuit breaker failover
"""

from .agent_pool_manager import AgentPoolManager
from .auto_scaler import AutoScaler
from .circuit_breaker import CircuitBreaker

__all__ = ["AgentPoolManager", "AutoScaler", "CircuitBreaker"]
