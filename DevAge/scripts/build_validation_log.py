#!/usr/bin/env python3
"""
Build validation_log.json from aggregated Lighthouse results.

Reads aggregated JSON files from audit_wrapper.py and constructs
validation_log.json following strict schema.
"""
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import glob


def find_aggregated_files(output_dir: Path, repo_name: str) -> Dict[str, Path]:
    """Find aggregated baseline and after files for a repo."""
    baseline_pattern = f"{repo_name}_baseline_aggregated_*.json"
    after_pattern = f"{repo_name}_after_aggregated_*.json"
    
    baseline_files = list(output_dir.glob(baseline_pattern))
    after_files = list(output_dir.glob(after_pattern))
    
    # Get most recent
    baseline = max(baseline_files, key=lambda p: p.stat().st_mtime) if baseline_files else None
    after = max(after_files, key=lambda p: p.stat().st_mtime) if after_files else None
    
    return {
        "baseline": baseline,
        "after": after,
    }


def load_aggregated_file(path: Path) -> Optional[Dict]:
    """Load aggregated Lighthouse results."""
    if not path or not path.exists():
        return None
    
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠️  Failed to load {path}: {e}")
        return None


def load_fix_log(fix_log_path: Path) -> List[Dict]:
    """Load fixes from fix_log.md (simple markdown parser)."""
    fixes = []
    
    if not fix_log_path.exists():
        return fixes
    
    try:
        with open(fix_log_path, "r") as f:
            content = f.read()
        
        # Simple parser for fix_log.md format
        # Format: ## F001 - Description
        # - **Timestamp**: ...
        # - **Hours**: ...
        # - **Description**: ...
        # - **Tags**: ...
        
        import re
        fix_blocks = re.split(r'^##\s+F(\d+)', content, flags=re.MULTILINE)
        
        for i in range(1, len(fix_blocks), 2):
            if i + 1 >= len(fix_blocks):
                break
            
            fix_id = f"F{fix_blocks[i]:>03}"
            fix_content = fix_blocks[i + 1]
            
            # Extract fields
            timestamp_match = re.search(r'\*\*Timestamp\*\*:\s*([^\n]+)', fix_content)
            hours_match = re.search(r'\*\*Hours\*\*:\s*([\d.]+)', fix_content)
            desc_match = re.search(r'\*\*Description\*\*:\s*([^\n]+)', fix_content)
            tags_match = re.search(r'\*\*Tags\*\*:\s*\[([^\]]+)\]', fix_content)
            
            fix = {
                "fix_id": fix_id,
                "timestamp": timestamp_match.group(1).strip() if timestamp_match else datetime.utcnow().isoformat(),
                "dev_hours": float(hours_match.group(1)) if hours_match else 0.0,
                "description": desc_match.group(1).strip() if desc_match else "",
                "categories": [t.strip() for t in tags_match.group(1).split(",")] if tags_match else [],
            }
            fixes.append(fix)
    
    except Exception as e:
        print(f"⚠️  Failed to parse fix_log.md: {e}")
    
    return fixes


