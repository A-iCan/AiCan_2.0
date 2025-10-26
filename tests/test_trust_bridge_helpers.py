#!/usr/bin/env python3
"""Tests for HMAC and JWT helpers used in Trust Bridge authentication."""

import os
import time
import pytest
import sys
from pathlib import Path

# Add scripts directory to path
scripts_dir = Path(__file__).parent.parent / 'scripts'
sys.path.insert(0, str(scripts_dir))

import hmac_helper
import jwt_helper


class TestHMACHelper:
    """Test HMAC signature generation and verification."""
    
    @pytest.fixture(autouse=True)
    def setup_env(self):
        """Set up test environment variables."""
        # Save original env
        original_secret = os.environ.get('BRIDGE_HMAC_SECRET')
        
        # Set test secret
        os.environ['BRIDGE_HMAC_SECRET'] = 'test-hmac-secret-for-unit-tests'
        
        yield
        
        # Restore original env
        if original_secret:
            os.environ['BRIDGE_HMAC_SECRET'] = original_secret
        else:
            os.environ.pop('BRIDGE_HMAC_SECRET', None)
    
    def test_sign_string_payload(self):
        """Test signing a string payload."""
        payload = 'test message'
        signature = hmac_helper.sign(payload)
        
        assert isinstance(signature, str)
        assert len(signature) == 64  # SHA256 hex is 64 chars
        assert signature.isalnum()  # Only hex characters
    
    def test_sign_bytes_payload(self):
        """Test signing a bytes payload."""
        payload = b'test message bytes'
        signature = hmac_helper.sign(payload)
        
        assert isinstance(signature, str)
        assert len(signature) == 64
    
    def test_verify_valid_signature(self):
        """Test verifying a valid signature."""
        payload = 'test message'
        signature = hmac_helper.sign(payload)
        
        assert hmac_helper.verify(payload, signature) is True
    
    def test_verify_invalid_signature(self):
        """Test that invalid signatures are rejected."""
        payload = 'test message'
        invalid_signature = 'a' * 64  # Wrong signature
        
        assert hmac_helper.verify(payload, invalid_signature) is False
    
    def test_verify_tampered_payload(self):
        """Test that tampered payloads are detected."""
        original = 'original message'
        signature = hmac_helper.sign(original)
        
        tampered = 'tampered message'
        assert hmac_helper.verify(tampered, signature) is False
    
    def test_verify_different_types(self):
        """Test that string and bytes payloads work correctly."""
        payload_str = 'test message'
        payload_bytes = b'test message'
        
        # Sign with string
        sig = hmac_helper.sign(payload_str)
        
        # Should verify with both string and bytes
        assert hmac_helper.verify(payload_str, sig) is True
        assert hmac_helper.verify(payload_bytes, sig) is True
    
    def test_missing_secret_raises_error(self):
        """Test that missing secret raises ValueError."""
        # Remove secret
        os.environ.pop('BRIDGE_HMAC_SECRET', None)
        
        with pytest.raises(ValueError, match='BRIDGE_HMAC_SECRET'):
            hmac_helper.sign('test')
    
    def test_constant_time_comparison(self):
        """Verify that the same signature is consistently validated."""
        payload = 'consistent test'
        signature = hmac_helper.sign(payload)
        
        # Multiple verifications should give same result
        for _ in range(10):
            assert hmac_helper.verify(payload, signature) is True


