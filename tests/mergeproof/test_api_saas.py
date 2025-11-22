#!/usr/bin/env python3
"""
Tests for MergeProof SaaS API handlers.

Tests input validation, error handling, and response format.
"""

from __future__ import annotations

import unittest

from aican.mergeproof.api_saas import api_register_repo, api_trigger_analysis


class TestAPISaaS(unittest.TestCase):
    """Test SaaS API handlers."""

    def test_api_register_repo_valid(self):
        """Test valid repo registration."""
        result = api_register_repo({
            "provider": "github",
            "external_repo_slug": "test-org/test-repo",
            "tier": "pilot",
            "created_by": "test-user",
        })

        self.assertTrue(result["ok"])
        self.assertIn("repo", result)
        self.assertIsNotNone(result["repo"]["repo_id"])
        self.assertEqual(result["repo"]["external_repo_slug"], "test-org/test-repo")

    def test_api_register_repo_missing_slug(self):
        """Test repo registration with missing slug."""
        result = api_register_repo({
            "provider": "github",
        })

        self.assertFalse(result["ok"])
        self.assertIn("error", result)
        self.assertIn("required", result["error"].lower())

    def test_api_register_repo_invalid_provider(self):
        """Test repo registration with invalid provider."""
        result = api_register_repo({
            "provider": "invalid",
            "external_repo_slug": "test-org/test-repo",
        })

        self.assertFalse(result["ok"])
        self.assertIn("error", result)
        self.assertIn("unsupported", result["error"].lower())

    def test_api_trigger_analysis_valid(self):
        """Test valid analysis trigger."""
        # First register a repo
        reg_result = api_register_repo({
            "provider": "github",
            "external_repo_slug": "test-org/test-repo",
            "tier": "pilot",
        })

        self.assertTrue(reg_result["ok"])
        repo_id = reg_result["repo"]["repo_id"]

        # Trigger analysis
        trigger_result = api_trigger_analysis({
            "repo_id": repo_id,
            "provider": "github",
            "external_repo_slug": "test-org/test-repo",
            "pr_number": 123,
            "triggered_by": "manual",
        })

        self.assertTrue(trigger_result["ok"])
        self.assertIn("request", trigger_result)
        self.assertIn("result", trigger_result)

    def test_api_trigger_analysis_missing_repo_id(self):
        """Test analysis trigger with missing repo_id."""
        result = api_trigger_analysis({
            "provider": "github",
            "external_repo_slug": "test-org/test-repo",
        })

        self.assertFalse(result["ok"])
        self.assertIn("error", result)
        self.assertIn("required", result["error"].lower())

    def test_api_trigger_analysis_invalid_pr_number(self):
        """Test analysis trigger with invalid PR number."""
        reg_result = api_register_repo({
            "provider": "github",
            "external_repo_slug": "test-org/test-repo",
        })

        repo_id = reg_result["repo"]["repo_id"]

        result = api_trigger_analysis({
            "repo_id": repo_id,
            "provider": "github",
            "external_repo_slug": "test-org/test-repo",
            "pr_number": "not-a-number",
        })

        self.assertFalse(result["ok"])
        self.assertIn("error", result)
        self.assertIn("integer", result["error"].lower())


if __name__ == "__main__":
    unittest.main()

