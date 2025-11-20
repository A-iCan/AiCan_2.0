"""
CG (Coordination Gateway) Orchestrator

Implements the CG agent's core responsibilities:
1. Read bus messages from Issue #216
2. Process DIRECTIVEs addressed to CG
3. Trigger GitHub Actions via /api/cg-relay
4. Post STATUS messages back to bus

Design Principles:
- Idempotent processing (via idempotency_key tracking)
- Stateless execution (correlations via correlation_id)
- Evidence-based verification (not status files)
- 0-regression guardrails (validation + tests)
"""

from typing import List, Dict, Any, Set, Optional
import json
import datetime as dt
import os
from dataclasses import dataclass
from pathlib import Path

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

# Import bus schema from existing implementation
from aican.orchestrator.bus_schema_v3 import (
    BusMessageV3,
    MessageType,
    Priority,
    Actor,
    create_status_message,
)


BUS_ISSUE_URL = "https://github.com/A-iCan/AiCan_2.0/issues/525"


@dataclass
class CGOrchestratorConfig:
    """Configuration for CG Orchestrator."""
    github_token: Optional[str] = None
    api_base_url: str = "https://api.aican.dev"  # Default, can be overridden
    bus_issue_number: int = 525
    dry_run: bool = False  # If True, don't actually trigger actions


class CGOrchestrator:
    """
    CG Orchestrator - Processes bus messages and triggers GitHub Actions.

    Responsibilities:
    1. Load bus messages from GitHub Issue
    2. Filter for DIRECTIVEs addressed to CG
    3. Process directives (idempotent)
    4. Trigger /api/cg-relay endpoint
    5. Post STATUS back to bus

    Example:
        >>> config = CGOrchestratorConfig(
        ...     github_token=os.getenv("GITHUB_TOKEN"),
        ...     dry_run=True
        ... )
        >>> orchestrator = CGOrchestrator(config)
        >>> messages = orchestrator.load_bus_messages_from_issue()
        >>> for msg in messages:
        ...     if msg.get("type") == "DIRECTIVE":
        ...         status = orchestrator.handle_directive(msg)
        ...         print(status.to_json())
    """

    def __init__(self, config: CGOrchestratorConfig):
        """
        Initialize CG Orchestrator.

        Args:
            config: Configuration for the orchestrator
        """
        self.config = config
        self.seen_keys: Set[str] = set()

    def load_bus_messages_from_issue(self) -> List[Dict[str, Any]]:
        """
        Load bus messages from GitHub Issue #216.

        Returns:
            List of bus messages (dicts)

        Note:
            This is a placeholder implementation. In production, this would:
            1. Use GitHub API to fetch issue comments
            2. Parse fenced code blocks with schema v3
            3. Validate each message
        """
        # TODO: Implement GitHub API integration
        # For now, return empty list (will be implemented when GitHub API is wired)
        return []

    def validate_bus_message(self, msg: Dict[str, Any]) -> None:
        """
        Validate a bus message against schema v3.

        Args:
            msg: Message dictionary to validate

        Raises:
            ValueError: If message is invalid
        """
        required_fields = [
            "schema", "type", "actor", "priority",
            "correlation_id", "idempotency_key",
            "target", "timestamp"
        ]

        for field in required_fields:
            if field not in msg:
                raise ValueError(f"Missing required field: {field}")

        if msg.get("schema") != "v3":
            raise ValueError(f"Invalid schema: {msg.get('schema')} (expected 'v3')")

        valid_types = ["STATUS", "DIRECTIVE", "COORDINATION", "ASSESSMENT", "TELEMETRY", "ACK"]
        if msg.get("type") not in valid_types:
            raise ValueError(f"Invalid type: {msg.get('type')}")

    def handle_directive(self, msg: Dict[str, Any]) -> Optional[BusMessageV3]:
        """
        Process a DIRECTIVE message.

        Args:
            msg: DIRECTIVE message dictionary

        Returns:
            STATUS message if processed, None if duplicate (idempotent)

        Raises:
            ValueError: If message is invalid
        """
        import time
        start_time = time.monotonic()

        # Validate message
        self.validate_bus_message(msg)

        if msg.get("type") != "DIRECTIVE":
            raise ValueError(f"Expected DIRECTIVE, got {msg.get('type')}")

        # Check if this directive is for CG
        target = msg.get("target", [])
        if not isinstance(target, list):
            target = [target]

        if "CG" not in target and "ALL" not in target:
            # Not for us, skip
            return None

        # Idempotency check
        idem_key = msg.get("idempotency_key")
        if idem_key in self.seen_keys:
            # Already processed, skip
            return None

        self.seen_keys.add(idem_key)

        # Generate new correlation_id for this processing
        correlation_id = self._generate_correlation_id()

        # Extract directive details
        metadata = msg.get("metadata", {})
        pointers = msg.get("pointers", {})

        # Build payload for /api/cg-relay
        payload = {
            "event_type": "coordination-dispatch",
            "payload": {
                "source": "CG",
                "correlation_id": correlation_id,
                "idempotency_key": idem_key,
                "issue": self.config.bus_issue_number,
                "pointers": [BUS_ISSUE_URL] + (
                    list(pointers.values()) if isinstance(pointers, dict) else []
                ),
                "directive_kind": metadata.get("directive", "RUN_EXPERIMENT"),
                "hypothesis_id": metadata.get("hypothesis_id"),
                "experiment_id": metadata.get("experiment_id"),
                "branch": metadata.get("branch"),
            }
        }

        # Trigger /api/cg-relay
        if not self.config.dry_run:
            self._trigger_cg_relay(payload)

        # Calculate latency
        latency_ms = (time.monotonic() - start_time) * 1000

        # Create STATUS message
        status = create_status_message(
            actor=Actor.CG,
            correlation_id=correlation_id,
            priority=Priority(msg.get("priority", "P2")),
            status="dispatched",
            pointers={
                "bus": BUS_ISSUE_URL,
            },
            target=["ALL"],
            notes=f"Processed DIRECTIVE: {msg.get('event', 'unknown')} (correlation: {msg.get('correlation_id', 'N/A')}). "
                  f"{'[DRY RUN] ' if self.config.dry_run else ''}Dispatched via /api/cg-relay",
            sop_version="v25.1"
        )

        # Add experiment tracking metadata if present
        if metadata.get("hypothesis_id") or metadata.get("experiment_id"):
            status.metadata.update({
                "hypothesis_id": metadata.get("hypothesis_id"),
                "experiment_id": metadata.get("experiment_id"),
                "result": "dispatched",
                "dry_run": self.config.dry_run,
            })

        # Add metrics (latency tracking for H1/E1 validation)
        if "metrics" not in status.metadata:
            status.metadata["metrics"] = {}
        status.metadata["metrics"]["cg_directive_latency_ms"] = latency_ms
        status.metadata["details"] = status.metadata.get("details", {})
        status.metadata["details"]["idempotency_key"] = idem_key

        return status

    def _generate_correlation_id(self) -> str:
        """
        Generate a new correlation ID for CG.

        Returns:
            Correlation ID string (e.g., "cg-20251116-abc123")
        """
        import uuid
        now = dt.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        short_uuid = uuid.uuid4().hex[:6]
        return f"cg-{now}-{short_uuid}"

    def _trigger_cg_relay(self, payload: Dict[str, Any]) -> None:
        """
        Trigger /api/cg-relay endpoint to dispatch GitHub Action.

        Args:
            payload: Dispatch payload

        Raises:
            RuntimeError: If requests library is not available
            requests.HTTPError: If API call fails
        """
        if not REQUESTS_AVAILABLE:
            raise RuntimeError(
                "requests library not available. Install with: pip install requests"
            )

        url = f"{self.config.api_base_url}/api/cg-relay"

        # TODO: Add authentication headers if github_token is provided
        headers = {}
        if self.config.github_token:
            headers["Authorization"] = f"Bearer {self.config.github_token}"

        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=10
        )
        response.raise_for_status()

    def post_status_to_issue(self, status: BusMessageV3) -> None:
        """
        Post a STATUS message to GitHub Issue #216.

        Args:
            status: STATUS message to post

        Note:
            This is a placeholder. In production, this would:
            1. Use GitHub API to post a comment
            2. Format as fenced JSON block with schema v3
            3. Handle rate limiting and errors
        """
        # TODO: Implement GitHub API integration
        # For now, just print to console
        print(f"[CG Orchestrator] STATUS to post to Issue #{self.config.bus_issue_number}:")
        print("```bus")
        print(status.to_json(indent=2))
        print("```")


