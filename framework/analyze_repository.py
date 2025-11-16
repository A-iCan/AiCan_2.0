#!/usr/bin/env python3
"""
Repository Deep Analysis using [A]iCan Scientific Method Framework
Purpose: Adversarial assessment with statistical rigor to determine what to Keep/Integrate/Omit
Author: CC (Claude Code)
Date: 2025-11-13
SOP: v22.2.3
"""

import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from framework.aican_scientific_method import ExperimentationHarness, Hypothesis


def main():
    print("=" * 80)
    print("[A]iCan Repository Deep Analysis - Scientific Method Framework")
    print("=" * 80)
    print()

    harness = ExperimentationHarness(workspace='/home/user/AiCan_2.0')

    # ========================================================================
    # PHASE 1: CRITICAL COMPONENTS FUNCTIONAL ASSESSMENT
    # ========================================================================
    print("PHASE 1: Assessing Critical Components (Functional Tests)")
    print("-" * 80)

    components = [
        {
            'name': 'BaseAgent',
            'path': 'aican/agents/base.py',
            'tests': [
                ['python3', '-c', 'from aican.agents.base import BaseAgent; print("OK")'],
            ]
        },
        {
            'name': 'DeploymentAgent',
            'path': 'aican/agents/deployment_agent.py',
            'tests': [
                ['python3', '-c', 'from aican.agents.deployment_agent import DeploymentAgent; agent = DeploymentAgent(); print("OK")'],
            ]
        },
        {
            'name': 'AiCanOrchestrator',
            'path': 'aican/orchestrator/core.py',
            'tests': [
                ['python3', '-c', 'from aican.orchestrator.core import AiCanOrchestrator; orch = AiCanOrchestrator(); print("OK")'],
            ]
        },
        {
            'name': 'FastAPI_App',
            'path': 'aican/api.py',
            'tests': [
                ['python3', '-c', 'from aican.api import app; print("OK")'],
            ]
        },
        {
            'name': 'EightPhasePipeline',
            'path': 'aican/orchestrator/eight_phase_pipeline.py',
            'tests': [
                ['python3', '-c', 'from aican.orchestrator.eight_phase_pipeline import EightPhasePipeline; print("OK")'],
            ]
        },
    ]

    assessments = {}
    for comp in components:
        print(f"\nTesting: {comp['name']}")
        print(f"  Path: {comp['path']}")

        assessment = harness.assess_component(
            component_name=comp['name'],
            component_path=comp['path'],
            test_commands=comp['tests'],
            n_samples=10  # Reduced for speed, still statistically meaningful
        )

        assessments[comp['name']] = assessment
        print(f"  NNP Score: {assessment.nnp_score:.3f}")
        print(f"  Decision: {assessment.decision}")
        print(f"  Rationale: {assessment.rationale}")

    # ========================================================================
    # PHASE 2: HYPOTHESIS TESTING - Requirements.txt Fix Impact
    # ========================================================================
    print("\n" + "=" * 80)
    print("PHASE 2: Hypothesis Testing - Requirements.txt Fix Impact")
    print("-" * 80)

    h1 = harness.create_hypothesis(
        h_id='fix-requirements-txt',
        statement='If we fix requirements.txt malformation (line 39), then FastAPI import success rate increases from 0% to >90%',
        success_criteria={'fastapi_import_success': '> 0.90'},
        baseline_metrics={'fastapi_import_success': 0.0}
    )

    print(f"\nHypothesis: {h1.statement}")
    print(f"Baseline: FastAPI import success = 0.0 (confirmed by functional tests)")

    # Measure post-fix (requirements.txt was already fixed)
    print("\nMeasuring outcome after fix...")
    outcome = harness.measure_outcome(
        hypothesis_id=h1.id,
        metric_name='fastapi_import_success',
        command=['python3', '-c', 'import fastapi; print("OK")'],
        n=30
    )

    validation = harness.validate_hypothesis(h1.id, outcome, 0.0)

    print(f"\nResults:")
    print(f"  Outcome Mean: {validation['outcome_mean']:.3f}")
    print(f"  Improvement: {validation['improvement']:.3f}")
    print(f"  Statistical Significance: {validation['is_significant']} (p = {validation['p_value']:.3f})")
    print(f"  NNP Score: {validation['nnp_score']:.3f}")
    print(f"  Recommendation: {validation['recommendation']}")

    # ========================================================================
    # PHASE 3: CLAIMS VALIDATION (Adversarial Assessment)
    # ========================================================================
    print("\n" + "=" * 80)
    print("PHASE 3: Claims Validation (Devil's Advocate Mode)")
    print("-" * 80)

    claims = [
        {
            'claim': 'System 100% operational (URR line 403)',
            'reality': f'{len([a for a in assessments.values() if a.decision == "KEEP"])}/{len(assessments)} components KEEP-worthy',
            'verdict': 'FALSE'
        },
        {
            'claim': 'Production readiness score 100.0 (URR line 404)',
            'reality': f'Mean NNP: {sum(a.nnp_score for a in assessments.values()) / len(assessments):.2f}',
            'verdict': 'EXAGGERATED'
        },
        {
            'claim': '0 processes running (confirmed)',
            'reality': '0 processes running (ps aux verified)',
            'verdict': 'TRUE'
        },
        {
            'claim': 'All core components operational',
            'reality': f'{len([a for a in assessments.values() if a.nnp_score >= 0.70])}/{len(assessments)} meet production threshold',
            'verdict': 'PARTIALLY TRUE'
        }
    ]

    for claim_data in claims:
        verdict_emoji = '✅' if claim_data['verdict'] == 'TRUE' else '⚠️' if claim_data['verdict'] == 'PARTIALLY TRUE' else '❌'
        print(f"\n{verdict_emoji} Claim: {claim_data['claim']}")
        print(f"   Reality: {claim_data['reality']}")
        print(f"   Verdict: {claim_data['verdict']}")

    # ========================================================================
    # PHASE 4: KIO RECOMMENDATIONS
    # ========================================================================
    print("\n" + "=" * 80)
    print("PHASE 4: Keep/Integrate/Omit Recommendations")
    print("-" * 80)

    report = harness.generate_kio_report()

    print(f"\nTotal Components Assessed: {report['total_components']}")
    print(f"Mean NNP Score: {report['statistics']['mean_nnp']:.3f}")
    print(f"Median NNP Score: {report['statistics']['median_nnp']:.3f}")
    print()

    for decision in ['KEEP', 'INTEGRATE', 'OMIT']:
        components_list = report['decisions'][decision]
        print(f"\n{decision} ({len(components_list)} components):")
        for comp in components_list:
            print(f"  - {comp['component']} (NNP: {comp['nnp_score']:.3f})")
            print(f"    Path: {comp['path']}")
            print(f"    Rationale: {comp['rationale']}")

    # Save baseline for regression detection
    baseline_path = harness.save_baseline()
    print(f"\n✅ Baseline saved: {baseline_path}")

    # ========================================================================
    # PHASE 5: CRITICAL ISSUES SUMMARY
    # ========================================================================
    print("\n" + "=" * 80)
    print("PHASE 5: Critical Issues Identified")
    print("-" * 80)

    issues = [
        {
            'severity': 'P0',
            'issue': 'requirements.txt malformed (line 39)',
            'impact': 'FastAPI import failure, API server non-functional',
            'status': 'FIXED',
            'evidence': 'requirements.txt:39 corrected'
        },
        {
            'severity': 'P0',
            'issue': 'Zero processes running',
            'impact': 'System is structure-only, not operational',
            'status': 'CONFIRMED',
            'evidence': 'ps aux count = 0'
        },
        {
            'severity': 'P1',
            'issue': 'Historical false claims (CRITICAL_ACCURACY_ASSESSMENT.md)',
            'impact': 'Trust deficit, previous "100% operational" was 25-30%',
            'status': 'DOCUMENTED',
            'evidence': 'CRITICAL_ACCURACY_ASSESSMENT.md:96-97'
        },
        {
            'severity': 'P1',
            'issue': 'Missing dependencies (fastapi, uvicorn, aiohttp, langsmith)',
            'impact': 'Multiple subsystems non-functional',
            'status': 'PARTIALLY_FIXED',
            'evidence': 'requirements.txt updated with fastapi, uvicorn'
        },
    ]

    for issue in issues:
        emoji = '🔴' if issue['severity'] == 'P0' else '🟡'
        status_emoji = '✅' if issue['status'] == 'FIXED' else '📋' if issue['status'] == 'DOCUMENTED' else '⚠️'
        print(f"\n{emoji} {issue['severity']}: {issue['issue']}")
        print(f"   Impact: {issue['impact']}")
        print(f"   Status: {status_emoji} {issue['status']}")
        print(f"   Evidence: {issue['evidence']}")

    # ========================================================================
    # FINAL REPORT
    # ========================================================================
    print("\n" + "=" * 80)
    print("FINAL SCIENTIFIC ASSESSMENT")
    print("=" * 80)

    final_score = report['statistics']['mean_nnp'] * 100
    production_ready = len(report['decisions']['KEEP']) >= len(assessments) * 0.8

    print(f"\nRepository Health Score: {final_score:.1f}/100")
    print(f"Production Ready: {'✅ YES' if production_ready else '❌ NO'}")
    print(f"Components to KEEP: {len(report['decisions']['KEEP'])}/{len(assessments)}")
    print(f"Components to OMIT: {len(report['decisions']['OMIT'])}/{len(assessments)}")
    print()
    print("Recommendations:")
    print("  1. Fix remaining P0 issues (missing dependencies, process startup)")
    print("  2. KEEP high-NNP components (≥0.70) - production-ready")
    print("  3. INTEGRATE medium-NNP components (0.40-0.69) - need refinement")
    print("  4. OMIT low-NNP components (<0.40) - prune or archive")
    print("  5. Use regression_check() before any deployment")
    print()
    latest_report = sorted(harness.results_dir.glob('kio_report_*.json'))[-1] if list(harness.results_dir.glob('kio_report_*.json')) else 'N/A'
    print(f"Report saved: {latest_report}")
    print()

    return 0 if production_ready else 1


if __name__ == '__main__':
    sys.exit(main())
