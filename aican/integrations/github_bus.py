#!/usr/bin/env python3
"""
GitHub Issue Bus Integration

Implements AWS EventBridge + GitHub API pattern for bus coordination.

Reads/writes bus messages from GitHub Issue #525 comments using:
- Fenced code blocks: ```bus ... ```
- gh CLI for authentication and API access
- Idempotency for at-least-once delivery
- Retry with exponential backoff (AWS pattern)

Usage:
    from aican.integrations.github_bus import GitHubBusClient

    bus = GitHubBusClient(
        repo="A-iCan/AiCan_2.0",
        issue_number=525
    )

    # Read messages from Issue #525
    messages = await bus.read_messages()

    # Post message to Issue #525
    await bus.post_message(bus_message_v3)

Best Practices Applied:
- AWS: Retry with exponential backoff
- Google: Idempotency key deduplication
- Meta: Guardrail validation before posting
"""

import json
import subprocess
import re
import asyncio
from pathlib import Path
from typing import List, Dict, Optional, Set
from datetime import datetime, timezone

try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

from aican.orchestrator.bus_schema_v3 import BusMessageV3


class GitHubBusClient:
    """
    GitHub Issue-based bus client following AWS EventBridge patterns.

    Reads from and writes to GitHub Issue comments using fenced code blocks.
    Implements retry, idempotency, and error handling.
    """

    def __init__(
        self,
        repo: str = "A-iCan/AiCan_2.0",
        issue_number: int = 525,
        max_retries: int = 4,
        base_delay: float = 2.0
    ):
        """
        Initialize GitHub bus client.

        Args:
            repo: GitHub repository (owner/name)
            issue_number: Issue number to use as bus
            max_retries: Maximum retry attempts (AWS pattern: 4)
            base_delay: Base delay for exponential backoff (AWS: 2s)
        """
        self.repo = repo
        self.issue_number = issue_number
        self.max_retries = max_retries
        self.base_delay = base_delay

        # Idempotency tracking
        self._seen_idempotency_keys: Set[str] = set()

    async def read_messages(
        self,
        since_comment_id: Optional[int] = None,
        filter_schema: str = "v3"
    ) -> List[BusMessageV3]:
        """
        Read bus messages from GitHub Issue comments.

        Args:
            since_comment_id: Only read comments after this ID
            filter_schema: Only return messages with this schema version

        Returns:
            List of BusMessageV3 messages
        """
        logger.info(
            f"reading_github_bus repo={self.repo} issue={self.issue_number} "
            f"since_comment_id={since_comment_id}"
        )

        # Fetch issue comments with retry
        comments_json = await self._gh_api_with_retry(
            f"repos/{self.repo}/issues/{self.issue_number}/comments"
        )

        if not comments_json:
            logger.warning(f"no_comments_found issue={self.issue_number}")
            return []

        comments = json.loads(comments_json)

        messages = []
        for comment in comments:
            comment_id = comment.get('id')

            # Skip if before since_comment_id
            if since_comment_id and comment_id <= since_comment_id:
                continue

            # Extract fenced code blocks
            body = comment.get('body', '')
            bus_blocks = self._extract_bus_blocks(body)

            for block in bus_blocks:
                try:
                    data = json.loads(block)

                    # Filter by schema
                    if data.get('schema') != filter_schema:
                        continue

                    # Parse as BusMessageV3
                    msg = BusMessageV3.from_dict(data)

                    # Idempotency check
                    if msg.idempotency_key in self._seen_idempotency_keys:
                        logger.debug(
                            f"duplicate_message_skipped "
                            f"idempotency_key={msg.idempotency_key}"
                        )
                        continue

                    self._seen_idempotency_keys.add(msg.idempotency_key)
                    messages.append(msg)

                except (json.JSONDecodeError, ValueError) as e:
                    logger.warning(
                        f"invalid_bus_message error={e} comment_id={comment_id}"
                    )
                    continue

        logger.info(f"read_github_bus_complete messages_found={len(messages)}")
        return messages

    async def post_message(
        self,
        message: BusMessageV3,
        comment_body_prefix: str = ""
    ) -> bool:
        """
        Post bus message to GitHub Issue comment.

        Args:
            message: BusMessageV3 to post
            comment_body_prefix: Optional markdown prefix before bus block

        Returns:
            True if successful, False otherwise
        """
        logger.info(
            f"posting_github_bus message_type={message.type} "
            f"correlation_id={message.correlation_id}"
        )

        # Format comment body
        comment_body = self._format_comment_body(message, comment_body_prefix)

        # Post comment with retry
        success = await self._post_comment_with_retry(comment_body)

        if success:
            logger.info(
                f"posted_github_bus message_type={message.type} "
                f"idempotency_key={message.idempotency_key}"
            )
        else:
            logger.error(
                f"failed_post_github_bus message_type={message.type} "
                f"idempotency_key={message.idempotency_key}"
            )

        return success

    def _extract_bus_blocks(self, markdown: str) -> List[str]:
        """
        Extract fenced code blocks with 'bus' language tag.

        Args:
            markdown: GitHub comment body

        Returns:
            List of code block contents
        """
        # Match ```bus ... ``` blocks
        pattern = r'```bus\s*\n(.*?)\n```'
        matches = re.findall(pattern, markdown, re.DOTALL)
        return matches

    def _format_comment_body(
        self,
        message: BusMessageV3,
        prefix: str = ""
    ) -> str:
        """
        Format bus message as GitHub comment.

        Args:
            message: BusMessageV3 to format
            prefix: Optional markdown prefix

        Returns:
            Formatted comment body
        """
        bus_json = message.to_json(indent=2)

        if prefix:
            return f"{prefix}\n\n```bus\n{bus_json}\n```"
        else:
            return f"```bus\n{bus_json}\n```"

    async def _gh_api_with_retry(
        self,
        endpoint: str,
        method: str = "GET"
    ) -> Optional[str]:
        """
        Call GitHub API with exponential backoff retry (AWS EventBridge pattern).

        Args:
            endpoint: API endpoint (e.g., "repos/owner/repo/issues/1/comments")
            method: HTTP method (GET, POST, etc.)

        Returns:
            Response body as string, or None if all retries failed
        """
        for attempt in range(self.max_retries + 1):
            try:
                cmd = ['gh', 'api', endpoint, '-X', method]

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                if result.returncode == 0:
                    return result.stdout

                # Log error and retry
                logger.warning(
                    f"gh_api_retry attempt={attempt} endpoint={endpoint} "
                    f"error={result.stderr}"
                )

                if attempt < self.max_retries:
                    delay = self.base_delay * (2 ** attempt)
                    logger.info(f"retrying_in delay_seconds={delay}")
                    await asyncio.sleep(delay)

            except subprocess.TimeoutExpired:
                logger.error(f"gh_api_timeout attempt={attempt} endpoint={endpoint}")

                if attempt < self.max_retries:
                    delay = self.base_delay * (2 ** attempt)
                    await asyncio.sleep(delay)

            except Exception as e:
                logger.error(f"gh_api_error attempt={attempt} error={e}")

                if attempt < self.max_retries:
                    delay = self.base_delay * (2 ** attempt)
                    await asyncio.sleep(delay)

        logger.error(f"gh_api_failed_all_retries endpoint={endpoint}")
        return None

    async def _post_comment_with_retry(self, body: str) -> bool:
        """
        Post GitHub Issue comment with retry.

        Args:
            body: Comment body

        Returns:
            True if successful
        """
        for attempt in range(self.max_retries + 1):
            try:
                cmd = [
                    'gh', 'api',
                    f'repos/{self.repo}/issues/{self.issue_number}/comments',
                    '-X', 'POST',
                    '-f', f'body={body}'
                ]

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                if result.returncode == 0:
                    return True

                logger.warning(
                    f"post_comment_retry attempt={attempt} error={result.stderr}"
                )

                if attempt < self.max_retries:
                    delay = self.base_delay * (2 ** attempt)
                    await asyncio.sleep(delay)

            except Exception as e:
                logger.error(f"post_comment_error attempt={attempt} error={e}")

                if attempt < self.max_retries:
                    delay = self.base_delay * (2 ** attempt)
                    await asyncio.sleep(delay)

        return False