def build_repo_entry(
    repo_name: str,
    url: str,
    output_dir: Path,
    fix_log_path: Path
) -> Optional[Dict]:
    """Build validation_log entry for a single repo."""
    # Find aggregated files
    files = find_aggregated_files(output_dir, repo_name)
    
    if not files["baseline"]:
        print(f"⚠️  No baseline file found for {repo_name}")
        return None
    
    # Load aggregated results
    baseline_data = load_aggregated_file(files["baseline"])
    after_data = load_aggregated_file(files["after"])
    
    if not baseline_data:
        print(f"❌ Failed to load baseline data for {repo_name}")
        return None
    
    # Validate baseline data has required fields
    required_fields = ["performance", "accessibility", "best_practices", "seo"]
    missing_fields = [f for f in required_fields if f not in baseline_data or baseline_data[f].get("median") is None]
    if missing_fields:
        print(f"⚠️  Warning: Baseline data missing fields: {missing_fields}")
    
    # Warn if after data is missing (but allow baseline-only entry)
    if not after_data:
        print(f"⚠️  Warning: No after data found for {repo_name} (baseline-only entry)")
    
    # Build runs array (simplified - just baseline and after medians)
    runs = []
    
    if baseline_data:
        runs.append({
            "phase": "baseline",
            "timestamp": baseline_data.get("timestamp", datetime.utcnow().isoformat()),
            "page": "/",
            "run_id": "aggregated",
            "lighthouse": {
                "performance": baseline_data.get("performance", {}).get("median"),
                "accessibility": baseline_data.get("accessibility", {}).get("median"),
                "best_practices": baseline_data.get("best_practices", {}).get("median"),
                "seo": baseline_data.get("seo", {}).get("median"),
                "core_web_vitals": {
                    "lcp_ms": baseline_data.get("core_web_vitals", {}).get("lcp_ms", {}).get("median"),
                    "cls": baseline_data.get("core_web_vitals", {}).get("cls", {}).get("median"),
                    "inp_ms": baseline_data.get("core_web_vitals", {}).get("inp_ms", {}).get("median"),
                }
            }
        })
    
    if after_data:
        runs.append({
            "phase": "after",
            "timestamp": after_data.get("timestamp", datetime.utcnow().isoformat()),
            "page": "/",
            "run_id": "aggregated",
            "lighthouse": {
                "performance": after_data.get("performance", {}).get("median"),
                "accessibility": after_data.get("accessibility", {}).get("median"),
                "best_practices": after_data.get("best_practices", {}).get("median"),
                "seo": after_data.get("seo", {}).get("median"),
                "core_web_vitals": {
                    "lcp_ms": after_data.get("core_web_vitals", {}).get("lcp_ms", {}).get("median"),
                    "cls": after_data.get("core_web_vitals", {}).get("cls", {}).get("median"),
                    "inp_ms": after_data.get("core_web_vitals", {}).get("inp_ms", {}).get("median"),
                }
            }
        })
    
    # Load fixes
    fixes = load_fix_log(fix_log_path)
    
    # Build summary
    baseline_perf = baseline_data.get("performance", {}).get("median")
    after_perf = after_data.get("performance", {}).get("median") if after_data else None
    delta_perf = (after_perf - baseline_perf) if (after_perf is not None and baseline_perf is not None) else 0
    
    baseline_lcp = baseline_data.get("core_web_vitals", {}).get("lcp_ms", {}).get("median")
    after_lcp = after_data.get("core_web_vitals", {}).get("lcp_ms", {}).get("median") if after_data else None
    delta_lcp = (after_lcp - baseline_lcp) if (after_lcp is not None and baseline_lcp is not None) else 0
    
    total_hours = sum(f.get("dev_hours", 0) for f in fixes)
    
    summary = {
        "total_hours": total_hours,
        "baseline_performance_median": baseline_perf,
        "after_performance_median": after_perf,
        "delta_performance_median": delta_perf,
        "baseline_accessibility_median": baseline_data.get("accessibility", {}).get("median"),
        "after_accessibility_median": after_data.get("accessibility", {}).get("median") if after_data else None,
        "baseline_best_practices_median": baseline_data.get("best_practices", {}).get("median"),
        "after_best_practices_median": after_data.get("best_practices", {}).get("median") if after_data else None,
        "baseline_seo_median": baseline_data.get("seo", {}).get("median"),
        "after_seo_median": after_data.get("seo", {}).get("median") if after_data else None,
        "delta_lcp_ms": delta_lcp,
    }
    
    return {
        "repo_name": repo_name,
        "url": url,
        "runs": runs,
        "fixes": fixes,
        "summary": summary,
    }


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Build validation_log.json from aggregated Lighthouse results"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("DevAge/mergeproof_evals"),
        help="Directory containing aggregated results",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("DevAge/mergeproof_evals/validation_log.json"),
        help="Output validation_log.json path",
    )
    parser.add_argument(
        "--repo-name",
        required=True,
        help="Repository name",
    )
    parser.add_argument(
        "--url",
        required=True,
        help="Repository URL",
    )
    parser.add_argument(
        "--fix-log",
        type=Path,
        default=Path("DevAge/mergeproof_evals/fix_log.md"),
        help="Path to fix_log.md",
    )
    
    args = parser.parse_args()
    
    # Build repo entry
    repo_entry = build_repo_entry(
        repo_name=args.repo_name,
        url=args.url,
        output_dir=args.output_dir,
        fix_log_path=args.fix_log,
    )
    
    if not repo_entry:
        print("❌ Failed to build repo entry")
        sys.exit(1)
    
    # Load existing validation log or create new
    validation_log = {"repos": []}
    if args.output.exists():
        try:
            with open(args.output, "r") as f:
                validation_log = json.load(f)
        except Exception as e:
            print(f"⚠️  Failed to load existing validation log: {e}")
            validation_log = {"repos": []}
    
    # Add or update repo entry
    existing_index = next(
        (i for i, r in enumerate(validation_log["repos"]) if r.get("repo_name") == args.repo_name),
        None
    )
    
    if existing_index is not None:
        validation_log["repos"][existing_index] = repo_entry
        print(f"✅ Updated entry for {args.repo_name}")
    else:
        validation_log["repos"].append(repo_entry)
        print(f"✅ Added entry for {args.repo_name}")
    
    # Save
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w") as f:
        json.dump(validation_log, f, indent=2)
    
    print(f"✅ Validation log saved: {args.output}")


if __name__ == "__main__":
    main()

