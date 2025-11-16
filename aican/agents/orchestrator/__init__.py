"""
AiCan Orchestrator Package

Central coordination layer for multi-agent workflows across DevApp, Platform, and DevAge.
"""

from aican.agents.orchestrator.cg_coordination_agent import (
    CGCoordinationAgent,
    BusMessageV3,
    CoordinationResult,
    bus_message_from_dict,
)

__all__ = [
    "CGCoordinationAgent",
    "BusMessageV3",
    "CoordinationResult",
    "bus_message_from_dict",
]
