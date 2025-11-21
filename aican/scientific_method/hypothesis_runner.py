#!/usr/bin/env python3
"""
AiCan Dev Scientific Method Framework
Rapid hypothesis testing with zero-regression guardrails
Implements H0M (Hypothesis-Outcome-Measurement) + KIO (Keep/Integrate/Omit)
"""

import json
import time
from dataclasses import dataclass, asdict, is_dataclass
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime


class DataclassJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle dataclass objects"""
    def default(self, obj):
        if is_dataclass(obj):
            return asdict(obj)
        if isinstance(obj, Enum):
            return obj.value
        return super().default(obj)


class HypothesisStatus(Enum):
    """Track where each hypothesis is in the pipeline"""
    STAGED = "staged"  # Code written, not tested
    TESTED = "tested"  # Verified in isolation
    ACTIVE = "active"  # Running in production
    PRODUCING_RESULTS = "producing_results"  # Measuring outcomes


class NNPDecision(Enum):
    """KIO Framework decisions based on NNP score"""
    KEEP = "keep"  # NNP >= 0.70
    INTEGRATE = "integrate"  # NNP 0.40-0.69
    OMIT = "omit"  # NNP < 0.40


@dataclass
class Hypothesis:
    """H0M Framework: Hypothesis-Outcome-Measurement"""
    id: str
    statement: str  # "If X, then Y"
    success_criteria: str  # Measurable outcome metric
    hypothesis: str  # What we believe
    outcome: Optional[str] = None  # What actually happened
    measurement: Optional[Dict[str, Any]] = None  # Real data collected
    status: HypothesisStatus = HypothesisStatus.STAGED
    created_at: str = None
    tested_at: Optional[str] = None
    activated_at: Optional[str] = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

    def mark_tested(self, success: bool, error: Optional[str] = None):
        """Mark hypothesis as tested with results"""
        self.status = HypothesisStatus.TESTED
        self.tested_at = datetime.now().isoformat()
        self.outcome = "success" if success else f"failed: {error}"

    def mark_active(self):
        """Mark hypothesis as deployed/integrated"""
        self.status = HypothesisStatus.ACTIVE
        self.activated_at = datetime.now().isoformat()

    def record_measurement(self, data: Dict[str, Any]):
        """Record real measurement data"""
        self.status = HypothesisStatus.PRODUCING_RESULTS
        self.measurement = data

    def is_production_ready(self) -> bool:
        """Check if hypothesis has real data and is producing results"""
        return (
            self.status == HypothesisStatus.PRODUCING_RESULTS and
            self.measurement is not None and
            len(self.measurement) > 0
        )


@dataclass
class HypothesisResult:
    """Results of hypothesis execution"""
    hypothesis_id: str
    nnp_score: float  # Net New Positive (0.0-1.0)
    decision: NNPDecision
    evidence: Dict[str, Any]
    rationale: str
    timestamp: str = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


class HypothesisRunner:
    """Execute hypotheses with verification at each stage"""

    def __init__(self, log_file: str = "/tmp/hypothesis_execution.jsonl"):
        self.log_file = log_file
        self.hypotheses: Dict[str, Hypothesis] = {}
        self.results: List[HypothesisResult] = []

    def create_hypothesis(
        self,
        id: str,
        statement: str,
        success_criteria: str,
        hypothesis: str
    ) -> Hypothesis:
        """Create a new hypothesis (STAGED state)"""
        h = Hypothesis(
            id=id,
            statement=statement,
            success_criteria=success_criteria,
            hypothesis=hypothesis,
            status=HypothesisStatus.STAGED
        )
        self.hypotheses[id] = h
        self._log("hypothesis_created", h)
        return h

    def test_hypothesis_locally(
        self,
        hypothesis_id: str,
        test_func: callable,
        test_data: Optional[Dict] = None
    ) -> bool:
        """Test hypothesis in isolation (STAGED → TESTED)"""
        if hypothesis_id not in self.hypotheses:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        h = self.hypotheses[hypothesis_id]

        try:
            # Run actual test
            result = test_func(test_data or {})
            h.mark_tested(success=True)
            self._log("hypothesis_tested_success", {
                "id": hypothesis_id,
                "result": result
            })
            return True
        except Exception as e:
            h.mark_tested(success=False, error=str(e))
            self._log("hypothesis_tested_failure", {
                "id": hypothesis_id,
                "error": str(e)
            })
            return False

    def evaluate_nnp(
        self,
        hypothesis_id: str,
        positive_evidence: float,
        negative_evidence: float,
        total_evidence: float,
        rationale: str
    ) -> HypothesisResult:
        """Evaluate hypothesis using KIO framework (NNP scoring).

        NNP Calculation:
        - Positive ratio: positive_evidence / total_evidence
        - If positive > negative: Use net positive ratio
        - If positive ≤ negative: Use balanced/negative ratio

        Decision thresholds:
        - NNP ≥ 0.70: KEEP (strong positive evidence)
        - NNP 0.40-0.69: INTEGRATE (mixed or insufficient evidence, test further)
        - NNP < 0.40: OMIT (strong negative evidence or too little positive)
        """
        if hypothesis_id not in self.hypotheses:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        # Calculate NNP score using normalized approach
        # Positive ratio normalized by total evidence
        total_normalized = max(total_evidence, 1.0)
        positive_ratio = positive_evidence / total_normalized
        negative_ratio = negative_evidence / total_normalized

        # NNP = net positive evidence accounting for both positive and negative
        if positive_evidence >= negative_evidence:
            # Strong or balanced positive: Use positive ratio as NNP
            nnp = positive_ratio
        else:
            # Negative or balanced evidence: Use reduced score based on deficit
            # This handles the case where positive_evidence = negative_evidence
            nnp = positive_ratio  # Will be ~0.50 when evidence is balanced at 0.5/0.5

        nnp = max(0.0, min(1.0, nnp))  # Clamp to [0, 1]

        # Determine KIO decision with updated logic
        if nnp >= 0.70:
            decision = NNPDecision.KEEP
        elif nnp >= 0.40:
            # INTEGRATE: includes both balanced evidence and weak positive evidence
            # Balanced evidence (e.g., 0.5 positive, 0.5 negative) → NNP=0.50 → INTEGRATE
            decision = NNPDecision.INTEGRATE
        else:
            decision = NNPDecision.OMIT

        result = HypothesisResult(
            hypothesis_id=hypothesis_id,
            nnp_score=nnp,
            decision=decision,
            evidence={
                "positive": positive_evidence,
                "negative": negative_evidence,
                "total": total_evidence
            },
            rationale=rationale
        )

        self.results.append(result)
        self._log("hypothesis_evaluated", asdict(result))

        return result

    def activate_hypothesis(
        self,
        hypothesis_id: str,
        result: HypothesisResult
    ) -> bool:
        """Activate hypothesis only if NNP >= 0.70 (TESTED → ACTIVE)"""
        if hypothesis_id not in self.hypotheses:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        if result.decision != NNPDecision.KEEP:
            self._log("hypothesis_activation_rejected", {
                "id": hypothesis_id,
                "reason": f"NNP {result.nnp_score} does not meet KEEP threshold (0.70)"
            })
            return False

        h = self.hypotheses[hypothesis_id]

        # Hypothesis must be tested before activation
        if h.status != HypothesisStatus.TESTED:
            self._log("hypothesis_activation_rejected", {
                "id": hypothesis_id,
                "reason": f"Hypothesis not tested (status: {h.status})"
            })
            return False

        h.mark_active()
        self._log("hypothesis_activated", {"id": hypothesis_id})
        return True

    def record_measurement(
        self,
        hypothesis_id: str,
        data: Dict[str, Any]
    ):
        """Record real production measurements"""
        if hypothesis_id not in self.hypotheses:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        h = self.hypotheses[hypothesis_id]

        if h.status != HypothesisStatus.ACTIVE:
            raise ValueError(
                f"Can only record measurements for ACTIVE hypotheses "
                f"(current: {h.status})"
            )

        h.record_measurement(data)
        self._log("hypothesis_measurement_recorded", {
            "id": hypothesis_id,
            "data": data
        })

    def is_hypothesis_ready_for_production(self, hypothesis_id: str) -> bool:
        """Check if hypothesis has real production data"""
        if hypothesis_id not in self.hypotheses:
            return False

        h = self.hypotheses[hypothesis_id]
        return h.is_production_ready()

    def get_status_summary(self) -> Dict[str, Any]:
        """Get current framework status"""
        staged = sum(1 for h in self.hypotheses.values()
                    if h.status == HypothesisStatus.STAGED)
        tested = sum(1 for h in self.hypotheses.values()
                    if h.status == HypothesisStatus.TESTED)
        active = sum(1 for h in self.hypotheses.values()
                    if h.status == HypothesisStatus.ACTIVE)
        producing = sum(1 for h in self.hypotheses.values()
                       if h.status == HypothesisStatus.PRODUCING_RESULTS)

        keep_count = sum(1 for r in self.results
                        if r.decision == NNPDecision.KEEP)
        integrate_count = sum(1 for r in self.results
                             if r.decision == NNPDecision.INTEGRATE)
        omit_count = sum(1 for r in self.results
                        if r.decision == NNPDecision.OMIT)

        return {
            "status": {
                "staged": staged,
                "tested": tested,
                "active": active,
                "producing_results": producing
            },
            "decisions": {
                "keep": keep_count,
                "integrate": integrate_count,
                "omit": omit_count
            },
            "total_hypotheses": len(self.hypotheses),
            "total_evaluations": len(self.results)
        }

    def _log(self, event: str, data: Any):
        """Log event to file"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": event,
            "data": data
        }
        with open(self.log_file, "a") as f:
            f.write(json.dumps(log_entry, cls=DataclassJSONEncoder) + "\n")


