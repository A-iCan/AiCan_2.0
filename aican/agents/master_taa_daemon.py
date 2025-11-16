#!/usr/bin/env python3
"""
TAA Agent Daemon - Production-Grade Daemon Wrapper

This daemon continuously monitors for new leads and processes them
through the TAA (Test-Analyze-Adapt) pipeline to create opportunities.

Usage:
    python3 aican/agents/master_taa_daemon.py --daemon
    python3 aican/agents/master_taa_daemon.py --status
    python3 aican/agents/master_taa_daemon.py --stop

Author: CC (Claude Code)
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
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
PID_FILE = '.aican/taa_daemon.pid'
STATE_FILE = '.aican/taa_daemon_state.json'


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    global RUNNING
    logger.info(f"Received signal {signum}, shutting down gracefully...")
    RUNNING = False


def write_pid():
    """Write PID file for daemon tracking."""
    os.makedirs(os.path.dirname(PID_FILE), exist_ok=True)
    with open(PID_FILE, 'w') as f:
        f.write(str(os.getpid()))
    logger.info(f"PID {os.getpid()} written to {PID_FILE}")


def remove_pid():
    """Remove PID file on shutdown."""
    if os.path.exists(PID_FILE):
        os.remove(PID_FILE)
        logger.info(f"Removed PID file: {PID_FILE}")


def save_state(agent: MasterTAAAgent, stats: dict):
    """Save daemon state for monitoring."""
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    state = {
        'pid': os.getpid(),
        'started_at': stats.get('started_at'),
        'last_heartbeat': datetime.now().isoformat(),
        'leads_processed': stats.get('leads_processed', 0),
        'opportunities_created': stats.get('opportunities_created', 0),
        'uptime_seconds': time.time() - stats.get('start_time', time.time()),
    }
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)


def run_daemon():
    """Run TAA agent as daemon process."""
    # Set up signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    # Write PID file
    write_pid()

    try:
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
                # TODO: In production, this would poll a queue or webhook endpoint
                # For now, we'll check for leads in a queue file or database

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

    finally:
        remove_pid()


def check_status():
    """Check if daemon is running and print status."""
    if not os.path.exists(PID_FILE):
        print("TAA Daemon: NOT RUNNING")
        return False

    with open(PID_FILE, 'r') as f:
        pid = int(f.read().strip())

    # Check if process is actually running
    try:
        os.kill(pid, 0)  # Signal 0 doesn't kill, just checks
        print(f"TAA Daemon: RUNNING (PID {pid})")

        # Print state if available
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, 'r') as f:
                state = json.load(f)
            print(f"Started: {state.get('started_at')}")
            print(f"Leads processed: {state.get('leads_processed', 0)}")
            print(f"Opportunities created: {state.get('opportunities_created', 0)}")
            print(f"Uptime: {state.get('uptime_seconds', 0):.0f}s")

        return True
    except OSError:
        print(f"TAA Daemon: STALE PID {pid} (process not running)")
        remove_pid()
        return False


def stop_daemon():
    """Stop the running daemon."""
    if not os.path.exists(PID_FILE):
        print("TAA Daemon: NOT RUNNING")
        return

    with open(PID_FILE, 'r') as f:
        pid = int(f.read().strip())

    try:
        print(f"Stopping TAA Daemon (PID {pid})...")
        os.kill(pid, signal.SIGTERM)

        # Wait for graceful shutdown
        for i in range(10):
            try:
                os.kill(pid, 0)
                time.sleep(1)
            except OSError:
                print("✅ TAA Daemon stopped successfully")
                return

        # Force kill if still running
        print("Forcing TAA Daemon shutdown...")
        os.kill(pid, signal.SIGKILL)
        remove_pid()

    except OSError as e:
        print(f"Error stopping daemon: {e}")
        remove_pid()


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
