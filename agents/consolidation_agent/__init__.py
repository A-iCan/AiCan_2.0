"""
H62 Agent Consolidation System

Unifies fragmented agent architecture following industry best practices:
- Microsoft Agent Framework (unified runtime)
- Meta's modular agent patterns
- Google's Bazel organization principles
"""

__version__ = "0.1.0"

from .consolidation_agent import AgentConsolidationSystem
from .tools.directory_analyzer import DirectoryFragmentationAnalyzer
from .tools.registry_builder import UnifiedAgentRegistry

__all__ = [
    "AgentConsolidationSystem",
    "DirectoryFragmentationAnalyzer",
    "UnifiedAgentRegistry",
]
