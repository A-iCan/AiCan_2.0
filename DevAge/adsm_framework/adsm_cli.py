#!/usr/bin/env python3
"""
ADSM CLI - Command-line interface for rapid experimentation
Usage:
  ./adsm_cli.py generate "Redis caching reduces latency 60%" --implementation "Add Redis layer" --test-plan "A/B n=100"
  ./adsm_cli.py test H001 --n 100 --successes 95
  ./adsm_cli.py outcome H001 --value 0.85 --cost 0.3 --reliability 0.95
  ./adsm_cli.py stats
"""

import sys
import argparse
from hypothesis_manager import (
    HypothesisManager, Hypothesis, TestResults, OutcomeScorer
)


def main():
    parser = argparse.ArgumentParser(description="ADSM CLI - Rapid AI Experimentation")
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Generate
    gen_parser = subparsers.add_parser('generate', help='Generate new hypothesis')
    gen_parser.add_argument('claim', help='Hypothesis claim')
    gen_parser.add_argument('--implementation', required=True, help='Implementation plan')
    gen_parser.add_argument('--test-plan', required=True, help='Test plan')
    gen_parser.add_argument('--risk', default='LOW', choices=['LOW', 'MEDIUM', 'HIGH'])
    gen_parser.add_argument('--reversible', type=bool, default=True)
    gen_parser.add_argument('--id', help='Hypothesis ID (auto-generated if not provided)')
    
    # Test
    test_parser = subparsers.add_parser('test', help='Record test results')
    test_parser.add_argument('hypothesis_id', help='Hypothesis ID')
    test_parser.add_argument('--n', type=int, required=True, help='Sample size')
    test_parser.add_argument('--successes', type=int, required=True, help='Number of successes')
    test_parser.add_argument('--p-value', type=float, help='P-value (auto-calculated if not provided)')
    test_parser.add_argument('--effect-size', type=float, help='Effect size')
    
    # Outcome
    outcome_parser = subparsers.add_parser('outcome', help='Calculate outcome score')
    outcome_parser.add_argument('hypothesis_id', help='Hypothesis ID')
    outcome_parser.add_argument('--value', type=float, required=True, help='Value score (0-1)')
    outcome_parser.add_argument('--cost', type=float, required=True, help='Cost score (0-1)')
    outcome_parser.add_argument('--reliability', type=float, required=True, help='Reliability (0-1)')
    
    # Stats
    subparsers.add_parser('stats', help='Show ADSM statistics')
    
    # List
    list_parser = subparsers.add_parser('list', help='List hypotheses')
    list_parser.add_argument('--status', help='Filter by status')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    manager = HypothesisManager()
    
    if args.command == 'generate':
        # Generate hypothesis ID if not provided
        if not args.id:
            stats = manager.get_statistics()
            args.id = f"H{stats['total_hypotheses'] + 1:03d}"
        
        hyp = Hypothesis(
            id=args.id,
            claim=args.claim,
            implementation=args.implementation,
            test_plan=args.test_plan,
            risk=args.risk,
            reversible=args.reversible
        )
        manager.generate(hyp)
        print(f"✅ Generated {hyp.id}: {hyp.claim}")
        print(f"   Implementation: {hyp.implementation}")
        print(f"   Test Plan: {hyp.test_plan}")
        print(f"   Risk: {hyp.risk} | Reversible: {hyp.reversible}")
    
    elif args.command == 'test':
        failures = args.n - args.successes
        
        # Auto-calculate p-value using binomial test if not provided
        if not args.p_value:
            try:
                from scipy.stats import binomtest
                result = binomtest(args.successes, args.n, 0.5, alternative='greater')
                args.p_value = result.pvalue
            except ImportError:
                # Fallback: simple approximation
                args.p_value = 0.001 if args.successes > args.n * 0.7 else 0.5
        
        # Auto-calculate effect size if not provided
        if not args.effect_size:
            args.effect_size = (args.successes / args.n) - 0.5
        
        results = TestResults(
            n=args.n,
            successes=args.successes,
            failures=failures,
            p_value=args.p_value,
            effect_size=args.effect_size
        )
        
        hyp = manager.test(args.hypothesis_id, results)
        print(f"✅ Tested {hyp.id}")
        print(f"   Samples: {results.n}")
        print(f"   Success Rate: {results.success_rate*100:.1f}%")
        print(f"   P-value: {results.p_value:.4f}")
        print(f"   Effect Size: {results.effect_size:.2f}")
        
        if results.is_valid_alpha:
            print(f"   ✅ Valid for Alpha (n≥30, p<0.05)")
        else:
            print(f"   ❌ Not yet valid (need n≥30 and p<0.05)")
        
        if results.is_valid_production:
            print(f"   ✅ Valid for Production (power≥0.80)")
        else:
            print(f"   ⚠️  Not production-ready yet")
    
    elif args.command == 'outcome':
        hyp = manager.outcome(
            args.hypothesis_id,
            args.value,
            args.cost,
            args.reliability
        )
        print(f"✅ Outcome for {hyp.id}")
        print(f"   Value: {hyp.value_score:.2f}")
        print(f"   Cost: {hyp.cost_score:.2f}")
        print(f"   Reliability: {hyp.reliability_score:.2f}")
        print(f"   Final Score: {hyp.final_score:.2f}")
        print(f"   Decision: {hyp.status}")
        
        if hyp.status == "KEEP":
            print(f"   🎉 KEEP → Deploy to production with canary!")
        elif hyp.status == "INTEGRATE":
            print(f"   🔧 INTEGRATE → Refine and retest")
        else:
            print(f"   ✂️  OMIT → Prune and document learnings")
    
    elif args.command == 'stats':
        stats = manager.get_statistics()
        print("📊 ADSM Statistics")
        print(f"   Total Hypotheses: {stats['total_hypotheses']}")
        print(f"   Keep: {stats['keep']} ({stats['keep_rate']*100:.1f}%)")
        print(f"   Integrate: {stats['integrate']}")
        print(f"   Omit: {stats['omit']}")
        print(f"   Testing: {stats['testing']}")
        print(f"   Generated: {stats['generated']}")
        print(f"   Avg Score: {stats['avg_score']:.2f}")
    
    elif args.command == 'list':
        hypotheses = manager._load_all_hypotheses()
        if args.status:
            hypotheses = [h for h in hypotheses if h.status == args.status]
        
        print(f"📋 Hypotheses ({len(hypotheses)})")
        for hyp in hypotheses:
            print(f"   {hyp.id} [{hyp.status}] - {hyp.claim[:60]}...")


if __name__ == "__main__":
    main()

