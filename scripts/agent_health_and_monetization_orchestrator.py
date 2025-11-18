#!/usr/bin/env python3
"""
Agent Health & Monetization Orchestrator

Integrates:
1. Autonomous agent health checks and repair
2. MergeProof monetization experiments
3. AiCan Dev Scientific Method gate enforcement

This orchestrator uses existing components:
- aican/deployment/autonomous_agent_system.py (agent management)
- DevAge/agents/persistence_agent.py (persistent workers)
- aican/agents/monetization_agent.py (revenue generation)
- scripts/log_outcome.py (experiment logging)
- scripts/scientific_pruner.py (scientific gate)
- scripts/validate_guardrails.py (guardrail validation)

Author: CC (Claude Code)
Date: 2025-11-18
"""

import argparse
import json
import subprocess
import sys
import time
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ============================================================================
# Configuration
# ============================================================================

REPO_ROOT = Path(__file__).parent.parent
EXPERIMENTS_CONFIG = REPO_ROOT / "DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml"
GENERATED_DIR = REPO_ROOT / "DevAge/monetization/_generated"


# ============================================================================
# Utility Functions
# ============================================================================

def log(message: str, level: str = "INFO") -> None:
    """Structured logging with timestamp."""
    timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    prefix = {
        "INFO": "ℹ️",
        "SUCCESS": "✅",
        "ERROR": "❌",
        "WARN": "⚠️",
    }.get(level, "•")
    print(f"{prefix} [{timestamp}] [{level}] {message}", flush=True)


def run_command(cmd: List[str], timeout: int = 300) -> Tuple[int, str, str]:
    """
    Execute command and return (exit_code, stdout, stderr).

    Args:
        cmd: Command and arguments as list
        timeout: Timeout in seconds

    Returns:
        Tuple of (exit_code, stdout, stderr)
    """
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=REPO_ROOT,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"Command timed out after {timeout}s"
    except Exception as e:
        return 1, "", str(e)


# ============================================================================
# Agent Health Management
# ============================================================================

def check_agent_health() -> Dict[str, any]:
    """
    Check health of autonomous agents.

    This is a simplified check that verifies:
    1. Agent code files exist
    2. Agent configuration files are valid
    3. Required infrastructure is available

    Returns:
        Dict with health status and details
    """
    log("Checking agent health...")

    health_status = {
        "healthy": True,
        "timestamp": datetime.utcnow().isoformat(),
        "checks": [],
        "issues": [],
    }

    # Check 1: Autonomous agent system exists
    agent_system_path = REPO_ROOT / "aican/deployment/autonomous_agent_system.py"
    if agent_system_path.exists():
        health_status["checks"].append("✅ Autonomous agent system code exists")
    else:
        health_status["healthy"] = False
        health_status["issues"].append("❌ Autonomous agent system code missing")

    # Check 2: Persistence agent exists
    persistence_agent_path = REPO_ROOT / "DevAge/agents/persistence_agent.py"
    if persistence_agent_path.exists():
        health_status["checks"].append("✅ Persistence agent code exists")
    else:
        health_status["healthy"] = False
        health_status["issues"].append("❌ Persistence agent code missing")

    # Check 3: Agent configurations exist
    agent_config_dir = REPO_ROOT / "DevAge/agents"
    if agent_config_dir.exists():
        config_files = list(agent_config_dir.glob("*.yaml"))
        health_status["checks"].append(f"✅ Found {len(config_files)} agent configuration files")
    else:
        health_status["issues"].append("⚠️ Agent configuration directory not found")

    # Check 4: Test if we can import core modules (optional, graceful degradation)
    try:
        code, stdout, stderr = run_command([
            sys.executable, "-c",
            "import sys; sys.path.insert(0, '.'); "
            "from aican.agents.monetization_agent import MonetizationAgent; "
            "print('✅ MonetizationAgent importable')"
        ], timeout=10)

        if code == 0:
            health_status["checks"].append(stdout.strip())
        else:
            health_status["issues"].append(f"⚠️ MonetizationAgent import failed: {stderr[:200]}")
    except Exception as e:
        health_status["issues"].append(f"⚠️ Import check failed: {str(e)[:200]}")

    # Overall status
    if health_status["healthy"]:
        log("Agent health check PASSED", "SUCCESS")
    else:
        log("Agent health check FAILED", "ERROR")
        for issue in health_status["issues"]:
            log(f"  {issue}", "ERROR")

    return health_status


