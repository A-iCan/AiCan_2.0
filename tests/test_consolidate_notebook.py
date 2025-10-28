#!/usr/bin/env python3
"""
Tests for the notebook consolidation script.

Validates the consolidation of scattered agent activity logs into a
canonical scientific notebook with dry-run safety mode.
"""

import json
import tempfile
import pytest
from pathlib import Path
from datetime import datetime
import sys

# Add the scripts directory to the path to import the consolidation module
sys.path.insert(0, str(Path(__file__).parent.parent / ".github" / "scripts"))

from consolidate_notebook import (
    find_repo_root,
    scan_jsonl_file,
    consolidate_logs,
    write_notebook,
    LOG_LOCATIONS,
)


class TestRepoRootFinding:
    """Test repository root detection."""
    
    def test_find_repo_root_in_git_repo(self, tmp_path):
        """Test finding repo root when .git directory exists."""
        # Create a fake .git directory
        git_dir = tmp_path / ".git"
        git_dir.mkdir()
        
        # Change to the temp directory
        import os
        original_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)
            root = find_repo_root()
            assert root == tmp_path
        finally:
            os.chdir(original_cwd)
    
    def test_find_repo_root_no_git(self, tmp_path):
        """Test fallback when no .git directory exists."""
        import os
        original_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)
            root = find_repo_root()
            # Should return current directory as fallback
            assert root == tmp_path
        finally:
            os.chdir(original_cwd)


class TestJSONLScanning:
    """Test JSONL file scanning functionality."""
    
    def test_scan_valid_jsonl(self, tmp_path):
        """Test scanning a valid JSONL file."""
        jsonl_file = tmp_path / "test.jsonl"
        test_data = [
            {"from": "agent1", "to": "agent2", "msg": "test1"},
            {"from": "agent2", "to": "agent3", "msg": "test2"},
            {"from": "agent3", "to": "agent1", "msg": "test3"},
        ]
        
        with open(jsonl_file, "w") as f:
            for entry in test_data:
                f.write(json.dumps(entry) + "\n")
        
        results = list(scan_jsonl_file(jsonl_file))
        assert len(results) == 3
        assert results[0]["from"] == "agent1"
        assert results[1]["from"] == "agent2"
        assert results[2]["from"] == "agent3"
    
    def test_scan_empty_lines(self, tmp_path):
        """Test scanning JSONL with empty lines."""
        jsonl_file = tmp_path / "test.jsonl"
        with open(jsonl_file, "w") as f:
            f.write('{"test": 1}\n')
            f.write('\n')  # Empty line
            f.write('{"test": 2}\n')
            f.write('  \n')  # Whitespace line
            f.write('{"test": 3}\n')
        
        results = list(scan_jsonl_file(jsonl_file))
        assert len(results) == 3
    
    def test_scan_invalid_json(self, tmp_path):
        """Test scanning JSONL with invalid JSON lines."""
        jsonl_file = tmp_path / "test.jsonl"
        with open(jsonl_file, "w") as f:
            f.write('{"test": 1}\n')
            f.write('invalid json\n')  # Invalid
            f.write('{"test": 2}\n')
        
        # Should skip invalid lines and continue
        results = list(scan_jsonl_file(jsonl_file))
        assert len(results) == 2
        assert results[0]["test"] == 1
        assert results[1]["test"] == 2
    
    def test_scan_nonexistent_file(self, tmp_path):
        """Test scanning a non-existent file."""
        jsonl_file = tmp_path / "nonexistent.jsonl"
        results = list(scan_jsonl_file(jsonl_file))
        assert len(results) == 0


class TestConsolidation:
    """Test log consolidation functionality."""
    
    def test_consolidate_empty_repo(self, tmp_path):
        """Test consolidation with no log files."""
        results = consolidate_logs(tmp_path)
        assert results == []
    
    def test_consolidate_with_logs(self, tmp_path):
        """Test consolidation with actual log files."""
        # Create fake log structure
        bus_dir = tmp_path / "DevAge" / "bus"
        bus_dir.mkdir(parents=True)
        
        message_bus = bus_dir / "message_bus.jsonl"
        test_entries = [
            {"from": "agent1", "ts": "2025-01-01T00:00:00Z", "msg": "test1"},
            {"from": "agent2", "ts": "2025-01-02T00:00:00Z", "msg": "test2"},
        ]
        
        with open(message_bus, "w") as f:
            for entry in test_entries:
                f.write(json.dumps(entry) + "\n")
        
        results = consolidate_logs(tmp_path)
        
        # Should have entries with metadata
        assert len(results) == 2
        assert "_consolidation_metadata" in results[0]
        assert results[0]["_consolidation_metadata"]["source_file"] == "DevAge/bus/message_bus.jsonl"
        assert "consolidated_at" in results[0]["_consolidation_metadata"]
    
    def test_consolidation_sorting(self, tmp_path):
        """Test that consolidation sorts by timestamp."""
        bus_dir = tmp_path / "DevAge" / "bus"
        bus_dir.mkdir(parents=True)
        
        message_bus = bus_dir / "message_bus.jsonl"
        test_entries = [
            {"from": "agent2", "ts": "2025-01-03T00:00:00Z", "msg": "third"},
            {"from": "agent1", "ts": "2025-01-01T00:00:00Z", "msg": "first"},
            {"from": "agent3", "ts": "2025-01-02T00:00:00Z", "msg": "second"},
        ]
        
        with open(message_bus, "w") as f:
            for entry in test_entries:
                f.write(json.dumps(entry) + "\n")
        
        results = consolidate_logs(tmp_path)
        
        # Should be sorted by timestamp
        assert results[0]["msg"] == "first"
        assert results[1]["msg"] == "second"
        assert results[2]["msg"] == "third"


