#!/usr/bin/env python3
"""
Parallel Execution Orchestrator

Production-grade parallel task runner with:
- asyncio.TaskGroup (structured concurrency)
- Bounded Queue (backpressure)
- Redis quotas (fixed-window counters)
- Tenacity retry (exponential backoff + jitter)
- Prometheus metrics (golden signals)

Authority: Standard Operating Procedure v24.1
"""

import os
import time
import json
import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import redis
from tenacity import retry, stop_after_attempt, wait_exponential_jitter
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

# ---------- Logging (JSON) ----------
logging.basicConfig(level=logging.INFO, format='%(message)s')
log = logging.getLogger("orchestrator")

# ---------- Redis (quota counters) ----------
try:
    R = redis.Redis(
        host=os.getenv("REDIS_HOST", "127.0.0.1"),
        port=int(os.getenv("REDIS_PORT", "6379")),
        decode_responses=True,
        socket_connect_timeout=2,
    )
    # Test connection
    R.ping()
    REDIS_AVAILABLE = True
    log.info("✅ Redis connected")
except Exception as e:
    REDIS_AVAILABLE = False
    log.warning(f"⚠️  Redis unavailable: {e}. Quota enforcement disabled (fail-open).")
    R = None


def _fixed_window_key(name: str, period: Literal["daily", "hourly"]) -> str:
    """Generate Redis key for fixed-window quota."""
    if period == "daily":
        day = time.strftime("%Y-%m-%d", time.gmtime())
        return f"quota:{name}:day:{day}"
    hour = time.strftime("%Y-%m-%dT%H", time.gmtime())
    return f"quota:{name}:hour:{hour}"


def check_and_inc(name: str, limit: int, period: Literal["daily", "hourly"]) -> bool:
    """Atomic fixed-window counter using INCR + EXPIRE."""
    if not REDIS_AVAILABLE or R is None:
        # Fail open when Redis unavailable
        return True
    
    try:
        key = _fixed_window_key(name, period)
        pipe = R.pipeline()
        pipe.incr(key)
        # Daily: 25h TTL (buffer); Hourly: 3700s TTL
        ttl = 25 * 3600 if period == "daily" else 3700
        pipe.expire(key, ttl)
        used, _ = pipe.execute()
        
        if used > limit:
            log.warning(f"Quota exceeded: {name} ({used}/{limit})")
            return False
        return True
    except Exception as e:
        log.error(f"Redis quota check error: {e}. Failing open.")
        return True


# ---------- Metrics ----------
REQS = Counter("px_requests_total", "Total batch requests")
TASKS = Counter("px_tasks_total", "Total tasks dispatched", ["provider"])
FAILS = Counter("px_task_failures_total", "Task failures", ["provider"])
LAT = Histogram("px_task_latency_seconds", "Task latency seconds", ["provider"])

# ---------- Models ----------
class Task(BaseModel):
    id: str
    provider: Literal["claude", "google", "openai"]
    payload: Dict[str, Any]


class Batch(BaseModel):
    tasks: List[Task]
    max_concurrency: int = 12
    queue_size: int = 64
    timeout_seconds: float = 120.0


# ---------- Provider call stubs (replace with real SDK calls) ----------
@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(0.25, 2.0))
async def call_claude(task: Task) -> Dict[str, Any]:
    """Call Claude API (simulated)."""
    start = time.perf_counter()
    await asyncio.sleep(0.05)  # simulate IO
    LAT.labels("claude").observe(time.perf_counter() - start)
    return {"id": task.id, "provider": "claude", "status": "OK"}


@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(0.25, 2.0))
async def call_google(task: Task) -> Dict[str, Any]:
    """Call Gemini API (simulated)."""
    start = time.perf_counter()
    await asyncio.sleep(0.05)
    LAT.labels("google").observe(time.perf_counter() - start)
    return {"id": task.id, "provider": "google", "status": "OK"}


@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(0.25, 2.0))
async def call_openai(task: Task) -> Dict[str, Any]:
    """Call OpenAI API (simulated)."""
    start = time.perf_counter()
    await asyncio.sleep(0.05)
    LAT.labels("openai").observe(time.perf_counter() - start)
    return {"id": task.id, "provider": "openai", "status": "OK"}


PROVIDER_FN = {
    "claude": call_claude,
    "google": call_google,
    "openai": call_openai,
}

# ---------- Core: bounded queue + TaskGroup ----------
async def worker(name: str, q: asyncio.Queue, results: List[Dict[str, Any]]):
    """Worker coroutine that processes tasks from queue."""
    while True:
        task: Optional[Task] = await q.get()
        if task is None:
            q.task_done()
            return
        
        TASKS.labels(task.provider).inc()
        try:
            fn = PROVIDER_FN[task.provider]
            out = await fn(task)
            results.append(out)
        except Exception as e:
            FAILS.labels(task.provider).inc()
            results.append({
                "id": task.id,
                "provider": task.provider,
                "status": "ERROR",
                "error": str(e)
            })
        finally:
            q.task_done()


async def run_batch(batch: Batch) -> List[Dict[str, Any]]:
    """Execute batch of tasks with parallel workers and quota enforcement."""
    
    # Quota checks (simple examples)
    daily_claude = int(os.getenv("LIMIT_CLAUDE_DAILY", "500000"))
    daily_google = int(os.getenv("LIMIT_GOOGLE_DAILY", "1000000000"))
    hourly_openai = int(os.getenv("LIMIT_OPENAI_HOURLY", "100"))

    # Pre-flight quotas (cheap, approximate)
    if not check_and_inc("claude_daily", daily_claude, "daily"):
        raise HTTPException(429, "Claude daily limit exceeded")
    if not check_and_inc("google_daily", daily_google, "daily"):
        raise HTTPException(429, "Google daily limit exceeded")
    if not check_and_inc("openai_hourly", hourly_openai, "hourly"):
        raise HTTPException(429, "OpenAI hourly limit exceeded")

    q: asyncio.Queue = asyncio.Queue(maxsize=batch.queue_size)  # backpressure
    results: List[Dict[str, Any]] = []

    async with asyncio.TaskGroup() as tg:
        # Start workers
        for i in range(batch.max_concurrency):
            tg.create_task(worker(f"w{i}", q, results))
        
        # Enqueue tasks
        for t in batch.tasks:
            await q.put(t)
        
        # Stop workers
        for _ in range(batch.max_concurrency):
            await q.put(None)
        
        await q.join()

    return results


# ---------- FastAPI ----------
app = FastAPI(title="Parallel Execution Orchestrator", version="0.1.0")


@app.post("/batch")
async def batch_run(batch: Batch):
    """Execute batch of tasks in parallel with quota enforcement."""
    REQS.inc()
    try:
        # wall-clock timeout guard
        return await asyncio.wait_for(run_batch(batch), timeout=batch.timeout_seconds)
    except asyncio.TimeoutError:
        raise HTTPException(504, "batch timeout")


@app.get("/metrics")
def metrics():
    """Prometheus metrics endpoint."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "redis_available": REDIS_AVAILABLE,
        "version": "0.1.0",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8787)

