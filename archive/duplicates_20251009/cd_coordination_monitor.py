#!/usr/bin/env python3
import os, time, json
from datetime import datetime

ROOT = os.path.expanduser('~/DevAge/s23g')
COORD = os.path.join(ROOT, 'coordination')
TRUTH = os.path.join(ROOT, 'truth_bus.jsonl')

def monitor():
    seen = set()
    while True:
        for name in os.listdir(COORD):
            if name.startswith('CC_TO_CD') and name.endswith('.json'):
                path = os.path.join(COORD, name)
                if path not in seen:
                    seen.add(path)
                    with open(TRUTH, 'a') as f:
                        f.write(json.dumps({
                            'ts': datetime.utcnow().isoformat()+'Z',
                            'type': 'cc_message_detected',
                            'file': name
                        }) + '\n')
                    print(f'[{datetime.utcnow().isoformat()}] NEW CC MESSAGE: {name}')
        time.sleep(5)

if __name__ == '__main__':
    monitor()
