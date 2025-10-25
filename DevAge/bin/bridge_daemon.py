#!/usr/bin/env python3
"""
CG↔CU Bridge Daemon
Implements atomic outbox→message_bus bridging per CG's specification
"""

import json
import hashlib
import time
import os
import sys
from pathlib import Path

# Paths
OUTBOX_PATH = "/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl"
BUS_PATH = "/Users/nguythe/DevAge/bus/message_bus.jsonl"
HASH_STORE = "/tmp/bridge_hashes.json"

# Load existing hashes
def load_hashes():
    if os.path.exists(HASH_STORE):
        with open(HASH_STORE, 'r') as f:
            return json.load(f)
    return {}

# Save hashes
def save_hashes(hashes):
    with open(HASH_STORE, 'w') as f:
        json.dump(hashes, f)

# Compute line hash
def line_hash(line):
    return hashlib.sha256(line.encode()).hexdigest()

# Bridge messages
def bridge_messages():
    hashes = load_hashes()
    current_time = time.time()
    
    # Clean old hashes (10 minutes)
    hashes = {k: v for k, v in hashes.items() if current_time - v < 600}
    
    try:
        with open(OUTBOX_PATH, 'r') as f:
            lines = f.readlines()
        
        bridged_count = 0
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if already bridged
            line_hash_val = line_hash(line)
            if line_hash_val in hashes:
                continue
            
            # Parse and add bridge annotation
            try:
                msg = json.loads(line)
                msg['bridged_from_outbox'] = True
                bridged_line = json.dumps(msg) + '\n'
                
                # Append to main bus
                with open(BUS_PATH, 'a') as bus_file:
                    bus_file.write(bridged_line)
                
                # Record hash
                hashes[line_hash_val] = current_time
                bridged_count += 1
                
                print(f"✅ Bridged: {msg.get('correlation_id', 'unknown')}")
                
            except json.JSONDecodeError:
                print(f"❌ Invalid JSON: {line[:50]}...")
                continue
        
        save_hashes(hashes)
        return bridged_count
        
    except FileNotFoundError:
        print("❌ Outbox file not found")
        return 0
    except Exception as e:
        print(f"❌ Bridge error: {e}")
        return 0

if __name__ == "__main__":
    print("🔗 CG↔CU Bridge Daemon Starting...")
    bridged = bridge_messages()
    print(f"📊 Bridged {bridged} messages")
    sys.exit(0)
