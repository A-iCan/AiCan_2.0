#!/usr/bin/env python3
"""Quick audit generator for MergeProof case study"""
import json
import subprocess
from pathlib import Path
from datetime import datetime

def run_analysis(repo_dir: Path):
    """Analyze current repo for common issues"""
    findings = []
    
    # Check 1: Test coverage
    test_dir = repo_dir / "tests"
    if test_dir.exists():
        test_files = list(test_dir.rglob("test_*.py"))
        findings.append({
            "severity": "info",
            "category": "test_coverage",
            "message": f"Found {len(test_files)} test files in tests/"
        })
    
    # Check 2: CI/CD configuration
    workflows_dir = repo_dir / ".github" / "workflows"
    if workflows_dir.exists():
        workflows = list(workflows_dir.glob("*.yml")) + list(workflows_dir.glob("*.yaml"))
        findings.append({
            "severity": "info",
            "category": "ci_cd",
            "message": f"Found {len(workflows)} GitHub Actions workflows"
        })
    else:
        findings.append({
            "severity": "warning",
            "category": "ci_cd",
            "message": "No GitHub Actions workflows found"
        })
    
    # Check 3: Documentation
    readme = repo_dir / "README.md"
    if readme.exists():
        size_kb = readme.stat().st_size / 1024
        findings.append({
            "severity": "info" if size_kb > 1 else "warning",
            "category": "documentation",
            "message": f"README.md exists ({size_kb:.1f} KB)"
        })
    
    # Check 4: Dependencies
    pyproject = repo_dir / "pyproject.toml"
    requirements = repo_dir / "requirements.txt"
    if pyproject.exists():
        findings.append({
            "severity": "info",
            "category": "dependencies",
            "message": "Using pyproject.toml for dependency management"
        })
    elif requirements.txt.exists():
        findings.append({
            "severity": "info",
            "category": "dependencies",
            "message": "Using requirements.txt for dependency management"
        })
    
    # Check 5: Run quick test check
    try:
        result = subprocess.run(
            ["python3", "-m", "pytest", "--collect-only", "-q"],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            lines = result.stdout.split("\n")
            for line in lines:
                if "test" in line.lower() and "collected" in line.lower():
                    findings.append({
                        "severity": "info",
                        "category": "test_collection",
                        "message": f"Pytest collection: {line.strip()}"
                    })
        else:
            findings.append({
                "severity": "warning",
                "category": "test_collection",
                "message": f"Pytest collection had issues: {result.stderr[:200]}"
            })
    except Exception as e:
        findings.append({
            "severity": "warning",
            "category": "test_collection",
            "message": f"Could not run pytest collection: {str(e)}"
        })
    
    return findings

# Run analysis on current directory
repo_dir = Path.cwd()
findings = run_analysis(repo_dir)

# Create report
report = {
    "repo": "A-iCan/AiCan_2.0",
    "timestamp": datetime.utcnow().isoformat() + "Z",
    "analysis": {
        "analysis_complete": True,
        "findings": findings,
        "total_findings": len(findings)
    }
}

# Write JSON
print(json.dumps(report, indent=2))
