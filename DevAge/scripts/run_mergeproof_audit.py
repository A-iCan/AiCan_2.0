#!/usr/bin/env python3
"""
MergeProof Client Audit Runner

Runs a full MergeProof Red-Flag Repo Audit on a client repository.

Usage:
    python scripts/run_mergeproof_audit.py \
      --repo-url git@github.com:CLIENT_ORG/CLIENT_REPO.git \
      --branch main \
      --output-dir DevAge/audits/CLIENT_REPO_SLUG/2025-11-23

This script:
1. Clones the client repository (or uses existing clone)
2. Checks out the specified branch
3. Runs MergeProof evaluation pipeline
4. Generates summary.json with findings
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
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

# Add scripts directory to path for imports
scripts_dir = Path(__file__).parent
if str(scripts_dir) not in sys.path:
    sys.path.insert(0, str(scripts_dir))

try:
    # Try to import mergeproof evaluation functions
    # For now, we'll use a simplified version that calls run_repo_audit logic
    pass
except ImportError:
    pass


def clone_or_update_repo(repo_url: str, branch: str, work_dir: Path) -> Path:
    """
    Clone repository to a temporary directory, or update if already exists.
    Returns the path to the cloned repository.
    """
    # Convert SSH URL to HTTPS if needed (for public repos, avoids SSH key issues)
    if repo_url.startswith("git@github.com:"):
        # Convert git@github.com:org/repo.git to https://github.com/org/repo.git
        https_url = repo_url.replace("git@github.com:", "https://github.com/")
        print(f"Converting SSH URL to HTTPS: {repo_url} -> {https_url}")
        repo_url = https_url
    
    # Extract repo name from URL
    repo_name = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
    repo_path = work_dir / repo_name
    
    # Check for existing repo in common locations before cloning
    engine_root = Path(__file__).parent.parent
    common_locations = [
        engine_root / "projects" / repo_name,
        engine_root / repo_name,
    ]
    
    existing_repo = None
    for loc in common_locations:
        if loc.exists() and (loc / ".git").exists():
            existing_repo = loc
            print(f"Found existing repository at {existing_repo}, using it...")
            break
    
    if existing_repo:
        repo_path = existing_repo
        # Update the existing repo
        try:
            subprocess.run(
                ["git", "fetch", "origin"],
                cwd=repo_path,
                check=True,
                capture_output=True,
                timeout=60
            )
            subprocess.run(
                ["git", "checkout", branch],
                cwd=repo_path,
                check=True,
                capture_output=True,
                timeout=30
            )
            subprocess.run(
                ["git", "reset", "--hard", f"origin/{branch}"],
                cwd=repo_path,
                check=True,
                capture_output=True,
                timeout=30
            )
        except subprocess.CalledProcessError as e:
            print(f"Warning: Failed to update existing repo: {e}")
            print("Will attempt to use as-is...")
    elif repo_path.exists() and (repo_path / ".git").exists():
        print(f"Repository already exists at {repo_path}, updating...")
        try:
            subprocess.run(
                ["git", "fetch", "origin"],
                cwd=repo_path,
                check=True,
                capture_output=True,
                timeout=60
            )
            subprocess.run(
                ["git", "checkout", branch],
                cwd=repo_path,
                check=True,
                capture_output=True,
                timeout=30
            )
            subprocess.run(
                ["git", "reset", "--hard", f"origin/{branch}"],
                cwd=repo_path,
                check=True,
                capture_output=True,
                timeout=30
            )
        except subprocess.CalledProcessError as e:
            print(f"Warning: Failed to update existing repo: {e}")
            print("Removing and re-cloning...")
            shutil.rmtree(repo_path)
    else:
        print(f"Cloning {repo_url} to {repo_path}...")
        repo_path.parent.mkdir(parents=True, exist_ok=True)
    
    if not repo_path.exists() or not (repo_path / ".git").exists():
        try:
            subprocess.run(
                ["git", "clone", "--depth", "1", "--branch", branch, repo_url, str(repo_path)],
                check=True,
                capture_output=True,
                timeout=300
            )
        except subprocess.CalledProcessError as e:
            print(f"ERROR: Failed to clone repository: {e}", file=sys.stderr)
            if e.stdout:
                print(f"stdout: {e.stdout.decode()}", file=sys.stderr)
            if e.stderr:
                print(f"stderr: {e.stderr.decode()}", file=sys.stderr)
            raise
    
    return repo_path


def get_git_commit_sha(repo_path: str | Path) -> str:
    """Get the current HEAD commit SHA from a git repository."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_path),
            check=True,
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.stdout.strip()
    except Exception:
        return "UNKNOWN"