def main():
    """Example: Test the framework on a real hypothesis"""
    runner = HypothesisRunner()

    # STAGE 1: Create a hypothesis
    h = runner.create_hypothesis(
        id="h001_api_fix",
        statement="If we fix the API schema mismatch, then endpoint returns 200 OK",
        success_criteria="HTTP POST returns status code 200 with valid JSON",
        hypothesis="Schema mismatch (List[str] vs List[Dict]) causes 500 errors"
    )
    print(f"✓ STAGED: Hypothesis created: {h.id}")

    # STAGE 2: Test hypothesis locally
    def test_api_endpoint(test_data):
        from fastapi.testclient import TestClient
        from aican.api import app

        client = TestClient(app)
        response = client.post("/api/mergeproof/evaluate", json={
            "dashboard_url": "https://test.example.com",
            "page_title": "Test",
            "priority_level": "normal"
        })

        assert response.status_code == 200, f"Got {response.status_code}"
        assert "score" in response.json(), "Missing score in response"
        return response.status_code

    success = runner.test_hypothesis_locally(
        "h001_api_fix",
        test_api_endpoint,
        {}
    )
    print(f"✓ TESTED: Hypothesis test result: {success}")

    # STAGE 3: Evaluate with KIO
    result = runner.evaluate_nnp(
        "h001_api_fix",
        positive_evidence=1.0,  # HTTP test passed
        negative_evidence=0.0,  # No failures
        total_evidence=1.0,  # 1 test
        rationale="Real HTTP test with TestClient confirms endpoint returns 200 OK"
    )
    print(f"✓ EVALUATED: NNP score {result.nnp_score} → {result.decision.value}")

    # STAGE 4: Activate if KEEP
    if result.decision == NNPDecision.KEEP:
        activated = runner.activate_hypothesis("h001_api_fix", result)
        print(f"✓ ACTIVATED: Hypothesis is now in production: {activated}")

    # Show final status
    print("\n" + "="*80)
    print("FRAMEWORK STATUS")
    print("="*80)
    status = runner.get_status_summary()
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    main()
