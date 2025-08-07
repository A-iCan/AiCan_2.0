"""Email module for SOLID compliant email services."""

from .solid_services import (
    EmailAnalyzer,
    EmailCategorizer,
    EmailResponseGenerator,
    EmailSecurityScanner,
    SOLIDEmailProcessor,
    EmailCategory,
    Priority,
    EmailAnalysisResult,
)

__all__ = [
    "EmailAnalyzer",
    "EmailCategorizer", 
    "EmailResponseGenerator",
    "EmailSecurityScanner",
    "SOLIDEmailProcessor",
    "EmailCategory",
    "Priority",
    "EmailAnalysisResult",
]