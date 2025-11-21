#!/usr/bin/env python3
"""
MergeProof Science Gate (Statistical Validation)

Science Gate validates:
  - P-value < 0.05 (statistical significance)
  - Sample size >= 30 (minimum data)
  - Improvement >= 5% (measurable outcome)
  - No regression (zero-tolerance guardrail)
"""

import sys
import json
from pathlib import Path
from typing import Tuple, Dict

def validate_science_gate(
    p_value: float = None,
    sample_size: int = None,
    improvement_percent: float = None,
    regression_rate: float = None
) -> Tuple[bool, Dict]:
    """
    Validate Science Gate conditions

    Args:
        p_value: P-value from statistical test (should be < 0.05)
        sample_size: Number of samples (should be >= 30)
        improvement_percent: Improvement percentage (should be >= 5%)
        regression_rate: Regression rate (should be < 1%)

    Returns:
        (pass: bool, details: dict)
    """
    details = {
        "checks": {},
        "all_pass": True
    }

    # Check 1: P-value significance
    if p_value is not None:
        p_value_pass = p_value < 0.05
        details["checks"]["p_value"] = {
            "required": "< 0.05",
            "actual": p_value,
            "pass": p_value_pass
        }
        details["all_pass"] = details["all_pass"] and p_value_pass
    else:
        details["checks"]["p_value"] = {"actual": None, "pass": False, "error": "p_value not provided"}
        details["all_pass"] = False

    # Check 2: Sample size sufficiency
    if sample_size is not None:
        sample_pass = sample_size >= 30
        details["checks"]["sample_size"] = {
            "required": ">= 30",
            "actual": sample_size,
            "pass": sample_pass
        }
        details["all_pass"] = details["all_pass"] and sample_pass
    else:
        details["checks"]["sample_size"] = {"actual": None, "pass": False, "error": "sample_size not provided"}
        details["all_pass"] = False

    # Check 3: Improvement threshold
    if improvement_percent is not None:
        improvement_pass = improvement_percent >= 5.0
        details["checks"]["improvement_percent"] = {
            "required": ">= 5%",
            "actual": f"{improvement_percent:.2f}%",
            "pass": improvement_pass
        }
        details["all_pass"] = details["all_pass"] and improvement_pass
    else:
        details["checks"]["improvement_percent"] = {"actual": None, "pass": False, "error": "improvement_percent not provided"}
        details["all_pass"] = False

    # Check 4: Regression guardrail
    if regression_rate is not None:
        regression_pass = regression_rate < 0.01
        details["checks"]["regression_rate"] = {
            "required": "< 1%",
            "actual": f"{regression_rate * 100:.2f}%",
            "pass": regression_pass
        }
        details["all_pass"] = details["all_pass"] and regression_pass
    else:
        details["checks"]["regression_rate"] = {"actual": None, "pass": False, "error": "regression_rate not provided"}
        details["all_pass"] = False

    return details["all_pass"], details

def load_metrics(metrics_file: str = None) -> Dict:
    """Load metrics from file or return None"""
    if metrics_file and Path(metrics_file).exists():
        with open(metrics_file) as f:
            return json.load(f)
    return None

def main():
    """CLI interface for Science Gate validation"""
    if len(sys.argv) < 2:
        print("Usage: python3 mergeproof_science_gate.py <metrics_file_or_json>")
        print()
        print("Metrics JSON format:")
        print(json.dumps({
            "p_value": 0.03,
            "sample_size": 50,
            "improvement_percent": 16.98,
            "regression_rate": 0.0
        }, indent=2))
        return 1

    try:
        # Try to parse as JSON first
        metrics = None
        try:
            metrics = json.loads(sys.argv[1])
        except json.JSONDecodeError:
            # Try to load from file
            metrics = load_metrics(sys.argv[1])
            if not metrics:
                print(f"Error: Could not load metrics from {sys.argv[1]}")
                return 1

        # Validate
        passed, details = validate_science_gate(
            p_value=metrics.get("p_value"),
            sample_size=metrics.get("sample_size"),
            improvement_percent=metrics.get("improvement_percent"),
            regression_rate=metrics.get("regression_rate")
        )

        # Report
        print("=" * 70)
        print("SCIENCE GATE (STATISTICAL VALIDATION)")
        print("=" * 70)
        print()

        for check_name, check_result in details["checks"].items():
            status = "✅" if check_result.get("pass", False) else "❌"
            required = check_result.get("required", "N/A")
            actual = check_result.get("actual", "N/A")
            print(f"{status} {check_name}:")
            print(f"     Required: {required}")
            print(f"     Actual: {actual}")
            if "error" in check_result:
                print(f"     Error: {check_result['error']}")
            print()

        print("=" * 70)
        if passed:
            print("✅ PASS - All science gate conditions met")
            status = 0
        else:
            print("❌ FAIL - One or more science gate conditions failed")
            status = 1

        return status

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
