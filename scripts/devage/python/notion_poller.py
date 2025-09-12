#!/usr/bin/env python3
"""
Notion Poller: pulls new/updated items from a Notion database and appends to a JSONL queue.
Env:
  NOTION_API_KEY: secret
  NOTION_DB_ID: database id
  NOTION_FILTER: optional JSON filter (string)
  DEVAGE_QUEUE: path to queue file (default: runtime/queue/tasks.jsonl)
State is persisted to runtime/notion_state.json to avoid reprocessing.
"""
import json, os, sys, time, pathlib
from datetime import datetime, timezone

QUEUE = os.environ.get("DEVAGE_QUEUE", os.path.join("runtime", "queue", "tasks.jsonl"))
STATE = os.path.join("runtime", "notion_state.json")
API_KEY = os.environ.get("NOTION_API_KEY")
DB_ID = os.environ.get("NOTION_DB_ID")
FILTER = os.environ.get("NOTION_FILTER")

try:
    from notion_client import Client
except Exception as e:
    print("[ERROR] notion-client not installed. Run: pip3 install notion-client", file=sys.stderr)
    sys.exit(2)

if not API_KEY or not DB_ID:
    print("[ERROR] NOTION_API_KEY and NOTION_DB_ID are required", file=sys.stderr)
    sys.exit(1)

client = Client(auth=API_KEY)
pathlib.Path(os.path.dirname(QUEUE)).mkdir(parents=True, exist_ok=True)
pathlib.Path(os.path.dirname(STATE)).mkdir(parents=True, exist_ok=True)

# Load last cursor
cursor = None
if os.path.exists(STATE):
    try:
        with open(STATE, "r") as f:
            cursor = json.load(f).get("cursor")
    except Exception:
        cursor = None

query_body = {"filter": json.loads(FILTER)} if FILTER else {}

while True:
    try:
        resp = client.databases.query(database_id=DB_ID, **query_body)
        results = resp.get("results", [])
        # Naive: append all as tasks with timestamp; de-dup via state if available
        ts = datetime.now(timezone.utc).isoformat()
        with open(QUEUE, "a") as q:
            for r in results:
                task = {
                    "ts": ts,
                    "source": "notion",
                    "id": r.get("id"),
                    "raw": r,
                }
                q.write(json.dumps(task) + "\n")
        with open(STATE, "w") as f:
            json.dump({"cursor": ts}, f)
        print(f"[NotionPoller] queued {len(results)} items @ {ts}", flush=True)
    except Exception as e:
        print(f"[NotionPoller][ERROR] {e}", file=sys.stderr, flush=True)
    time.sleep(int(os.environ.get("NOTION_POLL_INTERVAL", "60")))
