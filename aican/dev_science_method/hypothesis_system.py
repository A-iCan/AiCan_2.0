"""Hypothesis Generation and Validation System

Uses H0M (Hypothesis-Outcome-Measurement) framework to generate and validate
testable hypotheses for rapid experimentation.
"""

import json
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum


class HypothesisStatus(Enum):
    """Status of a hypothesis in its lifecycle"""
    DRAFT = "draft"  # Initial creation
    PROPOSED = "proposed"  # Ready for review
    APPROVED = "approved"  # Approved for testing
    TESTING = "testing"  # Currently being tested
    VALIDATED = "validated"  # Test results confirm hypothesis
    REJECTED = "rejected"  # Test results reject hypothesis
    INTEGRATED = "integrated"  # Validated and integrated to production
    ARCHIVED = "archived"  # Old hypothesis


@dataclass
class Hypothesis:
    """Testable hypothesis using H0M framework"""

    # Identity
    hypothesis_id: str  # UUID
    name: str  # Human-readable name
    description: str  # Full description

    # H0M Framework
    h0m_statement: str  # "If X, then Y" statement
    success_criteria: Dict[str, Any]  # Measurable outcomes (target values)
    measurement_plan: Dict[str, Any]  # How to measure outcomes

    # Metadata
    domain: str  # Category (agent, workflow, optimization, etc.)
    priority: str  # P0, P1, P2, P3
    status: HypothesisStatus = HypothesisStatus.DRAFT

    # Timeline
    created_at: str = None
    estimated_duration_hours: float = 1.0

    # Resources
    owner: str = "CC"  # Who is responsible
    tags: List[str] = None

    # Results (filled after testing)
    actual_results: Optional[Dict[str, Any]] = None
    validation_score: Optional[float] = None  # 0.0 to 1.0
    test_error: Optional[str] = None

    def __post_init__(self):
        if self.hypothesis_id is None:
            self.hypothesis_id = str(uuid.uuid4())
        if self.created_at is None:
            self.created_at = datetime.utcnow().isoformat()
        if self.tags is None:
            self.tags = []

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization"""
        d = asdict(self)
        d['status'] = self.status.value
        return d

    def matches_filter(self, domain: str = None, priority: str = None,
                       status: str = None) -> bool:
        """Check if hypothesis matches filter criteria"""
        if domain and self.domain != domain:
            return False
        if priority and self.priority != priority:
            return False
        if status and self.status.value != status:
            return False
        return True


class HypothesisGenerator:
    """Generates testable hypotheses using H0M framework"""

    def __init__(self):
        self.hypotheses: Dict[str, Hypothesis] = {}
        self.generation_log: List[Dict] = []

    def create_hypothesis(
        self,
        name: str,
        description: str,
        h0m_statement: str,
        success_criteria: Dict[str, Any],
        measurement_plan: Dict[str, Any],
        domain: str = "general",
        priority: str = "P2",
        owner: str = "CC",
        tags: List[str] = None,
        estimated_duration_hours: float = 1.0
    ) -> Hypothesis:
        """Create a new hypothesis"""

        hypothesis = Hypothesis(
            hypothesis_id=None,
            name=name,
            description=description,
            h0m_statement=h0m_statement,
            success_criteria=success_criteria,
            measurement_plan=measurement_plan,
            domain=domain,
            priority=priority,
            owner=owner,
            tags=tags or [],
            estimated_duration_hours=estimated_duration_hours,
            status=HypothesisStatus.DRAFT
        )

        self.hypotheses[hypothesis.hypothesis_id] = hypothesis

        self.generation_log.append({
            "timestamp": datetime.utcnow().isoformat(),
            "action": "create",
            "hypothesis_id": hypothesis.hypothesis_id,
            "name": name
        })

        return hypothesis

    def propose_hypothesis(self, hypothesis_id: str) -> Hypothesis:
        """Move hypothesis from DRAFT to PROPOSED"""
        if hypothesis_id not in self.hypotheses:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        h = self.hypotheses[hypothesis_id]
        h.status = HypothesisStatus.PROPOSED

        self.generation_log.append({
            "timestamp": datetime.utcnow().isoformat(),
            "action": "propose",
            "hypothesis_id": hypothesis_id
        })

        return h

    def approve_hypothesis(self, hypothesis_id: str) -> Hypothesis:
        """Move hypothesis from PROPOSED to APPROVED"""
        if hypothesis_id not in self.hypotheses:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        h = self.hypotheses[hypothesis_id]
        if h.status != HypothesisStatus.PROPOSED:
            raise ValueError(f"Can only approve PROPOSED hypotheses, got {h.status.value}")

        h.status = HypothesisStatus.APPROVED

        self.generation_log.append({
            "timestamp": datetime.utcnow().isoformat(),
            "action": "approve",
            "hypothesis_id": hypothesis_id
        })

        return h

    def start_testing(self, hypothesis_id: str) -> Hypothesis:
        """Move hypothesis from APPROVED to TESTING"""
        if hypothesis_id not in self.hypotheses:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        h = self.hypotheses[hypothesis_id]
        h.status = HypothesisStatus.TESTING

        return h

    def validate_hypothesis(
        self,
        hypothesis_id: str,
        actual_results: Dict[str, Any],
        validation_score: float
    ) -> Hypothesis:
        """Record test results and validate hypothesis"""
        if hypothesis_id not in self.hypotheses:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        h = self.hypotheses[hypothesis_id]
        h.actual_results = actual_results
        h.validation_score = validation_score

        # Determine if validated or rejected based on score
        if validation_score >= 0.7:  # 70% threshold
            h.status = HypothesisStatus.VALIDATED
        else:
            h.status = HypothesisStatus.REJECTED

        self.generation_log.append({
            "timestamp": datetime.utcnow().isoformat(),
            "action": "validate",
            "hypothesis_id": hypothesis_id,
            "score": validation_score,
            "status": h.status.value
        })

        return h

    def get_hypothesis(self, hypothesis_id: str) -> Optional[Hypothesis]:
        """Get hypothesis by ID"""
        return self.hypotheses.get(hypothesis_id)

    def list_hypotheses(
        self,
        domain: str = None,
        priority: str = None,
        status: str = None
    ) -> List[Hypothesis]:
        """List hypotheses with optional filtering"""
        results = []
        for h in self.hypotheses.values():
            if h.matches_filter(domain=domain, priority=priority, status=status):
                results.append(h)
        return results

    def get_validated_hypotheses(self) -> List[Hypothesis]:
        """Get all validated hypotheses ready for integration"""
        return [h for h in self.hypotheses.values()
                if h.status == HypothesisStatus.VALIDATED]

    def get_rejected_hypotheses(self) -> List[Hypothesis]:
        """Get all rejected hypotheses for pruning"""
        return [h for h in self.hypotheses.values()
                if h.status == HypothesisStatus.REJECTED]

    def archive_hypothesis(self, hypothesis_id: str) -> Hypothesis:
        """Archive hypothesis (completed or obsolete)"""
        if hypothesis_id not in self.hypotheses:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        h = self.hypotheses[hypothesis_id]
        h.status = HypothesisStatus.ARCHIVED

        return h

    def export_hypotheses(self) -> Dict[str, Any]:
        """Export all hypotheses and log"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_hypotheses": len(self.hypotheses),
            "by_status": {
                status.value: len([h for h in self.hypotheses.values()
                                  if h.status == status])
                for status in HypothesisStatus
            },
            "validated_count": len(self.get_validated_hypotheses()),
            "rejected_count": len(self.get_rejected_hypotheses()),
            "hypotheses": [h.to_dict() for h in self.hypotheses.values()],
            "generation_log": self.generation_log
        }


