#!/usr/bin/env python3
"""
Verification script for H62 Agent Consolidation System

Evidence-based functional testing without pytest dependency.
Tests actual functionality on real codebase.
"""

import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.consolidation_agent import AgentConsolidationSystem


def test_h62_functionality():
    """
    Verify H62 works on actual AiCan codebase.
    Following anti-hallucination protocol: test actual functionality, report exact results.
    """
    print("=" * 70)
    print("H62 AGENT CONSOLIDATION SYSTEM - FUNCTIONAL VERIFICATION")
    print("=" * 70)
    print()

    try:
        # Test 1: System Initialization
        print("[Test 1] Initializing H62 system...")
        system = AgentConsolidationSystem(".")
        print("✅ System initialized successfully")
        print()

        # Test 2: Fragmentation Analysis
        print("[Test 2] Analyzing codebase fragmentation...")
        analysis = system.analyze_fragmentation()

        print(f"   Total agent files: {analysis['total_agents']}")
        print(f"   Unique directories: {analysis['unique_directories']}")
        print(f"   Fragmentation score: {analysis['fragmentation_score']:.3f}")
        print(f"   Consolidation targets: {len(analysis['consolidation_targets'])}")

        assert analysis['total_agents'] > 0, "Should find agents in codebase"
        assert analysis['unique_directories'] > 0, "Should find directories"
        assert 0.0 <= analysis['fragmentation_score'] <= 1.0, "Score should be valid"

        print("✅ Fragmentation analysis completed successfully")
        print()

        # Test 3: Registry Building
        print("[Test 3] Building unified agent registry...")
        registry = system.build_unified_registry()

        print(f"   Registry version: {registry['version']}")
        print(f"   Module count: {len(registry['modules'])}")
        print(f"   Modules: {', '.join(registry['modules'].keys())}")

        assert registry is not None, "Registry should be created"
        assert len(registry['modules']) >= 5, "Registry should have modules"

        print("✅ Registry built successfully")
        print()

        # Test 4: Migration Planning
        print("[Test 4] Creating migration plan...")
        plan = system.plan_migration(analysis, registry)

        print(f"   Plan version: {plan['version']}")
        print(f"   Migration phases: {len(plan['phases'])}")
        print(f"   Success criteria: {len(plan['success_criteria'])}")

        for i, phase in enumerate(plan['phases'], 1):
            print(f"      Phase {i}: {phase['name']}")

        assert plan is not None, "Plan should be created"
        assert len(plan['phases']) == 5, "Plan should have 5 phases"

        print("✅ Migration plan created successfully")
        print()

        # Test 5: Impact Measurement
        print("[Test 5] Measuring consolidation impact...")
        metrics = system.measure_impact()

        print(f"   Directories before: {metrics.directories_before}")
        print(f"   Directories after: {metrics.directories_after}")
        print(f"   Total agents: {metrics.agents_total}")
        print(f"   Fragmentation reduction: {metrics.fragmentation_reduction*100:.1f}%")

        assert metrics.agents_total > 0, "Should measure agents"

        print("✅ Impact measurement completed successfully")
        print()

        # Test 6: Complete Workflow (Dry Run)
        print("[Test 6] Running complete consolidation workflow (dry run)...")
        result = system.run_consolidation_workflow(dry_run=True)

        print(f"   Status: {result['status']}")
        print(f"   Dry run: {result['dry_run']}")
        print(f"   Analysis completed: {'analysis' in result}")
        print(f"   Registry completed: {'registry' in result}")
        print(f"   Plan completed: {'migration_plan' in result}")
        print(f"   Metrics completed: {'metrics' in result}")

        assert result['status'] == 'completed', "Workflow should complete"
        assert result['dry_run'] is True, "Should be dry run"

        print("✅ Complete workflow executed successfully")
        print()

        # Summary
        print("=" * 70)
        print("VERIFICATION SUMMARY")
        print("=" * 70)
        print()
        print("✅ All 6 functional tests PASSED")
        print()
        print(f"H62 successfully analyzed {analysis['total_agents']} agents")
        print(f"across {analysis['unique_directories']} directories")
        print(f"with fragmentation score of {analysis['fragmentation_score']:.3f}")
        print()
        print("H62 Agent Consolidation System is FULLY FUNCTIONAL")
        print("=" * 70)

        return True

    except Exception as e:
        print()
        print("=" * 70)
        print(f"❌ VERIFICATION FAILED: {str(e)}")
        print("=" * 70)
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_h62_functionality()
    sys.exit(0 if success else 1)
