"""Resilience Patterns for Multi-Agent Systems.

Implements production-grade resilience patterns based on industry best practices.

Based on:
- AWS Bedrock fault tolerance best practices
- Google Vertex AI error handling patterns
- Microsoft Copilot Studio resilience patterns

Reference: ENTERPRISE_AI_ASSESSMENT_2025.md § 3.1 Priority 3
"""

from aican.patterns.circuit_breaker import CircuitBreaker, CircuitState, CircuitOpenError

__all__ = ["CircuitBreaker", "CircuitState", "CircuitOpenError"]
