#!/usr/bin/env python3
"""
run_mergeproof_audit.py

Simple wrapper to run MergeProof audit on any repo and generate a report.

Usage:
    python scripts/run_mergeproof_audit.py \
        --repo-url https://github.com/ORG/REPO \
        --out-json /tmp/audit.json \
        --out-report /tmp/audit_report.md

This is the production entrypoint for MergeProof Red Flag Repo Audits.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parent.parent


def clone_repo(repo_url: str, temp_dir: Path) -> Path:
    """Clone repo into temp directory. Returns path to cloned repo."""
    repo_name = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
    clone_path = temp_dir / repo_name
    
    print(f"[MergeProof Audit] Cloning {repo_url} to {clone_path}...", file=sys.stderr)
    
    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, str(clone_path)],
            check=True,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
        )
        return clone_path
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Git clone timed out after 5 minutes for {repo_url}")
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Git clone failed: {e.stderr}")


def run_mergeproof_evaluation(repo_path: Path) -> dict:
    """Run MergeProof evaluation on cloned repo. Returns decision dict."""
    print(f"[MergeProof Audit] Running MergeProof evaluation on {repo_path}...", file=sys.stderr)
    
    eval_script = REPO_ROOT / "scripts" / "mergeproof_evaluate_pr.py"
    
    if not eval_script.exists():
        raise FileNotFoundError(f"MergeProof evaluation script not found: {eval_script}")
    
    try:
        proc = subprocess.run(
            [sys.executable, str(eval_script)],
            cwd=str(repo_path),
            capture_output=True,
            text=True,
            timeout=600,  # 10 minute timeout
        )
        
        # Parse gate decision from stderr (where we print it)
        # Look for JSON block starting with {"allow":
        decision = {}
        stderr_text = proc.stderr
        
        # Find JSON block in stderr
        start_idx = stderr_text.find('{"allow":')
        if start_idx >= 0:
            # Extract JSON block - find matching closing brace
            json_str = stderr_text[start_idx:]
            brace_count = 0
            end_idx = -1
            for i, char in enumerate(json_str):
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_idx = i + 1
                        break
            
            if end_idx > 0:
                decision_str = json_str[:end_idx]
                try:
                    decision = json.loads(decision_str)
                except json.JSONDecodeError:
                    pass
        
        # Also capture stdout for test results
        return {
            "gate_decision": decision,
            "exit_code": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "allows_merge": decision.get("allow", False),
            "risk_score": decision.get("risk_score", 1.0),
            "recommendations": decision.get("recommendations", []),
            "summary_metrics": decision.get("summary_metrics", {}),
        }
    except subprocess.TimeoutExpired:
        return {
            "gate_decision": {"allow": False, "reason": "MergeProof evaluation timed out"},
            "exit_code": 124,
            "allows_merge": False,
            "risk_score": 1.0,
            "error": "Evaluation timed out after 10 minutes",
        }
    except Exception as e:
        return {
            "gate_decision": {"allow": False, "reason": f"Exception during evaluation: {e}"},
            "exit_code": 125,
            "allows_merge": False,
            "risk_score": 1.0,
            "error": str(e),
        }


def generate_report(repo_url: str, audit_results: dict, out_path: Path) -> None:
    """Generate markdown report from audit results."""
    repo_name = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
    
    decision = audit_results.get("gate_decision", {})
    metrics = audit_results.get("summary_metrics", {})
    recommendations = audit_results.get("recommendations", [])
    
    total_tests = metrics.get("total_tests", 0)
    failed_tests = metrics.get("failed_tests", 0)
    failure_rate = metrics.get("failure_rate", 0.0)
    risk_score = audit_results.get("risk_score", 0.0)
    
    allows_merge = audit_results.get("allows_merge", False)
    
    report = f"""# MergeProof Red Flag Repo Audit – {repo_name}

**Date:** {time.strftime("%Y-%m-%d")}  
**Repo:** {repo_url}  
**Audit Type:** Automated Red Flag Detection

---

## Executive Summary

| Metric | Value |
|--------|-------|
| **Merge Decision** | {'✅ ALLOW' if allows_merge else '❌ BLOCK'} |
| **Risk Score** | {risk_score:.2f}/1.0 |
| **Total Tests** | {int(total_tests)} |
| **Failed Tests** | {int(failed_tests)} |
| **Failure Rate** | {failure_rate:.1%} |

{'**⚠️ BLOCKING:** This repo has critical issues that prevent safe merging.' if not allows_merge else '**✅ CLEAR:** This repo passes MergeProof safety checks.'}

---

## Top Findings

"""
    
    if recommendations:
        for i, rec in enumerate(recommendations[:5], 1):
            report += f"{i}. **{rec}**\n\n"
    else:
        if not allows_merge:
            reason = decision.get("reason", "Unknown reason")
            report += f"1. **{reason}**\n\n"
        else:
            report += "No critical findings detected.\n\n"
    
    report += f"""## Detailed Metrics

