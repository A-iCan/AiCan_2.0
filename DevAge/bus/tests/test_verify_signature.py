#!/usr/bin/env python3
"""
Unit tests for DevAge/bus/verify_signature.py

Tests cover:
- HMAC computation and verification
- Timestamp freshness validation
- Replay attack detection (SQLite backend)
- Canonical JSON serialization
- Complete envelope verification workflow
"""

import base64
import hashlib
import hmac
import json
import os
import sqlite3
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Any

import pytest

# Import functions from verify_signature
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
from DevAge.bus.verify_signature import (
    canonical,
    compute_hmac_from_payload,
    db_connect,
    normalize_signature_field,
    replay_record_sqlite,
    replay_seen_sqlite,
    verify_envelope,
    verify_hmac,
    verify_timestamp,
)


class TestCanonical:
    """Test canonical JSON serialization"""

    def test_canonical_consistent_ordering(self):
        """Test canonical produces consistent output regardless of key order"""
        obj1 = {"z": 1, "a": 2, "m": 3}
        obj2 = {"a": 2, "m": 3, "z": 1}

        result1 = canonical(obj1)
        result2 = canonical(obj2)

        assert result1 == result2

    def test_canonical_no_whitespace(self):
        """Test canonical output has no extra whitespace"""
        obj = {"key": "value", "nested": {"inner": "data"}}

        result = canonical(obj)

        assert " " not in result
        assert "\n" not in result

    def test_canonical_handles_nested_objects(self):
        """Test canonical handles nested structures"""
        obj = {
            "level1": {
                "level2": {
                    "level3": "deep"
                }
            }
        }

        result = canonical(obj)

        # Should be valid JSON
        loaded = json.loads(result)
        assert loaded == obj

    def test_canonical_handles_arrays(self):
        """Test canonical handles arrays"""
        obj = {"array": [1, 2, 3], "nested_array": [[1, 2], [3, 4]]}

        result = canonical(obj)

        loaded = json.loads(result)
        assert loaded == obj

    def test_canonical_handles_special_characters(self):
        """Test canonical handles unicode and special characters"""
        obj = {"unicode": "测试", "special": "!@#$%"}

        result = canonical(obj)

        loaded = json.loads(result)
        assert loaded == obj


class TestComputeHmac:
    """Test HMAC computation"""

    def test_compute_hmac_produces_32_bytes(self):
        """Test HMAC produces 32 bytes (SHA256)"""
        payload = '{"test":"data"}'
        secret = "test-secret"

        result = compute_hmac_from_payload(payload, secret)

        assert len(result) == 32

    def test_compute_hmac_consistent(self):
        """Test HMAC produces same result for same input"""
        payload = '{"consistent":"test"}'
        secret = "secret-key"

        result1 = compute_hmac_from_payload(payload, secret)
        result2 = compute_hmac_from_payload(payload, secret)

        assert result1 == result2

    def test_compute_hmac_different_for_different_payload(self):
        """Test HMAC changes when payload changes"""
        secret = "secret-key"

        result1 = compute_hmac_from_payload('{"a":"1"}', secret)
        result2 = compute_hmac_from_payload('{"a":"2"}', secret)

        assert result1 != result2

    def test_compute_hmac_different_for_different_secret(self):
        """Test HMAC changes when secret changes"""
        payload = '{"test":"data"}'

        result1 = compute_hmac_from_payload(payload, "secret1")
        result2 = compute_hmac_from_payload(payload, "secret2")

        assert result1 != result2

    def test_compute_hmac_matches_expected(self):
        """Test HMAC matches known good value"""
        payload = '{"test":"data"}'
        secret = "my-secret"

        result = compute_hmac_from_payload(payload, secret)

        # Compute expected using standard library
        expected = hmac.new(
            secret.encode(),
            payload.encode("utf-8"),
            hashlib.sha256
        ).digest()

        assert result == expected


