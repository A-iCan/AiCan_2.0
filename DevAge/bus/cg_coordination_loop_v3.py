#!/usr/bin/env python3
"""
CG Coordination Loop v3 - Production-Grade Implementation
Combines SOP v22.2 robustness with v3 idempotency and industry best practices.

Architecture:
- Borg-style reconciliation controller
- AWS EventBridge retry + DLQ patterns
- Meta TAO priority-based consistency
- GitHub API rate limiting and circuit breaker
- HMAC signature validation for auto-PR

Usage:
    export GITHUB_TOKEN="<your_token>"
    export BRIDGE_HMAC_SECRET="<your_secret>"
    python3 cg_coordination_loop_v3.py --issue 525 --run-label r001

References:
- Analysis: DevAge/bus/CG_COORDINATION_BUS_V3_ANALYSIS.md
- Schema: DevAge/bus/schema/aican_bus_v3.schema.json
- SOP: v22.2.3 § 0.9 IFF Protocol, § CONTEXT Framework
"""

import argparse
import json
import os
import re
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional

import requests

# Import local modules
from idempotency_store import IdempotencyStore, validate_idempotency_key
from rate_limiter import GitHubRateLimiter
from dead_letter_queue import DeadLetterQueue
from circuit_breaker import CircuitBreaker
from signature_verifier import validate_payload_signature_in_message, SecurityError


# Constants
GITHUB_API_BASE = "https://api.github.com"
REPO = "A-iCan/AiCan_2.0"
MAX_RETRIES = 5
RETRY_BACKOFF_BASE = 2.0  # seconds
CG_AGENT_ID = "CG"


class RecoverableError(Exception):
    """Error that can be retried (e.g., rate limit, timeout)."""

    pass


class NonRecoverableError(Exception):
    """Error that cannot be retried (e.g., invalid message, security violation)."""

    pass


