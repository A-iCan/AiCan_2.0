#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List

from aican.agents.runtime_guard import check_core_agents


def _default_bus_path() -> Path:
	# Prefer DevAge bus path if present; otherwise write to local .bus.jsonl
	candidates = [
		Path("/Users/nguythe/DevAge/bus/message_bus.jsonl"),
		Path("bus/message_bus.jsonl"),
		Path(".bus.jsonl"),
	]
	for c in candidates:
		if c.parent.exists():
			return c
	return Path(".bus.jsonl")


def _write_bus_line(bus_path: Path, obj: Dict[str, Any]) -> None:
	bus_path.parent.mkdir(parents=True, exist_ok=True)
	with bus_path.open("a", encoding="utf-8") as f:
		f.write(json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + "\n")


def main() -> None:
	statuses = check_core_agents()
	corr_id = f"agent-status-{int(time.time())}"
	bus_path = _default_bus_path()

	for s in statuses:
		msg = {
			"schema": "v3",
			"type": "STATUS",
			"priority": "P0" if s.name in ("gmail_product_agent", "product_agent_h59") else "P1",
			"correlation_id": corr_id,
			"from": "CG_AGENT_RUNTIME_GUARD",
			"to": ["TEAM"],
			"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(s.last_checked_at)),
			"event": "AGENT_RUNTIME_STATUS",
			"payload": {
				"agent_name": s.name,
				"is_running": s.is_running,
				"expected_process_hint": s.expected_process_hint,
				"evidence": s.evidence,
			},
		}
		_write_bus_line(bus_path, msg)

	print(f"Wrote {len(statuses)} status messages to {bus_path}")


if __name__ == "__main__":
	main()


