"""
Production Code Agent - Stub for backward compatibility.
Re-exports from DevAge location.
"""

import sys
from pathlib import Path

# Add DevAge path
devage_path = Path(__file__).parent.parent.parent / "DevAge"
sys.path.insert(0, str(devage_path))

# Import and re-export from DevAge location
from DevAge.aican.agents.production_code_agent import (  # noqa: E402
    ProductionCodeAgent,
    SecurityIssue,
    PerformanceIssue,
    SecurityConfig,
    SecurityAnalyzer,
    ASTAnalyzer,
    PerformanceAnalyzer,
    IntelligentDocGenerator,
    SafeRefactorer,
)

__all__ = [
    "ProductionCodeAgent",
    "SecurityIssue",
    "PerformanceIssue",
    "SecurityConfig",
    "SecurityAnalyzer",
    "ASTAnalyzer",
    "PerformanceAnalyzer",
    "IntelligentDocGenerator",
    "SafeRefactorer",
]
