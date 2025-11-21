#!/usr/bin/env python3
"""
Minimal Lighthouse audit wrapper for MergeProof validation.

Purpose: Instrumentation, not research. Run before/after audits to generate
credible case study data.

Usage:
    python -m scripts.audit_wrapper \
        --url https://customer.com \
        --repo-name customer_repo \
        --phase baseline \
        --out DevAge/mergeproof_evals/customer_repo/baseline.json

Requirements:
    - lighthouse CLI installed: npm install -g lighthouse
    - Or use lighthouse via npx (fallback)
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, Optional


def run_lighthouse(url: str, output_path: Optional[Path] = None) -> Dict[str, Any]:
    """
    Run Lighthouse audit and extract key metrics.
    
    Returns compact JSON with:
    - Overall scores (Performance, Accessibility, Best Practices, SEO)
    - Key web vitals (LCP, FID, CLS, TTFB)
    - Top opportunities (limited set)
    """
    # Try lighthouse CLI first, fallback to npx
    lighthouse_cmd = None
    for cmd in ["lighthouse", "npx lighthouse"]:
        try:
            result = subprocess.run(
                [cmd.split()[0], "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                lighthouse_cmd = cmd.split()
                break
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    
    if not lighthouse_cmd:
        raise RuntimeError(
            "Lighthouse not found. Install with: npm install -g lighthouse\n"
            "Or use npx: npx lighthouse --version"
        )
    
    # Build lighthouse command
    cmd = lighthouse_cmd + [
        url,
        "--output=json",
        "--output-path=/dev/stdout",
        "--quiet",
        "--chrome-flags=--headless --no-sandbox",
    ]
    
    if output_path:
        cmd.extend(["--output-path", str(output_path)])
    
    # Run lighthouse
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,  # 2 minute timeout
        )
        
        if result.returncode != 0:
            raise RuntimeError(f"Lighthouse failed: {result.stderr}")
        
        # Parse JSON output
        if output_path and output_path.exists():
            with open(output_path, "r", encoding="utf-8") as f:
                full_report = json.load(f)
        else:
            full_report = json.loads(result.stdout)
        
        # Extract compact metrics
        metrics = extract_compact_metrics(full_report)
        
        return metrics
        
    except subprocess.TimeoutExpired:
        raise RuntimeError("Lighthouse audit timed out after 120 seconds")
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to parse Lighthouse JSON: {e}")


def extract_compact_metrics(full_report: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract compact metrics from full Lighthouse report.
    
    Returns:
    {
        "scores": {
            "performance": 0.95,
            "accessibility": 0.98,
            "best_practices": 0.92,
            "seo": 0.88
        },
        "web_vitals": {
            "lcp": 1.2,
            "fid": 0.05,
            "cls": 0.01,
            "ttfb": 0.3
        },
        "opportunities": [
            {"id": "render-blocking-resources", "score": 0.8, "wasted_ms": 500}
        ]
    }
    """
    # Extract scores
    categories = full_report.get("categories", {})
    scores = {
        "performance": categories.get("performance", {}).get("score", 0.0),
        "accessibility": categories.get("accessibility", {}).get("score", 0.0),
        "best_practices": categories.get("best-practices", {}).get("score", 0.0),
        "seo": categories.get("seo", {}).get("score", 0.0),
    }
    
    # Extract web vitals from audits
    audits = full_report.get("audits", {})
    web_vitals = {
        "lcp": audits.get("largest-contentful-paint", {}).get("numericValue", 0.0) / 1000.0,  # Convert ms to seconds
        "fid": audits.get("max-potential-fid", {}).get("numericValue", 0.0) / 1000.0,
        "cls": audits.get("cumulative-layout-shift", {}).get("numericValue", 0.0),
        "ttfb": audits.get("server-response-time", {}).get("numericValue", 0.0) / 1000.0,
    }
    
    # Extract top opportunities (limit to 5)
    opportunities = []
    opportunity_audits = [
        "render-blocking-resources",
        "unused-css-rules",
        "unused-javascript",
        "modern-image-formats",
        "offscreen-images",
    ]
    
    for audit_id in opportunity_audits:
        audit = audits.get(audit_id)
        if audit and audit.get("score", 1.0) < 1.0:
            opportunities.append({
                "id": audit_id,
                "title": audit.get("title", audit_id),
                "score": audit.get("score", 1.0),
                "wasted_ms": audit.get("numericValue", 0.0),
            })
    
    # Sort by score (worst first) and limit
    opportunities.sort(key=lambda x: x["score"])
    opportunities = opportunities[:5]
    
    return {
        "scores": scores,
        "web_vitals": web_vitals,
        "opportunities": opportunities,
        "timestamp": full_report.get("fetchTime", ""),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Lighthouse audit for MergeProof validation"
    )
    parser.add_argument("--url", required=True, help="URL to audit")
    parser.add_argument("--repo-name", required=True, help="Repository/customer name")
    parser.add_argument("--phase", required=True, choices=["baseline", "after"], help="Audit phase")
    parser.add_argument("--out", required=True, type=Path, help="Output JSON path")
    
    args = parser.parse_args()
    
    # Create output directory
    args.out.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        print(f"Running Lighthouse audit: {args.url} ({args.phase})...")
        metrics = run_lighthouse(args.url, args.out)
        
        # Add metadata
        metrics["metadata"] = {
            "url": args.url,
            "repo_name": args.repo_name,
            "phase": args.phase,
        }
        
        # Write compact metrics
        compact_path = args.out.parent / f"{args.phase}_compact.json"
        with open(compact_path, "w", encoding="utf-8") as f:
            json.dump(metrics, f, indent=2)
        
        print(f"✅ Audit complete:")
        print(f"   Full report: {args.out}")
        print(f"   Compact metrics: {compact_path}")
        print(f"   Performance score: {metrics['scores']['performance']:.2f}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Audit failed: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
