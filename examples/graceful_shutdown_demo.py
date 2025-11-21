#!/usr/bin/env python3
"""
Graceful Shutdown Demo for Master TAA Agent

Demonstrates:
1. How to use the graceful shutdown feature
2. State persistence on SIGTERM/SIGINT
3. State restoration after restart

Usage:
    # Start the agent (it will process leads)
    python3 examples/graceful_shutdown_demo.py

    # In another terminal, send SIGTERM:
    kill -TERM <pid>

    # Or press Ctrl+C to send SIGINT

    # Restart to see state restoration:
    python3 examples/graceful_shutdown_demo.py

Author: CC (Claude Code)
Date: 2025-11-16
"""

import sys
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.agents.master_taa_agent import MasterTAAAgent
from aican.domain.models import new_lead


def main():
    print("\n" + "=" * 80)
    print("MASTER TAA AGENT - GRACEFUL SHUTDOWN DEMO")
    print("=" * 80 + "\n")

    # Initialize agent with persistence enabled
    print("1️⃣  Initializing Master TAA Agent with graceful shutdown...")
    agent = MasterTAAAgent(enable_persistence=True)
    import os
    print(f"   ✅ Agent initialized (PID: {os.getpid()})")
    print(f"   ✅ Signal handlers registered for SIGTERM and SIGINT")

    # Try to load previous state
    print("\n2️⃣  Checking for previous state...")
    if agent.load_state():
        print(f"   ✅ Restored {len(agent.processed_opportunities)} opportunities from previous session")
    else:
        print("   ℹ️  No previous state found - starting fresh")

    # Create test leads
    print("\n3️⃣  Creating test leads...")
    leads = [
        new_lead(email="high.intent@example.com", name="High Intent User"),
        new_lead(email="medium.intent@example.com", name="Medium Intent User"),
        new_lead(email="low.intent@example.com", name="Low Intent User"),
    ]

    # Configure leads with different H0M scores
    leads[0].tags = ("high_intent", "free")
    leads[0].metadata = {"h0m_score": 0.95, "intent_signals": ["API_KEY_REQUEST"], "automation_runs_count": 15}

    leads[1].tags = ("free",)
    leads[1].metadata = {"h0m_score": 0.60, "automation_runs_count": 8}

    leads[2].tags = ("free",)
    leads[2].metadata = {"h0m_score": 0.30, "automation_runs_count": 2}

    print(f"   ✅ Created {len(leads)} test leads")

    # Process leads
    print("\n4️⃣  Processing leads...")
    print("   (Send SIGTERM or press Ctrl+C to trigger graceful shutdown)")
    print()

    for i, lead in enumerate(leads, 1):
        print(f"   [{i}/{len(leads)}] Processing: {lead.email}")
        print(f"       H0M Score: {lead.metadata.get('h0m_score', 0.0):.2f}")

        try:
            opportunity = agent.process_lead(lead)

            if opportunity:
                print(f"       ✅ Created opportunity: {opportunity.id[:8]}")
                print(f"          Product: {opportunity.product_sku}")
                print(f"          Value: ${opportunity.estimated_value_usd:.2f}")
            else:
                print(f"       ℹ️  No opportunity created (rules not matched)")

        except Exception as e:
            print(f"       ❌ Error: {e}")

        # Simulate time between processing leads
        print("       Waiting before next lead...")
        time.sleep(2)

    print("\n5️⃣  All leads processed successfully!")
    print(f"   Total opportunities created: {len(agent.processed_opportunities)}")

    # Manual state save (also happens automatically on shutdown)
    print("\n6️⃣  Manually saving state...")
    agent._save_state_on_shutdown()
    print("   ✅ State saved")

    print("\n" + "=" * 80)
    print("DEMO COMPLETE")
    print("=" * 80)
    print("\nTo test graceful shutdown:")
    print("1. Run this script again")
    print("2. While it's running, press Ctrl+C or send SIGTERM")
    print("3. Observe the graceful shutdown logging")
    print("4. Run again to see state restoration")
    print()


if __name__ == "__main__":
    # Fix the import issue
    import os
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user (Ctrl+C)")
        print("   Graceful shutdown was triggered by SIGINT handler")
        print("   State should be persisted automatically\n")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
