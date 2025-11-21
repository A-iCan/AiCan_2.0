#!/usr/bin/env python3
"""
generate_external_audits.py

Generate 5 External Audit Snippets using offline_scientific_gate.py on target repos.

Per GG directive: CU4 to generate Loss Function Analysis snippets for credibility-first outreach.

Usage:
    python3 scripts/generate_external_audits.py --leads leads_v1.csv --limit 5
    python3 scripts/generate_external_audits.py --repo-url https://github.com/company/repo
"""

import argparse
import csv
import subprocess
import sys
from pathlib import Path
from typing import List, Dict, Optional

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
OUTPUT_DIR = ROOT / "DevAge" / "mergeproof_sales" / "audit_snippets"


def load_leads(leads_file: Path) -> List[Dict[str, str]]:
    """Load leads from CSV file."""
    leads = []
    with open(leads_file) as f:
        reader = csv.DictReader(f)
        for row in reader:
            leads.append(row)
    return leads


def generate_audit_snippet(repo_url: str, company_name: str, output_file: Path) -> bool:
    """Generate audit snippet for a single repository."""
    print(f"\n📊 Generating audit for: {company_name}")
    print(f"   Repo: {repo_url}")
    
    # Run offline_scientific_gate.py on external repo
    cmd = [
        sys.executable,
        str(SCRIPTS_DIR / "offline_scientific_gate.py"),
        "--target-repo", repo_url,
        "--skip-tests",  # Skip tests for external repos (they may not have our test suite)
        "--limit", "1",  # Just analyze the repo, not PRs
        "--verbose",
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600,  # 10 minute timeout
        )
        
        # Extract Loss Function Analysis from output
        # For now, save full output (we can parse it later)
        snippet = f"""## MergeProof Loss Function Analysis

**Target Repo:** {repo_url}
**Company:** {company_name}
**Analysis Date:** {subprocess.check_output(['date', '-u', '+%Y-%m-%d'], text=True).strip()}
**Pruner Version:** offline_scientific_gate.py

### Analysis Output

```
{result.stdout}
```

### Summary

{_extract_summary(result.stdout)}

---
"""
        
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w') as f:
            f.write(snippet)
        
        print(f"✅ Audit snippet saved to: {output_file}")
        return True
        
    except subprocess.TimeoutExpired:
        print(f"❌ Audit generation timed out for {repo_url}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"❌ Error generating audit: {e}", file=sys.stderr)
        return False


def _extract_summary(output: str) -> str:
    """Extract summary from pruner output."""
    # Look for key indicators in output
    if "P0" in output or "regression" in output.lower():
        return "P0 regressions detected - immediate attention required"
    elif "P1" in output:
        return "P1 issues identified - high priority fixes recommended"
    elif "KEEP" in output:
        return "Repository in good state - KEEP decisions"
    else:
        return "Analysis complete - review output for details"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate external audit snippets for credibility-first outreach."
    )
    parser.add_argument(
        "--leads",
        type=str,
        help="Path to leads CSV file (must have repo_url column)",
    )
    parser.add_argument(
        "--repo-url",
        type=str,
        help="Single repository URL to analyze (alternative to --leads)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Maximum number of audits to generate (default: 5)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=str(OUTPUT_DIR),
        help="Output directory for audit snippets (default: DevAge/mergeproof_sales/audit_snippets)",
    )
    
    args = parser.parse_args()
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    repos_to_analyze = []
    
    if args.repo_url:
        # Single repo analysis
        repos_to_analyze.append({
            "repo_url": args.repo_url,
            "company": "Unknown",
        })
    elif args.leads:
        # Load from leads file
        leads_file = Path(args.leads)
        if not leads_file.exists():
            print(f"❌ Leads file not found: {leads_file}", file=sys.stderr)
            sys.exit(1)
        
        leads = load_leads(leads_file)
        
        # Filter leads with repo_url
        for lead in leads[:args.limit]:
            repo_url = lead.get("repo_url") or lead.get("github_repo") or lead.get("repository_url")
            if repo_url:
                repos_to_analyze.append({
                    "repo_url": repo_url,
                    "company": lead.get("company", "Unknown"),
                    "lead": lead,
                })
            else:
                print(f"⚠️  Lead {lead.get('company', 'Unknown')} missing repo_url - skipping")
        
        if not repos_to_analyze:
            print("❌ No leads with repo_url found in CSV file", file=sys.stderr)
            print("   Add 'repo_url' column with GitHub repository URLs", file=sys.stderr)
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)
    
    print(f"📋 Generating {len(repos_to_analyze)} audit snippet(s)...")
    print()
    
    successful = 0
    for i, repo_info in enumerate(repos_to_analyze, 1):
        repo_url = repo_info["repo_url"]
        company = repo_info["company"]
        
        # Create output filename
        company_safe = "".join(c for c in company if c.isalnum() or c in (' ', '-', '_')).strip()
        company_safe = company_safe.replace(' ', '_').lower()
        output_file = output_dir / f"{company_safe}_audit_{i:02d}.md"
        
        if generate_audit_snippet(repo_url, company, output_file):
            successful += 1
    
    print()
    print(f"✅ Generated {successful}/{len(repos_to_analyze)} audit snippets")
    print(f"   Output directory: {output_dir}")
    
    if successful == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()

