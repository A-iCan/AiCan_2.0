#!/usr/bin/env python3
"""
Parallel orchestrator with structured concurrency (Python 3.11+).
- Bounded backpressure via asyncio.Queue(maxsize=…)
- Workers supervised under asyncio.TaskGroup (structured concurrency)
- Simple router by (type, complexity) with overflow fallback
- Minimal exponential backoff (no external libs)

Authority: Standard Operating Procedure v24.1
"""
from __future__ import annotations

import asyncio
import random
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Literal, Tuple

TaskType = Literal["code", "research", "content", "multimodal"]


@dataclass(frozen=True)
class TaskSpec:
    id: str
    type: TaskType
    complexity: float  # 0.0 .. 1.0
    payload: Dict[str, Any]


class Provider:
    def __init__(self, name: str, speed: float, strength: str):
        """
        speed: smaller is faster (simulated factor)
        strength: "reasoning" | "multimodal" | "research"
        """
        self.name, self.speed, self.strength = name, speed, strength

    async def execute(self, task: TaskSpec) -> Dict[str, Any]:
        """
        Replace this method with a real API call.
        The sleep simulates compute time proportional to complexity and provider speed.
        """
        # Simulate intermittent transient failures (10%)
        if random.random() < 0.10:
            raise RuntimeError(f"{self.name} transient error")
        await asyncio.sleep(max(0.05, self.speed * (0.3 + task.complexity * 0.7)))
        return {"id": task.id, "provider": self.name, "ok": True, "type": task.type}


def route_provider(
    task: TaskSpec, providers: Dict[str, Provider]
) -> Tuple[Provider, Provider | None]:
    """Pick primary and overflow based on task properties."""
    if task.type == "multimodal":
        primary = providers["gemini"]
        overflow = providers["chatgpt"]
    elif task.type == "code":
        primary = providers["claude"]
        overflow = providers["gemini"]
    elif task.type == "research":
        primary = providers["chatgpt"]
        overflow = providers["claude"]
    else:
        # content / default
        primary = providers["claude"] if task.complexity < 0.8 else providers["gemini"]
        overflow = providers["chatgpt"]
    return primary, overflow


async def call_with_retries(
    p: Provider, task: TaskSpec, attempts: int = 3
) -> Dict[str, Any]:
    delay = 0.5
    for i in range(attempts):
        try:
            return await p.execute(task)
        except Exception as e:
            if i == attempts - 1:
                return {"id": task.id, "provider": p.name, "ok": False, "error": str(e)}
            await asyncio.sleep(delay)
            delay = min(delay * 2, 4.0)


async def worker(
    name: str,
    q: asyncio.Queue[TaskSpec],
    results: Dict[str, Dict[str, Any]],
    providers: Dict[str, Provider],
):
    while True:
        task = await q.get()
        if task is None:  # sentinel
            q.task_done()
            return
        primary, overflow = route_provider(task, providers)
        # try primary, then overflow once if needed
        r = await call_with_retries(primary, task)
        if not r.get("ok") and overflow is not None:
            r2 = await call_with_retries(overflow, task)
            r = r2 if r2.get("ok") else r
        results[task.id] = r
        q.task_done()


async def parallel_execute(
    tasks: List[TaskSpec],
    providers: Dict[str, Provider],
    max_inflight: int = 8,
    queue_size: int = 16,
) -> List[Dict[str, Any]]:
    t0 = time.time()
    q: asyncio.Queue[TaskSpec] = asyncio.Queue(maxsize=queue_size)
    results: Dict[str, Dict[str, Any]] = {}

    # prefill queue
    async def feeder():
        for t in tasks:
            await q.put(t)
        for _ in range(max_inflight):
            await q.put(None)  # N sentinels to stop workers

    async with asyncio.TaskGroup() as tg:
        tg.create_task(feeder())
        for i in range(max_inflight):
            tg.create_task(worker(f"w{i}", q, results, providers))

    elapsed = time.time() - t0
    # Deterministic order by id
    ordered = [results[k] for k in sorted(results.keys())]
    print(
        f"[orchestrator] tasks={len(tasks)} inflight<={max_inflight} queue={queue_size} elapsed={elapsed:.2f}s"
    )
    return ordered


# Demo
async def _demo():
    providers = {
        "claude": Provider("claude", speed=0.25, strength="reasoning"),
        "gemini": Provider("gemini", speed=0.30, strength="multimodal"),
        "chatgpt": Provider("chatgpt", speed=0.35, strength="research"),
    }
    tasks = [
        TaskSpec(
            id=f"T{i:03}",
            type=random.choice(["code", "research", "content", "multimodal"]),
            complexity=random.random(),
            payload={},
        )
        for i in range(40)
    ]
    res = await parallel_execute(tasks, providers, max_inflight=8, queue_size=16)
    ok = sum(1 for r in res if r.get("ok"))
    fail = len(res) - ok
    
    # Provider distribution
    provider_counts = {}
    for r in res:
        p = r["provider"]
        provider_counts[p] = provider_counts.get(p, 0) + 1
    
    print(f"[summary] ok={ok}/{len(res)}, failures={fail}")
    print(f"[providers] {provider_counts}")
    
    return {
        "tasks": len(res),
        "ok": ok,
        "failures": fail,
        "provider_distribution": provider_counts
    }


if __name__ == "__main__":
    import json
    result = asyncio.run(_demo())
    print("\nFinal Metrics:")
    print(json.dumps(result, indent=2))