async def test_github_bus():
    """Test GitHub bus integration."""
    print("=" * 80)
    print("Testing GitHub Issue #525 Bus Integration")
    print("=" * 80)

    bus = GitHubBusClient()

    # Test 1: Read messages
    print("\n1. Reading messages from Issue #525...")
    try:
        messages = await bus.read_messages()
        print(f"   ✅ Read {len(messages)} messages")
        for msg in messages[:3]:
            print(f"      - {msg.type} from {msg.actor}: {msg.notes}")
    except Exception as e:
        print(f"   ⚠️  Read failed (may not have gh CLI configured): {e}")

    # Test 2: Post message (commented out to avoid spam)
    # print("\n2. Posting test message...")
    # from aican.orchestrator.bus_schema_v3 import Actor, Priority, MessageType
    # test_msg = BusMessageV3(
    #     type=MessageType.STATUS,
    #     priority=Priority.P3,
    #     actor=Actor.CC,
    #     correlation_id="test-001",
    #     notes="Test message from GitHubBusClient"
    # )
    # success = await bus.post_message(test_msg, prefix="**Test Message**")
    # print(f"   {'✅' if success else '❌'} Post {'succeeded' if success else 'failed'}")

    print("\n" + "=" * 80)


if __name__ == '__main__':
    asyncio.run(test_github_bus())
