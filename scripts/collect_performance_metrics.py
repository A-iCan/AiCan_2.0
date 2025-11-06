#!/usr/bin/env python3
"""
Performance Metrics Collection Script.
Runs tests and collects execution time metrics for statistical analysis.

Outputs JSON file with metrics in format:
[{"execution_time_ms": 120}, {"execution_time_ms": 115}, ...]

Authority: SOP v24.1 - AiDSM Data Collection
"""

import json
import sys
import time
import subprocess
from pathlib import Path

def run_test_suite(output_file, num_iterations=10):
    """
    Runs the test suite multiple times and collects execution metrics.
    
    Args:
        output_file: Path to output JSON file
        num_iterations: Number of test iterations to run
    """
    metrics = []
    
    print(f"[MetricsCollector] Running {num_iterations} test iterations...")
    
    for i in range(num_iterations):
        start_time = time.time()
        
        # Run your actual test suite here
        # Example: subprocess.run(["npm", "test"], check=True, capture_output=True)
        # For demonstration, we'll simulate with a simple command
        try:
            result = subprocess.run(
                ["python3", "-c", "import time; time.sleep(0.1); print('Test passed')"],
                check=True,
                capture_output=True,
                timeout=30
            )
            
            end_time = time.time()
            execution_time_ms = (end_time - start_time) * 1000
            
            metrics.append({
                "execution_time_ms": execution_time_ms,
                "iteration": i + 1,
                "status": "passed"
            })
            
            print(f"  Iteration {i+1}/{num_iterations}: {execution_time_ms:.2f}ms")
            
        except subprocess.TimeoutExpired:
            print(f"  Iteration {i+1}/{num_iterations}: TIMEOUT")
            metrics.append({
                "execution_time_ms": 30000,  # Max timeout
                "iteration": i + 1,
                "status": "timeout"
            })
        except subprocess.CalledProcessError as e:
            print(f"  Iteration {i+1}/{num_iterations}: FAILED")
            end_time = time.time()
            execution_time_ms = (end_time - start_time) * 1000
            metrics.append({
                "execution_time_ms": execution_time_ms,
                "iteration": i + 1,
                "status": "failed"
            })
    
    # Write metrics to file
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(metrics, f, indent=2)
    
    print(f"[MetricsCollector] Metrics saved to: {output_file}")
    print(f"[MetricsCollector] Total iterations: {len(metrics)}")
    
    # Summary statistics
    execution_times = [m["execution_time_ms"] for m in metrics if m["status"] == "passed"]
    if execution_times:
        avg_time = sum(execution_times) / len(execution_times)
        print(f"[MetricsCollector] Average execution time: {avg_time:.2f}ms")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 collect_performance_metrics.py <output_file.json>")
        print("Example: python3 collect_performance_metrics.py results/control_metrics.json")
        sys.exit(1)
    
    output_file = sys.argv[1]
    run_test_suite(output_file, num_iterations=10)

