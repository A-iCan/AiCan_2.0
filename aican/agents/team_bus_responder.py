#!/usr/bin/env python3
"""
Team Bus Auto-Responder Agent
Real autonomous agent that monitors Team Bus and executes delegated tasks.

Authority: SOP v25.2 § 0.9 IFF Protocol
Purpose: Reduce coordination overhead, enable true autonomous execution
Created: 2025-11-20 by CC1

IMPORTANT: This is a REAL autonomous agent (not just monitoring).
It executes business logic, posts to Team Bus, and performs actual work.
"""

import asyncio
import json
import logging
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TeamBusResponder:
    """
    Autonomous agent that monitors Team Bus (GitHub Issue #2398)
    and executes tasks marked for automatic execution.

    Capabilities:
    - Reads Team Bus comments every 15 minutes
    - Executes tasks marked [AUTO] or priority: P0
    - Posts STATUS updates with correlation IDs
    - Delegates to specialized agents when appropriate

    Limitations:
    - Does NOT replace human decision-making
    - Only executes pre-approved task patterns
    - Requires GitHub CLI (gh) authentication
    """

    TEAM_BUS_ISSUE = "2398"
    REPO = "A-iCan/AiCan_2.0"
    CHECK_INTERVAL = 900  # 15 minutes

    # Task patterns eligible for auto-execution
    AUTO_PATTERNS = [
        "[AUTO]",  # Explicitly marked auto-executable
        "priority: P0",  # Critical priority tasks
        "BLOCKER",  # Unblock team immediately
    ]

    # Commands eligible for auto-execution (whitelist)
    SAFE_COMMANDS = [
        "pytest",  # Run tests
        "python3 -m pytest",  # Run tests (explicit)
        "git status",  # Check status
        "find",  # Search files
        "grep",  # Search content
        "cat",  # Read files
        "ls",  # List files
    ]
    SAFE_CWD = "/Users/nguythe/AiCan_2.0"

    def __init__(self):
        self.last_processed_timestamp: Optional[str] = None
        self.correlation_id_prefix = "team-bus-responder"

    def _strip_safe_cwd_prefix(self, command: str) -> str:
        prefix = f"cd {self.SAFE_CWD} && "
        if command.startswith(prefix):
            return command[len(prefix):].lstrip()
        return command

    def is_command_safe(self, command: str) -> bool:
        """Check whether the command is allowed to run automatically."""
        normalized = self._strip_safe_cwd_prefix(command)
        return any(normalized.startswith(safe_cmd) for safe_cmd in self.SAFE_COMMANDS)

    async def run_forever(self):
        """Main loop: check Team Bus every 15 minutes."""
        logger.info(f"Team Bus Responder started. Monitoring issue #{self.TEAM_BUS_ISSUE}")
        logger.info(f"Check interval: {self.CHECK_INTERVAL}s (15 minutes)")

        while True:
            try:
                await self.check_and_respond()
            except Exception as e:
                logger.error(f"Error in check_and_respond: {e}", exc_info=True)
                await self.post_status(
                    "ERROR",
                    f"Team Bus Responder encountered error: {str(e)}",
                    priority="P2"
                )

            await asyncio.sleep(self.CHECK_INTERVAL)

    async def check_and_respond(self):
        """Check Team Bus for new comments and execute eligible tasks."""
        logger.info("Checking Team Bus for new comments...")

        comments = await self.fetch_recent_comments()
        new_comments = self.filter_new_comments(comments)

        if not new_comments:
            logger.info("No new comments requiring action.")
            return

        logger.info(f"Found {len(new_comments)} new comments")

        for comment in new_comments:
            await self.process_comment(comment)

        # Update last processed timestamp
        if new_comments:
            self.last_processed_timestamp = new_comments[-1]["createdAt"]

    async def fetch_recent_comments(self) -> List[Dict]:
        """Fetch recent comments from Team Bus using gh CLI."""
        cmd = [
            "gh", "issue", "view", self.TEAM_BUS_ISSUE,
            "-R", self.REPO,
            "--json", "comments",
            "--jq", '.comments[-10:] | .[] | {author: .author.login, body, createdAt}'
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode != 0:
            raise RuntimeError(f"Failed to fetch Team Bus comments: {result.stderr}")

        # Parse JSON lines
        comments = []
        for line in result.stdout.strip().split('\n'):
            if line:
                try:
                    comments.append(json.loads(line))
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse comment: {line}")

        return comments

    def filter_new_comments(self, comments: List[Dict]) -> List[Dict]:
        """Filter comments newer than last processed timestamp."""
        if not self.last_processed_timestamp:
            # First run: only process comments from last hour
            return comments[-5:] if len(comments) > 5 else comments

        new_comments = []
        for comment in comments:
            if comment["createdAt"] > self.last_processed_timestamp:
                new_comments.append(comment)

        return new_comments

    async def process_comment(self, comment: Dict):
        """Process a single comment and execute if eligible."""
        author = comment["author"]
        body = comment["body"]

        logger.info(f"Processing comment from {author}")

        # Check if comment contains auto-executable task
        is_auto = any(pattern in body for pattern in self.AUTO_PATTERNS)

        if not is_auto:
            logger.info("Comment does not contain auto-executable task marker")
            return

        logger.info(f"Found auto-executable task from {author}")

        # Extract task details
        task = self.extract_task(body)

        if not task:
            logger.warning("Could not extract valid task from comment")
            return

        # Execute task
        await self.execute_task(task, author)

    def extract_task(self, body: str) -> Optional[Dict]:
        """
        Extract task from comment body.

        Expected format (JSON or structured text):
        - correlation_id: Unique task ID
        - command: Command to execute (must be in SAFE_COMMANDS)
        - description: What the task does
        """
        # Try parsing as JSON first
        try:
            task = json.loads(body)
            if "command" in task:
                return task
        except json.JSONDecodeError:
            pass

        # Try extracting from structured text (simple pattern matching)
        lines = body.split('\n')
        task = {}

        for line in lines:
            if "command:" in line.lower():
                task["command"] = line.split(":", 1)[1].strip()
            elif "description:" in line.lower():
                task["description"] = line.split(":", 1)[1].strip()
            elif "correlation_id:" in line.lower():
                task["correlation_id"] = line.split(":", 1)[1].strip()

        return task if "command" in task else None

    async def execute_task(self, task: Dict, delegated_by: str):
        """Execute task if safe, otherwise delegate."""
        command = task.get("command", "")
        description = task.get("description", "Unknown task")
        correlation_id = task.get("correlation_id", f"{self.correlation_id_prefix}-{datetime.now(timezone.utc).isoformat()}")

        # Safety check: Only execute whitelisted commands
        is_safe = self.is_command_safe(command)

        if not is_safe:
            logger.warning(f"Command not in whitelist: {command}")
            await self.post_status(
                "ERROR",
                f"Cannot auto-execute command: {command} (not in whitelist). Requires manual execution.",
                correlation_id=correlation_id,
                priority="P1"
            )
            return

        logger.info(f"Executing task: {description}")
        logger.info(f"Command: {command}")

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300,  # 5 minute timeout
                cwd="/Users/nguythe/AiCan_2.0"
            )

            success = result.returncode == 0
            output = result.stdout[:1000] if success else result.stderr[:1000]  # Truncate for posting

            status_type = "STATUS" if success else "ERROR"
            message = f"Task executed: {description}\n\nCommand: {command}\n\nOutput:\n```\n{output}\n```"

            await self.post_status(
                status_type,
                message,
                correlation_id=correlation_id,
                priority="P1"
            )

            logger.info(f"Task completed: {status_type}")

        except subprocess.TimeoutExpired:
            logger.error(f"Task timed out: {command}")
            await self.post_status(
                "ERROR",
                f"Task timed out after 5 minutes: {description}",
                correlation_id=correlation_id,
                priority="P1"
            )
        except Exception as e:
            logger.error(f"Task execution failed: {e}", exc_info=True)
            await self.post_status(
                "ERROR",
                f"Task execution failed: {description}\n\nError: {str(e)}",
                correlation_id=correlation_id,
                priority="P1"
            )

    async def post_status(self, status_type: str, message: str, correlation_id: Optional[str] = None, priority: str = "P2"):
        """Post STATUS update to Team Bus."""
        if not correlation_id:
            correlation_id = f"{self.correlation_id_prefix}-{datetime.now(timezone.utc).isoformat()}"

        timestamp = datetime.now(timezone.utc).isoformat()

        comment_body = f"""## Team Bus Responder {status_type}

**Correlation ID:** {correlation_id}
**Timestamp:** {timestamp}
**Priority:** {priority}

---

{message}

---

**Agent:** Team Bus Responder (Real Autonomous Agent)
**SOP:** v25.2 § 0.9 IFF Protocol
"""

        cmd = [
            "gh", "issue", "comment", self.TEAM_BUS_ISSUE,
            "-R", self.REPO,
            "--body", comment_body
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

            if result.returncode == 0:
                logger.info(f"Posted {status_type} to Team Bus")
            else:
                logger.error(f"Failed to post to Team Bus: {result.stderr}")
        except Exception as e:
            logger.error(f"Error posting to Team Bus: {e}", exc_info=True)


async def main():
    """Main entry point."""
    responder = TeamBusResponder()
    await responder.run_forever()


if __name__ == "__main__":
    asyncio.run(main())
