"""Semantic search utilities for TAA agents."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional, Sequence, Tuple


class SemanticSearchError(RuntimeError):
    """Raised when semantic search operations fail."""


@dataclass(frozen=True)
class CodeMatch:
    """Represents a single line match within a code search result."""

    line_number: int
    line: str


@dataclass(frozen=True)
class CodeSearchResult:
    """Aggregated result for a code file."""

    path: Path
    score: int
    matches: Tuple[CodeMatch, ...]


@dataclass(frozen=True)
class NotebookSearchResult:
    """Result row from the scientific notebook."""

    entry_id: str
    agent_id: str
    content_snippet: str
    created_at: Optional[str]
    score: int
    metadata: dict[str, object]


class SemanticSearchTool:
    """Provide codebase and notebook search capabilities for TAA agents."""

    def __init__(
        self,
        repo_root: str | Path,
        *,
        notebook_path: str | Path | None = None,
        include_extensions: Optional[Sequence[str]] = None,
    ) -> None:
        self._repo_root = Path(repo_root).resolve()
        if not self._repo_root.exists():
            raise SemanticSearchError(f"Repository root does not exist: {self._repo_root}")

        self._notebook_path = Path(notebook_path).resolve() if notebook_path else None
        self._include_extensions = tuple(include_extensions) if include_extensions else None

    def search_codebase(
        self,
        query: str,
        *,
        max_results: int = 10,
        include_hidden: bool = False,
    ) -> list[CodeSearchResult]:
        """Search the repository for files containing ``query``."""

        if not query:
            raise SemanticSearchError("Query must be a non-empty string")

        query_lower = query.lower()
        results: list[CodeSearchResult] = []

        for file_path in self._iter_files(include_hidden=include_hidden):
            try:
                content = file_path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            matches: list[CodeMatch] = []
            score = 0
            for idx, line in enumerate(content.splitlines(), start=1):
                line_lower = line.lower()
                if query_lower in line_lower:
                    occurrences = line_lower.count(query_lower)
                    score += occurrences
                    matches.append(CodeMatch(line_number=idx, line=line.strip()))

            if score:
                relative_path = file_path.relative_to(self._repo_root)
                results.append(
                    CodeSearchResult(
                        path=relative_path,
                        score=score,
                        matches=tuple(matches),
                    )
                )

        results.sort(key=lambda result: (-result.score, str(result.path)))
        if max_results > 0:
            return results[:max_results]
        return results

    def search_notebook(
        self,
        query: str,
        *,
        max_results: int = 10,
    ) -> list[NotebookSearchResult]:
        """Search the scientific notebook for entries containing ``query``."""

        if not self._notebook_path:
            raise SemanticSearchError("Notebook path not configured")
        if not self._notebook_path.exists():
            raise SemanticSearchError(f"Notebook not found: {self._notebook_path}")
        if not query:
            raise SemanticSearchError("Query must be a non-empty string")

        like_pattern = f"%{query}%"
        sql = (
            "SELECT id, agent_id, content, metadata, created_at "
            "FROM episodic_entries "
            "WHERE content LIKE ? OR tags LIKE ? OR metadata LIKE ? "
            "ORDER BY datetime(created_at) DESC"
        )
        params = (like_pattern, like_pattern, like_pattern)

        with closing(sqlite3.connect(self._notebook_path)) as connection:
            connection.row_factory = sqlite3.Row
            cursor = connection.execute(sql, params)
            rows = cursor.fetchmany(max_results if max_results > 0 else 50)

        query_lower = query.lower()
        results: list[NotebookSearchResult] = []
        for row in rows:
            content = row["content"] or ""
            score = content.lower().count(query_lower)
            if score == 0:
                metadata_text = row["metadata"] or ""
                score = metadata_text.lower().count(query_lower)
            snippet = self._build_snippet(content, query)
            metadata = self._parse_metadata(row["metadata"])
            results.append(
                NotebookSearchResult(
                    entry_id=row["id"],
                    agent_id=row["agent_id"],
                    content_snippet=snippet,
                    created_at=row["created_at"],
                    score=score,
                    metadata=metadata,
                )
            )

        results.sort(key=lambda result: (-result.score, result.created_at or ""))
        if max_results > 0:
            return results[:max_results]
        return results

    def _iter_files(self, *, include_hidden: bool) -> Iterable[Path]:
        for path in self._repo_root.rglob("*"):
            if not path.is_file():
                continue
            if not include_hidden and any(part.startswith(".") for part in path.relative_to(self._repo_root).parts):
                continue
            if self._include_extensions and path.suffix not in self._include_extensions:
                continue
            yield path

    @staticmethod
    def _build_snippet(content: str, query: str, *, window: int = 80) -> str:
        lowered = content.lower()
        idx = lowered.find(query.lower())
        if idx == -1:
            return content[:window].strip()
        start = max(idx - window // 2, 0)
        end = min(idx + window // 2, len(content))
        snippet = content[start:end]
        return snippet.replace("\n", " ").strip()

    @staticmethod
    def _parse_metadata(metadata_raw: Optional[str]) -> dict[str, object]:
        if not metadata_raw:
            return {}
        try:
            parsed = json.loads(metadata_raw)
        except json.JSONDecodeError:
            return {"raw": metadata_raw}
        if isinstance(parsed, dict):
            return parsed
        return {"raw": parsed}
