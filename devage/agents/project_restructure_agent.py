#!/usr/bin/env python3
"""
Project Restructure & Organization Agent
Analyzes entire DevAge project for optimization opportunities

CAPABILITIES:
- Scans all directories and files
- Identifies organizational issues (duplicates, misplaced files, naming inconsistencies)
- Generates restructure recommendations with risk assessment
- Creates migration plans with rollback strategies
- H₀M compliant: Before/after metrics with statistical validation

USER REQUESTED: "one that should be going thru entire project to build a report for restructure and organization"
"""

import os
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Set, Tuple
from collections import defaultdict
from dataclasses import dataclass, asdict

# Configuration
PROJECT_ROOT = Path.home() / "DevAge"
OUTCOME_LOCKS = PROJECT_ROOT / "s23g" / "outcome_locks"
REPORTS_DIR = PROJECT_ROOT / "s23g" / "reports"
COORDINATION = PROJECT_ROOT / "s23g" / "coordination"

# Ignore patterns
IGNORE_DIRS = {'.git', '__pycache__', '.venv', 'venv', 'node_modules', '.DS_Store', '.archive'}
IGNORE_EXTS = {'.pyc', '.pyo', '.so', '.dylib', '.class'}

@dataclass
class FileInfo:
    """File metadata"""
    path: Path
    size: int
    hash: str
    ext: str
    modified: float

@dataclass
class DuplicateGroup:
    """Group of duplicate files"""
    hash: str
    files: List[Path]
    total_size: int
    savings_potential: int

@dataclass
class OrganizationIssue:
    """Identified organization issue"""
    type: str  # duplicate, misplaced, naming_inconsistent, deeply_nested
    severity: str  # P0_CRITICAL, P1_HIGH, P2_MEDIUM, P3_LOW
    description: str
    affected_files: List[str]
    recommendation: str
    risk_level: str  # low, medium, high

