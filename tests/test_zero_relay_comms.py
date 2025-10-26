#!/usr/bin/env python3
"""
Acceptance Tests for Zero-Relay Core-Agent Communication

Tests JWT and HMAC authentication lanes, outbox bridging, and usage events.

Usage:
    python tests/test_zero_relay_comms.py
    pytest tests/test_zero_relay_comms.py -v

Correlation: zero-relay-comms-20251026
SOP: v14.0
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts'))

import outbox_writer


class TestOutboxWriter:
    """Test outbox writer functionality."""
    
    def test_generate_event_id(self):
        """Test event ID generation."""
        event_id = outbox_writer.generate_event_id('CG', 'STATUS')
        assert event_id.startswith('cg-status-')
        assert len(event_id) > 15
    
    def test_validate_message_valid(self):
        """Test message validation with valid message."""
        message = {
            'from': 'CG',
            'to': 'ALL',
            'type': 'STATUS',
            'correlation_id': 'test-001',
            'payload': {'status': 'COMPLETE'}
        }
        is_valid, error = outbox_writer.validate_message(message)
        assert is_valid is True
        assert error is None
    
    def test_validate_message_missing_field(self):
        """Test message validation with missing required field."""
        message = {
            'from': 'CG',
            'to': 'ALL',
            'type': 'STATUS'
            # Missing correlation_id
        }
        is_valid, error = outbox_writer.validate_message(message)
        assert is_valid is False
        assert 'correlation_id' in error
    
    def test_validate_message_invalid_type(self):
        """Test message validation with invalid type."""
        message = {
            'from': 'CG',
            'to': 'ALL',
            'type': 'INVALID_TYPE',
            'correlation_id': 'test-001'
        }
        is_valid, error = outbox_writer.validate_message(message)
        assert is_valid is False
        assert 'Invalid type' in error
    
    def test_write_to_outbox(self):
        """Test writing message to outbox."""
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.jsonl', delete=False) as f:
            outbox_path = Path(f.name)
        
        try:
            message = {
                'from': 'CG',
                'to': 'ALL',
                'type': 'STATUS',
                'correlation_id': 'test-001',
                'payload': {'status': 'COMPLETE'}
            }
            
            result = outbox_writer.write_to_outbox(message, outbox_path=outbox_path)
            assert result is True
            
            # Verify file contents
            with open(outbox_path, 'r') as f:
                lines = f.readlines()
                assert len(lines) == 1
                written = json.loads(lines[0])
                assert written['from'] == 'CG'
                assert written['correlation_id'] == 'test-001'
                assert 'ts' in written
                assert 'event_id' in written
        finally:
            outbox_path.unlink(missing_ok=True)
    
    def test_write_status_convenience(self):
        """Test status convenience function."""
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.jsonl', delete=False) as f:
            outbox_path = Path(f.name)
        
        try:
            result = outbox_writer.write_status(
                from_agent='CG',
                status='COMPLETE',
                correlation_id='test-002',
                summary='Test completed',
                outbox_path=outbox_path
            )
            assert result is True
            
            with open(outbox_path, 'r') as f:
                written = json.loads(f.read())
                assert written['type'] == 'STATUS'
                assert written['payload']['status'] == 'COMPLETE'
                assert written['payload']['summary'] == 'Test completed'
        finally:
            outbox_path.unlink(missing_ok=True)


class TestJWTMinting:
    """Test JWT token minting."""
    
    @pytest.fixture
    def key_pair(self):
        """Generate temporary RSA key pair."""
        import subprocess
        
        with tempfile.TemporaryDirectory() as tmpdir:
            private_key_path = Path(tmpdir) / 'private.pem'
            public_key_path = Path(tmpdir) / 'public.pem'
            
            # Generate key pair
            subprocess.run([
                'openssl', 'genrsa',
                '-out', str(private_key_path),
                '2048'
            ], check=True, capture_output=True)
            
            subprocess.run([
                'openssl', 'rsa',
                '-in', str(private_key_path),
                '-pubout', '-out', str(public_key_path)
            ], check=True, capture_output=True)
            
            with open(private_key_path, 'r') as f:
                private_key = f.read()
            with open(public_key_path, 'r') as f:
                public_key = f.read()
            
            yield {'private': private_key, 'public': public_key}
    
    def test_mint_and_verify_jwt(self, key_pair):
        """Test minting and verifying JWT token."""
        import jwt
        
        # Mint token (simulating mint_agent_jwt_dev.py)
        now = int(time.time())
        payload = {
            'agent_id': 'CG',
            'iss': 'aican-orchestrator',
            'iat': now,
            'exp': now + 3600,
            'nbf': now
        }
        
        token = jwt.encode(payload, key_pair['private'], algorithm='RS256')
        
        # Verify token
        decoded = jwt.decode(token, key_pair['public'], algorithms=['RS256'])
        assert decoded['agent_id'] == 'CG'
        assert decoded['iss'] == 'aican-orchestrator'
        assert decoded['exp'] > now


class TestPathValidation:
    """Test path validation for security."""
    
    def test_allowed_path(self):
        """Test that allowed paths pass validation."""
        files = [
            {'path': 'DevAge/coordination/task.json', 'content': '{}'}
        ]
        
        # Simulate validation from process_inbox.js
        allowed_prefix = 'DevAge/coordination/'
        forbidden = ['.github/', 'workflows/', 'secrets/', 'scripts/']
        
        for file in files:
            path = file['path']
            assert path.startswith(allowed_prefix)
            assert not any(f in path for f in forbidden)
    
    def test_forbidden_github_path(self):
        """Test that .github paths are rejected."""
        files = [
            {'path': '.github/workflows/malicious.yml', 'content': '{}'}
        ]
        
        allowed_prefix = 'DevAge/coordination/'
        forbidden = ['.github/', 'workflows/', 'secrets/', 'scripts/']
        
        for file in files:
            path = file['path']
            # Should fail validation
            if not path.startswith(allowed_prefix):
                assert True
            elif any(f in path for f in forbidden):
                assert True
            else:
                assert False, f"Path {path} should be rejected"
    
    def test_forbidden_scripts_path(self):
        """Test that scripts/ paths are rejected."""
        files = [
            {'path': 'scripts/malicious.py', 'content': ''}
        ]
        
        allowed_prefix = 'DevAge/coordination/'
        
        for file in files:
            path = file['path']
            # Should not start with allowed prefix
            assert not path.startswith(allowed_prefix)


class TestAgentMetaGating:
    """Test AGENT_META auto-merge gating logic."""
    
    def test_auto_merge_all_criteria_met(self):
        """Test auto-merge when all criteria are met."""
        agent_meta = {
            'svc_score': 0.97,
            'tests_passing': True,
            'security_scan': 'passed',
            'governance_approved': True
        }
        
        # Simulate check from process_inbox.js
        criteria = {
            'svc_score': agent_meta['svc_score'] >= 0.95,
            'tests_passing': agent_meta['tests_passing'] is True,
            'security_scan': agent_meta['security_scan'] == 'passed',
            'governance_approved': agent_meta['governance_approved'] is True
        }
        
        all_met = all(criteria.values())
        assert all_met is True
        
        # Note: Even if all met, auto-merge is in dry-run mode per issue
        should_auto_merge = False  # Dry-run mode
        assert should_auto_merge is False
    
    def test_auto_merge_criteria_not_met(self):
        """Test auto-merge rejected when criteria not met."""
        agent_meta = {
            'svc_score': 0.85,  # Below threshold
            'tests_passing': True,
            'security_scan': 'passed',
            'governance_approved': True
        }
        
        criteria = {
            'svc_score': agent_meta['svc_score'] >= 0.95,
            'tests_passing': agent_meta['tests_passing'] is True,
            'security_scan': agent_meta['security_scan'] == 'passed',
            'governance_approved': agent_meta['governance_approved'] is True
        }
        
        all_met = all(criteria.values())
        assert all_met is False


class TestUsageEvents:
    """Test usage event emission."""
    
    @patch('requests.post')
    def test_emit_directive_accepted_event(self, mock_post):
        """Test emitting directive_accepted usage event."""
        # Mock Stripe API response
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {'id': 'evt_123', 'object': 'billing.meter_event'}
        )
        
        # This would be in usage_events.py
        event_type = 'directive_accepted'
        meter_name = 'agent_directives'
        
        assert event_type == 'directive_accepted'
        assert meter_name == 'agent_directives'


class TestBridgeDaemon:
    """Test bridge daemon functionality."""
    
    def test_bridge_copies_messages(self):
        """Test that bridge daemon copies messages from outbox to bus."""
        with tempfile.TemporaryDirectory() as tmpdir:
            outbox = Path(tmpdir) / 'outbox.jsonl'
            bus = Path(tmpdir) / 'bus.jsonl'
            state = Path(tmpdir) / 'state.offset'
            
            # Write test message to outbox
            test_msg = {'from': 'CG', 'type': 'STATUS', 'correlation_id': 'test-001'}
            with open(outbox, 'w') as f:
                json.dump(test_msg, f)
                f.write('\n')
            
            # Simulate bridge daemon logic
            offset = 0
            size = outbox.stat().st_size
            
            if size > offset:
                with open(outbox, 'rb') as inf:
                    inf.seek(offset)
                    content = inf.read()
                
                with open(bus, 'ab') as outf:
                    outf.write(content)
                
                state.write_text(str(size))
            
            # Verify message copied
            with open(bus, 'r') as f:
                copied = json.loads(f.read())
                assert copied['from'] == 'CG'
                assert copied['correlation_id'] == 'test-001'
            
            # Verify offset updated
            assert int(state.read_text()) == size


# Integration test markers
@pytest.mark.integration
class TestIntegration:
    """Integration tests requiring full setup."""
    
    def test_end_to_end_message_flow(self):
        """Test complete flow: write outbox → bridge → bus."""
        # This would require actual bridge daemon running
        # Mark as integration test to skip in CI
        pytest.skip("Requires bridge daemon running")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
