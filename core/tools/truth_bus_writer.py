import json
import os
from datetime import datetime

def append_event(agent, event_type, data):
    bus_path = os.path.expanduser('~/DevAge/s23g/truth_bus.jsonl')
    event = {
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'agent': agent,
        'event_type': event_type,
        'data': data
    }
    with open(bus_path, 'a') as f:
        f.write(json.dumps(event) + '\n')
    return event

# Test write
append_event('CD', 'deployment', {'task': 'truth_bus', 'status': 'SUCCESS'})
print('SUCCESS: Truth bus deployed and operational')
