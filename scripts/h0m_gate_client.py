#!/usr/bin/env python3
"""
H0M Gate Client for Pre-Merge Validation (SOP v17.2)

Calls serverless H0M gate endpoint to validate experiment before merge.
Returns structured gate decision.

Usage:
  export H0M_GATE_URL="https://devage-api.vercel.app/api/h0m_gate"
  export H0M_EXPERIMENT_ID="mp-privacy-20251026-001"
  python3 scripts/h0m_gate_client.py
"""
import os
import sys
import json
import requests

def check_gate(h0m_url: str, experiment_id: str, variant: str = "control", confidence_level: float = 0.95) -> dict:
    """
    Check H0M gate for experiment approval.
    
    Args:
        h0m_url: H0M gate endpoint URL
        experiment_id: Experiment identifier
        variant: Experiment variant (control/treatment)
        confidence_level: Required confidence level (default 0.95)
    
    Returns:
        Gate decision dict with gate_open bool and reason
    """
    payload = {
        "experiment_id": experiment_id,
        "variant": variant,
        "confidence_level": confidence_level
    }
    
    try:
        r = requests.post(h0m_url, json=payload, timeout=15)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        return {
            "gate_open": False,
            "reason": f"H0M gate error: {str(e)}",
            "error": True
        }

def main():
    """Main entry point."""
    
    url = os.environ.get("H0M_GATE_URL", "https://devage-api.vercel.app/api/h0m_gate")
    exp = os.environ.get("H0M_EXPERIMENT_ID", "")
    variant = os.environ.get("H0M_VARIANT", "control")
    confidence = float(os.environ.get("H0M_CONFIDENCE_LEVEL", "0.95"))
    
    if not exp:
        result = {
            "gate_open": False,
            "reason": "Missing H0M_EXPERIMENT_ID - gate check skipped"
        }
        print(json.dumps(result))
        sys.exit(0)
    
    print(f"🔬 Checking H0M gate...", file=sys.stderr)
    print(f"   Experiment: {exp}", file=sys.stderr)
    print(f"   Variant: {variant}", file=sys.stderr)
    print(f"   Confidence: {confidence}", file=sys.stderr)
    print("", file=sys.stderr)
    
    result = check_gate(url, exp, variant, confidence)
    
    print(json.dumps(result, indent=2))
    
    if result.get("gate_open"):
        print(f"\n✅ Gate OPEN - Proceed with merge", file=sys.stderr)
        sys.exit(0)
    else:
        print(f"\n❌ Gate CLOSED - {result.get('reason')}", file=sys.stderr)
        print(f"   Action: Skip auto-merge, annotate PR", file=sys.stderr)
        sys.exit(0)  # Exit 0 to not fail workflow, just skip merge

if __name__ == "__main__":
    main()

