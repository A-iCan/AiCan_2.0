#!/usr/bin/env python3
"""
MergeProof Audit Wrapper - P1 Delivery Assist Tool
Purpose: Run Lighthouse and a11y audits, generate prioritized fix list
Pattern: Google Cloud Vertex AI / AWS Sagemaker (Hyper-specific QA)
"""

import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import argparse

# Configuration
OUTPUT_DIR = Path("DevAge/mergeproof_evals")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def run_lighthouse(url: str, output_path: Path) -> Dict[str, Any]:
    """Run Lighthouse audit and return JSON results."""
    try:
        result = subprocess.run(
            ["lighthouse", url, "--output=json", "--output-path=/dev/stdout", "--quiet", "--chrome-flags=--headless"],
            capture_output=True,
            text=True,
            check=True,
            timeout=120
        )
        data = json.loads(result.stdout)
        
        # Save to file
        with output_path.open("w") as f:
            json.dump(data, f, indent=2)
        
        return data
    except subprocess.CalledProcessError as e:
        print(f"❌ Lighthouse failed: {e.stderr}", file=sys.stderr)
        return {}
    except FileNotFoundError:
        print("❌ ERROR: Lighthouse CLI not found. Install with: npm install -g lighthouse", file=sys.stderr)
        return {}
    except json.JSONDecodeError as e:
        print(f"❌ ERROR: Invalid JSON from Lighthouse: {e}", file=sys.stderr)
        return {}


def run_axe_core(url: str, output_path: Path) -> Dict[str, Any]:
    """Run Axe-core accessibility audit (via Playwright or Puppeteer)."""
    # Placeholder: Requires browser automation
    # For now, return empty dict if not available
    print("⚠️  Axe-core audit requires browser automation (Playwright/Puppeteer). Skipping for now.")
    return {}


def extract_metrics(lighthouse_data: Dict[str, Any]) -> Dict[str, Any]:
    """Extract key metrics from Lighthouse JSON."""
    if not lighthouse_data:
        return {}
    
    categories = lighthouse_data.get("categories", {})
    audits = lighthouse_data.get("audits", {})
    
    metrics = {
        "performance": categories.get("performance", {}).get("score", 0) * 100,
        "accessibility": categories.get("accessibility", {}).get("score", 0) * 100,
        "best_practices": categories.get("best-practices", {}).get("score", 0) * 100,
        "seo": categories.get("seo", {}).get("score", 0) * 100,
        "core_web_vitals": {
            "lcp": audits.get("largest-contentful-paint", {}).get("numericValue", 0),
            "cls": audits.get("cumulative-layout-shift", {}).get("numericValue", 0),
            "inp": audits.get("interaction-to-next-paint", {}).get("numericValue", 0),
        },
        "opportunities": [],
    }
    
    # Extract opportunities (fixable issues)
    for audit_id, audit_data in audits.items():
        if audit_data.get("score") is not None and audit_data.get("score") < 1.0:
            if audit_data.get("details", {}).get("type") == "opportunity":
                metrics["opportunities"].append({
                    "id": audit_id,
                    "title": audit_data.get("title", ""),
                    "description": audit_data.get("description", ""),
                    "score": audit_data.get("score", 0),
                    "wasted_ms": audit_data.get("numericValue", 0),
                })
    
    return metrics


def generate_prioritized_fix_list(metrics: Dict[str, Any], llm_prompt: Optional[str] = None) -> str:
    """
    Generate prioritized fix list using LLM (if available) or simple ranking.
    Pattern: Google Cloud Vertex AI (Hyper-specific QA)
    """
    if not metrics or not metrics.get("opportunities"):
        return "No fixable opportunities found."
    
    # Sort opportunities by impact (wasted_ms) and score
    opportunities = sorted(
        metrics["opportunities"],
        key=lambda x: (x.get("wasted_ms", 0), 1 - x.get("score", 0)),
        reverse=True
    )
    
    # Generate markdown report
    report = f"""# MergeProof Audit - Prioritized Fix List

## Baseline Metrics

- **Performance:** {metrics.get('performance', 0):.1f}/100
- **Accessibility:** {metrics.get('accessibility', 0):.1f}/100
- **Best Practices:** {metrics.get('best_practices', 0):.1f}/100
- **SEO:** {metrics.get('seo', 0):.1f}/100

## Core Web Vitals

- **LCP (Largest Contentful Paint):** {metrics.get('core_web_vitals', {}).get('lcp', 0):.2f}ms
- **CLS (Cumulative Layout Shift):** {metrics.get('core_web_vitals', {}).get('cls', 0):.4f}
- **INP (Interaction to Next Paint):** {metrics.get('core_web_vitals', {}).get('inp', 0):.2f}ms

## Top 10 Prioritized Fixes

"""
    
    for i, opp in enumerate(opportunities[:10], 1):
        report += f"""### {i}. {opp.get('title', 'Unknown')}

**Impact:** {opp.get('wasted_ms', 0):.0f}ms saved
**Current Score:** {opp.get('score', 0):.2f}/1.0

{opp.get('description', 'No description available')}

---
"""
    
    return report


def main():
    parser = argparse.ArgumentParser(description="MergeProof Audit Wrapper - P1 Delivery Assist Tool")
    parser.add_argument("url", help="Target URL to audit")
    parser.add_argument("--baseline", action="store_true", help="Save as baseline (before fixes)")
    parser.add_argument("--after", action="store_true", help="Save as after (after fixes)")
    parser.add_argument("--repo-name", help="Repository name (for file naming)")
    
    args = parser.parse_args()
    
    url = args.url
    repo_name = args.repo_name or url.replace("https://", "").replace("http://", "").replace("/", "_")[:50]
    timestamp = datetime.now().strftime("%Y%11%d_%H%M%S")
    
    # Determine file suffix
    if args.baseline:
        suffix = "baseline"
    elif args.after:
        suffix = "after"
    else:
        suffix = timestamp
    
    # Run Lighthouse
    lighthouse_file = OUTPUT_DIR / f"{repo_name}_lighthouse_{suffix}.json"
    print(f"🔍 Running Lighthouse audit on {url}...")
    lighthouse_data = run_lighthouse(url, lighthouse_file)
    
    if not lighthouse_data:
        print("❌ Failed to run Lighthouse audit. Exiting.")
        sys.exit(1)
    
    # Extract metrics
    metrics = extract_metrics(lighthouse_data)
    
    # Save metrics summary
    metrics_file = OUTPUT_DIR / f"{repo_name}_metrics_{suffix}.json"
    with metrics_file.open("w") as f:
        json.dump(metrics, f, indent=2)
    
    # Generate prioritized fix list
    fix_list = generate_prioritized_fix_list(metrics)
    fix_list_file = OUTPUT_DIR / f"{repo_name}_fix_list_{suffix}.md"
    with fix_list_file.open("w") as f:
        f.write(fix_list)
    
    print(f"✅ Audit complete!")
    print(f"   Lighthouse JSON: {lighthouse_file}")
    print(f"   Metrics JSON: {metrics_file}")
    print(f"   Fix List: {fix_list_file}")
    print(f"\n📊 Baseline Metrics:")
    print(f"   Performance: {metrics.get('performance', 0):.1f}/100")
    print(f"   Accessibility: {metrics.get('accessibility', 0):.1f}/100")
    print(f"   Best Practices: {metrics.get('best_practices', 0):.1f}/100")
    print(f"   SEO: {metrics.get('seo', 0):.1f}/100")
    print(f"\n🎯 Found {len(metrics.get('opportunities', []))} fixable opportunities")


if __name__ == "__main__":
    main()

