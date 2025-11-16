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
from .taa_logger import TAALogger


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

    COMPLIANCE_LIMIT = 5.0  # Guardrail: Code redundancy must be ≤ 5.0%

    def __init__(self, repo_path: str = ".", taa_logger: Optional[TAALogger] = None):
        """
        Initialize CodebasePrunerAgent.

        Args:
            repo_path: Repository root path (default: current directory)
            taa_logger: TAA Logger instance for metrics logging (optional, for testing)
        """
        self.repo_path = repo_path
        self.scanner = RedundancyScanner(repo_path)
        self.executor = RefactorExecutor(repo_path)
        # Allow dependency injection for testing
        self.analyzer = self.scanner  # For test mocking
        self.generator = self.executor  # For test mocking
        self.taa_logger = taa_logger or TAALogger()  # TAA integration

        print(f"[H62 Pruner] Initialized for repository: {repo_path}")
        print(f"[H62 Pruner] Compliance limit: {self.COMPLIANCE_LIMIT}% redundancy")
        print("[H62 Pruner] Tools loaded: RedundancyScanner, RefactorExecutor, TAALogger")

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

    def run_analysis_and_suggest(self, scope: str = "all_python_agents") -> Dict:
        """
        Guardrail-compliant analysis method for H62 testing.

        This method enforces the 5.0% redundancy compliance limit and generates
        autonomous refactoring suggestions when the limit is breached.

        Args:
            scope: Analysis scope (default: "all_python_agents")

        Returns:
            Dictionary with status ("BREACHED" or "COMPLIANT") and details
        """
        print(f"\n[H62 Pruner] Running guardrail analysis (scope: {scope})...")
        print(f"[H62 Pruner] Compliance limit: {self.COMPLIANCE_LIMIT}%")

        # Step 1: Analyze codebase for redundancy (statistical MLOps)
        # The analyzer will be mocked in tests but use real scanner in production
        try:
            # Mock-compatible interface
            if hasattr(self.analyzer, 'analyze_redundancy'):
                analysis_data = self.analyzer.analyze_redundancy(scope)
            else:
                # Fallback to real scanner
                redundancy_report = self.scanner.scan_for_duplicates()
                stats = self.scanner.report_statistics()
                analysis_data = {
                    'total_loc': stats.get('total_lines_scanned', 0),
                    'redundant_loc': stats.get('total_lines_identified', 0),
                    'redundancy_percent': stats.get('redundancy_percentage', 0.0),
                    'targets': [
                        f"{t['locations'][0]['path']}"
                        for t in redundancy_report[:2]
                    ] if redundancy_report else []
                }

            current_redundancy_percent = analysis_data.get('redundancy_percent', 0.0)

            print(f"[H62 Pruner] Current redundancy: {current_redundancy_percent:.1f}%")
            print(f"[H62 Pruner] Limit: {self.COMPLIANCE_LIMIT}%")

        except Exception as e:
            print(f"[H62 Pruner] Error during analysis: {e}")
            return {
                "status": "ERROR",
                "message": f"Analysis failed: {e}"
            }

        # Step 2: Check pruning guardrail
        if current_redundancy_percent < self.COMPLIANCE_LIMIT:
            print(f"[H62 Pruner] ✅ COMPLIANT: Redundancy below {self.COMPLIANCE_LIMIT}%")

            # Log to TAA system for MLOps analysis
            self.taa_logger.log_redundancy_check(
                redundancy_percent=current_redundancy_percent,
                status="COMPLIANT",
                metadata=analysis_data
            )

            return {
                "status": "COMPLIANT",
                "message": f"Redundancy is low (<{self.COMPLIANCE_LIMIT}%). No action required."
            }

        # Step 3: Generate pruning blueprint (autonomous action)
        print(f"[H62 Pruner] ⚠️  BREACH: Redundancy exceeds {self.COMPLIANCE_LIMIT}%")
        print(f"[H62 Pruner] Generating refactoring blueprint...")

        try:
            # Mock-compatible interface
            if hasattr(self.generator, 'generate_pruning_blueprint'):
                blueprint = self.generator.generate_pruning_blueprint(analysis_data)
            else:
                # Fallback to default blueprint
                blueprint = {
                    'summary': f"Goal: Reduce {current_redundancy_percent:.1f}% redundancy to below {self.COMPLIANCE_LIMIT}% (Production Blueprint).",
                    'targets': analysis_data.get('targets', [])
                }
        except Exception as e:
            print(f"[H62 Pruner] Error generating blueprint: {e}")
            blueprint = {
                'summary': f"Goal: Reduce {current_redundancy_percent:.1f}% redundancy (Error during blueprint generation).",
                'targets': []
            }

        # Step 4: Create GitHub Issue/PR details (delegation to Cursor/Copilot agents)
        issue_details = {
            "title": f"H62 Code Pruning: Reduce {current_redundancy_percent:.1f}% Redundancy",
            "body": (
                f"**MLOps Audit:** Redundancy is at {current_redundancy_percent:.1f}% (Limit: {self.COMPLIANCE_LIMIT}%).\n\n"
                f"**Blueprint:**\n{blueprint['summary']}\n\n"
                f"**Targets:** {', '.join(analysis_data.get('targets', []))}\n\n"
                f"**Action:** Delegated to Cursor/Copilot for PR creation."
            ),
            "redundancy_pct": current_redundancy_percent
        }

        print(f"[H62 Pruner] Blueprint created: {blueprint['summary']}")
        print(f"[H62 Pruner] Issue title: {issue_details['title']}")

        # Log to TAA system for MLOps analysis
        self.taa_logger.log_redundancy_check(
            redundancy_percent=current_redundancy_percent,
            status="BREACHED",
            metadata=analysis_data
        )

        return {
            "status": "BREACHED",
            "issue_details": issue_details
        }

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
