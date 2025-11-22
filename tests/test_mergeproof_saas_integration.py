"""
Integration tests for MergeProof SaaS API.

Tests the full end-to-end workflow:
1. Tenant registration (API key generation)
2. CI evaluation (with various test scenarios)
3. Database persistence
4. Error handling
5. Health checks

Run with: pytest tests/test_mergeproof_saas_integration.py -v
"""

import json
import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from aican.mergeproof.saas.app import create_app
from aican.mergeproof.saas.db import Base, Tenant, CiEvaluation, get_db
from aican.mergeproof.saas.models import CiRunInput, TenantRegisterInput


# ============================================================================
# FIXTURES - Setup and teardown
# ============================================================================


@pytest.fixture(scope="function")
def test_engine_and_db():
    """Create a file-based SQLite database for testing.

    Note: File-based DB is used instead of in-memory to avoid threading issues
    with TestClient which runs requests in separate threads.
    """
    # Create temporary database file
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)  # Close the file descriptor, SQLAlchemy will manage the file

    database_url = f"sqlite:///{db_path}"

    # Create engine with threading support
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )

    # Create all tables
    Base.metadata.create_all(bind=engine)

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # Return both engine and session factory
    yield (engine, SessionLocal)

    # Cleanup
    Base.metadata.drop_all(bind=engine)
    engine.dispose()

    # Remove temporary database file
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture(scope="function")
def test_db(test_engine_and_db):
    """Get the session factory from test_engine_and_db."""
    engine, SessionLocal = test_engine_and_db
    return SessionLocal


@pytest.fixture(scope="function")
def app(test_engine_and_db):
    """Create FastAPI test application with separate test database.

    CRITICAL: This fixture creates tables BEFORE the app's lifespan runs,
    ensuring the test database is fully initialized.
    """
    from aican.mergeproof.saas.db import init_db

    engine, SessionLocal = test_engine_and_db

    # Step 1: Create all tables in the test database FIRST
    init_db(db_engine=engine)

    # Verify tables were created (safety check for Guard 2)
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    assert "tenants" in tables, f"Tables not created! Found: {tables}"
    assert "ci_evaluations" in tables, f"Tables not created! Found: {tables}"

    # Step 2: Create the app (lifespan will run, using global engine - that's ok)
    app = create_app()

    # Step 3: Override the get_db dependency to use test database for all endpoints
    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # ========================================================================
    # GUARD 4: Fixture Dependency Override Verifier (CRITICAL)
    # ========================================================================
    # Verify that the dependency override was actually applied
    assert get_db in app.dependency_overrides, (
        "CRITICAL: get_db dependency NOT overridden! "
        "Endpoints will use production database instead of test database."
    )
    assert app.dependency_overrides[get_db] is not None, (
        "CRITICAL: get_db override is None! "
        "Endpoints will use production database instead of test database."
    )

    return app


@pytest.fixture(scope="function")
def client(app):
    """Create TestClient for FastAPI app."""
    return TestClient(app)


@pytest.fixture(scope="function")
def sample_tenant(test_engine_and_db):
    """Create a sample tenant for testing."""
    from aican.mergeproof.saas.db import Tenant as DBTenant

    engine, SessionLocal = test_engine_and_db
    db = SessionLocal()
    try:
        tenant = DBTenant(
            name="test-org/test-repo",
            api_key="mp_test_key_12345678901234567890",
            is_active=True,
            description="Test tenant",
            contact_email="test@example.com",
        )
        db.add(tenant)
        db.commit()
        db.refresh(tenant)
        return tenant
    finally:
        db.close()


@pytest.fixture(scope="function")
def auth_headers(sample_tenant):
    """Create Authorization headers with valid API key."""
    return {
        "Authorization": f"Bearer {sample_tenant.api_key}",
        "Content-Type": "application/json",
    }


# ============================================================================
# TEST GROUP 1: HEALTH CHECK
# ============================================================================


