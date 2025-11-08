"""Utilities for reading the AiCan Scientific Notebook."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Iterator, List, Optional, Sequence

from .activity_parser import ActivityParser, NotebookActivity


class NotebookReaderError(RuntimeError):
    """Raised when the scientific notebook cannot be accessed."""


class NotebookReaderStateStore:
    """State backend tracking the last processed activity timestamp."""

    def get_last_processed(self) -> Optional[datetime]:  # pragma: no cover - interface
        raise NotImplementedError

    def update_last_processed(self, timestamp: datetime) -> None:  # pragma: no cover - interface
        raise NotImplementedError


@dataclass
class InMemoryNotebookReaderStateStore(NotebookReaderStateStore):
    """Simple in-memory implementation for tests and ephemeral runs."""

    last_processed: Optional[datetime] = None

    def get_last_processed(self) -> Optional[datetime]:
        return self.last_processed

    def update_last_processed(self, timestamp: datetime) -> None:
        self.last_processed = timestamp.astimezone(timezone.utc)


class ScientificNotebookReader:
    """Read and normalize activities from the scientific notebook database."""

    def __init__(
        self,
        db_path: str | Path,
        *,
        table_name: str = "episodic_entries",
        parser: Optional[ActivityParser] = None,
    ) -> None:
        self._db_path = Path(db_path)
        self._table_name = table_name
        self._parser = parser or ActivityParser()

    def fetch_activities(
        self,
        *,
        since: Optional[datetime | str] = None,
        limit: Optional[int] = None,
    ) -> List[NotebookActivity]:
        rows = self._fetch_rows(since=since, limit=limit)
        normalized_rows = [self._normalize_row(row) for row in rows]
        return [self._parser.parse(row) for row in normalized_rows]

    def stream_new_activities(
        self,
        state_store: NotebookReaderStateStore,
        *,
        chunk_size: int = 500,
    ) -> Iterator[NotebookActivity]:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")

        since = state_store.get_last_processed()
        while True:
            batch = self.fetch_activities(since=since, limit=chunk_size)
            if not batch:
                break

            for activity in batch:
                yield activity

            since = batch[-1].created_at
            state_store.update_last_processed(batch[-1].created_at)

            if len(batch) < chunk_size:
                break

    def validate_schema(self) -> None:
        """Ensure the expected table and columns exist."""

        expected_columns = {
            "id",
            "agent_id",
            "content",
            "metadata",
            "tags",
            "embedding",
            "created_at",
            "last_accessed",
            "access_count",
            "priority",
            "scope",
            "expiry_date",
        }

        query = f"PRAGMA table_info({self._table_name})"
        rows = self._execute(query)
        if not rows:
            raise NotebookReaderError(
                f"Table '{self._table_name}' does not exist in database {self._db_path}"
            )

        found_columns = {row[1] for row in rows if len(row) > 1}
        missing = expected_columns - found_columns
        if missing:
            raise NotebookReaderError(
                f"Notebook table '{self._table_name}' missing columns: {sorted(missing)}"
            )

    def count_total_activities(self) -> int:
        query = f"SELECT COUNT(1) FROM {self._table_name}"
        rows = self._execute(query)
        return int(rows[0][0]) if rows else 0

    def _fetch_rows(
        self,
        *,
        since: Optional[datetime | str],
        limit: Optional[int],
    ) -> Sequence[sqlite3.Row]:
        query = f"SELECT * FROM {self._table_name}"
        params: list[object] = []

        if since is not None:
            query += " WHERE datetime(created_at) > datetime(?)"
            params.append(self._normalize_since(since))

        query += " ORDER BY datetime(created_at) ASC, id ASC"

        if limit is not None:
            query += " LIMIT ?"
            params.append(int(limit))

        return self._execute(query, tuple(params))

    def _execute(self, query: str, params: Iterable[object] | None = None) -> Sequence[sqlite3.Row]:
        if not self._db_path.exists():
            raise NotebookReaderError(f"Scientific notebook database not found at {self._db_path}")

        try:
            connection = sqlite3.connect(self._db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        except sqlite3.Error as exc:
            raise NotebookReaderError(f"Unable to connect to notebook database: {exc}") from exc

        connection.row_factory = sqlite3.Row
        try:
            cursor = connection.execute(query, params or [])
            rows = cursor.fetchall()
        except sqlite3.Error as exc:
            raise NotebookReaderError(f"Database query failed: {exc}") from exc
        finally:
            connection.close()

        return rows

    @staticmethod
    def _normalize_since(since: datetime | str) -> str:
        if isinstance(since, datetime):
            if since.tzinfo is None:
                since = since.replace(tzinfo=timezone.utc)
            return since.astimezone(timezone.utc).isoformat()
        if isinstance(since, str):
            return since
        raise TypeError("since must be a datetime or ISO-8601 string")

    @staticmethod
    def _normalize_row(row: sqlite3.Row) -> dict[str, object]:
        if isinstance(row, sqlite3.Row):
            return {key: row[key] for key in row.keys()}
        if isinstance(row, dict):
            return row
        raise TypeError(f"Unexpected row type: {type(row).__name__}")
