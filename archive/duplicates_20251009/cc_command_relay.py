#!/usr/bin/env python3
"""
CC Command Relay - Execute CD's orchestrated commands in P2
Pure Python implementation (no bash dependencies)

Architecture: CD writes command JSON → CC executes in P2 → logs outcome
"""

import json
import os
import subprocess
import time
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict


ROOT = Path.home() / 'DevAge'
COORD = ROOT / 's23g' / 'coordination'
CMD_DIR = COORD / 'commands'
LOG_DIR = ROOT / 's23g' / 'logs' / 'relay'
OUTCOME_DIR = ROOT / 's23g' / 'outcome_locks'
HEARTBEAT = OUTCOME_DIR / 'CC_COMMAND_RELAY_HEARTBEAT.json'


class CCCommandRelay:
    """Execute commands orchestrated by CD in P2"""

    def __init__(self):
        self.commands_processed = 0
        self.start_time = datetime.now(timezone.utc)

        # Create directories
        CMD_DIR.mkdir(parents=True, exist_ok=True)
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        OUTCOME_DIR.mkdir(parents=True, exist_ok=True)

    def update_heartbeat(self):
        """Update heartbeat file"""
        heartbeat = {
            'agent': 'CC_COMMAND_RELAY',
            'status': 'RUNNING',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'pid': os.getpid(),
            'commands_processed': self.commands_processed,
            'location': 'P2 (iTerm via CC in P1)'
        }

        with open(HEARTBEAT, 'w') as f:
            json.dump(heartbeat, f, indent=2)

    def execute_command(self, cmd_file: Path) -> Dict:
        """
        Execute single command from JSON file

        Returns:
            Outcome dict with metrics
        """
        base = cmd_file.stem
        log_file = LOG_DIR / f"exec_{base}.log"
        outcome_file = OUTCOME_DIR / f"outcome_{base}.json"

        print(f"[{datetime.now(timezone.utc).isoformat()}] ➤ Processing: {cmd_file.name}")

        # Read command
        try:
            with open(cmd_file) as f:
                cmd_data = json.load(f)
        except Exception as e:
            print(f"❌ Failed to read command: {e}")
            return {'svc_decision': 'FAIL', 'error': str(e)}

        shell_command = cmd_data.get('shell_command', '')
        if not shell_command:
            print(f"❌ No shell_command in {cmd_file.name}")
            return {'svc_decision': 'FAIL', 'error': 'missing shell_command'}

        # Execute with timing
        start_ms = int(time.time() * 1000)

        try:
            with open(log_file, 'w') as log:
                log.write(f"[{datetime.now(timezone.utc).isoformat()}] ➤ Executing: {shell_command}\n")

                # Use Popen with noninteractive environment to prevent approval prompts
                env = dict(os.environ, DEBIAN_FRONTEND='noninteractive')
                process = subprocess.Popen(
                    ['/bin/bash', '-c', shell_command],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    env=env,
                    start_new_session=True
                )
                exitcode = process.wait(timeout=300)

        except subprocess.TimeoutExpired:
            exitcode = 124  # Standard timeout exit code
            with open(log_file, 'a') as log:
                log.write(f"\n❌ Command timed out after 300s\n")
        except Exception as e:
            exitcode = 1
            with open(log_file, 'a') as log:
                log.write(f"\n❌ Execution error: {e}\n")

        end_ms = int(time.time() * 1000)
        latency_ms = end_ms - start_ms

        # Write outcome lock
        outcome = {
            'experiment_id': base,
            'timestamp': cmd_data.get('timestamp', datetime.now(timezone.utc).isoformat()),
            'svc_decision': 'PASS' if exitcode == 0 else 'FAIL',
            'exit_code': exitcode,
            'metrics': {
                'latency_ms': latency_ms,
                'error_rate': 0.0 if exitcode == 0 else 1.0
            },
            'priority': cmd_data.get('priority', 'NORMAL'),
            'log_file': str(log_file)
        }

        with open(outcome_file, 'w') as f:
            json.dump(outcome, f, indent=2)

        print(f"✅ Outcome: {outcome_file.name} (latency: {latency_ms}ms, exit: {exitcode})")

        # Archive processed command
        archive_dir = CMD_DIR / '.processed'
        archive_dir.mkdir(exist_ok=True)
        cmd_file.rename(archive_dir / cmd_file.name)

        return outcome

    def run(self):
        """Main relay loop"""
        print(f"🚀 CC Command Relay active (PID: {os.getpid()})")
        print(f"   Watching: {CMD_DIR}")
        print(f"   Logs: {LOG_DIR}")
        print(f"   Outcomes: {OUTCOME_DIR}")

        self.update_heartbeat()

        try:
            while True:
                # Process all pending commands
                for cmd_file in CMD_DIR.glob('*.json'):
                    try:
                        self.execute_command(cmd_file)
                        self.commands_processed += 1
                        self.update_heartbeat()
                    except Exception as e:
                        print(f"❌ Error processing {cmd_file.name}: {e}")

                time.sleep(2)  # Check every 2s

        except KeyboardInterrupt:
            print("\n⏸️  CC Command Relay stopped")
            self.update_heartbeat()


if __name__ == '__main__':
    relay = CCCommandRelay()
    relay.run()
