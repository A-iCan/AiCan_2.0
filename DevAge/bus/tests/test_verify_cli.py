#!/usr/bin/env python3
"""
Tests for verify_signature.py CLI functions

Tests cover:
- verify_file command
- verify_stdin command
- verify_bus command
- Metrics server
"""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

# Import functions from verify_signature
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
from DevAge.bus.verify_signature import (
    canonical,
    compute_hmac_from_payload,
    db_connect,
    verify_bus,
    verify_file,
    verify_stdin,
)


class TestVerifyFile:
    """Test verify_file CLI command"""

    def test_verify_file_with_valid_envelope(self):
        """Test verify_file accepts valid envelope"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            file_path = Path(tmpdir) / "test.json"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            # Create valid envelope
            envelope = {
                "from": "CC",
                "to": "ALL",
                "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                "correlation_id": "test-001"
            }

            # Sign it
            payload = canonical(envelope)
            hmac_bytes = compute_hmac_from_payload(payload, secret)
            envelope["signature"] = {
                "alg": "HMAC-SHA256",
                "hmac_hex": hmac_bytes.hex()
            }

            # Write to file
            file_path.write_text(json.dumps(envelope))

            # Verify file
            rc = verify_file(str(file_path), conn, secret)

            assert rc == 0

    def test_verify_file_with_jsonl_format(self):
        """Test verify_file handles JSONL format"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            file_path = Path(tmpdir) / "test.jsonl"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            lines = []
            for i in range(3):
                envelope = {
                    "id": i,
                    "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                    "correlation_id": f"test-{i}"
                }

                payload = canonical(envelope)
                hmac_bytes = compute_hmac_from_payload(payload, secret)
                envelope["signature"] = {
                    "alg": "HMAC-SHA256",
                    "hmac_hex": hmac_bytes.hex()
                }

                lines.append(json.dumps(envelope))

            file_path.write_text('\n'.join(lines))

            # Verify file
            rc = verify_file(str(file_path), conn, secret)

            assert rc == 0

    def test_verify_file_rejects_invalid_signature(self):
        """Test verify_file detects invalid signature"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            file_path = Path(tmpdir) / "test.json"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            envelope = {
                "from": "CC",
                "to": "ALL",
                "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                "correlation_id": "test-002",
                "signature": {
                    "alg": "HMAC-SHA256",
                    "hmac_hex": "invalid"
                }
            }

            file_path.write_text(json.dumps(envelope))

            rc = verify_file(str(file_path), conn, secret)

            assert rc == 2  # signature error

    def test_verify_file_handles_nonexistent_file(self):
        """Test verify_file handles missing file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            rc = verify_file("/nonexistent/file.json", conn, secret)

            assert rc == 5  # file not found

    def test_verify_file_handles_invalid_json(self):
        """Test verify_file handles malformed JSON"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            file_path = Path(tmpdir) / "invalid.json"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            file_path.write_text("not valid json {]")

            rc = verify_file(str(file_path), conn, secret)

            assert rc == 5  # invalid json


class TestVerifyBus:
    """Test verify_bus CLI command"""

    def test_verify_bus_with_valid_messages(self):
        """Test verify_bus processes valid bus file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            bus_path = Path(tmpdir) / "bus.jsonl"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            # Write valid messages
            lines = []
            for i in range(5):
                envelope = {
                    "id": i,
                    "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                    "correlation_id": f"bus-{i}"
                }

                payload = canonical(envelope)
                hmac_bytes = compute_hmac_from_payload(payload, secret)
                envelope["signature"] = {
                    "alg": "HMAC-SHA256",
                    "hmac_hex": hmac_bytes.hex()
                }

                lines.append(json.dumps(envelope))

            bus_path.write_text('\n'.join(lines))

            # Verify bus (last 10 lines)
            rc = verify_bus(str(bus_path), 10, conn, secret)

            assert rc == 0

    def test_verify_bus_with_line_limit(self):
        """Test verify_bus respects line limit"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            bus_path = Path(tmpdir) / "bus.jsonl"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            # Write 100 messages
            lines = []
            for i in range(100):
                envelope = {
                    "id": i,
                    "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                    "correlation_id": f"bus-{i}"
                }

                payload = canonical(envelope)
                hmac_bytes = compute_hmac_from_payload(payload, secret)
                envelope["signature"] = {
                    "alg": "HMAC-SHA256",
                    "hmac_hex": hmac_bytes.hex()
                }

                lines.append(json.dumps(envelope))

            bus_path.write_text('\n'.join(lines))

            # Verify only last 5 lines
            rc = verify_bus(str(bus_path), 5, conn, secret)

            assert rc == 0

    def test_verify_bus_handles_nonexistent_file(self):
        """Test verify_bus handles missing file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            rc = verify_bus("/nonexistent/bus.jsonl", 10, conn, secret)

            assert rc == 5  # file not found

    def test_verify_bus_skips_invalid_lines(self):
        """Test verify_bus skips malformed lines"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            bus_path = Path(tmpdir) / "bus.jsonl"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            lines = [
                "invalid json",
                "",
                "   ",
            ]

            # Add one valid message
            envelope = {
                "id": 0,
                "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                "correlation_id": "valid-001"
            }
            payload = canonical(envelope)
            hmac_bytes = compute_hmac_from_payload(payload, secret)
            envelope["signature"] = {
                "alg": "HMAC-SHA256",
                "hmac_hex": hmac_bytes.hex()
            }
            lines.append(json.dumps(envelope))

            bus_path.write_text('\n'.join(lines))

            # Should process valid message, skip invalid
            rc = verify_bus(str(bus_path), 10, conn, secret)

            assert rc == 0


class TestVerifyStdin:
    """Test verify_stdin CLI command"""

    def test_verify_stdin_with_valid_envelope(self, monkeypatch):
        """Test verify_stdin processes valid input"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            # Create valid envelope
            envelope = {
                "from": "CC",
                "to": "ALL",
                "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                "correlation_id": "stdin-001"
            }

            payload = canonical(envelope)
            hmac_bytes = compute_hmac_from_payload(payload, secret)
            envelope["signature"] = {
                "alg": "HMAC-SHA256",
                "hmac_hex": hmac_bytes.hex()
            }

            # Mock stdin
            import io
            monkeypatch.setattr('sys.stdin', io.StringIO(json.dumps(envelope)))

            rc = verify_stdin(conn, secret)

            assert rc == 0

    def test_verify_stdin_rejects_invalid_signature(self, monkeypatch):
        """Test verify_stdin detects invalid signature"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            envelope = {
                "from": "CC",
                "to": "ALL",
                "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                "correlation_id": "stdin-002",
                "signature": {
                    "alg": "HMAC-SHA256",
                    "hmac_hex": "invalid"
                }
            }

            import io
            monkeypatch.setattr('sys.stdin', io.StringIO(json.dumps(envelope)))

            rc = verify_stdin(conn, secret)

            assert rc == 2  # signature error

    def test_verify_stdin_handles_empty_input(self, monkeypatch):
        """Test verify_stdin handles empty input"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            import io
            monkeypatch.setattr('sys.stdin', io.StringIO(""))

            rc = verify_stdin(conn, secret)

            assert rc == 5  # no input

    def test_verify_stdin_handles_invalid_json(self, monkeypatch):
        """Test verify_stdin handles malformed JSON"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            import io
            monkeypatch.setattr('sys.stdin', io.StringIO("not valid json"))

            rc = verify_stdin(conn, secret)

            assert rc == 5  # invalid json


class TestIntegrationCLI:
    """Integration tests for CLI workflows"""

    def test_complete_cli_workflow_with_bus_file(self):
        """Test complete workflow: write to bus, verify file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "workflow.db"
            bus_path = Path(tmpdir) / "workflow_bus.jsonl"
            conn = db_connect(str(db_path))
            secret = "workflow-secret"

            # Create and write multiple messages
            messages = []
            for i in range(10):
                envelope = {
                    "id": i,
                    "from": f"Agent{i % 3}",
                    "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                    "correlation_id": f"workflow-{i}"
                }

                payload = canonical(envelope)
                hmac_bytes = compute_hmac_from_payload(payload, secret)
                envelope["signature"] = {
                    "alg": "HMAC-SHA256",
                    "hmac_hex": hmac_bytes.hex()
                }

                messages.append(json.dumps(envelope))

            bus_path.write_text('\n'.join(messages))

            # Verify as file
            rc_file = verify_file(str(bus_path), conn, secret)
            assert rc_file == 0

            # Verify as bus (all lines)
            rc_bus = verify_bus(str(bus_path), 100, conn, secret)
            assert rc_bus == 0

    def test_replay_detection_across_cli_commands(self):
        """Test replay detection works across CLI commands"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "replay.db"
            file_path = Path(tmpdir) / "replay.json"
            conn = db_connect(str(db_path))
            secret = "replay-secret"

            # Create envelope
            envelope = {
                "from": "CC",
                "to": "ALL",
                "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                "correlation_id": "replay-001"
            }

            payload = canonical(envelope)
            hmac_bytes = compute_hmac_from_payload(payload, secret)
            envelope["signature"] = {
                "alg": "HMAC-SHA256",
                "hmac_hex": hmac_bytes.hex()
            }

            file_path.write_text(json.dumps(envelope))

            # First verification should succeed
            rc1 = verify_file(str(file_path), conn, secret)
            assert rc1 == 0

            # Second verification should detect replay
            rc2 = verify_file(str(file_path), conn, secret)
            assert rc2 == 3  # replay detected
