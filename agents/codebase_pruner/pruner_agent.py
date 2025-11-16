"""
CodebasePrunerAgent (H62): Efficiency Engine for Monetization.

Orchestrates the refactoring process to eliminate code redundancy,
reducing CI/CD costs and maximizing Claude Code session efficiency.

This agent follows the KASD framework:
- KNOW: Understand current codebase redundancy (scan)
- ASSESS: Evaluate cost/time savings and risk (analyze)
- STRATEGIZE: Prioritize high-value refactoring targets (plan)
- DELEGATE: Execute autonomous refactoring (PR creation)

Architecture inspired by:
- Meta's dead code removal at scale
- Cursor IDE's Composer mode for multi-file refactoring
- Academic research on AST-based clone detection
- SOP v25.1 F²S² principles (Fast, Safe, Simple, Scalable)
"""

import os
from pathlib import Path
from typing import Optional, Dict, List
from .tools.redundancy_scanner import RedundancyScanner
from .tools.refactor_executor import RefactorExecutor


class CodebasePrunerAgent:
    """
    H62 CodebasePrunerAgent: The efficiency engine for monetization.

    Autonomous workflow:
    1. Scan codebase for redundancy using AST-based detection
    2. Calculate statistical impact (H0M framework)
    3. Generate refactoring plan (KIO decision framework)
    4. Execute multi-file refactoring (Cursor Composer pattern)
    5. Create PR for human review and validation
    """

    def __init__(self, repo_path: str = "."):
        """
        Initialize CodebasePrunerAgent.

        Args:
            repo_path: Repository root path (default: current directory)
        """
        self.repo_path = repo_path
        self.scanner = RedundancyScanner(repo_path)
        self.executor = RefactorExecutor(repo_path)

        print(f"[H62 Pruner] Initialized for repository: {repo_path}")
        print("[H62 Pruner] Tools loaded: RedundancyScanner, RefactorExecutor")

    def run_pruning_workflow(
        self,
        scope: str = "all",
        min_lines: int = 6,
        auto_pr: bool = False
    ) -> Dict:
        """
        Orchestrate the complete pruning workflow.

        This is the primary H62 monetization flow that:
        - Discovers redundancy (statistical analysis)
        - Validates impact (H0M framework)
        - Executes refactoring (autonomous or manual)

        Args:
            scope: Scan scope ("all", "src", "agents", etc.)
            min_lines: Minimum lines for clone detection (default: 6)
            auto_pr: Automatically create PR if True (default: False for safety)

        Returns:
            Workflow result with statistics and PR metadata
        """
        print(f"\n{'='*70}")
        print(f"[H62 Pruner] Starting Efficiency Workflow")
        print(f"{'='*70}")
        print(f"Scope: {scope}")
        print(f"Min lines: {min_lines}")
        print(f"Auto-PR: {auto_pr}")
        print()

        # Phase 1: KNOW - Scan for redundancy
        print("[H62 Pruner] Phase 1: KNOW - Scanning codebase...")
        redundancy_report = self.scanner.scan_for_duplicates(min_lines=min_lines)

        if not redundancy_report:
            print("\n[H62 Pruner] ✅ Workflow END: Codebase is clean!")
            print("[H62 Pruner] No high-value redundancy found.")
            return {
                "status": "CLEAN",
                "message": "No redundancy targets identified",
                "stats": self.scanner.report_statistics()
            }

        # Phase 2: ASSESS - Calculate impact
        print("\n[H62 Pruner] Phase 2: ASSESS - Evaluating impact...")
        stats = self.scanner.report_statistics()

        # Apply KIO decision framework
        npp_score = self._calculate_npp_score(stats)
        decision = self._apply_kio_framework(npp_score)

        print(f"\n[H62 Pruner] KIO Decision Framework:")
        print(f"  NPP Score: {npp_score:.2f}")
        print(f"  Decision: {decision}")

        # Phase 3: STRATEGIZE - Plan refactoring
        print("\n[H62 Pruner] Phase 3: STRATEGIZE - Planning refactoring...")
        print(f"  Clone groups: {stats['clone_groups_found']}")
        print(f"  Duplicate lines: {stats['total_lines_identified']}")
        print(f"  Redundancy: {stats['redundancy_percentage']}%")
        print(f"  CI savings: {stats['estimated_ci_cost_reduction']}")

        # Phase 4: DELEGATE - Execute refactoring
        if auto_pr and decision == "KEEP":
            print("\n[H62 Pruner] Phase 4: DELEGATE - Creating autonomous refactor PR...")
            pr_result = self.executor.open_refactor_pr(
                redundancy_report,
                self.repo_path,
                stats
            )

            print(f"\n[H62 Pruner] ✅ Workflow COMPLETE: PR created!")
            print(f"  PR URL: {pr_result['url']}")
            print(f"  Files modified: {pr_result['files_modified']}")
            print(f"  Lines saved: {pr_result['lines_saved']}")

            return {
                "status": "PR_CREATED",
                "message": "Autonomous refactor PR created for human review",
                "pr_url": pr_result['url'],
                "pr_title": pr_result['title'],
                "estimated_savings": pr_result['cost_reduction_estimate'],
                "stats": stats,
                "targets": [
                    {
                        'id': t['clone_id'],
                        'type': t['clone_type'],
                        'instances': t['instances'],
                        'lines': t['total_duplicate_lines']
                    }
                    for t in redundancy_report[:10]  # Top 10
                ]
            }
        else:
            print("\n[H62 Pruner] ⚠️  Workflow PAUSED: Manual review required")
            print(f"  Reason: auto_pr={auto_pr}, decision={decision}")
            print(f"  To proceed: Set auto_pr=True and ensure NPP ≥ 0.70")

            return {
                "status": "REVIEW_REQUIRED",
                "message": f"Manual review required (decision: {decision})",
                "estimated_savings": stats['estimated_ci_cost_reduction'],
                "stats": stats,
                "targets": [
                    {
                        'id': t['clone_id'],
                        'type': t['clone_type'],
                        'instances': t['instances'],
                        'lines': t['total_duplicate_lines'],
                        'suggestion': t['refactor_suggestion']
                    }
                    for t in redundancy_report[:10]  # Top 10
                ],
                "recommendation": self._generate_recommendation(stats, npp_score)
            }

    def _calculate_npp_score(self, stats: Dict) -> float:
        """
        Calculate NPP (Net Positive Performance) score for KIO framework.

        NPP Formula:
        - Base score: redundancy_percentage / 20 (max 0.50 for 10% redundancy)
        - Clone density bonus: (clone_groups / files_scanned) * 0.30
        - Impact bonus: min(lines_saved / 1000, 0.20)

        Returns:
            NPP score between 0.0 and 1.0
        """
        redundancy_pct = stats.get('redundancy_percentage', 0)
        clone_groups = stats.get('clone_groups_found', 0)
        files_scanned = max(stats.get('files_scanned', 1), 1)  # Avoid division by zero
        lines_saved = stats.get('total_lines_identified', 0)

        # Base score from redundancy percentage
        base_score = min(redundancy_pct / 20, 0.50)

        # Clone density (how concentrated the redundancy is)
        clone_density = (clone_groups / files_scanned) * 0.30

        # Impact score (how many lines we can save)
        impact_score = min(lines_saved / 1000, 0.20)

        npp = base_score + clone_density + impact_score

        return min(npp, 1.0)  # Cap at 1.0

    def _apply_kio_framework(self, npp_score: float) -> str:
        """
        Apply KIO decision framework based on NPP score.

        - NPP ≥ 0.70: KEEP (deploy, strengthen)
        - NPP 0.40-0.69: INTEGRATE (adapt, test)
        - NPP < 0.40: OMIT (prune, archive)

        Returns:
            Decision: "KEEP", "INTEGRATE", or "OMIT"
        """
        if npp_score >= 0.70:
            return "KEEP"
        elif npp_score >= 0.40:
            return "INTEGRATE"
        else:
            return "OMIT"

    def _generate_recommendation(self, stats: Dict, npp_score: float) -> str:
        """Generate actionable recommendation based on analysis."""
        if npp_score >= 0.70:
            return (
                "HIGH VALUE: Redundancy is concentrated and impactful. "
                "Recommend immediate refactoring with auto-PR enabled."
            )
        elif npp_score >= 0.40:
            return (
                "MEDIUM VALUE: Redundancy exists but requires careful review. "
                "Recommend manual refactoring of top targets first."
            )
        else:
            return (
                "LOW VALUE: Redundancy is minimal or dispersed. "
                "Consider refactoring only if specific pain points exist."
            )

    def generate_report(self) -> Dict:
        """
        Generate comprehensive redundancy report for analysis.

        Returns:
            Full report with statistics and recommendations
        """
        print("\n[H62 Pruner] Generating comprehensive report...")

        redundancy_report = self.scanner.scan_for_duplicates()
        stats = self.scanner.report_statistics()
        npp_score = self._calculate_npp_score(stats)
        decision = self._apply_kio_framework(npp_score)

        report = {
            'timestamp': Path(self.repo_path).stat().st_mtime,
            'repository': self.repo_path,
            'statistics': stats,
            'npp_score': round(npp_score, 3),
            'kio_decision': decision,
            'recommendation': self._generate_recommendation(stats, npp_score),
            'top_targets': [
                {
                    'clone_id': t['clone_id'],
                    'type': t['clone_type'],
                    'instances': t['instances'],
                    'lines': t['total_duplicate_lines'],
                    'locations': [loc['path'] for loc in t['locations']],
                    'suggestion': t['refactor_suggestion']
                }
                for t in redundancy_report[:5]  # Top 5
            ]
        }

        print(f"[H62 Pruner] Report generated: {len(report['top_targets'])} top targets")
        return report


# Self-test and CLI execution
if __name__ == "__main__":
    print("\n" + "="*70)
    print("H62 CodebasePrunerAgent - Self-Test")
    print("="*70 + "\n")

    # Initialize agent
    agent = CodebasePrunerAgent()

    # Run workflow (without auto-PR for safety)
    result = agent.run_pruning_workflow(scope="all", min_lines=6, auto_pr=False)

    # Display results
    print("\n" + "="*70)
    print("Self-Test Results")
    print("="*70)
    print(f"Status: {result['status']}")
    print(f"Message: {result['message']}")

    if result.get('stats'):
        stats = result['stats']
        print(f"\nStatistics:")
        print(f"  Files: {stats['files_scanned']}")
        print(f"  Redundancy: {stats['redundancy_percentage']}%")
        print(f"  Savings: {stats['estimated_ci_cost_reduction']}")

    if result.get('targets'):
        print(f"\nTop Targets: {len(result['targets'])}")
        for i, target in enumerate(result['targets'][:3], 1):
            print(f"  {i}. {target['id']}: {target['lines']} lines across {target['instances']} instances")

    print("\n--- [H62 Self-Test Complete] ---\n")
