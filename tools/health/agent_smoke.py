#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Honest agent smoke: instantiate, execute real task, validate behavior.
Writes report to tools/health/agent_smoke_report.json
"""
import asyncio
import importlib
import json
import os
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aican.core.execution_contracts import normalize_state, run_guarded

REPORT = Path(__file__).parent / "agent_smoke_report.json"


def load_registry():
    mod = importlib.import_module("aican.agents.registry")
    return getattr(mod, "AGENT_REGISTRY"), getattr(mod, "create_agent")


async def probe(agent_type, create_agent):
    try:
        agent = create_agent(agent_type)
    except Exception as e:
        return {
            "agent": agent_type,
            "success": False,
            "stage": "construct",
            "error": str(e),
        }

    # Try preferred 'execute', fall back to 'process'
    if hasattr(agent, "execute") and callable(getattr(agent, "execute")):
        call = agent.execute
    elif hasattr(agent, "process") and callable(getattr(agent, "process")):

        async def _shim(state):  # shim to look like execute
            return await agent.process(
                state.get("task", "auto"), state.get("context", {})
            )

        call = _shim
    else:
        return {
            "agent": agent_type,
            "success": False,
            "stage": "locate_method",
            "error": "No execute/process",
        }

    # Provide a realistic task
    state = {"task": "auto", "context": {"smoke": True}, "artifacts": {}}
    out = await run_guarded(call, state, min_runtime_ms=120)
    out["agent"] = agent_type
    return out


async def main():
    reg, create_agent = load_registry()
    results = []
    for name in sorted(reg.keys()):
        res = await probe(name, create_agent)
        results.append(res)

    summary = {
        "total": len(results),
        "passed": sum(1 for r in results if r.get("success")),
        "failed": [r for r in results if not r.get("success")],
    }

    # Convert non-serializable objects to strings
    def make_serializable(obj):
        if isinstance(obj, dict):
            return {k: make_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [make_serializable(v) for v in obj]
        elif hasattr(obj, "__dict__"):
            return str(obj)
        else:
            try:
                json.dumps(obj)
                return obj
            except:
                return str(obj)

    results = [make_serializable(r) for r in results]
    summary["failed"] = [make_serializable(r) for r in summary["failed"]]

    payload = {"summary": summary, "results": results}
    REPORT.write_text(json.dumps(payload, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
