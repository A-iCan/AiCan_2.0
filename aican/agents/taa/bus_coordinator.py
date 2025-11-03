"""Team Bus (GitHub Issue #216) automation for transparent coordination.

Posts all iteration results, status updates, and coordination messages
to the Single Source of Truth (SSOT) in real-time.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import asdict
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
from uuid import uuid4


class BusCoordinator:
    """Automate Team Bus coordination via GitHub CLI."""

    TEAM_BUS_ISSUE = 216
    REPO = "teano-uTTu-9788/AiCan_2.0"

    def __init__(self, repo_path: Optional[str | Path] = None):
        self._repo_path = Path(repo_path).resolve() if repo_path else Path.cwd()
        self._session_id = f"bus-{uuid4().hex[:8]}"

    def post_status(
        self,
        message: str,
        from_agent: str,
        to_agents: List[str] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """Post STATUS message to Team Bus.

        Args:
            message: Main message content
            from_agent: Agent posting (CC1, CC2, CU1, CG, GG, etc.)
            to_agents: List of recipient agents (default: ALL)
            tags: Optional tags for filtering (P0, P1, CRITICAL, etc.)

        Returns:
            Comment URL on Team Bus
        """

        if to_agents is None:
            to_agents = ["ALL"]

        body = self._format_message(
            msg_type="STATUS",
            from_agent=from_agent,
            to_agents=to_agents,
            message=message,
            tags=tags or [],
        )

        return self._post_to_github(body)

    def post_directive(
        self,
        task: str,
        action: str,
        from_agent: str,
        to_agents: List[str],
        context: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> str:
        """Post DIRECTIVE message to Team Bus.

        Args:
            task: Task ID (e.g., P0-API-FIX)
            action: Action to execute
            from_agent: Agent issuing directive
            to_agents: List of agents responsible
            context: Background context
            tags: Optional tags

        Returns:
            Comment URL on Team Bus
        """

        body = self._format_message(
            msg_type="DIRECTIVE",
            from_agent=from_agent,
            to_agents=to_agents,
            task=task,
            action=action,
            context=context or "",
            tags=tags or ["DIRECTIVE"],
        )

        return self._post_to_github(body)

    def post_iteration_results(
        self,
        iteration_number: int,
        results: Dict[str, Any],
        from_agent: str = "CC2",
    ) -> str:
        """Post Iteration results including hypotheses, verdicts, next plan.

        Args:
            iteration_number: Iteration number (1, 2, 3, ...)
            results: Complete iteration results dict from ParallelExecutor
            from_agent: Agent posting results

        Returns:
            Comment URL on Team Bus
        """

        hypotheses_tested = results["hypothesis_count"]
        keep_count = len(results["verdicts"]["keep"])
        integrate_count = len(results["verdicts"]["integrate"])
        omit_count = len(results["verdicts"]["omit"])
        zero_regression = results["regression_check"]["zero_regression_confirmed"]

        message = f"""**Iteration {iteration_number} Results:**

- Hypotheses tested: {hypotheses_tested}
- KEEP verdicts: {keep_count} ({results['verdicts']['keep']})
- INTEGRATE verdicts: {integrate_count} ({results['verdicts']['integrate']})
- OMIT verdicts: {omit_count} ({results['verdicts']['omit']})
- Zero regression: {'✅ CONFIRMED' if zero_regression else '❌ VIOLATIONS'}

Next iteration strategy: {results['next_iteration_plan']['strategy']}
Target improvement: {results['next_iteration_plan']['target_improvement_percent']:.1f}x"""

        body = self._format_message(
            msg_type="STATUS",
            from_agent=from_agent,
            to_agents=["ALL"],
            message=message,
            tags=["ITERATION_COMPLETE", f"ITERATION_{iteration_number}"],
        )

        return self._post_to_github(body)

    def post_guardrails_report(
        self, guardrails_report: Dict[str, Any], from_agent: str = "CC2"
    ) -> str:
        """Post guardrails verification report to Team Bus.

        Args:
            guardrails_report: Report from Guardrails.generate_guardrails_report()
            from_agent: Agent posting report

        Returns:
            Comment URL on Team Bus
        """

        summary = guardrails_report["summary"]
        checks = guardrails_report["checks"]

        check_lines = []
        for check in checks:
            status = "✅" if check["passed"] else "❌"
            check_lines.append(
                f"  {status} {check['dimension']}: {check['notes']}"
            )

        message = f"""**Guardrails Verification Report:**

