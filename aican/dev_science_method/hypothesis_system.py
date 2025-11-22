"""Hypothesis System - H0M Framework (Hypothesis-Outcome-Measurement)

Define testable hypotheses with clear success criteria and measurement plans.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class HypothesisState(str, Enum):
    """Hypothesis lifecycle states"""
    DRAFT = "draft"
    PROPOSED = "proposed"
    APPROVED = "approved"
    TESTING = "testing"
    VALIDATED = "validated"
    INTEGRATED = "integrated"
    ARCHIVED = "archived"


@dataclass
class Hypothesis:
    """Testable hypothesis with H0M framework"""
    
    hypothesis_id: str
    title: str
    description: str
    hypothesis_statement: str  # "If X, then Y"
    
    # Measurement plan
    success_criteria: str  # How to measure success
    sample_size: int = 30  # Minimum n for statistical validity
    significance_level: float = 0.05  # p < 0.05
    
    # Tracking
    state: HypothesisState = HypothesisState.DRAFT
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    validated_at: Optional[str] = None
    
    # Results
    measurements: Dict[str, Any] = field(default_factory=dict)
    outcome: Optional[str] = None  # "validated", "refuted", "inconclusive"
    confidence: Optional[float] = None  # 0-1
    
    def validate_hypothesis(self) -> bool:
        """Check if hypothesis is well-formed"""
        if not self.hypothesis_statement:
            logger.error("Hypothesis statement required")
            return False
        if not self.success_criteria:
            logger.error("Success criteria required")
            return False
        return True
    
    def record_measurement(self, key: str, value: Any) -> None:
        """Record a measurement"""
        self.measurements[key] = value
    
    def is_validated(self) -> bool:
        """Check if hypothesis has sufficient evidence"""
        return (
            len(self.measurements) >= self.sample_size and
            self.outcome is not None
        )


class HypothesisSystem:
    """Manage hypothesis lifecycle"""
    
    def __init__(self):
        self.hypotheses: Dict[str, Hypothesis] = {}
    
    def create_hypothesis(
        self,
        hypothesis_id: str,
        title: str,
        description: str,
        hypothesis_statement: str,
        success_criteria: str,
        sample_size: int = 30
    ) -> Hypothesis:
        """Create new hypothesis"""
        hypothesis = Hypothesis(
            hypothesis_id=hypothesis_id,
            title=title,
            description=description,
            hypothesis_statement=hypothesis_statement,
            success_criteria=success_criteria,
            sample_size=sample_size,
        )
        
        if not hypothesis.validate_hypothesis():
            raise ValueError("Invalid hypothesis")
        
        self.hypotheses[hypothesis_id] = hypothesis
        logger.info(f"Created hypothesis: {hypothesis_id}")
        return hypothesis
    
    def get_hypothesis(self, hypothesis_id: str) -> Optional[Hypothesis]:
        """Get hypothesis by ID"""
        return self.hypotheses.get(hypothesis_id)
    
    def update_state(self, hypothesis_id: str, new_state: HypothesisState) -> bool:
        """Update hypothesis state"""
        if hypothesis_id not in self.hypotheses:
            return False
        
        self.hypotheses[hypothesis_id].state = new_state
        
        if new_state == HypothesisState.VALIDATED:
            self.hypotheses[hypothesis_id].validated_at = datetime.now(timezone.utc).isoformat()
        
        logger.info(f"Updated {hypothesis_id} state to {new_state}")
        return True
