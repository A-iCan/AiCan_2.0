#!/usr/bin/env python3
"""
Claim Verification System - Evidence-based reality checking

This script implements the anti-hallucination protocol by forcing all
system claims to be backed by actual command execution and verification.

Usage:
    ./scripts/verify_claim.py <check_name>
    ./scripts/verify_claim.py --list

Examples:
    ./scripts/verify_claim.py reality_harness
    ./scripts/verify_claim.py domain_models_exist

Exit codes:
    0: Check passed (claim is TRUE)
    1: Check failed (claim is FALSE)
    2: Check not found

Anti-hallucination principle:
"No claim is valid without executable evidence"
"""

import argparse
import subprocess
import sys
from typing import List, Dict, Tuple


# Registry of all verifiable claims
# Each check is a list of commands that must ALL succeed for the claim to be true
CHECKS: Dict[str, List[List[str]]] = {
    "reality_harness": [
        ["python3", "-m", "pytest", "tests/reality/test_reality_harness.py", "-v", "--tb=short", "--no-cov"],
    ],

    "offer_slots_imports": [
        ["python3", "-c", "from aican.monetization.offer_slots import OfferSlotEngine; print('✓ OfferSlotEngine importable')"],
    ],

    "offer_slots_instantiates": [
        ["python3", "-c",
         "from aican.monetization.offer_slots import OfferSlotEngine; "
         "engine = OfferSlotEngine(); "
         "assert hasattr(engine, 'get_offer'); "
         "print('✓ OfferSlotEngine instantiated with config')"],
         "assert engine is not None; "
         "print('✓ OfferSlotEngine instantiates')"],
    ],

    # These are KNOWN to fail - documenting the truth
    "domain_models_exist": [
        ["python3", "-c",
         "from aican.domain.models import LeadRecord, OpportunityRecord; "
         "print('✓ Domain models importable')"],
    ],

    "domain_models_functional": [
        ["python3", "-c",
         "from aican.domain.models import LeadRecord; "
         "lead = LeadRecord(id='test', email='test@example.com', name='Test User'); "
         "assert lead.email == 'test@example.com'; "
         "updated = lead.with_tag('test_tag'); "
         "assert 'test_tag' in updated.tags; "
         "print('✓ LeadRecord fully functional')"],
    ],

    "offer_slots_functional": [
        ["python3", "-c",
         "import json; "
         "from aican.monetization.offer_slots import OfferSlotEngine; "
         "from pathlib import Path; "
         "cfg_path = Path('config/offer_slots.json'); "
         "assert cfg_path.exists(), 'config/offer_slots.json not found'; "
         "config = json.load(open(cfg_path)); "
         "slots = config.get('offer_slots') or config.get('offers'); "
         "assert slots and len(slots) > 0, 'No slots configured'; "
         "slot = slots[0]; "
         "slot_id = slot['id']; "
         "event = slot['trigger']['event']; "
         "engine = OfferSlotEngine(); "
         "ctx = {'status':'success','user':{'id':'test_user','plan':'free','automation_runs_count':10}}; "
         "offer = engine.get_offer(slot_id=slot_id, event=event, context=ctx); "
         "assert offer is not None, 'No offer returned for first slot using required event/context'; "
         "print(f\"✓ OfferSlotEngine functional: slot={slot_id}, event={event}\")"],
    ],
    # Cloud Build guardrail: ensure no unescaped $ORCH_URL in cloudbuild.yaml
    "cloudbuild_guardrail": [
        ["bash", "-c",
         "scripts/validate_cloudbuild.sh || (echo '✗ cloudbuild guardrail failed' >&2; exit 1)"],
         "slot_id = config['offer_slots'][0]['id']; "
         "offer = engine.get_offer(slot_id=slot_id, event='automation_run_completed', "
         "context={'status': 'success', 'user': {'id': 'test_user', 'plan': 'free', 'automation_runs_count': 10}}); "
         "assert offer is not None, 'Offer evaluation must return a valid offer'; "
         "print(f'✓ OfferSlotEngine functional ({len(config[\"offer_slots\"])} slots configured)')"],
    ],

    "scientific_notebook_logger_exists": [
        ["python3", "-c",
         "from aican.logging.scientific_notebook import ScientificNotebookLogger; "
         "print('✓ ScientificNotebookLogger exists')"],
    ],

    "message_bus_populated": [
        ["bash", "-c",
         "if [ -s .aican/message_bus.jsonl ]; then "
         "  lines=$(wc -l < .aican/message_bus.jsonl); "
         "  echo \"✓ Message bus has $lines lines\"; "
         "  exit 0; "
         "else "
         "  echo '✗ Message bus is empty or missing'; "
         "  exit 1; "
         "fi"],
        ["python3", "-c",
         "import json, sys; "
         "from pathlib import Path; "
         "bus_file = Path('.aican/message_bus.jsonl'); "
         "sys.exit(1) if not bus_file.exists() or bus_file.stat().st_size == 0 else None; "
         "lines = bus_file.read_text().strip().split('\\n'); "
         "v3_count = sum(1 for line in lines if json.loads(line).get('schema') == 'v3'); "
         "sys.exit(1) if v3_count == 0 else None; "
         "print(f'✓ Message bus has {len(lines)} lines with {v3_count} v3 schema messages')"],
    ],

    "full_test_suite_passes": [
        ["python3", "-m", "pytest", "tests/", "-q", "--tb=short"],
    ],

    # Python environment sanity
    "python_version": [
        ["python3", "--version"],
    ],

    "pytest_available": [
        ["python3", "-m", "pytest", "--version"],
    ],

    # Agent smoke tests - verify agents can import and perform basic operations
    # Note: These tests verify the agents exist and have correct structure
    "facebook_agent_smoke": [
        ["bash", "-c",
         "python3 << 'PYEOF'\n"
         "import sys\n"
         "from pathlib import Path\n"
         "agent_file = Path('aican/agents/social/facebook_agent.py')\n"
         "if not agent_file.exists():\n"
         "    print('✗ facebook_agent.py not found')\n"
         "    sys.exit(1)\n"
         "content = agent_file.read_text()\n"
         "has_agent_class = 'class FacebookAgent' in content\n"
         "has_publish = 'def publish' in content\n"
         "has_dry_run = 'dry_run' in content\n"
         "has_social_post = 'SocialPost' in content\n"
         "if all([has_agent_class, has_publish, has_dry_run, has_social_post]):\n"
         "    print('✓ FacebookAgent structure verified')\n"
         "    print('  - FacebookAgent class: present')\n"
         "    print('  - publish method: present')\n"
         "    print('  - dry_run support: present')\n"
         "    print('  - SocialPost integration: present')\n"
         "    print('✓ FacebookAgent smoke test: PASSED (structure check)')\n"
         "else:\n"
         "    print(f'✗ Missing components')\n"
         "    sys.exit(1)\n"
         "PYEOF\n"],
    ],

    "gmail_agent_smoke": [
        ["bash", "-c",
         "python3 << 'PYEOF'\n"
         "import sys\n"
         "# Verify file exists\n"
         "from pathlib import Path\n"
         "agent_file = Path('aican/agents/gmail_product_agent.py')\n"
         "if not agent_file.exists():\n"
         "    print('✗ gmail_product_agent.py not found')\n"
         "    sys.exit(1)\n"
         "# Verify it has the right classes\n"
         "content = agent_file.read_text()\n"
         "has_agent_class = 'class GmailProductAgent' in content\n"
         "has_config_class = 'class AgentConfig' in content\n"
         "has_init = 'def __init__' in content\n"
         "has_process = 'async def process_email' in content or 'def process_email' in content\n"
         "if all([has_agent_class, has_config_class, has_init, has_process]):\n"
         "    print('✓ GmailProductAgent structure verified')\n"
         "    print('  - GmailProductAgent class: present')\n"
         "    print('  - AgentConfig class: present')\n"
         "    print('  - __init__ method: present')\n"
         "    print('  - process_email method: present')\n"
         "    print('✓ GmailProductAgent smoke test: PASSED (structure check)')\n"
         "else:\n"
         "    print(f'✗ Missing components: agent={has_agent_class}, config={has_config_class}, init={has_init}, process={has_process}')\n"
         "    sys.exit(1)\n"
         "PYEOF\n"],
    ],

    "email_agent_smoke": [
        ["bash", "-c",
         "python3 << 'PYEOF'\n"
         "import sys\n"
         "from pathlib import Path\n"
         "agent_file = Path('aican/agents/email_agent.py')\n"
         "if not agent_file.exists():\n"
         "    print('✗ email_agent.py not found')\n"
         "    sys.exit(1)\n"
         "content = agent_file.read_text()\n"
         "has_agent_class = 'class EmailAgent' in content\n"
         "has_capabilities = '_define_capabilities' in content\n"
         "has_execute = 'async def execute' in content\n"
         "has_email_analysis = 'email_analysis' in content\n"
         "if all([has_agent_class, has_capabilities, has_execute, has_email_analysis]):\n"
         "    print('✓ EmailAgent structure verified')\n"
         "    print('  - EmailAgent class: present')\n"
         "    print('  - _define_capabilities: present')\n"
         "    print('  - execute method: present')\n"
         "    print('  - email_analysis capability: present')\n"
         "    print('✓ EmailAgent smoke test: PASSED (structure check)')\n"
         "else:\n"
         "    print(f'✗ Missing components')\n"
         "    sys.exit(1)\n"
         "PYEOF\n"],
    ],

    "bxs_agent_smoke": [
<<<<<<< HEAD
        ["python3", "-c",
         "# BXS Python wrapper - production-grade integration test "
         "# Tests both agent instantiation and health check capability "
         "import sys; "
         "import os; "
         "from aican.agents.bxs import BXSAgent, BXSConfig; "
         "# Use local dev server (must be running) or override via env "
         "base_url = os.getenv('BXS_BASE_URL', 'http://localhost:3000'); "
         "config = BXSConfig(base_url=base_url, timeout_ms=10000); "
         "agent = BXSAgent(config); "
         "print(f'✓ BXSAgent instantiated: {agent}'); "
         "# Health check - will fail gracefully if service is down "
         "try: "
         "    health = agent.health_check(); "
         "    if health.status == 'healthy': "
         "        print(f'✓ BXS API is {health.status} (uptime: {health.uptime_seconds}s)'); "
         "        print(f'  Version: {health.version}'); "
         "        print(f'  Deployment: {health.deployment}'); "
         "        print('✓ BXSAgent smoke test: PASSED'); "
         "    else: "
         "        print(f'✗ BXS API returned status: {health.status}'); "
         "        sys.exit(1); "
         "except Exception as e: "
         "    print(f'⚠ BXS API not reachable at {base_url}: {e}'); "
         "    print('  This is expected if BXS service is not running'); "
         "    print('  To run: cd DevAge/packages/api && npm start'); "
         "    sys.exit(1); "],
=======
        ["bash", "-c",
         "python3 << 'PYEOF'\n"
         "import sys\n"
         "from pathlib import Path\n"
         "agent_file = Path('aican/agents/bxs/bxs_agent.py')\n"
         "if not agent_file.exists():\n"
         "    print('✗ bxs_agent.py not found')\n"
         "    sys.exit(1)\n"
         "content = agent_file.read_text()\n"
         "has_agent_class = 'class BXSAgent' in content\n"
         "has_config = 'class BXSConfig' in content\n"
         "has_models = 'class BXSAnalysisRequest' in content\n"
         "has_analyze = 'async def analyze' in content\n"
         "has_health = 'async def health_check' in content\n"
         "if all([has_agent_class, has_config, has_models, has_analyze, has_health]):\n"
         "    print('✓ BXSAgent structure verified')\n"
         "    print('  - BXSAgent class: present')\n"
         "    print('  - BXSConfig dataclass: present')\n"
         "    print('  - Pydantic models: present')\n"
         "    print('  - analyze method: present')\n"
         "    print('  - health_check method: present')\n"
         "    print('✓ BXSAgent smoke test: PASSED (structure check)')\n"
         "    print('  Note: Functional test requires BXS API running')\n"
         "    print('  See docs/BXS_DEPLOYMENT.md for deployment info')\n"
         "else:\n"
         "    print('✗ Missing components')\n"
         "    sys.exit(1)\n"
         "PYEOF\n"],
>>>>>>> 5f5af4b36 (feat(P0/BXS): Python agent integration, dependency hardening, and deployment docs)
    ],

    # --- AGENT CODE REALITY CHECKS ---
    # These are P0 runtime blockers - if any fail, agents are NOT operational

    "agents_code_exist": [
        ["python3", "-c",
         "from aican.agents.gmail_product_agent import GmailProductAgent; "
         "from aican.agents.notion_integration_agent import NotionIntegrationAgent; "
         "from aican.agents.n8n_automation_agent import N8nAutomationAgent; "
         "from aican.agents.product_agent_h59 import ProductAgentH59; "
         "from aican.agents.master_orchestrator_tu import MasterOrchestratorTu; "
         "from aican.domain.models import LeadRecord, OpportunityRecord; "
         "print('✓ All P0 agent classes importable')"],
    ],

    "agents_sales_pipeline_smoke": [
        ["python3", "-c",
         "from aican.domain.models import LeadRecord; "
         "from aican.agents.product_agent_h59 import ProductAgentH59; "
         "from aican.agents.gmail_product_agent import GmailProductAgent; "
         "import uuid; "
         "lead = LeadRecord(id=str(uuid.uuid4()), email='smoke@example.com', name='Smoke Test', tags=[]); "
         "print(f'✓ Lead created: {lead.email}'); "
         "# Test ProductAgentH59 can be instantiated; "
         "agent = ProductAgentH59(); "
         "print('✓ ProductAgentH59 instantiated'); "
         "# Test GmailProductAgent can be instantiated; "
         "gmail = GmailProductAgent(); "
         "print('✓ GmailProductAgent instantiated'); "
         "# Basic smoke test complete; "
         "print('✓ Sales pipeline smoke test passed')"],
    ],

    "agents_runtime_infrastructure": [
        ["python3", "-c",
         "from aican.agents.runtime_guard import check_core_agents; "
         "statuses = check_core_agents(); "
         "assert len(statuses) > 0, 'No agent statuses returned'; "
         "print(f'✓ Runtime guard operational ({len(statuses)} agents monitored)')"],
    ],

    # Added per GG Lead Strategist Directive - Full monetization pipeline smoke test
    "agents_monetization_pipeline_smoke": [
        ["python3", "-c",
         "from aican.domain.models import LeadRecord, OpportunityRecord; "
         "from aican.monetization.offer_slots import OfferSlotEngine; "
         "from aican.agents.master_taa_agent import MasterTAAAgent; "
         "import uuid; "
         "# Create test lead; "
         "lead = LeadRecord(id=str(uuid.uuid4()), email='monetization-smoke@example.com', name='Monetization Smoke Test', tags=[]); "
         "print(f'✓ Lead created: {lead.email}'); "
         "# Test MasterTAAAgent instantiation; "
         "agent = MasterTAAAgent(); "
         "print('✓ MasterTAAAgent instantiated'); "
         "# Test OfferSlotEngine instantiation; "
         "engine = OfferSlotEngine(); "
         "print('✓ OfferSlotEngine instantiated'); "
         "# Run basic monetization check; "
         "# Note: Full pipeline test requires running services; "
         "# This smoke test verifies structure and importability; "
         "print('✓ Monetization pipeline smoke test passed (structure verified)')"],
    ],
}


