#!/usr/bin/env python3
"""
Unit tests for cleanup_duplicates.py
Follows Meta's pattern: automated tests before merge
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
from collections import defaultdict
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))

# Import functions from cleanup script
import cleanup_duplicates


class TestCleanupDuplicates(unittest.TestCase):
    """Test suite for GitHub issue deduplication script."""

    def test_group_by_title_no_duplicates(self):
        """Test grouping when all titles are unique."""
        mock_issue1 = Mock()
        mock_issue1.title = "Unique Issue 1"
        mock_issue2 = Mock()
        mock_issue2.title = "Unique Issue 2"

        issues = [mock_issue1, mock_issue2]
        result = cleanup_duplicates.group_by_title(issues)

        self.assertEqual(len(result), 2)
        self.assertEqual(len(result["Unique Issue 1"]), 1)
        self.assertEqual(len(result["Unique Issue 2"]), 1)

    def test_group_by_title_with_duplicates(self):
        """Test grouping when duplicates exist."""
        mock_issue1 = Mock()
        mock_issue1.title = "Duplicate Title"
        mock_issue2 = Mock()
        mock_issue2.title = "Duplicate Title"
        mock_issue3 = Mock()
        mock_issue3.title = "Unique Title"

        issues = [mock_issue1, mock_issue2, mock_issue3]
        result = cleanup_duplicates.group_by_title(issues)

        self.assertEqual(len(result), 2)
        self.assertEqual(len(result["Duplicate Title"]), 2)
        self.assertEqual(len(result["Unique Title"]), 1)

    def test_group_by_title_whitespace_normalization(self):
        """Test that whitespace is normalized in titles."""
        mock_issue1 = Mock()
        mock_issue1.title = "  Title with spaces  "
        mock_issue2 = Mock()
        mock_issue2.title = "Title with spaces"

        issues = [mock_issue1, mock_issue2]
        result = cleanup_duplicates.group_by_title(issues)

        # Should be grouped together after normalization
        self.assertEqual(len(result), 1)
        self.assertEqual(len(list(result.values())[0]), 2)

    @patch('cleanup_duplicates.os.getenv')
    def test_get_github_client_no_token(self, mock_getenv):
        """Test that missing token raises SystemExit."""
        mock_getenv.return_value = None

        with self.assertRaises(SystemExit) as cm:
            cleanup_duplicates.get_github_client()

        self.assertEqual(cm.exception.code, 1)

    @patch('cleanup_duplicates.os.getenv')
    @patch('cleanup_duplicates.Github')
    def test_get_github_client_with_token(self, mock_github, mock_getenv):
        """Test successful client creation with token."""
        mock_getenv.return_value = "ghp_test_token"

        client = cleanup_duplicates.get_github_client()

        mock_github.assert_called_once_with("ghp_test_token")
        self.assertIsNotNone(client)

    def test_close_duplicates_dry_run(self):
        """Test dry-run mode doesn't actually close issues."""
        from datetime import datetime

        mock_issue1 = Mock()
        mock_issue1.title = "Test Issue"
        mock_issue1.number = 1
        mock_issue1.created_at = datetime(2024, 1, 1)

        mock_issue2 = Mock()
        mock_issue2.title = "Test Issue"
        mock_issue2.number = 2
        mock_issue2.created_at = datetime(2024, 1, 2)

        issues_by_title = {"Test Issue": [mock_issue1, mock_issue2]}

        # Run in dry-run mode
        cleanup_duplicates.close_duplicates(issues_by_title, dry_run=True)

        # Verify no actual close calls were made
        mock_issue2.create_comment.assert_not_called()
        mock_issue2.edit.assert_not_called()

    def test_close_duplicates_keeps_oldest(self):
        """Test that oldest issue is kept, newer ones closed."""
        from datetime import datetime

        mock_issue1 = Mock()
        mock_issue1.title = "Test Issue"
        mock_issue1.number = 1
        mock_issue1.created_at = datetime(2024, 1, 1)  # Oldest

        mock_issue2 = Mock()
        mock_issue2.title = "Test Issue"
        mock_issue2.number = 2
        mock_issue2.created_at = datetime(2024, 1, 2)  # Newer

        mock_issue3 = Mock()
        mock_issue3.title = "Test Issue"
        mock_issue3.number = 3
        mock_issue3.created_at = datetime(2024, 1, 3)  # Newest

        issues_by_title = {"Test Issue": [mock_issue2, mock_issue1, mock_issue3]}

        # Run actual close (not dry-run)
        cleanup_duplicates.close_duplicates(issues_by_title, dry_run=False)

        # Verify issue 1 (oldest) was NOT closed
        mock_issue1.create_comment.assert_not_called()
        mock_issue1.edit.assert_not_called()

        # Verify issues 2 and 3 (newer) WERE closed
        mock_issue2.create_comment.assert_called_once()
        mock_issue2.edit.assert_called_once_with(state='closed')
        mock_issue3.create_comment.assert_called_once()
        mock_issue3.edit.assert_called_once_with(state='closed')


class TestScriptIntegration(unittest.TestCase):
    """Integration tests for the full script."""

    def test_script_imports_successfully(self):
        """Test that all required imports are available."""
        try:
            import cleanup_duplicates
            from github import Github, GithubException
            self.assertTrue(True)
        except ImportError as e:
            self.fail(f"Import failed: {e}")

    def test_script_has_required_functions(self):
        """Test that all required functions exist."""
        required_functions = [
            'get_github_client',
            'fetch_jules_issues',
            'group_by_title',
            'close_duplicates',
            'main'
        ]

        for func_name in required_functions:
            self.assertTrue(
                hasattr(cleanup_duplicates, func_name),
                f"Missing required function: {func_name}"
            )


if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)
