"""Runtime primitives for Composer-style orchestration, background agents, and cloud agents.

Cursor 2.0 introduces three cornerstone capabilities that we replicate here:

* ``Composer`` – a specialised, tool-augmented model that performs rapid, contextual
  coding turns with semantic search assistance.
* ``Background agents`` – long-running tasks that continue iterating even when the
  user (or supervising agent) focuses elsewhere.
* ``Cloud agents`` – remote workers that execute experiments on demand, enabling
  parallel exploration beyond the local machine.

The abstractions in this module translate those capabilities into the ``taa-ai-service``
architecture so autonomous experiments can mirror Cursor's multi-agent workflow.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional, Protocol, Sequence

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import Future, ThreadPoolExecutor
from uuid import uuid4

from .git_worktree_manager import GitWorktreeManager, WorktreeHandle
from .semantic_search_tool import (
    CodeSearchResult,
    NotebookSearchResult,
    SemanticSearchError,
    SemanticSearchTool,
)


class BackgroundAgentError(RuntimeError):
    """Raised when the background agent fails to schedule or manage work."""


@dataclass
class BackgroundTask:
    """Represents an asynchronous unit of work managed by :class:`BackgroundAgent`."""

    id: str
    future: Future[Any]
    description: Optional[str]
    submitted_at: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)

    def status(self) -> str:
        """Return the lifecycle status for the underlying future."""

        if self.future.cancelled():
            return "cancelled"
        if self.future.done():
            return "failed" if self.future.exception() else "completed"
        return "running"

    def result(self, timeout: Optional[float] = None) -> Any:
        """Return the task result, blocking until completion."""

        return self.future.result(timeout=timeout)

    def exception(self, timeout: Optional[float] = None) -> Optional[BaseException]:
        """Return the task exception if one occurred."""

        return self.future.exception(timeout=timeout)


class BackgroundAgent:
    """Utility for running autonomous experiments in the background.

    The agent manages a dedicated thread pool so long-running tasks (e.g. repeated
    test/fix loops) can continue while the supervisor issues new instructions.  This
    mirrors Cursor 2.0's "background agent" behaviour.
    """

    def __init__(self, *, max_workers: Optional[int] = None, name: str = "background-agent") -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix=name)
        self._tasks: Dict[str, BackgroundTask] = {}
        self._lock = threading.Lock()

    def submit(
        self,
        func: Callable[..., Any],
        *args: Any,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> BackgroundTask:
        """Schedule ``func`` to run asynchronously."""

        future = self._executor.submit(func, *args, **kwargs)
        task = BackgroundTask(
            id=uuid4().hex,
            future=future,
            description=description,
            submitted_at=datetime.now(timezone.utc),
            metadata=dict(metadata or {}),
        )
        with self._lock:
            self._tasks[task.id] = task
        return task

    def run_with_worktree(
        self,
        manager: GitWorktreeManager,
        experiment: Callable[[WorktreeHandle], Any],
        *,
        base_ref: str = "HEAD",
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> BackgroundTask:
        """Schedule ``experiment`` to execute inside an isolated worktree."""

        def _wrapper() -> Any:
            with manager.temporary_worktree(base_ref=base_ref) as handle:
                return experiment(handle)

        return self.submit(
            _wrapper,
            description=description or f"experiment@{base_ref}",
            metadata={"base_ref": base_ref, **(metadata or {})},
        )

    def get(self, task_id: str) -> Optional[BackgroundTask]:
        """Return the task for ``task_id`` if it exists."""

        with self._lock:
            return self._tasks.get(task_id)

    def cancel(self, task_id: str) -> bool:
        """Attempt to cancel the task with ``task_id``."""

        task = self.get(task_id)
        if not task:
            raise BackgroundAgentError(f"Unknown task id: {task_id}")
        return task.future.cancel()

    def purge_finished(self) -> list[str]:
        """Remove completed tasks from the registry and return their ids."""

        finished: list[str] = []
        with self._lock:
            for task_id, task in list(self._tasks.items()):
                if task.future.done():
                    finished.append(task_id)
                    self._tasks.pop(task_id)
        return finished

    def shutdown(self, *, wait: bool = True, cancel_futures: bool = False) -> None:
        """Shutdown the backing executor."""

        self._executor.shutdown(wait=wait, cancel_futures=cancel_futures)


class CloudAgentClientError(RuntimeError):
    """Raised when cloud agent communication fails."""


@dataclass(frozen=True)
class CloudAgentJob:
    """Representation of a remote job executing on a cloud agent."""

    job_id: str
    status: str
    result: Any | None
    metadata: Dict[str, Any]
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def is_terminal(self) -> bool:
        """Return ``True`` if the job has finished (successfully or otherwise)."""

        return self.status.lower() in {"succeeded", "completed", "failed", "cancelled"}


class CloudAgentClient:
    """Simple JSON-over-HTTP client for interacting with remote Cursor-style agents."""

    def __init__(
        self,
        base_url: str,
        *,
        auth_token: Optional[str] = None,
        timeout: float = 30.0,
        user_agent: str = "taa-ai-service/1.0",
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._auth_token = auth_token
        self._timeout = timeout
        self._user_agent = user_agent

    def submit_job(self, payload: Dict[str, Any]) -> CloudAgentJob:
        """Submit a job to the cloud agent service."""

        response = self._request("POST", "/jobs", payload)
        return self._parse_job(response)

    def get_job(self, job_id: str) -> CloudAgentJob:
        """Fetch the latest state for ``job_id``."""

        response = self._request("GET", f"/jobs/{urllib.parse.quote(job_id)}")
        return self._parse_job(response)

    def cancel_job(self, job_id: str) -> CloudAgentJob:
        """Cancel a running job."""

        response = self._request("POST", f"/jobs/{urllib.parse.quote(job_id)}/cancel", {})
        return self._parse_job(response)

    def wait_for_job(
        self,
        job_id: str,
        *,
        poll_interval: float = 2.0,
        timeout: Optional[float] = None,
    ) -> CloudAgentJob:
        """Poll the cloud agent until the job reaches a terminal state."""

        start = time.monotonic()
        while True:
            job = self.get_job(job_id)
            if job.is_terminal():
                return job
            if timeout is not None and (time.monotonic() - start) > timeout:
                raise CloudAgentClientError(f"Timed out waiting for job {job_id}")
            time.sleep(poll_interval)

    def _request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self._base_url}{path}"
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": self._user_agent,
        }
        if self._auth_token:
            headers["Authorization"] = f"Bearer {self._auth_token}"

        data: Optional[bytes] = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(url, data=data, method=method.upper(), headers=headers)

        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                body = response.read().decode("utf-8")
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as exc:  # pragma: no cover - defensive
            detail = exc.read().decode("utf-8", errors="ignore")
            raise CloudAgentClientError(f"HTTP {exc.code}: {detail or exc.reason}") from exc
        except urllib.error.URLError as exc:  # pragma: no cover - defensive
            raise CloudAgentClientError(f"Network error: {exc.reason}") from exc

    @staticmethod
    def _parse_job(payload: Dict[str, Any]) -> CloudAgentJob:
        if "job" in payload:
            payload = payload["job"]
        return CloudAgentJob(
            job_id=str(payload.get("id") or payload.get("job_id")),
            status=str(payload.get("status", "unknown")),
            result=payload.get("result"),
            metadata=dict(payload.get("metadata") or {}),
            created_at=payload.get("created_at"),
            updated_at=payload.get("updated_at"),
        )


class LLMClientProtocol(Protocol):
    """Protocol for lightweight Composer-compatible LLM clients."""

    def generate(
        self,
        prompt: str,
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        ...


@dataclass
class ComposerResult:
    """Container for Composer output along with the supporting context."""

    prompt: str
    completion: str
    context: Dict[str, Any]
    metadata: Dict[str, Any]


class ComposerRuntime:
    """High-level orchestrator that mirrors Cursor's Composer agent."""

    def __init__(
        self,
        *,
        semantic_search: SemanticSearchTool,
        llm_client: Optional[LLMClientProtocol] = None,
        background_agent: Optional[BackgroundAgent] = None,
        cloud_agent: Optional[CloudAgentClient] = None,
        max_context_items: int = 5,
        include_hidden_files: bool = False,
    ) -> None:
        self._semantic_search = semantic_search
        self._llm_client = llm_client
        self._background_agent = background_agent
        self._cloud_agent = cloud_agent
        self._max_context_items = max_context_items
        self._include_hidden = include_hidden_files

    def build_context(
        self,
        queries: Sequence[str],
        *,
        include_notebook: bool = True,
    ) -> Dict[str, Dict[str, Sequence[CodeSearchResult | NotebookSearchResult]]]:
        """Gather code and notebook matches for the supplied ``queries``."""

        if not queries:
            raise SemanticSearchError("At least one search query must be supplied")

        code_context: Dict[str, Sequence[CodeSearchResult]] = {}
        notebook_context: Dict[str, Sequence[NotebookSearchResult]] = {}

        if self._background_agent and len(queries) > 1:
            tasks: list[BackgroundTask] = []
            for query in queries:
                tasks.append(
                    self._background_agent.submit(
                        self._semantic_search.search_codebase,
                        query,
                        max_results=self._max_context_items,
                        include_hidden=self._include_hidden,
                        description=f"code-search:{query}",
                        metadata={"query": query},
                    )
                )
            for task in tasks:
                query = str(task.metadata.get("query"))
                try:
                    results = task.result()
                except Exception as exc:  # pragma: no cover - defensive
                    raise SemanticSearchError(f"Background search failed for query '{query}'") from exc
                code_context[query] = list(results)
        else:
            for query in queries:
                code_context[query] = self._semantic_search.search_codebase(
                    query,
                    max_results=self._max_context_items,
                    include_hidden=self._include_hidden,
                )

        if include_notebook:
            for query in queries:
                try:
                    notebook_context[query] = self._semantic_search.search_notebook(
                        query,
                        max_results=self._max_context_items,
                    )
                except SemanticSearchError:
                    # Notebook access is optional; skip if unavailable.
                    continue

        return {"code": code_context, "notebook": notebook_context}

    def compose_prompt(
        self,
        problem_statement: str,
        *,
        context: Dict[str, Dict[str, Sequence[CodeSearchResult | NotebookSearchResult]]],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Construct a Composer-style prompt using gathered context."""

        lines: list[str] = ["### Problem", problem_statement.strip(), ""]

        code_context = context.get("code", {})
        if code_context:
            lines.append("### Code Context")
            for query, results in code_context.items():
                lines.append(f"- Query: {query}")
                for result in results[: self._max_context_items]:
                    lines.append(f"  - File: {result.path} (score={result.score})")
                    for match in list(result.matches)[:3]:
                        lines.append(f"    {match.line_number}: {match.line}")
            lines.append("")

        notebook_context = context.get("notebook", {})
        if notebook_context:
            lines.append("### Notebook Findings")
            for query, results in notebook_context.items():
                lines.append(f"- Query: {query}")
                for result in results[: self._max_context_items]:
                    lines.append(f"  - Entry {result.entry_id} (score={result.score}) :: {result.content_snippet}")
            lines.append("")

        if metadata:
            lines.append("### Metadata")
            for key, value in metadata.items():
                lines.append(f"- {key}: {value}")
            lines.append("")

        lines.append("### Instructions")
        lines.append(
            "Provide a step-by-step plan and the final code changes required to solve the problem."
        )

        return "\n".join(lines).strip()

    def generate_solution(
        self,
        problem_statement: str,
        *,
        queries: Sequence[str],
        temperature: Optional[float] = None,
        include_notebook: bool = True,
        use_cloud: bool = False,
        metadata: Optional[Dict[str, Any]] = None,
        cloud_timeout: Optional[float] = None,
    ) -> ComposerResult:
        """Execute a Composer turn either locally or via a cloud agent."""

        context = self.build_context(queries, include_notebook=include_notebook)
        prompt = self.compose_prompt(problem_statement, context=context, metadata=metadata)

        if use_cloud:
            if not self._cloud_agent:
                raise CloudAgentClientError("Cloud agent client not configured")
            job = self._cloud_agent.submit_job(
                {
                    "problem_statement": problem_statement,
                    "prompt": prompt,
                    "metadata": metadata or {},
                }
            )
            job = self._cloud_agent.wait_for_job(job.job_id, timeout=cloud_timeout)
            if job.status.lower() not in {"succeeded", "completed"}:
                raise CloudAgentClientError(f"Cloud job {job.job_id} failed with status {job.status}")
            completion = job.result
            if isinstance(completion, dict):  # pragma: no cover - defensive
                completion = completion.get("completion") or json.dumps(completion, indent=2)
        else:
            if not self._llm_client:
                raise SemanticSearchError("LLM client is required for local Composer execution")
            completion = self._llm_client.generate(
                prompt,
                temperature=temperature,
                metadata=metadata,
            )

        return ComposerResult(
            prompt=prompt,
            completion=str(completion),
            context=context,
            metadata=dict(metadata or {}),
        )

