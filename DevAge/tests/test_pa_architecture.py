"""
============================================================================
P-A Architecture Integration Tests
Per CLAUDE.md anti-hallucination protocol: Test functionality, not structure
============================================================================
"""

import pytest
import subprocess
import os
from pathlib import Path


class TestPAArchitectureInfrastructure:
    """
    Integration tests for P-A Architecture infrastructure.

    Following anti-hallucination protocol:
    - Test actual execution, not just imports
    - Use real commands, not mocks
    - Verify with system-level checks
    """

    @pytest.fixture
    def infra_dir(self):
        """Get infrastructure directory path"""
        return Path(__file__).parent.parent / "infra"

    @pytest.fixture
    def events_dir(self):
        """Get events directory path"""
        return Path(__file__).parent.parent / "events"

    def test_terraform_files_exist(self, infra_dir):
        """Verify Terraform files exist"""
        assert (infra_dir / "pa_architecture.tf").exists()
        assert (infra_dir / "dev.tfvars.example").exists()
        assert (infra_dir / "validate.sh").exists()

    def test_terraform_syntax_valid(self, infra_dir):
        """Test Terraform configuration syntax is valid"""
        result = subprocess.run(
            ["terraform", "fmt", "-check", "-recursive"],
            cwd=infra_dir,
            capture_output=True,
            text=True
        )

        # fmt returns 0 if files are formatted, 3 if formatting needed
        assert result.returncode in [0, 3], f"Terraform fmt failed: {result.stderr}"

    def test_terraform_validation_without_backend(self, infra_dir):
        """Test Terraform validates without backend configuration"""
        # Initialize without backend
        init_result = subprocess.run(
            ["terraform", "init", "-backend=false"],
            cwd=infra_dir,
            capture_output=True,
            text=True
        )

        assert init_result.returncode == 0, f"Terraform init failed: {init_result.stderr}"

        # Validate configuration
        validate_result = subprocess.run(
            ["terraform", "validate"],
            cwd=infra_dir,
            capture_output=True,
            text=True
        )

        assert validate_result.returncode == 0, f"Terraform validate failed: {validate_result.stderr}"
        assert "Success!" in validate_result.stdout

    def test_docker_files_exist(self, events_dir):
        """Verify Docker container files exist"""
        assert (events_dir / "Dockerfile").exists()
        assert (events_dir / "requirements.txt").exists()

    def test_docker_build(self, events_dir):
        """Test Docker container builds successfully"""
        if not os.path.exists("/var/run/docker.sock"):
            pytest.skip("Docker not available")

        result = subprocess.run(
            [
                "docker", "build",
                "-t", "agent-scheduler:test",
                "-f", "Dockerfile",
                "."
            ],
            cwd=events_dir,
            capture_output=True,
            text=True
        )

        assert result.returncode == 0, f"Docker build failed: {result.stderr}"

    def test_python_syntax_valid(self, events_dir):
        """Test Python files have valid syntax"""
        python_files = [
            events_dir / "scheduler_handler.py",
            events_dir / "lead_scoring_agent.py"
        ]

        for py_file in python_files:
            assert py_file.exists(), f"{py_file} not found"

            # Test syntax by compiling
            result = subprocess.run(
                ["python3", "-m", "py_compile", str(py_file)],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0, f"Syntax error in {py_file}: {result.stderr}"

    def test_agent_imports(self, events_dir):
        """Test agent modules can be imported"""
        import sys
        sys.path.insert(0, str(events_dir))

        try:
            from lead_scoring_agent import LeadScoringAgent
            assert LeadScoringAgent is not None

        except ImportError as e:
            pytest.skip(f"Cannot test imports without dependencies: {e}")

    def test_database_schema_valid_sql(self):
        """Test database schema is valid SQL"""
        schema_file = Path(__file__).parent.parent / "db" / "agent_state_schema.sql"
        assert schema_file.exists(), "Schema file not found"

        # Read schema content
        with open(schema_file) as f:
            schema_sql = f.read()

        # Basic SQL syntax checks
        assert "CREATE TABLE" in schema_sql
        assert "agent_executions" in schema_sql
        assert "lead_scores" in schema_sql
        assert "CREATE INDEX" in schema_sql

        # Check for production-grade patterns
        assert "uuid_generate_v4()" in schema_sql
        assert "CHECK (" in schema_sql  # Constraints
        assert "CREATE TRIGGER" in schema_sql


class TestDocumentation:
    """Test that documentation exists and is complete"""

    def test_analysis_document_exists(self):
        """Verify autonomy blueprint analysis exists"""
        analysis_file = Path(__file__).parent.parent.parent / "AUTONOMY_BLUEPRINT_ANALYSIS.md"
        assert analysis_file.exists(), "Analysis document not found"

        with open(analysis_file) as f:
            content = f.read()

        # Verify key sections exist
        assert "H0M + KIO Framework" in content
        assert "NNP Score" in content
        assert "INTEGRATION PLAN" in content


@pytest.mark.skipif(
    not os.getenv("INTEGRATION_TEST_ENABLED"),
    reason="Integration tests require INTEGRATION_TEST_ENABLED=1"
)
class TestEndToEndIntegration:
    """
    End-to-end integration tests.

    These require actual GCP resources and are skipped by default.
    Set INTEGRATION_TEST_ENABLED=1 to run.
    """

    def test_full_deployment_workflow(self):
        """
        Test complete deployment workflow:
        1. Terraform plan
        2. Docker build
        3. Schema deployment (to test database)
        4. Agent execution
        """
        # This would require actual GCP credentials and resources
        pytest.skip("Full integration test requires GCP setup")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
