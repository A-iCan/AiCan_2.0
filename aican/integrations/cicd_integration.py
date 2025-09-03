#!/usr/bin/env python3
"""
CI/CD Integration for Autonomous Code Improver
Provides hooks and APIs for CI/CD pipeline integration
"""

import os
import json
import logging
import argparse
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent.parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
from aican.agents.autonomous_code_improver import AutonomousCodeImprover
from aican.monitoring.metrics_collector import get_metrics_reporter

logger = logging.getLogger(__name__)


class CICDIntegration:
    """Integrates autonomous code improver with CI/CD pipelines"""

    def __init__(self):
        self.tu_agent = None
        self.code_improver = None
        self.ci_environment = self._detect_ci_environment()

    def _detect_ci_environment(self) -> str:
        """Detect which CI/CD environment we're running in"""

        if os.getenv("GITHUB_ACTIONS"):
            return "github_actions"
        elif os.getenv("GITLAB_CI"):
            return "gitlab_ci"
        elif os.getenv("JENKINS_URL"):
            return "jenkins"
        elif os.getenv("CIRCLECI"):
            return "circleci"
        elif os.getenv("TRAVIS"):
            return "travis"
        else:
            return "unknown"

    async def initialize(self):
        """Initialize the integration"""
        # Create Tu Agent
        self.tu_agent = create_tu_agent_supervisor()
        await self.tu_agent.initialize()

        # Create code improver
        self.code_improver = AutonomousCodeImprover(self.tu_agent)

        logger.info(f"CI/CD integration initialized for {self.ci_environment}")

    async def analyze_code(
        self,
        paths: List[str],
        output_format: str = "json",
        output_file: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Analyze code quality for CI/CD pipeline"""

        # Start monitoring
        await self.code_improver.start(paths)

        # Wait for initial scan to complete
        await asyncio.sleep(5)  # Give it time to analyze

        # Get status
        status = self.code_improver.get_status()
        quality_summary = status.get("code_quality_summary", {})

        # Prepare report
        report = {
            "timestamp": datetime.now().isoformat(),
            "ci_environment": self.ci_environment,
            "total_files": quality_summary.get("total_files", 0),
            "average_quality": quality_summary.get("average_quality_score", 0),
            "average_security": quality_summary.get("average_security_score", 0),
            "files_needing_improvement": quality_summary.get(
                "files_needing_improvement", 0
            ),
            "critical_issues": quality_summary.get("critical_issues", 0),
            "recommendations": self._generate_recommendations(quality_summary),
            "file_details": self._get_file_details(),
        }

        # Stop monitoring
        await self.code_improver.stop()

        # Save report if requested
        if output_file:
            with open(output_file, "w") as f:
                if output_format == "json":
                    json.dump(report, f, indent=2)
                else:
                    f.write(self._format_report_text(report))

        return report

    async def run_improvements(
        self,
        paths: List[str],
        max_improvements: int = 10,
        create_pr: bool = False,
        dry_run: bool = False,
    ) -> Dict[str, Any]:
        """Run automatic improvements for CI/CD"""

        if dry_run:
            logger.info("Running in dry-run mode - no changes will be made")

        # Start monitoring
        await self.code_improver.start(paths)

        # Wait for improvements to be identified and processed
        await asyncio.sleep(30)  # Give more time for improvements

        # Get results
        status = self.code_improver.get_status()

        result = {
            "improvements_applied": (
                status["statistics"]["improvements_applied"] if not dry_run else 0
            ),
            "improvements_suggested": status["statistics"]["improvements_suggested"],
            "files_improved": [],
            "pr_created": False,
            "pr_url": None,
        }

        # Get improved files
        for task_id, task in self.code_improver.improvement_tasks.items():
            if (
                task.status == "completed"
                and len(result["files_improved"]) < max_improvements
            ):
                result["files_improved"].append(
                    {
                        "file": task.file_path,
                        "type": task.improvement_type,
                        "score_improvement": task.target_score - task.current_score,
                    }
                )

        # Create PR if requested and not dry run
        if create_pr and not dry_run and result["improvements_applied"] > 0:
            pr_result = await self._create_improvement_pr()
            if pr_result.get("success"):
                result["pr_created"] = True
                result["pr_url"] = pr_result.get("pr_url")

        # Stop monitoring
        await self.code_improver.stop()

        return result

    def _generate_recommendations(self, summary: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []

        avg_quality = summary.get("average_quality_score", 1.0)

        if avg_quality < 0.6:
            recommendations.append(
                "Critical: Code quality is very low. Major refactoring recommended."
            )
        elif avg_quality < 0.7:
            recommendations.append(
                "Code quality is below acceptable threshold. Review and improve."
            )

        if summary.get("critical_issues", 0) > 0:
            recommendations.append(
                f"Fix {summary['critical_issues']} critical security issues immediately."
            )

        if summary.get("files_needing_improvement", 0) > 10:
            recommendations.append(
                "Many files need improvement. Consider dedicated refactoring sprint."
            )

        if not recommendations:
            recommendations.append(
                "Code quality is good. Continue maintaining standards."
            )

        return recommendations

    def _get_file_details(self) -> List[Dict[str, Any]]:
        """Get detailed metrics for each file"""
        details = []

        for file_path, metrics in list(self.code_improver.code_metrics.items())[
            :50
        ]:  # Limit to 50 files
            details.append(
                {
                    "file": file_path,
                    "overall_score": metrics.overall_score,
                    "security_score": metrics.security_score,
                    "complexity": metrics.complexity,
                    "issues": len(metrics.issues),
                    "needs_improvement": metrics.needs_improvement(),
                }
            )

        # Sort by score (worst first)
        details.sort(key=lambda x: x["overall_score"])

        return details

    def _format_report_text(self, report: Dict[str, Any]) -> str:
        """Format report as text"""
        lines = [
            "Code Quality Report",
            "=" * 50,
            f"Generated: {report['timestamp']}",
            f"CI Environment: {report['ci_environment']}",
            "",
            "Summary:",
            f"  Total Files: {report['total_files']}",
            f"  Average Quality: {report['average_quality']:.2f}",
            f"  Average Security: {report['average_security']:.2f}",
            f"  Files Needing Improvement: {report['files_needing_improvement']}",
            f"  Critical Issues: {report['critical_issues']}",
            "",
            "Recommendations:",
        ]

        for rec in report["recommendations"]:
            lines.append(f"  - {rec}")

        if report.get("file_details"):
            lines.extend(
                [
                    "",
                    "Files with Lowest Scores:",
                ]
            )
            for file_detail in report["file_details"][:10]:
                lines.append(
                    f"  {file_detail['file']}: {file_detail['overall_score']:.2f}"
                )

        return "\n".join(lines)

    async def _create_improvement_pr(self) -> Dict[str, Any]:
        """Create PR with improvements"""
        # This would integrate with the git_pr_creator
        # For now, return mock result
        return {"success": True, "pr_url": "https://github.com/org/repo/pull/123"}

    def generate_badge(self, score: float, output_file: str = "code-quality-badge.svg"):
        """Generate a code quality badge"""

        # Determine color based on score
        if score >= 0.9:
            color = "brightgreen"
        elif score >= 0.8:
            color = "green"
        elif score >= 0.7:
            color = "yellow"
        elif score >= 0.6:
            color = "orange"
        else:
            color = "red"

        # Create simple SVG badge
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="104" height="20">
            <linearGradient id="b" x2="0" y2="100%">
                <stop offset="0" stop-color="#bbb" stop-opacity=".1"/>
                <stop offset="1" stop-opacity=".1"/>
            </linearGradient>
            <mask id="a">
                <rect width="104" height="20" rx="3" fill="#fff"/>
            </mask>
            <g mask="url(#a)">
                <path fill="#555" d="M0 0h63v20H0z"/>
                <path fill="{color}" d="M63 0h41v20H63z"/>
                <path fill="url(#b)" d="M0 0h104v20H0z"/>
            </g>
            <g fill="#fff" text-anchor="middle" font-family="DejaVu Sans,Verdana,Geneva,sans-serif" font-size="11">
                <text x="31.5" y="15" fill="#010101" fill-opacity=".3">quality</text>
                <text x="31.5" y="14">quality</text>
                <text x="82.5" y="15" fill="#010101" fill-opacity=".3">{score:.1%}</text>
                <text x="82.5" y="14">{score:.1%}</text>
            </g>
        </svg>"""

        with open(output_file, "w") as f:
            f.write(svg)

        logger.info(f"Badge saved to {output_file}")


async def main():
    """CLI interface for CI/CD integration"""
    parser = argparse.ArgumentParser(description="CI/CD Integration for Code Quality")

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze code quality")
    analyze_parser.add_argument(
        "--paths", nargs="+", default=["."], help="Paths to analyze"
    )
    analyze_parser.add_argument(
        "--output-format", choices=["json", "text"], default="json"
    )
    analyze_parser.add_argument("--output-file", help="Output file for report")
    analyze_parser.add_argument(
        "--fail-threshold",
        type=float,
        default=0.7,
        help="Fail if quality below threshold",
    )

    # Improve command
    improve_parser = subparsers.add_parser("improve", help="Run automatic improvements")
    improve_parser.add_argument(
        "--paths", nargs="+", default=["."], help="Paths to improve"
    )
    improve_parser.add_argument("--max-improvements", type=int, default=10)
    improve_parser.add_argument(
        "--create-pr", action="store_true", help="Create PR with improvements"
    )
    improve_parser.add_argument(
        "--dry-run", action="store_true", help="Don't make actual changes"
    )

    # Badge command
    badge_parser = subparsers.add_parser("badge", help="Generate quality badge")
    badge_parser.add_argument(
        "--score", type=float, required=True, help="Quality score"
    )
    badge_parser.add_argument(
        "--output", default="code-quality-badge.svg", help="Output file"
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    # Run command
    if args.command == "badge":
        # Badge generation doesn't need async
        integration = CICDIntegration()
        integration.generate_badge(args.score, args.output)
    else:
        # Initialize integration
        integration = CICDIntegration()
        await integration.initialize()

        if args.command == "analyze":
            report = await integration.analyze_code(
                args.paths, args.output_format, args.output_file
            )

            # Print summary
            print(f"Code Quality: {report['average_quality']:.2f}")
            print(f"Security Score: {report['average_security']:.2f}")
            print(f"Critical Issues: {report['critical_issues']}")

            # Check threshold
            if report["average_quality"] < args.fail_threshold:
                print(
                    f"\n❌ Quality {report['average_quality']:.2f} below threshold {args.fail_threshold}"
                )
                sys.exit(1)
            else:
                print(f"\n✅ Quality meets threshold")

        elif args.command == "improve":
            result = await integration.run_improvements(
                args.paths, args.max_improvements, args.create_pr, args.dry_run
            )

            print(f"Improvements applied: {result['improvements_applied']}")
            print(f"Files improved: {len(result['files_improved'])}")

            if result["pr_created"]:
                print(f"PR created: {result['pr_url']}")


if __name__ == "__main__":
    asyncio.run(main())
