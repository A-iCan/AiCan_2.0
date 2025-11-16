"""
BXS (Binh Xập Xám) Agent Module

Provides Python integration with the BXS TypeScript API,
following AWS GameLift + Meta Pluribus best practices.
"""

from .bxs_agent import BXSAgent, BXSConfig, HandEvaluation, HealthStatus

__all__ = ["BXSAgent", "BXSConfig", "HandEvaluation", "HealthStatus"]
