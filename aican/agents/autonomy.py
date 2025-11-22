"""
Agent Autonomy Classification System

Purpose: Classify agents by autonomy level and role to enable safe, data-driven
autonomous development loops for MergeProof.

Design:
    - AutonomyLevel: disabled, supervised, auto
    - AgentRole: devlab, monetization, ops
    - AgentMeta: per-agent metadata (readiness, cost, runtime limits)
    - AGENT_REGISTRY: centralized registry enforcing autonomy constraints

Usage:
    from aican.agents.autonomy import (
        AutonomyLevel, AgentRole, AgentMeta, register_agent, get_allowed_devlab_agents
    )

    register_agent(
        key="claude_coder",
        cls=ClaudeCoderAgent,
        role=AgentRole.DEVLAB,
        autonomy=AutonomyLevel.AUTO,
        max_cost_usd=3.0,
        max_runtime_s=600,
        readiness_score=0.82,
        description="Code generation and refactoring agent"
    )
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional, Type

from aican.agents.base_agent import BaseAgent


class AutonomyLevel(str, Enum):
    """Autonomy level for agent execution."""

    DISABLED = "disabled"  # Cannot be called in any automated loop
    SUPERVISED = "supervised"  # Can propose changes, requires human approval
    AUTO = "auto"  # Allowed to run unattended within guardrails


class AgentRole(str, Enum):
    """Role classification for agents."""

    DEVLAB = "devlab"  # Code, tests, docs (MergeProof core)
    MONETIZATION = "monetization"  # Outbound, CRM, pricing, content
    OPS = "ops"  # CI, infra, observability, experiment pruning


@dataclass
class AgentMeta:
    """
    Metadata for an agent in the autonomy system.

    Fields:
        key: Unique identifier for the agent
        cls: Agent class (BaseAgent subclass)
        role: Agent role (DEVLAB, MONETIZATION, OPS)
        autonomy: Autonomy level (DISABLED, SUPERVISED, AUTO)
        max_cost_usd: Maximum cost per invocation (USD)
        max_runtime_s: Maximum runtime per invocation (seconds)
        readiness_score: Readiness score from TAA/KIO assessments (0.0-1.0)
        description: Human-readable description
        notes: Additional notes or warnings
    """

    key: str
    cls: Type[BaseAgent]
    role: AgentRole
    autonomy: AutonomyLevel
    max_cost_usd: float = 1.0
    max_runtime_s: int = 300
    readiness_score: float = 0.0
    description: str = ""
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "key": self.key,
            "role": self.role.value,
            "autonomy": self.autonomy.value,
            "max_cost_usd": self.max_cost_usd,
            "max_runtime_s": self.max_runtime_s,
            "readiness_score": self.readiness_score,
            "description": self.description,
            "notes": self.notes,
        }


# Global agent registry
AGENT_REGISTRY: Dict[str, AgentMeta] = {}


def register_agent(
    key: str,
    cls: Type[BaseAgent],
    role: AgentRole,
    autonomy: AutonomyLevel,
    *,
    max_cost_usd: float = 1.0,
    max_runtime_s: int = 300,
    readiness_score: float = 0.0,
    description: str = "",
    notes: str = "",
) -> None:
    """
    Register an agent in the autonomy system.

    Args:
        key: Unique identifier for the agent
        cls: Agent class (must be BaseAgent subclass)
        role: Agent role
        autonomy: Autonomy level
        max_cost_usd: Maximum cost per invocation (USD)
        max_runtime_s: Maximum runtime per invocation (seconds)
        readiness_score: Readiness score from assessments (0.0-1.0)
        description: Human-readable description
        notes: Additional notes or warnings

    Raises:
        ValueError: If agent key already registered or invalid parameters
    """
    if key in AGENT_REGISTRY:
        raise ValueError(f"Agent '{key}' already registered in AGENT_REGISTRY")

    if not issubclass(cls, BaseAgent):
        raise ValueError(f"Agent class must be BaseAgent subclass, got {cls}")

    if readiness_score < 0.0 or readiness_score > 1.0:
        raise ValueError(f"readiness_score must be in [0.0, 1.0], got {readiness_score}")

    AGENT_REGISTRY[key] = AgentMeta(
        key=key,
        cls=cls,
        role=role,
        autonomy=autonomy,
        max_cost_usd=max_cost_usd,
        max_runtime_s=max_runtime_s,
        readiness_score=readiness_score,
        description=description,
        notes=notes,
    )


def get_agent_meta(key: str) -> Optional[AgentMeta]:
    """Get agent metadata by key."""
    return AGENT_REGISTRY.get(key)


def get_allowed_devlab_agents(
    min_readiness: float = 0.5,
    min_autonomy: AutonomyLevel = AutonomyLevel.SUPERVISED,
) -> Dict[str, AgentMeta]:
    """
    Get agents allowed for DevLab MergeProof automation.

    Args:
        min_readiness: Minimum readiness score (default: 0.5)
        min_autonomy: Minimum autonomy level (default: SUPERVISED)

    Returns:
        Dictionary of allowed agents keyed by agent key
    """
    allowed = {}

    autonomy_levels = {
        AutonomyLevel.DISABLED: 0,
        AutonomyLevel.SUPERVISED: 1,
        AutonomyLevel.AUTO: 2,
    }

    min_autonomy_level = autonomy_levels.get(min_autonomy, 1)

    for key, meta in AGENT_REGISTRY.items():
        if meta.role != AgentRole.DEVLAB:
            continue

        if meta.readiness_score < min_readiness:
            continue

        agent_autonomy_level = autonomy_levels.get(meta.autonomy, 0)
        if agent_autonomy_level < min_autonomy_level:
            continue

        allowed[key] = meta

    return allowed


def get_allowed_monetization_agents(
    min_readiness: float = 0.5,
    min_autonomy: AutonomyLevel = AutonomyLevel.SUPERVISED,
) -> Dict[str, AgentMeta]:
    """
    Get agents allowed for monetization automation (supervised only).

    Args:
        min_readiness: Minimum readiness score (default: 0.5)
        min_autonomy: Minimum autonomy level (default: SUPERVISED - more conservative)

    Returns:
        Dictionary of allowed agents keyed by agent key
    """
    allowed = {}

    autonomy_levels = {
        AutonomyLevel.DISABLED: 0,
        AutonomyLevel.SUPERVISED: 1,
        AutonomyLevel.AUTO: 2,
    }

    min_autonomy_level = autonomy_levels.get(min_autonomy, 1)

    for key, meta in AGENT_REGISTRY.items():
        if meta.role != AgentRole.MONETIZATION:
            continue

        if meta.readiness_score < min_readiness:
            continue

        agent_autonomy_level = autonomy_levels.get(meta.autonomy, 0)
        if agent_autonomy_level < min_autonomy_level:
            continue

        # Monetization agents should be supervised by default
        # Only allow AUTO if explicitly enabled and readiness > 0.8
        if meta.autonomy == AutonomyLevel.AUTO and meta.readiness_score < 0.8:
            continue

        allowed[key] = meta

    return allowed


def get_allowed_ops_agents(
    min_readiness: float = 0.5,
    min_autonomy: AutonomyLevel = AutonomyLevel.SUPERVISED,
) -> Dict[str, AgentMeta]:
    """
    Get agents allowed for ops automation.

    Args:
        min_readiness: Minimum readiness score (default: 0.5)
        min_autonomy: Minimum autonomy level (default: SUPERVISED)

    Returns:
        Dictionary of allowed agents keyed by agent key
    """
    allowed = {}

    autonomy_levels = {
        AutonomyLevel.DISABLED: 0,
        AutonomyLevel.SUPERVISED: 1,
        AutonomyLevel.AUTO: 2,
    }

    min_autonomy_level = autonomy_levels.get(min_autonomy, 1)

    for key, meta in AGENT_REGISTRY.items():
        if meta.role != AgentRole.OPS:
            continue

        if meta.readiness_score < min_readiness:
            continue

        agent_autonomy_level = autonomy_levels.get(meta.autonomy, 0)
        if agent_autonomy_level < min_autonomy_level:
            continue

        allowed[key] = meta

    return allowed


def list_registered_agents() -> Dict[str, AgentMeta]:
    """List all registered agents."""
    return dict(AGENT_REGISTRY)

