"""
Tests for Team Bus Polling Agent

Test Coverage:
1. BUS command parsing (inline, fenced blocks)
2. GitHub API integration (mocked)
3. State management (Firestore simulation)
4. Bus integration (existing bus_client_v3)
5. STATUS/DIRECTIVE posting
6. End-to-end flow

Authority: CC (Claude Code)
SOP Version: v25.1
"""

import asyncio
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

from aican.agents.team_bus_agent import (
    BusCommand,
    BusCommandParser,
    GitHubIssueClient,
    TeamBusPollingAgent,
    TeamBusState,
    TeamBusStateManager,
)
from aican.orchestrator.bus_schema_v3 import Actor, MessageType, Priority


# Fixtures
@pytest.fixture
def temp_state_file():
    """Create temporary state file for testing"""
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".json") as f:
        temp_path = f.name
    yield temp_path
    Path(temp_path).unlink(missing_ok=True)


@pytest.fixture
def state_manager(temp_state_file):
    """Create TeamBusStateManager with temp file"""
    return TeamBusStateManager(temp_state_file)


@pytest.fixture
def mock_github_client():
    """Mock GitHub API client"""
    client = MagicMock(spec=GitHubIssueClient)
    client.repo = "A-iCan/AiCan_2.0"
    client.issue_number = 525
    return client


@pytest.fixture
def mock_bus_client():
    """Mock Bus Client V3"""
    client = MagicMock()
    client.post_coordination_v3 = AsyncMock()
    return client


