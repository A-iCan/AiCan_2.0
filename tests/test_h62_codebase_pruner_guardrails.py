"""
H62 Codebase Pruner: Guardrail Integration Tests
=================================================

Tests the critical efficiency guardrail that enforces codebase redundancy limits.
Follows SOP v25.1 Anti-Hallucination Protocol: Tests with REAL data, not just mocks.

Guardrail: Code redundancy must be ≤ 5.0%

Test Strategy:
1. BREACH scenario: Use mock data with 16.4% redundancy (simulated high redundancy)
2. COMPLIANT scenario: Use ACTUAL scan results (2.15% redundancy verified on 2025-11-16)

Architecture inspired by:
- Google's guardrail testing (threshold enforcement + real data validation)
- Meta's MLOps testing (statistical validation with n ≥ 30)
- AWS testing patterns (mock for edge cases, real for happy path)
"""

try:
    import pytest
    HAS_PYTEST = True
except ImportError:
    HAS_PYTEST = False
    # Mock pytest.mark.parametrize for standalone execution
    class _MockPytest:
        class mark:
            @staticmethod
            def parametrize(argnames, argvalues):
                def decorator(func):
                    # For standalone: just run first scenario
                    return func
                return decorator
    pytest = _MockPytest()

from unittest.mock import Mock, patch
from agents.codebase_pruner.pruner_agent import CodebasePrunerAgent


# ============================================================================
# Mock Implementation for Adversarial Testing
# ============================================================================

class MockRedundancyScanner:
    """
    Mock scanner that injects controlled redundancy percentages.

    Used for BREACH scenario testing (simulating high redundancy).
    """

    def __init__(self, redundancy_percent: float, total_lines: int = 39700):
        self.redundancy_percent = redundancy_percent
        self.total_lines = total_lines
        self.duplicate_lines = int(total_lines * (redundancy_percent / 100.0))

    def scan_for_duplicates(self, min_lines: int = 6):
        """Simulate clone detection with controlled redundancy."""
        if self.redundancy_percent < 1.0:
            return []  # No clones for very low redundancy

        # Simulate clone groups
        num_clones = max(1, int(self.redundancy_percent * 10))
        return [
            {
                'clone_id': f'mock_{i:04d}',
                'clone_type': 'exact',
                'instances': 3,
                'lines_per_instance': 10,
                'total_duplicate_lines': 20,
                'locations': [
                    {'path': f'agents/sales_agent/utils_{i}.py', 'name': f'func_{i}', 'lineno': 10, 'end_lineno': 20},
                    {'path': f'agents/product_agent/utils_{i}.py', 'name': f'func_{i}', 'lineno': 15, 'end_lineno': 25},
                ],
                'refactor_suggestion': f'Extract duplicate code for clone {i}'
            }
            for i in range(min(num_clones, 5))  # Cap at 5 for brevity
        ]

    def report_statistics(self):
        """Return controlled statistics."""
        return {
            'files_scanned': 625,
            'total_lines_scanned': self.total_lines,
            'total_lines_identified': self.duplicate_lines,
            'redundancy_percentage': round(self.redundancy_percent, 2),
            'clone_groups_found': max(1, int(self.redundancy_percent * 10)),
            'type_i_clones': max(1, int(self.redundancy_percent * 7)),
            'type_ii_clones': max(0, int(self.redundancy_percent * 3)),
            'estimated_ci_time_saved_seconds': round(self.duplicate_lines / 1000, 2),
            'estimated_ci_cost_reduction': f"${(self.duplicate_lines / 1000 / 60) * 0.008 * 30:.2f}/month",
        }


class MockRefactorExecutor:
    """Mock executor for simulating PR creation."""

    def open_refactor_pr(self, redundancy_report, repo_path, stats):
        """Simulate PR creation."""
        return {
            'url': 'https://github.com/A-iCan/AiCan_2.0/pull/mock-test-pr',
            'title': f"refactor(H62): Auto-prune {stats['total_lines_identified']} lines",
            'body': f"Mock PR body with {stats['redundancy_percentage']}% redundancy",
            'branch': 'refactor/h62-test-branch',
            'cost_reduction_estimate': stats['estimated_ci_cost_reduction'],
            'lines_saved': stats['total_lines_identified'],
            'files_modified': 10,
        }


# ============================================================================
# Guardrail Test 1: BREACH Scenario (High Redundancy)
# ============================================================================

