#!/usr/bin/env python3
"""
aican/adsm/run.py

ADSM CLI Runner - Main entrypoint for experiment execution

Usage:
    python -m aican.adsm.run              # Run all experiments
    python -m aican.adsm.run H59          # Run only H59 experiments
    python -m aican.adsm.run --help       # Show help

Exit codes:
    0: All experiments passed
    1: One or more experiments failed
"""

import sys
import argparse
from aican.adsm.evals.harness import run_all_experiments


def main() -> None:
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="AiCan Dev Scientific Method (ADSM) Experiment Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m aican.adsm.run              # Run all experiments
  python -m aican.adsm.run H59          # Run only H59 experiments
  python -m aican.adsm.run H60          # Run only H60 experiments

Exit codes:
  0: All experiments passed (safe to merge)
  1: One or more experiments failed (BLOCK merge)

Guardrails enforced:
  - G1: Hypothesis discipline
  - G2: Experiment design before rollout
  - G3: Measurement defined before merge
  - G4: Bus-first logging
  - G5: Zero regression on protected metrics
        """
    )

    parser.add_argument(
        "hypothesis",
        nargs="?",
        help="Filter by hypothesis ID (e.g., H59, H60, H61, H62, H63)"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        import logging
        logging.basicConfig(level=logging.DEBUG)

    # Run experiments
    result = run_all_experiments(filter_hypothesis=args.hypothesis)

    # Exit with appropriate code
    sys.exit(0 if result["overall_pass"] else 1)


if __name__ == "__main__":
    main()
