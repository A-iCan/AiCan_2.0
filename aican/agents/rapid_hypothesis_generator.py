#!/usr/bin/env python3
"""
Gemini-powered hypothesis generation
Target: 50 hypotheses/day (Google Ultra limit)

SOP v24.1 Compliant: Uses Gemini CLI for subscription-first architecture
"""
import subprocess
import json
from datetime import datetime
from pathlib import Path


class RapidHypothesisGen:
    def __init__(self):
        self.output = Path("automation/experiments/backlog.jsonl")
        self.output.parent.mkdir(parents=True, exist_ok=True)
        
    def generate_batch(self, analysis_target):
        """Generate 10 hypotheses per analysis (5 analyses/day = 50 hypotheses)"""
        
        prompt = f"""Analyze: {analysis_target}
        
Generate 10 experiment hypotheses ranked by potential impact.
Each must be independently testable in <5 minutes.

Output JSON array:
[{{
  "id": "EXP-{datetime.now():%Y%m%d}-001",
  "hypothesis": "Changing X will improve Y by Z%",
  "test_spec": "Modify file A, measure metric B, compare baseline",
  "baseline_metric": "current_value",
  "success_criteria": "p<0.01 AND effect>0.20",
  "estimated_impact": "high|medium|low"
}}]"""

        try:
            result = subprocess.run([
                "gemini", "code", "generate",
                "--prompt", prompt,
                "--model", "gemini-2.0-flash-thinking-exp-1219"  # Deep research
            ], capture_output=True, text=True, check=True, timeout=120)
            
            return json.loads(result.stdout)
        except subprocess.CalledProcessError as e:
            print(f"Error calling Gemini CLI: {e.stderr}")
            raise
        except json.JSONDecodeError as e:
            print(f"Error parsing Gemini output: {e}")
            raise
        except FileNotFoundError:
            print("Error: Gemini CLI not found. Please install and authenticate Google Gemini CLI")
            raise
    
    def daily_generation(self):
        """Run 5 analyses = 50 hypotheses (max quota)"""
        targets = [
            "Performance: Identify 10 optimization opportunities",
            "Code Quality: Find 10 refactoring improvements", 
            "Test Coverage: Generate 10 missing test cases",
            "Security: Identify 10 vulnerability fixes",
            "Features: Propose 10 user-facing enhancements"
        ]
        
        all_hypotheses = []
        for target in targets:
            try:
                batch = self.generate_batch(target)
                all_hypotheses.extend(batch)
            except Exception as e:
                print(f"Warning: Failed to generate batch for '{target}': {e}")
                continue
            
        # Write to backlog
        with open(self.output, 'w') as f:
            for h in all_hypotheses:
                f.write(json.dumps(h) + '\n')
                
        print(f"Generated {len(all_hypotheses)} hypotheses")
        return len(all_hypotheses)


if __name__ == "__main__":
    gen = RapidHypothesisGen()
    gen.daily_generation()