class TestNotebookWriting:
    """Test notebook file writing functionality."""
    
    def test_write_dry_run(self, tmp_path):
        """Test dry-run mode creates preview file."""
        entries = [
            {"from": "agent1", "msg": "test1"},
            {"from": "agent2", "msg": "test2"},
        ]
        
        output_path = tmp_path / ".ai_can" / "notebook" / "message_notebook.jsonl"
        
        write_notebook(entries, output_path, dry_run=True, repo_root=tmp_path)
        
        # Should NOT create the canonical file
        assert not output_path.exists()
        
        # Should create preview file
        preview_dir = tmp_path / ".github" / "workflow-logs"
        assert preview_dir.exists()
        
        preview_files = list(preview_dir.glob("consolidation_preview_*.jsonl"))
        assert len(preview_files) == 1
        
        # Verify preview content
        with open(preview_files[0]) as f:
            lines = f.readlines()
        assert len(lines) == 2
        assert json.loads(lines[0])["msg"] == "test1"
        assert json.loads(lines[1])["msg"] == "test2"
    
    def test_write_no_dry_run(self, tmp_path):
        """Test non-dry-run mode creates canonical file."""
        entries = [
            {"from": "agent1", "msg": "test1"},
            {"from": "agent2", "msg": "test2"},
        ]
        
        output_path = tmp_path / ".ai_can" / "notebook" / "message_notebook.jsonl"
        
        write_notebook(entries, output_path, dry_run=False, repo_root=tmp_path)
        
        # Should create the canonical file
        assert output_path.exists()
        
        # Verify content
        with open(output_path) as f:
            lines = f.readlines()
        assert len(lines) == 2
        assert json.loads(lines[0])["msg"] == "test1"
        assert json.loads(lines[1])["msg"] == "test2"
    
    def test_write_empty_entries(self, tmp_path):
        """Test writing with no entries."""
        entries = []
        output_path = tmp_path / ".ai_can" / "notebook" / "message_notebook.jsonl"
        
        write_notebook(entries, output_path, dry_run=False, repo_root=tmp_path)
        
        # Should create an empty file
        assert output_path.exists()
        assert output_path.stat().st_size == 0


class TestEndToEnd:
    """End-to-end integration tests."""
    
    def test_full_consolidation_workflow(self, tmp_path):
        """Test complete consolidation workflow."""
        # Set up test repository structure
        bus_dir = tmp_path / "DevAge" / "bus"
        bus_dir.mkdir(parents=True)
        
        logs_dir = tmp_path / "logs"
        logs_dir.mkdir()
        
        # Create test log files
        message_bus = bus_dir / "message_bus.jsonl"
        with open(message_bus, "w") as f:
            f.write(json.dumps({"from": "agent1", "ts": "2025-01-01T00:00:00Z"}) + "\n")
            f.write(json.dumps({"from": "agent2", "ts": "2025-01-02T00:00:00Z"}) + "\n")
        
        asset_log = logs_dir / "asset_integrations.jsonl"
        with open(asset_log, "w") as f:
            f.write(json.dumps({"asset": "test", "timestamp": "2025-01-03T00:00:00Z"}) + "\n")
        
        # Run consolidation
        consolidated = consolidate_logs(tmp_path)
        
        # Verify results
        assert len(consolidated) == 3
        assert all("_consolidation_metadata" in entry for entry in consolidated)
        
        # Write to notebook
        output_path = tmp_path / ".ai_can" / "notebook" / "message_notebook.jsonl"
        write_notebook(consolidated, output_path, dry_run=False, repo_root=tmp_path)
        
        # Verify output file
        assert output_path.exists()
        with open(output_path) as f:
            written_entries = [json.loads(line) for line in f]
        assert len(written_entries) == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
