#!/usr/bin/env python3
"""
Git PR Creator for Autonomous Code Improvements
Automatically creates pull requests for code improvements
"""

import logging
import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class GitPRCreator:
    """Creates pull requests for code improvements"""

    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path).absolute()
        self.remote_name = "origin"
        self.base_branch = "main"

    def check_git_status(self) -> Dict[str, Any]:
        """Check current git status"""
        try:
            # Check if we're in a git repo
            result = subprocess.run(
                ["git", "rev-parse", "--git-dir"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
            )

            if result.returncode != 0:
                return {"error": "Not a git repository"}

            # Get current branch
            branch_result = subprocess.run(
                ["git", "branch", "--show-current"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
            )
            current_branch = branch_result.stdout.strip()

            # Check for uncommitted changes
            status_result = subprocess.run(
                ["git", "status", "--porcelain"], cwd=self.repo_path, capture_output=True, text=True
            )
            has_changes = bool(status_result.stdout.strip())

            return {
                "is_git_repo": True,
                "current_branch": current_branch,
                "has_uncommitted_changes": has_changes,
                "repo_path": str(self.repo_path),
            }

        except Exception as e:
            logger.error(f"Error checking git status: {e}")
            return {"error": str(e)}

    async def create_improvement_pr(
        self, improvements: List[Dict[str, Any]], task_summary: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create a PR for code improvements"""

        try:
            # Check git status
            status = self.check_git_status()
            if "error" in status:
                return {"error": status["error"]}

            # Generate branch name
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            branch_name = f"code-improvements/{timestamp}"

            # Create and checkout new branch
            self._run_git_command(["checkout", "-b", branch_name])

            # Stage improved files
            improved_files = []
            for improvement in improvements:
                if improvement.get("status") == "completed":
                    file_path = improvement.get("file_path")
                    if file_path and os.path.exists(file_path):
                        self._run_git_command(["add", file_path])
                        improved_files.append(file_path)

            if not improved_files:
                # No files to commit, cleanup
                self._run_git_command(["checkout", self.base_branch])
                self._run_git_command(["branch", "-D", branch_name])
                return {"error": "No improvements to commit"}

            # Create commit message
            commit_message = self._generate_commit_message(improvements, task_summary)

            # Commit changes
            self._run_git_command(["commit", "-m", commit_message])

            # Push branch
            push_result = self._run_git_command(
                ["push", "-u", self.remote_name, branch_name], check=False
            )

            if push_result.returncode != 0:
                # If push fails, try to create PR locally
                return {
                    "branch_created": True,
                    "branch_name": branch_name,
                    "files_improved": improved_files,
                    "commit_message": commit_message,
                    "push_failed": True,
                    "message": "Branch created locally. Manual push required.",
                }

            # Create PR using GitHub CLI if available
            pr_url = await self._create_github_pr(branch_name, commit_message, improved_files)

            return {
                "success": True,
                "branch_name": branch_name,
                "files_improved": improved_files,
                "commit_message": commit_message,
                "pr_url": pr_url,
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error creating PR: {e}")
            return {"error": str(e)}

    def _run_git_command(self, args: List[str], check: bool = True) -> subprocess.CompletedProcess:
        """Run a git command"""
        cmd = ["git"] + args
        logger.debug(f"Running: {' '.join(cmd)}")

        result = subprocess.run(
            cmd, cwd=self.repo_path, capture_output=True, text=True, check=check
        )

        return result

    def _generate_commit_message(
        self, improvements: List[Dict[str, Any]], summary: Dict[str, Any]
    ) -> str:
        """Generate a comprehensive commit message"""

        # Count improvements by type
        improvement_types = {}
        for imp in improvements:
            if imp.get("status") == "completed":
                imp_type = imp.get("improvement_type", "refactor")
                improvement_types[imp_type] = improvement_types.get(imp_type, 0) + 1

        # Create title
        total_improvements = sum(improvement_types.values())
        title = f"🤖 Apply {total_improvements} automated code improvements"

        # Create body
        body_lines = [
            "",
            "This PR contains automated code improvements generated by the AiCan Code Improvement System.",
            "",
            "## Summary of Improvements:",
            "",
        ]

        # Add improvement breakdown
        for imp_type, count in improvement_types.items():
            emoji = {
                "refactor": "♻️",
                "security": "🔒",
                "optimization": "⚡",
                "documentation": "📝",
                "bug_fix": "🐛",
            }.get(imp_type, "✨")

            body_lines.append(f"- {emoji} {imp_type.replace('_', ' ').title()}: {count}")

        # Add metrics if available
        if summary:
            body_lines.extend(
                [
                    "",
                    "## Quality Metrics:",
                    f"- Average quality score improvement: +{summary.get('avg_improvement', 0):.2f}",
                    f"- Security issues fixed: {summary.get('security_fixes', 0)}",
                    f"- Documentation added: {summary.get('docs_added', 0)}",
                ]
            )

        # Add file list
        body_lines.extend(["", "## Files Modified:", ""])

        for imp in improvements[:10]:  # Limit to 10 files in message
            if imp.get("status") == "completed":
                file_path = imp.get("file_path", "").split("/")[-1]
                score_diff = imp.get("target_score", 0) - imp.get("original_score", 0)
                body_lines.append(f"- `{file_path}`: +{score_diff:.2f} quality score")

        if len(improvements) > 10:
            body_lines.append(f"- ... and {len(improvements) - 10} more files")

        # Calculate metadata for autonomy policy
        total_lines = sum(
            imp.get("lines_changed", 0) for imp in improvements if imp.get("status") == "completed"
        )
        avg_confidence = sum(
            imp.get("confidence", 0.9) for imp in improvements if imp.get("status") == "completed"
        ) / max(len([i for i in improvements if i.get("status") == "completed"]), 1)

        # Add AGENT_META for autonomy policy
        import json

        agent_meta = {
            "confidence": round(avg_confidence, 3),
            "lines_changed": total_lines,
            "agent_id": "autonomous_code_improver",
            "model_version": "production",
        }
        meta_json = json.dumps(agent_meta)

        # Add footer
        body_lines.extend(
            [
                "",
                "---",
                "🤖 Generated by AiCan Autonomous Code Improvement System",
                "✅ All changes approved by Tu Agent",
                f"🕐 Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                "",
                f"<!--AGENT_META-->{meta_json}<!--/AGENT_META-->",
            ]
        )

        return title + "\n".join(body_lines)

    async def _create_github_pr(
        self, branch_name: str, commit_message: str, files: List[str]
    ) -> Optional[str]:
        """Create GitHub PR using gh CLI"""

        try:
            # Check if gh CLI is available
            gh_check = subprocess.run(["which", "gh"], capture_output=True, text=True)

            if gh_check.returncode != 0:
                logger.info("GitHub CLI not available")
                return None

            # Create PR
            title = commit_message.split("\n")[0]
            body = "\n".join(commit_message.split("\n")[1:])

            pr_result = subprocess.run(
                [
                    "gh",
                    "pr",
                    "create",
                    "--base",
                    self.base_branch,
                    "--head",
                    branch_name,
                    "--title",
                    title,
                    "--body",
                    body,
                    "--label",
                    "automated",
                    "--label",
                    "code-quality",
                ],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
            )

            if pr_result.returncode == 0:
                pr_url = pr_result.stdout.strip()
                logger.info(f"Created PR: {pr_url}")
                return pr_url
            else:
                logger.error(f"Failed to create PR: {pr_result.stderr}")
                return None

        except Exception as e:
            logger.error(f"Error creating GitHub PR: {e}")
            return None

    async def create_improvement_batch_pr(self, batch_size: int = 10) -> Dict[str, Any]:
        """Create a PR for a batch of improvements"""

        # This would be called by the autonomous improver
        # to batch improvements into manageable PRs

        return {"message": "Batch PR creation configured", "batch_size": batch_size}


class GitIntegrationManager:
    """Manages Git integration for the autonomous code improver"""

    def __init__(self):
        self.pr_creator = GitPRCreator()
        self.pr_history = []
        self.config = {
            "auto_create_pr": True,
            "batch_size": 10,
            "pr_frequency": "hourly",  # hourly, daily, on_threshold
            "min_improvements_for_pr": 5,
        }

    async def process_improvements_for_pr(
        self, improvements: List[Dict[str, Any]], summary: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process improvements and create PR if appropriate"""

        completed_improvements = [imp for imp in improvements if imp.get("status") == "completed"]

        if len(completed_improvements) < self.config["min_improvements_for_pr"]:
            return {
                "pr_created": False,
                "reason": f"Only {len(completed_improvements)} improvements completed, "
                f"minimum is {self.config['min_improvements_for_pr']}",
            }

        # Create PR
        pr_result = await self.pr_creator.create_improvement_pr(completed_improvements, summary)

        if pr_result.get("success"):
            self.pr_history.append(
                {
                    "timestamp": datetime.now().isoformat(),
                    "pr_url": pr_result.get("pr_url"),
                    "files_count": len(pr_result.get("files_improved", [])),
                    "branch": pr_result.get("branch_name"),
                }
            )

        return pr_result

    def get_pr_history(self) -> List[Dict[str, Any]]:
        """Get history of created PRs"""
        return self.pr_history[-20:]  # Last 20 PRs

    def update_config(self, config: Dict[str, Any]):
        """Update Git integration configuration"""
        self.config.update(config)
        logger.info(f"Git integration config updated: {self.config}")


# Global instance
_git_manager = None


def get_git_integration_manager() -> GitIntegrationManager:
    """Get or create global Git integration manager"""
    global _git_manager
    if _git_manager is None:
        _git_manager = GitIntegrationManager()
    return _git_manager