def get_engine_version(engine_root: str | Path | None = None) -> str:
    """Get the engine version label from DevAge/mergeproof_notebook/engine_version.txt."""
    try:
        root = engine_root or Path(__file__).parent.parent
        version_path = root / "DevAge" / "mergeproof_notebook" / "engine_version.txt"
        if version_path.is_file():
            return version_path.read_text(encoding="utf-8").strip()
    except Exception:
        pass
    return "UNKNOWN"


def get_git_info(repo_path: Path, branch: str) -> Dict:
    """Get git metadata (commit SHA, branch)"""
    try:
        # Get commit SHA
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10
        )
        commit_sha = result.stdout.strip() if result.returncode == 0 else None
        
        return {
            "is_git": True,
            "commit_sha": commit_sha,
            "branch": branch
        }
    except Exception as e:
        return {
            "is_git": True,
            "commit_sha": None,
            "branch": branch,
            "error": str(e)
        }


def collect_repo_stats(repo_path: Path) -> Dict:
    """Collect basic repository statistics"""
    stats = {
        "loc_estimate": 0,
        "file_count": 0,
        "test_files_count": 0,
        "code_files": [],
        "warnings": []
    }
    
    code_extensions = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rs", ".cpp", ".c", ".h"}
    test_patterns = {"test", "spec", "__tests__", "__test__"}
    
    try:
        for root, dirs, files in os.walk(repo_path):
            # Skip .git and common ignore patterns
            dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build"}]
            
            for file in files:
                file_path = Path(root) / file
                rel_path = file_path.relative_to(repo_path)
                
                # Check if code file
                if file_path.suffix in code_extensions:
                    stats["file_count"] += 1
                    
                    # Check if test file
                    is_test = any(pattern in str(rel_path).lower() for pattern in test_patterns)
                    if is_test:
                        stats["test_files_count"] += 1
                    
                    # Estimate LOC (rough)
                    try:
                        with file_path.open("rb") as f:
                            # Quick line count (approximate)
                            loc = sum(1 for _ in f)
                            stats["loc_estimate"] += loc
                            stats["code_files"].append(str(rel_path))
                    except Exception:
                        pass
    except Exception as e:
        stats["warnings"].append(f"Error collecting stats: {e}")
    
    return stats


