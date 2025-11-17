#!/usr/bin/env python3
"""
GitHub Bus Integration Tests

Contract tests for aican.integrations.github_bus module.

Tests:
1. Message reading from GitHub Issue comments
2. Message posting to GitHub Issue comments
3. Idempotency (duplicate detection)
4. Retry logic with exponential backoff
5. Schema validation
6. Error handling
"""

import pytest
import json
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch, call
from datetime import datetime, timezone

from aican.integrations.github_bus import GitHubBusClient
from aican.orchestrator.bus_schema_v3 import (
    BusMessageV3,
    Actor,
    Priority,
    MessageType,
)


@pytest.fixture
def bus_client():
    """Create GitHub bus client for testing."""
    return GitHubBusClient(
        repo="A-iCan/AiCan_2.0",
        issue_number=216,
        max_retries=4,
        base_delay=0.01  # Fast retries for testing
    )


@pytest.fixture
def sample_message():
    """Create sample bus message."""
    return BusMessageV3(
        type=MessageType.STATUS.value,
        priority=Priority.P1.value,
        actor=Actor.CC.value,
        correlation_id="test-001",
        idempotency_key="test-msg-001",
        target=["ALL"],
        notes="Test message"
    )


@pytest.fixture
def sample_github_comment():
    """Create sample GitHub API comment response."""
    return {
        "id": 12345,
        "body": """Some text before

```bus
{
  "schema": "v3",
  "type": "STATUS",
  "actor": "CC",
  "priority": "P1",
  "correlation_id": "test-001",
  "idempotency_key": "test-msg-001",
  "target": ["ALL"],
  "timestamp": "2025-11-16T10:00:00Z",
  "notes": "Test message"
}
```

Some text after
"""
    }


class TestReadMessages:
    """Test reading messages from GitHub Issue."""

    @pytest.mark.asyncio
    async def test_read_messages_success(self, bus_client, sample_github_comment):
        """Test successful message reading."""
        # Mock gh API call
        with patch.object(bus_client, '_gh_api_with_retry', return_value=json.dumps([sample_github_comment])):
            messages = await bus_client.read_messages()

        assert len(messages) == 1
        assert messages[0].correlation_id == "test-001"
        assert messages[0].type == MessageType.STATUS.value

    @pytest.mark.asyncio
    async def test_read_messages_multiple_blocks(self, bus_client):
        """Test reading multiple bus blocks from one comment."""
        comment_with_multiple = {
            "id": 12346,
            "body": """
```bus
{"schema": "v3", "type": "STATUS", "actor": "CC", "priority": "P1", "correlation_id": "test-001", "idempotency_key": "msg-001", "target": ["ALL"], "timestamp": "2025-11-16T10:00:00Z", "notes": "Message 1"}
```

```bus
{"schema": "v3", "type": "STATUS", "actor": "CU", "priority": "P2", "correlation_id": "test-002", "idempotency_key": "msg-002", "target": ["ALL"], "timestamp": "2025-11-16T10:01:00Z", "notes": "Message 2"}
```
"""
        }

        with patch.object(bus_client, '_gh_api_with_retry', return_value=json.dumps([comment_with_multiple])):
            messages = await bus_client.read_messages()

        assert len(messages) == 2
        assert messages[0].correlation_id == "test-001"
        assert messages[1].correlation_id == "test-002"

    @pytest.mark.asyncio
    async def test_read_messages_filters_schema(self, bus_client):
        """Test schema filtering."""
        comment_mixed_schema = {
            "id": 12347,
            "body": """
```bus
{"schema": "v3", "type": "STATUS", "actor": "CC", "priority": "P1", "correlation_id": "test-v3", "idempotency_key": "msg-v3", "target": ["ALL"], "timestamp": "2025-11-16T10:00:00Z", "notes": "v3 message"}
```

```bus
{"schema": "v2", "from": "CC", "to": "ALL", "msg": "v2 message"}
```
"""
        }

        with patch.object(bus_client, '_gh_api_with_retry', return_value=json.dumps([comment_mixed_schema])):
            messages = await bus_client.read_messages(filter_schema="v3")

        # Should only get v3 messages
        assert len(messages) == 1
        assert messages[0].correlation_id == "test-v3"

    @pytest.mark.asyncio
    async def test_read_messages_since_comment_id(self, bus_client, sample_github_comment):
        """Test reading only new comments after specific ID."""
        old_comment = {"id": 100, "body": "```bus\n{}\n```"}
        new_comment = sample_github_comment
        new_comment["id"] = 200

        with patch.object(bus_client, '_gh_api_with_retry', return_value=json.dumps([old_comment, new_comment])):
            messages = await bus_client.read_messages(since_comment_id=150)

        # Should only get messages after comment ID 150
        assert len(messages) == 1

    @pytest.mark.asyncio
    async def test_read_messages_no_comments(self, bus_client):
        """Test handling when no comments exist."""
        with patch.object(bus_client, '_gh_api_with_retry', return_value=json.dumps([])):
            messages = await bus_client.read_messages()

        assert len(messages) == 0

    @pytest.mark.asyncio
    async def test_read_messages_invalid_json(self, bus_client):
        """Test handling of invalid JSON in bus block."""
        invalid_comment = {
            "id": 12348,
            "body": """
```bus
{invalid json}
```
"""
        }

        with patch.object(bus_client, '_gh_api_with_retry', return_value=json.dumps([invalid_comment])):
            messages = await bus_client.read_messages()

        # Should skip invalid messages
        assert len(messages) == 0