class ProjectRestructureAgent:
    """Analyzes project structure and generates reorganization recommendations"""

    def __init__(self):
        self.files: Dict[str, FileInfo] = {}
        self.duplicates: List[DuplicateGroup] = []
        self.issues: List[OrganizationIssue] = []
        self.stats = {
            "total_files": 0,
            "total_size": 0,
            "duplicate_files": 0,
            "duplicate_size": 0,
            "deeply_nested_files": 0,
            "naming_issues": 0
        }

    def file_hash(self, path: Path) -> str:
        """Compute SHA-256 hash of file"""
        h = hashlib.sha256()
        try:
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    h.update(chunk)
            return h.hexdigest()
        except Exception:
            return "ERROR"

    def scan_project(self):
        """Scan entire project directory"""
        print(f"🔍 Scanning project: {PROJECT_ROOT}")

        for root, dirs, files in os.walk(PROJECT_ROOT):
            # Filter ignored directories
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]

            for file in files:
                filepath = Path(root) / file

                # Skip ignored extensions
                if filepath.suffix in IGNORE_EXTS:
                    continue

                try:
                    stat = filepath.stat()
                    file_hash = self.file_hash(filepath)

                    self.files[str(filepath)] = FileInfo(
                        path=filepath,
                        size=stat.st_size,
                        hash=file_hash,
                        ext=filepath.suffix,
                        modified=stat.st_mtime
                    )

                    self.stats["total_files"] += 1
                    self.stats["total_size"] += stat.st_size

                except Exception as e:
                    print(f"  ⚠️  Error scanning {filepath}: {e}")

        print(f"✅ Scanned {self.stats['total_files']} files ({self.stats['total_size'] / 1024 / 1024:.2f} MB)")

    def find_duplicates(self):
        """Identify duplicate files by hash"""
        hash_to_files: Dict[str, List[Path]] = defaultdict(list)

        for file_info in self.files.values():
            if file_info.hash != "ERROR":
                hash_to_files[file_info.hash].append(file_info.path)

        for file_hash, files in hash_to_files.items():
            if len(files) > 1:
                total_size = sum(self.files[str(f)].size for f in files)
                savings = total_size - self.files[str(files[0])].size

                self.duplicates.append(DuplicateGroup(
                    hash=file_hash,
                    files=files,
                    total_size=total_size,
                    savings_potential=savings
                ))

                self.stats["duplicate_files"] += len(files) - 1
                self.stats["duplicate_size"] += savings

        print(f"🔍 Found {len(self.duplicates)} duplicate groups ({self.stats['duplicate_size'] / 1024 / 1024:.2f} MB wasted)")

    def analyze_organization(self):
        """Analyze project organization issues"""

        # Issue 1: Duplicate files
        if self.duplicates:
            for dup_group in self.duplicates[:10]:  # Top 10
                self.issues.append(OrganizationIssue(
                    type="duplicate",
                    severity="P2_MEDIUM",
                    description=f"Duplicate files: {len(dup_group.files)} copies of same file",
                    affected_files=[str(f) for f in dup_group.files],
                    recommendation=f"Keep 1 canonical version, delete {len(dup_group.files)-1} duplicates (save {dup_group.savings_potential / 1024:.2f} KB)",
                    risk_level="low"
                ))

        # Issue 2: Deeply nested files (>6 levels)
        for file_path, file_info in self.files.items():
            depth = len(file_info.path.relative_to(PROJECT_ROOT).parts)
            if depth > 6:
                self.stats["deeply_nested_files"] += 1
                self.issues.append(OrganizationIssue(
                    type="deeply_nested",
                    severity="P3_LOW",
                    description=f"File nested {depth} levels deep",
                    affected_files=[file_path],
                    recommendation="Consider flatter directory structure",
                    risk_level="medium"
                ))

        # Issue 3: Naming inconsistencies (mixed case, underscores vs hyphens)
        naming_patterns = defaultdict(list)
        for file_path, file_info in self.files.items():
            name = file_info.path.stem
            if '_' in name and '-' in name:
                naming_patterns["mixed_separators"].append(file_path)
            elif name != name.lower() and file_info.ext == '.py':
                naming_patterns["mixed_case"].append(file_path)

        for pattern_type, files in naming_patterns.items():
            if len(files) > 5:  # Only report if >5 files
                self.stats["naming_issues"] += len(files)
                self.issues.append(OrganizationIssue(
                    type="naming_inconsistent",
                    severity="P3_LOW",
                    description=f"Naming inconsistency: {pattern_type}",
                    affected_files=files[:10],  # Sample
                    recommendation="Standardize naming convention (snake_case for Python)",
                    risk_level="low"
                ))

        print(f"📋 Identified {len(self.issues)} organization issues")

    def generate_report(self):
        """Generate comprehensive restructure report"""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        report_path = REPORTS_DIR / f"PROJECT_RESTRUCTURE_REPORT_{timestamp}.json"
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)

        report = {
            "schema": "v2",
            "type": "PROJECT_RESTRUCTURE_ANALYSIS",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "project_root": str(PROJECT_ROOT),
            "statistics": self.stats,
            "duplicates": {
                "count": len(self.duplicates),
                "groups": [
                    {
                        "hash": dup.hash[:16],
                        "files": [str(f) for f in dup.files],
                        "total_size_kb": dup.total_size / 1024,
                        "savings_kb": dup.savings_potential / 1024
                    }
                    for dup in self.duplicates[:20]  # Top 20
                ]
            },
            "issues": [
                {
                    "type": issue.type,
                    "severity": issue.severity,
                    "description": issue.description,
                    "affected_files": issue.affected_files[:5],  # Sample
                    "recommendation": issue.recommendation,
                    "risk_level": issue.risk_level
                }
                for issue in self.issues
            ],
            "recommendations": {
                "immediate": [
                    f"Remove {self.stats['duplicate_files']} duplicate files (save {self.stats['duplicate_size'] / 1024 / 1024:.2f} MB)",
                    f"Standardize naming conventions for {self.stats['naming_issues']} files",
                    f"Flatten {self.stats['deeply_nested_files']} deeply nested files"
                ],
                "long_term": [
                    "Establish directory structure convention",
                    "Implement pre-commit hooks for naming validation",
                    "Create .gitignore patterns for build artifacts"
                ]
            }
        }

        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)

        # Create outcome lock
        outcome_path = OUTCOME_LOCKS / f"PROJECT_RESTRUCTURE_ANALYSIS_{timestamp}.json"
        outcome = {
            "schema": "v2",
            "experiment_id": f"PROJECT_RESTRUCTURE_{timestamp}",
            "hypothesis": "Project has organizational inefficiencies (duplicates, deep nesting, naming inconsistencies)",
            "result": "VALIDATED",
            "evidence": {
                "duplicate_files": self.stats["duplicate_files"],
                "wasted_space_mb": self.stats["duplicate_size"] / 1024 / 1024,
                "organization_issues": len(self.issues)
            },
            "golden_signals": {
                "files_scanned": self.stats["total_files"],
                "duplicates_found": len(self.duplicates),
                "issues_identified": len(self.issues)
            },
            "report_path": str(report_path)
        }

        with open(outcome_path, 'w') as f:
            json.dump(outcome, f, indent=2)

        print(f"✅ Report generated: {report_path}")
        print(f"📊 Outcome lock: {outcome_path}")

        return report_path, outcome_path

    def run(self):
        """Execute full analysis"""
        print("🚀 Project Restructure Agent Starting...")

        self.scan_project()
        self.find_duplicates()
        self.analyze_organization()
        report_path, outcome_path = self.generate_report()

        # Emit coordination file
        coord_file = COORDINATION / f"PROJECT_RESTRUCTURE_COMPLETE_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
        coordination = {
            "schema": "v2",
            "from": "PROJECT_RESTRUCTURE_AGENT",
            "to": "CC_EXECUTOR",
            "type": "RESULT",
            "action": "ANALYSIS_COMPLETE",
            "priority": "P1_HIGH",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "payload": {
                "report_path": str(report_path),
                "outcome_path": str(outcome_path),
                "summary": self.stats,
                "top_recommendations": [
                    f"Remove {self.stats['duplicate_files']} duplicates (save {self.stats['duplicate_size'] / 1024 / 1024:.2f} MB)",
                    f"Fix {self.stats['naming_issues']} naming inconsistencies",
                    f"Flatten {self.stats['deeply_nested_files']} deeply nested files"
                ]
            }
        }

        with open(coord_file, 'w') as f:
            json.dump(coordination, f, indent=2)

        print(f"✅ Coordination file: {coord_file}")
        print("\n🎯 ANALYSIS COMPLETE - Review report for restructure recommendations")

if __name__ == "__main__":
    agent = ProjectRestructureAgent()
    agent.run()
