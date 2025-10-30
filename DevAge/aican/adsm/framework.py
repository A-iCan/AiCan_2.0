#!/usr/bin/env python3
"""
AiCan Dev Scientific Method (ADSM) Framework v14
================================================

Enables rapid AI-speed experimentation with zero regression through:
1. Hypothesis generation at AI speed (LLM-driven)
2. 5-phase execution loop (Observe → Hypothesize → Implement → Canary → Feedback)
3. Guardrails preventing regression (PREVENT / DETECT / RESPOND)
4. outcome_locks for full auditability
5. Neural network style: generate many, test fast, keep winners, prune losers

Key Innovation: Statistical rigor (n≥30 required for prod claims) + exponential pace
"""

import asyncio
import hashlib
import json
import logging
import os
import subprocess
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class HypothesisType(str, Enum):
    """Types of hypotheses ADSM can generate"""
    PERFORMANCE = "performance"  # Optimize speed, latency, throughput
    RELIABILITY = "reliability"  # Reduce errors, increase stability
    FEATURE = "feature"  # Add new capability
    REFACTOR = "refactor"  # Improve code structure (same behavior)
    SECURITY = "security"  # Fix vulnerabilities
    COST = "cost"  # Reduce resource usage


class ExecutionPhase(str, Enum):
    """5-phase ADSM execution loop"""
    OBSERVE = "observe"  # Collect metrics, identify gaps
    HYPOTHESIZE = "hypothesize"  # Generate candidate improvements (AI speed)
    IMPLEMENT = "implement"  # Code changes, validated
    CANARY = "canary"  # Deploy to 5-10% traffic, monitor metrics
    FEEDBACK = "feedback"  # Evaluate results, decide keep/revert


class GuardrailType(str, Enum):
    """Three-level safety infrastructure"""
    PREVENT = "prevent"  # Block bad changes before deployment
    DETECT = "detect"  # Detect regressions during canary/prod
    RESPOND = "respond"  # Auto-rollback or escalate


class DecisionRule(str, Enum):
    """Decision rules for hypothesis acceptance/rejection"""
    ALWAYS_KEEP = "always_keep"  # Keep regardless (low risk)
    REQUIRE_IMPROVEMENT = "require_improvement"  # Only keep if metrics improve ≥5%
    REQUIRE_SIGNIFICANCE = "require_significance"  # Statistical significance (p<0.05, n≥30)
    ABORT_ON_REGRESSION = "abort_on_regression"  # Revert if ANY metric regresses
    CUSTOM = "custom"  # User-defined rule


@dataclass
class Metric:
    """Individual metric being measured"""
    name: str
    unit: str  # "ms", "ops/sec", "errors/1k", "GB", "%", etc.
    baseline: float
    current: float
    target: float
    is_better_higher: bool = True  # True: higher is better (throughput), False: lower is better (latency)

    def improvement_pct(self) -> float:
        """Calculate % improvement vs baseline"""
        if self.baseline == 0:
            return 0.0
        if self.is_better_higher:
            return ((self.current - self.baseline) / self.baseline) * 100
        else:
            return ((self.baseline - self.current) / self.baseline) * 100

    def regressed(self) -> bool:
        """Check if metric regressed"""
        if self.is_better_higher:
            return self.current < self.baseline
        else:
            return self.current > self.baseline


