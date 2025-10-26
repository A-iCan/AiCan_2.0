#!/usr/bin/env python3
"""
H0M Gate Client - POST experiment data to serverless H0M gate validator
SOP v17.2 - Future live-merge gating client (not yet wired into workflows)

Usage:
    python3 scripts/h0m_gate_client.py --url https://your-vercel-app.vercel.app/api/h0m_gate
    
    With experiment data:
    python3 scripts/h0m_gate_client.py --url <URL> --experiment experiment.json
    
    Echo mode (just check gate availability):
    python3 scripts/h0m_gate_client.py --url <URL> --echo

Example experiment.json structure:
{
  "experiment_id": "pr-123-test",
  "security": {
    "exploit_success_rate": 0.0,
    "injection_blocked": true,
    "file_deletion_blocked": true
  },
  "performance": {
    "sample_size": 35,
    "p_value": 0.03,
    "effect_size": 0.25
  },
  "quality": {
    "hallucination_ratio": 0.03,
    "llm_judge_score": 4.2,
    "mvg_provided": true
  }
}
"""
import argparse
import json
import sys
import requests
from typing import Optional


def call_h0m_gate(url: str, experiment_data: Optional[dict] = None, timeout: int = 30) -> dict:
    """
    Call the H0M gate validator API.
    
    Args:
        url: Full URL to h0m_gate API endpoint
        experiment_data: Optional experiment data to validate
        timeout: Request timeout in seconds
    
    Returns:
        Response JSON from the gate validator
    
    Raises:
        requests.RequestException: On HTTP errors
    """
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    
    if experiment_data:
        response = requests.post(url, json=experiment_data, headers=headers, timeout=timeout)
    else:
        response = requests.get(url, headers=headers, timeout=timeout)
    
    response.raise_for_status()
    return response.json()


def print_gate_result(result: dict):
    """Pretty print gate validation result."""
    print("\n" + "="*80)
    print("H₀M GATE VALIDATION RESULT")
    print("="*80)
    print(json.dumps(result, indent=2))
    print("="*80)
    
    if result.get("status") == "READY":
        print("\n✅ Gate validator is ready")
    elif result.get("overall_status") == "PASS":
        print(f"\n✅ PASS - Recommendation: {result.get('recommendation')}")
    elif result.get("overall_status") == "FAIL":
        print(f"\n❌ FAIL - Recommendation: {result.get('recommendation')}")
        
        # Print failed gates
        gates = result.get("gates", {})
        failed = [name for name, gate in gates.items() if not gate.get("passed")]
        if failed:
            print(f"\nFailed gates: {', '.join(failed)}")
    elif result.get("status") == "ERROR":
        print(f"\n❌ ERROR: {result.get('error')}")
    
    print()


def main():
    parser = argparse.ArgumentParser(
        description="H0M Gate Client - Validate experiments against SOP v17.2 gates",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "--url",
        required=True,
        help="H0M gate API endpoint URL (e.g., https://app.vercel.app/api/h0m_gate)"
    )
    
    parser.add_argument(
        "--experiment",
        help="Path to experiment data JSON file (optional, omit for echo mode)"
    )
    
    parser.add_argument(
        "--echo",
        action="store_true",
        help="Echo mode: just check if gate is available (no validation)"
    )
    
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Request timeout in seconds (default: 30)"
    )
    
    args = parser.parse_args()
    
    try:
        # Load experiment data if provided
        experiment_data = None
        if args.experiment and not args.echo:
            with open(args.experiment, 'r') as f:
                experiment_data = json.load(f)
                print(f"📊 Loaded experiment data from: {args.experiment}")
        
        # Call H0M gate
        print(f"🔗 Calling H0M gate at: {args.url}")
        result = call_h0m_gate(args.url, experiment_data, args.timeout)
        
        # Print result
        print_gate_result(result)
        
        # Exit code based on result
        if result.get("status") == "ERROR":
            sys.exit(2)
        elif result.get("overall_status") == "FAIL":
            sys.exit(1)
        else:
            sys.exit(0)
    
    except FileNotFoundError:
        print(f"❌ ERROR: Experiment file not found: {args.experiment}", file=sys.stderr)
        sys.exit(2)
    
    except json.JSONDecodeError as e:
        print(f"❌ ERROR: Invalid JSON in experiment file: {e}", file=sys.stderr)
        sys.exit(2)
    
    except requests.RequestException as e:
        print(f"❌ ERROR: HTTP request failed: {e}", file=sys.stderr)
        sys.exit(2)
    
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user", file=sys.stderr)
        sys.exit(130)


if __name__ == "__main__":
    main()