class TestNormalizeSignatureField:
    """Test signature field normalization"""

    def test_normalize_signature_with_hmac_field(self):
        """Test normalization with 'hmac' field"""
        sig_obj = {
            "alg": "HMAC-SHA256",
            "hmac": "abcdef123456"
        }

        fmt, val = normalize_signature_field(sig_obj)

        assert fmt == "hex"
        assert val == "abcdef123456"

    def test_normalize_signature_with_hmac_hex_field(self):
        """Test normalization with 'hmac_hex' field"""
        sig_obj = {
            "alg": "HMAC-SHA256",
            "hmac_hex": "fedcba654321"
        }

        fmt, val = normalize_signature_field(sig_obj)

        assert fmt == "hex"
        assert val == "fedcba654321"

    def test_normalize_signature_with_format_b64(self):
        """Test normalization with base64 format"""
        sig_obj = {
            "alg": "HMAC-SHA256",
            "format": "b64",
            "hmac": "YWJjZGVm"
        }

        fmt, val = normalize_signature_field(sig_obj)

        assert fmt == "b64"
        assert val == "YWJjZGVm"

    def test_normalize_signature_rejects_non_dict(self):
        """Test normalization rejects non-dict input"""
        with pytest.raises(ValueError, match="signature must be object"):
            normalize_signature_field("not-a-dict")

    def test_normalize_signature_rejects_non_hmac_alg(self):
        """Test normalization rejects non-HMAC algorithms"""
        sig_obj = {
            "alg": "RSA-SHA256",
            "hmac": "test"
        }

        with pytest.raises(ValueError, match="Unsupported alg"):
            normalize_signature_field(sig_obj)

    def test_normalize_signature_requires_hmac_field(self):
        """Test normalization requires hmac or hmac_hex field"""
        sig_obj = {
            "alg": "HMAC-SHA256"
            # Missing hmac field
        }

        with pytest.raises(ValueError, match="signature missing hmac"):
            normalize_signature_field(sig_obj)


