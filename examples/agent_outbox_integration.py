#!/usr/bin/env python3
"""
Example: Wiring Outbox Writer into a Server-Side Agent

This demonstrates how to integrate outbox_writer.py into server-side agents
to enable zero-relay communication.

Correlation: zero-relay-comms-20251026
SOP: v14.0
"""

import sys
from pathlib import Path

# Add scripts to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts'))

from outbox_writer import write_status, write_coordination, write_to_outbox


class ExampleServerAgent:
    """
    Example server-side agent using outbox_writer for zero-relay communication.
    
    This pattern should be applied to agents like:
    - CG (ChatGPT)
    - GG (Google Gemini)
    - CC (Claude Code)
    - CD (Claude Desktop)
    """
    
    def __init__(self, agent_id='CG'):
        self.agent_id = agent_id
        self.correlation_id = f"{agent_id.lower()}-task-example"
    
    def start_task(self, task_description):
        """Notify start of a task."""
        write_coordination(
            from_agent=self.agent_id,
            correlation_id=self.correlation_id,
            summary=f"Starting task: {task_description}",
            priority='P1'
        )
    
    def report_progress(self, status, summary):
        """Report task progress."""
        write_status(
            from_agent=self.agent_id,
            status=status,
            correlation_id=self.correlation_id,
            summary=summary,
            priority='P2'
        )
    
    def complete_task(self, artifact_url=None):
        """Mark task as complete."""
        payload = {'status': 'COMPLETE'}
        if artifact_url:
            payload['artifact_url'] = artifact_url
        
        write_to_outbox({
            'from': self.agent_id,
            'to': 'ALL',
            'type': 'STATUS',
            'priority': 'P1',
            'correlation_id': self.correlation_id,
            'stream': 'coordination',
            'payload': payload
        })
    
    def emit_telemetry(self, latency_ms, error_rate_pct):
        """Emit golden signals telemetry."""
        write_to_outbox({
            'from': self.agent_id,
            'to': 'monitoring',
            'type': 'TELEMETRY',
            'priority': 'P3',
            'correlation_id': self.correlation_id,
            'stream': 'telemetry',
            'payload': {
                'golden_signals': {
                    'latency_p95_ms': latency_ms,
                    'error_rate_pct': error_rate_pct
                }
            }
        })


def example_workflow():
    """Example workflow using the agent."""
    agent = ExampleServerAgent(agent_id='CG')
    
    # 1. Start task
    agent.start_task("Implement zero-relay communication")
    
    # 2. Report progress
    agent.report_progress(
        status='IN_PROGRESS',
        summary='Created dual-auth workflow'
    )
    
    # 3. Emit telemetry
    agent.emit_telemetry(latency_ms=125.5, error_rate_pct=0.0)
    
    # 4. Complete task
    agent.complete_task(
        artifact_url='https://github.com/teano-uTTu-9788/AiCan_2.0/pull/123'
    )
    
    print("✅ Example workflow completed - messages written to outbox")
    print("Bridge daemon will automatically relay them to message_bus.jsonl")


if __name__ == '__main__':
    example_workflow()
