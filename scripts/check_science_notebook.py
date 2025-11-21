#!/usr/bin/env python3
"""
Check Science Notebook Sanity

Purpose: Validate that science notebook JSONL files exist and are parseable.

Usage:
    python3 scripts/check_science_notebook.py

Exit code:
    0 if all notebooks are valid
    1 if any notebook is invalid or missing directory
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECTS_PATH = BASE_DIR / "DevAge" / "monetization" / "PROJECTS.yaml"


def check_science_notebooks() -> int:
    """Check all science notebooks defined in PROJECTS.yaml."""
    if not PROJECTS_PATH.exists():
        print(f"⚠️  PROJECTS.yaml not found: {PROJECTS_PATH}", file=sys.stderr)
        return 1
    
    with open(PROJECTS_PATH, "r", encoding="utf-8") as f:
        projects_data = yaml.safe_load(f) or {}
    
    projects = projects_data.get("projects", [])
    
    if not projects:
        print("⚠️  No projects found in PROJECTS.yaml", file=sys.stderr)
        return 0  # Not an error, just no projects
    
    errors = 0
    
    for project in projects:
        project_id = project.get("id", "UNKNOWN")
        notebook_path_str = project.get("science_notebook")
        
        if not notebook_path_str:
            print(f"⚠️  Project {project_id} has no science_notebook path", file=sys.stderr)
            continue
        
        notebook_path = BASE_DIR / notebook_path_str
        
        # Check directory exists
        notebook_dir = notebook_path.parent
        if not notebook_dir.exists():
            print(f"❌ Project {project_id}: Science notebook directory missing: {notebook_dir}", file=sys.stderr)
            errors += 1
            continue
        
        # If file exists, check it's valid JSONL
        if notebook_path.exists():
            try:
                with open(notebook_path, "r", encoding="utf-8") as f:
                    lines = [line.strip() for line in f if line.strip()]
                    
                    if lines:
                        # Parse first few lines to validate JSON
                        for i, line in enumerate(lines[:3]):
                            try:
                                json.loads(line)
                            except json.JSONDecodeError as e:
                                print(
                                    f"❌ Project {project_id}: Invalid JSON at line {i+1} in {notebook_path}: {e}",
                                    file=sys.stderr,
                                )
                                errors += 1
                                break
                        else:
                            print(f"✅ Project {project_id}: Science notebook valid ({len(lines)} entries)")
                    else:
                        print(f"⚠️  Project {project_id}: Science notebook exists but is empty: {notebook_path}")
            except Exception as e:
                print(f"❌ Project {project_id}: Error reading science notebook {notebook_path}: {e}", file=sys.stderr)
                errors += 1
        else:
            print(f"⚠️  Project {project_id}: Science notebook file not yet created: {notebook_path}")
            # Not an error - file will be created on first run
    
    return errors


def main() -> int:
    print("=== CHECK SCIENCE NOTEBOOK SANITY ===\n")
    
    errors = check_science_notebooks()
    
    if errors > 0:
        print(f"\n❌ Found {errors} error(s)")
        return 1
    else:
        print("\n✅ All science notebooks valid")
        return 0


if __name__ == "__main__":
    sys.exit(main())

