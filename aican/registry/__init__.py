"""
AiCan 2.0 Registry Module

This module provides agent registration and discovery services.
"""

from .agent_registry import AgentRegistry, AgentRegistration, AgentCapability, AgentState

__all__ = [
    'AgentRegistry',
    'AgentRegistration', 
    'AgentCapability',
    'AgentState'
]