- **Total Tests:** {int(total_tests)}
- **Failed Tests:** {int(failed_tests)}
- **Failure Rate:** {failure_rate:.1%}
- **Flake Rate:** {metrics.get('flake_rate', 0.0):.1%}
- **Average Test Duration:** {metrics.get('avg_duration_seconds', 0.0):.2f}s
- **Risk Score:** {risk_score:.2f}/1.0

---

## Recommended Next Steps

"""
    
    if not allows_merge:
        report += """1. **Fix failing tests** before attempting merge
2. **Address high-risk items** identified in recommendations
3. **Re-run audit** after fixes to verify improvements
4. **Consider deeper audit** for comprehensive codebase health analysis

"""
    else:
        report += """1. **Merge is safe** — proceed with merge
2. **Monitor metrics** over time to track codebase health
3. **Consider deeper audit** for comprehensive codebase health analysis

---
"""
    
    if audit_results.get("error"):
        report += f"\n**Note:** {audit_results['error']}\n"
    
    out_path.write_text(report, encoding="utf-8")
    print(f"[MergeProof Audit] Report written to {out_path}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run MergeProof audit on a repository")
    parser.add_argument("--repo-url", required=True, help="Repository URL (e.g., https://github.com/ORG/REPO)")
    parser.add_argument("--branch", default="main", help="Branch or ref to audit (default: main)")
    parser.add_argument("--output-dir", help="Output directory for summary.json and report.md")
    parser.add_argument("--out-json", help="Output JSON results path (legacy, use --output-dir)")
    parser.add_argument("--out-report", help="Output markdown report path (legacy, use --output-dir)")
    parser.add_argument("--temp-dir", help="Temporary directory for cloning (default: system temp)")
    
    args = parser.parse_args()
    
    # Determine output paths
    if args.output_dir:
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / "summary.json"
        report_path = output_dir / "report.md"
    else:
        output_dir = None
        json_path = Path(args.out_json) if args.out_json else None
        report_path = Path(args.out_report) if args.out_report else None
    
    # Create temp directory
    temp_dir = Path(args.temp_dir) if args.temp_dir else Path(tempfile.mkdtemp(prefix="mergeproof_audit_"))
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        # Clone repo
        clone_path = clone_repo(args.repo_url, temp_dir)
        
        # Run MergeProof evaluation
        audit_results = run_mergeproof_evaluation(clone_path)
        audit_results["repo_url"] = args.repo_url
        audit_results["repo_name"] = clone_path.name
        audit_results["branch"] = args.branch
        audit_results["timestamp"] = time.time()
        
        # Determine final output paths (--output-dir takes precedence)
        if args.output_dir:
            final_json_path = output_dir / "summary.json"
            final_report_path = output_dir / "report.md"
        else:
            final_json_path = json_path
            final_report_path = report_path
        
        # Write JSON output (always write summary.json)
        if final_json_path:
            final_json_path.parent.mkdir(parents=True, exist_ok=True)
            final_json_path.write_text(json.dumps(audit_results, indent=2), encoding="utf-8")
            print(f"[MergeProof Audit] JSON results written to {final_json_path}", file=sys.stderr)
        
        # Generate report using professional template (if report path specified or using --output-dir)
        if final_report_path:
            generate_script = REPO_ROOT / "scripts" / "generate_mergeproof_report.py"
            if generate_script.exists() and final_json_path:
                result = subprocess.run(
                    [sys.executable, str(generate_script), "--summary", str(final_json_path), "--output", str(final_report_path)],
                    capture_output=True,
                    text=True,
                )
                if result.returncode == 0:
                    print(f"[MergeProof Audit] Professional report written to {final_report_path}", file=sys.stderr)
                else:
                    print(f"[MergeProof Audit] WARNING: Report generation failed: {result.stderr}", file=sys.stderr)
                    # Fallback to simple report
                    generate_report(args.repo_url, audit_results, final_report_path)
            else:
                # Fallback to simple report if generator doesn't exist or JSON missing
                if generate_script.exists():
                    print(f"[MergeProof Audit] WARNING: JSON file missing, using simple report", file=sys.stderr)
                generate_report(args.repo_url, audit_results, final_report_path)
        
        # Print summary
        allows = audit_results.get("allows_merge", False)
        risk = audit_results.get("risk_score", 0.0)
        print(f"\n[MergeProof Audit] COMPLETE: {'ALLOW' if allows else 'BLOCK'} (risk={risk:.2f})", file=sys.stderr)
        
        return 0 if allows else 1
        
    finally:
        # Cleanup temp directory
        if not args.temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())

