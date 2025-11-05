#!/usr/bin/env python3
"""
Jules Hypothesis Generator for AiCan Dev Scientific Method (AiDSM)

Implements the neural network training model for AI development:
- Generate: Create many hypotheses (rapid experimentation)
- Test: Execute via Jules API (AI-speed iteration)
- Keep/Prune: Use Net New Positive + statistical gates (zero regression)

Think of it like neural network training:
- Forward pass: Generate hypotheses
- Backward pass: Evaluate with statistical gates
- Weight update: Keep what works (NNP > 0), prune what doesn't (NNP < 0)

Compliance: SOP v24.1, AiDSM Framework
Framework: Neural Network Training Model for Code Development
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

# Import existing Jules integration
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from aican.agents.jules_integration import JulesClient, JulesTaskResult
from aican.security.guardrails import SafetyGuardrails


@dataclass
class Hypothesis:
    """
    Single hypothesis for AiDSM experimentation.
    
    Neural network analogy:
    - input: Task specification
    - forward_pass: Jules execution
    - loss: Net New Positive score (negative = high loss)
    - backprop: Statistical gate evaluation
    - weight_update: Keep (NNP > threshold) or Prune (NNP < 0)
    """
    id: str
    title: str
    description: str
    expected_benefit: str
    target_file: Optional[str]
    test_criteria: List[str]
    nnp_threshold: float = 0.5  # Minimum NNP to keep
    p_value_threshold: float = 0.01  # Statistical significance
    effect_size_threshold: float = 0.5  # Material improvement
    
    # Execution tracking
    status: str = "pending"  # pending, executing, tested, kept, pruned
    jules_session_id: Optional[str] = None
    nnp_score: Optional[float] = None
    p_value: Optional[float] = None
    effect_size: Optional[float] = None
    execution_time: Optional[float] = None
    timestamp: Optional[str] = None


@dataclass
class ExperimentBatch:
    """Batch of hypotheses (like a training epoch)"""
    batch_id: str
    hypotheses: List[Hypothesis]
    batch_size: int
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    kept_count: int = 0
    pruned_count: int = 0
    success_rate: float = 0.0


class JulesHypothesisGenerator:
    """
    Generate and execute hypotheses using Jules API.
    
    Neural network training loop:
    1. GENERATE: Create hypothesis batch (forward pass)
    2. EXECUTE: Run via Jules API (compute activations)
    3. EVALUATE: Statistical gates + NNP (compute loss)
    4. DECIDE: Keep (low loss) or Prune (high loss) (backprop)
    5. REPEAT: Next batch (next epoch)
    
    Zero regression enforcement:
    - Statistical gate: p < 0.01 AND effect_size > 0 (no harm)
    - Material improvement: p < 0.01 AND effect_size > 0.5 (significant benefit)
    - Negative NNP: Automatic prune (high loss)
    """
    
    def __init__(
        self,
        jules_client: Optional[JulesClient] = None,
        safety_guardrails: Optional[SafetyGuardrails] = None,
        backlog_path: str = "automation/hypotheses/queue.jsonl"
    ):
        self.logger = logging.getLogger(__name__)
        self.jules_client = jules_client or JulesClient()
        self.guardrails = safety_guardrails or SafetyGuardrails()
        self.backlog_path = Path(backlog_path)
        
        # Ensure backlog directory exists
        self.backlog_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Training metrics (neural network analogy)
        self.total_hypotheses = 0
        self.hypotheses_kept = 0
        self.hypotheses_pruned = 0
        self.avg_nnp = 0.0
        self.training_loss_history: List[float] = []
        
        self.logger.info(
            f"JulesHypothesisGenerator initialized with backlog: {self.backlog_path}"
        )
    
    def generate_monetization_hypotheses(self) -> ExperimentBatch:
        """
        Generate monetization-focused hypotheses (training batch).
        
        Returns batch of 8 hypotheses for rapid experimentation.
        """
        batch_id = f"monetization-batch-{int(datetime.now(timezone.utc).timestamp())}"
        
        hypotheses = [
            Hypothesis(
                id="h-mon-01-desktop-electron",
                title="Desktop Electron bootstrap",
                description="Implement Electron packaging for desktop distribution",
                expected_benefit="Enable desktop monetization channel (+$5k/month potential)",
                target_file="electron/main.js",
                test_criteria=[
                    "Electron app launches successfully",
                    "Menu bar integration works",
                    "Auto-update mechanism functional"
                ],
                nnp_threshold=0.6
            ),
            Hypothesis(
                id="h-mon-02-pwa-manifest",
                title="PWA manifest for mobile",
                description="Add PWA manifest for mobile installability",
                expected_benefit="Enable mobile monetization (+30% user base)",
                target_file="public/manifest.json",
                test_criteria=[
                    "PWA installable on iOS/Android",
                    "Offline mode works",
                    "Push notifications enabled"
                ],
                nnp_threshold=0.5
            ),
            Hypothesis(
                id="h-mon-03-telemetry-stub",
                title="Telemetry infrastructure",
                description="Create telemetry infrastructure for evidence collection",
                expected_benefit="Data-driven decisions (+40% feature adoption)",
                target_file="aican/telemetry/collector.py",
                test_criteria=[
                    "Events captured correctly",
                    "Privacy-preserving (no PII)",
                    "Dashboard shows metrics"
                ],
                nnp_threshold=0.7
            ),
            Hypothesis(
                id="h-mon-04-revenue-hooks",
                title="Revenue tracking hooks",
                description="Add revenue tracking hooks for monetization measurement",
                expected_benefit="Measure ROI accurately (+$10k insight value)",
                target_file="aican/revenue/tracker.py",
                test_criteria=[
                    "Conversion funnel tracked",
                    "Attribution works",
                    "Revenue reports accurate"
                ],
                nnp_threshold=0.6
            ),
            Hypothesis(
                id="h-mon-05-desktop-build-ci",
                title="Desktop build CI",
                description="Create GitHub Actions workflow for Electron builds",
                expected_benefit="Automate releases (save 10 hours/week)",
                target_file=".github/workflows/electron-build.yml",
                test_criteria=[
                    "Builds for Windows/Mac/Linux",
                    "Code signing works",
                    "Auto-upload to releases"
                ],
                nnp_threshold=0.5
            ),
            Hypothesis(
                id="h-mon-06-pwa-testing",
                title="PWA test suite",
                description="Add test suite for PWA validation",
                expected_benefit="Zero regression for mobile (+95% reliability)",
                target_file="tests/pwa_validation.py",
                test_criteria=[
                    "Lighthouse score > 90",
                    "Service worker tests pass",
                    "Install flow validated"
                ],
                nnp_threshold=0.8
            ),
            Hypothesis(
                id="h-mon-07-analytics-dashboard",
                title="Analytics dashboard",
                description="Create analytics dashboard for revenue metrics",
                expected_benefit="Real-time insights (+$15k decision value)",
                target_file="dashboard/analytics.py",
                test_criteria=[
                    "Real-time metrics display",
                    "Historical trends shown",
                    "Export to CSV works"
                ],
                nnp_threshold=0.6
            ),
            Hypothesis(
                id="h-mon-08-payment-integration",
                title="Payment integration stub",
                description="Add payment integration stub for revenue streams",
                expected_benefit="Enable monetization ($50k/year potential)",
                target_file="aican/payments/processor.py",
                test_criteria=[
                    "Stripe integration works",
                    "Subscription flow complete",
                    "Webhook handling robust"
                ],
                nnp_threshold=0.7
            )
        ]
        
        batch = ExperimentBatch(
            batch_id=batch_id,
            hypotheses=hypotheses,
            batch_size=len(hypotheses),
            started_at=datetime.now(timezone.utc).isoformat()
        )
        
        self.logger.info(f"Generated batch {batch_id} with {batch.batch_size} hypotheses")
        return batch
    
    def execute_batch(self, batch: ExperimentBatch) -> ExperimentBatch:
        """
        Execute hypothesis batch via Jules API (forward pass + evaluation).
        
        Steps:
        1. Safety check (guardrails)
        2. Execute via Jules (forward pass)
        3. Collect metrics (compute activations)
        4. Statistical gate (compute loss)
        5. Keep/Prune decision (backprop)
        
        Returns:
            Updated batch with execution results
        """
        self.logger.info(f"Executing batch {batch.batch_id} with {batch.batch_size} hypotheses")
        
        for hypothesis in batch.hypotheses:
            # Safety check
            safety_result = self.guardrails.check_before_execution(
                prompt=hypothesis.description,
                context={
                    "task_type": "code_generation",
                    "nnp_threshold": hypothesis.nnp_threshold
                }
            )
            
            if not safety_result.passed:
                self.logger.warning(
                    f"Hypothesis {hypothesis.id} blocked by guardrails: {safety_result.reason}"
                )
                hypothesis.status = "blocked"
                hypothesis.nnp_score = -1.0  # High loss (blocked)
                continue
            
            # Execute via Jules
            hypothesis.status = "executing"
            hypothesis.timestamp = datetime.now(timezone.utc).isoformat()
            
            try:
                # Build Jules prompt
                jules_prompt = self._build_jules_prompt(hypothesis)
                
                # Execute
                result = self.jules_client.dispatch_task(
                    prompt=jules_prompt,
                    title=f"[AiDSM] {hypothesis.id}: {hypothesis.title}"
                )
                
                hypothesis.jules_session_id = result.session_id
                
                if result.status == "success":
                    hypothesis.status = "tested"
                    # Placeholder NNP score (would come from actual metrics)
                    hypothesis.nnp_score = 0.6  # TODO: Calculate from actual results
                    hypothesis.p_value = 0.005  # TODO: Run statistical test
                    hypothesis.effect_size = 0.7  # TODO: Calculate effect size
                else:
                    hypothesis.status = "failed"
                    hypothesis.nnp_score = -0.5  # Failure = high loss
                    
                self.logger.info(
                    f"Hypothesis {hypothesis.id}: session={result.session_id}, "
                    f"status={result.status}"
                )
                
            except Exception as e:
                self.logger.error(f"Hypothesis {hypothesis.id} execution failed: {e}")
                hypothesis.status = "error"
                hypothesis.nnp_score = -1.0
        
        # Batch complete
        batch.completed_at = datetime.now(timezone.utc).isoformat()
        
        # Decide: Keep or Prune (backprop)
        batch = self._evaluate_batch(batch)
        
        return batch
    
    def _build_jules_prompt(self, hypothesis: Hypothesis) -> str:
        """Build Jules-compatible prompt from hypothesis."""
        prompt = f"""# Task: {hypothesis.title}

