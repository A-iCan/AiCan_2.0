#!/usr/bin/env python3
"""
Anti-Hallucination Guard for MergeProof Experiment Detection

Purpose: Prevent false "0 P0 experiments" claims by:
1. Cross-validating experiment counts with independent EV calculations
2. Alerting on discrepancies between claimed and calculated values
3. Enforcing statistical rigor before making claims

Authority: SOP v25.2 § 0.0 Anti-Hallucination Protocol
Created: 2025-11-19
"""

import sys
import yaml
from pathlib import Path
from typing import Dict, List, Tuple
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent


def calculate_ev_per_hour(experiment: Dict) -> float:
    """
    Calculate Expected Value per hour for an experiment.

    Returns actual EV based on probability calculations, not claimed values.
    """
    time_cost = experiment.get('time_cost_hours', 0)

    if time_cost == 0:
        logger.warning(f"⚠️  Zero time cost for {experiment.get('id')}")
        return 0.0

    leads = experiment.get('expected_leads', 0)

    # Subscription model (e.g., Gumroad)
    if 'prob_lead_to_subscriber' in experiment:
        prob_sub = experiment.get('prob_lead_to_subscriber', 0)
        revenue = experiment.get('avg_deal_revenue', 0)
        ev = (leads * prob_sub * revenue) / time_cost
        return ev

    # One-time deal model (e.g., HN, LinkedIn)
    prob_call = experiment.get('prob_lead_to_call', 0)
    prob_deal = experiment.get('prob_call_to_deal', 0)
    revenue = experiment.get('avg_deal_revenue', 0)
    ev = (leads * prob_call * prob_deal * revenue) / time_cost

    return ev


def validate_experiment_detection(config_path: Path) -> Tuple[bool, Dict]:
    """
    Validate experiment detection with cross-verification.

    Returns:
        (is_valid, results_dict)
    """
    results = {
        'total_experiments': 0,
        'p0_by_field': 0,
        'p0_by_ev_threshold': 0,
        'experiments_with_ev': [],
        'discrepancies': [],
        'is_valid': True
    }

    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        mergeproof_config = config.get('mergeproof', {})
        experiments = mergeproof_config.get('experiments', [])
        p0_threshold = config.get('metadata', {}).get('p0_threshold_ev_per_hour', 150.0)

        results['total_experiments'] = len(experiments)

        # Method 1: Check for explicit priority field
        p0_by_field = [e for e in experiments if e.get('priority') == 'P0']
        results['p0_by_field'] = len(p0_by_field)

        # Method 2: Calculate EV and check against threshold
        for exp in experiments:
            exp_id = exp.get('id')
            ev = calculate_ev_per_hour(exp)

            is_p0_by_ev = ev >= p0_threshold
            is_p0_by_field = exp.get('priority') == 'P0'

            exp_result = {
                'id': exp_id,
                'ev_per_hour': round(ev, 2),
                'p0_by_ev': is_p0_by_ev,
                'p0_by_field': is_p0_by_field,
                'test_status': exp.get('test_status', 'N/A')
            }
            results['experiments_with_ev'].append(exp_result)

            if is_p0_by_ev:
                results['p0_by_ev_threshold'] += 1

            # Detect discrepancies
            if is_p0_by_ev != is_p0_by_field:
                discrepancy = {
                    'experiment': exp_id,
                    'ev': ev,
                    'p0_by_ev': is_p0_by_ev,
                    'p0_by_field': is_p0_by_field,
                    'issue': 'P0 status mismatch between EV calculation and priority field'
                }
                results['discrepancies'].append(discrepancy)
                results['is_valid'] = False

        # Cross-validation check
        if results['p0_by_field'] != results['p0_by_ev_threshold']:
            logger.warning(f"⚠️  ANTI-HALLUCINATION ALERT:")
            logger.warning(f"   P0 by field: {results['p0_by_field']}")
            logger.warning(f"   P0 by EV (≥${p0_threshold}/hr): {results['p0_by_ev_threshold']}")
            logger.warning(f"   DISCREPANCY DETECTED: Using EV calculation as source of truth")
            results['is_valid'] = False

        return results['is_valid'], results

    except Exception as e:
        logger.error(f"❌ Validation failed: {e}", exc_info=True)
        results['is_valid'] = False
        results['error'] = str(e)
        return False, results


def enforce_claim_validation(claimed_p0_count: int, config_path: Path) -> bool:
    """
    Enforce validation before allowing a claim about P0 experiment count.

    Returns True if claim is valid, False if claim is false.
    Raises exception if validation cannot be performed.
    """
    is_valid, results = validate_experiment_detection(config_path)

    actual_p0_count = results['p0_by_ev_threshold']

    logger.info("=" * 70)
    logger.info("ANTI-HALLUCINATION GUARD - CLAIM VALIDATION")
    logger.info("=" * 70)
    logger.info(f"Claimed P0 experiments: {claimed_p0_count}")
    logger.info(f"Calculated P0 experiments (EV-based): {actual_p0_count}")
    logger.info(f"Total experiments: {results['total_experiments']}")
    logger.info("")

    if claimed_p0_count != actual_p0_count:
        logger.error("❌ FALSE CLAIM DETECTED!")
        logger.error(f"   Claimed: {claimed_p0_count} P0 experiments")
        logger.error(f"   Actual: {actual_p0_count} P0 experiments")
        logger.error("")
        logger.error("Detailed breakdown:")
        for exp in results['experiments_with_ev']:
            status = "✅ P0" if exp['p0_by_ev'] else "⚠️  Not P0"
            logger.error(f"  {status} - {exp['id']}: ${exp['ev_per_hour']}/hr")
        logger.error("")
        logger.error("🚨 BLOCKING: Cannot proceed with false claim")
        return False

    logger.info("✅ Claim validated: Matches independent EV calculation")
    logger.info("")
    logger.info("P0 Experiments (EV-based):")
    for exp in results['experiments_with_ev']:
        if exp['p0_by_ev']:
            logger.info(f"  ✅ {exp['id']}: ${exp['ev_per_hour']}/hr ({exp['test_status']})")

    return True


def main():
    """CLI entrypoint for manual validation"""
    config_path = PROJECT_ROOT / "DevAge" / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"

    if not config_path.exists():
        logger.error(f"❌ Config not found: {config_path}")
        sys.exit(1)

    logger.info("Running anti-hallucination validation...")
    logger.info("")

    is_valid, results = validate_experiment_detection(config_path)

    if is_valid:
        logger.info("✅ VALIDATION PASSED")
        logger.info(f"   Total experiments: {results['total_experiments']}")
        logger.info(f"   P0 experiments: {results['p0_by_ev_threshold']}")
        sys.exit(0)
    else:
        logger.error("❌ VALIDATION FAILED")
        logger.error(f"   Discrepancies found: {len(results['discrepancies'])}")
        for disc in results['discrepancies']:
            logger.error(f"   - {disc['experiment']}: EV=${disc['ev']:.2f}/hr, {disc['issue']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
