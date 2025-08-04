#!/usr/bin/env python3
"""Test manual improvement of a file"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
from aican.agents.autonomous_code_improver import AutonomousCodeImprover


async def test_improvement():
    # Create Tu Agent
    tu_agent = create_tu_agent_supervisor()
    
    # Create code improver
    improver = AutonomousCodeImprover(tu_agent)
    
    # Test file
    test_file = "/Users/nguythe/AiCan_2.0/test_improvement_target.py"
    
    # Analyze and improve
    print(f"Analyzing {test_file}...")
    with open(test_file, 'r') as f:
        code = f.read()
    metrics = await improver._calculate_metrics(test_file, code)
    print(f"Current score: {metrics.overall_score:.2f}")
    
    if metrics.overall_score < improver.min_quality_threshold:
        print("Creating improvement task...")
        tasks = await improver._generate_improvement_tasks([test_file])
        task = tasks[0] if tasks else None
        
        if task:
            print(f"Task created: {task.improvement_type}")
            print(f"Description: {task.description}")
            
            # Process task
            improver.improvement_tasks[task.task_id] = task
            task.status = "approved"  # Auto-approve for testing
            
            await improver._process_improvement_tasks()
            
            print(f"Task status: {task.status}")
        else:
            print("No improvement task created")
    else:
        print("File already meets quality threshold")


if __name__ == "__main__":
    asyncio.run(test_improvement())