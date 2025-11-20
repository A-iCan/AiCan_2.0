"""
ADSM Orchestrator Agent v1

Single control point for managing 600+ CC sessions and enforcing
the AiCan Development Scientific Method (ADSM) framework.

Authority: GG (Lead Strategist)
Correlation ID: gg-20251115-orchestrator-launch
"""

from .main import (
    AdsmOrchestrator,
    BusCoordinator,
    SessionPool,
    TaskDispatcher,
    GuardrailEnforcer,
    HypothesisState,
    SessionResource,
)

__version__ = "1.0"
__author__ = "GG (Lead Strategist)"
__all__ = [
    "AdsmOrchestrator",
    "BusCoordinator",
    "SessionPool",
    "TaskDispatcher",
    "GuardrailEnforcer",
    "HypothesisState",
    "SessionResource",
]
