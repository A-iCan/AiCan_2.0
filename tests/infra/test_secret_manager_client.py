"""
Functional tests for GCP Secret Manager Client.

Tests actual behavior, not just imports (Anti-Hallucination Protocol).
"""
import os
import pytest
from unittest.mock import Mock, patch, MagicMock
from infra.gcp.secret_manager_client import (
    SecretManagerClient,
    SecretAccessError,
    SecretMetadata,
    SecretRotationStatus,
    get_secret_with_fallback,
    GCP_AVAILABLE
)


class TestSecretManagerClientInitialization:
    """Test client initialization patterns."""

    def test_initialization_with_project_id(self):
        """Test client initializes with explicit project_id."""
        if not GCP_AVAILABLE:
            pytest.skip("GCP SDK not available")

        with patch('infra.gcp.secret_manager_client.secretmanager.SecretManagerServiceClient'):
            client = SecretManagerClient(project_id="test-project-123")
            assert client.project_id == "test-project-123"
            assert client.enable_audit_logging is True

    def test_initialization_from_env_var(self):
        """Test client initializes from GCP_PROJECT_ID env var."""
        if not GCP_AVAILABLE:
            pytest.skip("GCP SDK not available")

        with patch.dict(os.environ, {"GCP_PROJECT_ID": "env-project-456"}):
            with patch('infra.gcp.secret_manager_client.secretmanager.SecretManagerServiceClient'):
                client = SecretManagerClient()
                assert client.project_id == "env-project-456"

    def test_initialization_fails_without_project_id(self):
        """Test client raises ValueError when project_id missing."""
        if not GCP_AVAILABLE:
            pytest.skip("GCP SDK not available")

        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="project_id required"):
                SecretManagerClient()

    def test_initialization_fails_without_gcp_sdk(self):
        """Test client raises ImportError when GCP SDK not installed."""
        with patch('infra.gcp.secret_manager_client.GCP_AVAILABLE', False):
            with pytest.raises(ImportError, match="google-cloud-secret-manager not installed"):
                SecretManagerClient(project_id="test-project")


class TestSecretAccess:
    """Test secret access functionality."""

    @pytest.fixture
    def mock_client(self):
        """Create mock GCP Secret Manager client."""
        if not GCP_AVAILABLE:
            pytest.skip("GCP SDK not available")

        with patch('infra.gcp.secret_manager_client.secretmanager.SecretManagerServiceClient') as mock:
            client = SecretManagerClient(project_id="test-project")
            client.client = mock.return_value
            yield client

    def test_get_secret_success(self, mock_client):
        """Test successful secret retrieval."""
        # Mock response
        mock_response = Mock()
        mock_response.payload.data = b"test-api-key-12345"
        mock_client.client.access_secret_version.return_value = mock_response

        # Execute
        result = mock_client.get_secret("ANTHROPIC_API_KEY")

        # Verify
        assert result == "test-api-key-12345"
        mock_client.client.access_secret_version.assert_called_once()
        call_args = mock_client.client.access_secret_version.call_args
        assert "projects/test-project/secrets/ANTHROPIC_API_KEY/versions/latest" in call_args[1]["request"]["name"]

    def test_get_secret_with_version(self, mock_client):
        """Test secret retrieval with specific version."""
        mock_response = Mock()
        mock_response.payload.data = b"versioned-secret"
        mock_client.client.access_secret_version.return_value = mock_response

        result = mock_client.get_secret("TEST_SECRET", version_id="3")

        assert result == "versioned-secret"
        call_args = mock_client.client.access_secret_version.call_args
        assert "versions/3" in call_args[1]["request"]["name"]

    def test_get_secret_not_found(self, mock_client):
        """Test handling of non-existent secret."""
        if not GCP_AVAILABLE:
            pytest.skip("GCP SDK not available")

        from google.api_core import exceptions as gcp_exceptions

        mock_client.client.access_secret_version.side_effect = gcp_exceptions.NotFound("Secret not found")

        with pytest.raises(SecretAccessError, match="Secret not found"):
            mock_client.get_secret("NONEXISTENT_SECRET")

    def test_get_secret_permission_denied(self, mock_client):
        """Test handling of IAM permission errors."""
        if not GCP_AVAILABLE:
            pytest.skip("GCP SDK not available")

        from google.api_core import exceptions as gcp_exceptions

        mock_client.client.access_secret_version.side_effect = gcp_exceptions.PermissionDenied("Access denied")

        with pytest.raises(SecretAccessError, match="Permission denied"):
            mock_client.get_secret("PROTECTED_SECRET")

    def test_get_secret_generic_error(self, mock_client):
        """Test handling of unexpected errors."""
        mock_client.client.access_secret_version.side_effect = Exception("Network error")

        with pytest.raises(SecretAccessError, match="Failed to access secret"):
            mock_client.get_secret("ANY_SECRET")


