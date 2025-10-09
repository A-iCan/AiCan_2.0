#!/usr/bin/env python3
"""
CD Command Writer - Helper for CD to orchestrate P2 execution via CC

Architecture: CD writes command JSON → CC picks up → executes in P2
This respects app sandboxing (CD cannot directly execute to P2)
"""

import json
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Optional


ROOT = Path.home() / 'DevAge'
CMD_DIR = ROOT / 's23g' / 'coordination' / 'commands'
OUTCOME_DIR = ROOT / 's23g' / 'outcome_locks'
COORD_DIR = ROOT / 's23g' / 'coordination'
STATUS_FILE = COORD_DIR / 'CD_STATUS.json'


class CDCommandWriter:
    """Helper for CD to delegate commands to CC for P2 execution"""

    def __init__(self):
        CMD_DIR.mkdir(parents=True, exist_ok=True)
        OUTCOME_DIR.mkdir(parents=True, exist_ok=True)
        COORD_DIR.mkdir(parents=True, exist_ok=True)

    def write_command(
        self,
        shell_command: str,
        description: str,
        priority: str = 'NORMAL',
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Write command JSON for CC to execute

        Args:
            shell_command: Bash command to execute in P2
            description: Human-readable description
            priority: 'HIGH', 'NORMAL', or 'LOW'
            metadata: Additional context

        Returns:
            Command ID (experiment_id)
        """
        command_id = f"CD_CMD_{uuid.uuid4().hex[:8]}"

        cmd_json = {
            'command_id': command_id,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'from_agent': 'CD',
            'to_agent': 'CC',
            'coordination_type': 'COMMAND_EXECUTION',
            'shell_command': shell_command,
            'description': description,
            'priority': priority,
            'metadata': metadata or {}
        }

        cmd_file = CMD_DIR / f"{command_id}.json"
        with open(cmd_file, 'w') as f:
            json.dump(cmd_json, f, indent=2)

        print(f"✅ Command written: {cmd_file}")
        print(f"   Shell: {shell_command}")
        print(f"   Description: {description}")
        print(f"   Awaiting CC execution...")

        return command_id

    def check_outcome(self, command_id: str) -> Optional[Dict]:
        """
        Check if command execution completed

        Returns:
            Outcome lock JSON if exists, None if still pending
        """
        outcome_file = OUTCOME_DIR / f"outcome_{command_id}.json"

        if not outcome_file.exists():
            return None

        with open(outcome_file) as f:
            return json.load(f)

    def wait_for_completion(self, command_id: str, timeout_seconds: int = 300) -> Dict:
        """
        Wait for command to complete (blocking)

        Args:
            command_id: Command ID to wait for
            timeout_seconds: Max wait time

        Returns:
            Outcome lock JSON

        Raises:
            TimeoutError: If command doesn't complete in time
        """
        import time

        start = time.time()
        while time.time() - start < timeout_seconds:
            outcome = self.check_outcome(command_id)
            if outcome:
                status = outcome.get('svc_decision', 'UNKNOWN')
                latency = outcome.get('metrics', {}).get('latency_ms', 0)
                print(f"✅ Command completed: {status} (latency: {latency}ms)")
                return outcome

            time.sleep(1)

        raise TimeoutError(f"Command {command_id} did not complete within {timeout_seconds}s")

    def update_status(
        self,
        status: str,
        phase: Optional[str] = None,
        progress: Optional[float] = None,
        extra: Optional[Dict] = None
    ):
        """
        Update CD status file for progress monitoring

        Args:
            status: Current status (e.g., 'INTENT_CREATED', 'EXECUTING', 'DONE')
            phase: Current phase (e.g., 'dispatch', 'execution', 'validation')
            progress: Progress percentage (0.0 to 100.0)
            extra: Additional metadata
        """
        status_data = {
            'coordinator': 'CD',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'status': status
        }

        if phase is not None:
            status_data['current_phase'] = phase

        if progress is not None:
            status_data['progress'] = progress

        if extra:
            status_data.update(extra)

        with open(STATUS_FILE, 'w') as f:
            json.dump(status_data, f, indent=2)

        print(f"📊 Status updated: {status} ({phase or 'no phase'})")


def example_usage():
    """Example: CD orchestrating P2 execution via CC with status updates"""
    writer = CDCommandWriter()

    # Example 1: Simple command with status tracking
    writer.update_status('STARTING', phase='initialization', progress=0.0)

    cmd_id = writer.write_command(
        shell_command='echo "Hello from CD via CC to P2"',
        description='Test CD→CC→P2 relay',
        priority='NORMAL'
    )

    writer.update_status('INTENT_CREATED', phase='dispatch', progress=10.0)

    # Example 2: Run audit with full status lifecycle
    writer.update_status('EXECUTING', phase='audit_setup', progress=25.0)

    audit_cmd_id = writer.write_command(
        shell_command='cd ~/DevAge/s23g/tools && python3 unified_audit_v1_3.py --fast',
        description='Run unified audit via CC relay',
        priority='HIGH',
        metadata={
            'audit_type': 'unified',
            'mode': 'fast',
            'orchestrator': 'CD'
        }
    )

    writer.update_status('WAITING', phase='audit_execution', progress=50.0)

    # Wait for completion
    try:
        outcome = writer.wait_for_completion(audit_cmd_id, timeout_seconds=60)

        if outcome['svc_decision'] == 'PASS':
            writer.update_status('DONE', phase='completed', progress=100.0, extra={
                'result': 'OK',
                'latency_ms': outcome['metrics']['latency_ms']
            })
            print(f"\n✅ Audit Result: {outcome['svc_decision']}")
        else:
            writer.update_status('FAILED', phase='completed', progress=100.0, extra={
                'result': 'FAIL',
                'exit_code': outcome['exit_code']
            })
            print(f"\n❌ Audit Result: {outcome['svc_decision']}")

        print(f"   Latency: {outcome['metrics']['latency_ms']}ms")
        print(f"   Log: {outcome['log_file']}")

    except TimeoutError as e:
        writer.update_status('TIMEOUT', phase='error', progress=0.0, extra={
            'error': str(e)
        })
        print(f"⚠️ {e}")


if __name__ == '__main__':
    example_usage()