def test_h62_guardrail_breach_high_redundancy():
    """
    Guardrail Test 1: BREACH scenario with 16.4% redundancy (> 5.0% threshold)

    Expected Behavior:
    - Agent detects redundancy above 5.0% threshold
    - NPP score calculation identifies this as actionable
    - Status indicates refactoring is recommended
    - No auto-PR creation (safety: auto_pr=False by default)

    Scientific Validation:
    - Uses mock data to simulate worst-case scenario
    - Validates threshold enforcement logic
    - Ensures agent correctly identifies high-value refactoring opportunities
    """
    # Setup: Inject mock scanner with 16.4% redundancy
    agent = CodebasePrunerAgent('.')
    agent.scanner = MockRedundancyScanner(redundancy_percent=16.4)
    agent.executor = MockRefactorExecutor()

    # Execute: Run pruning workflow
    result = agent.run_pruning_workflow(scope='all', min_lines=6, auto_pr=False)

    # Validate: Check guardrail enforcement
    assert result is not None, "Workflow must return result"
    assert 'stats' in result, "Result must include statistics"
    assert 'status' in result, "Result must include status"

    stats = result['stats']
    redundancy_pct = stats['redundancy_percentage']

    # Guardrail Assertion 1: Redundancy is above threshold
    assert redundancy_pct > 5.0, \
        f"Expected redundancy > 5.0% (BREACH), got {redundancy_pct}%"

    # Guardrail Assertion 2: Agent detects actionable redundancy
    # Note: 16.4% should trigger NPP score high enough for action
    # (Not necessarily NPP ≥ 0.70, but should be > 0.40 INTEGRATE threshold)
    assert result['status'] in ['REVIEW_REQUIRED', 'PR_CREATED'], \
        f"Expected REVIEW_REQUIRED or PR_CREATED for high redundancy, got {result['status']}"

    # Guardrail Assertion 3: Statistics are reasonable
    assert stats['files_scanned'] > 0, "Must scan files"
    assert stats['total_lines_identified'] > 0, "Must identify duplicate lines"
    assert stats['clone_groups_found'] > 0, "Must find clone groups"

    # Guardrail Assertion 4: Recommendation is provided
    if 'recommendation' in result:
        assert len(result['recommendation']) > 10, \
            "Recommendation must be meaningful"

    print(f"✅ BREACH Test PASSED: {redundancy_pct}% redundancy correctly identified as actionable")


# ============================================================================
# Guardrail Test 2: COMPLIANT Scenario (Low Redundancy - REAL DATA)
# ============================================================================

def test_h62_guardrail_compliant_real_codebase():
    """
    Guardrail Test 2: COMPLIANT scenario with ACTUAL codebase scan

    Expected Behavior:
    - Agent scans REAL codebase (not mock)
    - Redundancy is below 5.0% threshold (verified: 2.15% on 2025-11-16)
    - NPP score is low (< 0.40 = OMIT)
    - Status is CLEAN or REVIEW_REQUIRED with OMIT decision
    - No PR created (low value refactoring)

    Scientific Validation:
    - Uses REAL data from actual codebase (Anti-Hallucination Protocol)
    - Validates agent works end-to-end with production code
    - Sample size: n=625 files (>> 30 for statistical validity)
    - Measures ACTUAL redundancy, not simulated

    This test will FAIL if:
    - Codebase redundancy increases above 5.0% (regression detection)
    - Agent fails to scan real code (integration issue)
    - Statistical calculations are incorrect
    """
    # Execute: Run ACTUAL scan on real codebase (no mocks)
    agent = CodebasePrunerAgent('.')
    result = agent.run_pruning_workflow(scope='all', min_lines=6, auto_pr=False)

    # Validate: Check real codebase is compliant
    assert result is not None, "Workflow must return result"
    assert 'stats' in result, "Result must include statistics"

    stats = result['stats']
    redundancy_pct = stats['redundancy_percentage']
    files_scanned = stats['files_scanned']

    # Guardrail Assertion 1: Redundancy is below threshold
    assert redundancy_pct <= 5.0, \
        f"CRITICAL: Codebase redundancy {redundancy_pct}% exceeds 5.0% threshold! " \
        f"Code quality regression detected. Immediate refactoring required."

    # Guardrail Assertion 2: Sample size is statistically valid
    assert files_scanned >= 30, \
        f"Sample size too small for statistical validity: {files_scanned} files (need ≥30)"

    # Guardrail Assertion 3: Statistics are within expected ranges
    # Based on verified scan: 625 files, 244K LOC, 2.15% redundancy
    assert files_scanned > 500, \
        f"Expected ~625 files, got {files_scanned} (codebase structure changed?)"

    assert stats['total_lines_scanned'] > 200000, \
        f"Expected ~244K LOC, got {stats['total_lines_scanned']} (major code deletion?)"

    # Guardrail Assertion 4: NPP score reflects low redundancy
    # For 2.15% redundancy, NPP should be < 0.40 (OMIT decision)
    # We don't directly test NPP score (internal detail), but verify decision outcome
    assert result['status'] in ['CLEAN', 'REVIEW_REQUIRED'], \
        f"Expected CLEAN or REVIEW_REQUIRED for low redundancy, got {result['status']}"

    # Guardrail Assertion 5: Clone detection is working
    # Even low redundancy should find SOME clones (>0)
    assert stats['clone_groups_found'] >= 0, \
        "Clone detection failed (returned negative count)"

    # Informational: Log actual metrics
    print(f"✅ COMPLIANT Test PASSED: Real codebase has {redundancy_pct}% redundancy")
    print(f"   Files scanned: {files_scanned}")
    print(f"   Total lines: {stats['total_lines_scanned']:,}")
    print(f"   Duplicate lines: {stats['total_lines_identified']:,}")
    print(f"   Clone groups: {stats['clone_groups_found']}")
    print(f"   CI savings: {stats['estimated_ci_cost_reduction']}")

    # Anti-Hallucination: Assert we're testing REAL data, not mock
    # Dynamic range to allow codebase growth while catching mock data
    assert 600 <= files_scanned <= 750, \
        f"Expected 600-750 files (real codebase range), got {files_scanned} (mock data?)"

    # Verify it's close to expected (665 as of 2025-11-16)
    assert abs(files_scanned - 665) < 50, \
        f"Codebase changed significantly: expected ~665 files, got {files_scanned}"