class TestIdempotency:
    """Test idempotency (duplicate detection)."""

    @pytest.mark.asyncio
    async def test_duplicate_messages_filtered(self, bus_client):
        """Test that duplicate messages are filtered by idempotency key."""
        # Two comments with same idempotency_key
        comment1 = {
            "id": 1,
            "body": '```bus\n{"schema": "v3", "type": "STATUS", "actor": "CC", "priority": "P1", "correlation_id": "test-001", "idempotency_key": "duplicate", "target": ["ALL"], "timestamp": "2025-11-16T10:00:00Z", "notes": "First"}\n```'
        }
        comment2 = {
            "id": 2,
            "body": '```bus\n{"schema": "v3", "type": "STATUS", "actor": "CC", "priority": "P1", "correlation_id": "test-002", "idempotency_key": "duplicate", "target": ["ALL"], "timestamp": "2025-11-16T10:01:00Z", "notes": "Second"}\n```'
        }

        with patch.object(bus_client, '_gh_api_with_retry', return_value=json.dumps([comment1, comment2])):
            messages = await bus_client.read_messages()

        # Should only get first message with that idempotency key
        assert len(messages) == 1
        assert messages[0].notes == "First"
        assert "duplicate" in bus_client._seen_idempotency_keys

    @pytest.mark.asyncio
    async def test_idempotency_tracking_persists(self, bus_client):
        """Test that idempotency tracking persists across calls."""
        comment = {
            "id": 1,
            "body": '```bus\n{"schema": "v3", "type": "STATUS", "actor": "CC", "priority": "P1", "correlation_id": "test-001", "idempotency_key": "persist", "target": ["ALL"], "timestamp": "2025-11-16T10:00:00Z", "notes": "Message"}\n```'
        }

        # First call
        with patch.object(bus_client, '_gh_api_with_retry', return_value=json.dumps([comment])):
            messages1 = await bus_client.read_messages()
        assert len(messages1) == 1

        # Second call - same message
        with patch.object(bus_client, '_gh_api_with_retry', return_value=json.dumps([comment])):
            messages2 = await bus_client.read_messages()

        # Should be filtered out
        assert len(messages2) == 0


