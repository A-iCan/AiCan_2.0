#!/usr/bin/env python3
"""
TAA Agent Daemon - Production-Grade Daemon Wrapper

This daemon continuously monitors for new leads and processes them
through the TAA (Test-Analyze-Adapt) pipeline to create opportunities.

Deployment Modes:
    1. systemd/Supervisor (VM/GCE): Process manager handles lifecycle
    2. Cloud Run: Event-driven via Pub/Sub (see services/orchestrator/app.py)

Usage:
    # Run as daemon (managed by systemd/Supervisor)
    python3 aican/agents/master_taa_daemon.py --daemon

    # Check service status (use systemd/supervisor commands instead)
    systemctl status aican-master-taa-agent.service
    supervisorctl status master-taa-agent

Author: CC (Claude Code)
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
Scientific Method: H0M + KIO Framework Applied
"""

import argparse
import json
import logging
import os
import signal
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aican.agents.master_taa_agent import MasterTAAAgent
from aican.domain.models import new_lead, LeadRecord

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - TAA_DAEMON - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/taa_daemon.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Daemon state
RUNNING = True
STATE_FILE = '.aican/taa_daemon_state.json'


def signal_handler(signum, frame):
    """
    Handle shutdown signals gracefully.

    NOTE: When managed by systemd/Supervisor, the process manager
    sends SIGTERM for graceful shutdown. No PID file management needed.
    """
    global RUNNING
    logger.info(f"Received signal {signum}, shutting down gracefully...")
    RUNNING = False


def save_state(agent: MasterTAAAgent, stats: dict):
    """
    Save daemon state for monitoring.

    NOTE: systemd/Supervisor track process state separately.
    This file provides application-level stats only.
    """
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    state = {
        'started_at': stats.get('started_at'),
        'last_heartbeat': datetime.now().isoformat(),
        'leads_processed': stats.get('leads_processed', 0),
        'opportunities_created': stats.get('opportunities_created', 0),
        'uptime_seconds': time.time() - stats.get('start_time', time.time()),
    }
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)


def run_daemon():
    """
    Run TAA agent as daemon process.

    NOTE: When deployed with systemd/Supervisor:
    - Process manager handles PID tracking automatically
    - Restart policy configured in service definition
    - No manual PID file management needed (anti-pattern removed)
    """
    # Set up signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    # Log process information (systemd tracks PID via $MAINPID)
    logger.info(f"TAA Daemon starting (PID: {os.getpid()})")
    logger.info("Process management: systemd/Supervisor (no PID file needed)")

    # Initialize TAA agent
    logger.info("Initializing Master TAA Agent...")
    agent = MasterTAAAgent()
    logger.info("✅ TAA Agent initialized successfully")

    # Stats tracking
    stats = {
        'started_at': datetime.now().isoformat(),
        'start_time': time.time(),
        'leads_processed': 0,
        'opportunities_created': 0,
    }

    logger.info("TAA Daemon started - monitoring for leads...")

    # Main daemon loop
    while RUNNING:
        try:
            # TODO: In production, integrate with Pub/Sub queue
            # For local/VM deployments, use file-based queue as fallback

            # Example: Check for leads in a queue file
            queue_file = Path('.aican/lead_queue.jsonl')
            if queue_file.exists():
                with open(queue_file, 'r') as f:
                    for line in f:
                        if not line.strip():
                            continue

                        try:
                            lead_data = json.loads(line)
                            lead = LeadRecord(**lead_data)

                            logger.info(f"Processing lead: {lead.email}")
                            opportunity = agent.process_lead(lead)

                            stats['leads_processed'] += 1
                            if opportunity:
                                stats['opportunities_created'] += 1
                                logger.info(f"✅ Created opportunity {opportunity.id} for {lead.email}")
                            else:
                                logger.info(f"⚠️  No opportunity created for {lead.email} (rules not matched)")

                        except Exception as e:
                            logger.error(f"Error processing lead: {e}")

                # Clear processed leads
                queue_file.unlink()

            # Save state periodically
            save_state(agent, stats)

            # Sleep before next check
            time.sleep(5)  # Check every 5 seconds

        except Exception as e:
            logger.error(f"Error in daemon loop: {e}")
            time.sleep(10)  # Wait longer on error

    logger.info("TAA Daemon shutting down...")
    logger.info(f"Final stats: {json.dumps(stats, indent=2)}")


def check_status():
    """
    Check daemon status via systemd/Supervisor.

    NOTE: Use system commands for accurate status:
    - systemd: systemctl status aican-master-taa-agent.service
    - Supervisor: supervisorctl status master-taa-agent
    """
    print("TAA Daemon Status Check:")
    print("")
    print("For systemd deployment:")
    print("  $ systemctl status aican-master-taa-agent.service")
    print("  $ journalctl -u aican-master-taa-agent.service -f")
    print("")
    print("For Supervisor deployment:")
    print("  $ supervisorctl status master-taa-agent")
    print("  $ supervisorctl tail -f master-taa-agent")
    print("")

    # Check state file for runtime stats
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'r') as f:
            state = json.load(f)
        print("Runtime Stats (from state file):")
        print(f"  Started: {state.get('started_at')}")
        print(f"  Leads processed: {state.get('leads_processed', 0)}")
        print(f"  Opportunities created: {state.get('opportunities_created', 0)}")
        print(f"  Uptime: {state.get('uptime_seconds', 0):.0f}s")
        print(f"  Last heartbeat: {state.get('last_heartbeat')}")
        return True
    else:
        print("⚠️  State file not found (daemon may not be running)")
        return False


def stop_daemon():
    """
    Stop the daemon via systemd/Supervisor.

    NOTE: Use system commands for proper shutdown:
    - systemd: systemctl stop aican-master-taa-agent.service
    - Supervisor: supervisorctl stop master-taa-agent
    """
    print("To stop the TAA Daemon:")
    print("")
    print("For systemd deployment:")
    print("  $ sudo systemctl stop aican-master-taa-agent.service")
    print("")
    print("For Supervisor deployment:")
    print("  $ supervisorctl stop master-taa-agent")
    print("")
    print("⚠️  Manual process termination not recommended (use service manager)")


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="TAA Agent Daemon")
    parser.add_argument('--daemon', action='store_true', help='Run as daemon')
    parser.add_argument('--status', action='store_true', help='Check daemon status')
    parser.add_argument('--stop', action='store_true', help='Stop daemon')

    args = parser.parse_args()

    if args.daemon:
        run_daemon()
    elif args.status:
        sys.exit(0 if check_status() else 1)
    elif args.stop:
        stop_daemon()
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
