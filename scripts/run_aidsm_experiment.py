#!/usr/bin/env python3
"""
AiCan Dev Scientific Method (AiDSM) Experiment Runner

Neural Network Training Model for AI Development:
- Generate hypotheses (forward pass)
- Test via Jules API (compute activations)
- Evaluate with statistical gates (compute loss)
- Keep/Prune decisions (backprop)
- Iterate rapidly (epochs)

Goal: Exponential pace with zero regression

Usage:
    python scripts/run_aidsm_experiment.py --batch monetization --execute
    python scripts/run_aidsm_experiment.py --batch monetization --dry-run
"""

import sys
import argparse
import logging
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.agents.jules_hypothesis_generator import (
    JulesHypothesisGenerator,
    ExperimentBatch
)
from aican.security.guardrails import SafetyGuardrails


def setup_logging(verbose: bool = False):
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def run_monetization_batch(execute: bool = False, dry_run: bool = True):
    """
    Run monetization hypothesis batch.
    
    Args:
        execute: Execute via Jules API (requires JULES_API_KEY)
        dry_run: Only generate and save, don't execute
    """
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 70)
    logger.info("AiDSM EXPERIMENT: Monetization Batch")
    logger.info("Neural Network Training Model for AI Development")
    logger.info("=" * 70)
    
    # Initialize generator with safety guardrails
    guardrails = SafetyGuardrails(
        enable_llama_guard=True,
        enable_provider_rails=True,
        enable_regression_gate=True,
        strict_mode=False  # Allow warnings
    )
    
    generator = JulesHypothesisGenerator(
        safety_guardrails=guardrails
    )
    
    # Generate batch (training epoch)
    logger.info("\n📊 PHASE 1: GENERATE (Forward Pass)")
    batch = generator.generate_monetization_hypotheses()
    logger.info(f"Generated batch: {batch.batch_id}")
    logger.info(f"Hypotheses: {batch.batch_size}")
    
    for i, h in enumerate(batch.hypotheses, 1):
        logger.info(
            f"  {i}. {h.id}: {h.title} "
            f"(NNP threshold: {h.nnp_threshold})"
        )
    
    # Save to backlog (for Jules processing)
    logger.info("\n💾 PHASE 2: SAVE TO BACKLOG")
    backlog_path = generator.save_to_backlog(batch)
    logger.info(f"Saved to: {backlog_path}")
    logger.info(f"Format: JSONL (Jules-compatible)")
    
    # Execute if requested
    if execute and not dry_run:
        logger.info("\n⚡ PHASE 3: EXECUTE (AI-Speed Iteration)")
        logger.info("Executing hypotheses via Jules API...")
        batch = generator.execute_batch(batch)
        
        logger.info("\n📈 PHASE 4: EVALUATE (Compute Loss)")
        logger.info("Statistical gates + Net New Positive scoring...")
        
        logger.info("\n✅ PHASE 5: DECIDE (Backprop)")
        logger.info(f"Kept: {batch.kept_count}/{batch.batch_size}")
        logger.info(f"Pruned: {batch.pruned_count}/{batch.batch_size}")
        logger.info(f"Success rate: {batch.success_rate:.2%}")
        
        # Training metrics
        metrics = generator.get_training_metrics()
        logger.info("\n📊 Training Metrics (Neural Network Analogy)")
        logger.info(f"  Total hypotheses: {metrics['total_hypotheses']}")
        logger.info(f"  Keep rate (accuracy): {metrics['keep_rate']:.2%}")
        logger.info(f"  Avg NNP (negative loss): {metrics['avg_nnp']:.4f}")
        logger.info(f"  Avg training loss: {metrics['avg_training_loss']:.4f}")
    
    elif dry_run:
        logger.info("\n🔍 DRY RUN MODE")
        logger.info("Hypotheses generated and saved to backlog")
        logger.info("To execute, run with: --execute (requires JULES_API_KEY)")
    
    # Next steps
    logger.info("\n⏭️ NEXT STEPS:")
    if dry_run:
        logger.info("1. Review hypotheses in: automation/hypotheses/queue.jsonl")
        logger.info("2. Run with --execute to dispatch to Jules API")
        logger.info("3. Monitor Jules sessions in dashboard")
        logger.info("4. Statistical gates will auto-evaluate results")
    else:
        logger.info("1. Monitor Jules sessions")
        logger.info("2. Review PRs created by Jules")
        logger.info("3. Statistical gates auto-run on PR")
        logger.info("4. Keep/Prune decisions enforced")
    
    logger.info("\n✅ EXPERIMENT COMPLETE")
    logger.info(f"Framework: AiCan Dev Scientific Method (AiDSM)")
    logger.info(f"Model: Neural Network Training for Code Development")
    logger.info(f"Goal: Exponential pace + Zero regression")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="AiDSM Experiment Runner - Neural Network Training for AI Development"
    )
    
    parser.add_argument(
        "--batch",
        choices=["monetization", "performance", "features"],
        default="monetization",
        help="Hypothesis batch to run"
    )
    
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute via Jules API (requires JULES_API_KEY)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Dry run mode (generate only, don't execute)"
    )
    
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Verbose logging"
    )
    
    args = parser.parse_args()
    
    setup_logging(args.verbose)
    
    # Override dry-run if execute is specified
    if args.execute:
        args.dry_run = False
    
    # Run selected batch
    if args.batch == "monetization":
        run_monetization_batch(execute=args.execute, dry_run=args.dry_run)
    else:
        print(f"Batch type '{args.batch}' not yet implemented")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

