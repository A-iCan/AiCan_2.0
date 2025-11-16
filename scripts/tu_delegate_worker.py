#!/usr/bin/env python3
"""
Tu Delegate Worker
==================

Lightweight worker that:
- Reads Bus v3 messages from DevAge/bus/message_bus.jsonl
- Finds PENDING EXECUTE directives (role=TU)
- Validates agent via agents_registry.yaml
- Invokes agent.execute(payload) asynchronously if supported
- Writes RUNNING/COMPLETED/FAILED status updates back to the Bus
"""

import asyncio
import json
from pathlib import Path
from typing import Set
from datetime import datetime, timezone

from aican.bus.message_v3 import (
    BusReader,
    BusWriter,
    MessageStatus,
    DirectiveKind,
    Result,
    new_message,
    Pointer,
    PointerType,
    Directive,
)
from aican.runtime.agent_registry import AgentRegistry


BUS_PATH = Path("DevAge/bus/message_bus.jsonl")
POLL_INTERVAL_SEC = 1.0
HEARTBEAT_INTERVAL = 60  # seconds


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def post_status(writer: BusWriter, summary: str, status: MessageStatus = MessageStatus.RUNNING):
    try:
        msg = new_message(
            role="TU-WORKER",
            agent="tu_delegate_worker",
            priority=3,
            pointers=[Pointer(type=PointerType.INTERNAL, url="internal://tu/worker", label="tu-worker")],
            directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={"summary": summary}),
        )
        writer.write(msg.update_status(status, Result(summary=summary)))
    except Exception:
        pass


async def process_message(registry: AgentRegistry, writer: BusWriter, msg):
    """Process a single TU EXECUTE message."""
    try:
        agent_id = msg.agent
        if not registry.get(agent_id):
            fail_result = Result(
                summary=f"Agent not found in registry: {agent_id}",
                error="AGENT_NOT_FOUND",
            )
            writer.write(msg.update_status(MessageStatus.FAILED, fail_result))
            return

        # Mark RUNNING
        writer.write(msg.update_status(MessageStatus.RUNNING))

        # Instantiate agent
        agent = registry.instantiate(agent_id)

        # Extract payload from directive
        payload = msg.directive.payload.get("payload", {})

        # Build minimal inputs expected by many agents
        messages = [{"role": "user", "content": json.dumps(payload)}]
        context = {"correlation_id": msg.correlation_id}

        # Execute agent if async execute is available
        if hasattr(agent, "execute"):
            result = await agent.execute(messages=messages, context=context)  # type: ignore
            ok = True
            result_summary = "Agent execution complete"
        else:
            result = {"note": "Agent has no execute() method"}
            ok = False
            result_summary = "Agent does not support execute()"

        status = MessageStatus.COMPLETED if ok else MessageStatus.FAILED
        writer.write(
            msg.update_status(
                status,
                Result(
                    summary=result_summary,
                    metrics={"duration_ms": 0},
                ),
            )
        )
    except Exception as e:
        writer.write(
            msg.update_status(
                MessageStatus.FAILED,
                Result(summary="Unhandled worker error", error=str(e)),
            )
        )


async def main():
    """Polling loop with guards and heartbeat."""
    BUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not BUS_PATH.exists():
        BUS_PATH.touch()

    reader = BusReader(BUS_PATH)
    writer = BusWriter(BUS_PATH)

    # Startup READY status
    post_status(writer, summary="TU worker READY", status=MessageStatus.RUNNING)

    registry = AgentRegistry()
    processed_keys: Set[str] = set()
    last_heartbeat = 0.0

    while True:
        # heartbeat
        if (asyncio.get_event_loop().time() - last_heartbeat) > HEARTBEAT_INTERVAL:
            post_status(writer, summary="TU worker heartbeat", status=MessageStatus.RUNNING)
            last_heartbeat = asyncio.get_event_loop().time()

        messages = reader.read_all(schema_filter="v3")
        for msg in messages:
            try:
                if (
                    msg.role == "TU"
                    and msg.status == MessageStatus.PENDING
                    and msg.directive.kind == DirectiveKind.EXECUTE
                ):
                    key = f"{msg.idempotency_key}:{msg.correlation_id}"
                    if key in processed_keys:
                        continue
                    processed_keys.add(key)
                    await process_message(registry, writer, msg)
            except Exception:
                continue
        await asyncio.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    asyncio.run(main())
