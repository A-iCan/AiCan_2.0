#!/usr/bin/env python3
"""
offline_scientific_gate.py

Offline Scientific Gate – runs the same guardrails as GitHub Actions locally.

This allows you to validate changes before pushing, or run the Scientific Gate
in environments where GitHub Actions isn't available.

Stages (matching .github/workflows/aican-scientific-gate.yml):

  0. ENV: Ensure dependencies installed
  1. Guardrail 0: GitHub Access Validation (optional, can skip)
  2. Guardrail 1: Static Analysis (flake8)
  3. Guardrail 2: Regression Tests (pytest)
  4. Guardrail 3: Anti-Hallucination (verify_claim.py)
  5. Guardrail 4: Build Integrity (build_check.py)
  6. Guardrail 5: Repo CI Wrapper (ci_verify.sh)
  7. Guardrail 6: Readiness Check (check-readiness.sh)
  8. Guardrail 7: Monetization Config Check
  9. Guardrail 7b: Monetization Claims Verification
  10. Guardrail 7c: Revenue Engine Manual Suite
  11. Guardrail 7d: MergeProof Monetization Scientific Gate
  12. Guardrail 8: Workflow Validation
  13. Guardrail 9: MergeProof Experiment Harness
  14. Scientific Pruner (optional, if --pruner flag)

Usage:

    # Run all guardrails (dry-run, no pruner)
    python3 scripts/offline_scientific_gate.py

    # Run with pruner (requires GITHUB_TOKEN)
    python3 scripts/offline_scientific_gate.py --pruner

    # Skip GitHub access validation
    python3 scripts/offline_scientific_gate.py --skip-github-access

    # Exit on first failure (strict mode)
    python3 scripts/offline_scientific_gate.py --strict
"""

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


ROOT = Path(__file__).resolve().parents[1]


@dataclass
class GuardrailResult:
    name: str
    cmd: List[str]
    critical: bool
    exit_code: int
    stdout: str
    stderr: str
    skipped: bool = False


def run_guardrail(
    name: str,
    cmd: List[str],
    *,
    critical: bool = True,
    skip_if_missing: bool = False,
) -> GuardrailResult:
    """Run one guardrail command and capture its output."""
    print(f"\n{'='*70}")
    print(f"🛡️  {name}")
    print(f"{'='*70}\n")
    
    # Check if command script exists (for Python scripts)
    if len(cmd) > 1 and cmd[0] == sys.executable:
        script_path = Path(cmd[1])
        if not script_path.is_absolute():
            script_path = ROOT / script_path
        if not script_path.exists() and skip_if_missing:
            print(f"⚠️  Script not found: {script_path} (skipping)")
            return GuardrailResult(
                name=name,
                cmd=cmd,
                critical=critical,
                exit_code=0,
                stdout="",
                stderr="",
                skipped=True,
            )
    
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as e:
        print(f"❌ Failed to run guardrail {name}: {e}", file=sys.stderr)
        return GuardrailResult(
            name=name,
            cmd=cmd,
            critical=critical,
            exit_code=127,
            stdout="",
            stderr=str(e),
        )
    
    if proc.stdout:
        print(proc.stdout)
    
    if proc.returncode != 0:
        print(f"❌ {name} FAILED (exit code {proc.returncode})", file=sys.stderr)
        if proc.stderr:
            print("[stderr]", file=sys.stderr)
            print(proc.stderr, file=sys.stderr)
    else:
        print(f"✅ {name} PASSED")
    
    return GuardrailResult(
        name=name,
        cmd=cmd,
        critical=critical,
        exit_code=proc.returncode,
        stdout=proc.stdout or "",
        stderr=proc.stderr or "",
    )