class TestJWTHelper:
    """Test JWT token creation and verification."""
    
    @pytest.fixture(autouse=True)
    def setup_env(self):
        """Set up test environment variables."""
        # Save original env
        original_key = os.environ.get('ORCHESTRATOR_PRIVATE_KEY')
        
        # Use HS256 for testing (simpler than RS256)
        os.environ['ORCHESTRATOR_PRIVATE_KEY'] = 'test-jwt-secret-key-for-unit-tests'
        
        yield
        
        # Restore original env
        if original_key:
            os.environ['ORCHESTRATOR_PRIVATE_KEY'] = original_key
        else:
            os.environ.pop('ORCHESTRATOR_PRIVATE_KEY', None)
    
    def test_create_jwt_basic(self):
        """Test basic JWT creation."""
        payload = {'agent_id': 'test_agent', 'role': 'tester'}
        token = jwt_helper.create_jwt(payload, algorithm='HS256')
        
        assert isinstance(token, str)
        assert token.count('.') == 2  # JWT has 3 parts separated by dots
    
    def test_create_jwt_with_expiration(self):
        """Test JWT creation with custom expiration."""
        payload = {'test': 'data'}
        token = jwt_helper.create_jwt(payload, exp_seconds=60, algorithm='HS256')
        
        # Verify token is valid
        decoded = jwt_helper.verify_jwt(token, algorithm='HS256')
        assert decoded is not None
        assert decoded['test'] == 'data'
        
        # Check expiration claim exists
        assert 'exp' in decoded
        assert decoded['exp'] > int(time.time())
    
    def test_verify_valid_jwt(self):
        """Test verifying a valid JWT."""
        payload = {'agent_id': 'copilot', 'permissions': ['read', 'write']}
        token = jwt_helper.create_jwt(payload, algorithm='HS256')
        
        verified = jwt_helper.verify_jwt(token, algorithm='HS256')
        
        assert verified is not None
        assert verified['agent_id'] == 'copilot'
        assert verified['permissions'] == ['read', 'write']
    
    def test_verify_invalid_jwt(self):
        """Test that invalid JWTs are rejected."""
        invalid_token = 'invalid.jwt.token'
        
        result = jwt_helper.verify_jwt(invalid_token, algorithm='HS256')
        assert result is None
    
    def test_verify_expired_jwt(self):
        """Test that expired JWTs are rejected."""
        payload = {'test': 'expired'}
        token = jwt_helper.create_jwt(payload, exp_seconds=1, algorithm='HS256')
        
        # Wait for token to expire
        time.sleep(2)
        
        result = jwt_helper.verify_jwt(token, algorithm='HS256')
        assert result is None
    
    def test_jwt_includes_standard_claims(self):
        """Test that JWT includes standard claims (iat, exp, nbf)."""
        payload = {'custom': 'claim'}
        token = jwt_helper.create_jwt(payload, algorithm='HS256')
        
        decoded = jwt_helper.verify_jwt(token, algorithm='HS256')
        
        assert 'iat' in decoded  # Issued at
        assert 'exp' in decoded  # Expiration
        assert 'nbf' in decoded  # Not before
        assert decoded['custom'] == 'claim'
    
    def test_decode_unverified(self):
        """Test decoding JWT without verification."""
        payload = {'agent': 'test', 'data': 'sensitive'}
        token = jwt_helper.create_jwt(payload, algorithm='HS256')
        
        # Decode without verification
        decoded = jwt_helper.decode_jwt_unverified(token)
        
        assert decoded is not None
        assert decoded['agent'] == 'test'
        assert decoded['data'] == 'sensitive'
    
    def test_missing_key_raises_error(self):
        """Test that missing private key raises ValueError."""
        # Remove key
        os.environ.pop('ORCHESTRATOR_PRIVATE_KEY', None)
        
        with pytest.raises(ValueError, match='ORCHESTRATOR_PRIVATE_KEY'):
            jwt_helper.create_jwt({'test': 'data'})
    
    def test_verify_without_expiration_check(self):
        """Test verifying JWT without checking expiration."""
        payload = {'test': 'no_exp_check'}
        token = jwt_helper.create_jwt(payload, exp_seconds=0, algorithm='HS256')
        
        # Wait for expiration
        time.sleep(1)
        
        # Should still verify if we disable expiration check
        result = jwt_helper.verify_jwt(token, algorithm='HS256', verify_exp=False)
        assert result is not None
        assert result['test'] == 'no_exp_check'


class TestIntegration:
    """Integration tests for HMAC and JWT helpers."""
    
    @pytest.fixture(autouse=True)
    def setup_env(self):
        """Set up test environment variables."""
        os.environ['BRIDGE_HMAC_SECRET'] = 'integration-test-hmac-secret'
        os.environ['ORCHESTRATOR_PRIVATE_KEY'] = 'integration-test-jwt-key'
        yield
        os.environ.pop('BRIDGE_HMAC_SECRET', None)
        os.environ.pop('ORCHESTRATOR_PRIVATE_KEY', None)
    
    def test_hmac_jwt_independent(self):
        """Test that HMAC and JWT can work independently."""
        # HMAC operation
        hmac_payload = 'browser request'
        hmac_sig = hmac_helper.sign(hmac_payload)
        assert hmac_helper.verify(hmac_payload, hmac_sig) is True
        
        # JWT operation
        jwt_payload = {'server': 'request'}
        jwt_token = jwt_helper.create_jwt(jwt_payload, algorithm='HS256')
        jwt_decoded = jwt_helper.verify_jwt(jwt_token, algorithm='HS256')
        assert jwt_decoded is not None
        assert jwt_decoded['server'] == 'request'
    
    def test_realistic_browser_flow(self):
        """Test realistic browser authentication flow with HMAC."""
        import json
        
        # Simulate browser request
        request_data = {
            'action': 'submit_task',
            'timestamp': int(time.time()),
            'source': 'chrome_extension'
        }
        
        # Convert to JSON string (as would be sent over network)
        payload = json.dumps(request_data, sort_keys=True)
        
        # Sign the payload
        signature = hmac_helper.sign(payload)
        
        # Server receives payload and signature, verifies
        is_valid = hmac_helper.verify(payload, signature)
        assert is_valid is True
    
    def test_realistic_server_flow(self):
        """Test realistic server-to-server authentication flow with JWT."""
        # Server creates JWT for agent
        agent_claims = {
            'agent_id': 'github_copilot',
            'role': 'orchestrator',
            'permissions': ['read_tasks', 'write_results']
        }
        
        # Create token with 5-minute expiration
        token = jwt_helper.create_jwt(agent_claims, exp_seconds=300, algorithm='HS256')
        
        # Another server receives and verifies token
        verified_claims = jwt_helper.verify_jwt(token, algorithm='HS256')
        
        assert verified_claims is not None
        assert verified_claims['agent_id'] == 'github_copilot'
        assert 'read_tasks' in verified_claims['permissions']


if __name__ == '__main__':
    # Run tests with pytest
    pytest.main([__file__, '-v'])