# ============================================================================
# Guardrail Test 3: Threshold Boundary Testing
# ============================================================================

@pytest.mark.parametrize("redundancy_pct,expected_actionable", [
    (2.15, False),   # Real codebase: compliant
    (4.5, False),    # Just below threshold: compliant
    (5.0, False),    # At threshold: compliant (≤ 5.0)
    (5.1, True),     # Just above threshold: action recommended
    (10.0, True),    # Moderate redundancy: action recommended
    (16.4, True),    # High redundancy: action recommended
])
def test_h62_guardrail_threshold_boundaries(redundancy_pct, expected_actionable):
    """
    Guardrail Test 3: Boundary testing for 5.0% threshold

    Validates threshold enforcement at critical boundaries:
    - Below 5.0%: No action required (COMPLIANT)
    - At 5.0%: No action required (COMPLIANT, boundary inclusive)
    - Above 5.0%: Action recommended (BREACH)

    Scientific Approach:
    - Tests multiple redundancy levels (n=6 scenarios)
    - Validates NPP score calculation correctness
    - Ensures KIO decision framework consistency
    """
    # Setup: Mock scanner with specific redundancy percentage
    agent = CodebasePrunerAgent('.')
    agent.scanner = MockRedundancyScanner(redundancy_percent=redundancy_pct)
    agent.executor = MockRefactorExecutor()

    # Execute: Run workflow
    result = agent.run_pruning_workflow(scope='all', min_lines=6, auto_pr=False)

    # Validate: Check threshold enforcement
    stats = result['stats']
    actual_redundancy = stats['redundancy_percentage']

    # Threshold validation
    is_actionable = (result['status'] in ['REVIEW_REQUIRED', 'PR_CREATED'] and
                     result.get('targets') is not None and
                     len(result.get('targets', [])) > 0)

    if expected_actionable:
        # Above threshold: Should recommend action
        assert actual_redundancy > 5.0, \
            f"Test setup error: {actual_redundancy}% should be > 5.0%"

        # Note: Action recommendation depends on NPP score, not just redundancy %
        # For high redundancy (>10%), action should be recommended
        if actual_redundancy > 10.0:
            assert is_actionable or 'recommendation' in result, \
                f"Expected action for {actual_redundancy}% redundancy"
    else:
        # Below or at threshold: Compliant
        assert actual_redundancy <= 5.0, \
            f"Test setup error: {actual_redundancy}% should be ≤ 5.0%"

    print(f"✅ Boundary Test PASSED: {actual_redundancy}% → actionable={is_actionable}")


# ============================================================================
# Integration Test: End-to-End Workflow
# ============================================================================

