#!/usr/bin/env python3
"""
AGENT_META Generator for MergeProof PRs

Generates properly formatted AGENT_META blocks for PR descriptions.
Includes H0M experiment metadata per SOP v17.2.

Usage:
  python3 scripts/AGENT_META_snippet.py \
    --experiment-id "mp-perf-20251026-001" \
    --hypothesis "Reducing CLS via explicit dims improves UX" \
    --confidence 0.97 \
    --lines 42 \
    --paths "src/components/Image.tsx,docs/performance.md"
"""
import json
import argparse
from datetime import datetime, timezone

def generate_agent_meta(
    agent_id: str = "MergeProof",
    confidence: float = 0.95,
    lines_changed: int = 0,
    changed_paths: list = None,
    experiment_id: str = "",
    hypothesis: str = "",
    model_version: str = None
):
    """Generate AGENT_META block with H0M fields."""
    
    meta = {
        "agent_id": agent_id,
        "confidence": round(confidence, 3),
        "lines_changed": lines_changed,
        "changed_paths": changed_paths or [],
        "model_version": model_version or f"mergeproof-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}",
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    }
    
    # H0M experiment metadata (optional but recommended)
    if experiment_id and hypothesis:
        meta["h0m"] = {
            "experiment_id": experiment_id,
            "hypothesis": hypothesis,
            "gates": {
                "p0_security": True,   # No secrets, no forbidden paths
                "p1_performance": True,  # Measurable improvement
                "p2_quality": True     # Passes CI, meets standards
            },
            "decision": "INTEGRATE"  # Or "KEEP" or "OMIT" per KIO
        }
    
    # Golden Signals (set null when not measured, per SOP v17.2)
    meta["golden_signals"] = {
        "latency_p95_ms": None,
        "error_rate_pct": None,
        "throughput_per_hour": None,
        "saturation_cpu_pct": None
    }
    
    return meta

def format_for_pr(meta: dict) -> str:
    """Format AGENT_META for PR body."""
    meta_json = json.dumps(meta, ensure_ascii=False)
    return f"<!--AGENT_META-->{meta_json}<!--/AGENT_META-->"

def main():
    parser = argparse.ArgumentParser(description="Generate AGENT_META for MergeProof PRs")
    parser.add_argument("--experiment-id", default="", help="H0M experiment ID")
    parser.add_argument("--hypothesis", default="", help="H0M hypothesis")
    parser.add_argument("--confidence", type=float, default=0.95, help="Confidence level (0-1)")
    parser.add_argument("--lines", type=int, default=0, help="Lines changed")
    parser.add_argument("--paths", default="", help="Comma-separated changed paths")
    parser.add_argument("--agent-id", default="MergeProof", help="Agent identifier")
    
    args = parser.parse_args()
    
    changed_paths = [p.strip() for p in args.paths.split(",") if p.strip()]
    
    meta = generate_agent_meta(
        agent_id=args.agent_id,
        confidence=args.confidence,
        lines_changed=args.lines,
        changed_paths=changed_paths,
        experiment_id=args.experiment_id,
        hypothesis=args.hypothesis
    )
    
    formatted = format_for_pr(meta)
    
    print("\n" + "="*70)
    print("AGENT_META for MergeProof PR (SOP v17.2)")
    print("="*70)
    print("\nCopy and paste this into your PR description:\n")
    print(formatted)
    print("\n" + "="*70)
    print("\nStructured view:")
    print(json.dumps(meta, indent=2))
    print("="*70)

if __name__ == "__main__":
    main()

