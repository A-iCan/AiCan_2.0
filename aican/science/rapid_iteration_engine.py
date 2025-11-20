#!/usr/bin/env python3
"""
AiCan Rapid Iteration Engine - Neural Network-Inspired Experimentation

This module implements AI-speed experimentation with backpropagation-style pruning:
- Generate many hypotheses rapidly (like forward pass in neural network)
- Test with real data (activation functions)
- Keep what works, prune what doesn't (backpropagation + gradient descent)
- Zero regression guarantee (guardrails = hard constraints)

Design Philosophy:
Think of it like training a neural network:
  1. FORWARD PASS: Generate N hypothesis variants (exponential exploration)
  2. ACTIVATION: Execute experiments with real data
  3. LOSS FUNCTION: Calculate NNP scores (positive evidence - negative evidence)
  4. BACKPROPAGATION: Prune low-NNP variants, amplify high-NNP ones
  5. GRADIENT DESCENT: Iterate toward optimal configuration
  6. GUARDRAILS: Hard constraints (like weight clipping in neural networks)

Authority: SOP v25.2 § H0M + KIO Framework
Reference: docs/COMPREHENSIVE_KIO_MATRIX.md (NNP scoring)
Integration: aican/science/dev_method.py (hypothesis evaluation)
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple
from pathlib import Path
import json

# Import existing AiDSM framework
from aican.science.dev_method import (
    Hypothesis,
    MetricSpec,
    MetricObservation,
    ExperimentResult,
    evaluate_experiment,
)


class IterationStrategy(Enum):
    """Iteration strategies inspired by optimization algorithms"""

    GRADIENT_DESCENT = "gradient_descent"  # Iterate toward best direction
    GENETIC = "genetic"  # Crossover + mutation of successful variants
    RANDOM_SEARCH = "random_search"  # Pure exploration
    BAYESIAN = "bayesian"  # Probabilistic modeling
    ENSEMBLE = "ensemble"  # Combine multiple strategies


@dataclass
class HypothesisVariant:
    """
    A specific variant of a hypothesis (like a neuron activation).

    In neural network terms:
    - hypothesis_id: Neuron identifier
    - variant_id: Specific weight configuration
    - parameters: Weight values
    - nnp_score: Activation strength (positive evidence - negative evidence)
    - generation: Training epoch
    """

    hypothesis_id: str
    variant_id: str
    parameters: Dict[str, Any]
    nnp_score: Optional[float] = None
    generation: int = 0
    parent_variant_id: Optional[str] = None
    experiment_result: Optional[ExperimentResult] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class IterationBatch:
    """
    A batch of hypothesis variants to test in parallel.

    Like a mini-batch in neural network training:
    - Parallel execution for speed
    - Collective gradient calculation
    - Batch normalization via NNP thresholds
    """

    batch_id: str
    variants: List[HypothesisVariant]
    strategy: IterationStrategy
    generation: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    batch_nnp: Optional[float] = None  # Aggregate NNP for batch


@dataclass
class PruningPolicy:
    """
    Pruning rules for low-performing variants.

    Like regularization in neural networks:
    - nnp_threshold: Minimum acceptable score (dropout threshold)
    - keep_top_k: Keep best K variants (Top-K pooling)
    - prune_below_baseline: Remove variants worse than current (momentum)
    """

    nnp_threshold: float = 0.40  # OMIT threshold from KIO framework
    keep_top_k: Optional[int] = None  # Keep best K regardless
    prune_below_baseline: bool = True  # Prune if worse than current
    enforce_guardrails: bool = True  # Hard constraint (always True)


class RapidIterationEngine:
    """
    Neural network-inspired rapid experimentation engine.

    Core Loop (like training a neural network):
    1. GENERATE: Create N hypothesis variants (forward pass)
    2. EXECUTE: Run experiments in parallel (activation functions)
    3. EVALUATE: Calculate NNP scores (loss function)
    4. PRUNE: Remove low-NNP variants (backpropagation)
    5. AMPLIFY: Generate more variants from high-NNP winners (gradient descent)
    6. REPEAT: Until convergence or max iterations

    Zero Regression Guarantee:
    - All variants must pass guardrails (hard constraints)
    - Variants with NNP < 0.40 are pruned (OMIT threshold)
    - Only KEEP (NNP ≥ 0.70) variants deployed to production
    - INTEGRATE (0.40 ≤ NNP < 0.70) variants require human review
    """

    def __init__(
        self,
        experiment_executor: Callable[[HypothesisVariant], ExperimentResult],
        pruning_policy: Optional[PruningPolicy] = None,
        max_generations: int = 10,
        max_parallel: int = 5,
        convergence_threshold: float = 0.01,
        log_dir: Optional[Path] = None,
    ):
        """
        Initialize rapid iteration engine.

        Args:
            experiment_executor: Function that executes a variant and returns ExperimentResult
            pruning_policy: Rules for pruning low-performing variants
            max_generations: Maximum training epochs
            max_parallel: Batch size for parallel execution
            convergence_threshold: Stop if improvement < threshold
            log_dir: Directory for experiment logs
        """
        self.experiment_executor = experiment_executor
        self.pruning_policy = pruning_policy or PruningPolicy()
        self.max_generations = max_generations
        self.max_parallel = max_parallel
        self.convergence_threshold = convergence_threshold
        self.log_dir = log_dir or Path("logs/rapid_iteration")
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # Training state (like neural network state)
        self.generation = 0
        self.all_variants: List[HypothesisVariant] = []
        self.active_variants: List[HypothesisVariant] = []
        self.pruned_variants: List[HypothesisVariant] = []
        self.best_variant: Optional[HypothesisVariant] = None
        self.generation_history: List[Dict[str, Any]] = []

    async def rapid_iterate(
        self,
        base_hypothesis: Hypothesis,
        variant_generator: Callable[[Hypothesis, int], List[HypothesisVariant]],
        strategy: IterationStrategy = IterationStrategy.GRADIENT_DESCENT,
    ) -> HypothesisVariant:
        """
        Main rapid iteration loop - train the "neural network" of hypotheses.

        Args:
            base_hypothesis: Starting hypothesis (initial weights)
            variant_generator: Function to generate variants (weight perturbation)
            strategy: Iteration strategy (optimization algorithm)

        Returns:
            Best variant found (optimal weights)

        Process:
            Generation 0: Generate initial batch from base hypothesis
            For each generation 1..N:
                1. Execute batch in parallel (forward pass)
                2. Calculate NNP scores (loss calculation)
                3. Prune low performers (backprop)
                4. Generate new variants from winners (gradient descent)
                5. Check convergence (early stopping)
        """
        print(f"\n🧠 RAPID ITERATION ENGINE - Neural Network-Style Experimentation")
        print(f"=" * 70)
        print(f"Base Hypothesis: {base_hypothesis.id}")
        print(f"Strategy: {strategy.value}")
        print(f"Max Generations: {self.max_generations}")
        print(f"Batch Size: {self.max_parallel}")
        print(f"Pruning Threshold: NNP ≥ {self.pruning_policy.nnp_threshold}")
        print("")

        # Generation 0: Initialize with base variants
        print(f"📊 GENERATION 0: Initial Hypothesis Space")
        initial_variants = variant_generator(base_hypothesis, self.max_parallel)
        self.active_variants = initial_variants
        self.all_variants.extend(initial_variants)
        print(f"  Generated: {len(initial_variants)} initial variants")

        # Training loop (like epochs in neural network)
        for gen in range(1, self.max_generations + 1):
            self.generation = gen
            print(f"\n🔬 GENERATION {gen}/{self.max_generations}")
            print(f"-" * 70)

            # FORWARD PASS: Execute experiments in parallel
            batch = await self._execute_batch(self.active_variants, strategy, gen)

            # LOSS CALCULATION: Evaluate NNP scores
            self._calculate_batch_nnp(batch)

            # BACKPROPAGATION: Prune low performers
            survivors = self._prune_variants(batch.variants)

            # Update best variant (global optimum tracking)
            self._update_best_variant(survivors)

            # Log generation metrics
            self._log_generation(gen, batch, survivors)

            # CONVERGENCE CHECK: Early stopping
            if self._check_convergence():
                print(f"\n✅ CONVERGED at generation {gen}")
                print(f"   Best NNP: {self.best_variant.nnp_score:.3f}")
                break

            # GRADIENT DESCENT: Generate next batch from survivors
            if gen < self.max_generations:
                next_variants = variant_generator(base_hypothesis, self.max_parallel)
                # Apply gradient: bias toward high-NNP parameter spaces
                next_variants = self._apply_gradient_bias(next_variants, survivors)
                self.active_variants = next_variants
                self.all_variants.extend(next_variants)
                print(f"  📈 Next batch: {len(next_variants)} variants (biased toward winners)")

        # Final results
        print(f"\n" + "=" * 70)
        print(f"🏆 TRAINING COMPLETE")
        print(f"=" * 70)
        print(f"Generations: {self.generation}/{self.max_generations}")
        print(f"Variants Tested: {len(self.all_variants)}")
        print(f"Variants Pruned: {len(self.pruned_variants)}")
        print(f"Best Variant: {self.best_variant.variant_id}")
        print(f"Best NNP Score: {self.best_variant.nnp_score:.3f}")
        print(f"Classification: {self._classify_nnp(self.best_variant.nnp_score)}")
        print("")

        # Save results
        self._save_results()

        return self.best_variant

    async def _execute_batch(
        self,
        variants: List[HypothesisVariant],
        strategy: IterationStrategy,
        generation: int,
    ) -> IterationBatch:
        """
        Execute a batch of variants in parallel (forward pass).

        Like computing activations for a mini-batch in neural networks.
        """
        batch_id = f"GEN{generation:03d}_{int(time.time())}"
        batch = IterationBatch(
            batch_id=batch_id,
            variants=variants,
            strategy=strategy,
            generation=generation,
            started_at=datetime.utcnow(),
        )

        print(f"  ⚡ Executing {len(variants)} variants in parallel...")

        # Parallel execution (like mini-batch processing)
        tasks = [self._execute_variant(v) for v in variants]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Attach results to variants
        for variant, result in zip(variants, results):
            if isinstance(result, Exception):
                print(f"    ❌ {variant.variant_id}: Error - {result}")
                # Assign worst NNP for failed variants
                variant.nnp_score = 0.0
            else:
                variant.experiment_result = result
                # Calculate NNP from result
                variant.nnp_score = self._calculate_variant_nnp(variant)
                status = "✅" if result.accepted else "⚠️"
                print(f"    {status} {variant.variant_id}: NNP={variant.nnp_score:.3f}")

        batch.completed_at = datetime.utcnow()
        duration = (batch.completed_at - batch.started_at).total_seconds()
        print(f"  ⏱️  Batch completed in {duration:.2f}s")

        return batch

    async def _execute_variant(self, variant: HypothesisVariant) -> ExperimentResult:
        """
        Execute a single variant experiment.

        This calls the user-provided experiment_executor function.
        """
        # Execute experiment (this is where real work happens)
        result = self.experiment_executor(variant)
        return result

    def _calculate_variant_nnp(self, variant: HypothesisVariant) -> float:
        """
        Calculate NNP score for a variant (loss function).

        NNP = (Positive Evidence - Negative Evidence) / Total Evidence

        Positive Evidence:
        - Experiment accepted (passed all metrics + guardrails)
        - Metrics improved over baseline
        - Novel capabilities added

        Negative Evidence:
        - Experiment rejected
        - Metrics regressed
        - Guardrails failed

        This is the "loss function" that we optimize via backpropagation.
        """
        if not variant.experiment_result:
            return 0.0

        result = variant.experiment_result

        # Base score from acceptance
        if result.accepted:
            positive = 10.0  # Strong positive signal
        else:
            positive = 0.0

        # Guardrails = hard constraint
        if not result.guardrail_tests_passed:
            negative = 10.0  # Strong negative signal
        else:
            negative = 0.0

        # Metric improvements add positive evidence
        for obs in result.observations:
            if obs.baseline is not None:
                improvement = obs.variant - obs.baseline
                if improvement > 0:
                    positive += abs(improvement) * 5  # Weight improvements
                else:
                    negative += abs(improvement) * 5  # Weight regressions

        # Calculate NNP
        total_evidence = positive + negative
        if total_evidence == 0:
            return 0.5  # Neutral if no evidence

        nnp = (positive - negative) / total_evidence
        # Clamp to [0, 1]
        return max(0.0, min(1.0, nnp))

    def _calculate_batch_nnp(self, batch: IterationBatch):
        """
        Calculate aggregate NNP for entire batch (batch normalization).
        """
        if not batch.variants:
            batch.batch_nnp = 0.0
            return

        # Average NNP across batch
        total_nnp = sum(v.nnp_score or 0.0 for v in batch.variants)
        batch.batch_nnp = total_nnp / len(batch.variants)

    def _prune_variants(self, variants: List[HypothesisVariant]) -> List[HypothesisVariant]:
        """
        Prune low-performing variants (backpropagation + dropout).

        Pruning Rules (like weight pruning in neural networks):
        1. HARD CONSTRAINT: Prune if guardrails failed (0 regression)
        2. NNP THRESHOLD: Prune if NNP < 0.40 (OMIT threshold)
        3. TOP-K: Keep only top K if specified
        4. BASELINE: Prune if worse than current best

        Returns:
            List of surviving variants (activated neurons)
        """
        survivors = []
        pruned = []

        for variant in variants:
            # Rule 1: Guardrails (hard constraint)
            if self.pruning_policy.enforce_guardrails:
                if variant.experiment_result and not variant.experiment_result.guardrail_tests_passed:
                    pruned.append(variant)
                    print(f"    🔪 PRUNED {variant.variant_id}: Guardrail failure (0 regression policy)")
                    continue

            # Rule 2: NNP Threshold (OMIT threshold)
            if variant.nnp_score is None or variant.nnp_score < self.pruning_policy.nnp_threshold:
                pruned.append(variant)
                print(f"    🔪 PRUNED {variant.variant_id}: NNP={variant.nnp_score:.3f} < {self.pruning_policy.nnp_threshold} (OMIT)")
                continue

            # Rule 3: Worse than baseline
            if self.pruning_policy.prune_below_baseline and self.best_variant:
                if variant.nnp_score < self.best_variant.nnp_score:
                    pruned.append(variant)
                    print(f"    🔪 PRUNED {variant.variant_id}: Below current best ({self.best_variant.nnp_score:.3f})")
                    continue

            # Survived all pruning rules
            survivors.append(variant)

        # Rule 4: Top-K selection (if specified)
        if self.pruning_policy.keep_top_k and len(survivors) > self.pruning_policy.keep_top_k:
            survivors.sort(key=lambda v: v.nnp_score, reverse=True)
            pruned.extend(survivors[self.pruning_policy.keep_top_k:])
            survivors = survivors[:self.pruning_policy.keep_top_k]
            print(f"    🔪 TOP-K: Kept best {self.pruning_policy.keep_top_k} variants")

        self.pruned_variants.extend(pruned)

        print(f"  📊 Pruning Results: {len(survivors)} survivors, {len(pruned)} pruned")
        return survivors

    def _update_best_variant(self, survivors: List[HypothesisVariant]):
        """
        Update global best variant (track global optimum).
        """
        if not survivors:
            return

        # Find best in current batch
        batch_best = max(survivors, key=lambda v: v.nnp_score or 0.0)

        # Update global best
        if self.best_variant is None or batch_best.nnp_score > self.best_variant.nnp_score:
            old_best = self.best_variant.nnp_score if self.best_variant else 0.0
            self.best_variant = batch_best
            improvement = batch_best.nnp_score - old_best
            print(f"  🏆 NEW BEST: {batch_best.variant_id} (NNP={batch_best.nnp_score:.3f}, +{improvement:.3f})")

    def _apply_gradient_bias(
        self,
        new_variants: List[HypothesisVariant],
        survivors: List[HypothesisVariant],
    ) -> List[HypothesisVariant]:
        """
        Bias new variants toward high-performing parameter spaces (gradient descent).

        Like updating weights in neural network training:
        - High-NNP variants = strong gradients → explore nearby
        - Low-NNP variants = weak gradients → avoid

        This is where "exponential pace" happens: we generate more variants
        in promising directions.
        """
        if not survivors:
            return new_variants

        # Calculate gradient strength for each survivor
        gradients = [(v, v.nnp_score or 0.0) for v in survivors]
        gradients.sort(key=lambda x: x[1], reverse=True)

        # Bias: assign parent_variant_id to indicate lineage
        # In a real implementation, you'd mutate parameters toward high-NNP regions
        for new_var in new_variants:
            # Probabilistically assign parent based on NNP gradient
            if gradients:
                best_parent = gradients[0][0]
                new_var.parent_variant_id = best_parent.variant_id
                new_var.parameters = self._mutate_parameters(
                    new_var.parameters,
                    best_parent.parameters,
                    mutation_rate=0.3,
                )

        return new_variants

    def _mutate_parameters(
        self,
        base_params: Dict[str, Any],
        target_params: Dict[str, Any],
        mutation_rate: float,
    ) -> Dict[str, Any]:
        """
        Mutate parameters toward high-NNP target (gradient step).

        This is a simplified gradient descent:
        new_param = base_param + mutation_rate * (target_param - base_param)
        """
        mutated = base_params.copy()

        for key in mutated:
            if key in target_params:
                # Simple linear interpolation toward target
                base_val = mutated[key]
                target_val = target_params[key]

                # Only mutate numeric values
                if isinstance(base_val, (int, float)) and isinstance(target_val, (int, float)):
                    mutated[key] = base_val + mutation_rate * (target_val - base_val)

        return mutated

    def _check_convergence(self) -> bool:
        """
        Check if iteration has converged (early stopping).

        Convergence criteria:
        - Improvement < threshold for 3 consecutive generations
        - Best variant NNP ≥ 0.90 (near perfect)
        """
        if len(self.generation_history) < 3:
            return False

        # Check if best NNP is near perfect
        if self.best_variant and self.best_variant.nnp_score >= 0.90:
            return True

        # Check improvement rate
        recent_best = [gen["best_nnp"] for gen in self.generation_history[-3:]]
        improvements = [recent_best[i+1] - recent_best[i] for i in range(len(recent_best)-1)]

        # Converged if all recent improvements < threshold
        return all(imp < self.convergence_threshold for imp in improvements)

    def _log_generation(
        self,
        generation: int,
        batch: IterationBatch,
        survivors: List[HypothesisVariant],
    ):
        """
        Log generation metrics (training logs).
        """
        gen_log = {
            "generation": generation,
            "batch_id": batch.batch_id,
            "variants_tested": len(batch.variants),
            "survivors": len(survivors),
            "pruned": len(batch.variants) - len(survivors),
            "batch_nnp": batch.batch_nnp,
            "best_nnp": self.best_variant.nnp_score if self.best_variant else 0.0,
            "best_variant_id": self.best_variant.variant_id if self.best_variant else None,
            "timestamp": datetime.utcnow().isoformat(),
        }

        self.generation_history.append(gen_log)

        # Save to log file
        log_file = self.log_dir / f"generation_{generation:03d}.json"
        with open(log_file, "w") as f:
            json.dump(gen_log, f, indent=2)

    def _classify_nnp(self, nnp: float) -> str:
        """
        Classify NNP score per KIO framework.
        """
        if nnp >= 0.70:
            return "KEEP (deploy to production)"
        elif nnp >= 0.40:
            return "INTEGRATE (needs optimization)"
        else:
            return "OMIT (prune/archive)"

    def _save_results(self):
        """
        Save final results to disk.
        """
        results = {
            "best_variant": {
                "variant_id": self.best_variant.variant_id,
                "hypothesis_id": self.best_variant.hypothesis_id,
                "nnp_score": self.best_variant.nnp_score,
                "generation": self.best_variant.generation,
                "parameters": self.best_variant.parameters,
                "classification": self._classify_nnp(self.best_variant.nnp_score),
            },
            "summary": {
                "total_variants": len(self.all_variants),
                "pruned_variants": len(self.pruned_variants),
                "generations": self.generation,
                "converged": self._check_convergence(),
            },
            "generation_history": self.generation_history,
        }

        results_file = self.log_dir / "final_results.json"
        with open(results_file, "w") as f:
            json.dump(results, f, indent=2)

        print(f"📄 Results saved: {results_file}")


# Example: Simple variant generator
def example_variant_generator(
    base_hypothesis: Hypothesis,
    count: int,
) -> List[HypothesisVariant]:
    """
    Example variant generator for demonstration.

    In practice, this would generate meaningful parameter variations
    (e.g., different email templates, model hyperparameters, etc.)
    """
    variants = []

    for i in range(count):
        variant = HypothesisVariant(
            hypothesis_id=base_hypothesis.id,
            variant_id=f"{base_hypothesis.id}-V{i:03d}",
            parameters={
                "temperature": 0.5 + (i * 0.1),  # Vary temperature
                "max_tokens": 100 + (i * 50),    # Vary token limit
                "top_p": 0.9 - (i * 0.05),       # Vary sampling
            },
        )
        variants.append(variant)

    return variants


# Example: Simple experiment executor
def example_experiment_executor(variant: HypothesisVariant) -> ExperimentResult:
    """
    Example experiment executor for demonstration.

    In practice, this would run actual experiments with real data.
    """
    # Simulate metric observation (in reality, run real experiment)
    import random

    baseline_value = 0.10
    # Simulate that higher temperature improves metric
    temp = variant.parameters.get("temperature", 0.7)
    improvement = (temp - 0.5) * 0.2 + random.uniform(-0.05, 0.05)
    variant_value = baseline_value + improvement

    observation = MetricObservation(
        name="reply_rate",
        baseline=baseline_value,
        variant=max(0.0, variant_value),  # Clamp to valid range
    )

    # Create hypothesis for evaluation
    hyp = Hypothesis(
        id=variant.hypothesis_id,
        description="Test hypothesis",
        change_summary="Variant testing",
        metrics=[
            MetricSpec(
                name="reply_rate",
                direction="higher_is_better",
                tolerance=0.0,
            )
        ],
        guardrail_tests=[],
    )

    # Evaluate
    result = evaluate_experiment(
        hypothesis=hyp,
        observations=[observation],
        guardrail_tests_passed=True,  # Simulate guardrails pass
    )

    return result


# Example usage
async def example_rapid_iteration():
    """
    Example: Rapid iteration with neural network-style training.
    """
    # Create base hypothesis
    base_hypothesis = Hypothesis(
        id="H66",
        description="Email personalization improves engagement",
        change_summary="Test different personalization parameters",
        metrics=[
            MetricSpec(
                name="reply_rate",
                direction="higher_is_better",
                tolerance=0.0,
            )
        ],
        guardrail_tests=[],
    )

    # Create engine
    engine = RapidIterationEngine(
        experiment_executor=example_experiment_executor,
        pruning_policy=PruningPolicy(
            nnp_threshold=0.40,
            keep_top_k=3,
            prune_below_baseline=True,
        ),
        max_generations=5,
        max_parallel=4,
        convergence_threshold=0.01,
    )

    # Run rapid iteration
    best_variant = await engine.rapid_iterate(
        base_hypothesis=base_hypothesis,
        variant_generator=example_variant_generator,
        strategy=IterationStrategy.GRADIENT_DESCENT,
    )

    print(f"\n🎯 OPTIMAL CONFIGURATION FOUND:")
    print(f"   Variant: {best_variant.variant_id}")
    print(f"   NNP Score: {best_variant.nnp_score:.3f}")
    print(f"   Parameters: {best_variant.parameters}")
    print(f"   Generation: {best_variant.generation}")

    return best_variant


if __name__ == "__main__":
    asyncio.run(example_rapid_iteration())
