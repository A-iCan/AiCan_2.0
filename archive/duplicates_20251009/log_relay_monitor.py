#!/usr/bin/env python3
"""Log Relay Monitor - Streams CD coordination to P2"""
import json, os, time, sys
from pathlib import Path

LOG_DIR = Path.home() / 'DevAge' / 's23g' / 'coordination'
OUT_PATH = Path.home() / 'DevAge' / 's23g' / 'coordination' / 'CC_LOG_RELAY_OUT.log'

def monitor():
    print('🚀 Log Relay Monitor active (H₀M Protocol)')
    seen = set()
    
    while True:
        for f in LOG_DIR.glob('*.json'):
            if f.stat().st_mtime > time.time() - 10 and f not in seen:
                try:
                    data = json.loads(f.read_text())
                    msg = f"[{data.get('timestamp','')}] {data.get('from_agent','?')}→{data.get('to_agent','?')}: {data.get('coordination_type','')}"
                    print(msg)
                    OUT_PATH.open('a').write(msg + '\n')
                    seen.add(f)
                except: pass
        time.sleep(2)

if __name__ == '__main__':
    monitor()
