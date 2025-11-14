"""Tests for semantic search utilities."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from aican.agents.taa.semantic_search import SemanticSearchTool


def _create_notebook(db_path: Path) -> None:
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
        connection.execute(
            "INSERT INTO episodic_entries (id, agent_id, content, metadata, tags, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                "entry-1",
                "TAA1co",
                "Investigated git worktree isolation for experiments.",
                '{"topic": "git worktree", "status": "in-progress"}',
                "experiment,git",
                "2025-10-29T12:00:00Z",
            ),
        )
        connection.execute(
            "INSERT INTO episodic_entries (id, agent_id, content, metadata, tags, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                "entry-2",
                "TAA1st",
                "Documented semantic search strategy for episodic memory.",
                '{"topic": "semantic search", "status": "complete"}',
                "analysis,search",
                "2025-10-30T09:00:00Z",
            ),
        )
        connection.commit()
    finally:
        connection.close()


def test_search_codebase_returns_ranked_results(tmp_path):
    repo_root = tmp_path / "repo"
    repo_root.mkdir()

    (repo_root / "module.py").write_text(
        "def experiment():\n"
        "    \"\"\"Run experiment using git worktree.\"\"\"\n"
        "    return \"worktree experiment\"\n"
    )
    (repo_root / "notes.md").write_text("Semantic search is essential.")

    tool = SemanticSearchTool(repo_root, include_extensions=(".py", ".md"))
    results = tool.search_codebase("worktree")

    assert results
    assert results[0].path == Path("module.py")
    assert results[0].score == 2
    assert any("worktree" in match.line for match in results[0].matches)


def test_search_notebook_finds_entries(tmp_path):
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    notebook_path = tmp_path / "episodic_memory.db"
    _create_notebook(notebook_path)

    tool = SemanticSearchTool(repo_root, notebook_path=notebook_path)
    results = tool.search_notebook("semantic search", max_results=5)

    assert results
    ids = {result.entry_id for result in results}
    assert "entry-2" in ids
    assert any("semantic" in result.content_snippet.lower() for result in results)
