#!/usr/bin/env python3
"""
List Active Projects - MergeProof CLI Tool

Lists all active projects/prospects that MergeProof can audit.
Useful for debugging and monitoring which prospects are being tracked.

Usage:
    python3 scripts/list_active_projects.py
    python3 scripts/list_active_projects.py --format json
    python3 scripts/list_active_projects.py --filter tier1
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime


class ProjectLister:
    """Lists active projects for MergeProof audits."""

    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.leads_file = self.project_root / "DevAge" / "monetization" / "leads_v1.csv"
        self.experiments_file = self.project_root / "DevAge" / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"

    def list_projects(self, format_type: str = "table", filter_tier: str = None) -> List[Dict[str, Any]]:
        """
        List all active projects/prospects.

        Args:
            format_type: Output format (table, json, csv)
            filter_tier: Filter by subscription tier (tier1, tier2, tier3, pending)

        Returns:
            List of project dictionaries
        """
        projects = []

        # Load leads as potential projects
        if self.leads_file.exists():
            try:
                with open(self.leads_file, 'r') as f:
                    lines = f.readlines()
                    if len(lines) > 1:  # Skip header
                        for idx, line in enumerate(lines[1:], 1):
                            parts = [p.strip() for p in line.strip().split(',')]
                            # CSV format: email,name,company,title,company_size,industry,linkedin_url,last_updated,qualification_status
                            if len(parts) >= 4:
                                project = {
                                    "id": f"lead_{idx:03d}",
                                    "email": parts[0] if len(parts) > 0 else "unknown@example.com",
                                    "name": parts[1] if len(parts) > 1 else "Unknown",
                                    "company": parts[2] if len(parts) > 2 else "Unknown",
                                    "title": parts[3] if len(parts) > 3 else "Unknown",
                                    "company_size": parts[4] if len(parts) > 4 else "Unknown",
                                    "industry": parts[5] if len(parts) > 5 else "Unknown",
                                    "status": "prospect",
                                    "tier": "pending",
                                    "qualification_status": parts[8] if len(parts) > 8 else "pending",
                                    "created_at": datetime.now().isoformat(),
                                }
                                projects.append(project)
            except Exception as e:
                print(f"Error reading leads file: {e}", file=sys.stderr)

        # Filter if requested
        if filter_tier:
            projects = [p for p in projects if p.get("tier") == filter_tier]

        return projects

    def format_output(self, projects: List[Dict[str, Any]], format_type: str = "table") -> str:
        """
        Format projects for output.

        Args:
            projects: List of projects
            format_type: Output format

        Returns:
            Formatted output string
        """
        if format_type == "json":
            return json.dumps(projects, indent=2)
        elif format_type == "csv":
            return self._format_csv(projects)
        else:  # table
            return self._format_table(projects)

    def _format_table(self, projects: List[Dict[str, Any]]) -> str:
        """Format as ASCII table."""
        lines = []
        lines.append("=" * 120)
        lines.append(
            f"{'ID':<15} {'Name':<25} {'Title':<20} {'Company':<25} {'Email':<30} {'Status':<10} {'Tier':<10}"
        )
        lines.append("-" * 120)

        for p in projects:
            lines.append(
                f"{p['id']:<15} {p['name']:<25} {p['title']:<20} {p['company']:<25} "
                f"{p['email']:<30} {p['status']:<10} {p['tier']:<10}"
            )

        lines.append("=" * 120)
        lines.append(f"Total: {len(projects)} prospects")
        return "\n".join(lines)

    def _format_csv(self, projects: List[Dict[str, Any]]) -> str:
        """Format as CSV."""
        lines = ["id,name,title,company,email,status,tier,created_at"]
        for p in projects:
            lines.append(
                f"{p['id']},{p['name']},{p['title']},{p['company']},{p['email']},"
                f"{p['status']},{p['tier']},{p['created_at']}"
            )
        return "\n".join(lines)

    def run(self, format_type: str = "table", filter_tier: str = None) -> int:
        """
        Run the lister.

        Args:
            format_type: Output format
            filter_tier: Filter by tier

        Returns:
            Exit code
        """
        try:
            projects = self.list_projects(format_type=format_type, filter_tier=filter_tier)

            if not projects:
                print("No active prospects found.", file=sys.stderr)
                return 1

            output = self.format_output(projects, format_type=format_type)
            print(output)
            return 0

        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="List active prospects for MergeProof outreach"
    )
    parser.add_argument(
        "--format",
        choices=["table", "json", "csv"],
        default="table",
        help="Output format",
    )
    parser.add_argument(
        "--filter",
        choices=["tier1", "tier2", "tier3", "pending"],
        help="Filter by subscription tier",
    )

    args = parser.parse_args()

    lister = ProjectLister()
    return lister.run(format_type=args.format, filter_tier=args.filter)


if __name__ == "__main__":
    sys.exit(main())
