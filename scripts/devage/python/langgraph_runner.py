#!/usr/bin/env python3
"""
LangGraph Runner: consumes JSONL tasks and executes a simple graph.
Falls back to a lightweight loop if 'langgraph' is unavailable.
Integrates a truth-sentinel to block unverifiable claims.
"""
import os, sys, time, json, pathlib, subprocess
QUEUE = os.environ.get("DEVAGE_QUEUE", os.path.join("runtime", "queue", "tasks.jsonl"))
SENTINEL = os.path.join(os.path.dirname(__file__), "sentinel_truth_agent.py")
LOG_DIR = os.path.join("runtime", "logs")
pathlib.Path(LOG_DIR).mkdir(parents=True, exist_ok=True)

try:
    import importlib
    importlib.import_module("langgraph")
    has_langgraph = True
except Exception:
    has_langgraph = False

print(f"[LangGraphRunner] starting (langgraph={has_langgraph})", flush=True)

# Simple file-tail loop
seen_offsets = 0
while True:
    try:
        if not os.path.exists(QUEUE):
            time.sleep(5); continue
        with open(QUEUE, "r") as f:
            lines = f.readlines()
        new = lines[seen_offsets:]
        if not new:
            time.sleep(2); continue
        for line in new:
            seen_offsets += 1
            try:
                task = json.loads(line)
            except Exception:
                continue
            # Verify ground truth before running
            res = subprocess.run([sys.executable, SENTINEL, "--strict"], capture_output=True)
            if res.returncode != 0:
                print(f"[LangGraphRunner] BLOCKED by sentinel: {res.stdout.decode().strip()} {res.stderr.decode().strip()}")
                continue
            # Simulated node execution (replace with real graph execution)
            print(f"[LangGraphRunner] executing task {task.get('id')} from {task.get('source')}" , flush=True)
            # TODO: integrate Tu/agents via IPC or CLI hooks
    except Exception as e:
        print(f"[LangGraphRunner][ERROR] {e}", file=sys.stderr, flush=True)
        time.sleep(3)