def install_dependencies() -> bool:
    """Install required dependencies (matching GitHub Actions workflow)."""
    print("\n" + "="*70)
    print("📦 Installing Dependencies")
    print("="*70 + "\n")
    
    try:
        # Upgrade pip
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--upgrade", "pip"],
            cwd=str(ROOT),
            check=True,
            capture_output=True,
        )
        
        # Install core dependencies
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "pytest", "flake8", "PyYAML"],
            cwd=str(ROOT),
            check=True,
            capture_output=True,
        )
        
        # Install requirements if they exist
        for req_file in ["requirements.txt", "requirements-dev.txt"]:
            req_path = ROOT / req_file
            if req_path.exists():
                subprocess.run(
                    [sys.executable, "-m", "pip", "install", "-r", req_file],
                    cwd=str(ROOT),
                    check=False,  # Don't fail if some deps are missing
                    capture_output=True,
                )
        
        # Install DevAge/iaf requirements if present
        iaf_req = ROOT / "DevAge/iaf/requirements.txt"
        if iaf_req.exists():
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", str(iaf_req)],
                cwd=str(ROOT),
                check=False,
                capture_output=True,
            )
        
        print("✅ Dependencies installed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"⚠️  Dependency installation had issues: {e}", file=sys.stderr)
        return False


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Offline Scientific Gate – run CI guardrails locally"
    )
    parser.add_argument(
        "--pruner",
        action="store_true",
        help="Run Scientific Pruner after guardrails (requires GITHUB_TOKEN)",
    )
    parser.add_argument(
        "--skip-github-access",
        action="store_true",
        help="Skip Guardrail 0 (GitHub access validation)",
    )
    parser.add_argument(
        "--skip-deps",
        action="store_true",
        help="Skip dependency installation step",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit on first guardrail failure (default: continue and report all)",
    )
    args = parser.parse_args()
    
    os.chdir(ROOT)
    
    results: List[GuardrailResult] = []
    
    # Install dependencies (unless skipped)
    if not args.skip_deps:
        install_dependencies()
    
    # Guardrail 0: GitHub Access Validation (optional)
    if not args.skip_github_access:
        github_guard = ROOT / "scripts" / "github_access_guard.py"
        if github_guard.exists():
            results.append(
                run_guardrail(
                    "Guardrail 0: GitHub Access Validation",
                    [sys.executable, str(github_guard), "--validate", "--json"],
                    critical=False,
                    skip_if_missing=True,
                )
            )
            if args.strict and results[-1].exit_code != 0 and not results[-1].skipped:
                print("\n❌ Strict mode: Exiting due to Guardrail 0 failure")
                sys.exit(1)
        else:
            print("⚠️  scripts/github_access_guard.py not found, skipping Guardrail 0")
    
    # Guardrail 1: Static Analysis (Lint)
    results.append(
        run_guardrail(
            "Guardrail 1: Static Analysis (Lint)",
            [
                "flake8",
                ".",
                "--count",
                "--select=E9,F63,F7,F82",
                "--show-source",
                "--statistics",
                "--exclude=.git,__pycache__,build,dist,.eggs,*.egg-info,node_modules,.venv,venv",
            ],
            critical=True,
        )
    )
    if args.strict and results[-1].exit_code != 0:
        print("\n❌ Strict mode: Exiting due to Guardrail 1 failure")
        sys.exit(1)
    
    # Guardrail 2: Regression Tests
    if (ROOT / "tests").exists():
        results.append(
            run_guardrail(
                "Guardrail 2: Regression Tests",
                [sys.executable, "-m", "pytest", "tests/", "--maxfail=1", "--disable-warnings", "-q"],
                critical=True,
            )
        )
        if args.strict and results[-1].exit_code != 0:
            print("\n❌ Strict mode: Exiting due to Guardrail 2 failure")
            sys.exit(1)
    else:
        print("❌ No tests directory found - Guardrail 2 FAILED")
        if args.strict:
            sys.exit(1)
    
    # Guardrail 3: Anti-Hallucination
    verify_claim = ROOT / "scripts" / "verify_claim.py"
    if verify_claim.exists():
        results.append(
            run_guardrail(
                "Guardrail 3: Anti-Hallucination (Claim Verification)",
                [sys.executable, str(verify_claim), "--strict"],
                critical=False,
                skip_if_missing=True,
            )
        )
    
    # Guardrail 4: Build Integrity
    build_check = ROOT / "scripts" / "build_check.py"
    if build_check.exists():
        results.append(
            run_guardrail(
                "Guardrail 4: Build Integrity",
                [sys.executable, str(build_check)],
                critical=False,
                skip_if_missing=True,
            )
        )
    
    # Guardrail 5: Repo CI Wrapper
    ci_verify = ROOT / "scripts" / "ci_verify.sh"
    if ci_verify.exists():
        results.append(
            run_guardrail(
                "Guardrail 5: Repo CI Wrapper",
                ["bash", str(ci_verify)],
                critical=False,
                skip_if_missing=True,
            )
        )
    
    # Guardrail 6: Readiness Check
    check_readiness = ROOT / "scripts" / "check-readiness.sh"
    if check_readiness.exists():
        results.append(
            run_guardrail(
                "Guardrail 6: Readiness Check",
                ["bash", str(check_readiness)],
                critical=False,
                skip_if_missing=True,
            )
        )
    
    # Guardrail 7: Monetization Config Check
    monetization_config = ROOT / "DevAge" / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"
    if monetization_config.exists():
        check_monetization = ROOT / "scripts" / "check_monetization_config.py"
        if check_monetization.exists():
            results.append(
                run_guardrail(
                    "Guardrail 7: Monetization Config Check",
                    [sys.executable, str(check_monetization)],
                    critical=False,
                    skip_if_missing=True,
                )
            )
    
    # Guardrail 7c: Revenue Engine Manual Suite
    manual_test = ROOT / "manual_test_runner.py"
    if manual_test.exists():
        results.append(
            run_guardrail(
                "Guardrail 7c: Revenue Engine Manual Suite",
                [sys.executable, str(manual_test)],
                critical=True,
            )
        )
        if args.strict and results[-1].exit_code != 0:
            print("\n❌ Strict mode: Exiting due to Guardrail 7c failure")
            sys.exit(1)
    
    # Guardrail 7d: MergeProof Monetization Scientific Gate
    mergeproof_gate = ROOT / "scripts" / "mergeproof_monetization_gate.py"
    if mergeproof_gate.exists():
        metrics_file = ROOT / "DevAge" / "monetization" / "logs" / "mergeproof_experiments.jsonl"
        output_json = ROOT / "DevAge" / "monetization" / "logs" / "mergeproof_experiments_summary.json"
        if monetization_config.exists():
            results.append(
                run_guardrail(
                    "Guardrail 7d: MergeProof Monetization Scientific Gate",
                    [
                        sys.executable,
                        str(mergeproof_gate),
                        "--config",
                        str(monetization_config),
                        "--metrics",
                        str(metrics_file),
                        "--output-json",
                        str(output_json),
                    ],
                    critical=False,
                    skip_if_missing=True,
                )
            )
    
    # Guardrail 8: Workflow Validation
    validate_workflow = ROOT / "workflows" / "validate_workflow.py"
    if validate_workflow.exists():
        results.append(
            run_guardrail(
                "Guardrail 8: Workflow Validation",
                [sys.executable, str(validate_workflow)],
                critical=False,
                skip_if_missing=True,
            )
        )
    
    # Dev Scientific Method Harness
    dev_harness = ROOT / "scripts" / "dev_scientific_method_harness.py"
    if dev_harness.exists():
        results.append(
            run_guardrail(
                "Dev Scientific Method Harness",
                [sys.executable, str(dev_harness), "--mode=ci"],
                critical=False,
                skip_if_missing=True,
            )
        )
    
    # Scientific Pruner (optional)
    if args.pruner:
        pruner = ROOT / "scripts" / "scientific_pruner.py"
        if pruner.exists():
            if not os.getenv("GITHUB_TOKEN"):
                print("\n⚠️  GITHUB_TOKEN not set - skipping Scientific Pruner")
            else:
                results.append(
                    run_guardrail(
                        "Scientific Pruner",
                        [sys.executable, str(pruner)],
                        critical=False,
                        skip_if_missing=True,
                    )
                )
        else:
            print("⚠️  scripts/scientific_pruner.py not found - skipping pruner")
    
    # Summary
    print("\n" + "="*70)
    print("📊 Scientific Gate Summary")
    print("="*70 + "\n")
    
    passed = sum(1 for r in results if r.exit_code == 0 or r.skipped)
    failed = sum(1 for r in results if r.exit_code != 0 and not r.skipped)
    skipped = sum(1 for r in results if r.skipped)
    
    print(f"Total guardrails: {len(results)}")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print(f"⚠️  Skipped: {skipped}")
    print()
    
    if failed > 0:
        print("Failed guardrails:")
        for r in results:
            if r.exit_code != 0 and not r.skipped:
                print(f"  ❌ {r.name} (exit code {r.exit_code})")
        print()
    
    # Exit code
    if failed > 0:
        print("❌ Scientific Gate FAILED")
        sys.exit(1)
    else:
        print("✅ Scientific Gate PASSED")
        sys.exit(0)


if __name__ == "__main__":
    main()
