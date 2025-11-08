#!/usr/bin/env python3
import os, sys, json, time, asyncio, sqlite3
from datetime import datetime, timezone

# CRITICAL: Add project root to Python path for imports
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# DEBUG mode for verbose logging
DEBUG = os.getenv("DEBUG", "0") == "1"

# Import your subagents (already in repo)
from aican.agents.claude_developer_subagent import ClaudeDeveloperSubagent
from aican.agents.claude_code_subagent import ClaudeCodeSubagent
from aican.agents.chatgpt_subagent import ChatGPTSubagent
from aican.agents.github_copilot_subagent import GitHubCopilotSubagent
from aican.agents.cursor_subagent import CursorSubagent
from aican.agents.base import Message, AgentContext, AgentResponse
try:
    from aican.agents.gemini_subagent import GeminiSubagent
    HAS_GEMINI = True
except Exception:
    HAS_GEMINI = False

# Import adapter to resolve abstract method error
from aican.core.agent_adapter import AgentAdapter

BUS_PATH = os.environ.get("AICAN_BUS", "bus/message_bus.jsonl")
STATE_DB = "aican/state/agent_state.db"

# Wrap agents with adapter to implement execute() method
AGENTS = [
    AgentAdapter(ClaudeDeveloperSubagent()),
    AgentAdapter(ClaudeCodeSubagent()),
    AgentAdapter(ChatGPTSubagent()),
    AgentAdapter(GitHubCopilotSubagent()),
    AgentAdapter(CursorSubagent())
] + ([AgentAdapter(GeminiSubagent())] if HAS_GEMINI else [])


def _build_payload_from_response(res: AgentResponse | None) -> dict:
    """Convert an AgentResponse into a serialisable payload."""
    if res is None:
        return {}

    payload: dict = {}

    message = getattr(res, "message", None)
    if message is not None:
        payload["message"] = message.model_dump()

    tool_invocations = getattr(res, "tool_invocations", None)
    if tool_invocations:
        payload["tool_invocations"] = [ti.model_dump() for ti in tool_invocations]

    metadata = getattr(res, "metadata", None)
    if metadata:
        payload["metadata"] = metadata

    completed = getattr(res, "completed", None)
    if completed is not None:
        payload["completed"] = completed

    return payload

# Improved routing: handles both string and array "to" fields
def route(agent_id:str, evt:dict)->bool:
    """Route event to agent if 'to' matches agent_id while ignoring self-emitted events."""
    if evt.get("from") == agent_id:
        return False

    to_field = evt.get("to", "ALL")
    if isinstance(to_field, list):
        return agent_id in to_field or "ALL" in to_field
    return to_field in ("ALL", agent_id)

# SQLite helper with better concurrency handling
def get_db_connection():
    """Get SQLite connection with timeout and WAL mode for better concurrency"""
    con = sqlite3.connect(STATE_DB, timeout=5.0)
    con.execute("PRAGMA journal_mode=WAL")
    return con

def seen(event_id:str)->bool:
    try:
        con = get_db_connection()
        cur = con.cursor()
        cur.execute("SELECT 1 FROM processed_events WHERE event_id = ?", (event_id,))
        ok = cur.fetchone() is not None
        con.close()
        return ok
    except sqlite3.OperationalError:
        return False  # Assume unseen on lock timeout

def mark_seen(event_id:str):
    try:
        con = get_db_connection()
        cur = con.cursor()
        cur.execute("INSERT OR IGNORE INTO processed_events(event_id, processed_at) VALUES(?, ?)",
                    (event_id, datetime.now(timezone.utc).isoformat()))
        con.commit()
        con.close()
    except sqlite3.OperationalError as e:
        if DEBUG:
            print(f"[DB] Failed to mark_seen: {e}", flush=True)

def heartbeat(agent_id:str):
    try:
        con = get_db_connection()
        cur = con.cursor()
        cur.execute("INSERT OR REPLACE INTO heartbeats(agent_id, last_beat) VALUES(?, ?)",
                    (agent_id, datetime.now(timezone.utc).isoformat()))
        con.commit()
        con.close()
    except sqlite3.OperationalError as e:
        if DEBUG:
            print(f"[DB] Failed to heartbeat: {e}", flush=True)