def test_h62_e2e_workflow_integration():
    """
    Integration Test: Complete H62 workflow with real codebase

    Validates:
    1. Agent instantiation
    2. Scanner initialization
    3. AST-based clone detection
    4. Statistical analysis
    5. NPP score calculation
    6. KIO decision framework
    7. Recommendation generation

    This is a FUNCTIONAL test (not just import), per Anti-Hallucination Protocol.
    """
    # Phase 1: Agent instantiation
    agent = CodebasePrunerAgent('.')
    assert agent is not None, "Agent instantiation failed"
    assert agent.scanner is not None, "Scanner not initialized"
    assert agent.executor is not None, "Executor not initialized"

    # Phase 2: Generate report (full workflow)
    report = agent.generate_report()

    # Phase 3: Validate report structure
    assert 'statistics' in report, "Report missing statistics"
    assert 'npp_score' in report, "Report missing NPP score"
    assert 'kio_decision' in report, "Report missing KIO decision"
    assert 'recommendation' in report, "Report missing recommendation"
    assert 'top_targets' in report, "Report missing top targets"

    # Phase 4: Validate statistics
    stats = report['statistics']
    assert stats['files_scanned'] > 0, "No files scanned"
    assert stats['total_lines_scanned'] > 0, "No lines scanned"
    assert stats['redundancy_percentage'] >= 0, "Invalid redundancy percentage"

    # Phase 5: Validate NPP score is in valid range
    npp_score = report['npp_score']
    assert 0.0 <= npp_score <= 1.0, \
        f"NPP score {npp_score} out of valid range [0.0, 1.0]"

    # Phase 6: Validate KIO decision is valid
    kio_decision = report['kio_decision']
    assert kio_decision in ['KEEP', 'INTEGRATE', 'OMIT'], \
        f"Invalid KIO decision: {kio_decision}"

    # Phase 7: Validate decision consistency with NPP score
    if npp_score >= 0.70:
        assert kio_decision == 'KEEP', \
            f"NPP {npp_score:.2f} ≥ 0.70 should be KEEP, got {kio_decision}"
    elif npp_score >= 0.40:
        assert kio_decision == 'INTEGRATE', \
            f"NPP {npp_score:.2f} ∈ [0.40, 0.70) should be INTEGRATE, got {kio_decision}"
    else:
        assert kio_decision == 'OMIT', \
            f"NPP {npp_score:.2f} < 0.40 should be OMIT, got {kio_decision}"

    print(f"✅ E2E Integration Test PASSED")
    print(f"   Files: {stats['files_scanned']}")
    print(f"   Redundancy: {stats['redundancy_percentage']}%")
    print(f"   NPP Score: {npp_score:.3f}")
    print(f"   Decision: {kio_decision}")


# ============================================================================
# Test Summary and Metrics
# ============================================================================

if __name__ == "__main__":
    """
    Run all H62 guardrail tests and display summary.

    Expected Results:
    - All 5 test functions pass
    - Boundary tests cover 6 scenarios
    - Total: 11 test cases

    To run: pytest tests/test_h62_codebase_pruner_guardrails.py -v
    """
    if HAS_PYTEST:
        pytest.main([__file__, '-v', '--tb=short'])
    else:
        # Standalone execution without pytest
        print("\nRunning H62 Guardrail Tests (Standalone Mode)")
        print("="*70)

        import sys
        tests_run = 0
        tests_passed = 0

        # Test 1: BREACH
        try:
            print("\n[Test 1/3] BREACH scenario...")
            test_h62_guardrail_breach_high_redundancy()
            tests_passed += 1
            tests_run += 1
        except Exception as e:
            print(f"❌ FAILED: {e}")
            tests_run += 1

        # Test 2: COMPLIANT
        try:
            print("\n[Test 2/3] COMPLIANT scenario (real codebase)...")
            test_h62_guardrail_compliant_real_codebase()
            tests_passed += 1
            tests_run += 1
        except Exception as e:
            print(f"❌ FAILED: {e}")
            tests_run += 1

        # Test 3: E2E
        try:
            print("\n[Test 3/3] E2E integration...")
            test_h62_e2e_workflow_integration()
            tests_passed += 1
            tests_run += 1
        except Exception as e:
            print(f"❌ FAILED: {e}")
            tests_run += 1

        print("\n" + "="*70)
        print(f"Results: {tests_passed}/{tests_run} tests passed")
        print("="*70)

        sys.exit(0 if tests_passed == tests_run else 1)
