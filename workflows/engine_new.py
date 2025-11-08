from __future__ import annotations

import asyncio
import signal
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Optional

from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential_jitter

from memory.base_new import CheckpointStore, IdempotencyStore
from observability.logging import get_logger
from observability.metrics import STEP_LATENCY

log = get_logger(component="engine")


class RetryableError(Exception): ...


class TerminalError(Exception): ...


@dataclass
class CancelToken:
    cancelled: bool = False

    def cancel(self) -> None:
        self.cancelled = True


async def run_step(
    name: str,
    fn: Callable[[], Awaitable[Any]],
    timeout_s: float,
) -> Any:
    start = time.perf_counter()
    try:
        return await asyncio.wait_for(fn(), timeout=timeout_s)
    finally:
        STEP_LATENCY.labels(step=name).observe(time.perf_counter() - start)


def idempotent(key: str, id_store: IdempotencyStore):
    def deco(func: Callable[..., Awaitable[Any]]):
        async def wrapper(*args, **kwargs):
            if await id_store.exists(key):
                log.info("idempotent_skip", key=key)
                return None
            result = await func(*args, **kwargs)
            await id_store.put(key)
            return result

        return wrapper

    return deco


def retryable(max_attempts: int = 5):
    def deco(func: Callable[..., Awaitable[Any]]):
        @retry(
            reraise=True,
            stop=stop_after_attempt(max_attempts),
            wait=wait_exponential_jitter(initial=0.5, max=8),
            retry=retry_if_exception_type(RetryableError),
        )
        async def wrapper(*args, **kwargs):
            return await func(*args, **kwargs)

        return wrapper

    return deco


async def execute_workflow(
    run_id: str,
    step_fn: Callable[[CancelToken], Awaitable[None]],
    checkpoint: CheckpointStore,
    cancel_token: Optional[CancelToken] = None,
) -> None:
    cancel = cancel_token or CancelToken()

    def _handle_sigint():
        log.warning("cancellation_requested", run_id=run_id)
        cancel.cancel()

    loop = asyncio.get_running_loop()
    try:
        loop.add_signal_handler(signal.SIGINT, _handle_sigint)
    except NotImplementedError:
        pass  # Windows

    state = await checkpoint.load(run_id) or {}
    if state.get("completed"):
        log.info("workflow_already_completed", run_id=run_id)
        return

    await step_fn(cancel)
    state["completed"] = True
    await checkpoint.save(run_id, state)
    log.info("workflow_completed", run_id=run_id)