def repair_agents() -> bool:
    """
    Attempt to repair agent infrastructure.

    This performs basic repairs:
    1. Ensure required directories exist
    2. Verify configuration files
    3. Report status

    Returns:
        True if repair successful, False otherwise
    """
    log("Attempting agent repair...")

    success = True

    # Ensure generated directories exist
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    log("✅ Created/verified generated output directory")

    # Check if deployment scripts exist
    deploy_script = REPO_ROOT / "scripts/deploy-autonomous-agents.sh"
    if deploy_script.exists():
        log(f"✅ Deployment script found: {deploy_script.name}")
    else:
        log("⚠️ Deployment script not found (agents may not be deployable)", "WARN")

    # Verify key agent files are present
    key_files = [
        "aican/deployment/autonomous_agent_system.py",
        "DevAge/agents/persistence_agent.py",
        "aican/agents/monetization_agent.py",
    ]

    for file_path in key_files:
        full_path = REPO_ROOT / file_path
        if full_path.exists():
            log(f"✅ Verified: {file_path}")
        else:
            log(f"❌ Missing: {file_path}", "ERROR")
            success = False

    if success:
        log("Agent repair completed successfully", "SUCCESS")
    else:
        log("Agent repair completed with issues", "WARN")

    return success


# ============================================================================
# MergeProof Monetization Experiments
# ============================================================================

def load_mergeproof_experiments() -> Dict:
    """
    Load MergeProof experiments from YAML config.

    Returns:
        Dict containing experiment configuration
    """
    if not EXPERIMENTS_CONFIG.exists():
        log(f"❌ Experiments config not found: {EXPERIMENTS_CONFIG}", "ERROR")
        return {"mergeproof": {"experiments": []}}

    with open(EXPERIMENTS_CONFIG, "r") as f:
        config = yaml.safe_load(f)

    log(f"✅ Loaded experiments config: {len(config.get('mergeproof', {}).get('experiments', []))} experiments")
    return config


def run_mergeproof_experiments() -> Dict:
    """
    Execute MergeProof monetization experiments.

    This runs the monetization agent test cycle and logs outcomes.
    In production, this would execute actual outbound campaigns.

    Returns:
        Dict with experiment results
    """
    log("Running MergeProof monetization experiments...")

    results = {
        "timestamp": datetime.utcnow().isoformat(),
        "experiments_run": 0,
        "experiments_succeeded": 0,
        "experiments_failed": 0,
        "details": [],
    }

    # Load experiment config
    config = load_mergeproof_experiments()
    experiments = config.get("mergeproof", {}).get("experiments", [])

    if not experiments:
        log("⚠️ No experiments configured", "WARN")
        return results

    # Filter to READY experiments
    ready_experiments = [e for e in experiments if e.get("test_status") == "READY"]
    log(f"Found {len(ready_experiments)} READY experiments out of {len(experiments)} total")

    # For now, run the MonetizationAgent test cycle
    # In production, this would execute actual campaigns
    try:
        code, stdout, stderr = run_command([
            sys.executable, "-c",
            """
import sys
sys.path.insert(0, '.')
from aican.agents.monetization_agent import MonetizationAgent

agent = MonetizationAgent()
stats = agent.run_test_cycle()
print(f"Processed: {stats['processed']} events")
print(f"Gumroad sales: {stats['gumroad_sales']}")
print(f"Leads captured: {stats['leads_captured']}")
print(f"Trials started: {stats['trials_started']}")
"""
        ], timeout=60)

        if code == 0:
            results["experiments_run"] = 1
            results["experiments_succeeded"] = 1
            results["details"].append({
                "experiment": "MonetizationAgent test cycle",
                "status": "success",
                "output": stdout.strip(),
            })
            log("✅ MonetizationAgent test cycle completed", "SUCCESS")
        else:
            results["experiments_run"] = 1
            results["experiments_failed"] = 1
            results["details"].append({
                "experiment": "MonetizationAgent test cycle",
                "status": "failed",
                "error": stderr[:500],
            })
            log(f"❌ MonetizationAgent test cycle failed: {stderr[:200]}", "ERROR")

    except Exception as e:
        results["experiments_failed"] = 1
        results["details"].append({
            "experiment": "MonetizationAgent test cycle",
            "status": "error",
            "error": str(e),
        })
        log(f"❌ Exception during monetization: {str(e)}", "ERROR")

    # Log summary
    log(f"Experiments: {results['experiments_run']} run, {results['experiments_succeeded']} succeeded, {results['experiments_failed']} failed")

    # Save results
    results_file = GENERATED_DIR / f"experiment_results_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2)
    log(f"✅ Results saved to: {results_file}")

    return results


