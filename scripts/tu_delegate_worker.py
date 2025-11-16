#!/usr/bin/env python3
"""
Tu Delegate Worker
==================

Reads Bus v3 messages, executes TU EXECUTE directives via agents_registry,
and emits RUNNING/COMPLETED/FAILED updates. Includes startup bus guard and heartbeats.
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
HEARTBEAT_INTERVAL = 60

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
    try:
        agent_id = msg.agent
        if not registry.get(agent_id):
            writer.write(msg.update_status(MessageStatus.FAILED, Result(summary=f"Agent not found: {agent_id}", error="AGENT_NOT_FOUND")))
            return
        writer.write(msg.update_status(MessageStatus.RUNNING))
        agent = registry.instantiate(agent_id)
        payload = msg.directive.payload.get("payload", {})
        messages = [{"role":"user","content": json.dumps(payload)}]
        context = {"correlation_id": msg.correlation_id}
        if hasattr(agent, "execute"):
            await agent.execute(messages=messages, context=context)  # type: ignore
            writer.write(msg.update_status(MessageStatus.COMPLETED, Result(summary="Agent execution complete")))
        else:
            writer.write(msg.update_status(MessageStatus.FAILED, Result(summary="Agent does not support execute()")))
    except Exception as e:
        writer.write(msg.update_status(MessageStatus.FAILED, Result(summary="Unhandled worker error", error=str(e))))

async def main():
    BUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not BUS_PATH.exists():
        BUS_PATH.touch()
    reader = BusReader(BUS_PATH)
    writer = BusWriter(BUS_PATH)
    post_status(writer, "TU worker READY", MessageStatus.RUNNING)
    registry = AgentRegistry()
    processed: Set[str] = set()
    last_hb = 0.0
    loop = asyncio.get_event_loop()
    while True:
        if (loop.time() - last_hb) > HEARTBEAT_INTERVAL:
            post_status(writer, "TU worker heartbeat", MessageStatus.RUNNING)
            last_hb = loop.time()
        for m in reader.read_all(schema_filter="v3"):
            try:
                if m.role == "TU" and m.status == MessageStatus.PENDING and m.directive.kind == DirectiveKind.EXECUTE:
                    key = f"{m.idempotency_key}:{m.correlation_id}"
                    if key in processed:
                        continue
                    processed.add(key)
                    await process_message(registry, writer, m)
            except Exception:
                continue
        await asyncio.sleep(POLL_INTERVAL_SEC)

if __name__ == "__main__":
    asyncio.run(main())