# Test BusCommandParser
class TestBusCommandParser:
    """Test BUS command parsing from GitHub comments"""

    def test_parse_inline_command_no_payload(self):
        """Test parsing inline BUS command without payload"""
        comment = {
            "id": 12345,
            "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-12345",
            "user": {"login": "test-user"},
            "created_at": "2025-11-15T10:00:00Z",
            "body": "BUS: MLOPS_WEEKLY_REVIEW",
        }

        commands = BusCommandParser.parse_comment(comment)

        assert len(commands) == 1
        assert commands[0].task_type == "MLOPS_WEEKLY_REVIEW"
        assert commands[0].payload == {}
        assert commands[0].comment_id == 12345
        assert commands[0].author == "test-user"

    def test_parse_inline_command_with_payload(self):
        """Test parsing inline BUS command with JSON payload"""
        comment = {
            "id": 12346,
            "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-12346",
            "user": {"login": "test-user"},
            "created_at": "2025-11-15T10:00:00Z",
            "body": 'BUS: PRUNER_H62_RUN {"phase": "EVALUATE", "dry_run": true}',
        }

        commands = BusCommandParser.parse_comment(comment)

        assert len(commands) == 1
        assert commands[0].task_type == "PRUNER_H62_RUN"
        assert commands[0].payload == {"phase": "EVALUATE", "dry_run": True}

    def test_parse_multiple_inline_commands(self):
        """Test parsing multiple inline BUS commands in one comment"""
        comment = {
            "id": 12347,
            "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-12347",
            "user": {"login": "test-user"},
            "created_at": "2025-11-15T10:00:00Z",
            "body": """
BUS: MLOPS_WEEKLY_REVIEW {"time_window": "last_7_days"}
Some discussion text
BUS: SALES_DAILY_OUTREACH
More text
BUS: PRODUCT_SYNC {"force": true}
            """,
        }

        commands = BusCommandParser.parse_comment(comment)

        assert len(commands) == 3
        assert commands[0].task_type == "MLOPS_WEEKLY_REVIEW"
        assert commands[0].payload == {"time_window": "last_7_days"}
        assert commands[1].task_type == "SALES_DAILY_OUTREACH"
        assert commands[1].payload == {}
        assert commands[2].task_type == "PRODUCT_SYNC"
        assert commands[2].payload == {"force": True}

    def test_parse_fenced_block(self):
        """Test parsing fenced ```bus block"""
        comment = {
            "id": 12348,
            "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-12348",
            "user": {"login": "test-user"},
            "created_at": "2025-11-15T10:00:00Z",
            "body": """
Here are today's tasks:

```bus
MLOPS_WEEKLY_REVIEW {"time_window": "last_7_days"}
PRUNER_H62_RUN {"phase": "EVALUATE"}
SALES_DAILY_OUTREACH
```

Please execute these ASAP.
            """,
        }

        commands = BusCommandParser.parse_comment(comment)

        assert len(commands) == 3
        assert commands[0].task_type == "MLOPS_WEEKLY_REVIEW"
        assert commands[1].task_type == "PRUNER_H62_RUN"
        assert commands[2].task_type == "SALES_DAILY_OUTREACH"

    def test_parse_mixed_inline_and_fenced(self):
        """Test parsing both inline and fenced commands in same comment"""
        comment = {
            "id": 12349,
            "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-12349",
            "user": {"login": "test-user"},
            "created_at": "2025-11-15T10:00:00Z",
            "body": """
BUS: INCIDENT_RESPONSE {"severity": "P0"}

Also run these:

```bus
MLOPS_WEEKLY_REVIEW
SALES_DAILY_OUTREACH
```
            """,
        }

        commands = BusCommandParser.parse_comment(comment)

        assert len(commands) == 3
        assert commands[0].task_type == "INCIDENT_RESPONSE"
        assert commands[1].task_type == "MLOPS_WEEKLY_REVIEW"
        assert commands[2].task_type == "SALES_DAILY_OUTREACH"

    def test_parse_invalid_json_payload(self):
        """Test graceful handling of invalid JSON payload"""
        comment = {
            "id": 12350,
            "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-12350",
            "user": {"login": "test-user"},
            "created_at": "2025-11-15T10:00:00Z",
            "body": 'BUS: MLOPS_WEEKLY_REVIEW {invalid json}',
        }

        commands = BusCommandParser.parse_comment(comment)

        # Should still create command with empty payload
        assert len(commands) == 1
        assert commands[0].task_type == "MLOPS_WEEKLY_REVIEW"
        assert commands[0].payload == {}

    def test_parse_empty_comment(self):
        """Test parsing comment with no BUS commands"""
        comment = {
            "id": 12351,
            "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-12351",
            "user": {"login": "test-user"},
            "created_at": "2025-11-15T10:00:00Z",
            "body": "Just a regular comment with no BUS commands",
        }

        commands = BusCommandParser.parse_comment(comment)

        assert len(commands) == 0

    def test_case_insensitive_bus_keyword(self):
        """Test that BUS: keyword is case-insensitive"""
        comment = {
            "id": 12352,
            "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-12352",
            "user": {"login": "test-user"},
            "created_at": "2025-11-15T10:00:00Z",
            "body": """
bus: MLOPS_WEEKLY_REVIEW
Bus: SALES_DAILY_OUTREACH
BUS: PRODUCT_SYNC
            """,
        }

        commands = BusCommandParser.parse_comment(comment)

        # All three should be parsed (case-insensitive)
        assert len(commands) == 3


# Test TeamBusStateManager
class TestTeamBusStateManager:
    """Test state management (Firestore simulation)"""

    def test_load_state_new_file(self, state_manager, temp_state_file):
        """Test loading state when file doesn't exist"""
        # Remove file to simulate first run
        Path(temp_state_file).unlink(missing_ok=True)

        state = state_manager.load_state()

        assert state.last_processed_comment_id == 0
        assert state.total_commands_processed == 0
        assert state.last_run_timestamp is not None

    def test_save_and_load_state(self, state_manager):
        """Test saving and loading state roundtrip"""
        # Create state
        state = TeamBusState(
            last_processed_comment_id=12345,
            last_run_timestamp="2025-11-15T10:00:00Z",
            total_commands_processed=42,
            last_status_comment_url="https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-99999",
        )

        # Save
        state_manager.save_state(state)

        # Load
        loaded_state = state_manager.load_state()

        # Verify
        assert loaded_state.last_processed_comment_id == 12345
        assert loaded_state.total_commands_processed == 42
        assert loaded_state.last_status_comment_url == "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-99999"

    def test_load_corrupted_state(self, state_manager, temp_state_file):
        """Test graceful handling of corrupted state file"""
        # Write invalid JSON
        with open(temp_state_file, "w") as f:
            f.write("{invalid json")

        # Should return fresh state instead of crashing
        state = state_manager.load_state()

        assert state.last_processed_comment_id == 0
        assert state.total_commands_processed == 0


