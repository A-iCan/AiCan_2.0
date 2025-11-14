"""
Bus Client Adapter for Event-Driven Agent Coordination

Provides a non-breaking interface to integrate the DevAge/bus/ message bus
into the AiCan orchestrator without modifying existing direct-call patterns.

Features:
- Incremental GitHub comment fetching with persistent checkpoints
- Deduplication with bounded memory
- Rate limiting with exponential backoff
- Durable checkpoint persistence

Usage:
    from aican.orchestrator.bus_client import BusClient

    bus = BusClient()

    # Post message to bus
    await bus.post_message(
        from_agent="CC",
        to="ALL",
        priority="P0",
        msg_type="STATUS",
        correlation_id="task-001",
        payload={"status": "COMPLETE"}
    )

    # Listen for responses
    async for message in bus.listen(correlation_id="task-001"):
        print(message)
"""

import asyncio
import json
import os
import subprocess
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional, Set

import structlog

logger = structlog.get_logger()


class BusCheckpoint:
    """
    Persistent checkpoint for incremental GitHub comment fetching.

    Stores:
    - last_comment_id: ID of last processed GitHub comment
    - last_timestamp: ISO 8601 timestamp of last processed comment
    - last_line_position: Line position in local JSONL file
    - processed_ids: Bounded set of recently processed comment IDs for deduplication
    """

    def __init__(self, checkpoint_path: Path):
        self.checkpoint_path = checkpoint_path
        self.last_comment_id: Optional[str] = None
        self.last_timestamp: Optional[str] = None
        self.last_line_position: int = 0
        # Bounded deque for deduplication (last 1000 IDs)
        self.processed_ids: deque = deque(maxlen=1000)

        self._load()

    def _load(self) -> None:
        """Load checkpoint from disk."""
        if not self.checkpoint_path.exists():
            logger.info("checkpoint_not_found", path=str(self.checkpoint_path))
            return

        try:
            with open(self.checkpoint_path, "r") as f:
                data = json.load(f)
                self.last_comment_id = data.get("last_comment_id")
                self.last_timestamp = data.get("last_timestamp")
                self.last_line_position = data.get("last_line_position", 0)
                # Restore bounded deque
                processed_list = data.get("processed_ids", [])
                self.processed_ids = deque(processed_list[-1000:], maxlen=1000)

            logger.info(
                "checkpoint_loaded",
                last_comment_id=self.last_comment_id,
                last_timestamp=self.last_timestamp,
                line_position=self.last_line_position,
                processed_count=len(self.processed_ids)
            )
        except Exception as e:
            logger.error("checkpoint_load_failed", error=str(e))
            # Reset to safe defaults
            self.last_comment_id = None
            self.last_timestamp = None
            self.last_line_position = 0
            self.processed_ids = deque(maxlen=1000)

    def save(self) -> None:
        """Save checkpoint to disk."""
        try:
            self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)

            data = {
                "last_comment_id": self.last_comment_id,
                "last_timestamp": self.last_timestamp,
                "last_line_position": self.last_line_position,
                "processed_ids": list(self.processed_ids),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }

            # Atomic write: write to temp file, then rename
            temp_path = self.checkpoint_path.with_suffix(".tmp")
            with open(temp_path, "w") as f:
                json.dump(data, f, indent=2)

            temp_path.replace(self.checkpoint_path)

            logger.info(
                "checkpoint_saved",
                last_comment_id=self.last_comment_id,
                last_timestamp=self.last_timestamp
            )
        except Exception as e:
            logger.error("checkpoint_save_failed", error=str(e))

    def update(
        self,
        comment_id: str,
        timestamp: str,
        line_position: Optional[int] = None
    ) -> None:
        """Update checkpoint with new comment."""
        self.last_comment_id = comment_id
        self.last_timestamp = timestamp
        if line_position is not None:
            self.last_line_position = line_position

        # Add to processed IDs (deque auto-limits to 1000)
        self.processed_ids.append(comment_id)

    def is_processed(self, comment_id: str) -> bool:
        """Check if comment ID has been processed (deduplication)."""
        return comment_id in self.processed_ids