# Example usage
if __name__ == "__main__":
    # Example: Process a DIRECTIVE message (dry run)
    config = CGOrchestratorConfig(dry_run=True)
    orchestrator = CGOrchestrator(config)

    # Sample DIRECTIVE message
    directive = {
        "schema": "v3",
        "type": "DIRECTIVE",
        "actor": "SYSTEM",
        "priority": "P0",
        "correlation_id": "system-20251116-000001",
        "idempotency_key": "system-directive-h1-e1-cg-orchestrator",
        "target": ["CG"],
        "timestamp": dt.datetime.utcnow().isoformat() + "Z",
        "event": "coordination:run_experiment",
        "pointers": {
            "issue": BUS_ISSUE_URL
        },
        "metadata": {
            "directive": "RUN_EXPERIMENT",
            "hypothesis_id": "H1",
            "experiment_id": "E1",
            "branch": "feature/h1-e1-cg-orchestrator"
        },
        "notes": "Run H1/E1: CG orchestrator handles DIRECTIVE → STATUS"
    }

    # Process directive
    status = orchestrator.handle_directive(directive)
    if status:
        orchestrator.post_status_to_issue(status)
        print("\n✓ DIRECTIVE processed successfully")
    else:
        print("\n✗ DIRECTIVE was duplicate or not for CG")