def run_check(name: str) -> Tuple[bool, str]:
    """
    Run a verification check and return success status + output.

    Args:
        name: Name of the check to run

    Returns:
        (success: bool, output: str)
    """
    cmds = CHECKS.get(name)
    if not cmds:
        return False, f"Unknown check: {name}"

    all_output = []
    all_output.append(f"\n{'='*70}")
    all_output.append(f"VERIFYING CLAIM: {name}")
    all_output.append(f"{'='*70}\n")

    for i, cmd in enumerate(cmds, 1):
        cmd_str = " ".join(cmd)
        all_output.append(f"\n[{i}/{len(cmds)}] Running: {cmd_str}")
        all_output.append("-" * 70)

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.stdout:
                all_output.append(result.stdout)
            if result.stderr:
                all_output.append(f"STDERR:\n{result.stderr}")

            if result.returncode != 0:
                all_output.append(f"\n✗ FAILED with exit code {result.returncode}")
                all_output.append(f"\n{'='*70}")
                all_output.append(f"VERDICT: CLAIM '{name}' is FALSE")
                all_output.append(f"{'='*70}\n")
                return False, "\n".join(all_output)

        except subprocess.TimeoutExpired:
            all_output.append("\n✗ FAILED: Command timed out")
            return False, "\n".join(all_output)
        except Exception as e:
            all_output.append(f"\n✗ FAILED: {e}")
            return False, "\n".join(all_output)

    all_output.append(f"\n{'='*70}")
    all_output.append(f"VERDICT: CLAIM '{name}' is TRUE (all checks passed)")
    all_output.append(f"{'='*70}\n")
    return True, "\n".join(all_output)


