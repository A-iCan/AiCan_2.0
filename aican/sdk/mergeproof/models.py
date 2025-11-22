"""MergeProof SDK Data Models"""

from enum import Enum
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime


class CodeLanguage(str, Enum):
    """Supported programming languages"""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    CSHARP = "csharp"
    CPP = "cpp"
    RUST = "rust"
    GO = "go"
    RUBY = "ruby"


@dataclass
class EvaluationRequest:
    """Request model for code evaluation"""
    code: str
    language: CodeLanguage
    criteria: Optional[List[str]] = None
    context: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "language": self.language.value if isinstance(self.language, CodeLanguage) else self.language,
            "criteria": self.criteria,
            "context": self.context,
        }


@dataclass
class EvaluationResult:
    """Response model for code evaluation"""
    evaluation_id: str
    code: str
    language: str
    overall_score: float
    metrics: Dict[str, float]
    issues: List[Dict[str, Any]]
    recommendations: List[str]
    timestamp: datetime

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EvaluationResult":
        return cls(
            evaluation_id=data.get("evaluation_id"),
            code=data.get("code"),
            language=data.get("language"),
            overall_score=float(data.get("overall_score", 0)),
            metrics=data.get("metrics", {}),
            issues=data.get("issues", []),
            recommendations=data.get("recommendations", []),
            timestamp=datetime.fromisoformat(data.get("timestamp", datetime.now().isoformat())),
        )


class MergeProofException(Exception):
    """Base exception for MergeProof SDK"""
    pass


class AuthenticationError(MergeProofException):
    """Authentication failed"""
    pass


class ValidationError(MergeProofException):
    """Input validation failed"""
    pass


class APIError(MergeProofException):
    """API request failed"""
    pass