async def handle_agent(agent):
    """
    Process message bus events for this agent.
    - Idempotent: uses event_id to ensure no double-processing
    - TASK-aware: recognizes "type": "TASK" events as high-priority
    - Responsive: posts STATUS back for each processed event
    """
    agent_id = getattr(agent, "agent_id", "unknown")
    last_size = 0
    tasks_processed = 0

    if DEBUG:
        print(f"[{agent_id}] Agent handler started", flush=True)

    while True:
        try:
            heartbeat(agent_id)
            if not os.path.exists(BUS_PATH):
                await asyncio.sleep(1)
                continue

            size = os.path.getsize(BUS_PATH)
            if size < last_size:  # rotated
                last_size = 0

            if size > last_size:
                with open(BUS_PATH, "r", encoding="utf-8") as f:
                    f.seek(last_size)
                    for line in f:
                        try:
                            evt = json.loads(line.strip())
                        except Exception as e:
                            if DEBUG:
                                print(f"[{agent_id}] JSON parse error: {e}", flush=True)
                            continue

                        eid = evt.get("event_id") or evt.get("id") or ""
                        evt_type = evt.get("type", "UNKNOWN")
                        evt_to = evt.get("to", "ALL")

                        # Skip STATUS messages and responses to prevent echo loops
                        if evt_type == "STATUS":
                            if eid:
                                mark_seen(eid)
                            continue

                        if evt.get("in_response_to"):
                            if eid:
                                mark_seen(eid)
                            continue

                        # Check if already processed
                        if eid and seen(eid):
                            continue

                        # Check if routed to this agent
                        if not route(agent_id, evt):
                            continue

                        # Log task reception
                        if evt_type == "TASK":
                            corr_id = evt.get("correlation_id", "N/A")
                            if DEBUG:
                                print(f"[{agent_id}] Processing TASK (corr_id={corr_id})", flush=True)
                            tasks_processed += 1

                        try:
                            # Build message envelope from event payload
                            payload = evt.get("payload") or evt.get("note", "")
                            messages = [
                                Message(content=str(payload), role="user", metadata={"event": evt})
                            ]
                            ctx = AgentContext(
                                agent_id=agent_id,
                                session_id=evt.get("correlation_id"),
                                metadata=evt
                            )

                            # Execute agent's handler
                            res = None
                            if hasattr(agent, "execute"):
                                if asyncio.iscoroutinefunction(agent.execute):
                                    res = await agent.execute(messages, ctx)
                                else:
                                    loop = asyncio.get_running_loop()
                                    res = await loop.run_in_executor(None, agent.execute, messages, ctx)

                            response_payload = _build_payload_from_response(res)
                            should_emit = evt_type == "TASK" or bool(response_payload)

                            if should_emit:
                                response_id = f"{agent_id}-response-{int(time.time()*1000)}"
                                out = {
                                    "sop": "v24.1",
                                    "from": agent_id,
                                    "to": "ALL",
                                    "type": "STATUS",
                                    "priority": "P1" if evt_type == "TASK" else "P2",
                                    "ts": datetime.now(timezone.utc).isoformat(),
                                    "correlation_id": evt.get("correlation_id", ""),
                                    "event_id": response_id,
                                    "in_response_to": eid,
                                    "stream": "system",
                                    "payload": {
                                        "task_type": evt_type,
                                        **response_payload
                                    }
                                }
                                with open(BUS_PATH, "a", encoding="utf-8") as w:
                                    w.write(json.dumps(out) + "\n")

                        except Exception as e:
                            if DEBUG:
                                print(f"[{agent_id}] Execution error: {e}", flush=True)
                        finally:
                            # Ensure each event is marked as processed
                            if eid:
                                mark_seen(eid)

            last_size = size
            await asyncio.sleep(0.5)

        except Exception as e:
            if DEBUG:
                print(f"[{agent_id}] Loop error: {e}", flush=True)
            await asyncio.sleep(1)

async def main():
    await asyncio.gather(*[handle_agent(a) for a in AGENTS])

if __name__ == "__main__":
    asyncio.run(main())
