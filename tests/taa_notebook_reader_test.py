"""Tests for the TAA scientific notebook reader."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

import pytest

from aican.agents.taa.activity_parser import ActivityParseError, ActivityParser
from aican.agents.taa.notebook_reader import (
    InMemoryNotebookReaderStateStore,
    NotebookReaderError,
    ScientificNotebookReader,
)


def _create_notebook_db(db_path: Path) -> None:
    import sqlite3

    connection = sqlite3.connect(db_path)
    try:
        connection.executescript(
            """
            CREATE TABLE episodic_entries (
                id TEXT PRIMARY KEY,
                agent_id TEXT,
                content TEXT,
                metadata TEXT,
                tags TEXT,
                embedding TEXT,
                created_at TEXT,
                last_accessed TEXT,
                access_count INTEGER,
                priority INTEGER,
                scope TEXT,
                expiry_date TEXT
            );
            """
        )
    finally:
        connection.close()


def _insert_activity(db_path: Path, **fields: object) -> None:
    import sqlite3

    defaults: Mapping[str, str | int | None] = {
        "tags": None,
        "embedding": None,
        "last_accessed": None,
        "access_count": 0,
        "priority": None,
        "scope": None,
        "expiry_date": None,
    }

    payload = {**defaults, **fields}

    connection = sqlite3.connect(db_path)
    try:
        columns = ", ".join(payload.keys())
        placeholders = ", ".join(["?"] * len(payload))
        connection.execute(
            f"INSERT INTO episodic_entries ({columns}) VALUES ({placeholders})",
            tuple(payload.values()),
        )
        connection.commit()
    finally:
        connection.close()


def test_fetch_activities_parses_metadata_and_tags(tmp_path):
    db_path = tmp_path / "episodic_memory.db"
    _create_notebook_db(db_path)

    _insert_activity(
        db_path,
        id="act_1",
        agent_id="AutonomousCodeImprover",
        content="Improved baseline",
        metadata='{"file": "aican/agents/base.py", "score": 8.9}',
        tags="code_quality,improvement",
        created_at="2025-10-29T12:34:56Z",
    )

    reader = ScientificNotebookReader(db_path)
    reader.validate_schema()

    activities = reader.fetch_activities()

    assert len(activities) == 1
    activity = activities[0]
    assert activity.id == "act_1"
    assert activity.agent_id == "AutonomousCodeImprover"
    assert activity.tags == ("code_quality", "improvement")
    assert activity.metadata == {"file": "aican/agents/base.py", "score": 8.9}
    assert activity.created_at.tzinfo is not None


def test_stream_new_activities_updates_state(tmp_path):
    db_path = tmp_path / "episodic_memory.db"
    _create_notebook_db(db_path)

    _insert_activity(
        db_path,
        id="act_early",
        agent_id="AgentA",
        content="Initial entry",
        metadata="{}",
        created_at="2025-10-29T10:00:00Z",
    )
    _insert_activity(
        db_path,
        id="act_late",
        agent_id="AgentB",
        content="Later entry",
        metadata="{}",
        created_at="2025-10-29T11:00:00Z",
    )

    reader = ScientificNotebookReader(db_path)
    state_store = InMemoryNotebookReaderStateStore()
    state_store.update_last_processed(
        datetime(2025, 10, 29, 10, 0, 0, tzinfo=timezone.utc)
    )

    activities = list(reader.stream_new_activities(state_store, chunk_size=1))

    assert [activity.id for activity in activities] == ["act_late"]
    assert state_store.get_last_processed() == activities[-1].created_at


def test_fetch_activities_accepts_since_string(tmp_path):
    db_path = tmp_path / "episodic_memory.db"
    _create_notebook_db(db_path)

    _insert_activity(
        db_path,
        id="act_old",
        agent_id="AgentA",
        content="Old entry",
        metadata="{}",
        created_at="2025-10-29T08:00:00Z",
    )
    _insert_activity(
        db_path,
        id="act_new",
        agent_id="AgentA",
        content="New entry",
        metadata="{}",
        created_at="2025-10-29T12:00:00Z",
    )

    reader = ScientificNotebookReader(db_path)
    activities = reader.fetch_activities(since="2025-10-29T09:00:00Z")

    assert [activity.id for activity in activities] == ["act_new"]


def test_fetch_activities_raises_on_invalid_metadata(tmp_path):
    db_path = tmp_path / "episodic_memory.db"
    _create_notebook_db(db_path)

    _insert_activity(
        db_path,
        id="act_bad",
        agent_id="AgentA",
        content="Bad metadata",
        metadata="not-json",
        created_at="2025-10-29T12:00:00Z",
    )

    reader = ScientificNotebookReader(db_path, parser=ActivityParser())

    with pytest.raises(ActivityParseError):
        reader.fetch_activities()


def test_reader_raises_when_database_missing(tmp_path):
    db_path = tmp_path / "missing.db"
    reader = ScientificNotebookReader(db_path)

    with pytest.raises(NotebookReaderError):
        reader.fetch_activities()