class TestVerifyTimestamp:
    """Test timestamp verification"""

    def test_verify_timestamp_accepts_recent_timestamp(self):
        """Test verification accepts recent timestamp"""
        envelope = {
            "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        }

        result = verify_timestamp(envelope)

        assert result is True

    def test_verify_timestamp_rejects_old_timestamp(self):
        """Test verification rejects old timestamp"""
        old_time = datetime.now(timezone.utc) - timedelta(hours=2)
        envelope = {
            "ts": old_time.isoformat().replace('+00:00', 'Z')
        }

        result = verify_timestamp(envelope)

        assert result is False

    def test_verify_timestamp_rejects_future_timestamp(self):
        """Test verification rejects far future timestamp"""
        future_time = datetime.now(timezone.utc) + timedelta(hours=1)
        envelope = {
            "ts": future_time.isoformat().replace('+00:00', 'Z')
        }

        result = verify_timestamp(envelope)

        assert result is False

    def test_verify_timestamp_handles_timestamp_field(self):
        """Test verification works with 'timestamp' field"""
        envelope = {
            "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        }

        result = verify_timestamp(envelope)

        assert result is True

    def test_verify_timestamp_rejects_missing_timestamp(self):
        """Test verification rejects missing timestamp"""
        envelope = {}

        result = verify_timestamp(envelope)

        assert result is False

    def test_verify_timestamp_rejects_invalid_format(self):
        """Test verification rejects invalid timestamp format"""
        envelope = {
            "ts": "not-a-timestamp"
        }

        result = verify_timestamp(envelope)

        assert result is False


class TestVerifyHmac:
    """Test HMAC verification"""

    def test_verify_hmac_accepts_valid_signature(self):
        """Test HMAC verification accepts valid signature"""
        secret = "test-secret"
        envelope = {
            "from": "CC",
            "to": "ALL",
            "correlation_id": "test-123"
        }

        # Compute valid signature
        payload = canonical(envelope)
        hmac_bytes = compute_hmac_from_payload(payload, secret)
        hmac_hex = hmac_bytes.hex()

        envelope["signature"] = {
            "alg": "HMAC-SHA256",
            "hmac_hex": hmac_hex
        }

        ok, reason, fmt = verify_hmac(envelope, secret)

        assert ok is True
        assert reason == ""
        assert fmt == "hex"

    def test_verify_hmac_rejects_invalid_signature(self):
        """Test HMAC verification rejects invalid signature"""
        secret = "test-secret"
        envelope = {
            "from": "CC",
            "to": "ALL",
            "correlation_id": "test-123",
            "signature": {
                "alg": "HMAC-SHA256",
                "hmac_hex": "invalid_signature_value"
            }
        }

        ok, reason, fmt = verify_hmac(envelope, secret)

        assert ok is False
        assert reason == "signature-mismatch"

    def test_verify_hmac_rejects_wrong_secret(self):
        """Test HMAC verification rejects signature with wrong secret"""
        envelope = {
            "from": "CC",
            "to": "ALL",
            "correlation_id": "test-456"
        }

        # Sign with one secret
        payload = canonical(envelope)
        hmac_bytes = compute_hmac_from_payload(payload, "secret1")
        envelope["signature"] = {
            "alg": "HMAC-SHA256",
            "hmac_hex": hmac_bytes.hex()
        }

        # Verify with different secret
        ok, reason, fmt = verify_hmac(envelope, "secret2")

        assert ok is False
        assert reason == "signature-mismatch"

    def test_verify_hmac_handles_base64_format(self):
        """Test HMAC verification handles base64 format"""
        secret = "test-secret"
        envelope = {
            "from": "CC",
            "to": "ALL",
            "correlation_id": "test-789"
        }

        # Compute valid signature in base64
        payload = canonical(envelope)
        hmac_bytes = compute_hmac_from_payload(payload, secret)
        hmac_b64 = base64.b64encode(hmac_bytes).decode("ascii")

        envelope["signature"] = {
            "alg": "HMAC-SHA256",
            "format": "b64",
            "hmac": hmac_b64
        }

        ok, reason, fmt = verify_hmac(envelope, secret)

        assert ok is True
        assert reason == ""
        assert fmt == "b64"

    def test_verify_hmac_rejects_missing_signature(self):
        """Test HMAC verification rejects missing signature"""
        envelope = {
            "from": "CC",
            "to": "ALL"
        }

        ok, reason, fmt = verify_hmac(envelope, "secret")

        assert ok is False
        assert reason == "missing-signature"


class TestReplaySqlite:
    """Test replay detection with SQLite backend"""

    def test_replay_seen_returns_false_for_new_signature(self):
        """Test replay_seen returns False for unseen signature"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))

            result = replay_seen_sqlite(conn, "corr-123", "abc123")

            assert result is False

    def test_replay_seen_returns_true_for_recent_signature(self):
        """Test replay_seen returns True for recently seen signature"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))

            # Record signature
            replay_record_sqlite(conn, "corr-456", "def456")

            # Check if seen
            result = replay_seen_sqlite(conn, "corr-456", "def456")

            assert result is True

    def test_replay_seen_returns_false_for_old_signature(self):
        """Test replay_seen returns False for old signature outside TTL"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))

            # Record old signature (manually set old timestamp)
            old_timestamp = int(time.time()) - 7200  # 2 hours ago
            conn.execute(
                "INSERT INTO seen (correlation_id, signature_hash, created_at) VALUES (?, ?, ?)",
                ("corr-old", "old123", old_timestamp)
            )

            # Check if seen (should be expired)
            result = replay_seen_sqlite(conn, "corr-old", "old123")

            # With default TTL of 3600s, this should be expired
            assert result is False

    def test_replay_record_stores_signature(self):
        """Test replay_record stores signature in database"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))

            replay_record_sqlite(conn, "corr-789", "ghi789")

            # Verify stored
            row = conn.execute(
                "SELECT correlation_id, signature_hash FROM seen WHERE correlation_id = ?",
                ("corr-789",)
            ).fetchone()

            assert row is not None
            assert row[0] == "corr-789"
            assert row[1] == "ghi789"

    def test_replay_handles_none_correlation_id(self):
        """Test replay functions handle None correlation_id"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))

            replay_record_sqlite(conn, None, "test123")
            result = replay_seen_sqlite(conn, None, "test123")

            assert result is True


class TestDbConnect:
    """Test database connection"""

    def test_db_connect_creates_database(self):
        """Test db_connect creates database file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_create.db"

            conn = db_connect(str(db_path))

            assert db_path.exists()
            assert isinstance(conn, sqlite3.Connection)

    def test_db_connect_creates_parent_directories(self):
        """Test db_connect creates parent directories"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "subdir" / "test.db"

            conn = db_connect(str(db_path))

            assert db_path.exists()
            assert db_path.parent.exists()

    def test_db_connect_creates_tables(self):
        """Test db_connect creates required tables"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_tables.db"

            conn = db_connect(str(db_path))

            # Check if seen table exists
            result = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='seen'"
            ).fetchone()

            assert result is not None

    def test_db_connect_enables_wal_mode(self):
        """Test db_connect enables WAL mode"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_wal.db"

            conn = db_connect(str(db_path))

            # Check journal mode
            result = conn.execute("PRAGMA journal_mode").fetchone()

            assert result[0].upper() == "WAL"


class TestVerifyEnvelope:
    """Test complete envelope verification"""

    def test_verify_envelope_accepts_valid_envelope(self):
        """Test verify_envelope accepts valid complete envelope"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            # Create valid envelope
            envelope = {
                "from": "CC",
                "to": "ALL",
                "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                "correlation_id": "test-valid-001"
            }

            # Sign it
            payload = canonical(envelope)
            hmac_bytes = compute_hmac_from_payload(payload, secret)
            envelope["signature"] = {
                "alg": "HMAC-SHA256",
                "hmac_hex": hmac_bytes.hex()
            }

            ok, reason = verify_envelope(envelope, conn, secret)

            assert ok is True
            assert reason is None

    def test_verify_envelope_rejects_old_timestamp(self):
        """Test verify_envelope rejects envelope with old timestamp"""
        conn = None
        secret = "test-secret"

        envelope = {
            "from": "CC",
            "to": "ALL",
            "ts": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat().replace('+00:00', 'Z'),
            "correlation_id": "test-old"
        }

        # Sign it (even though timestamp is old)
        payload = canonical(envelope)
        hmac_bytes = compute_hmac_from_payload(payload, secret)
        envelope["signature"] = {
            "alg": "HMAC-SHA256",
            "hmac_hex": hmac_bytes.hex()
        }

        ok, reason = verify_envelope(envelope, conn, secret)

        assert ok is False
        assert reason == "timestamp-freshness-failed"

    def test_verify_envelope_rejects_invalid_signature(self):
        """Test verify_envelope rejects envelope with invalid signature"""
        conn = None
        secret = "test-secret"

        envelope = {
            "from": "CC",
            "to": "ALL",
            "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            "correlation_id": "test-invalid-sig",
            "signature": {
                "alg": "HMAC-SHA256",
                "hmac_hex": "invalid_signature"
            }
        }

        ok, reason = verify_envelope(envelope, conn, secret)

        assert ok is False
        assert reason == "signature-mismatch"

    def test_verify_envelope_detects_replay(self):
        """Test verify_envelope detects replay attacks"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = db_connect(str(db_path))
            secret = "test-secret"

            # Create valid envelope
            envelope = {
                "from": "CC",
                "to": "ALL",
                "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                "correlation_id": "test-replay-001"
            }

            # Sign it
            payload = canonical(envelope)
            hmac_bytes = compute_hmac_from_payload(payload, secret)
            envelope["signature"] = {
                "alg": "HMAC-SHA256",
                "hmac_hex": hmac_bytes.hex()
            }

            # First verification should succeed
            ok1, reason1 = verify_envelope(envelope, conn, secret)
            assert ok1 is True

            # Second verification should detect replay
            ok2, reason2 = verify_envelope(envelope, conn, secret)
            assert ok2 is False
            assert reason2 == "replay-detected"


class TestIntegrationScenarios:
    """Integration tests for complete verification workflows"""

    def test_complete_sign_and_verify_workflow(self):
        """Test complete workflow: sign message, store, verify"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "integration.db"
            conn = db_connect(str(db_path))
            secret = "integration-secret"

            # Create and sign message
            message = {
                "from": "CU",
                "to": ["CC", "GH"],
                "type": "STATUS",
                "priority": "P0",
                "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                "correlation_id": "integration-001",
                "payload": {
                    "status": "COMPLETE",
                    "summary": "Integration test"
                }
            }

            payload = canonical(message)
            hmac_bytes = compute_hmac_from_payload(payload, secret)
            message["signature"] = {
                "alg": "HMAC-SHA256",
                "hmac_hex": hmac_bytes.hex()
            }

            # Verify
            ok, reason = verify_envelope(message, conn, secret)

            assert ok is True
            assert reason is None

            # Verify stored in replay store
            sig_hex = message["signature"]["hmac_hex"]
            seen = replay_seen_sqlite(conn, "integration-001", sig_hex)
            assert seen is True

    def test_batch_verification_workflow(self):
        """Test verifying batch of messages"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "batch.db"
            conn = db_connect(str(db_path))
            secret = "batch-secret"

            results = []
            for i in range(5):
                message = {
                    "from": "CC",
                    "to": "ALL",
                    "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                    "correlation_id": f"batch-{i}"
                }

                payload = canonical(message)
                hmac_bytes = compute_hmac_from_payload(payload, secret)
                message["signature"] = {
                    "alg": "HMAC-SHA256",
                    "hmac_hex": hmac_bytes.hex()
                }

                ok, reason = verify_envelope(message, conn, secret)
                results.append(ok)

            # All should verify successfully
            assert all(results)
            assert len(results) == 5