# Test GitHubIssueClient
class TestGitHubIssueClient:
    """Test GitHub API client (mocked)"""

    @patch("subprocess.run")
    def test_get_comments_since(self, mock_run):
        """Test fetching comments since last_comment_id"""
        # Mock gh CLI response
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps([
                {
                    "id": 100,
                    "body": "Old comment",
                    "user": {"login": "user1"},
                    "created_at": "2025-11-14T10:00:00Z",
                    "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-100",
                },
                {
                    "id": 101,
                    "body": "BUS: MLOPS_WEEKLY_REVIEW",
                    "user": {"login": "user2"},
                    "created_at": "2025-11-15T10:00:00Z",
                    "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-101",
                },
                {
                    "id": 102,
                    "body": "BUS: SALES_DAILY_OUTREACH",
                    "user": {"login": "user3"},
                    "created_at": "2025-11-15T11:00:00Z",
                    "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-102",
                },
            ]),
        )

        client = GitHubIssueClient("A-iCan/AiCan_2.0", 525)
        comments = client.get_comments_since(last_comment_id=100)

        # Should only return comments with id > 100
        assert len(comments) == 2
        assert comments[0]["id"] == 101
        assert comments[1]["id"] == 102

    @patch("subprocess.run")
    def test_post_comment(self, mock_run):
        """Test posting STATUS/DIRECTIVE comment"""
        # Mock gh CLI response
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=json.dumps({
                "id": 103,
                "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-103",
            }),
        )

        client = GitHubIssueClient("A-iCan/AiCan_2.0", 525)
        url = client.post_comment("STATUS: All systems operational")

        assert url == "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-103"


