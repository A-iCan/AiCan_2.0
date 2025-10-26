# aican/agents/pr_metadata.py
"""
Helper utilities for generating and attaching AGENT_META to PR bodies or posting as comments.

AGENT_META supports optional H0M (Hypothesis-Outcome-Measurement) and golden signals
via the `extra` parameter for AiDSM protocol integration (SOP v17.2).

Optional H0M structure (pass via `extra` parameter):
    {
        "h0m": {
            "hypothesis": str,           # What change was tested
            "baseline": float,           # H0M baseline metric value
            "observed": float,           # Observed metric value
            "p_value": float,            # Statistical significance (p < 0.05)
            "effect_size": float,        # Relative improvement (≥0.20 for KEEP)
            "sample_size": int,          # n ≥ 30 for alpha tests
            "passed": bool               # Overall gate pass/fail
        }
    }

Optional golden signals structure (pass via `extra` parameter):
    {
        "golden_signals": {
            "latency_p95_ms": float,     # P95 latency in milliseconds
            "error_rate_pct": float,     # Error rate percentage
            "throughput_per_hour": float, # Operations per hour
            "saturation_cpu_pct": float  # CPU saturation percentage
        }
    }

All fields in `h0m` and `golden_signals` are optional. Backward compatibility maintained—
existing AGENT_META without these fields remains valid.
"""
from datetime import datetime, timezone
import json
from typing import List, Dict, Any, Optional

def generate_agent_meta(confidence: float,
                        lines_changed: int,
                        agent_id: str,
                        model_version: Optional[str] = None,
                        changed_paths: Optional[List[str]] = None,
                        extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Generate AGENT_META dictionary for PR metadata.
    
    Args:
        confidence: Agent confidence score (0.0-1.0)
        lines_changed: Number of lines changed in PR
        agent_id: Identifier for the agent (e.g., "GH", "CU", "CC")
        model_version: Optional model version string
        changed_paths: Optional list of changed file paths
        extra: Optional dict for additional fields (e.g., h0m, golden_signals)
    
    Returns:
        Dictionary with AGENT_META fields
    """
    meta = {
        "confidence": round(float(confidence), 3),
        "lines_changed": int(lines_changed),
        "agent_id": agent_id,
        "model_version": model_version or "",
        "changed_paths": changed_paths or [],
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    }
    if extra:
        for k, v in extra.items():
            if k not in meta:
                meta[k] = v
    return meta

def attach_meta_to_body(pr_body: str, meta: Dict[str, Any]) -> str:
    meta_json = json.dumps(meta, ensure_ascii=False)
    marker = f"\n\n<!--AGENT_META-->{meta_json}<!--/AGENT_META-->"
    if "<!--AGENT_META-->" in pr_body and "<!--/AGENT_META-->" in pr_body:
        start = pr_body.index("<!--AGENT_META-->")
        end = pr_body.index("<!--/AGENT_META-->") + len("<!--/AGENT_META-->")
        return pr_body[:start] + marker + pr_body[end:]
    return pr_body + marker

def post_agent_meta_comment_http(owner: str, repo: str, pr_number: int, meta: Dict[str, Any], installation_token: str) -> Dict[str, Any]:
    import requests
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{pr_number}/comments"
    meta_json = json.dumps(meta, ensure_ascii=False)
    body = f"<!--AGENT_META-->{meta_json}<!--/AGENT_META-->"
    headers = {
        "Authorization": f"token {installation_token}",
        "Accept": "application/vnd.github+json"
    }
    resp = requests.post(url, headers=headers, json={"body": body}, timeout=30)
    resp.raise_for_status()
    return resp.json()

