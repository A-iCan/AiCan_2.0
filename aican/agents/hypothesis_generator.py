#!/usr/bin/env python3
"""
Gemini Deep Research: Hypothesis Generator
Generates 50 testable hypotheses per day using Gemini 2.0 Flash Thinking

SOP v24.1 Compliance:
- Subscription-first (Gemini API, zero marginal cost)
- Event-driven (not continuous)
- Quota-aware (50/day limit)
"""

import json
import os
import random
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

# Try to use google-generativeai SDK if available
try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    print("⚠️  google-generativeai not installed, falling back to CLI")


class HypothesisGenerator:
    """
    Generate testable hypotheses using Gemini Deep Research.
    
    Daily quota: 50 hypotheses (5 batches × 10 hypotheses)
    Model: gemini-2.0-flash-thinking-exp-1219
    Output: automation/hypotheses/queue.jsonl
    """
    
    def __init__(
        self,
        output_path: str = "automation/hypotheses/queue.jsonl",
        batch_size: int = 10,
        num_batches: int = 5,
        model: str = "gemini-2.0-flash-thinking-exp-1219"
    ):
        self.output_path = Path(output_path)
        self.batch_size = batch_size
        self.num_batches = num_batches
        self.model = model
        
        # Ensure output directory exists
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize Gemini if SDK available
        if GENAI_AVAILABLE:
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                genai.configure(api_key=api_key)
                self.use_sdk = True
            else:
                self.use_sdk = False
                print("⚠️  GEMINI_API_KEY not set, falling back to CLI")
        else:
            self.use_sdk = False
    
    def generate_batch_via_sdk(self, batch_num: int) -> List[Dict[str, Any]]:
        """Generate hypotheses using Gemini SDK."""
        model = genai.GenerativeModel(
            model_name=self.model,
            generation_config={
                "temperature": 0.7,
                "top_p": 0.95,
                "max_output_tokens": 4096,
            }
        )
        
        prompt = f"""You are a code improvement hypothesis generator for the AiCan repository.

Generate {self.batch_size} testable code improvement hypotheses (batch {batch_num + 1}/{self.num_batches}).

Each hypothesis should:
1. Target a specific file or module in the codebase
2. Propose a concrete, measurable improvement
3. Include a test command to validate the change
4. Be independently testable (no dependencies on other hypotheses)

Focus areas:
- Test coverage improvements (target <80% coverage files)
- Type hint additions (Python 3.10+ syntax)
- Performance optimizations (algorithmic improvements)
- Code quality (reduce complexity, improve readability)
- Documentation (docstrings, examples)

Output format: JSON array with objects containing:
- id: unique identifier (hypothesis-YYYYMMDD-NNN)
- file: target file path
- change: description of proposed change
- test_cmd: command to validate (e.g., "pytest tests/test_X.py -v")
- expected_benefit: quantified improvement (e.g., "+20% coverage", "-30% latency")

Example:
[
  {{
    "id": "hypothesis-20251105-001",
    "file": "aican/agents/base.py",
    "change": "Add type hints to all BaseAgent methods",
    "test_cmd": "mypy aican/agents/base.py --strict",
    "expected_benefit": "100% type coverage"
  }}
]

Generate {self.batch_size} hypotheses now:"""
        
        response = model.generate_content(prompt)
        
        # Parse JSON from response
        text = response.text.strip()
        # Remove markdown code blocks if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        text = text.strip()
        
        return json.loads(text)
    
    def generate_batch_via_cli(self, batch_num: int) -> List[Dict[str, Any]]:
        """Generate hypotheses using Gemini CLI (fallback)."""
        prompt = f"Generate {self.batch_size} testable code improvements (batch {batch_num + 1}). Output JSON array with id, file, change, test_cmd, expected_benefit."

        result = subprocess.run([
            "gemini", "code",
            "--prompt", prompt,
            "--model", self.model
        ], capture_output=True, text=True, check=True)

        return json.loads(result.stdout)

    def generate_batch_fallback(self, batch_num: int) -> List[Dict[str, Any]]:
        """
        Generate random parameter variation hypotheses (fallback when Gemini unavailable).

        BUG_005 FIX: Use random.choice() instead of batch_num % len() for category selection.
        - Original: Deterministic (batch_num % categories always picks same category for same batch)
        - Fixed: Randomized (random.choice() ensures randomization principle)
        """
        # If Gemini API fails, generate basic parameter optimization hypotheses
        # These are well-founded code improvements that don't require AI

        improvement_categories = [
            {
                "file": "aican/agents/base.py",
                "changes": [
                    ("Add type hints to BaseAgent methods", "mypy aican/agents/base.py --strict", "100% type coverage"),
                    ("Increase code documentation", "coverage run -m pytest aican/tests/test_base.py --cov=aican.agents --cov-report=term-missing", "+5% doc coverage"),
                    ("Optimize initialization", "pytest aican/tests/test_base.py -v", "-10% initialization latency"),
                ]
            },
            {
                "file": "aican/services/quota_manager.py",
                "changes": [
                    ("Add Redis fallback to SQLite", "pytest aican/tests/test_quota.py -v", "100% uptime guarantee"),
                    ("Implement alerting for quota violations", "grep -r 'quota_violation' logs/", "Real-time quota monitoring"),
                    ("Add per-resource quotas", "pytest aican/tests/test_quota.py -v", "Granular quota control"),
                ]
            },
            {
                "file": "aican/agents/hypothesis_generator.py",
                "changes": [
                    ("Add Gemini API timeout handling", "timeout 30 python aican/agents/hypothesis_generator.py", "Reliable generation"),
                    ("Implement request retry logic", "pytest aican/tests/test_generator.py -v", "99% success rate"),
                    ("Cache hypothesis templates", "pytest aican/tests/test_generator.py -v", "10x generation speed"),
                ]
            },
            {
                "file": "automation/scientific_method/statistical_gate.py",
                "changes": [
                    ("Add Shapiro-Wilk normality test", "pytest automation/tests/test_gate.py::test_normality -v", "Robust statistical testing"),
                    ("Implement Bonferroni correction", "pytest automation/tests/test_gate.py::test_multiple_comparisons -v", "Multiple comparison correction"),
                    ("Add effect size confidence intervals", "pytest automation/tests/test_gate.py -v", "Improved effect estimation"),
                ]
            }
        ]

        # Generate hypotheses from categories
        hypotheses = []
        # FIXED: Use random.choice() instead of deterministic modulo
        category = random.choice(improvement_categories)

        for i in range(min(self.batch_size, len(category["changes"]))):
            change, test_cmd, benefit = category["changes"][i]
            hypothesis = {
                "id": f"fallback-hypothesis-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{batch_num:02d}{i:02d}",
                "file": category["file"],
                "change": change,
                "test_cmd": test_cmd,
                "expected_benefit": benefit,
                "source": "fallback_generator"
            }
            hypotheses.append(hypothesis)

        # Pad with additional hypotheses if needed (randomized selection)
        while len(hypotheses) < self.batch_size:
            # FIXED: Use random.choice() instead of modulo for category selection
            alt_category = random.choice(improvement_categories)
            # FIXED: Use random.choice() for change selection instead of modulo
            change, test_cmd, benefit = random.choice(alt_category["changes"])

            hypothesis = {
                "id": f"fallback-hypothesis-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{batch_num:02d}{len(hypotheses):02d}",
                "file": alt_category["file"],
                "change": change,
                "test_cmd": test_cmd,
                "expected_benefit": benefit,
                "source": "fallback_generator"
            }
            hypotheses.append(hypothesis)

        return hypotheses[:self.batch_size]
    
    def generate_daily_hypotheses(self) -> Dict[str, Any]:
        """
        Generate full day's worth of hypotheses.
        
        Returns:
            Summary dict with count, output path, timestamp
        """
        print(f"🧪 Generating {self.batch_size * self.num_batches} hypotheses...")
        print(f"   Model: {self.model}")
        print(f"   Output: {self.output_path}")
        print()
        
        all_hypotheses = []
        
        for i in range(self.num_batches):
            print(f"📊 Batch {i + 1}/{self.num_batches}...")
            
            try:
                if self.use_sdk:
                    batch = self.generate_batch_via_sdk(i)
                else:
                    batch = self.generate_batch_via_cli(i)

                # Add metadata
                for h in batch:
                    h['generated'] = datetime.now(timezone.utc).isoformat()
                    h['batch'] = i + 1
                    h['generator'] = 'gemini-hypothesis-generator'
                    h['sop'] = 'v24.1'

                all_hypotheses.extend(batch)
                print(f"   ✅ Generated {len(batch)} hypotheses via Gemini")

            except Exception as e:
                print(f"   ⚠️  Batch {i + 1} failed with Gemini: {e}")
                print(f"   📋 Falling back to hypothesis templates...")

                # Use fallback generator when Gemini fails
                try:
                    batch = self.generate_batch_fallback(i)

                    # Add metadata
                    for h in batch:
                        h['generated'] = datetime.now(timezone.utc).isoformat()
                        h['batch'] = i + 1
                        h['generator'] = 'fallback-hypothesis-generator'
                        h['sop'] = 'v24.1'
                        h['fallback'] = True

                    all_hypotheses.extend(batch)
                    print(f"   ✅ Generated {len(batch)} fallback hypotheses")

                except Exception as fallback_error:
                    print(f"   ❌ Fallback generator also failed: {fallback_error}")
                    continue
        
        # Write to queue
        with open(self.output_path, 'a') as f:
            for h in all_hypotheses:
                f.write(json.dumps(h) + '\n')
        
        summary = {
            "total_hypotheses": len(all_hypotheses),
            "output_path": str(self.output_path),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model": self.model,
            "sop": "v24.1"
        }
        
        print()
        print(f"✅ Generated {len(all_hypotheses)} hypotheses → {self.output_path}")
        print(f"   Ready for Jules experiment executor")
        
        return summary


def main():
    """Command-line interface for hypothesis generator."""
    generator = HypothesisGenerator()
    
    try:
        summary = generator.generate_daily_hypotheses()
        
        # Print summary
        print()
        print("📋 Summary:")
        print(json.dumps(summary, indent=2))
        
        return 0
        
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

