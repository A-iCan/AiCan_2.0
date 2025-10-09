#!/usr/bin/env python3
import json, os
from datetime import datetime

def assess_agent(name, criteria):
    scores = {}
    for criterion, target in criteria.items():
        # Simplified scoring (real TAA would analyze logs, metrics)
        scores[criterion] = 0 if target == 'missing' else 65
    
    avg = sum(scores.values()) / len(scores) if scores else 0
    status = 'APPROVE' if avg >= 80 else 'CONDITIONAL' if avg >= 75 else 'BLOCK'
    
    return {
        'agent': name,
        'scores': scores,
        'average': round(avg, 1),
        'status': status,
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    }

agents_criteria = {
    'scientist_agent': {'autonomy': 'missing', 'persistence': 'missing', 'sdk': 'missing'},
    'email_agent': {'autonomy': 'missing', 'persistence': 'missing', 'sdk': 'missing'},
    'guardian_agent': {'active': 'yes', 'monitoring': 'partial', 'sdk': 'missing'},
    'relay_v2': {'batch_support': 'yes', 'instrumentation': 'partial', 'sdk': 'n/a'}
}

results = [assess_agent(name, crit) for name, crit in agents_criteria.items()]

with open(os.path.expanduser('~/DevAge/s23g/outcomes/taa_dual_gate.json'), 'w') as f:
    json.dump({'timestamp': datetime.utcnow().isoformat()+'Z', 'assessments': results}, f, indent=2)

for r in results:
    print(f"{r['agent']}: {r['status']} ({r['average']}/100)")
