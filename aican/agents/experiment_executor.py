#!/usr/bin/env python3
"""
Jules-powered parallel execution
Target: 300 experiments/day, 60 concurrent

SOP v24.1 Compliant: Uses Jules CLI for subscription-first architecture
"""
import subprocess
import json
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed


class ExperimentExecutor:
    def __init__(self):
        self.backlog = Path("automation/experiments/backlog.jsonl")
        self.results = Path("automation/experiments/results")
        self.results.mkdir(parents=True, exist_ok=True)
        
    def execute_experiment(self, hypothesis):
        """Execute single experiment via Jules CLI"""
        
        try:
            # Jules creates isolated branch + PR
            result = subprocess.run([
                "jules", "experiment",
                "--hypothesis", hypothesis['hypothesis'],
                "--spec", hypothesis['test_spec'],
                "--branch", f"exp/{hypothesis['id']}",
                "--auto-pr"  # Triggers validation workflow
            ], capture_output=True, text=True, timeout=300)
            
            return {
                "id": hypothesis['id'],
                "status": "executed",
                "pr_url": result.stdout.strip(),
                "timestamp": datetime.now().isoformat()
            }
        except subprocess.TimeoutExpired:
            return {
                "id": hypothesis['id'],
                "status": "timeout",
                "error": "Execution exceeded 5 minutes",
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "id": hypothesis['id'],
                "status": "failed",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def execute_batch_parallel(self, max_concurrent=60):
        """Execute up to 300 experiments with 60 concurrent"""
        
        if not self.backlog.exists():
            print("No experiments in backlog")
            return []
            
        experiments = [
            json.loads(line) 
            for line in self.backlog.read_text().strip().split('\n')
            if line.strip()
        ][:300]  # Daily limit
        
        results = []
        with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            futures = {
                executor.submit(self.execute_experiment, exp): exp 
                for exp in experiments
            }
            
            for future in as_completed(futures):
                try:
                    result = future.result()
                    results.append(result)
                    status_icon = "✓" if result['status'] == 'executed' else "✗"
                    print(f"{status_icon} {result['id']} → {result.get('pr_url', result.get('error', 'N/A'))}")
                except Exception as e:
                    exp = futures[future]
                    print(f"✗ {exp['id']}: {e}")
        
        # Save results
        output = self.results / f"batch_{datetime.now():%Y%m%d_%H%M%S}.json"
        output.write_text(json.dumps(results, indent=2))
        
        print(f"\nExecuted {len(results)}/{len(experiments)} experiments")
        print(f"Results saved to: {output}")
        return results


if __name__ == "__main__":
    executor = ExperimentExecutor()
    executor.execute_batch_parallel()