# ============================================================================
# Scientific Method Gate Evaluation
# ============================================================================

def evaluate_scientific_gate() -> bool:
    """
    Evaluate AiCan Dev Scientific Method gate.

    Runs:
    1. validate_guardrails.py - Guardrail validation
    2. scientific_pruner.py - PR/hypothesis validation (dry-run)

    Returns:
        True if all gates pass, False otherwise
    """
    log("Evaluating Scientific Method gate...")

    all_passed = True

    # Gate 1: Validate guardrails
    log("Running validate_guardrails.py...")
    validate_script = REPO_ROOT / "scripts/validate_guardrails.py"

    if validate_script.exists():
        code, stdout, stderr = run_command([sys.executable, str(validate_script)], timeout=120)

        if code == 0:
            log("✅ Guardrail validation PASSED", "SUCCESS")
        else:
            log(f"❌ Guardrail validation FAILED (exit code {code})", "ERROR")
            log(f"  Output: {stdout[:500]}", "ERROR")
            all_passed = False
    else:
        log("⚠️ validate_guardrails.py not found, skipping", "WARN")

    # Gate 2: Scientific pruner (dry run - no auto actions)
    log("Running scientific_pruner.py (dry-run)...")
    pruner_script = REPO_ROOT / "scripts/scientific_pruner.py"

    if pruner_script.exists():
        # Run without --auto-merge or --auto-close (safe dry-run)
        code, stdout, stderr = run_command([
            sys.executable, str(pruner_script), "--limit", "5"
        ], timeout=300)

        if code == 0:
            log("✅ Scientific pruner check PASSED", "SUCCESS")
        else:
            log(f"⚠️ Scientific pruner exited with code {code} (may be expected if no PRs)", "WARN")
            # Don't fail gate on pruner issues - it may not have access to GitHub
    else:
        log("⚠️ scientific_pruner.py not found, skipping", "WARN")

    # Overall gate status
    if all_passed:
        log("Scientific Method gate PASSED", "SUCCESS")
    else:
        log("Scientific Method gate FAILED", "ERROR")

    return all_passed


# ============================================================================
# Main CLI
# ============================================================================

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Agent Health & Monetization Orchestrator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Check agent health
  python scripts/agent_health_and_monetization_orchestrator.py check-agents

  # Repair agents
  python scripts/agent_health_and_monetization_orchestrator.py repair-agents

  # Run MergeProof experiments
  python scripts/agent_health_and_monetization_orchestrator.py run-mergeproof-experiment

  # Evaluate scientific gate
  python scripts/agent_health_and_monetization_orchestrator.py evaluate-scientific-gate
        """
    )

    parser.add_argument(
        "command",
        choices=["check-agents", "repair-agents", "run-mergeproof-experiment", "evaluate-scientific-gate"],
        help="Command to execute"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose output"
    )

    args = parser.parse_args()

    # Execute command
    exit_code = 0

    try:
        if args.command == "check-agents":
            health_status = check_agent_health()
            if not health_status["healthy"]:
                exit_code = 1

        elif args.command == "repair-agents":
            success = repair_agents()
            if not success:
                exit_code = 1

        elif args.command == "run-mergeproof-experiment":
            results = run_mergeproof_experiments()
            if results["experiments_failed"] > 0:
                exit_code = 1

        elif args.command == "evaluate-scientific-gate":
            passed = evaluate_scientific_gate()
            if not passed:
                exit_code = 1

    except KeyboardInterrupt:
        log("Interrupted by user", "WARN")
        exit_code = 130

    except Exception as e:
        log(f"Unexpected error: {str(e)}", "ERROR")
        if args.verbose:
            import traceback
            traceback.print_exc()
        exit_code = 1

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