class TestSecretMetadata:
    """Test secret metadata functionality."""

    @pytest.fixture
    def mock_client(self):
        """Create mock client for metadata tests."""
        if not GCP_AVAILABLE:
            pytest.skip("GCP SDK not available")

        with patch('infra.gcp.secret_manager_client.secretmanager.SecretManagerServiceClient') as mock:
            client = SecretManagerClient(project_id="test-project")
            client.client = mock.return_value
            yield client

    def test_get_secret_metadata(self, mock_client):
        """Test metadata retrieval."""
        mock_version_info = Mock()
        mock_version_info.create_time.isoformat.return_value = "2025-11-16T12:00:00Z"
        mock_client.client.get_secret_version.return_value = mock_version_info

        metadata = mock_client.get_secret_metadata("TEST_SECRET")

        assert isinstance(metadata, SecretMetadata)
        assert metadata.name == "TEST_SECRET"
        assert metadata.version == "latest"
        assert metadata.project_id == "test-project"
        assert metadata.rotation_status == SecretRotationStatus.CURRENT


class TestFallbackPattern:
    """Test secret fallback patterns for local development."""

    def test_fallback_to_env_var_when_gcp_unavailable(self):
        """Test fallback to environment variable when GCP unavailable."""
        with patch('infra.gcp.secret_manager_client.GCP_AVAILABLE', False):
            with patch.dict(os.environ, {"LOCAL_API_KEY": "local-dev-key"}):
                result = get_secret_with_fallback(
                    secret_name="ANTHROPIC_API_KEY",
                    fallback_env_var="LOCAL_API_KEY"
                )
                assert result == "local-dev-key"

    def test_fallback_fails_when_both_unavailable(self):
        """Test error when both Secret Manager and env var fail."""
        with patch('infra.gcp.secret_manager_client.GCP_AVAILABLE', False):
            with patch.dict(os.environ, {}, clear=True):
                with pytest.raises(SecretAccessError, match="Failed to get secret"):
                    get_secret_with_fallback(
                        secret_name="MISSING_SECRET",
                        fallback_env_var="MISSING_ENV_VAR"
                    )


class TestImportCheck:
    """Verify module can be imported (basic smoke test)."""

    def test_module_imports(self):
        """Test that module imports successfully."""
        from infra.gcp import secret_manager_client
        assert secret_manager_client is not None

    def test_classes_available(self):
        """Test that all classes are available."""
        from infra.gcp.secret_manager_client import (
            SecretManagerClient,
            SecretAccessError,
            SecretMetadata,
            SecretRotationStatus
        )
        assert SecretManagerClient is not None
        assert SecretAccessError is not None
        assert SecretMetadata is not None
        assert SecretRotationStatus is not None


# Functional integration test (requires actual GCP credentials)
@pytest.mark.integration
@pytest.mark.skipif(not GCP_AVAILABLE, reason="GCP SDK not available")
class TestRealGCPIntegration:
    """
    Integration tests with real GCP Secret Manager.

    Requires:
    - GCP_PROJECT_ID environment variable
    - Authenticated gcloud CLI or ADC
    - Test secret named "TEST_INTEGRATION_SECRET" in Secret Manager
    """

    def test_real_secret_access(self):
        """Test real secret access (manual verification required)."""
        project_id = os.getenv("GCP_PROJECT_ID")
        if not project_id:
            pytest.skip("GCP_PROJECT_ID not set, skipping integration test")

        try:
            client = SecretManagerClient(project_id=project_id)
            # This will fail if TEST_INTEGRATION_SECRET doesn't exist
            # which is expected - this is a placeholder for manual testing
            secret = client.get_secret("TEST_INTEGRATION_SECRET")
            assert secret is not None
            assert len(secret) > 0
        except SecretAccessError:
            pytest.skip("Integration secret not configured, skipping")
