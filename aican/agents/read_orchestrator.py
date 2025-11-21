"""
ReadOrchestrator – enforces tier usage and logs directives emitted by AiCan Read.

This is the first step toward full Bus v3 orchestration for the Read pipeline.
It ingests DIRECTIVE messages targeted at ``agent:read_orchestrator`` and
records monthly usage so tier violations can be surfaced (or blocked) before
expensive story generation occurs.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from aican.agents.base_agent import BaseAgent
from aican.agents.io.team_bus_schema import BusMessage, MessageState

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReadDirective:
    """Normalized directive payload emitted by the Read API."""

    directive_id: str
    story_id: str
    prompt: str
    reading_level: Optional[str]
    pages: int
    user_id: str
    tier: str
    metadata: Dict[str, Any]


class ReadOrchestrator(BaseAgent):
    """
    Minimal orchestrator responsible for recording usage + gatekeeping tiers.

    Future work (documented in docs/READ_BUS_V3_INTEGRATION.md) will extend this
    class to trigger the actual Gemini/Imagen generation workflow and publish
    ACK/STATUS updates per directive. For now it provides the enforcement layer
    demanded in Issue #2405 and emits structured decision logs for auditing.
    """

    AGENT_ID = "agent:read_orchestrator"
    DEFAULT_USAGE_PATH = Path("apps/read/data/orchestrator/usage_tracker.json")
    DEFAULT_DECISIONS_PATH = Path("apps/read/data/orchestrator/decisions.jsonl")

    TIER_LIMITS: Dict[str, Dict[str, Optional[int]]] = {
        "starter": {"stories_per_month": 10, "pages_per_story": 10},
        "creator": {"stories_per_month": 50, "pages_per_story": 20},
        "studio": {"stories_per_month": None, "pages_per_story": 20},
    }

    def __init__(
        self,
        agent_id: str = AGENT_ID,
        usage_store: Optional[Path] = None,
        decision_log: Optional[Path] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(agent_id=agent_id, **kwargs)
        self.usage_store = Path(usage_store or self.DEFAULT_USAGE_PATH)
        self.decision_log = Path(decision_log or self.DEFAULT_DECISIONS_PATH)
        self.usage_store.parent.mkdir(parents=True, exist_ok=True)
        self.decision_log.parent.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    # BaseAgent overrides
    # ------------------------------------------------------------------ #

    def _execute_tasks(self, messages: List[BusMessage]) -> Dict[str, Any]:
        start = time.time()
        tasks_completed: List[str] = []
        tasks_failed: List[str] = []
        errors: List[str] = []

        for message in messages:
            # Only attempt to handle NEW messages to avoid double-counting.
            if message.state != MessageState.NEW:
                continue

            claimed = self._claim_message(message)
            if not claimed:
                continue

            try:
                directive = self._parse_directive(message)
                usage_record = self._record_usage(directive)
                self._append_decision_log(message, directive, usage_record)
                tasks_completed.append(message.message_id)
            except Exception as exc:  # pragma: no cover (logged for audit)
                logger.exception("Failed to process Read directive %s", message.message_id)
                tasks_failed.append(message.message_id)
                errors.append(f"{message.message_id}: {exc}")

        return {
            "tasks_completed": tasks_completed,
            "tasks_failed": tasks_failed,
            "errors": errors,
            "execution_time_seconds": round(time.time() - start, 3),
        }

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _parse_directive(self, message: BusMessage) -> ReadDirective:
        """Parse the JSON body of a Read DIRECTIVE into a structured dataclass."""
        try:
            payload = json.loads(message.body)
        except json.JSONDecodeError as exc:
            raise ValueError("Directive body must be valid JSON") from exc

        required_fields = ["directive_id", "story_id", "prompt", "pages", "user_id", "tier"]
        missing = [field for field in required_fields if field not in payload]
        if missing:
            raise ValueError(f"Directive missing required fields: {missing}")

        pages = int(payload["pages"])
        if pages <= 0:
            raise ValueError("pages must be greater than zero")

        tier = payload["tier"].lower()
        if tier not in self.TIER_LIMITS:
            raise ValueError(f"Unknown tier '{tier}'")

        reading_level = payload.get("reading_level")
        metadata = payload.get("metadata", {})

        return ReadDirective(
            directive_id=payload["directive_id"],
            story_id=payload["story_id"],
            prompt=payload["prompt"],
            reading_level=reading_level,
            pages=pages,
            user_id=payload["user_id"],
            tier=tier,
            metadata=metadata,
        )

    def _record_usage(self, directive: ReadDirective) -> Dict[str, Any]:
        """Persist per-user usage and enforce tier limits."""
        usage = self._load_usage()
        month_key = datetime.now(timezone.utc).strftime("%Y-%m")
        user_record = usage.setdefault(directive.user_id, {})
        month_record = user_record.setdefault(month_key, {"stories": 0, "pages_generated": 0})

        limits = self.TIER_LIMITS[directive.tier]
        stories_limit = limits["stories_per_month"]
        pages_limit = limits["pages_per_story"]

        # Validate per-story limit
        if pages_limit is not None and directive.pages > pages_limit:
            raise ValueError(
                f"Requested {directive.pages} pages but tier '{directive.tier}' allows max {pages_limit}"
            )

        # Validate per-month story limit
        projected_story_count = month_record["stories"] + 1
        if stories_limit is not None and projected_story_count > stories_limit:
            raise ValueError(
                f"Tier '{directive.tier}' monthly quota exceeded "
                f"({projected_story_count}/{stories_limit} stories)"
            )

        # Record usage
        month_record["stories"] = projected_story_count
        month_record["pages_generated"] += directive.pages

        self._save_usage(usage)

        return {
            "month_key": month_key,
            "stories_this_month": month_record["stories"],
            "pages_this_month": month_record["pages_generated"],
        }

    def _append_decision_log(
        self,
        message: BusMessage,
        directive: ReadDirective,
        usage_record: Dict[str, Any],
    ) -> None:
        """Append a structured decision entry for auditing and MergeProof reviews."""
        entry = {
            "decision_id": str(uuid.uuid4()),
            "message_id": message.message_id,
            "directive_id": directive.directive_id,
            "story_id": directive.story_id,
            "tier": directive.tier,
            "user_id": directive.user_id,
            "pages": directive.pages,
            "usage": usage_record,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metadata": directive.metadata,
        }
        with self.decision_log.open("a", encoding="utf-8") as fp:
            fp.write(json.dumps(entry) + "\n")

    def _load_usage(self) -> Dict[str, Any]:
        if not self.usage_store.exists():
            return {}
        try:
            return json.loads(self.usage_store.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            logger.warning("Usage tracker file corrupted, re-initializing %s", self.usage_store)
            return {}

    def _save_usage(self, usage: Dict[str, Any]) -> None:
        tmp_path = self.usage_store.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(usage, indent=2), encoding="utf-8")
        tmp_path.replace(self.usage_store)


def main() -> None:
    """
    Convenience CLI entry point.

    Example:
        python -m aican.agents.read_orchestrator --cycles 1
    """
    import argparse

    parser = argparse.ArgumentParser(description="Run ReadOrchestrator once or in a loop.")
    parser.add_argument("--cycles", type=int, default=1, help="Number of run cycles before exiting")
    args = parser.parse_args()

    orchestrator = ReadOrchestrator()
    orchestrator.run_until_idle(max_cycles=args.cycles)


if __name__ == "__main__":
    main()