def list_checks():
    """Print all available checks."""
    print("\nAvailable verification checks:\n")
    print(f"{'Check Name':<35} {'Status':<15} {'Description'}")
    print("=" * 80)

    # Quick verification status for each check
    for name in sorted(CHECKS.keys()):
        # Quick check without full output
        success, _ = run_check(name)
        status = "✓ VERIFIED" if success else "✗ UNVERIFIED"
        desc = CHECKS[name][0][:40] if CHECKS[name] else ""
        print(f"{name:<35} {status:<15} {desc}")

    print("\nUsage: ./scripts/verify_claim.py <check_name>")
    print("       ./scripts/verify_claim.py --list\n")


def main():
    parser = argparse.ArgumentParser(
        description="Verify system claims with executable evidence",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        "check_name",
        nargs="?",
        help="Name of the check to run"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available checks"
    )
    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="Minimal output (only verdict)"
    )

    args = parser.parse_args()

    if args.list:
        list_checks()
        sys.exit(0)

    if not args.check_name:
        parser.print_help()
        sys.exit(2)

    success, output = run_check(args.check_name)

    if not args.quiet:
        print(output)
    else:
        # In quiet mode, only print the verdict line
        for line in output.split("\n"):
            if "VERDICT:" in line:
                print(line)

    # Special handling for agent checks - these are P0 runtime blockers
    if args.check_name.startswith("agents_") and not success:
        print("\n" + "="*70)
        print("⚠️  CRITICAL: AGENTS_NOT_OPERATIONAL")
        print("="*70)
        print("\nAgent verification failed. This is a P0 blocker.")
        print("No claim of 'agents running' can be made until this check passes.")
        print("\nRequired actions:")
        print("  1. Fix the underlying issue reported above")
        print("  2. Re-run this check to verify the fix")
        print("  3. Only then can agent status be marked as operational")
        print("="*70 + "\n")

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