class BusClient:
    """
    Client for posting and listening to the AiCan message bus.

    Implements event-driven agent coordination following Google A2A
    and AWS EventBridge patterns.
    """

    def __init__(
        self,
        bus_path: Optional[str] = None,
        agent_id: str = "CC",
        github_repo: str = "teano-uTTu-9788/AiCan_2.0",
        github_issue: int = 216,
        checkpoint_dir: Optional[str] = None
    ):
        """
        Initialize bus client with incremental GitHub fetching.

        Args:
            bus_path: Path to message bus JSONL file
            agent_id: Agent identifier (CC, CU, CD, CG, GG, Tu)
            github_repo: GitHub repository (owner/repo)
            github_issue: Issue number for Team Bus SSOT
            checkpoint_dir: Directory for checkpoint storage
        """
        self.agent_id = agent_id
        self.github_repo = github_repo
        self.github_issue = github_issue

        # Default to DevAge/bus/message_bus.jsonl
        if bus_path is None:
            repo_root = Path(__file__).parent.parent.parent
            bus_path = str(repo_root / "DevAge" / "bus" / "message_bus.jsonl")

        self.bus_path = Path(bus_path)
        self.bus_path.parent.mkdir(parents=True, exist_ok=True)

        # Checkpoint system
        if checkpoint_dir is None:
            checkpoint_dir = self.bus_path.parent / ".checkpoint"
        self.checkpoint_path = Path(checkpoint_dir) / "bus_checkpoint.json"
        self.checkpoint = BusCheckpoint(self.checkpoint_path)

        # Message cache for correlation tracking
        self._message_cache: Dict[str, List[Dict]] = {}
        self._last_read_position = self.checkpoint.last_line_position

        # Rate limiting state
        self._last_api_call: float = 0
        self._min_api_interval: float = 1.0  # Minimum 1 second between API calls

    async def post_message(
        self,
        from_agent: str,
        to: str,
        priority: str,
        msg_type: str,
        correlation_id: str,
        stream: str = "coordination",
        payload: Optional[Dict[str, Any]] = None,
        event_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Post message to bus (atomic append).

        Args:
            from_agent: Source agent (CC, CU, CD, CG, GG, Tu)
            to: Target agent or "ALL"
            priority: P0 (critical), P1 (high), P2 (normal), P3 (low)
            msg_type: STATUS, COORDINATION, ASSESSMENT, TELEMETRY
            correlation_id: Unique ID for tracking related messages
            stream: coordination, governance, monitoring, telemetry
            payload: Message payload dictionary
            event_id: Optional event ID (auto-generated if not provided)

        Returns:
            Posted message dictionary
        """
        if payload is None:
            payload = {}

        if event_id is None:
            timestamp_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
            event_id = f"{from_agent.lower()}-{msg_type.lower()}-{timestamp_id}"

        message = {
            "from": from_agent,
            "to": to,
            "priority": priority,
            "sop": "v25.1",
            "type": msg_type,
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "correlation_id": correlation_id,
            "stream": stream,
            "payload": payload,
            "event_id": event_id
        }

        # Atomic append to bus
        try:
            with open(self.bus_path, "a") as f:
                json.dump(message, f, separators=(",", ":"))
                f.write("\n")

            logger.info(
                "bus_message_posted",
                event_id=event_id,
                from_agent=from_agent,
                to=to,
                correlation_id=correlation_id
            )

            return message

        except Exception as e:
            logger.error(
                "bus_post_failed",
                error=str(e),
                correlation_id=correlation_id
            )
            raise

    async def listen(
        self,
        correlation_id: Optional[str] = None,
        to_agent: Optional[str] = None,
        poll_interval: float = 1.0,
        timeout: Optional[float] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Listen for messages on the bus (async generator).

        Args:
            correlation_id: Filter by correlation ID
            to_agent: Filter by target agent
            poll_interval: Seconds between bus reads
            timeout: Optional timeout in seconds

        Yields:
            Message dictionaries matching filters
        """
        start_time = asyncio.get_event_loop().time()

        while True:
            # Check timeout
            if timeout and (asyncio.get_event_loop().time() - start_time) > timeout:
                logger.info(
                    "bus_listen_timeout",
                    correlation_id=correlation_id,
                    timeout=timeout
                )
                break

            # Read new messages from bus
            messages = await self._read_new_messages()

            # Filter and yield
            for msg in messages:
                # Filter by correlation_id
                if correlation_id and msg.get("correlation_id") != correlation_id:
                    continue

                # Filter by to_agent
                if to_agent and msg.get("to") not in [to_agent, "ALL"]:
                    continue

                yield msg

            # Wait before next poll
            await asyncio.sleep(poll_interval)

    async def _fetch_github_comments_incremental(
        self,
        max_retries: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Fetch GitHub comments incrementally since last checkpoint.

        Uses exponential backoff for rate limiting.

        Args:
            max_retries: Maximum retry attempts for rate limiting

        Returns:
            List of new comment dictionaries
        """
        comments = []

        for attempt in range(max_retries):
            try:
                # Rate limiting: wait minimum interval since last call
                elapsed = time.time() - self._last_api_call
                if elapsed < self._min_api_interval:
                    await asyncio.sleep(self._min_api_interval - elapsed)

                # Build gh api command
                # Use GraphQL to fetch comments since checkpoint
                graphql_query = {
                    "query": """
                        query($owner: String!, $repo: String!, $issue: Int!) {
                            repository(owner: $owner, name: $repo) {
                                issue(number: $issue) {
                                    comments(first: 100, orderBy: {field: UPDATED_AT, direction: ASC}) {
                                        nodes {
                                            id
                                            databaseId
                                            body
                                            createdAt
                                            updatedAt
                                            author {
                                                login
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    """,
                    "variables": {
                        "owner": self.github_repo.split("/")[0],
                        "repo": self.github_repo.split("/")[1],
                        "issue": self.github_issue
                    }
                }

                # Execute gh api call
                result = subprocess.run(
                    ["gh", "api", "graphql", "-f", f"query={graphql_query['query']}",
                     "-F", f"owner={graphql_query['variables']['owner']}",
                     "-F", f"repo={graphql_query['variables']['repo']}",
                     "-F", f"issue={graphql_query['variables']['issue']}"],
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                self._last_api_call = time.time()

                if result.returncode != 0:
                    error_msg = result.stderr.strip()

                    # Check for rate limit
                    if "rate limit" in error_msg.lower():
                        # Exponential backoff: 2^attempt seconds
                        backoff_delay = 2 ** attempt
                        logger.warning(
                            "github_rate_limit",
                            attempt=attempt + 1,
                            backoff_seconds=backoff_delay
                        )
                        await asyncio.sleep(backoff_delay)
                        continue

                    logger.error(
                        "github_api_failed",
                        error=error_msg,
                        returncode=result.returncode
                    )
                    return []

                # Parse response
                data = json.loads(result.stdout)
                nodes = data.get("data", {}).get("repository", {}).get("issue", {}).get("comments", {}).get("nodes", [])

                # Filter comments since checkpoint
                for node in nodes:
                    comment_id = str(node.get("databaseId"))
                    created_at = node.get("createdAt")

                    # Skip if already processed (deduplication)
                    if self.checkpoint.is_processed(comment_id):
                        continue

                    # Skip if before checkpoint timestamp
                    if self.checkpoint.last_timestamp and created_at <= self.checkpoint.last_timestamp:
                        continue

                    # Extract bus messages from comment body
                    body = node.get("body", "")

                    # Try to parse as JSON (bus-fenced message)
                    try:
                        # Look for JSON blocks in markdown code fences
                        import re
                        json_blocks = re.findall(r'```json\s*(.*?)\s*```', body, re.DOTALL)

                        for json_block in json_blocks:
                            try:
                                msg = json.loads(json_block)
                                # Add metadata
                                msg["_github_comment_id"] = comment_id
                                msg["_github_created_at"] = created_at
                                msg["_github_author"] = node.get("author", {}).get("login")
                                comments.append(msg)

                                # Update checkpoint
                                self.checkpoint.update(comment_id, created_at)

                            except json.JSONDecodeError:
                                continue

                    except Exception as e:
                        logger.warning(
                            "comment_parse_failed",
                            comment_id=comment_id,
                            error=str(e)
                        )
                        continue

                # Save checkpoint after successful fetch
                if comments:
                    self.checkpoint.save()

                logger.info(
                    "github_fetch_success",
                    new_comments=len(comments),
                    checkpoint_id=self.checkpoint.last_comment_id
                )

                return comments

            except subprocess.TimeoutExpired:
                logger.error("github_api_timeout", attempt=attempt + 1)
                if attempt < max_retries - 1:
                    backoff_delay = 2 ** attempt
                    await asyncio.sleep(backoff_delay)
                    continue
                return []

            except Exception as e:
                logger.error(
                    "github_fetch_failed",
                    error=str(e),
                    attempt=attempt + 1
                )
                if attempt < max_retries - 1:
                    backoff_delay = 2 ** attempt
                    await asyncio.sleep(backoff_delay)
                    continue
                return []

        logger.error("github_fetch_max_retries_exceeded")
        return []

    async def _read_new_messages(
        self,
        include_github: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Read new messages from bus since last read.

        Combines local JSONL file and GitHub comments (incremental).

        Args:
            include_github: Whether to fetch from GitHub (default True)

        Returns:
            List of new message dictionaries
        """
        messages = []

        # 1. Fetch new GitHub comments (incremental)
        if include_github:
            try:
                github_messages = await self._fetch_github_comments_incremental()
                messages.extend(github_messages)
            except Exception as e:
                logger.error("github_fetch_error", error=str(e))

        # 2. Read local JSONL file
        if self.bus_path.exists():
            try:
                with open(self.bus_path, "r") as f:
                    # Skip to last read position
                    for _ in range(self._last_read_position):
                        f.readline()

                    # Read new lines
                    for line in f:
                        self._last_read_position += 1
                        try:
                            msg = json.loads(line.strip())
                            messages.append(msg)
                        except json.JSONDecodeError:
                            logger.warning(
                                "bus_invalid_json",
                                line_number=self._last_read_position
                            )
                            continue

                # Update checkpoint with new line position
                if messages:
                    self.checkpoint.last_line_position = self._last_read_position
                    self.checkpoint.save()

            except Exception as e:
                logger.error("bus_read_failed", error=str(e))

        return messages

    async def wait_for_response(
        self,
        correlation_id: str,
        expected_from: Optional[str] = None,
        timeout: float = 30.0
    ) -> Optional[Dict[str, Any]]:
        """
        Wait for a specific response on the bus.

        Args:
            correlation_id: Correlation ID to match
            expected_from: Optional agent to expect response from
            timeout: Timeout in seconds

        Returns:
            First matching message, or None if timeout
        """
        async for msg in self.listen(
            correlation_id=correlation_id,
            poll_interval=0.5,
            timeout=timeout
        ):
            if expected_from and msg.get("from") != expected_from:
                continue

            return msg

        return None


# Singleton instance for shared use
_bus_client: Optional[BusClient] = None


def get_bus_client(agent_id: str = "CC") -> BusClient:
    """
    Get or create shared BusClient instance.

    Args:
        agent_id: Agent identifier

    Returns:
        BusClient instance
    """
    global _bus_client

    if _bus_client is None:
        _bus_client = BusClient(agent_id=agent_id)

    return _bus_client
