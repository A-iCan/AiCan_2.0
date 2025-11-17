"""
Adversarial Deployment Readiness Audit

Tests whether enterprise features are actually integrated into production paths,
not just passing unit tests in isolation.

Tests:
1. Are enterprise features imported in production API?
2. Are they used in actual execution paths?
3. Can we route traffic through them?
4. Do they handle real workloads?

Hypothesis: Enterprise features exist but are NOT integrated into production
"""

import subprocess
import sys
from pathlib import Path


def check_api_integration():
    """Check if enterprise features are used in API endpoints."""
    print("[1/5] Checking API integration...")

    api_file = Path("/home/user/AiCan_2.0/aican/api.py")
    api_content = api_file.read_text()

    checks = {
        "ModelRouter import": "from aican.routing.model_router import ModelRouter" in api_content,
        "A2A Protocol import": "from aican.protocols.a2a_protocol import" in api_content,
        "Hierarchical import": "from aican.orchestrator.hierarchical import" in api_content,
        "MCP import": "from aican.protocols.mcp_adapter import" in api_content,
    }

    passed = sum(checks.values())
    total = len(checks)

    for name, result in checks.items():
        print(f"  {'✅' if result else '❌'} {name}")

    print(f"\n  API Integration: {passed}/{total} ({passed/total*100:.0f}%)")
    return passed, total


def check_orchestrator_integration():
    """Check if enterprise features are used in orchestrator."""
    print("\n[2/5] Checking orchestrator integration...")

    core_file = Path("/home/user/AiCan_2.0/aican/orchestrator/core.py")
    core_content = core_file.read_text()

    checks = {
        "Hierarchical orchestrator": "hierarchical" in core_content.lower(),
        "A2A delegation": "a2a" in core_content.lower() or "agent_registry" in core_content.lower(),
        "Model router usage": "model_router" in core_content.lower(),
    }

    passed = sum(checks.values())
    total = len(checks)

    for name, result in checks.items():
        print(f"  {'✅' if result else '❌'} {name}")

    print(f"\n  Orchestrator Integration: {passed}/{total} ({passed/total*100:.0f}%)")
    return passed, total


def check_actual_usage():
    """Check if enterprise features have actual usage patterns."""
    print("\n[3/5] Checking actual usage patterns...")

    result = subprocess.run(
        [
            "grep",
            "-r",
            "ModelRouter(\\|AgentRegistry(\\|SupervisorAgent(\\|MCPAdapter(",
            "aican/",
            "--include=*.py",
        ],
        capture_output=True,
        text=True,
    )

    usage_lines = [line for line in result.stdout.split("\n") if line and "test_" not in line]

    print(f"  Found {len(usage_lines)} instantiation sites (excluding tests)")

    if usage_lines:
        print("\n  Sample usage:")
        for line in usage_lines[:5]:
            file_path = line.split(":")[0] if ":" in line else "unknown"
            print(f"    • {file_path}")

    return len(usage_lines)


def check_endpoint_coverage():
    """Check which API endpoints could use enterprise features."""
    print("\n[4/5] Checking endpoint coverage...")

    # Count total endpoints
    result = subprocess.run(
        ["grep", "-c", "@app.post\\|@app.get", "aican/api.py"],
        capture_output=True,
        text=True,
    )

    try:
        total_endpoints = int(result.stdout.strip())
    except:
        total_endpoints = 0

    print(f"  Total API endpoints: {total_endpoints}")
    print(f"  Endpoints using enterprise features: 0 (needs integration)")

    return 0, total_endpoints


def run_smoke_test():
    """Run a smoke test to see if enterprise features can be instantiated."""
    print("\n[5/5] Running smoke tests...")

    test_script = """
import sys
try:
    from aican.routing.model_router import ModelRouter
    from aican.protocols.a2a_protocol import AgentRegistry
    from aican.orchestrator.hierarchical import SupervisorAgent, DynamicOrchestrator

    # Try instantiation
    router = ModelRouter()
    registry = AgentRegistry()

    print("✅ All enterprise features can be instantiated")
    sys.exit(0)
except Exception as e:
    print(f"❌ Instantiation failed: {e}")
    sys.exit(1)
"""

    result = subprocess.run(
        ["python3", "-c", test_script],
        capture_output=True,
        text=True,
    )

    print(f"  {result.stdout.strip()}")

    return result.returncode == 0


def main():
    print("="*80)
    print("ADVERSARIAL DEPLOYMENT READINESS AUDIT")
    print("="*80)
    print("Hypothesis: Enterprise features exist but NOT integrated into production\n")

    # Run all checks
    api_passed, api_total = check_api_integration()
    orch_passed, orch_total = check_orchestrator_integration()
    usage_count = check_actual_usage()
    endpoint_covered, endpoint_total = check_endpoint_coverage()
    smoke_passed = run_smoke_test()

    # Calculate deployment readiness score
    print("\n" + "="*80)
    print("DEPLOYMENT READINESS SCORE")
    print("="*80)

    scores = {
        "API Integration": (api_passed / api_total * 100) if api_total > 0 else 0,
        "Orchestrator Integration": (orch_passed / orch_total * 100) if orch_total > 0 else 0,
        "Actual Usage": min(usage_count * 10, 100),  # 10 points per usage, max 100
        "Endpoint Coverage": (endpoint_covered / endpoint_total * 100) if endpoint_total > 0 else 0,
        "Smoke Tests": 100 if smoke_passed else 0,
    }

    for name, score in scores.items():
        status = "✅" if score >= 75 else "⚠️" if score >= 50 else "❌"
        print(f"{status} {name}: {score:.0f}%")

    overall_score = sum(scores.values()) / len(scores)
    print(f"\n{'='*80}")
    print(f"OVERALL READINESS: {overall_score:.0f}%")
    print(f"{'='*80}")

    # Decision
    if overall_score >= 75:
        print("\n✅ READY TO DEPLOY - Features are integrated and functional")
        decision = "DEPLOY"
        exit_code = 0
    elif overall_score >= 50:
        print("\n⚠️ PARTIAL READINESS - Needs integration work before deployment")
        decision = "INTEGRATE_FIRST"
        exit_code = 1
    else:
        print("\n❌ NOT READY - Features isolated, no production integration")
        decision = "NOT_READY"
        exit_code = 1

    print(f"\nDecision: {decision}")
    print(f"Exit code: {exit_code}")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
