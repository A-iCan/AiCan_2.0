"""Minimal tests for the Agent Smoke Harness.

These tests are intentionally conservative:
- They verify that the harness runs and returns structured results.
- They DO NOT assert that every agent imports successfully.
  (That would make tests brittle when dependencies are missing.)

Use scripts/run_agent_smoke.py in CI and verify_claim.py for stricter gates.
"""

from aican.health.agent_smoke import AgentSmokeResult, run_agent_smoke_checks


def test_run_agent_smoke_checks_returns_results():
    results = run_agent_smoke_checks()
    assert isinstance(results, dict)
    assert results, "Expected at least one agent in CANONICAL_AGENT_MODULES"
    for name, result in results.items():
        assert isinstance(name, str)
        assert isinstance(result, AgentSmokeResult)
        # import_ok/class_found/instantiation_ok are booleans; error is optional string
        assert isinstance(result.import_ok, bool)
        assert isinstance(result.class_found, bool)
        assert isinstance(result.instantiation_ok, bool)
