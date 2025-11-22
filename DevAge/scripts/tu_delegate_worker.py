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
import time
from pathlib import Path
from typing import Set

from aican.bus.message_v3 import (
    BusReader,
    BusWriter,
    MessageStatus,
    DirectiveKind,
    Result,
)
from aican.runtime.agent_registry import AgentRegistry


BUS_PATH = Path("DevAge/bus/message_bus.jsonl")
POLL_INTERVAL_SEC = 1.0


async def process_message(registry: AgentRegistry, writer: BusWriter, msg):
    """Process a single TU EXECUTE message."""
    try:
        agent_id = msg.agent
        if not registry.get(agent_id):
            # Mark as FAILED with error result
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
                    # Keep result small; downstream can persist if needed
                    # We avoid embedding heavy objects directly on the bus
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
    """Polling loop."""
    reader = BusReader(BUS_PATH)
    writer = BusWriter(BUS_PATH)
    registry = AgentRegistry()

    processed_keys: Set[str] = set()

    while True:
        messages = reader.read_all(schema_filter="v3")
        for msg in messages:
            # Filter: TU role, PENDING, EXECUTE directives only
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
                # Skip malformed
                continue
        await asyncio.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    asyncio.run(main())