# Test TeamBusPollingAgent
class TestTeamBusPollingAgent:
    """Test Team Bus Polling Agent integration"""

    @pytest.mark.asyncio
    async def test_process_command(
        self, mock_github_client, state_manager, mock_bus_client
    ):
        """Test processing single BUS command"""
        agent = TeamBusPollingAgent(mock_github_client, state_manager, mock_bus_client)

        cmd = BusCommand(
            comment_id=12345,
            comment_url="https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-12345",
            author="test-user",
            created_at="2025-11-15T10:00:00Z",
            task_type="MLOPS_WEEKLY_REVIEW",
            payload={"time_window": "last_7_days"},
            raw_command='BUS: MLOPS_WEEKLY_REVIEW {"time_window": "last_7_days"}',
        )

        result = await agent._process_command(cmd)

        # Verify result
        assert result["task_type"] == "MLOPS_WEEKLY_REVIEW"
        assert result["status"] == "DISPATCHED"
        assert result["author"] == "test-user"
        assert "correlation_id" in result
        assert "idempotency_key" in result

        # Verify bus was called
        assert mock_bus_client.post_coordination_v3.called

    @pytest.mark.asyncio
    async def test_run_once_no_new_comments(
        self, mock_github_client, state_manager, mock_bus_client
    ):
        """Test run_once when no new comments"""
        mock_github_client.get_comments_since.return_value = []

        agent = TeamBusPollingAgent(mock_github_client, state_manager, mock_bus_client)
        result = await agent.run_once()

        assert result["commands_processed"] == 0
        assert result["comments_fetched"] == 0

    @pytest.mark.asyncio
    async def test_run_once_with_new_commands(
        self, mock_github_client, state_manager, mock_bus_client
    ):
        """Test run_once with new BUS commands"""
        # Mock GitHub comments
        mock_github_client.get_comments_since.return_value = [
            {
                "id": 101,
                "body": "BUS: MLOPS_WEEKLY_REVIEW",
                "user": {"login": "user1"},
                "created_at": "2025-11-15T10:00:00Z",
                "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-101",
            },
            {
                "id": 102,
                "body": 'BUS: SALES_DAILY_OUTREACH {"priority": "high"}',
                "user": {"login": "user2"},
                "created_at": "2025-11-15T11:00:00Z",
                "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-102",
            },
        ]

        # Mock GitHub post_comment
        mock_github_client.post_comment.return_value = (
            "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-103"
        )

        agent = TeamBusPollingAgent(mock_github_client, state_manager, mock_bus_client)
        result = await agent.run_once()

        # Verify results
        assert result["commands_processed"] == 2
        assert result["comments_fetched"] == 2
        assert "status_comment_url" in result

        # Verify state was updated
        state = state_manager.load_state()
        assert state.last_processed_comment_id == 102
        assert state.total_commands_processed == 2

    @pytest.mark.asyncio
    async def test_priority_mapping(
        self, mock_github_client, state_manager, mock_bus_client
    ):
        """Test task type to priority mapping"""
        agent = TeamBusPollingAgent(mock_github_client, state_manager, mock_bus_client)

        # P0: Critical
        assert agent._get_priority_for_task("INCIDENT_RESPONSE") == Priority.P0
        assert agent._get_priority_for_task("SECURITY_ALERT") == Priority.P0

        # P1: High
        assert agent._get_priority_for_task("MLOPS_WEEKLY_REVIEW") == Priority.P1
        assert agent._get_priority_for_task("PRUNER_H62_RUN") == Priority.P1

        # P2: Normal (default)
        assert agent._get_priority_for_task("SALES_DAILY_OUTREACH") == Priority.P2
        assert agent._get_priority_for_task("UNKNOWN_TASK") == Priority.P2

        # P3: Low
        assert agent._get_priority_for_task("DOCS_UPDATE") == Priority.P3
        assert agent._get_priority_for_task("REFACTORING") == Priority.P3


# Integration tests
class TestTeamBusAgentE2E:
    """End-to-end integration tests"""

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_full_flow_with_real_bus(self, temp_state_file):
        """
        Test full flow with real bus_client (not mocked)

        This test requires DevAge/bus/message_bus.jsonl to be writable
        """
        # Skip if in CI environment (no real bus available)
        import os
        if os.environ.get("CI"):
            pytest.skip("Skipping integration test in CI environment")

        from aican.orchestrator.bus_client import get_bus_client_v3

        # Create real components
        github_client = MagicMock(spec=GitHubIssueClient)
        github_client.repo = "A-iCan/AiCan_2.0"
        github_client.issue_number = 525
        github_client.get_comments_since.return_value = [
            {
                "id": 999,
                "body": "BUS: MLOPS_WEEKLY_REVIEW",
                "user": {"login": "test-user"},
                "created_at": "2025-11-15T10:00:00Z",
                "html_url": "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-999",
            }
        ]
        github_client.post_comment.return_value = (
            "https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-1000"
        )

        state_manager = TeamBusStateManager(temp_state_file)
        bus_client = get_bus_client_v3(actor=Actor.CC)

        agent = TeamBusPollingAgent(github_client, state_manager, bus_client)

        # Run once
        result = await agent.run_once()

        # Verify
        assert result["commands_processed"] == 1

        # Verify message was posted to bus
        # (Would need to read DevAge/bus/message_bus.jsonl to fully verify)


# Pytest configuration
def pytest_configure(config):
    """Configure pytest markers"""
    config.addinivalue_line("markers", "integration: mark test as integration test")