class TestPostMessage:
    """Test posting messages to GitHub Issue."""

    @pytest.mark.asyncio
    async def test_post_message_success(self, bus_client, sample_message):
        """Test successful message posting."""
        with patch.object(bus_client, '_post_comment_with_retry', return_value=True) as mock_post:
            result = await bus_client.post_message(sample_message)

        assert result is True
        mock_post.assert_called_once()

        # Verify comment body format
        call_args = mock_post.call_args[0][0]
        assert "```bus" in call_args
        assert sample_message.correlation_id in call_args

    @pytest.mark.asyncio
    async def test_post_message_with_prefix(self, bus_client, sample_message):
        """Test posting message with markdown prefix."""
        prefix = "## Test Message"

        with patch.object(bus_client, '_post_comment_with_retry', return_value=True) as mock_post:
            result = await bus_client.post_message(sample_message, comment_body_prefix=prefix)

        assert result is True
        call_args = mock_post.call_args[0][0]
        assert prefix in call_args
        assert "```bus" in call_args

    @pytest.mark.asyncio
    async def test_post_message_failure(self, bus_client, sample_message):
        """Test handling of post failure."""
        with patch.object(bus_client, '_post_comment_with_retry', return_value=False):
            result = await bus_client.post_message(sample_message)

        assert result is False


class TestRetryLogic:
    """Test retry logic with exponential backoff."""

    @pytest.mark.asyncio
    async def test_gh_api_retry_success_first_attempt(self, bus_client):
        """Test successful API call on first attempt."""
        mock_result = MagicMock(returncode=0, stdout='{"success": true}', stderr="")

        with patch('subprocess.run', return_value=mock_result) as mock_run:
            result = await bus_client._gh_api_with_retry("test/endpoint")

        assert result == '{"success": true}'
        # Should only call once
        assert mock_run.call_count == 1

    @pytest.mark.asyncio
    async def test_gh_api_retry_success_after_retries(self, bus_client):
        """Test successful API call after retries."""
        # Fail twice, then succeed
        mock_results = [
            MagicMock(returncode=1, stdout="", stderr="Error 1"),
            MagicMock(returncode=1, stdout="", stderr="Error 2"),
            MagicMock(returncode=0, stdout='{"success": true}', stderr=""),
        ]

        with patch('subprocess.run', side_effect=mock_results) as mock_run:
            result = await bus_client._gh_api_with_retry("test/endpoint")

        assert result == '{"success": true}'
        assert mock_run.call_count == 3

    @pytest.mark.asyncio
    async def test_gh_api_retry_all_fail(self, bus_client):
        """Test API call failure after all retries."""
        mock_result = MagicMock(returncode=1, stdout="", stderr="Persistent error")

        with patch('subprocess.run', return_value=mock_result) as mock_run:
            result = await bus_client._gh_api_with_retry("test/endpoint")

        assert result is None
        # Should retry max_retries + 1 times
        assert mock_run.call_count == bus_client.max_retries + 1

    @pytest.mark.asyncio
    async def test_gh_api_exponential_backoff(self, bus_client):
        """Test exponential backoff timing."""
        mock_result = MagicMock(returncode=1, stdout="", stderr="Error")

        sleep_times = []

        async def mock_sleep(delay):
            sleep_times.append(delay)

        with patch('subprocess.run', return_value=mock_result):
            with patch('asyncio.sleep', side_effect=mock_sleep):
                await bus_client._gh_api_with_retry("test/endpoint")

        # Verify exponential backoff: base_delay * 2^attempt
        expected = [
            bus_client.base_delay * (2 ** 0),  # 0.01
            bus_client.base_delay * (2 ** 1),  # 0.02
            bus_client.base_delay * (2 ** 2),  # 0.04
            bus_client.base_delay * (2 ** 3),  # 0.08
        ]
        assert sleep_times == expected

    @pytest.mark.asyncio
    async def test_post_comment_retry_logic(self, bus_client):
        """Test post comment retry logic."""
        # Fail once, then succeed
        mock_results = [
            MagicMock(returncode=1, stdout="", stderr="Error"),
            MagicMock(returncode=0, stdout='{"id": 123}', stderr=""),
        ]

        with patch('subprocess.run', side_effect=mock_results) as mock_run:
            result = await bus_client._post_comment_with_retry("Test body")

        assert result is True
        assert mock_run.call_count == 2


