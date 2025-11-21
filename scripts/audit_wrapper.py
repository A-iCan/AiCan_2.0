#!/usr/bin/env python3
"""
Minimal MergeProof audit wrapper.

Runs Lighthouse CLI for a given URL and tag (baseline/after) and stores
a compact metrics JSON in DevAge/mergeproof_evals/<repo-name>/<phase>.json

Usage:
    python scripts/audit_wrapper.py \
        --url https://example.com \
        --repo-name customer_repo \
        --phase baseline \
        --out DevAge/mergeproof_evals/customer_repo/baseline.json
"""

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
EVAL_DIR = BASE_DIR / "DevAge" / "mergeproof_evals"
EVAL_DIR.mkdir(parents=True, exist_ok=True)


def run_lighthouse(url: str, repo_name: str, phase: str, output_path: Path) -> None:
    """
    Runs Lighthouse CLI and saves a compact JSON summary.

    Output format:
    {
        "url": "https://example.com",
        "phase": "baseline",
        "timestamp": "2025-11-21T02:35:00Z",
        "metrics": {
            "performance": 0.68,
            "accessibility": 0.82,
            "best_practices": 0.92,
            "seo": 0.88,
            "lcp_ms": 2600,
            "cls": 0.21
        }
    }
    """
    timestamp = int(time.time())
    raw_output_path = output_path.parent / f"lh_raw_{repo_name}_{phase}_{timestamp}.json"

    # Use npx as fallback if lighthouse not in PATH
    lighthouse_cmd = ["lighthouse"] if shutil.which("lighthouse") else ["npx", "--yes", "lighthouse"]
    cmd = lighthouse_cmd + [
        url,
        "--quiet",
        "--chrome-flags=--headless --disable-gpu --no-sandbox",
        "--output=json",
        f"--output-path={raw_output_path}",
    ]

    print(f"[audit_wrapper] Running Lighthouse for {url} ({phase})...")
    try:
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            timeout=120,  # 2 minute timeout
        )
    except subprocess.TimeoutExpired:
        print(f"[audit_wrapper] ❌ Lighthouse timed out after 120 seconds", file=sys.stderr)
        raise
    except subprocess.CalledProcessError as e:
        print(f"[audit_wrapper] ❌ Lighthouse failed: {e.stderr}", file=sys.stderr)
        raise
    except FileNotFoundError:
        print(f"[audit_wrapper] ❌ Lighthouse not found. Install with: npm install -g lighthouse", file=sys.stderr)
        raise

    # Load raw output and extract metrics
    if not raw_output_path.exists():
        raise FileNotFoundError(f"Lighthouse output file not created: {raw_output_path}")

    try:
        with open(raw_output_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"[audit_wrapper] ❌ Failed to parse Lighthouse JSON: {e}", file=sys.stderr)
        raise

    # Extract categories and audits
    categories = data.get("categories", {})
    audits = data.get("audits", {})

    # Extract key metrics
    metrics: Dict[str, float] = {}
    
    # Category scores (0-1 scale)
    for category_name in ["performance", "accessibility", "best-practices", "seo"]:
        category = categories.get(category_name, {})
        score = category.get("score")
        if score is not None:
            # Lighthouse uses 0-1 scale
            metrics[category_name.replace("-", "_")] = float(score)

    # Web vitals and other key metrics
    lcp = audits.get("largest-contentful-paint", {})
    if lcp.get("numericValue"):
        metrics["lcp_ms"] = float(lcp["numericValue"])

    cls = audits.get("cumulative-layout-shift", {})
    if cls.get("numericValue"):
        metrics["cls"] = float(cls["numericValue"])

    fid = audits.get("first-input-delay", {})
    if fid.get("numericValue"):
        metrics["fid_ms"] = float(fid["numericValue"])

    tbt = audits.get("total-blocking-time", {})
    if tbt.get("numericValue"):
        metrics["tbt_ms"] = float(tbt["numericValue"])

    # Build compact summary
    summary: Dict[str, Any] = {
        "url": url,
        "phase": phase,
        "timestamp": data.get("fetchTime", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
        "metrics": metrics,
    }

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write compact summary
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(summary, indent=2, fp=f)

    print(f"[audit_wrapper] ✅ Raw Lighthouse output -> {raw_output_path}")
    print(f"[audit_wrapper] ✅ Compact summary -> {output_path}")
    print(f"[audit_wrapper] Metrics: {json.dumps(metrics, indent=2)}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run Lighthouse audit and save compact metrics JSON"
    )
    parser.add_argument("--url", required=True, help="URL to audit")
    parser.add_argument("--repo-name", required=True, help="Repository/customer identifier")
    parser.add_argument("--phase", required=True, choices=["baseline", "after"], help="Audit phase")
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="Output path for compact JSON summary",
    )
    args = parser.parse_args()

    try:
        run_lighthouse(args.url, args.repo_name, args.phase, args.out)
    except Exception as e:
        print(f"❌ Audit failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