def run_mergeproof_evaluation(repo_path: Path, stats: Dict) -> Dict:
    """
    Run MergeProof-style evaluation to identify red flags.
    
    This calls the evaluation pipeline. For now, uses simplified heuristics.
    In production, this would call mergeproof_evaluate_pr.py or similar.
    """
    findings = []
    warnings = []
    
    # Basic heuristics - can be extended with actual MergeProof logic
    code_files = stats.get("code_files", [])[:100]  # Limit for initial scan
    
    test_count = 0
    test_failures = 0
    
    for rel_path in code_files:
        file_path = repo_path / rel_path
        
        try:
            with file_path.open("r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                lines = content.splitlines()
                
                # Check for common red flags
                if "TODO" in content or "FIXME" in content:
                    findings.append({
                        "id": f"F{len(findings)+1:03d}",
                        "severity": "LOW",
                        "category": "code",
                        "summary": "TODO/FIXME comments found",
                        "file_paths": [rel_path],
                        "details": "File contains TODO or FIXME comments, which may indicate incomplete work or technical debt."
                    })
                
                # Check for very large files
                if len(lines) > 1000:
                    findings.append({
                        "id": f"F{len(findings)+1:03d}",
                        "severity": "MEDIUM",
                        "category": "architecture",
                        "summary": f"Very large file ({len(lines)} lines)",
                        "file_paths": [rel_path],
                        "details": "Large files may indicate high complexity or lack of modularity."
                    })
                
                # Check for hardcoded secrets (basic pattern)
                if any(pattern in content for pattern in ["password", "secret", "api_key", "token"]):
                    # Only flag if it looks like actual hardcoded values (very basic check)
                    if "=" in content and any(word in content.lower() for word in ["password", "secret"]):
                        findings.append({
                            "id": f"F{len(findings)+1:03d}",
                            "severity": "HIGH",
                            "category": "security",
                            "summary": "Potential hardcoded credentials",
                            "file_paths": [rel_path],
                            "details": "File contains patterns that may indicate hardcoded credentials. Manual review recommended."
                        })
        except Exception as e:
            warnings.append(f"Could not analyze {rel_path}: {e}")
    
    # Try to run tests if possible (Python projects)
    if any(f.endswith(".py") for f in code_files[:10]):
        try:
            # Check for common test frameworks
            if (repo_path / "pytest.ini").exists() or (repo_path / "setup.py").exists():
                # Try running pytest
                result = subprocess.run(
                    ["python", "-m", "pytest", "--collect-only", "-q"],
                    cwd=repo_path,
                    capture_output=True,
                    timeout=30
                )
                if result.returncode == 0:
                    # Count tests from output
                    output = result.stdout.decode() if result.stdout else ""
                    test_count = output.count("test session starts") or len([f for f in code_files if "test" in f.lower()])
        except Exception:
            pass
    
    return {
        "findings": findings,
        "warnings": warnings,
        "test_count": test_count,
        "test_failures": test_failures
    }


def compute_risk_score(findings: List[Dict], stats: Dict) -> float:
    """Compute overall risk score from findings with validation."""
    if not findings:
        return 0.0
    
    severity_weights = {
        "HIGH": 0.8,
        "MEDIUM": 0.5,
        "LOW": 0.2
    }
    
    # Validate findings have valid severity
    valid_findings = [
        f for f in findings 
        if f.get("severity") in severity_weights
    ]
    
    if not valid_findings:
        # No valid findings - return 0
        return 0.0
    
    total_weight = sum(
        severity_weights.get(f.get("severity", "LOW"), 0.2) 
        for f in valid_findings
    )
    
    max_possible = len(valid_findings) * 0.8  # If all were HIGH
    
    if max_possible == 0:
        return 0.0
    
    base_score = total_weight / max_possible
    
    # Clamp to 0.0-1.0 range (defensive programming)
    return max(0.0, min(1.0, base_score))


def determine_verdict(risk_score: float, findings: List[Dict]) -> str:
    """Determine ALLOW/BLOCK/UNKNOWN verdict"""
    high_severity_count = sum(1 for f in findings if f.get("severity") == "HIGH")
    
    if high_severity_count > 5:
        return "BLOCK"
    elif risk_score >= 0.7:
        return "BLOCK"
    elif risk_score >= 0.4:
        return "UNKNOWN"
    else:
        return "ALLOW"


def atomic_json_write(data: dict, file_path: Path) -> None:
    """Write JSON file atomically using temp file + rename to prevent corruption."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Create temp file in same directory (ensures same filesystem for atomic rename)
    tmp_fd, tmp_path = tempfile.mkstemp(
        suffix='.json',
        dir=file_path.parent,
        text=True
    )
    
    try:
        with os.fdopen(tmp_fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        # Atomic rename - guaranteed to be atomic on same filesystem
        os.replace(tmp_path, file_path)
    except Exception:
        # Clean up temp file on error
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def validate_output_path(output_dir: Path, workspace_root: Path) -> Path:
    """Validate and sanitize output directory path to prevent path traversal attacks."""
    workspace_root = workspace_root.resolve()
    
    # Resolve to absolute path
    output_dir = output_dir.resolve()
    
    # Ensure it's within workspace
    try:
        output_dir.relative_to(workspace_root)
    except ValueError:
        raise ValueError(
            f"SECURITY: Output directory {output_dir} is outside workspace {workspace_root}. "
            "Path traversal prevented."
        )
    
    # Additional check for path traversal patterns
    if '..' in str(output_dir):
        raise ValueError(
            f"SECURITY: Path traversal detected in output directory: {output_dir}"
        )
    
    return output_dir


def validate_subject_id(subject_id: Optional[str]) -> str:
    """Validate subject_id is present and valid for double-blind protocol."""
    if not subject_id:
        raise ValueError(
            "subject_id is REQUIRED for double-blind protocol. "
            "Provide --subject-id flag with a neutral identifier (e.g., SUBJECT_ALPHA)."
        )
    
    # Validate format (alphanumeric + underscores/hyphens, no spaces or special chars)
    clean_id = subject_id.replace("_", "").replace("-", "")
    if not clean_id.isalnum() or not subject_id[0].isalnum():
        raise ValueError(
            f"subject_id '{subject_id}' contains invalid characters. "
            "Use alphanumeric characters, underscores, or hyphens only. "
            "Must start with alphanumeric character."
        )
    
    return subject_id


def generate_summary_json(
    repo_url: str,
    repo_name: str,
    repo_full_name: str,
    branch: str,
    audit_date: str,
    subject_id: Optional[str],
    repo_path: Path,
    git_info: Dict,
    stats: Dict,
    evaluation: Dict,
    output_dir: Path,
    elapsed_seconds: float,
    workspace_root: Path,
    client_commit: str
) -> Dict:
    """Generate machine-readable summary.json in the required format"""
    
    # Validate subject_id (required for double-blind protocol)
    validated_subject_id = validate_subject_id(subject_id)
    
    findings = evaluation.get("findings", [])
    risk_score = compute_risk_score(findings, stats)
    verdict = determine_verdict(risk_score, findings)
    
    # Get engine version from single source of truth
    engine_version = get_engine_version(workspace_root)
    
    summary = {
        "repo_name": repo_name,
        "repo_full_name": repo_full_name,
        "repo_url": repo_url,
        "branch": branch,
        "subject_id": validated_subject_id,  # Validated - cannot be None
        "audit_date": audit_date,
        "verdict": verdict,
        "risk_score": risk_score,
        "metrics": {
            "num_tests": evaluation.get("test_count", 0),
            "num_failures": evaluation.get("test_failures", 0),
            "num_files": stats.get("file_count", 0),
            "loc_estimate": stats.get("loc_estimate", 0)
        },
        "findings": findings,
        "client_commit": client_commit,
        "engine_version": engine_version,  # Single source of truth at top level
        "git_info": {
            "commit_sha": git_info.get("commit_sha"),
            "branch": git_info.get("branch")
        },
        "engine_metadata": {
            "engine_version": engine_version,  # Same value, no hardcoded string
            "run_timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "elapsed_seconds": int(elapsed_seconds),
            "warnings": stats.get("warnings", []) + evaluation.get("warnings", [])
        }
    }
    
    # Write to file atomically
    summary_file = output_dir / "summary.json"
    atomic_json_write(summary, summary_file)
    
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run MergeProof Red-Flag Repo Audit on a client repository",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument(
        "--repo-url",
        required=True,
        help="Git URL of the client repository (e.g., git@github.com:ORG/REPO.git)"
    )
    parser.add_argument(
        "--branch",
        default="main",
        help="Branch or ref to audit (default: main)"
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        type=Path,
        help="Directory to write all audit artifacts"
    )
    parser.add_argument(
        "--subject-id",
        type=str,
        default=None,
        help="Neutral subject identifier for double-blind protocol (e.g., SUBJECT_ALPHA)"
    )
    parser.add_argument(
        "--keep-clone",
        action="store_true",
        help="Keep cloned repository after audit (default: remove)"
    )
    
    args = parser.parse_args()
    
    start_time = time.time()
    
    # Validate output directory path (prevent path traversal attacks)
    workspace_root = Path(__file__).parent.parent.resolve()
    try:
        validated_output_dir = validate_output_path(args.output_dir, workspace_root)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    
    # Extract repo name from URL
    repo_url = args.repo_url
    repo_name = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
    repo_full_name = repo_url.replace("git@github.com:", "").replace(".git", "").replace("https://github.com/", "")
    
    # Determine audit date
    audit_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Create temporary directory for cloning
    work_dir = Path(tempfile.gettempdir()) / "mergeproof_audit"
    work_dir.mkdir(parents=True, exist_ok=True)
    
    repo_path = None
    try:
        # Clone or update repository
        print(f"[MergeProof] Cloning repository: {repo_url}")
        repo_path = clone_or_update_repo(repo_url, args.branch, work_dir)
        
        # Capture client commit SHA (after repo is cleaned and prepared)
        client_commit = get_git_commit_sha(repo_path)
        print(f"[MergeProof] Client repo commit: {client_commit}")
        
        # Get git info
        print(f"[MergeProof] Collecting repository metadata...")
        git_info = get_git_info(repo_path, args.branch)
        
        # Collect stats
        print(f"[MergeProof] Collecting repository statistics...")
        stats = collect_repo_stats(repo_path)
        print(f"  Found {stats['file_count']} code files, ~{stats['loc_estimate']:,} LOC")
        
        # Run evaluation
        print(f"[MergeProof] Running MergeProof evaluation...")
        evaluation = run_mergeproof_evaluation(repo_path, stats)
        print(f"  Found {len(evaluation['findings'])} findings")
        
        # Calculate elapsed time
        elapsed_seconds = time.time() - start_time
        
        # Generate summary
        print(f"[MergeProof] Generating summary.json...")
        summary = generate_summary_json(
            repo_url=repo_url,
            repo_name=repo_name,
            repo_full_name=repo_full_name,
            branch=args.branch,
            audit_date=audit_date,
            subject_id=args.subject_id,
            repo_path=repo_path,
            git_info=git_info,
            stats=stats,
            evaluation=evaluation,
            output_dir=validated_output_dir,
            elapsed_seconds=elapsed_seconds,
            workspace_root=workspace_root,
            client_commit=client_commit
        )
        
        print(f"\n✅ Audit complete!")
        print(f"   Verdict: {summary['verdict']}")
        print(f"   Risk Score: {summary['risk_score']:.2f}")
        print(f"   Findings: {len(summary['findings'])}")
        print(f"   Summary: {validated_output_dir / 'summary.json'}")
        
        return 0
        
    except Exception as e:
        print(f"ERROR: Audit failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1
        
    finally:
        # Clean up cloned repository unless --keep-clone is specified
        if repo_path and repo_path.exists() and not args.keep_clone:
            try:
                print(f"[MergeProof] Cleaning up cloned repository...")
                shutil.rmtree(repo_path)
            except Exception as e:
                print(f"Warning: Failed to clean up {repo_path}: {e}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())