class HypothesisValidator:
    """Validates hypothesis formulation using H0M framework"""

    @staticmethod
    def validate_h0m_statement(statement: str) -> tuple[bool, str]:
        """Validate H0M statement format: 'If X, then Y'"""
        if "if" not in statement.lower():
            return False, "Missing 'If' part - should be 'If X, then Y'"
        if "then" not in statement.lower():
            return False, "Missing 'then' part - should be 'If X, then Y'"
        return True, "Valid H0M statement"

    @staticmethod
    def validate_success_criteria(criteria: Dict[str, Any]) -> tuple[bool, str]:
        """Validate success criteria are measurable"""
        if not criteria:
            return False, "Success criteria cannot be empty"

        for key, value in criteria.items():
            if not isinstance(value, (int, float, str, bool)):
                return False, f"Criteria '{key}' has non-measurable value: {value}"

        return True, "Valid success criteria"

    @staticmethod
    def validate_measurement_plan(plan: Dict[str, Any]) -> tuple[bool, str]:
        """Validate measurement plan is specified"""
        if not plan:
            return False, "Measurement plan cannot be empty"

        required_keys = ["method", "frequency", "duration"]
        for key in required_keys:
            if key not in plan:
                return False, f"Missing required field: {key}"

        return True, "Valid measurement plan"

    @staticmethod
    def validate_hypothesis(hypothesis: Hypothesis) -> tuple[bool, List[str]]:
        """Validate complete hypothesis"""
        errors = []

        # Validate H0M statement
        valid, msg = HypothesisValidator.validate_h0m_statement(
            hypothesis.h0m_statement
        )
        if not valid:
            errors.append(msg)

        # Validate success criteria
        valid, msg = HypothesisValidator.validate_success_criteria(
            hypothesis.success_criteria
        )
        if not valid:
            errors.append(msg)

        # Validate measurement plan
        valid, msg = HypothesisValidator.validate_measurement_plan(
            hypothesis.measurement_plan
        )
        if not valid:
            errors.append(msg)

        return len(errors) == 0, errors
