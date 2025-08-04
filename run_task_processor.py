import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path('.').resolve()))

async def process_tasks():
    """Process pending tasks"""
    while True:
        try:
            pending_dir = Path("tasks/pending")
            if pending_dir.exists():
                for task_file in pending_dir.glob("*.json"):
                    print(f"Processing task: {task_file.name}")
                    # Move to processed (placeholder)
                    processed_dir = Path("tasks/processed")
                    processed_dir.mkdir(exist_ok=True)
                    
                    # In real system, this would process the task
                    # For now, just mark as processed
                    task_file.rename(processed_dir / task_file.name)
                    
        except Exception as e:
            print(f"Task processor error: {e}")
        
        await asyncio.sleep(30)

if __name__ == "__main__":
    print("Task Processor running...")
    asyncio.run(process_tasks())