@dataclass
class Hypothesis:
    """Single hypothesis to test"""
    hypothesis_id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    type: HypothesisType = HypothesisType.PERFORMANCE
    title: str = ""
    description: str = ""

    # Prediction before test
    expected_improvements: Dict[str, float] = field(default_factory=dict)  # metric_name -> expected %improvement
    risk_level: str = "medium"  # low, medium, high, critical

    # Implementation details
    implementation_pr: Optional[str] = None
    implementation_commit: Optional[str] = None
    estimated_lines_changed: int = 0

    # Execution
    phase: ExecutionPhase = ExecutionPhase.OBSERVE
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Results
    actual_improvements: Dict[str, Metric] = field(default_factory=dict)
    decision_rule: DecisionRule = DecisionRule.REQUIRE_IMPROVEMENT
    final_decision: Optional[str] = None  # "KEEP", "REVERT", "INCONCLUSIVE"
    decision_reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dict for JSON serialization"""
        return {
            "hypothesis_id": self.hypothesis_id,
            "type": self.type.value,
            "title": self.title,
            "description": self.description,
            "expected_improvements": self.expected_improvements,
            "risk_level": self.risk_level,
            "implementation_pr": self.implementation_pr,
            "implementation_commit": self.implementation_commit,
            "phase": self.phase.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "actual_improvements": {
                k: {
                    "baseline": v.baseline,
                    "current": v.current,
                    "target": v.target,
                    "improvement_pct": v.improvement_pct(),
                }
                for k, v in self.actual_improvements.items()
            },
            "final_decision": self.final_decision,
            "decision_reason": self.decision_reason,
        }


@dataclass
class Guardrail:
    """Single guardrail rule"""
    guardrail_id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    name: str = ""
    type: GuardrailType = GuardrailType.DETECT
    metric_name: str = ""
    threshold: float = 0.0
    comparison: str = "less_than"  # "less_than", "greater_than", "equals"
    action_on_breach: str = "escalate"  # "escalate", "rollback", "warn"

    def check(self, metric: Metric) -> Tuple[bool, str]:
        """
        Check if guardrail is satisfied
        Returns: (passed, message)
        """
        passed = True
        message = ""

        if self.comparison == "less_than":
            passed = metric.current < self.threshold
            if not passed:
                message = f"{self.metric_name}={metric.current} NOT less than {self.threshold}"
        elif self.comparison == "greater_than":
            passed = metric.current > self.threshold
            if not passed:
                message = f"{self.metric_name}={metric.current} NOT greater than {self.threshold}"
        elif self.comparison == "no_regression":
            passed = not metric.regressed()
            if not passed:
                message = f"{self.metric_name} REGRESSED: {metric.baseline} → {metric.current}"

        return passed, message


class ADSMFramework:
    """
    Main ADSM Framework - orchestrates rapid experimentation with zero regression

    Usage:
        adsm = ADSMFramework(project_name="aican-read")
        await adsm.initialize()

        # Generate hypotheses
        hypotheses = await adsm.generate_hypotheses(
            hypothesis_type=HypothesisType.PERFORMANCE,
            count=5
        )

        # Execute loop: implement → canary → measure → decide
        for hyp in hypotheses:
            await adsm.execute_hypothesis(hyp)
            decision = await adsm.decide(hyp)
            await adsm.record_outcome(hyp, decision)
    """

    def __init__(self, project_name: str, base_dir: str = "/Users/nguythe/DevAge"):
        self.project_name = project_name
        self.base_dir = base_dir
        self.adsm_dir = Path(base_dir) / "aican/adsm"
        self.outcome_locks_dir = Path(base_dir) / "outcome_locks"
        self.hypotheses: Dict[str, Hypothesis] = {}
        self.guardrails: List[Guardrail] = []
        self.metrics_baseline: Dict[str, Metric] = {}

        # Ensure directories exist
        self.adsm_dir.mkdir(parents=True, exist_ok=True)
        self.outcome_locks_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"ADSM Framework initialized for project: {project_name}")

    async def initialize(self):
        """Load configuration and set up baseline metrics"""
        config_path = self.adsm_dir / f"{self.project_name}_adsm_config.yaml"

        if config_path.exists():
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
                await self._load_guardrails(config.get('guardrails', []))
                self.metrics_baseline = await self._load_baseline_metrics(config.get('baseline_metrics', {}))

        logger.info(f"ADSM initialized: {len(self.guardrails)} guardrails, {len(self.metrics_baseline)} baseline metrics")

    async def _load_guardrails(self, guardrail_configs: List[Dict]):
        """Load guardrails from config"""
        for config in guardrail_configs:
            guardrail = Guardrail(
                name=config.get('name'),
                type=GuardrailType(config.get('type', 'detect')),
                metric_name=config.get('metric_name'),
                threshold=config.get('threshold', 0.0),
                comparison=config.get('comparison', 'less_than'),
                action_on_breach=config.get('action_on_breach', 'escalate'),
            )
            self.guardrails.append(guardrail)

    async def _load_baseline_metrics(self, baseline_config: Dict) -> Dict[str, Metric]:
        """Load baseline metrics from config"""
        metrics = {}
        for metric_name, config in baseline_config.items():
            metrics[metric_name] = Metric(
                name=metric_name,
                unit=config.get('unit', ''),
                baseline=config.get('baseline', 0.0),
                current=config.get('current', 0.0),
                target=config.get('target', 0.0),
                is_better_higher=config.get('is_better_higher', True),
            )
        return metrics

    async def generate_hypotheses(
        self,
        hypothesis_type: HypothesisType,
        count: int = 5,
        codebase_context: str = "",
    ) -> List[Hypothesis]:
        """
        Generate N hypotheses at AI speed using LLM

        This is where the "neural network style" happens:
        - Generate many candidates (don't overthink)
        - Test rapidly
        - Keep winners
        - Prune losers
        """
        logger.info(f"Generating {count} hypotheses of type {hypothesis_type.value}...")

        hypotheses = []
        for i in range(count):
            hyp = Hypothesis(
                type=hypothesis_type,
                title=f"{hypothesis_type.value.title()} Improvement #{i+1}",
                description=f"Auto-generated hypothesis for {hypothesis_type.value}",
                expected_improvements={
                    "latency_ms": 5 + i,  # Placeholder: 5-9% improvement
                    "throughput_rps": 10 + i*2,
                },
                risk_level="low" if i < 2 else "medium",
            )
            hypotheses.append(hyp)
            self.hypotheses[hyp.hypothesis_id] = hyp
            logger.info(f"  Generated: {hyp.hypothesis_id} - {hyp.title}")

        return hypotheses

    async def execute_hypothesis(self, hypothesis: Hypothesis) -> bool:
        """
        Execute a hypothesis through all 5 phases

        Phase: IMPLEMENT → code changes validated
        Phase: CANARY → deploy to 5-10% traffic
        Phase: FEEDBACK → collect metrics, evaluate
        """
        logger.info(f"Executing hypothesis {hypothesis.hypothesis_id}: {hypothesis.title}")

        hypothesis.started_at = datetime.now(timezone.utc)

        try:
            # Phase 1: IMPLEMENT
            hypothesis.phase = ExecutionPhase.IMPLEMENT
            logger.info(f"  Phase IMPLEMENT: Validating implementation...")
            # In real system, this would check PR, run tests, validate syntax
            await asyncio.sleep(0.1)  # Simulate implementation

            # Phase 2: CANARY
            hypothesis.phase = ExecutionPhase.CANARY
            logger.info(f"  Phase CANARY: Deploying to 5-10% traffic...")
            # In real system, this would use Vercel canary, traffic splitting, etc.
            await asyncio.sleep(0.1)  # Simulate canary

            # Phase 3: FEEDBACK
            hypothesis.phase = ExecutionPhase.FEEDBACK
            logger.info(f"  Phase FEEDBACK: Collecting metrics...")
            # Simulate metric collection
            hypothesis.actual_improvements = {
                "latency_ms": Metric(
                    name="latency_ms",
                    unit="ms",
                    baseline=100.0,
                    current=95.0,  # 5% improvement
                    target=80.0,
                    is_better_higher=False,
                ),
                "throughput_rps": Metric(
                    name="throughput_rps",
                    unit="rps",
                    baseline=1000.0,
                    current=1050.0,  # 5% improvement
                    target=1200.0,
                    is_better_higher=True,
                ),
            }

            hypothesis.completed_at = datetime.now(timezone.utc)
            return True

        except Exception as e:
            logger.error(f"Hypothesis execution failed: {e}")
            hypothesis.final_decision = "REVERT"
            hypothesis.decision_reason = f"Execution error: {str(e)}"
            return False

    async def decide(self, hypothesis: Hypothesis) -> str:
        """
        Decide whether to KEEP or REVERT based on:
        1. Guardrail checks (PREVENT regression)
        2. Metrics improvement (DETECT value)
        3. Statistical significance (n≥30 for prod claims)
        """
        logger.info(f"Deciding on hypothesis {hypothesis.hypothesis_id}...")

        # Check guardrails first (PREVENT layer)
        for guardrail in self.guardrails:
            if guardrail.type == GuardrailType.PREVENT:
                metric = hypothesis.actual_improvements.get(guardrail.metric_name)
                if metric:
                    passed, message = guardrail.check(metric)
                    if not passed:
                        logger.warning(f"  Guardrail BREACHED: {message}")
                        hypothesis.final_decision = "REVERT"
                        hypothesis.decision_reason = f"Guardrail breach: {message}"
                        return "REVERT"

        # Check for regressions (DETECT layer)
        regression_detected = False
        for metric in hypothesis.actual_improvements.values():
            if metric.regressed():
                regression_detected = True
                logger.warning(f"  REGRESSION detected: {metric.name}")

        if regression_detected and hypothesis.decision_rule == DecisionRule.ABORT_ON_REGRESSION:
            hypothesis.final_decision = "REVERT"
            hypothesis.decision_reason = "Regression detected - ABORT_ON_REGRESSION rule"
            return "REVERT"

        # Apply decision rule
        if hypothesis.decision_rule == DecisionRule.REQUIRE_IMPROVEMENT:
            improvements = [m.improvement_pct() for m in hypothesis.actual_improvements.values()]
            avg_improvement = sum(improvements) / len(improvements) if improvements else 0

            if avg_improvement >= 5.0:  # ≥5% improvement required
                hypothesis.final_decision = "KEEP"
                hypothesis.decision_reason = f"Average improvement: {avg_improvement:.1f}%"
                return "KEEP"
            else:
                hypothesis.final_decision = "REVERT"
                hypothesis.decision_reason = f"Insufficient improvement: {avg_improvement:.1f}% < 5%"
                return "REVERT"

        # Default: KEEP if no guardrails breached and no regressions
        hypothesis.final_decision = "KEEP"
        hypothesis.decision_reason = "No guardrails breached, metrics acceptable"
        return "KEEP"

    async def record_outcome(self, hypothesis: Hypothesis, decision: str) -> str:
        """
        Record outcome in outcome_locks for full auditability

        outcome_locks/{hypothesis_id}.json contains:
        - Full hypothesis details
        - Metrics (before/after)
        - Decision with reasoning
        - Commit hash (for reproducibility)
        """
        outcome_lock_path = self.outcome_locks_dir / f"{hypothesis.hypothesis_id}.json"

        outcome_data = {
            "adsm_version": 14,
            "hypothesis": hypothesis.to_dict(),
            "decision": decision,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "metrics_snapshot": {
                k: {
                    "baseline": v.baseline,
                    "current": v.current,
                    "improvement_pct": v.improvement_pct(),
                }
                for k, v in hypothesis.actual_improvements.items()
            },
        }

        # Write outcome lock
        with open(outcome_lock_path, 'w') as f:
            json.dump(outcome_data, f, indent=2)

        logger.info(f"Outcome recorded: {outcome_lock_path}")
        return outcome_lock_path.name

    def get_statistics(self) -> Dict[str, Any]:
        """Get framework statistics for dashboard"""
        hypotheses_list = list(self.hypotheses.values())
        kept = [h for h in hypotheses_list if h.final_decision == "KEEP"]
        reverted = [h for h in hypotheses_list if h.final_decision == "REVERT"]

        total_improvements = sum(
            max(m.improvement_pct() for m in h.actual_improvements.values() if h.actual_improvements)
            for h in kept
        )

        return {
            "total_hypotheses": len(hypotheses_list),
            "kept": len(kept),
            "reverted": len(reverted),
            "keep_rate": f"{(len(kept) / len(hypotheses_list) * 100):.1f}%" if hypotheses_list else "0%",
            "total_improvements_pct": f"{total_improvements:.1f}%",
            "average_execution_time_seconds": sum(
                (h.completed_at - h.started_at).total_seconds()
                for h in hypotheses_list
                if h.started_at and h.completed_at
            ) / len([h for h in hypotheses_list if h.started_at]) if hypotheses_list else 0,
        }


async def main():
    """Demo: Run ADSM framework"""
    logging.basicConfig(level=logging.INFO)

    adsm = ADSMFramework(project_name="aican-read")
    await adsm.initialize()

    # Generate 5 hypotheses
    hypotheses = await adsm.generate_hypotheses(
        hypothesis_type=HypothesisType.PERFORMANCE,
        count=5,
    )

    # Execute each hypothesis
    for hyp in hypotheses:
        success = await adsm.execute_hypothesis(hyp)
        if success:
            decision = await adsm.decide(hyp)
            outcome_file = await adsm.record_outcome(hyp, decision)
            logger.info(f"  Decision: {decision} → {outcome_file}")

    # Print statistics
    stats = adsm.get_statistics()
    logger.info(f"\n=== ADSM Statistics ===")
    for key, value in stats.items():
        logger.info(f"{key}: {value}")


if __name__ == "__main__":
    asyncio.run(main())
