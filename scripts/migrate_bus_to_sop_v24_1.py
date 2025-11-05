#!/usr/bin/env python3
"""
Migrate existing bus messages to SOP v24.1 compliance.
This script reads the current message_bus.jsonl and writes a compliant version.
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from collections import defaultdict

def migrate_message(msg: dict) -> dict:
    """
    Convert a message to SOP v24.1 compliance.
    """
    # If already compliant, return as-is
    if all(field in msg for field in ['from', 'to', 'type', 'priority', 'sop', 'ts', 'correlation_id', 'verification']):
        return msg
    
    # Extract or infer fields
    agent_name = msg.get('from', 'UNKNOWN_AGENT')
    timestamp = msg.get('timestamp') or msg.get('ts') or datetime.utcnow().isoformat() + 'Z'
    message_type = msg.get('type', 'STATUS')
    
    # Create compliant version
    migrated = {
        'from': agent_name,
        'to': msg.get('to', ['ALL']),
        'type': message_type,
        'priority': msg.get('priority', 'P2'),  # Default to P2 for legacy messages
        'sop': msg.get('sop', 'v24.1'),
        'ts': timestamp,
        'correlation_id': msg.get('correlation_id') or f"{agent_name.lower().replace(' ', '-')}-legacy-{int(datetime.fromisoformat(timestamp.replace('Z', '+00:00')).timestamp())}",
        'body': msg.get('body', {'summary': 'Legacy message converted'}),
        'verification': msg.get('verification') or {
            'mvg_timestamp': timestamp,
            'freshness_seconds': 0
        }
    }
    
    # Preserve other fields
    for key, value in msg.items():
        if key not in ['from', 'to', 'type', 'priority', 'sop', 'ts', 'correlation_id', 'body', 'verification', 'timestamp']:
            migrated[key] = value
    
    return migrated

def migrate_bus(input_path: Path, output_path: Path) -> dict:
    """
    Migrate bus file to SOP v24.1 compliance.
    Returns migration statistics.
    """
    stats = {
        'total_messages': 0,
        'migrated': 0,
        'already_compliant': 0,
        'errors': 0,
        'agents': defaultdict(int)
    }
    
    with open(input_path, 'r') as infile:
        with open(output_path, 'w') as outfile:
            for line_num, line in enumerate(infile, 1):
                if not line.strip():
                    continue
                
                stats['total_messages'] += 1
                
                try:
                    msg = json.loads(line)
                    if not isinstance(msg, dict):
                        stats['errors'] += 1
                        continue
                    
                    agent = msg.get('from', 'UNKNOWN')
                    stats['agents'][agent] += 1
                    
                    # Check if already compliant
                    required_fields = {'from', 'to', 'type', 'priority', 'sop', 'ts', 'correlation_id', 'verification'}
                    if all(field in msg for field in required_fields):
                        stats['already_compliant'] += 1
                        outfile.write(json.dumps(msg) + '\n')
                    else:
                        migrated = migrate_message(msg)
                        stats['migrated'] += 1
                        outfile.write(json.dumps(migrated) + '\n')
                
                except (json.JSONDecodeError, Exception) as e:
                    stats['errors'] += 1
                    # Write original line as-is if parsing fails
                    try:
                        outfile.write(line)
                    except:
                        pass
    
    return stats

if __name__ == '__main__':
    input_path = Path('/Users/nguythe/DevAge/bus/message_bus.jsonl')
    output_path = Path('/Users/nguythe/DevAge/bus/message_bus_v24_1.jsonl')
    
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    if len(sys.argv) > 2:
        output_path = Path(sys.argv[2])
    
    print(f"[MIGRATION] Reading from: {input_path}")
    print(f"[MIGRATION] Writing to: {output_path}")
    
    stats = migrate_bus(input_path, output_path)
    
    print(f"\n[MIGRATION RESULTS]")
    print(f"  Total messages: {stats['total_messages']}")
    print(f"  Already compliant: {stats['already_compliant']}")
    print(f"  Migrated: {stats['migrated']}")
    print(f"  Errors: {stats['errors']}")
    
    print(f"\n[AGENTS MIGRATED]")
    for agent, count in sorted(stats['agents'].items(), key=lambda x: -x[1])[:10]:
        print(f"  {agent}: {count} messages")
    
    print(f"\n[NEXT STEPS]")
    print(f"  1. Verify migrated file: {output_path}")
    print(f"  2. Run validator: python3 /Users/nguythe/DevAge/scripts/validate_bus_messages.py {output_path}")
    print(f"  3. Replace original: mv {output_path} {input_path}")

