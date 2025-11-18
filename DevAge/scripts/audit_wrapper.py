#!/usr/bin/env python3
"""
P1 Delivery Assist Tool - Audit Wrapper (Scientific Method v2)

Runs Lighthouse + a11y audits with multi-run medians to reduce noise.
Implements Google's recommendation: ≥5 runs per condition, use medians.

Required for Phase 3 deliverable of the $1,500 MergeProof service.
"""
import subprocess
import json
import sys
import statistics
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


def run_lighthouse_audit(url: str, output_path: Path, mode: str = "baseline") -> Optional[Path]:
    """
    Run single Lighthouse audit and save JSON output.
    
    Args:
        url: URL to audit
        output_path: Path to save JSON output
        mode: Audit mode ("baseline", "desktop", "mobile")
        
    Returns:
        Path to output file if successful, None otherwise
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Lighthouse command (use npx if lighthouse not in PATH)
    lighthouse_cmd = "lighthouse"
    try:
        subprocess.run(["which", "lighthouse"], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Fallback to npx if lighthouse not in PATH
        lighthouse_cmd = "npx"
        # npx will be prepended, lighthouse will be first arg
    
    command = [lighthouse_cmd]
    if lighthouse_cmd == "npx":
        command.extend(["--yes", "lighthouse"])
    command.extend([
        url,
        "--output=json",
        f"--output-path={output_path}",
        "--quiet",
        "--no-enable-error-reporting",
    ])
    
    # Add mode-specific flags
    if mode == "desktop":
        command.extend(["--preset=desktop"])
    elif mode == "mobile":
        command.extend(["--preset=mobile"])
    
    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=120,  # 2 minute timeout
        )
        
        if output_path.exists():
            return output_path
        else:
            print(f"⚠️  Lighthouse completed but output file not found: {output_path}")
            return None
            
    except subprocess.TimeoutExpired:
        print(f"❌ Lighthouse timeout for {url} (>120s)")
        return None
    except subprocess.CalledProcessError as e:
        print(f"❌ Lighthouse failed for {url}")
        print(f"   Error: {e.stderr}")
        return None
    except FileNotFoundError:
        print("❌ Lighthouse not found. Install with: npm install -g lighthouse")
        return None


def run_lighthouse_multi_run(
    url: str,
    repo_name: str,
    phase: str,
    run_id: int,
    output_dir: Path,
    mode: str = "baseline",
    num_runs: int = 5
) -> Optional[Path]:
    """
    Run single Lighthouse audit and save raw JSON with deterministic naming.
    
    CRITICAL: Saves FULL raw Lighthouse JSON for auditability.
    File naming: {phase}_{repo_name}_{date}_R{run_id}_of_{num_runs}.json
    
    For multi-run aggregation, use aggregate_lighthouse_runs().
    
    Args:
        url: URL to audit
        repo_name: Repository name
        phase: "baseline" or "after"
        run_id: Run number (1, 2, 3, ...)
        output_dir: Output directory (should be raw/ subdirectory)
        mode: Audit mode
        num_runs: Number of runs (default 5, as per Google recommendation)
        
    Returns:
        Path to saved raw JSON file if successful, None otherwise
    """
    # Deterministic file naming for full auditability
    # Format: baseline_mergeproof_landing_20251118_R1_of_5.json
    date_str = datetime.utcnow().strftime("%Y%m%d")
    filename = f"{phase}_{repo_name}_{date_str}_R{run_id}_of_{num_runs}.json"
    output_path = output_dir / filename
    
    # Ensure raw directory exists
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"   Run {run_id}/{num_runs}...", end=" ", flush=True)
    result = run_lighthouse_audit(url, output_path, mode=mode)
    
    if result and result.exists():
        # Verify file was saved (full raw Lighthouse JSON)
        file_size = result.stat().st_size
        print(f"✅ ({file_size//1024}KB)")
        print(f"      💾 Saved raw audit data: {result.name}")
        return result
    else:
        print("❌")
        return None


def aggregate_lighthouse_runs(run_paths: List[Path]) -> Dict:
    """
    Aggregate multiple Lighthouse runs into median statistics.
    
    Implements Google's recommendation: use medians to reduce variability.
    
    Args:
        run_paths: List of paths to Lighthouse JSON files
        
    Returns:
        Dict with median scores and percentiles
    """
    if not run_paths:
        return {}
    
    # Collect all scores
    performance_scores = []
    accessibility_scores = []
    best_practices_scores = []
    seo_scores = []
    lcp_values = []
    cls_values = []
    inp_values = []
    
    for path in run_paths:
        try:
            with open(path, "r") as f:
                data = json.load(f)
            
            categories = data.get("categories", {})
            
            # Category scores (0-1, convert to 0-100)
            perf_score = categories.get("performance", {}).get("score", 0) * 100
            a11y_score = categories.get("accessibility", {}).get("score", 0) * 100
            bp_score = categories.get("best-practices", {}).get("score", 0) * 100
            seo_score = categories.get("seo", {}).get("score", 0) * 100
            
            performance_scores.append(perf_score)
            accessibility_scores.append(a11y_score)
            best_practices_scores.append(bp_score)
            seo_scores.append(seo_score)
            
            # Core Web Vitals
            audits = data.get("audits", {})
            
            lcp_audit = audits.get("largest-contentful-paint", {})
            if lcp_audit and "numericValue" in lcp_audit:
                lcp_values.append(lcp_audit["numericValue"])
            
            cls_audit = audits.get("cumulative-layout-shift", {})
            if cls_audit and "numericValue" in cls_audit:
                cls_values.append(cls_audit["numericValue"])
            
            # INP (Interaction to Next Paint) - may not be available in older Lighthouse versions
            inp_audit = audits.get("interactive", {})
            if inp_audit and "numericValue" in inp_audit:
                inp_values.append(inp_audit["numericValue"])
            # Note: FID (First Input Delay) is deprecated, INP is preferred
            # Fallback to FID if INP not available (for older Lighthouse)
            elif not inp_values:
                fid_audit = audits.get("max-potential-fid", {})
                if fid_audit and "numericValue" in fid_audit:
                    inp_values.append(fid_audit["numericValue"])
            
        except Exception as e:
            print(f"⚠️  Failed to parse {path}: {e}")
            continue
    
    # Calculate medians and percentiles
    def median_and_range(values):
        """
        Calculate median and approximate percentiles.
        
        For small n (n<10), p10/p90 are approximate (essentially min/max).
        For n=1, returns (value, None, None) since percentiles are undefined.
        """
        if not values:
            return None, None, None
        if len(values) == 1:
            # Single value: median is value, percentiles undefined
            return values[0], None, None
        
        sorted_vals = sorted(values)
        median = statistics.median(sorted_vals)
        
        # For small n, p10/p90 are approximate
        # With n=5: p10 ≈ min, p90 ≈ max
        p10_idx = max(0, int(len(sorted_vals) * 0.1))
        p90_idx = min(len(sorted_vals) - 1, int(len(sorted_vals) * 0.9))
        p10 = sorted_vals[p10_idx]
        p90 = sorted_vals[p90_idx]
        
        return median, p10, p90
    
    perf_median, perf_p10, perf_p90 = median_and_range(performance_scores)
    a11y_median, a11y_p10, a11y_p90 = median_and_range(accessibility_scores)
    bp_median, bp_p10, bp_p90 = median_and_range(best_practices_scores)
    seo_median, seo_p10, seo_p90 = median_and_range(seo_scores)
    lcp_median, lcp_p10, lcp_p90 = median_and_range(lcp_values)
    cls_median, cls_p10, cls_p90 = median_and_range(cls_values)
    inp_median, inp_p10, inp_p90 = median_and_range(inp_values)
    
    return {
        "performance": {
            "median": perf_median,
            "p10": perf_p10,
            "p90": perf_p90,
            "min": min(performance_scores) if performance_scores else None,
            "max": max(performance_scores) if performance_scores else None,
            "n_runs": len(performance_scores),
        },
        "accessibility": {
            "median": a11y_median,
            "p10": a11y_p10,
            "p90": a11y_p90,
            "n_runs": len(accessibility_scores),
        },
        "best_practices": {
            "median": bp_median,
            "p10": bp_p10,
            "p90": bp_p90,
            "n_runs": len(best_practices_scores),
        },
        "seo": {
            "median": seo_median,
            "p10": seo_p10,
            "p90": seo_p90,
            "n_runs": len(seo_scores),
        },
        "core_web_vitals": {
            "lcp_ms": {
                "median": lcp_median,
                "p10": lcp_p10,
                "p90": lcp_p90,
            },
            "cls": {
                "median": cls_median,
                "p10": cls_p10,
                "p90": cls_p90,
            },
            "inp_ms": {
                "median": inp_median,
                "p10": inp_p10,
                "p90": inp_p90,
            },
        },
        "timestamp": datetime.utcnow().isoformat(),
        "n_runs_aggregated": len(run_paths),
    }


def run_audit_multi_run(
    url: str,
    repo_name: str,
    phase: str,
    output_dir: Path = Path("DevAge/mergeproof_evals"),
    mode: str = "baseline",
    num_runs: int = 5,
    aggregate: bool = True
) -> Dict:
    """
    Run multiple Lighthouse audits (multi-run median protocol).
    
    Implements Google's recommendation: ≥5 runs per condition, use medians.
    
    Args:
        url: URL to audit
        repo_name: Repository name
        phase: "baseline" or "after"
        output_dir: Output directory
        mode: Audit mode
        num_runs: Number of runs (default 5)
        aggregate: Whether to aggregate runs into median statistics
        
    Returns:
        Dict with audit results and aggregated metrics
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = output_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"🔬 Running {num_runs} Lighthouse audits ({phase})...")
    print(f"   URL: {url}")
    print(f"   Mode: {mode}")
    print(f"   Raw data will be saved to: {raw_dir}")
    print()
    
    run_paths = []
    
    # Run multiple audits - each saves FULL raw Lighthouse JSON
    for run_id in range(1, num_runs + 1):
        result = run_lighthouse_multi_run(
            url=url,
            repo_name=repo_name,
            phase=phase,
            run_id=run_id,
            output_dir=raw_dir,
            mode=mode,
            num_runs=num_runs,
        )
        if result:
            run_paths.append(result)
    
    if not run_paths:
        print(f"❌ No successful Lighthouse runs for {phase}")
        return {"success": False, "runs": []}
    
    print(f"\n✅ Completed {len(run_paths)}/{num_runs} runs")
    print(f"📁 All raw Lighthouse JSON files saved to: {raw_dir}")
    print(f"   Files: {len(run_paths)} raw JSON files (full audit trail)")
    
    # Aggregate if requested
    aggregated = None
    if aggregate and len(run_paths) > 0:
        print(f"📊 Aggregating {len(run_paths)} runs into median statistics...")
        aggregated = aggregate_lighthouse_runs(run_paths)
        
        # Save aggregated results
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        agg_path = output_dir / f"{repo_name}_{phase}_aggregated_{timestamp}.json"
        with open(agg_path, "w") as f:
            json.dump(aggregated, f, indent=2)
        
        print(f"✅ Aggregated results saved: {agg_path}")
        
        # Print summary
        if aggregated:
            print(f"\n📊 Median Scores ({phase}):")
            if aggregated.get("performance", {}).get("median") is not None:
                print(f"   Performance: {aggregated['performance']['median']:.1f} (range: {aggregated['performance'].get('min', 0):.1f}-{aggregated['performance'].get('max', 0):.1f})")
            if aggregated.get("accessibility", {}).get("median") is not None:
                print(f"   Accessibility: {aggregated['accessibility']['median']:.1f}")
            if aggregated.get("best_practices", {}).get("median") is not None:
                print(f"   Best Practices: {aggregated['best_practices']['median']:.1f}")
            if aggregated.get("seo", {}).get("median") is not None:
                print(f"   SEO: {aggregated['seo']['median']:.1f}")
            
            cwv = aggregated.get("core_web_vitals", {})
            if cwv.get("lcp_ms", {}).get("median"):
                print(f"   LCP: {cwv['lcp_ms']['median']:.0f}ms")
            if cwv.get("cls", {}).get("median") is not None:
                print(f"   CLS: {cwv['cls']['median']:.3f}")
            if cwv.get("inp_ms", {}).get("median"):
                print(f"   INP: {cwv['inp_ms']['median']:.0f}ms")
    
    return {
        "success": True,
        "phase": phase,
        "url": url,
        "repo_name": repo_name,
        "n_runs": len(run_paths),
        "runs": [str(p) for p in run_paths],
        "aggregated": aggregated,
        "aggregated_path": str(agg_path) if aggregate and aggregated else None,
    }


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Run MergeProof audit with multi-run medians (scientific method)"
    )
    parser.add_argument("url", help="URL to audit")
    parser.add_argument("--repo-name", required=True, help="Repository name")
    parser.add_argument("--phase", required=True, choices=["baseline", "after"], help="Audit phase")
    parser.add_argument("--output-dir", type=Path, default=Path("DevAge/mergeproof_evals"), help="Output directory")
    parser.add_argument("--mode", default="baseline", choices=["baseline", "desktop", "mobile"], help="Audit mode")
    parser.add_argument("--num-runs", type=int, default=5, help="Number of runs (default: 5, per Google recommendation)")
    parser.add_argument("--no-aggregate", action="store_true", help="Skip aggregation (save raw runs only)")
    
    args = parser.parse_args()
    
    result = run_audit_multi_run(
        url=args.url,
        repo_name=args.repo_name,
        phase=args.phase,
        output_dir=args.output_dir,
        mode=args.mode,
        num_runs=args.num_runs,
        aggregate=not args.no_aggregate,
    )
    
    if not result.get("success"):
        sys.exit(1)


if __name__ == "__main__":
    main()
