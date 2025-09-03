#!/usr/bin/env python3
"""
Simple CLI helper to run the BehalfNegotiationAgent once with a given target.

Usage:
  PYTHONPATH=. python3 -m aican.tools.behalf_cli --target tbt
"""
from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any, Dict

from aican.agents.registry import create_agent
from aican.state.models import create_initial_state


async def run_behalf_agent_async(target: str) -> Dict[str, Any]:
    agent = create_agent("behalf_negotiation")
    state = create_initial_state("wf_cli_behalf", f"Obtain {target} on behalf")
    state["tasks"].append(
        {
            "id": "t1",
            "description": target,
            "params": {"target": target},
        }
    )
    await agent.initialize()
    return await agent.run(state)


def run_behalf_agent(target: str) -> Dict[str, Any]:
    return asyncio.run(run_behalf_agent_async(target))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run BehalfNegotiationAgent")
    parser.add_argument(
        "--target", required=True, help="Target to obtain/confirm, e.g., tbt"
    )
    args = parser.parse_args()
    result = run_behalf_agent(args.target)
    print(
        json.dumps(
            {
                "completed": bool(result.get("completed")),
                "attempts": int(result.get("attempts") or 0),
                "artifact_id": (result.get("artifact") or {}).get("id"),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
