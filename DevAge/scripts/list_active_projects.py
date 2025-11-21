#!/usr/bin/env python3
"""
List Active Projects from Portfolio Controller

Reads DevAge/monetization/config/PROJECTS.yaml and returns active projects.
Used by CI/Scientific Gate to scope testing and by agents to prioritize work.

Critical for zero-regression and high-EV focus.
"""
import argparse
import sys
from pathlib import Path
from typing import Dict, List

try:
    import yaml
except ImportError:
    print("❌ Error: PyYAML not installed. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


def load_projects(config_path: Path = Path("DevAge/monetization/config/PROJECTS.yaml")) -> Dict:
    """Load PROJECTS.yaml portfolio controller."""
    if not config_path.exists():
        print(f"❌ Error: Portfolio controller not found: {config_path}", file=sys.stderr)
        print(f"   Create it at: {config_path}", file=sys.stderr)
        sys.exit(1)
    
    with open(config_path, 'r') as f:
        data = yaml.safe_load(f)
    
    return data


def get_active_projects(projects_data: Dict) -> List[Dict]:
    """Return list of active projects (active: true)."""
    projects = projects_data.get("projects", [])
    return [p for p in projects if p.get("active", False)]


def get_project_by_id(projects_data: Dict, project_id: str) -> Dict:
    """Get project by ID."""
    projects = projects_data.get("projects", [])
    for p in projects:
        if p.get("id") == project_id:
            return p
    return None


def format_project_summary(project: Dict) -> str:
    """Format project as summary string."""
    return (
        f"{project.get('id', 'UNKNOWN')}: {project.get('name', 'Unnamed')} "
        f"(EV: {project.get('expected_value_score', 0):.2f}, "
        f"TtC: {project.get('time_to_cash_score', 0):.2f}, "
        f"Risk: {project.get('risk_score', 0):.2f})"
    )


def main():
    parser = argparse.ArgumentParser(
        description="List active projects from portfolio controller"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("DevAge/monetization/config/PROJECTS.yaml"),
        help="Path to PROJECTS.yaml"
    )
    parser.add_argument(
        "--format",
        choices=["list", "json", "ids", "summary"],
        default="summary",
        help="Output format"
    )
    parser.add_argument(
        "--project-id",
        help="Get specific project by ID"
    )
    parser.add_argument(
        "--eval-scripts-only",
        action="store_true",
        help="Only return projects with eval_script defined"
    )
    
    args = parser.parse_args()
    
    # Load projects
    projects_data = load_projects(args.config)
    
    # Get specific project
    if args.project_id:
        project = get_project_by_id(projects_data, args.project_id)
        if not project:
            print(f"❌ Project not found: {args.project_id}", file=sys.stderr)
            sys.exit(1)
        
        if args.format == "json":
            import json
            print(json.dumps(project, indent=2))
        else:
            print(format_project_summary(project))
        sys.exit(0)
    
    # Get active projects
    active_projects = get_active_projects(projects_data)
    
    # Filter by eval_script if requested
    if args.eval_scripts_only:
        active_projects = [p for p in active_projects if p.get("eval_script")]
    
    # Format output
    if args.format == "json":
        import json
        print(json.dumps(active_projects, indent=2))
    elif args.format == "ids":
        for p in active_projects:
            print(p.get("id"))
    elif args.format == "list":
        for p in active_projects:
            print(f"- {p.get('id')}: {p.get('name')}")
    else:  # summary
        print(f"Active Projects ({len(active_projects)}):")
        print()
        for p in sorted(active_projects, key=lambda x: x.get("expected_value_score", 0), reverse=True):
            print(f"  {format_project_summary(p)}")
        
        # Portfolio summary
        metadata = projects_data.get("portfolio_metadata", {})
        print()
        print(f"Portfolio Summary:")
        print(f"  Total Projects: {metadata.get('total_projects', 0)}")
        print(f"  Active Projects: {len(active_projects)}")
        print(f"  Total EV Score: {metadata.get('total_expected_value', 0):.2f}")
        print(f"  Cash Target: ${metadata.get('cash_target', 0):,}")
        print(f"  Primary Revenue: {metadata.get('primary_revenue_source', 'N/A')}")


if __name__ == "__main__":
    main()

