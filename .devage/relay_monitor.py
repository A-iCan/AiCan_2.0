#!/usr/bin/env python3
import time
import subprocess
import json
from pathlib import Path

def monitor_relay():
    config_path = Path('.devage/relay_config.json')
    if config_path.exists():
        with open(config_path) as f:
            config = json.load(f)
        
        # Simple health check
        try:
            result = subprocess.run(['curl', '-s', f"http://{config['host']}:{config['port']}/health"], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                print("Relay health: OK")
                return True
        except:
            pass
    
    print("Relay health: FAILED")
    return False

if __name__ == "__main__":
    monitor_relay()
