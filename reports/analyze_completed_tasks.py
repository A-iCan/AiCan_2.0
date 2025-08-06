#!/usr/bin/env python3
"""
Analyze and list all successfully completed tasks
"""

import re
from datetime import datetime
from collections import defaultdict

def analyze_tasks():
    log_file = "logs/agents/code_improver.log"
    
    # Track tasks and their details
    tasks = defaultdict(dict)
    
    try:
        with open(log_file, 'r') as f:
            for line in f:
                # Find approved tasks
                if "approved by Tu Agent" in line:
                    match = re.search(r'Task (\w+) approved', line)
                    if match:
                        task_id = match.group(1)
                        tasks[task_id]['approved'] = True
                        
                        # Extract timestamp
                        timestamp_match = re.match(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})', line)
                        if timestamp_match:
                            tasks[task_id]['timestamp'] = timestamp_match.group(1)
                
                # Find file improvements
                if "Code improvement for" in line:
                    match = re.search(r'Code improvement for ([^:]+):', line)
                    if match:
                        file_path = match.group(1).strip()
                        # Find associated task
                        task_match = re.search(r'request (\w+-\w+-\w+-\w+-\w+)', line)
                        if task_match:
                            request_id = task_match.group(1)
                            # Map to task
                            for task_id in tasks:
                                if request_id in line:
                                    tasks[task_id]['file'] = file_path
                                    
                        # Extract quality improvement
                        quality_match = re.search(r'from ([\d.]+) to ([\d.]+)', line)
                        if quality_match:
                            for task_id in tasks:
                                if file_path in tasks[task_id].get('file', ''):
                                    tasks[task_id]['quality_from'] = float(quality_match.group(1))
                                    tasks[task_id]['quality_to'] = float(quality_match.group(2))
    
    except Exception as e:
        print(f"Error reading log: {e}")
        return
    
    # Analyze files in error log too
    error_log = "logs/agents/autonomous_code_improver_error.log"
    try:
        with open(error_log, 'r') as f:
            content = f.read()
            
            # Find all file improvements
            file_improvements = re.findall(r'Code improvement for ([^:]+): Improve code quality from ([\d.]+) to ([\d.]+)', content)
            
            # Count approvals by file
            file_counts = defaultdict(int)
            for file_path, from_q, to_q in file_improvements:
                file_counts[file_path.strip()] += 1
    
    except:
        file_counts = {}
    
    # Print analysis
    print("📊 Successfully Completed Tasks Analysis")
    print("=" * 80)
    print(f"Total approved tasks: {len([t for t in tasks.values() if t.get('approved')])}")
    print(f"Total unique files improved: {len(file_counts)}")
    print("\n")
    
    # Most improved files
    print("🏆 Top 10 Most Improved Files:")
    print("-" * 80)
    sorted_files = sorted(file_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    for i, (file_path, count) in enumerate(sorted_files, 1):
        print(f"{i:2d}. {file_path:<50} ({count} improvements)")
    
    # Recent successful tasks
    print("\n\n📅 Recent Successfully Completed Tasks:")
    print("-" * 80)
    
    # Get tasks with timestamps
    timed_tasks = [(tid, t) for tid, t in tasks.items() if 'timestamp' in t and t.get('approved')]
    timed_tasks.sort(key=lambda x: x[1]['timestamp'], reverse=True)
    
    for i, (task_id, task) in enumerate(timed_tasks[:10], 1):
        print(f"\nTask {i}: {task_id}")
        print(f"  Time: {task.get('timestamp', 'Unknown')}")
        if 'file' in task:
            print(f"  File: {task['file']}")
        if 'quality_from' in task and 'quality_to' in task:
            improvement = task['quality_to'] - task['quality_from']
            print(f"  Quality: {task['quality_from']:.2f} → {task['quality_to']:.2f} (+{improvement:.2f})")
    
    # Summary statistics
    print("\n\n📈 Task Performance Summary:")
    print("-" * 80)
    
    # Count files by extension
    extensions = defaultdict(int)
    for file_path in file_counts:
        if '.' in file_path:
            ext = file_path.split('.')[-1]
            extensions[ext] += file_counts[file_path]
    
    print("Files improved by type:")
    for ext, count in sorted(extensions.items(), key=lambda x: x[1], reverse=True):
        print(f"  .{ext}: {count} improvements")
    
    # Calculate total quality improvements
    total_improvements = 0
    quality_gains = []
    for task in tasks.values():
        if 'quality_from' in task and 'quality_to' in task:
            gain = task['quality_to'] - task['quality_from']
            quality_gains.append(gain)
            total_improvements += 1
    
    if quality_gains:
        avg_gain = sum(quality_gains) / len(quality_gains)
        print(f"\nAverage quality improvement: +{avg_gain:.2f}")
        print(f"Total tasks with quality data: {total_improvements}")

if __name__ == "__main__":
    analyze_tasks()