class CGCoordinationLoop:
    """
    Production-grade CG coordination loop with industry best practices.

    Features:
    - Exactly-once message processing (idempotency)
    - Rate limiting (GitHub API: 5000 req/hour)
    - Circuit breaker (fail fast on API outages)
    - Dead letter queue (failed messages after max retries)
    - Retry with exponential backoff (2s, 4s, 8s, 16s, 32s)
    - HMAC signature validation (auto-PR security)
    - Priority-based consistency (P0/P1=strong, P2/P3=eventual)
    """

    def __init__(
        self,
        repo: str,
        issue_number: int,
        run_label: str,
        github_token: Optional[str] = None,
    ):
        """
        Initialize coordination loop.

        Args:
            repo: GitHub repository (owner/repo)
            issue_number: Issue number for bus communication
            run_label: Coordination cycle identifier (e.g., r001)
            github_token: GitHub API token (defaults to GITHUB_TOKEN env var)
        """
        self.repo = repo
        self.issue_number = issue_number
        self.run_label = run_label
        self.github_token = github_token or os.environ.get("GITHUB_TOKEN")

        if not self.github_token:
            raise ValueError("GitHub token required: set GITHUB_TOKEN env var")

        # Initialize components
        self.idempotency_store = IdempotencyStore(
            store_path=f"/tmp/cg_idempotency_{issue_number}.json"
        )
        self.rate_limiter = GitHubRateLimiter()
        self.dead_letter_queue = DeadLetterQueue(
            queue_path=f"/tmp/cg_dlq_{issue_number}.json"
        )
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=3, timeout_seconds=60
        )

        # Statistics
        self.stats = {
            "processed": 0,
            "skipped_duplicate": 0,
            "skipped_not_for_cg": 0,
            "failed_recoverable": 0,
            "failed_non_recoverable": 0,
        }

    def gh_headers(self) -> Dict[str, str]:
        """Return GitHub API headers with auth token."""
        return {
            "Authorization": f"Bearer {self.github_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def fetch_issue_comments(self) -> List[Dict[str, Any]]:
        """
        Fetch all comments from GitHub issue with pagination.

        Returns:
            List of comment dicts

        Raises:
            RecoverableError: On transient GitHub API failures
        """
        url = f"{GITHUB_API_BASE}/repos/{self.repo}/issues/{self.issue_number}/comments"
        comments = []
        page = 1

        while True:
            # Rate limiting
            self.rate_limiter.wait_for_core()

            # Circuit breaker
            try:
                response = self.circuit_breaker.call(
                    requests.get,
                    url,
                    headers=self.gh_headers(),
                    params={"per_page": 100, "page": page},
                    timeout=30,
                )
                response.raise_for_status()
            except requests.exceptions.Timeout:
                raise RecoverableError("GitHub API timeout")
            except requests.exceptions.HTTPError as e:
                if e.response.status_code in [502, 503, 504]:
                    raise RecoverableError(f"GitHub API unavailable: {e}")
                raise NonRecoverableError(f"GitHub API error: {e}")

            batch = response.json()
            comments.extend(batch)

            # Check for next page
            if "next" not in response.links:
                break
            page += 1

        return comments

    def extract_bus_blocks(self, body: str) -> List[str]:
        """
        Extract fenced bus blocks from comment body.

        Args:
            body: Comment markdown body

        Returns:
            List of bus block contents
        """
        pattern = re.compile(r"```(?:bus)?\n(.*?)```", re.DOTALL)
        return pattern.findall(body or "")

    def parse_bus_jsonl(self, block: str) -> List[Dict[str, Any]]:
        """
        Parse JSONL from bus block.

        Args:
            block: Bus block content

        Returns:
            List of parsed message dicts
        """
        messages = []
        for line_num, line in enumerate(block.strip().splitlines(), start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                messages.append(obj)
            except json.JSONDecodeError as e:
                print(
                    f"Warning: Line {line_num} invalid JSON (skipping): {e}\n  {line[:100]}"
                )
        return messages

    def gather_all_bus_messages(self) -> List[Dict[str, Any]]:
        """
        Fetch and parse all bus messages from issue.

        Returns:
            List of all bus messages
        """
        comments = self.fetch_issue_comments()
        all_messages = []

        for comment in comments:
            blocks = self.extract_bus_blocks(comment.get("body") or "")
            for block in blocks:
                all_messages.extend(self.parse_bus_jsonl(block))

        return all_messages

    def is_message_for_cg(self, msg: Dict[str, Any]) -> bool:
        """
        Check if message is directed to CG.

        Args:
            msg: Bus message dict

        Returns:
            True if message should be processed by CG
        """
        # Check schema version
        if msg.get("sop") not in ["v22.2", "v22.2.3"]:
            return False

        # Check message kind
        if msg.get("kind") != "message":
            return False

        # Check recipient
        to = msg.get("to", "")
        if to == "CG" or to == "ALL":
            return True

        # Check comma-separated list
        if "," in to:
            agents = [a.strip() for a in to.split(",")]
            if "CG" in agents:
                return True

        return False

    def derive_message_id(self, msg: Dict[str, Any]) -> str:
        """
        Derive unique identifier from message.

        Priority: idempotency_key > event_id > correlation_id

        Args:
            msg: Bus message dict

        Returns:
            Unique message identifier
        """
        return (
            msg.get("idempotency_key")
            or msg.get("event_id")
            or msg.get("correlation_id")
            or f"unknown-{uuid.uuid4()}"
        )

    def build_cg_reply(
        self, original: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Build CG reply message with adversarial analysis.

        Args:
            original: Original message to reply to

        Returns:
            CG reply message dict or None if already processed
        """
        original_id = self.derive_message_id(original)

        # Build idempotency key for this reply
        idempotency_key = f"cg:reply:{original_id}:{self.run_label}"

        # Check if already processed
        if self.idempotency_store.is_processed(idempotency_key):
            self.stats["skipped_duplicate"] += 1
            return None

        # Validate idempotency key format
        if not validate_idempotency_key(idempotency_key):
            print(f"Warning: Invalid idempotency_key format: {idempotency_key}")
            idempotency_key = f"cg:reply:sanitized-{uuid.uuid4().hex[:8]}:{self.run_label}"

        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        correlation_id = str(uuid.uuid4())

        body = original.get("body", {})
        directive = body.get("directive")
        summary = body.get("summary") or ""
        payload_pointer = body.get("payload_pointer")

        # === CG ANALYSIS LOGIC ===
        # In production, this would call actual CG reasoning
        # For now, simple heuristic based on directive and summary
        decision = "integrate"
        nnp_score = 0.65
        notes = "Stub analysis: Replace with actual CG adversarial/scientific/programmer reasoning."

        if directive:
            decision = "keep"
            nnp_score = 0.75
            notes = f"Directive '{directive}' identified. Execution pending validation."

        if "monetization" in summary.lower() or "research" in summary.lower():
            decision = "integrate"
            nnp_score = 0.68
            notes = "Research/monetization topic. Further analysis recommended."

        # Build reply
        reply = {
            "from": CG_AGENT_ID,
            "to": original.get("from") or "bus",
            "priority": original.get("priority") or "P2",
            "sop": "v22.2",
            "kind": "message",
            "ts": now,
            "correlation_id": correlation_id,
            "idempotency_key": idempotency_key,
            "stream": "coordination",
            "event_id": f"cg-reply-{int(time.time())}",
            "pointers": original.get("pointers") or [],
            "channel": f"issue-{self.issue_number}",
            "body": {
                "in_reply_to": original_id,
                "decision": decision,
                "nnp_score": nnp_score,
                "notes": notes,
                "meta": {
                    "run_label": self.run_label,
                    "original_priority": original.get("priority"),
                    "original_correlation_id": original.get("correlation_id"),
                },
            },
        }

        # If payload_pointer present, add analysis_pointer (in production: store analysis document)
        if payload_pointer:
            reply["body"]["analysis_pointer"] = (
                f"https://github.com/{self.repo}/issues/{self.issue_number}#cg-analysis-{original_id}"
            )

        return reply

    def process_message_with_retry(
        self, msg: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Process message with exponential backoff retry.

        Args:
            msg: Message to process

        Returns:
            CG reply message or None
        """
        original_id = self.derive_message_id(msg)
        first_attempt_ts = datetime.now(timezone.utc).isoformat()

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                # Validate signature if auto-pr directive
                validate_payload_signature_in_message(msg)

                # Build reply
                reply = self.build_cg_reply(msg)
                if reply is None:
                    return None  # Already processed

                # Mark as processed
                self.idempotency_store.mark_processed(
                    reply["idempotency_key"], {"status": "success"}
                )
                self.stats["processed"] += 1
                return reply

            except SecurityError as e:
                # Non-recoverable: security violation
                print(f"SECURITY ERROR for {original_id}: {e}")
                self.dead_letter_queue.add(
                    message=msg,
                    error_code="SECURITY_VIOLATION",
                    error_message=str(e),
                    retry_attempts=attempt,
                    first_attempt_ts=first_attempt_ts,
                )
                self.stats["failed_non_recoverable"] += 1
                return None

            except NonRecoverableError as e:
                # Non-recoverable: don't retry
                print(f"NON-RECOVERABLE ERROR for {original_id}: {e}")
                self.dead_letter_queue.add(
                    message=msg,
                    error_code="NON_RECOVERABLE",
                    error_message=str(e),
                    retry_attempts=attempt,
                    first_attempt_ts=first_attempt_ts,
                )
                self.stats["failed_non_recoverable"] += 1
                return None

            except RecoverableError as e:
                # Recoverable: retry with backoff
                if attempt < MAX_RETRIES:
                    backoff_seconds = RETRY_BACKOFF_BASE ** attempt
                    print(
                        f"RECOVERABLE ERROR for {original_id} (attempt {attempt}/{MAX_RETRIES}): {e}"
                    )
                    print(f"  Retrying in {backoff_seconds}s...")
                    time.sleep(backoff_seconds)
                else:
                    # Max retries exceeded: move to DLQ
                    print(
                        f"MAX RETRIES EXCEEDED for {original_id}: {e}"
                    )
                    self.dead_letter_queue.add(
                        message=msg,
                        error_code="MAX_RETRIES_EXCEEDED",
                        error_message=str(e),
                        retry_attempts=attempt,
                        first_attempt_ts=first_attempt_ts,
                    )
                    self.stats["failed_recoverable"] += 1
                    return None

        return None

    def build_status_message(
        self, processed_ids: List[str], errors: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Build STATUS message for bus.

        Args:
            processed_ids: List of processed idempotency_keys
            errors: List of error dicts

        Returns:
            STATUS message dict
        """
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        correlation_id = str(uuid.uuid4())
        idempotency_key = f"cg:status:issue-{self.issue_number}:{self.run_label}"

        return {
            "from": CG_AGENT_ID,
            "to": "bus",
            "priority": "P3",
            "sop": "v22.2",
            "kind": "status",
            "ts": now,
            "correlation_id": correlation_id,
            "idempotency_key": idempotency_key,
            "stream": "monitoring",
            "event_id": f"cg-status-{int(time.time())}",
            "pointers": [f"https://github.com/{self.repo}/issues/{self.issue_number}"],
            "channel": f"issue-{self.issue_number}",
            "body": {
                "status": "COMPLETE",
                "processed": processed_ids,
                "skipped": [f"{self.stats['skipped_duplicate']} duplicates"],
                "errors": errors,
                "summary": (
                    f"Processed {len(processed_ids)} CG-directed messages on issue #{self.issue_number}. "
                    f"Stats: {self.stats}"
                ),
                "meta": {
                    "run_label": self.run_label,
                    "cycle": self.run_label,  # Backward compatibility
                },
            },
            "verification": {
                "command": f"python3 cg_coordination_loop_v3.py --issue {self.issue_number} --run-label {self.run_label}",
                "output": f"Processed {len(processed_ids)} messages, {len(errors)} errors",
                "timestamp": now,
                "agent_id": CG_AGENT_ID,
            },
        }

    def run(self) -> Dict[str, Any]:
        """
        Execute coordination loop.

        Returns:
            Dict with replies, status, and stats
        """
        print(f"=== CG Coordination Loop v3 ===")
        print(f"Repository: {self.repo}")
        print(f"Issue: #{self.issue_number}")
        print(f"Run Label: {self.run_label}")
        print()

        # Phase 1: Gather all bus messages
        print("Phase 1: Fetching bus messages...")
        all_messages = self.gather_all_bus_messages()
        print(f"  Found {len(all_messages)} total bus messages")

        # Phase 2: Filter messages for CG
        print("Phase 2: Filtering messages for CG...")
        cg_messages = [m for m in all_messages if self.is_message_for_cg(m)]
        print(f"  Found {len(cg_messages)} messages directed to CG")

        # Phase 3: Process messages with retry
        print("Phase 3: Processing messages...")
        replies = []
        errors = []
        processed_ids = []

        for i, msg in enumerate(cg_messages, start=1):
            msg_id = self.derive_message_id(msg)
            print(f"  [{i}/{len(cg_messages)}] Processing {msg_id}...")

            reply = self.process_message_with_retry(msg)
            if reply:
                replies.append(reply)
                processed_ids.append(reply["idempotency_key"])
                print(f"    ✅ Reply generated: {reply['idempotency_key']}")
            else:
                if not self.idempotency_store.is_processed(
                    f"cg:reply:{msg_id}:{self.run_label}"
                ):
                    errors.append(
                        {
                            "idempotency_key": msg_id,
                            "error_code": "PROCESSING_FAILED",
                            "error_message": "See DLQ for details",
                        }
                    )
                    print(f"    ❌ Processing failed (moved to DLQ)")
                else:
                    print(f"    ⏭️  Already processed (skipped)")

        # Phase 4: Build STATUS message
        print("Phase 4: Building STATUS message...")
        status_msg = self.build_status_message(processed_ids, errors)
        print(f"  Status message: {status_msg['event_id']}")

        # Phase 5: Output results
        print("Phase 5: Outputting results...")
        print(f"\n{'='*60}")
        print("=== BEGIN BUS BLOCK TO POST TO ISSUE ===")
        print("```bus")
        for reply in replies:
            print(json.dumps(reply, separators=(",", ":")))
        print(json.dumps(status_msg, separators=(",", ":")))
        print("```")
        print("=== END BUS BLOCK TO POST TO ISSUE ===")
        print(f"{'='*60}\n")

        # Final statistics
        print("=== Final Statistics ===")
        print(f"Messages processed: {self.stats['processed']}")
        print(f"Duplicates skipped: {self.stats['skipped_duplicate']}")
        print(f"Errors (recoverable): {self.stats['failed_recoverable']}")
        print(f"Errors (non-recoverable): {self.stats['failed_non_recoverable']}")
        print()
        print(f"Idempotency store: {self.idempotency_store.stats()}")
        print(f"Rate limiter: {self.rate_limiter.stats()}")
        print(f"Circuit breaker: {self.circuit_breaker.stats()}")
        print(f"Dead letter queue: {self.dead_letter_queue.stats()}")

        return {
            "replies": replies,
            "status": status_msg,
            "stats": self.stats,
        }


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="CG Coordination Loop v3 - Production-Grade Implementation"
    )
    parser.add_argument(
        "--repo",
        default=REPO,
        help=f"GitHub repository (default: {REPO})",
    )
    parser.add_argument(
        "--issue",
        type=int,
        required=True,
        help="Issue number for bus communication",
    )
    parser.add_argument(
        "--run-label",
        required=True,
        help="Coordination cycle identifier (e.g., r001)",
    )
    args = parser.parse_args()

    try:
        loop = CGCoordinationLoop(
            repo=args.repo,
            issue_number=args.issue,
            run_label=args.run_label,
        )
        result = loop.run()
        sys.exit(0)
    except Exception as e:
        print(f"FATAL ERROR: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
