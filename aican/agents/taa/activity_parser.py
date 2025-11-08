"""Parsing utilities for the AiCan Scientific Notebook entries."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Optional, Sequence, Tuple


class ActivityParseError(ValueError):
    """Raised when a notebook activity entry cannot be parsed."""


def _to_datetime(value: Any) -> Optional[datetime]:
    """Convert an arbitrary value into an aware datetime if possible."""

    if value in (None, ""):
        return None

    if isinstance(value, datetime):
        # Ensure timezone awareness for downstream consumers.
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)

    if isinstance(value, (int, float)):
        # Treat as UNIX timestamp in seconds.
        return datetime.fromtimestamp(value, tz=timezone.utc)

    if isinstance(value, str):
        candidate = value.strip()
        if not candidate:
            return None
        if candidate.endswith("Z"):
            candidate = candidate[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(candidate)
        except ValueError as exc:  # pragma: no cover - defensive branch
            raise ActivityParseError(f"Invalid datetime value: {value!r}") from exc
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)

    raise ActivityParseError(f"Unsupported datetime value: {value!r}")


def _split_tags(value: Optional[str]) -> Tuple[str, ...]:
    if not value:
        return ()
    return tuple(tag.strip() for tag in value.split(",") if tag.strip())


def _to_optional_int(value: Any) -> Optional[int]:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:  # pragma: no cover - defensive
        raise ActivityParseError(f"Invalid integer value: {value!r}") from exc


def _to_int_default(value: Any, default: int = 0) -> int:
    if value in (None, ""):
        return default
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ActivityParseError(f"Invalid integer value: {value!r}") from exc


@dataclass(frozen=True)
class NotebookActivity:
    """Normalized representation of a scientific notebook entry."""

    id: str
    agent_id: str
    content: str
    metadata: Mapping[str, Any]
    tags: Tuple[str, ...]
    embedding: Optional[str]
    created_at: datetime
    last_accessed: Optional[datetime]
    access_count: int
    priority: Optional[int]
    scope: Optional[str]
    expiry_date: Optional[datetime]


class ActivityParser:
    """Convert raw database rows into :class:`NotebookActivity` instances."""

    REQUIRED_FIELDS: Sequence[str] = (
        "id",
        "agent_id",
        "content",
        "created_at",
    )

    def __init__(self, *, allow_partial_metadata: bool = True) -> None:
        self._allow_partial_metadata = allow_partial_metadata

    def parse(self, row: Mapping[str, Any]) -> NotebookActivity:
        self._validate_required_fields(row)

        metadata_raw = row.get("metadata")
        metadata = self._parse_metadata(metadata_raw)

        activity = NotebookActivity(
            id=str(row["id"]),
            agent_id=str(row["agent_id"]),
            content=str(row["content"]),
            metadata=metadata,
            tags=_split_tags(row.get("tags")),
            embedding=row.get("embedding"),
            created_at=self._parse_datetime_field(row, "created_at"),
            last_accessed=self._parse_datetime_field(row, "last_accessed"),
            access_count=_to_int_default(row.get("access_count"), default=0),
            priority=_to_optional_int(row.get("priority")),
            scope=row.get("scope"),
            expiry_date=self._parse_datetime_field(row, "expiry_date"),
        )

        return activity

    def _validate_required_fields(self, row: Mapping[str, Any]) -> None:
        missing = [field for field in self.REQUIRED_FIELDS if field not in row or row[field] in (None, "")]
        if missing:
            raise ActivityParseError(f"Missing required fields: {', '.join(missing)}")

    def _parse_datetime_field(self, row: Mapping[str, Any], field: str) -> Optional[datetime]:
        try:
            return _to_datetime(row.get(field))
        except ActivityParseError as exc:
            raise ActivityParseError(f"Invalid datetime for field '{field}': {exc}") from exc

    def _parse_metadata(self, metadata_raw: Any) -> Mapping[str, Any]:
        if metadata_raw in (None, "", {}):
            return {}

        if isinstance(metadata_raw, Mapping):
            return dict(metadata_raw)

        if isinstance(metadata_raw, str):
            try:
                data = json.loads(metadata_raw)
            except json.JSONDecodeError as exc:
                raise ActivityParseError("Metadata is not valid JSON") from exc
            if isinstance(data, Mapping):
                return dict(data)
            if self._allow_partial_metadata and isinstance(data, Iterable):
                # Accept list-like metadata by enumerating entries.
                return {str(index): value for index, value in enumerate(data)}
            raise ActivityParseError("Metadata JSON must decode to an object")

        raise ActivityParseError(f"Unsupported metadata type: {type(metadata_raw).__name__}")