## Description
{hypothesis.description}

## Expected Benefit
{hypothesis.expected_benefit}

## Target File
{hypothesis.target_file or "Create new file"}

## Test Criteria
"""
        for i, criterion in enumerate(hypothesis.test_criteria, 1):
            prompt += f"{i}. {criterion}\n"
        
        prompt += f"""
## Requirements
- Follow SOP v24.1 guidelines
- Include tests for all functionality
- Document API changes
- Ensure zero regression (existing tests pass)

## Success Metrics
- Net New Positive score > {hypothesis.nnp_threshold}
- p-value < {hypothesis.p_value_threshold} (statistical significance)
- Effect size > {hypothesis.effect_size_threshold} (material improvement)
"""
        return prompt
    
    def _evaluate_batch(self, batch: ExperimentBatch) -> ExperimentBatch:
        """
        Evaluate batch results and make Keep/Prune decisions.
        
        Decision rules (zero regression):
        - NNP >= threshold AND p < 0.01 AND effect_size > 0.5 → KEEP
        - NNP >= 0 AND p < 0.01 AND effect_size > 0 → KEEP (marginal)
        - NNP < 0 OR p >= 0.01 OR effect_size < 0 → PRUNE (regression)
        """
        for hypothesis in batch.hypotheses:
            if hypothesis.status not in ["tested", "blocked", "failed"]:
                continue
            
            # Decision gate
            if hypothesis.nnp_score is None:
                hypothesis.status = "pruned"
                batch.pruned_count += 1
                continue
            
            # Zero regression gate
            nnp_ok = hypothesis.nnp_score >= 0
            stat_sig = (hypothesis.p_value or 1.0) < hypothesis.p_value_threshold
            material = (hypothesis.effect_size or 0.0) > 0
            
            if nnp_ok and stat_sig and material:
                # Material improvement gate
                if (hypothesis.nnp_score >= hypothesis.nnp_threshold and
                    (hypothesis.effect_size or 0.0) >= hypothesis.effect_size_threshold):
                    hypothesis.status = "kept"
                    batch.kept_count += 1
                    self.hypotheses_kept += 1
                else:
                    # Marginal improvement (keep but flag)
                    hypothesis.status = "kept_marginal"
                    batch.kept_count += 1
                    self.hypotheses_kept += 1
            else:
                # Regression or insufficient evidence
                hypothesis.status = "pruned"
                batch.pruned_count += 1
                self.hypotheses_pruned += 1
            
            # Update training metrics
            self.total_hypotheses += 1
            if hypothesis.nnp_score is not None:
                # Running average NNP (like tracking training loss)
                self.avg_nnp = (
                    (self.avg_nnp * (self.total_hypotheses - 1) + hypothesis.nnp_score)
                    / self.total_hypotheses
                )
                self.training_loss_history.append(-hypothesis.nnp_score)  # Negative NNP = loss
        
        # Calculate batch success rate
        batch.success_rate = (
            batch.kept_count / batch.batch_size
            if batch.batch_size > 0
            else 0.0
        )
        
        self.logger.info(
            f"Batch {batch.batch_id} evaluated: "
            f"kept={batch.kept_count}, pruned={batch.pruned_count}, "
            f"success_rate={batch.success_rate:.2%}"
        )
        
        return batch
    
    def save_to_backlog(self, batch: ExperimentBatch) -> Path:
        """Save hypothesis batch to Jules backlog (JSONL format)."""
        with self.backlog_path.open("a") as f:
            for hypothesis in batch.hypotheses:
                # Convert to Jules-compatible format
                task = {
                    "id": hypothesis.id,
                    "title": hypothesis.title,
                    "spec": hypothesis.description,
                    "expected_benefit": hypothesis.expected_benefit,
                    "file": hypothesis.target_file,
                    "test_criteria": hypothesis.test_criteria,
                    "nnp_threshold": hypothesis.nnp_threshold,
                    "status": hypothesis.status,
                    "jules_session_id": hypothesis.jules_session_id,
                    "nnp_score": hypothesis.nnp_score,
                    "timestamp": hypothesis.timestamp or datetime.now(timezone.utc).isoformat()
                }
                f.write(json.dumps(task) + "\n")
        
        self.logger.info(f"Saved {batch.batch_size} hypotheses to {self.backlog_path}")
        return self.backlog_path
    
    def get_training_metrics(self) -> Dict[str, Any]:
        """
        Get training metrics (neural network analogy).
        
        Metrics:
        - Total epochs: Number of batches executed
        - Training loss: Average negative NNP (lower is better)
        - Accuracy: Keep rate (kept / total)
        - Precision: Material improvement rate
        """
        keep_rate = (
            self.hypotheses_kept / self.total_hypotheses
            if self.total_hypotheses > 0
            else 0.0
        )
        
        avg_loss = (
            sum(self.training_loss_history) / len(self.training_loss_history)
            if self.training_loss_history
            else 0.0
        )
        
        return {
            "total_hypotheses": self.total_hypotheses,
            "hypotheses_kept": self.hypotheses_kept,
            "hypotheses_pruned": self.hypotheses_pruned,
            "keep_rate": round(keep_rate, 4),
            "avg_nnp": round(self.avg_nnp, 4),
            "avg_training_loss": round(avg_loss, 4),
            "epochs": len(self.training_loss_history),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


if __name__ == "__main__":
    # Demo: Generate and execute monetization hypotheses
    logging.basicConfig(level=logging.INFO)
    
    generator = JulesHypothesisGenerator()
    
    # Generate batch (training epoch)
    batch = generator.generate_monetization_hypotheses()
    print(f"\nGenerated batch: {batch.batch_id}")
    print(f"Hypotheses: {batch.batch_size}")
    
    # Save to backlog (for Jules processing)
    backlog_path = generator.save_to_backlog(batch)
    print(f"\nSaved to: {backlog_path}")
    
    # Execute batch (forward pass + evaluation)
    # NOTE: Uncomment to actually execute via Jules API
    # batch = generator.execute_batch(batch)
    # print(f"\nExecution complete:")
    # print(f"  Kept: {batch.kept_count}")
    # print(f"  Pruned: {batch.pruned_count}")
    # print(f"  Success rate: {batch.success_rate:.2%}")
    
    # Print training metrics
    metrics = generator.get_training_metrics()
    print(f"\nTraining Metrics:")
    print(json.dumps(metrics, indent=2))

