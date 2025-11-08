"""
ACKDetector - Detects ACK messages on Team Bus #216

This module implements the COORDINATE phase of the C³ protocol by detecting
ACK responses from agents on GitHub Issue #216 (A-iCan/AiCan_2.0).

Implements SOP v24.0 § O (Operational Processes) C³ Protocol Phase 2.
"""

import json
import logging
import subprocess
import time
from dataclasses import dataclass
from typing import Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class ACKMessage:
    """Represents an ACK message on Team Bus"""
    correlation_id: str
    timestamp: str
    from_agent: str
    status: str
    message_body: str


class ACKDetector:
    """
    Detects ACK messages on GitHub Issue #216 (Team Bus)

    Implements polling mechanism for C³ Protocol Phase 2: COORDINATE
    Waits up to 30 seconds for ACK matching correlation_id
    """

    def __init__(self, timeout_seconds=30, poll_interval=1):
        """
        Initialize ACK detector

        Args:
            timeout_seconds: Maximum time to wait for ACK (default 30s)
            poll_interval: How often to check (default 1s)
        """
        self.timeout = timeout_seconds
        self.poll_interval = poll_interval
        self.bus_repo = "A-iCan/AiCan_2.0"
        self.bus_issue = 216

    def wait_for_ack(self, correlation_id: str) -> Optional[ACKMessage]:
        """
        Wait for ACK matching correlation_id

        Args:
            correlation_id: Unique message identifier

        Returns:
            ACKMessage if ACK received, None if timeout
        """
        logger.info(f"Waiting for ACK (correlation_id: {correlation_id}, timeout: {self.timeout}s)")

        start_time = time.time()
        attempt = 0

        while (time.time() - start_time) < self.timeout:
            attempt += 1
            ack = self._check_for_ack(correlation_id)

            if ack:
                elapsed = time.time() - start_time
                logger.info(
                    f"✅ ACK received in {elapsed:.1f}s "
                    f"(attempt {attempt}, correlation_id: {correlation_id})"
                )
                return ack

            # Wait before next poll
            time.sleep(self.poll_interval)

        # Timeout - no ACK received
        elapsed = time.time() - start_time
        logger.warning(
            f"❌ ACK timeout after {elapsed:.1f}s "
            f"({attempt} polls, correlation_id: {correlation_id})"
        )
        return None

    def _check_for_ack(self, correlation_id: str) -> Optional[ACKMessage]:
        """
        Check GitHub Issue #216 for matching ACK message

        Args:
            correlation_id: Message identifier to match

        Returns:
            ACKMessage if found, None otherwise
        """
        try:
            # Query GitHub Issue comments (most recent first)
            result = subprocess.run(
                [
                    "gh", "issue", "view", str(self.bus_issue),
                    "-R", self.bus_repo,
                    "--json", "comments"
                ],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode != 0:
                logger.error(f"GitHub API error: {result.stderr}")
                return None

            # Parse comments
            data = json.loads(result.stdout)
            comments = data.get("comments", [])

            # Search most recent comments first (highest ROI)
            for comment in reversed(comments):
                body = comment.get("body", "")
                author = comment.get("author", {}).get("login", "unknown")

                # Look for S²3G envelope with ACK type and matching correlation_id
                if "correlation_id" in body and correlation_id in body and '"type": "ACK"' in body:
                    logger.debug(f"Found ACK in comment by {author}")

                    # Try to parse as JSON envelope
                    try:
                        msg = self._parse_envelope(body)
                        if msg and msg.correlation_id == correlation_id:
                            return msg
                    except Exception as e:
                        logger.debug(f"Could not parse envelope: {e}")
                        continue

            return None

        except subprocess.TimeoutExpired:
            logger.warning(f"GitHub API timeout while checking for ACK")
            return None
        except Exception as e:
            logger.error(f"Error checking for ACK: {e}")
            return None

    def _parse_envelope(self, body: str) -> Optional[ACKMessage]:
        """
        Parse S²3G envelope from GitHub comment body

        Args:
            body: GitHub comment body (may contain JSON + text)

        Returns:
            ACKMessage if valid envelope found, None otherwise
        """
        # Find JSON block in comment (may have markdown, so extract JSON)
        try:
            # Try to parse entire body as JSON first
            data = json.loads(body)
            return self._extract_ack_message(data)
        except json.JSONDecodeError:
            pass

        # Try to extract JSON from markdown code blocks
        import re
        json_blocks = re.findall(r"```(?:json)?\s*([\s\S]*?)```", body)
        for block in json_blocks:
            try:
                data = json.loads(block)
                return self._extract_ack_message(data)
            except json.JSONDecodeError:
                continue

        return None

    def _extract_ack_message(self, data: dict) -> Optional[ACKMessage]:
        """
        Extract ACKMessage from parsed JSON envelope

        Args:
            data: Parsed JSON object

        Returns:
            ACKMessage if valid, None otherwise
        """
        # Check if this is an ACK message
        payload = data.get("payload", {})
        if payload.get("type") != "ACK":
            return None

        envelope = data.get("envelope", {})
        correlation_id = envelope.get("correlation_id")

        if not correlation_id:
            return None

        return ACKMessage(
            correlation_id=correlation_id,
            timestamp=envelope.get("timestamp", ""),
            from_agent=envelope.get("from", "unknown"),
            status="ACK",
            message_body=str(data)
        )


def detect_ack(correlation_id: str, timeout_seconds=30) -> bool:
    """
    Convenience function to wait for ACK

    Args:
        correlation_id: Message identifier
        timeout_seconds: Maximum wait time

    Returns:
        True if ACK received, False if timeout
    """
    detector = ACKDetector(timeout_seconds=timeout_seconds)
    ack = detector.wait_for_ack(correlation_id)
    return ack is not None
