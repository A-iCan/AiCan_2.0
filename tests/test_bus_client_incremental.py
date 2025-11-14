"""
Tests for incremental GitHub comment fetching with checkpointing.

Tests cover:
- Checkpoint persistence and loading
- Incremental GitHub fetching
- Deduplication (defensive)
- Rate limiting and exponential backoff
- Out-of-order and duplicate message handling
"""

import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from aican.orchestrator.bus_client import BusCheckpoint, BusClient


class TestBusCheckpoint:
    """Test checkpoint persistence and deduplication."""

    def test_checkpoint_initialization(self):
        """Test checkpoint initializes with defaults when file doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            checkpoint_path = Path(tmpdir) / "checkpoint.json"
            checkpoint = BusCheckpoint(checkpoint_path)

            assert checkpoint.last_comment_id is None
            assert checkpoint.last_timestamp is None
            assert checkpoint.last_line_position == 0
            assert len(checkpoint.processed_ids) == 0

    def test_checkpoint_save_and_load(self):
        """Test checkpoint persists and loads correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            checkpoint_path = Path(tmpdir) / "checkpoint.json"

            # Create and save checkpoint
            checkpoint1 = BusCheckpoint(checkpoint_path)
            checkpoint1.update("12345", "2025-11-14T10:00:00Z", line_position=42)
            checkpoint1.save()

            # Load checkpoint in new instance
            checkpoint2 = BusCheckpoint(checkpoint_path)

            assert checkpoint2.last_comment_id == "12345"
            assert checkpoint2.last_timestamp == "2025-11-14T10:00:00Z"
            assert checkpoint2.last_line_position == 42
            assert "12345" in checkpoint2.processed_ids

    def test_checkpoint_deduplication(self):
        """Test deduplication with bounded memory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            checkpoint_path = Path(tmpdir) / "checkpoint.json"
            checkpoint = BusCheckpoint(checkpoint_path)

            # Add comment IDs
            checkpoint.update("1", "2025-11-14T10:00:00Z")
            checkpoint.update("2", "2025-11-14T10:01:00Z")
            checkpoint.update("3", "2025-11-14T10:02:00Z")

            # Test deduplication
            assert checkpoint.is_processed("1")
            assert checkpoint.is_processed("2")
            assert checkpoint.is_processed("3")
            assert not checkpoint.is_processed("999")

    def test_checkpoint_bounded_memory(self):
        """Test deduplication cache is bounded to 1000 entries."""
        with tempfile.TemporaryDirectory() as tmpdir:
            checkpoint_path = Path(tmpdir) / "checkpoint.json"
            checkpoint = BusCheckpoint(checkpoint_path)

            # Add 1500 entries (exceeds limit)
            for i in range(1500):
                checkpoint.update(str(i), f"2025-11-14T10:00:{i:02d}Z")

            # Check only last 1000 are retained
            assert len(checkpoint.processed_ids) == 1000
            assert not checkpoint.is_processed("0")  # First entry evicted
            assert checkpoint.is_processed("1499")  # Last entry retained

    def test_checkpoint_atomic_write(self):
        """Test checkpoint uses atomic write (temp file + rename)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            checkpoint_path = Path(tmpdir) / "checkpoint.json"
            checkpoint = BusCheckpoint(checkpoint_path)

            checkpoint.update("12345", "2025-11-14T10:00:00Z")
            checkpoint.save()

            # Verify no .tmp file remains
            assert not Path(str(checkpoint_path) + ".tmp").exists()
            assert checkpoint_path.exists()

    def test_checkpoint_handles_corrupted_file(self):
        """Test checkpoint recovers from corrupted file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            checkpoint_path = Path(tmpdir) / "checkpoint.json"

            # Write corrupted JSON
            checkpoint_path.write_text("{invalid json")

            # Load should recover gracefully
            checkpoint = BusCheckpoint(checkpoint_path)

            assert checkpoint.last_comment_id is None
            assert checkpoint.last_timestamp is None
            assert checkpoint.last_line_position == 0


class TestBusClientIncremental:
    """Test incremental GitHub fetching with rate limiting."""

    @pytest.fixture
    def mock_subprocess(self):
        """Mock subprocess.run for gh api calls."""
        with patch("aican.orchestrator.bus_client.subprocess.run") as mock:
            yield mock

    @pytest.fixture
    def bus_client(self):
        """Create bus client with temporary paths."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "message_bus.jsonl"
            checkpoint_dir = Path(tmpdir) / ".checkpoint"

            client = BusClient(
                bus_path=str(bus_path),
                agent_id="CC",
                checkpoint_dir=str(checkpoint_dir)
            )

            yield client

    @pytest.mark.asyncio
    async def test_incremental_fetch_success(self, bus_client, mock_subprocess):
        """Test successful incremental GitHub fetch."""
        # Mock successful gh api response
        mock_response = {
            "data": {
                "repository": {
                    "issue": {
                        "comments": {
                            "nodes": [
                                {
                                    "databaseId": 12345,
                                    "body": '```json\n{"from": "CU1", "to": "ALL", "type": "STATUS"}\n```',
                                    "createdAt": "2025-11-14T10:00:00Z",
                                    "updatedAt": "2025-11-14T10:00:00Z",
                                    "author": {"login": "testuser"}
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_subprocess.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(mock_response),
            stderr=""
        )

        # Fetch comments
        comments = await bus_client._fetch_github_comments_incremental()

        assert len(comments) == 1
        assert comments[0]["from"] == "CU1"
        assert comments[0]["_github_comment_id"] == "12345"
        assert comments[0]["_github_author"] == "testuser"

        # Verify checkpoint updated
        assert bus_client.checkpoint.last_comment_id == "12345"
        assert bus_client.checkpoint.is_processed("12345")

    @pytest.mark.asyncio
    async def test_incremental_fetch_deduplication(self, bus_client, mock_subprocess):
        """Test deduplication prevents reprocessing."""
        # Pre-populate checkpoint
        bus_client.checkpoint.update("12345", "2025-11-14T10:00:00Z")

        # Mock response with duplicate comment
        mock_response = {
            "data": {
                "repository": {
                    "issue": {
                        "comments": {
                            "nodes": [
                                {
                                    "databaseId": 12345,  # Duplicate
                                    "body": '```json\n{"from": "CU1", "to": "ALL"}\n```',
                                    "createdAt": "2025-11-14T10:00:00Z",
                                    "updatedAt": "2025-11-14T10:00:00Z",
                                    "author": {"login": "testuser"}
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_subprocess.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(mock_response),
            stderr=""
        )

        # Fetch comments - should be empty (deduplicated)
        comments = await bus_client._fetch_github_comments_incremental()

        assert len(comments) == 0

    @pytest.mark.asyncio
    async def test_incremental_fetch_timestamp_filter(self, bus_client, mock_subprocess):
        """Test filtering by checkpoint timestamp."""
        # Set checkpoint to future timestamp
        bus_client.checkpoint.last_timestamp = "2025-11-14T10:30:00Z"

        # Mock response with older comment
        mock_response = {
            "data": {
                "repository": {
                    "issue": {
                        "comments": {
                            "nodes": [
                                {
                                    "databaseId": 12345,
                                    "body": '```json\n{"from": "CU1", "to": "ALL"}\n```',
                                    "createdAt": "2025-11-14T10:00:00Z",  # Before checkpoint
                                    "updatedAt": "2025-11-14T10:00:00Z",
                                    "author": {"login": "testuser"}
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_subprocess.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(mock_response),
            stderr=""
        )

        # Fetch comments - should be empty (filtered by timestamp)
        comments = await bus_client._fetch_github_comments_incremental()

        assert len(comments) == 0

    @pytest.mark.asyncio
    async def test_rate_limit_backoff(self, bus_client, mock_subprocess):
        """Test exponential backoff on rate limit."""
        # Mock rate limit error
        mock_subprocess.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="API rate limit exceeded"
        )

        # Fetch should retry with backoff
        start_time = asyncio.get_event_loop().time()
        comments = await bus_client._fetch_github_comments_incremental(max_retries=3)
        elapsed = asyncio.get_event_loop().time() - start_time

        # Verify empty result (all retries failed)
        assert len(comments) == 0

        # Verify backoff occurred: 2^0 + 2^1 + 2^2 = 1 + 2 + 4 = 7 seconds minimum
        assert elapsed >= 6.0  # Allow some margin

    @pytest.mark.asyncio
    async def test_out_of_order_delivery(self, bus_client, mock_subprocess):
        """Test handling out-of-order comment delivery."""
        # Mock response with comments out of chronological order
        mock_response = {
            "data": {
                "repository": {
                    "issue": {
                        "comments": {
                            "nodes": [
                                {
                                    "databaseId": 12347,
                                    "body": '```json\n{"from": "CU1", "msg": "third"}\n```',
                                    "createdAt": "2025-11-14T10:02:00Z",
                                    "updatedAt": "2025-11-14T10:02:00Z",
                                    "author": {"login": "user1"}
                                },
                                {
                                    "databaseId": 12345,
                                    "body": '```json\n{"from": "CU1", "msg": "first"}\n```',
                                    "createdAt": "2025-11-14T10:00:00Z",
                                    "updatedAt": "2025-11-14T10:00:00Z",
                                    "author": {"login": "user2"}
                                },
                                {
                                    "databaseId": 12346,
                                    "body": '```json\n{"from": "CU1", "msg": "second"}\n```',
                                    "createdAt": "2025-11-14T10:01:00Z",
                                    "updatedAt": "2025-11-14T10:01:00Z",
                                    "author": {"login": "user3"}
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_subprocess.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(mock_response),
            stderr=""
        )

        # Fetch comments
        comments = await bus_client._fetch_github_comments_incremental()

        # All comments should be processed (not filtered by order)
        assert len(comments) == 3

        # All should be deduplicated after processing
        assert bus_client.checkpoint.is_processed("12345")
        assert bus_client.checkpoint.is_processed("12346")
        assert bus_client.checkpoint.is_processed("12347")

    @pytest.mark.asyncio
    async def test_duplicate_delivery_simulation(self, bus_client, mock_subprocess):
        """Test handling duplicate deliveries across multiple fetches."""
        # First fetch
        mock_response1 = {
            "data": {
                "repository": {
                    "issue": {
                        "comments": {
                            "nodes": [
                                {
                                    "databaseId": 12345,
                                    "body": '```json\n{"from": "CU1", "msg": "first"}\n```',
                                    "createdAt": "2025-11-14T10:00:00Z",
                                    "updatedAt": "2025-11-14T10:00:00Z",
                                    "author": {"login": "user1"}
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_subprocess.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(mock_response1),
            stderr=""
        )

        comments1 = await bus_client._fetch_github_comments_incremental()
        assert len(comments1) == 1

        # Second fetch with same comment (duplicate)
        mock_response2 = {
            "data": {
                "repository": {
                    "issue": {
                        "comments": {
                            "nodes": [
                                {
                                    "databaseId": 12345,  # Duplicate
                                    "body": '```json\n{"from": "CU1", "msg": "first"}\n```',
                                    "createdAt": "2025-11-14T10:00:00Z",
                                    "updatedAt": "2025-11-14T10:00:00Z",
                                    "author": {"login": "user1"}
                                },
                                {
                                    "databaseId": 12346,  # New comment
                                    "body": '```json\n{"from": "CU2", "msg": "second"}\n```',
                                    "createdAt": "2025-11-14T10:01:00Z",
                                    "updatedAt": "2025-11-14T10:01:00Z",
                                    "author": {"login": "user2"}
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_subprocess.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(mock_response2),
            stderr=""
        )

        comments2 = await bus_client._fetch_github_comments_incremental()

        # Only new comment should be returned (duplicate filtered)
        assert len(comments2) == 1
        assert comments2[0]["msg"] == "second"

    @pytest.mark.asyncio
    async def test_checkpoint_persistence_across_restarts(self, bus_client, mock_subprocess):
        """Test checkpoint persists and resumes after restart."""
        # First session: fetch comments
        mock_response = {
            "data": {
                "repository": {
                    "issue": {
                        "comments": {
                            "nodes": [
                                {
                                    "databaseId": 12345,
                                    "body": '```json\n{"from": "CU1", "msg": "first"}\n```',
                                    "createdAt": "2025-11-14T10:00:00Z",
                                    "updatedAt": "2025-11-14T10:00:00Z",
                                    "author": {"login": "user1"}
                                }
                            ]
                        }
                    }
                }
            }
        }

        mock_subprocess.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps(mock_response),
            stderr=""
        )

        comments1 = await bus_client._fetch_github_comments_incremental()
        assert len(comments1) == 1

        # Save checkpoint path before client destruction
        checkpoint_path = bus_client.checkpoint_path

        # Simulate restart: create new client with same checkpoint
        new_client = BusClient(
            bus_path=str(bus_client.bus_path),
            agent_id="CC",
            checkpoint_dir=str(bus_client.checkpoint_path.parent)
        )

        # Verify checkpoint loaded
        assert new_client.checkpoint.last_comment_id == "12345"
        assert new_client.checkpoint.is_processed("12345")

        # Fetch again - should skip duplicate
        comments2 = await new_client._fetch_github_comments_incremental()
        assert len(comments2) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
