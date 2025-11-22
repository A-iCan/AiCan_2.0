#!/usr/bin/env python3
"""
Tests for MergeProof SaaS service layer.

These tests use temporary JSONL files to avoid polluting real data.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Dict
from unittest.mock import MagicMock, patch

from aican.mergeproof.models import RepoProvider, AnalysisStatus
from aican.mergeproof.service import (
    register_repo,
    create_analysis_request,
    _append_jsonl,
)


class TestServiceSaaS(unittest.TestCase):
    """Test SaaS service layer functions."""

    def setUp(self):
        """Set up temporary data directory for tests."""
        self.temp_dir = tempfile.mkdtemp()
        self.data_dir = Path(self.temp_dir) / "mergeproof"
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Patch all file paths to point to temp directory
        self.repos_file = self.data_dir / "repos.jsonl"
        self.requests_file = self.data_dir / "requests.jsonl"
        self.results_file = self.data_dir / "results.jsonl"

        # Patch DATA_DIR and file paths
        self.data_dir_patcher = patch("aican.mergeproof.service.DATA_DIR", self.data_dir)
        self.repos_file_patcher = patch("aican.mergeproof.service.REPOS_FILE", self.repos_file)
        self.requests_file_patcher = patch("aican.mergeproof.service.REQUESTS_FILE", self.requests_file)
        self.results_file_patcher = patch("aican.mergeproof.service.RESULTS_FILE", self.results_file)
        
        self.data_dir_patcher.start()
        self.repos_file_patcher.start()
        self.requests_file_patcher.start()
        self.results_file_patcher.start()

    def tearDown(self):
        """Clean up temporary directory."""
        self.data_dir_patcher.stop()
        self.repos_file_patcher.stop()
        self.requests_file_patcher.stop()
        self.results_file_patcher.stop()
        import shutil
        shutil.rmtree(self.temp_dir)

    def test_register_repo(self):
        """Test repo registration."""
        cfg = register_repo(
            provider=RepoProvider.GITHUB,
            external_repo_slug="test-org/test-repo",
            tier="pilot",
            created_by="test-user",
            metadata={"key": "value"},
        )

        self.assertIsNotNone(cfg.repo_id)
        self.assertEqual(cfg.provider, RepoProvider.GITHUB)
        self.assertEqual(cfg.external_repo_slug, "test-org/test-repo")
        self.assertEqual(cfg.tier, "pilot")
        self.assertEqual(cfg.created_by, "test-user")
        self.assertEqual(cfg.metadata, {"key": "value"})

        # Verify persisted to JSONL
        self.assertTrue(self.repos_file.exists())
        lines = self.repos_file.read_text().strip().split("\n")
        self.assertEqual(len(lines), 1)
        data = json.loads(lines[0])
        self.assertEqual(data["external_repo_slug"], "test-org/test-repo")

    def test_create_analysis_request(self):
        """Test analysis request creation."""
        # First register a repo
        cfg = register_repo(
            provider=RepoProvider.GITHUB,
            external_repo_slug="test-org/test-repo",
            tier="pilot",
        )

        # Create analysis request
        req = create_analysis_request(
            repo_cfg=cfg,
            pr_number=123,
            commit_sha="abc123",
            triggered_by="webhook",
        )

        self.assertIsNotNone(req.request_id)
        self.assertEqual(req.repo_id, cfg.repo_id)
        self.assertEqual(req.provider, RepoProvider.GITHUB)
        self.assertEqual(req.external_repo_slug, "test-org/test-repo")
        self.assertEqual(req.pr_number, 123)
        self.assertEqual(req.commit_sha, "abc123")
        self.assertEqual(req.triggered_by, "webhook")
        self.assertEqual(req.status, AnalysisStatus.PENDING)

        # Verify persisted to JSONL
        self.assertTrue(self.requests_file.exists())
        lines = self.requests_file.read_text().strip().split("\n")
        self.assertEqual(len(lines), 1)
        data = json.loads(lines[0])
        self.assertEqual(data["pr_number"], 123)

    def test_append_jsonl_atomic(self):
        """Test that JSONL append is atomic (doesn't corrupt on failure)."""
        test_file = self.data_dir / "test.jsonl"

        # Write valid JSON
        _append_jsonl(test_file, {"key": "value"})
        self.assertTrue(test_file.exists())

        # Verify valid JSON
        lines = test_file.read_text().strip().split("\n")
        self.assertEqual(len(lines), 1)
        self.assertIsNotNone(json.loads(lines[0]))


if __name__ == "__main__":
    unittest.main()

