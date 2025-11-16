#!/usr/bin/env python3
"""
AiCan Dev Scientific Method Framework - KASD Workflow Orchestration

This is the main entry point for AI-speed experimentation with zero regression.
It orchestrates the full KASD (Know → Assess → Strategize → Delegate) workflow
and integrates all components: experiments, guardrails, measurements, decisions.

Industry Patterns:
- Meta Gatekeeper: Feature flags + metrics-driven rollout
- AWS SageMaker: Experiment tracking with automatic logging
- Salesforce Agentforce: Multi-agent orchestration with guardrails
- Microsoft Azure MLOps: Statistical validation and model registry

Features:
- KASD workflow automation
- H0M measurement with p < 0.05 validation
- KIO decisions (Keep/Integrate/Omit) based on NNP scores
- Real-time guardrail monitoring with auto-rollback
- v3 bus integration for multi-agent coordination
- Experiment lifecycle management

Usage:
    >>> from aican.science import ScientificMethod, Experiment
    >>>
    >>> method = ScientificMethod()
    >>>
    >>> # Define experiment
    >>> experiment = method.create_experiment(
    ...     hypothesis_id="E1",
    ...     title="CG Research Blueprint reduces time-to-insight",
    ...     description="Standardized research blueprints improve P2 metric",
    ...     hypothesis="Forcing CG to use blueprints reduces P2 by 30%",
    ...     primary_metrics=["time_to_insight"],
    ...     guardrail_metrics=["bus_health", "user_satisfaction"]
    ... )
    >>>
    >>> # Run KASD workflow
    >>> result = method.run_experiment(experiment)
    >>>
    >>> if result.verdict == "KEEP":
    ...     print("✅ Experiment passed! Deploying to production...")
    ... elif result.verdict == "INTEGRATE":
    ...     print("⚙️ Needs optimization. Creating follow-up experiments...")
    ... else:
    ...     print("❌ Failed validation. Rolling back...")
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from aican.science.dev_method import (
    Hypothesis,
    MetricSpec,
    MetricObservation,
    ExperimentResult,
    evaluate_experiment,
)
from aican.science.experiment_registry import (
    ExperimentMetadata,
    ExperimentRegistry,
    ExperimentStatus,
    ExperimentVerdict,
    StatisticalDesign,
    RegressionCheck,
    create_registry,
)
from aican.science.guardrails import (
    GuardrailSystem,
    GuardrailMetric,
    ViolationSeverity,
    RollbackStrategy,
    create_guardrail_system,
)


@dataclass
class KASDWorkflow:
    """
    KASD Workflow: Know → Assess → Strategize → Delegate
    
    This is the structured thinking framework for experiments.
    
    Attributes:
        know: Context, constraints, current state
        assess: Risks, dependencies, impact analysis
        strategize: Decompose into tasks, prioritize, sequence
        delegate: Assign to agents, define success criteria
    """
    # KNOW: Context and current state
    know_context: str
    know_constraints: List[str]
    know_current_state: Dict[str, any]
    
    # ASSESS: Risks and dependencies
    assess_risks: List[str]
    assess_dependencies: List[str]
    assess_impact: str
    
    # STRATEGIZE: Tasks and priorities
    strategize_tasks: List[str]
    strategize_priorities: List[int]
    strategize_sequence: List[str]
    
    # DELEGATE: Agent assignments and success criteria
    delegate_agents: Dict[str, str]  # task -> agent
    delegate_success_criteria: Dict[str, str]  # task -> criteria


@dataclass
class Experiment:
    """
    High-level experiment definition for the Scientific Method.
    
    This is a simplified interface that gets translated into the
    underlying ExperimentMetadata + Hypothesis structures.
    
    Attributes:
        experiment_id: Unique identifier
        title: Short title
        description: What are we testing?
        hypothesis: Specific claim (e.g., "X improves Y by Z%")
        primary_metrics: Success metrics (must improve)
        guardrail_metrics: Safety metrics (must not regress)
        kasd: Optional KASD workflow definition
    """
    experiment_id: str
    title: str
    description: str
    hypothesis: str
    primary_metrics: List[str]
    guardrail_metrics: List[str]
    kasd: Optional[KASDWorkflow] = None
    
    # Baseline values (collected during measurement phase)
    baseline_values: Dict[str, float] = None
    
    # Treatment values (collected during measurement phase)
    treatment_values: Dict[str, float] = None


@dataclass
class ExperimentOutcome:
    """
    Final outcome of running an experiment.
    
    Attributes:
        experiment_id: Experiment ID
        verdict: KEEP / INTEGRATE / OMIT
        nnp_score: NNP score (0-1)
        accepted: Whether experiment passed validation
        reason: Explanation of decision
        violations: Any guardrail violations detected
        rollback_triggered: Whether automatic rollback was executed
    """
    experiment_id: str
    verdict: str
    nnp_score: float
    accepted: bool
    reason: str
    violations: List[str]
    rollback_triggered: bool
    statistical_summary: Dict[str, any]


class ScientificMethod:
    """
    Main entry point for AiCan Dev Scientific Method.
    
    This orchestrates the full workflow:
    1. Create experiments with KASD planning
    2. Register with experiment registry
    3. Activate guardrails
    4. Run measurements (H0M)
    5. Make KIO decisions based on NNP
    6. Auto-rollback on violations
    
    Example:
        >>> method = ScientificMethod()
        >>>
        >>> # Create experiment
        >>> exp = method.create_experiment(
        ...     experiment_id="E1",
        ...     title="CG Research Blueprint",
        ...     description="Test if standardized blueprints reduce time-to-insight",
        ...     hypothesis="CG blueprints reduce P2 by 30%",
        ...     primary_metrics=["time_to_insight"],
        ...     guardrail_metrics=["bus_health", "user_satisfaction"]
        ... )
        >>>
        >>> # Collect baseline
        >>> method.collect_baseline(exp, {"time_to_insight": 120.0})
        >>>
        >>> # Run treatment
        >>> method.collect_treatment(exp, {"time_to_insight": 85.0})
        >>>
        >>> # Evaluate
        >>> outcome = method.evaluate_experiment(exp)
        >>>
        >>> print(f"Verdict: {outcome.verdict}, NNP: {outcome.nnp_score:.3f}")
    """
    
    def __init__(self, workspace: Path = None):
        """Initialize Scientific Method framework"""
        self.workspace = workspace or Path("/home/user/AiCan_2.0")
        
        # Initialize subsystems
        self.registry = create_registry()
        self.guardrails = create_guardrail_system(self.workspace)
        
        # Experiment cache
        self.experiments: Dict[str, Experiment] = {}
    
    def create_experiment(
        self,
        experiment_id: str,
        title: str,
        description: str,
        hypothesis: str,
        primary_metrics: List[str],
        guardrail_metrics: List[str],
        kasd: Optional[KASDWorkflow] = None
    ) -> Experiment:
        """
        Create a new experiment with KASD planning.
        
        Args:
            experiment_id: Unique ID (e.g., "E1", "H65-EX1")
            title: Short title
            description: What are we testing?
            hypothesis: Specific claim
            primary_metrics: Metrics that must improve
            guardrail_metrics: Metrics that must not regress
            kasd: Optional KASD workflow
        
        Returns:
            Experiment object
        """
        experiment = Experiment(
            experiment_id=experiment_id,
            title=title,
            description=description,
            hypothesis=hypothesis,
            primary_metrics=primary_metrics,
            guardrail_metrics=guardrail_metrics,
            kasd=kasd,
            baseline_values={},
            treatment_values={}
        )
        
        self.experiments[experiment_id] = experiment
        
        return experiment
    
    def collect_baseline(self, experiment: Experiment, values: Dict[str, float]):
        """Collect baseline metric values"""
        experiment.baseline_values = values
    
    def collect_treatment(self, experiment: Experiment, values: Dict[str, float]):
        """Collect treatment metric values"""
        experiment.treatment_values = values
    
    def evaluate_experiment(
        self,
        experiment: Experiment,
        value: float = 0.7,
        feasibility: float = 0.8,
        alignment: float = 0.9,
        risk: float = 1.5
    ) -> ExperimentOutcome:
        """
        Evaluate experiment using full H0M + KIO pipeline.
        
        This is the main workflow orchestration method.
        
        Steps:
        1. Build Hypothesis from experiment
        2. Build MetricObservations from baseline/treatment
        3. Check guardrails for violations
        4. Run statistical validation (H0M)
        5. Calculate NNP score
        6. Make KIO decision (Keep/Integrate/Omit)
        7. Trigger rollback if needed
        
        Args:
            experiment: Experiment to evaluate
            value: Business value (0-1) for NNP calculation
            feasibility: Implementation feasibility (0-1)
            alignment: Strategic alignment (0-1)
            risk: Implementation risk (1-5)
        
        Returns:
            ExperimentOutcome with verdict and details
        """
        # Step 1: Build Hypothesis
        metric_specs = []
        for metric in experiment.primary_metrics:
            metric_specs.append(
                MetricSpec(
                    name=metric,
                    direction="higher_is_better",  # Simplified; should be configurable
                    tolerance=0.0
                )
            )
        
        hypothesis = Hypothesis(
            id=experiment.experiment_id,
            description=experiment.description,
            change_summary=experiment.hypothesis,
            metrics=metric_specs,
            guardrail_tests=[]  # Could integrate pytest later
        )
        
        # Step 2: Build observations
        observations = []
        for metric in experiment.primary_metrics:
            baseline = experiment.baseline_values.get(metric)
            treatment = experiment.treatment_values.get(metric)
            
            if baseline is None or treatment is None:
                continue
            
            observations.append(
                MetricObservation(
                    name=metric,
                    baseline=baseline,
                    variant=treatment
                )
            )
        
        # Step 3: Check guardrails
        violations = []
        for metric in experiment.guardrail_metrics:
            baseline = experiment.baseline_values.get(metric)
            treatment = experiment.treatment_values.get(metric)
            
            if baseline is None or treatment is None:
                continue
            
            # Register if not already registered
            if metric not in self.guardrails.metrics:
                self.guardrails.register_metric(
                    name=metric,
                    baseline=baseline,
                    threshold=baseline * 0.95,  # 5% degradation threshold
                    direction="higher_is_better",
                    severity=ViolationSeverity.P1,
                    strategy=RollbackStrategy.IMMEDIATE
                )
            
            # Check for violation
            violation = self.guardrails.check_metric(
                metric,
                treatment,
                experiment_id=experiment.experiment_id
            )
            
            if violation:
                violations.append(str(violation))
        
        # Step 4: Statistical validation using dev_method
        guardrails_passed = len(violations) == 0
        
        result = evaluate_experiment(
            hypothesis=hypothesis,
            observations=observations,
            guardrail_tests_passed=guardrails_passed
        )
        
        # Step 5: Calculate NNP score
        nnp_score = (value * feasibility * alignment) / max(risk, 0.1)
        
        # Step 6: Determine verdict
        if not result.accepted:
            verdict = "OMIT"
        elif nnp_score >= 0.70:
            verdict = "KEEP"
        elif nnp_score >= 0.40:
            verdict = "INTEGRATE"
        else:
            verdict = "OMIT"
        
        # Step 7: Rollback if needed
        rollback_triggered = False
        if violations:
            # Automatic rollback already handled by guardrail system
            rollback_triggered = True
        
        # Build outcome
        outcome = ExperimentOutcome(
            experiment_id=experiment.experiment_id,
            verdict=verdict,
            nnp_score=nnp_score,
            accepted=result.accepted,
            reason=result.reason,
            violations=violations,
            rollback_triggered=rollback_triggered,
            statistical_summary={
                "primary_metrics": {
                    obs.name: {
                        "baseline": obs.baseline,
                        "treatment": obs.variant,
                        "change_pct": ((obs.variant - obs.baseline) / obs.baseline * 100) if obs.baseline else 0
                    }
                    for obs in observations
                }
            }
        )
        
        return outcome
    
    def run_experiment_full_cycle(
        self,
        experiment: Experiment,
        implementation_branch: str,
        auto_merge: bool = False
    ) -> ExperimentOutcome:
        """
        Run full experiment cycle with git integration.
        
        Steps:
        1. Checkout experiment branch
        2. Collect baseline metrics
        3. Apply changes (already in branch)
        4. Collect treatment metrics
        5. Evaluate with H0M + KIO
        6. Merge if KEEP, revert if OMIT
        
        Args:
            experiment: Experiment to run
            implementation_branch: Git branch with changes
            auto_merge: Whether to auto-merge on success
        
        Returns:
            ExperimentOutcome
        """
        # Note: This would integrate with git and actual metric collection
        # For now, this is a skeleton showing the workflow
        
        print(f"\n{'='*80}")
        print(f"🔬 Running Experiment: {experiment.experiment_id}")
        print(f"Title: {experiment.title}")
        print(f"Hypothesis: {experiment.hypothesis}")
        print(f"{'='*80}\n")
        
        # Placeholder for actual implementation
        # In production, this would:
        # 1. git checkout implementation_branch
        # 2. Run baseline measurement scripts
        # 3. Run treatment measurement scripts
        # 4. Call evaluate_experiment
        # 5. git merge or git revert based on verdict
        
        outcome = self.evaluate_experiment(experiment)
        
        print(f"\n{'='*80}")
        print(f"📊 Experiment Results")
        print(f"Verdict: {outcome.verdict}")
        print(f"NNP Score: {outcome.nnp_score:.3f}")
        print(f"Accepted: {outcome.accepted}")
        print(f"Reason: {outcome.reason}")
        if outcome.violations:
            print(f"Violations: {len(outcome.violations)}")
            for v in outcome.violations:
                print(f"  - {v}")
        print(f"{'='*80}\n")
        
        return outcome


# Convenience functions
def create_scientific_method(workspace: Path = None) -> ScientificMethod:
    """Create Scientific Method framework instance"""
    return ScientificMethod(workspace)
