<<<<<<< HEAD
"""
BXS (Binh Xập Xám) Agent Module

Provides Python integration with the BXS TypeScript API,
following AWS GameLift + Meta Pluribus best practices.
"""

from .bxs_agent import BXSAgent, BXSConfig, HandEvaluation, HealthStatus

__all__ = ["BXSAgent", "BXSConfig", "HandEvaluation", "HealthStatus"]
=======
"""BXS (Binh Xap Xam) Engine integration for AiCan.

This module provides Python wrappers for the TypeScript-based BXS engine,
enabling AiCan agents to leverage optimal poker hand arrangement capabilities.
"""

from .bxs_agent import BXSAgent, BXSConfig, BXSAnalysisRequest, BXSAnalysisResponse

__all__ = [
    'BXSAgent',
    'BXSConfig',
    'BXSAnalysisRequest',
    'BXSAnalysisResponse',
]
>>>>>>> 5f5af4b36 (feat(P0/BXS): Python agent integration, dependency hardening, and deployment docs)