Zero Regression: {'✅ ALL CHECKS PASSED' if guardrails_report['all_checks_passed'] else '❌ SOME CHECKS FAILED'}

Checks: {summary['passed']}/{summary['total_checks']} passed

Details:
{chr(10).join(check_lines)}"""

        body = self._format_message(
            msg_type="STATUS",
            from_agent=from_agent,
            to_agents=["ALL"],
            message=message,
            tags=["GUARDRAILS", "ZERO_REGRESSION"],
        )

        return self._post_to_github(body)

    def post_coordination(
        self,
        message: str,
        from_agent: str,
        coordination_type: str = "READY",
        tags: Optional[List[str]] = None,
    ) -> str:
        """Post coordination message (READY, WAITING, BLOCKED, COMPLETE).

        Args:
            message: Main message
            from_agent: Agent posting
            coordination_type: READY, WAITING, BLOCKED, COMPLETE
            tags: Optional tags

        Returns:
            Comment URL on Team Bus
        """

        body = self._format_message(
            msg_type="COORDINATION",
            from_agent=from_agent,
            to_agents=["ALL"],
            message=message,
            coordination_type=coordination_type,
            tags=tags or [coordination_type],
        )

        return self._post_to_github(body)

    def _format_message(
        self,
        msg_type: str,
        from_agent: str,
        to_agents: List[str],
        message: str = "",
        **kwargs,
    ) -> str:
        """Format message for GitHub comment body.

        Args:
            msg_type: STATUS, DIRECTIVE, COORDINATION
            from_agent: Posting agent
            to_agents: Recipient agents
            message: Main message
            **kwargs: Additional fields

        Returns:
            Formatted GitHub comment body
        """

        timestamp = datetime.now().isoformat()
        correlation_id = f"{from_agent.lower()}-{self._session_id}-{uuid4().hex[:6]}"

        header = f"**✅ {from_agent} {msg_type} - {kwargs.get('task', '')}**\n\n"
        header += f"**From:** {from_agent} ({msg_type})\n"
        header += f"**To:** {', '.join(to_agents)}\n"
        header += f"**Correlation ID:** {correlation_id}\n"
        header += f"**Timestamp:** {timestamp}\n\n"

        if kwargs.get("coordination_type"):
            header += f"**Status:** {kwargs['coordination_type']}\n\n"

        body_section = f"{message}\n\n" if message else ""

        footer = f"\n\n---\n**Per SOP § 0.9 H0M Protocol:** All coordination transparent on Team Bus"

        return header + body_section + footer

    def _post_to_github(self, body: str) -> str:
        """Post comment to GitHub Issue #216 using gh CLI.

        Args:
            body: Markdown body to post

        Returns:
            URL of posted comment
        """

        try:
            result = subprocess.run(
                [
                    "gh",
                    "issue",
                    "comment",
                    str(self.TEAM_BUS_ISSUE),
                    "--repo",
                    self.REPO,
                    "--body",
                    body,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                raise RuntimeError(f"GitHub CLI error: {result.stderr}")

            # Extract URL from output
            output = result.stdout.strip()
            if output.startswith("http"):
                return output

            return f"https://github.com/{self.REPO}/issues/{self.TEAM_BUS_ISSUE}#comment-latest"

        except subprocess.TimeoutExpired as e:
            raise RuntimeError(f"GitHub CLI timeout: {e}")
        except Exception as e:
            raise RuntimeError(f"Failed to post to Team Bus: {e}")
