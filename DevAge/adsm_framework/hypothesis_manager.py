#!/usr/bin/env python3
"""
ADSM Hypothesis Manager
Tracks hypotheses through Generate → Test → Outcome → Learn cycle
"""

import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum


class Status(Enum):
    GENERATED = "GENERATED"
    TESTING = "TESTING"
    KEEP = "KEEP"
    INTEGRATE = "INTEGRATE"
    OMIT = "OMIT"
    

class Risk(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


@dataclass
class Hypothesis:
    """Single testable hypothesis"""
    id: str
    claim: str
    implementation: str
    test_plan: str
    risk: str
    reversible: bool
    status: str = "GENERATED"
    
    # Test results
    n_samples: int = 0
    p_value: Optional[float] = None
    effect_size: Optional[float] = None
    
    # Scoring
    value_score: float = 0.0
    cost_score: float = 0.0
    reliability_score: float = 0.0
    final_score: float = 0.0
    
    # Metadata
    created_at: str = ""
    tested_at: str = ""
    decided_at: str = ""
    correlation_id: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat() + "Z"
        if not self.correlation_id:
            self.correlation_id = hashlib.md5(
                f"{self.id}{self.created_at}".encode()
            ).hexdigest()[:12]


@dataclass
class TestResults:
    """Statistical test results"""
    n: int
    successes: int
    failures: int
    p_value: float
    effect_size: float
    confidence: float = 0.95
    
    @property
    def success_rate(self) -> float:
        return self.successes / self.n if self.n > 0 else 0.0
    
    @property
    def is_valid_alpha(self) -> bool:
        """Valid for alpha testing (development)"""
        return self.n >= 30 and self.p_value < 0.05
    
    @property
    def is_valid_production(self) -> bool:
        """Valid for production deployment"""
        return (self.n >= 30 and 
                self.p_value < 0.05 and
                self.effect_size >= 0.20 and
                self.success_rate >= 0.80)


class OutcomeScorer:
    """Score hypotheses for Keep/Integrate/Omit decision"""
    
    @staticmethod
    def calculate_value(
        stability: float,
        goal_contribution: float,
        critical_path: float,
        low_overlap: float,
        low_failure_severity: float
    ) -> float:
        """Calculate value score (0-1)"""
        return (
            stability * 0.30 +
            goal_contribution * 0.25 +
            critical_path * 0.20 +
            low_overlap * 0.15 +
            low_failure_severity * 0.10
        )
    
    @staticmethod
    def calculate_cost(
        development_hours: float,
        maintenance_burden: float,
        complexity: float
    ) -> float:
        """Calculate cost score (0-1, lower is better)"""
        # Normalize to 0-1 scale
        dev_norm = min(development_hours / 40, 1.0)  # 40h = max
        maint_norm = maintenance_burden  # Already 0-1
        complex_norm = complexity  # Already 0-1
        
        return (dev_norm + maint_norm + complex_norm) / 3
    
    @staticmethod
    def calculate_reliability(
        test_pass_rate: float,
        production_stability: float
    ) -> float:
        """Calculate reliability score (0-1)"""
        return (test_pass_rate + production_stability) / 2
    
    @staticmethod
    def calculate_final_score(
        value: float,
        cost: float,
        reliability: float
    ) -> float:
        """Calculate final score: (value/cost) * reliability"""
        if cost == 0:
            return 0.0
        return (value / cost) * reliability
    
    @staticmethod
    def make_decision(score: float) -> str:
        """Decide: KEEP / INTEGRATE / OMIT"""
        if score >= 0.70:
            return "KEEP"
        elif score >= 0.40:
            return "INTEGRATE"
        else:
            return "OMIT"


class HypothesisManager:
    """Manage hypothesis lifecycle"""
    
    def __init__(self, base_dir: str = "/Users/nguythe/DevAge/outcome_locks"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.hypotheses_file = self.base_dir / "hypotheses.jsonl"
        self.outcomes_file = self.base_dir / "outcomes.jsonl"
        
    def generate(self, hypothesis: Hypothesis) -> Hypothesis:
        """Log new hypothesis"""
        hypothesis.status = "GENERATED"
        self._append_hypothesis(hypothesis)
        return hypothesis
    
    def test(self, hypothesis_id: str, results: TestResults) -> Hypothesis:
        """Record test results"""
        hyp = self._get_hypothesis(hypothesis_id)
        hyp.status = "TESTING"
        hyp.n_samples = results.n
        hyp.p_value = results.p_value
        hyp.effect_size = results.effect_size
        hyp.reliability_score = results.success_rate
        hyp.tested_at = datetime.utcnow().isoformat() + "Z"
        self._append_hypothesis(hyp)
        return hyp
    
    def outcome(
        self,
        hypothesis_id: str,
        value: float,
        cost: float,
        reliability: float
    ) -> Hypothesis:
        """Calculate outcome and make decision"""
        hyp = self._get_hypothesis(hypothesis_id)
        hyp.value_score = value
        hyp.cost_score = cost
        hyp.reliability_score = reliability
        hyp.final_score = OutcomeScorer.calculate_final_score(value, cost, reliability)
        hyp.status = OutcomeScorer.make_decision(hyp.final_score)
        hyp.decided_at = datetime.utcnow().isoformat() + "Z"
        
        # Log to outcomes file
        self._append_outcome(hyp)
        self._append_hypothesis(hyp)
        
        return hyp
    
    def get_statistics(self) -> Dict:
        """Get overall ADSM statistics"""
        hypotheses = self._load_all_hypotheses()
        
        total = len(hypotheses)
        keep = sum(1 for h in hypotheses if h.status == "KEEP")
        integrate = sum(1 for h in hypotheses if h.status == "INTEGRATE")
        omit = sum(1 for h in hypotheses if h.status == "OMIT")
        testing = sum(1 for h in hypotheses if h.status == "TESTING")
        generated = sum(1 for h in hypotheses if h.status == "GENERATED")
        
        return {
            "total_hypotheses": total,
            "keep": keep,
            "integrate": integrate,
            "omit": omit,
            "testing": testing,
            "generated": generated,
            "keep_rate": keep / total if total > 0 else 0.0,
            "avg_score": sum(h.final_score for h in hypotheses) / total if total > 0 else 0.0
        }
    
    def _append_hypothesis(self, hyp: Hypothesis):
        """Append hypothesis to JSONL log"""
        with open(self.hypotheses_file, 'a') as f:
            f.write(json.dumps(asdict(hyp)) + '\n')
    
    def _append_outcome(self, hyp: Hypothesis):
        """Append outcome decision to log"""
        outcome = {
            "hypothesis_id": hyp.id,
            "decision": hyp.status,
            "score": hyp.final_score,
            "timestamp": hyp.decided_at,
            "correlation_id": hyp.correlation_id
        }
        with open(self.outcomes_file, 'a') as f:
            f.write(json.dumps(outcome) + '\n')
    
    def _get_hypothesis(self, hypothesis_id: str) -> Optional[Hypothesis]:
        """Get latest version of hypothesis"""
        hypotheses = self._load_all_hypotheses()
        for hyp in reversed(hypotheses):
            if hyp.id == hypothesis_id:
                return hyp
        return None
    
    def _load_all_hypotheses(self) -> List[Hypothesis]:
        """Load all hypotheses from JSONL"""
        if not self.hypotheses_file.exists():
            return []
        
        hypotheses = []
        with open(self.hypotheses_file, 'r') as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    hypotheses.append(Hypothesis(**data))
        return hypotheses


if __name__ == "__main__":
    # Example usage
    manager = HypothesisManager()
    
    # Generate hypothesis
    h = Hypothesis(
        id="H_EXAMPLE_001",
        claim="Redis caching reduces API latency by 60%",
        implementation="Add Redis layer before OpenAI calls",
        test_plan="A/B test with n=100 requests",
        risk="LOW",
        reversible=True
    )
    manager.generate(h)
    print(f"✅ Generated: {h.id}")
    
    # Test it
    results = TestResults(
        n=100,
        successes=95,
        failures=5,
        p_value=0.003,
        effect_size=0.65
    )
    h = manager.test(h.id, results)
    print(f"✅ Tested: {h.id} (p={results.p_value}, n={results.n})")
    
    # Score outcome
    value = OutcomeScorer.calculate_value(
        stability=0.9,
        goal_contribution=0.8,
        critical_path=0.7,
        low_overlap=0.9,
        low_failure_severity=0.95
    )
    cost = OutcomeScorer.calculate_cost(
        development_hours=4,
        maintenance_burden=0.2,
        complexity=0.3
    )
    reliability = 0.95
    
    h = manager.outcome(h.id, value, cost, reliability)
    print(f"✅ Outcome: {h.id} → {h.status} (score: {h.final_score:.2f})")
    
    # Stats
    stats = manager.get_statistics()
    print(f"\n📊 Statistics:")
    print(f"  Total: {stats['total_hypotheses']}")
    print(f"  Keep: {stats['keep']} ({stats['keep_rate']*100:.1f}%)")
    print(f"  Integrate: {stats['integrate']}")
    print(f"  Omit: {stats['omit']}")

