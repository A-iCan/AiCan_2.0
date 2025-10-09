#!/usr/bin/env python3
import json, subprocess, time, os
from pathlib import Path

# Real TAA - measure actual agents
def verify_agent(name):
    result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
    for line in result.stdout.split('\n'):
        if name in line and 'python' in line.lower():
            return True
    return False

def measure_golden_signals():
    # Read from actual monitoring files
    metrics_file = Path('~/DevAge/s23g/monitoring/agent_metrics.jsonl').expanduser()
    if metrics_file.exists():
        lines = metrics_file.read_text().strip().split('\n')
        if lines:
            latest = json.loads(lines[-1])
            return {
                'latency_p95': latest.get('latency_p95', 0),
                'error_rate': latest.get('error_rate', 0),
                'cpu': latest.get('cpu_percent', 0)
            }
    return {'latency_p95': 0, 'error_rate': 0, 'cpu': 0}

# TAA Assessment
agents = {
    'email_learning_loop': verify_agent('email_learning_loop'),
    'email_triage': verify_agent('email_triage'),
    'scientist': verify_agent('scientist'),
    'guardian': verify_agent('guardian')
}

signals = measure_golden_signals()
running_count = sum(1 for v in agents.values() if v)

# Scoring
score = 0
score += min(running_count * 15, 60)  # Up to 60 for agents
score += 20 if signals['error_rate'] < 0.01 else 0
score += 20 if signals['latency_p95'] < 500 else 10

outcome = {
    'taa_score': score,
    'agents_verified': agents,
    'agents_running': running_count,
    'golden_signals': signals,
    'decision': 'APPROVE' if score >= 70 else 'BLOCK',
    'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
}

Path('outcome_locks').mkdir(exist_ok=True)
lock_path = f'outcome_locks/MLP_TAA_VERIFIED_{int(time.time())}.json'
with open(lock_path, 'w') as f:
    json.dump(outcome, f, indent=2)

print(f'{outcome["decision"]}: {score}/100 ({running_count} agents, {lock_path})')
