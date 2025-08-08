#!/usr/bin/env python3
"""
Standalone health check for OpenAI deployment system
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

def check_deployment_health():
    """Check health of deployment system"""
    health_status = {
        'timestamp': datetime.now().isoformat(),
        'processes': {},
        'status_files': {},
        'resource_usage': {},
        'alerts': []
    }
    
    # Check for test agents
    try:
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        test_agents = [line for line in result.stdout.split('\n') if 'test_agent.py' in line and 'grep' not in line]
        health_status['processes']['test_agents'] = len(test_agents)
        
        # Check persistence system
        persistence_processes = [line for line in result.stdout.split('\n') if 'agent_persistence_system.py' in line]
        health_status['processes']['persistence_manager'] = len(persistence_processes)
        
    except Exception as e:
        health_status['alerts'].append(f"Process check failed: {e}")
        
    # Check status files
    status_files = [
        '/Users/nguythe/AiCan_2.0/simple_openai_deployment_status.json',
        '/Users/nguythe/AiCan_2.0/persistence_status.json'
    ]
    
    for status_file in status_files:
        path = Path(status_file)
        if path.exists():
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                    health_status['status_files'][path.name] = {
                        'last_modified': datetime.fromtimestamp(path.stat().st_mtime).isoformat(),
                        'data': data
                    }
            except Exception as e:
                health_status['alerts'].append(f"Status file {path.name} error: {e}")
        else:
            health_status['alerts'].append(f"Missing status file: {path.name}")
            
    # Resource usage
    try:
        import psutil
        health_status['resource_usage'] = {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent
        }
    except ImportError:
        health_status['alerts'].append("psutil not available for resource monitoring")
    except Exception as e:
        health_status['alerts'].append(f"Resource monitoring failed: {e}")
        
    return health_status

if __name__ == "__main__":
    health = check_deployment_health()
    print(json.dumps(health, indent=2))
    
    # Exit with non-zero if there are alerts
    if health['alerts']:
        sys.exit(1)
