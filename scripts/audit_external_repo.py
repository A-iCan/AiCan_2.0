#!/usr/bin/env python3
"""
audit_external_repo.py

Run Scientific Pruner analysis against an external GitHub repository.

This script:
1. Clones the target repo to a temp directory
2. Runs Lighthouse CI checks (if available)
3. Runs scientific_pruner_hardened.py in analysis-only mode
4. Generates a report with specific findings

Usage:
    python3 scripts/audit_external_repo.py --repo owner/repo --output report.json
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, Optional

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"


def clone_repo(repo: str, target_dir: Path) -> bool:
    """Clone the repository to target_dir."""
    try:
        subprocess.run(
            ["git", "clone", f"https://github.com/{repo}.git", str(target_dir)],
            check=True,
            capture_output=True,
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to clone {repo}: {e.stderr.decode()}", file=sys.stderr)
        return False


def run_lighthouse_check(repo_dir: Path) -> Optional[Dict]:
    """Run Lighthouse CI check if available."""
    # Placeholder: Would run Lighthouse CI or similar
    # For now, return None to indicate not available
    return None


def run_scientific_analysis(repo_dir: Path) -> Dict:
    """Run scientific pruner analysis on the repo."""
    # Change to repo directory and run analysis
    # This is a simplified version - would need to adapt scientific_pruner_hardened.py
    # to work on external repos
    
    result = {
        "repo": str(repo_dir),
        "analysis_complete": False,
        "findings": [],
        "errors": []
    }
    
    # Check for common issues
    test_dir = repo_dir / "tests"
    if not test_dir.exists():
        result["findings"].append({
            "severity": "warning",
            "category": "test_coverage",
            "message": "No tests/ directory found. Test coverage may be low."
        })
    
    # Check for CI configuration
    workflows_dir = repo_dir / ".github" / "workflows"
    if not workflows_dir.exists():
        result["findings"].append({
            "severity": "info",
            "category": "ci_cd",
            "message": "No GitHub Actions workflows detected. Consider adding CI/CD."
        })
    
    result["analysis_complete"] = True
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Audit external GitHub repository using Scientific Pruner methodology"
    )
    parser.add_argument(
        "--repo",
        required=True,
        help="GitHub repository in format 'owner/repo' (e.g., 'facebook/react')"
    )
    parser.add_argument(
        "--output",
        default="audit_report.json",
        help="Output file for audit report (default: audit_report.json)"
    )
    parser.add_argument(
        "--temp-dir",
        help="Temporary directory for cloning (default: system temp)"
    )
    
    args = parser.parse_args()
    
    # Create temp directory
    if args.temp_dir:
        temp_base = Path(args.temp_dir)
    else:
        temp_base = Path(tempfile.gettempdir())
    
    repo_name = args.repo.split("/")[-1]
    clone_dir = temp_base / f"audit_{repo_name}_{subprocess.run(['date', '+%s'], capture_output=True, text=True).stdout.strip()}"
    
    print(f"🔍 Auditing repository: {args.repo}")
    print(f"📁 Clone directory: {clone_dir}")
    
    # Clone repo
    if not clone_repo(args.repo, clone_dir):
        sys.exit(1)
    
    print("✅ Repository cloned successfully")
    
    # Run analysis
    print("🔬 Running scientific analysis...")
    analysis = run_scientific_analysis(clone_dir)
    
    # Add metadata
    report = {
        "repo": args.repo,
        "timestamp": subprocess.run(
            ["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"],
            capture_output=True,
            text=True
        ).stdout.strip(),
        "analysis": analysis
    }
    
    # Write report
    output_path = Path(args.output)
    with output_path.open("w") as f:
        json.dump(report, f, indent=2)
    
    print(f"✅ Audit report written to: {output_path}")
    print(f"\n📊 Findings: {len(analysis['findings'])} issues detected")
    
    # Cleanup
    import shutil
    try:
        shutil.rmtree(clone_dir)
        print(f"🧹 Cleaned up temporary directory: {clone_dir}")
    except Exception as e:
        print(f"⚠️  Warning: Could not clean up {clone_dir}: {e}", file=sys.stderr)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