class TestMessageFormatting:
    """Test message formatting."""

    def test_extract_bus_blocks(self, bus_client):
        """Test extracting bus blocks from markdown."""
        markdown = """
Some text

```bus
{"test": 1}
```

More text

```bus
{"test": 2}
```

End text
"""
        blocks = bus_client._extract_bus_blocks(markdown)
        assert len(blocks) == 2
        assert '{"test": 1}' in blocks[0]
        assert '{"test": 2}' in blocks[1]

    def test_extract_bus_blocks_no_matches(self, bus_client):
        """Test extracting when no bus blocks exist."""
        markdown = """
```python
print("hello")
```

```json
{"not": "bus"}
```
"""
        blocks = bus_client._extract_bus_blocks(markdown)
        assert len(blocks) == 0

    def test_format_comment_body_no_prefix(self, bus_client, sample_message):
        """Test formatting comment body without prefix."""
        body = bus_client._format_comment_body(sample_message)

        assert body.startswith("```bus")
        assert body.endswith("```")
        assert sample_message.correlation_id in body

    def test_format_comment_body_with_prefix(self, bus_client, sample_message):
        """Test formatting comment body with prefix."""
        prefix = "## Test Message"
        body = bus_client._format_comment_body(sample_message, prefix=prefix)

        assert body.startswith(prefix)
        assert "```bus" in body
        assert sample_message.correlation_id in body


class TestGitHubAPICommands:
    """Test GitHub API command construction."""

    @pytest.mark.asyncio
    async def test_read_endpoint_correct(self, bus_client):
        """Test that read uses correct GitHub API endpoint."""
        mock_result = MagicMock(returncode=0, stdout="[]", stderr="")

        with patch('subprocess.run', return_value=mock_result) as mock_run:
            await bus_client._gh_api_with_retry(
                f"repos/{bus_client.repo}/issues/{bus_client.issue_number}/comments"
            )

        # Verify gh CLI command
        cmd = mock_run.call_args[0][0]
        assert "gh" in cmd
        assert "api" in cmd
        assert f"repos/{bus_client.repo}/issues/{bus_client.issue_number}/comments" in cmd

    @pytest.mark.asyncio
    async def test_post_endpoint_correct(self, bus_client):
        """Test that post uses correct GitHub API endpoint."""
        mock_result = MagicMock(returncode=0, stdout='{"id": 123}', stderr="")

        with patch('subprocess.run', return_value=mock_result) as mock_run:
            await bus_client._post_comment_with_retry("Test body")

        # Verify gh CLI command
        cmd = mock_run.call_args[0][0]
        assert "gh" in cmd
        assert "api" in cmd
        assert f"repos/{bus_client.repo}/issues/{bus_client.issue_number}/comments" in cmd
        assert "-X" in cmd
        assert "POST" in cmd


class TestErrorHandling:
    """Test error handling."""

    @pytest.mark.asyncio
    async def test_timeout_handling(self, bus_client):
        """Test handling of subprocess timeout."""
        import subprocess

        with patch('subprocess.run', side_effect=subprocess.TimeoutExpired("gh", 30)):
            result = await bus_client._gh_api_with_retry("test/endpoint")

        # Should handle timeout gracefully
        assert result is None

    @pytest.mark.asyncio
    async def test_exception_handling(self, bus_client):
        """Test handling of general exceptions."""
        with patch('subprocess.run', side_effect=Exception("Unexpected error")):
            result = await bus_client._gh_api_with_retry("test/endpoint")

        # Should handle exception gracefully
        assert result is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
