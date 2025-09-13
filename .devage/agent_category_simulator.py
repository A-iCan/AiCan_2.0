
import time
import json
import sys
import os

def simulate_agent_category(category_name):
    """Simulate agent category running"""
    while True:
        # Update registry with active status
        registry_file = ".devage/agent_categories_registry.json"
        if os.path.exists(registry_file):
            with open(registry_file, 'r') as f:
                registry = json.load(f)
            
            # Update timestamps for category
            for agent in registry.get(category_name, []):
                agent["last_heartbeat"] = time.time()
                
            with open(registry_file, 'w') as f:
                json.dump(registry, f, indent=2)
        
        time.sleep(30)  # Heartbeat every 30 seconds

if __name__ == "__main__":
    category = sys.argv[1] if len(sys.argv) > 1 else "core_development"
    simulate_agent_category(category)