class TestHealthCheck:
    """Test health check endpoint."""

    def test_health_check_success(self, client):
        """Test successful health check."""
        response = client.get("/v1/mergeproof/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["healthy", "degraded"]
        assert data["version"] == "0.1.0"
        assert "timestamp" in data
        assert "database" in data

    def test_health_check_database_status(self, client):
        """Test that health check verifies database connection."""
        response = client.get("/v1/mergeproof/health")
        data = response.json()
        # Database should be ok since we initialized it in the fixture
        assert data["database"] == "ok"


# ============================================================================
# TEST GROUP 2: TENANT REGISTRATION
# ============================================================================


class TestTenantRegistration:
    """Test tenant registration endpoint."""

    def test_register_tenant_success(self, client):
        """Test successful tenant registration."""
        request_data = {
            "name": "acme-corp/payment-service",
            "description": "Payment processing service",
            "contact_email": "devops@acme.com",
        }

        response = client.post("/v1/mergeproof/register-repo", json=request_data)
        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert "id" in data
        assert data["name"] == "acme-corp/payment-service"
        assert data["description"] == "Payment processing service"
        assert data["contact_email"] == "devops@acme.com"
        assert "api_key" in data
        assert data["api_key"].startswith("mp_")
        assert data["is_active"] is True
        assert "created_at" in data

    def test_register_tenant_duplicate_fails(self, client, sample_tenant):
        """Test that registering duplicate tenant name fails."""
        request_data = {
            "name": sample_tenant.name,
            "description": "Duplicate",
            "contact_email": "duplicate@example.com",
        }

        response = client.post("/v1/mergeproof/register-repo", json=request_data)
        assert response.status_code == 409

    def test_register_tenant_minimal(self, client):
        """Test tenant registration with minimal required fields."""
        request_data = {"name": "test-org/minimal"}

        response = client.post("/v1/mergeproof/register-repo", json=request_data)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "test-org/minimal"
        assert "api_key" in data

    def test_api_key_format(self, client):
        """Test that generated API keys have correct format."""
        for i in range(3):
            request_data = {"name": f"test-org/repo-{i}"}
            response = client.post("/v1/mergeproof/register-repo", json=request_data)
            data = response.json()
            api_key = data["api_key"]

            # Format: mp_<32-char-hex>
            assert api_key.startswith("mp_")
            hex_part = api_key[3:]
            assert len(hex_part) == 32
            # Verify it's valid hex
            int(hex_part, 16)


# ============================================================================
# TEST GROUP 3: AUTHENTICATION
# ============================================================================


class TestAuthentication:
    """Test API key authentication."""

    def test_missing_auth_header(self, client):
        """Test request without Authorization header."""
        request_data = {
            "repo_name": "test/repo",
            "commit_sha": "abc123def456",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 45.5,
        }

        response = client.post("/v1/mergeproof/evaluate-ci", json=request_data)
        assert response.status_code == 403
        data = response.json()
        assert "Authorization" in data.get("detail", "")

    def test_invalid_auth_format(self, client):
        """Test request with malformed Authorization header."""
        headers = {
            "Authorization": "InvalidFormat",
            "Content-Type": "application/json",
        }
        request_data = {
            "repo_name": "test/repo",
            "commit_sha": "abc123def456",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 45.5,
        }

        response = client.post("/v1/mergeproof/evaluate-ci", json=request_data, headers=headers)
        assert response.status_code == 403

    def test_invalid_auth_scheme(self, client):
        """Test request with wrong auth scheme."""
        headers = {
            "Authorization": "BasicAuth xyz123",
            "Content-Type": "application/json",
        }
        request_data = {
            "repo_name": "test/repo",
            "commit_sha": "abc123def456",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 45.5,
        }

        response = client.post("/v1/mergeproof/evaluate-ci", json=request_data, headers=headers)
        assert response.status_code == 403

    def test_invalid_api_key(self, client):
        """Test request with non-existent API key."""
        headers = {
            "Authorization": "Bearer mp_invalid_key_0000000000000000000000",
            "Content-Type": "application/json",
        }
        request_data = {
            "repo_name": "test/repo",
            "commit_sha": "abc123def456",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 45.5,
        }

        response = client.post("/v1/mergeproof/evaluate-ci", json=request_data, headers=headers)
        assert response.status_code == 403
        data = response.json()
        assert "Invalid API key" in data.get("detail", "")


# ============================================================================
# TEST GROUP 4: CI EVALUATION - HAPPY PATH
# ============================================================================


class TestCiEvaluationHappyPath:
    """Test successful CI evaluations with various scenarios."""

    def test_evaluate_ci_all_tests_pass(self, client, auth_headers):
        """Test evaluation when all tests pass."""
        request_data = {
            "repo_name": "acme-corp/api-service",
            "commit_sha": "abc123def456abc123def456abc123def456abc1",
            "branch": "feature/new-auth",
            "pull_request_number": 1234,
            "test_count": 100,
            "test_passed": 100,
            "test_failed": 0,
            "test_skipped": 0,
            "duration_seconds": 60.5,
            "flake_score": 0.05,
            "coverage_percent": 95.2,
            "lines_changed": 150,
            "files_changed": 5,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert "decision" in data
        assert "signals" in data
        assert "recommendations" in data
        assert "evaluation_id" in data
        assert "evaluation_time_ms" in data
        assert data["repo_name"] == "acme-corp/api-service"
        assert data["commit_sha"] == "abc123def456abc123def456abc123def456abc1"

        # Verify decision (should allow since 100% pass rate)
        assert data["decision"]["decision"] == "allow"
        assert data["decision"]["confidence"] == 95

        # Verify signals are present
        assert len(data["signals"]) >= 2
        pass_rate_signal = next(
            (s for s in data["signals"] if s["name"] == "test_pass_rate"), None
        )
        assert pass_rate_signal is not None
        assert pass_rate_signal["value"] == 100.0
        assert pass_rate_signal["status"] == "pass"

    def test_evaluate_ci_most_tests_pass(self, client, auth_headers):
        """Test evaluation when 95% of tests pass."""
        request_data = {
            "repo_name": "test-org/service",
            "commit_sha": "def456abc123def456abc123def456abc123def4",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 120.0,
            "flake_score": 0.1,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()

        # 95% pass rate should allow
        assert data["decision"]["decision"] == "allow"
        assert data["decision"]["confidence"] == 95

    def test_evaluate_ci_borderline_tests_pass(self, client, auth_headers):
        """Test evaluation with borderline test pass rate (80%)."""
        request_data = {
            "repo_name": "test-org/borderline",
            "commit_sha": "123abc456def123abc456def123abc456def123a",
            "test_count": 100,
            "test_passed": 80,
            "test_failed": 20,
            "test_skipped": 0,
            "duration_seconds": 90.0,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()

        # 80% pass rate should review (70-90% range)
        assert data["decision"]["decision"] == "review"
        assert data["decision"]["confidence"] == 70
        # Should have recommendations
        assert len(data["recommendations"]) > 0


# ============================================================================
# TEST GROUP 5: CI EVALUATION - FAILING TESTS
# ============================================================================


class TestCiEvaluationFailingTests:
    """Test CI evaluations when tests fail."""

    def test_evaluate_ci_many_tests_fail(self, client, auth_headers):
        """Test evaluation when many tests fail (50% pass rate)."""
        request_data = {
            "repo_name": "test-org/failing",
            "commit_sha": "456def123abc456def123abc456def123abc456d",
            "test_count": 100,
            "test_passed": 50,
            "test_failed": 50,
            "test_skipped": 0,
            "duration_seconds": 120.0,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()

        # Should block with high confidence
        assert data["decision"]["decision"] == "block"
        assert data["decision"]["confidence"] == 95

        # Should have critical recommendations
        critical_recs = [r for r in data["recommendations"] if r["type"] == "critical"]
        assert len(critical_recs) > 0

    def test_evaluate_ci_no_tests_pass(self, client, auth_headers):
        """Test evaluation when no tests pass."""
        request_data = {
            "repo_name": "test-org/complete-failure",
            "commit_sha": "789ghi012jkl789ghi012jkl789ghi012jkl789g",
            "test_count": 50,
            "test_passed": 0,
            "test_failed": 50,
            "test_skipped": 0,
            "duration_seconds": 60.0,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()

        # Should block with high confidence
        assert data["decision"]["decision"] == "block"
        assert data["decision"]["confidence"] == 95


# ============================================================================
# TEST GROUP 6: CI EVALUATION - EDGE CASES
# ============================================================================


class TestCiEvaluationEdgeCases:
    """Test CI evaluation edge cases."""

    def test_evaluate_ci_no_tests_run(self, client, auth_headers):
        """Test evaluation when no tests were run."""
        request_data = {
            "repo_name": "test-org/no-tests",
            "commit_sha": "abc123def456abc123def456abc123def456abc1",
            "test_count": 0,
            "test_passed": 0,
            "test_failed": 0,
            "test_skipped": 0,
            "duration_seconds": 0.0,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()

        # 0 tests should handle gracefully (pass rate = 0%)
        assert "decision" in data
        assert data["decision"]["decision"] in ["allow", "block", "review"]

    def test_evaluate_ci_with_flakiness(self, client, auth_headers):
        """Test evaluation with high test flakiness."""
        request_data = {
            "repo_name": "test-org/flaky",
            "commit_sha": "xyz987uvu654xyz987uvu654xyz987uvu654xyz9",
            "test_count": 100,
            "test_passed": 92,
            "test_failed": 8,
            "test_skipped": 0,
            "duration_seconds": 150.0,
            "flake_score": 0.8,  # Very high flakiness
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()

        # Despite good pass rate, high flakiness should trigger review
        assert data["decision"]["decision"] in ["review", "block"]

    def test_evaluate_ci_large_change_scope(self, client, auth_headers):
        """Test evaluation with large change scope."""
        request_data = {
            "repo_name": "test-org/large-refactor",
            "commit_sha": "ref123tor456ref123tor456ref123tor456ref1",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 180.0,
            "lines_changed": 5000,
            "files_changed": 50,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()

        # Should have warning about change scope
        assert len(data["signals"]) >= 3

    def test_evaluate_ci_low_coverage(self, client, auth_headers):
        """Test evaluation with low code coverage."""
        request_data = {
            "repo_name": "test-org/low-coverage",
            "commit_sha": "cov123age456cov123age456cov123age456cov1",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 120.0,
            "coverage_percent": 45.0,  # Below 60% threshold
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()

        # Should have recommendations about coverage
        coverage_recs = [
            r for r in data["recommendations"] if "coverage" in r["title"].lower()
        ]
        assert len(coverage_recs) > 0


# ============================================================================
# TEST GROUP 7: DATABASE PERSISTENCE
# ============================================================================


class TestDatabasePersistence:
    """Test that evaluations are persisted to database."""

    def test_evaluation_stored_in_database(self, client, auth_headers, sample_tenant, test_db):
        """Test that evaluation is stored in database."""
        request_data = {
            "repo_name": "test-org/persist",
            "commit_sha": "persist123commit456persist123commit456pers",
            "branch": "main",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 90.0,
        }

        # Make request
        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code == 200
        eval_id = response.json()["evaluation_id"]

        # Check database
        db = test_db()
        try:
            eval_record = db.query(CiEvaluation).filter(
                CiEvaluation.tenant_id == sample_tenant.id
            ).first()

            assert eval_record is not None
            assert eval_record.repo_name == "test-org/persist"
            assert eval_record.commit_sha == "persist123commit456persist123commit456pers"
            assert eval_record.branch == "main"
            assert eval_record.decision == "allow"
            assert eval_record.confidence == 95
            # Signals and recommendations should be JSON
            assert "test_pass_rate" in eval_record.signals_json
            assert eval_record.error_message is None
        finally:
            db.close()

    def test_multiple_evaluations_stored(self, client, auth_headers, sample_tenant, test_db):
        """Test that multiple evaluations are stored."""
        for i in range(3):
            request_data = {
                "repo_name": f"test-org/multi-{i}",
                "commit_sha": f"multi000{i}commit000{i}multi000{i}commit000{i}000{i}",
                "test_count": 100,
                "test_passed": 90 + i * 3,
                "test_failed": 10 - i * 3,
                "test_skipped": 0,
                "duration_seconds": 120.0,
            }

            response = client.post(
                "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
            )
            assert response.status_code == 200

        # Check database
        db = test_db()
        try:
            evals = db.query(CiEvaluation).filter(
                CiEvaluation.tenant_id == sample_tenant.id
            ).all()

            assert len(evals) == 3
            for eval_record in evals:
                assert eval_record.tenant_id == sample_tenant.id
        finally:
            db.close()


# ============================================================================
# TEST GROUP 8: ERROR HANDLING
# ============================================================================


class TestErrorHandling:
    """Test error handling."""

    def test_evaluate_ci_missing_required_field(self, client, auth_headers):
        """Test request with missing required field."""
        request_data = {
            "repo_name": "test/repo",
            # Missing: commit_sha, test_count, etc.
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        # Should return validation error
        assert response.status_code in [400, 422]

    def test_evaluate_ci_invalid_data_type(self, client, auth_headers):
        """Test request with invalid data types."""
        request_data = {
            "repo_name": "test/repo",
            "commit_sha": "abc123",
            "test_count": "not_a_number",  # Should be int
            "test_passed": 50,
            "test_failed": 0,
            "test_skipped": 0,
            "duration_seconds": 60.0,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code in [400, 422]

    def test_evaluate_ci_negative_test_count(self, client, auth_headers):
        """Test request with negative test count."""
        request_data = {
            "repo_name": "test/repo",
            "commit_sha": "abc123def456",
            "test_count": -1,  # Invalid
            "test_passed": 0,
            "test_failed": 0,
            "test_skipped": 0,
            "duration_seconds": 60.0,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        assert response.status_code in [400, 422]


# ============================================================================
# TEST GROUP 9: RESPONSE FORMAT
# ============================================================================


class TestResponseFormat:
    """Test response format and structure."""

    def test_evaluation_response_structure(self, client, auth_headers):
        """Test that evaluation response has correct structure."""
        request_data = {
            "repo_name": "test/repo",
            "commit_sha": "abc123def456abc123def456abc123def456abc1",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 90.0,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        data = response.json()

        # Verify structure
        assert isinstance(data["decision"], dict)
        assert "decision" in data["decision"]
        assert "confidence" in data["decision"]
        assert "reason" in data["decision"]

        assert isinstance(data["signals"], list)
        for signal in data["signals"]:
            assert "name" in signal
            assert "value" in signal
            assert "status" in signal

        assert isinstance(data["recommendations"], list)
        for rec in data["recommendations"]:
            assert "type" in rec
            assert "title" in rec
            assert "message" in rec

        assert "evaluation_id" in data
        assert "evaluation_time_ms" in data
        assert isinstance(data["evaluation_time_ms"], int)
        assert data["evaluation_time_ms"] >= 0

    def test_signals_have_correct_values(self, client, auth_headers):
        """Test that signals contain correct values."""
        request_data = {
            "repo_name": "test/repo",
            "commit_sha": "abc123def456abc123def456abc123def456abc1",
            "test_count": 100,
            "test_passed": 85,
            "test_failed": 15,
            "test_skipped": 0,
            "duration_seconds": 90.0,
            "coverage_percent": 75.5,
        }

        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=auth_headers
        )
        data = response.json()

        # Check test_pass_rate signal
        pass_rate_signal = next(
            (s for s in data["signals"] if s["name"] == "test_pass_rate"), None
        )
        assert pass_rate_signal is not None
        assert pass_rate_signal["value"] == 85.0


# ============================================================================
# TEST GROUP 10: TENANT ISOLATION
# ============================================================================


class TestTenantIsolation:
    """Test that tenants are properly isolated."""

    def test_evaluations_isolated_by_tenant(
        self, client, test_db
    ):
        """Test that evaluations from different tenants are isolated."""
        # Create two tenants
        db = test_db()
        try:
            tenant1 = Tenant(
                name="tenant1/repo",
                api_key="mp_tenant1_key_000000000000000000000",
                is_active=True,
            )
            tenant2 = Tenant(
                name="tenant2/repo",
                api_key="mp_tenant2_key_000000000000000000000",
                is_active=True,
            )
            db.add(tenant1)
            db.add(tenant2)
            db.commit()
            db.refresh(tenant1)
            db.refresh(tenant2)
        finally:
            db.close()

        # Evaluate for tenant1
        headers1 = {
            "Authorization": f"Bearer {tenant1.api_key}",
            "Content-Type": "application/json",
        }
        request_data = {
            "repo_name": "t1/repo",
            "commit_sha": "111111111111111111111111111111111111111a",
            "test_count": 100,
            "test_passed": 95,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 90.0,
        }
        response = client.post(
            "/v1/mergeproof/evaluate-ci", json=request_data, headers=headers1
        )
        assert response.status_code == 200

        # Verify only tenant1 has evaluation
        db = test_db()
        try:
            tenant1_evals = db.query(CiEvaluation).filter(
                CiEvaluation.tenant_id == tenant1.id
            ).all()
            tenant2_evals = db.query(CiEvaluation).filter(
                CiEvaluation.tenant_id == tenant2.id
            ).all()

            assert len(tenant1_evals) == 1
            assert len(tenant2_evals) == 0
        finally:
            db.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
