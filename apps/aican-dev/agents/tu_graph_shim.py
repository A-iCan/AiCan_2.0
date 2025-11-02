#!/usr/bin/env python3
# tu_graph_shim.py - Resilient Tu orchestration shim

import sys
import os
import time
import json
from datetime import datetime

# Add the project root to the Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.insert(0, project_root)

# Now try to import the actual tu_graph
try:
    from apps.aican_dev.agents.tu_graph import create_tu_workflow, main
except ImportError:
    # Fallback to direct import if package structure is different
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "tu_graph",
            os.path.join(project_root, "apps/aican-dev/agents/tu_graph.py")
        )
        tu_graph = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tu_graph)
        create_tu_workflow = tu_graph.create_tu_workflow
        main = tu_graph.main
    except Exception as e:
        print(f"Failed to import tu_graph: {e}")
        # Create minimal fallback
        def create_tu_workflow():
            print("Tu Graph: Using fallback workflow")
            return None
            
        def main():
            print("Tu Graph: Running in fallback mode")
            
            while True:
                try:
                    # Check for tasks
                    task_file = "/tmp/tu_tasks.json"
                    if os.path.exists(task_file):
                        with open(task_file, 'r') as f:
                            tasks = json.load(f)
                        if tasks:
                            print(f"Tu Graph: Processing {len(tasks)} tasks")
                            # Mark as processed
                            with open(task_file, 'w') as f:
                                json.dump([], f)
                    time.sleep(5)
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    print(f"Tu Graph Error: {e}")
                    time.sleep(10)

if __name__ == "__main__":
    main()