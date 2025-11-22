#!/usr/bin/env python3
import datetime
import time
from pathlib import Path


AGENT_NAME = "simple_agent"
ROOT_DIR = Path("/Users/nguythe/DevAge")
LOG_PATH = ROOT_DIR / "agent_log.txt"


def log(message: str) -> None:
    """Append a timestamped line to the agent log."""
    now = datetime.datetime.now().isoformat()
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(f"[{now}] [{AGENT_NAME}] {message}\n")


def simple_agent() -> None:
    """
    Minimal long-running agent.

    - Emits a heartbeat to stdout every 60s
    - Appends a heartbeat line to agent_log.txt
    """
    log("Starting heartbeat loop.")
    print(f"{AGENT_NAME} starting heartbeat loop...", flush=True)
    while True:
        now = datetime.datetime.now().isoformat()
        heartbeat_msg = f"Heartbeat at {now}"
        print(heartbeat_msg, flush=True)
        log(heartbeat_msg)
        time.sleep(60)


if __name__ == "__main__":
    simple_agent()


