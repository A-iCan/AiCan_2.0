"""
End-to-End Validation Test for MergeProof SaaS MVP

Validates the complete workflow:
1. Tenant registration → API key generation
2. CI evaluation with authentication
3. Database persistence & tenant isolation
4. Response correctness

Run with: pytest tests/test_mergeproof_e2e_validation.py -p no:flask -v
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


@pytest.fixture(scope="function")
def test_db():
    """Create a fresh test database for each test."""
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)

    database_url = f"sqlite:///{db_path}"
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )

    # Create all tables
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    yield SessionLocal

    # Cleanup
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture(scope="function")
def client(test_db):
    """Create FastAPI test client with override dependencies."""
    app = create_app()

    def override_get_db():
        db = test_db()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # Store the test_db factory on the app for use in tests
    app.test_db = test_db

    return TestClient(app)


class TestE2EWorkflow:
    """End-to-end workflow validation."""

    def test_complete_workflow_register_and_evaluate(self, client):
        """
        Complete workflow:
        1. Register new tenant
        2. Get API key
        3. Evaluate CI run
        4. Verify database persistence
        """

        # ====================================================================
        # STEP 1: Register New Tenant
        # ====================================================================

        register_request = {
            "name": "acme-corp/payment-service",
            "description": "Payment processing microservice",
            "contact_email": "devops@acme.com",
        }

        register_response = client.post(
            "/v1/mergeproof/register-repo",
            json=register_request
        )

        assert register_response.status_code == 200, \
            f"Tenant registration failed: {register_response.text}"

        tenant_data = register_response.json()
        tenant_id = tenant_data["id"]
        api_key = tenant_data["api_key"]

        # Verify API key format
        assert api_key.startswith("mp_"), "API key should start with 'mp_'"
        assert len(api_key) == 35, "API key should be 35 chars (mp_ + 32 hex)"

        # Verify tenant data
        assert tenant_data["name"] == "acme-corp/payment-service"
        assert tenant_data["is_active"] is True
        assert "created_at" in tenant_data

        print(f"✅ Tenant registered: {tenant_data['name']}")
        print(f"   API Key: {api_key}")

        # ====================================================================
        # STEP 2: Authenticate and Evaluate CI Run
        # ====================================================================

        ci_run = {
            "repo_name": "acme-corp/payment-service",
            "commit_sha": "abc123def456abc123def456abc123def456abc1",
            "branch": "feature/new-payment-gateway",
            "pull_request_number": 4521,
            "test_count": 150,
            "test_passed": 145,
            "test_failed": 5,
            "test_skipped": 0,
            "duration_seconds": 62.5,
            "flake_score": 0.03,
            "coverage_percent": 92.3,
            "files_changed": 8,
            "lines_changed": 320,
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        eval_response = client.post(
            "/v1/mergeproof/evaluate-ci",
            json=ci_run,
            headers=headers
        )

        assert eval_response.status_code == 200, \
            f"CI evaluation failed: {eval_response.text}"

        eval_result = eval_response.json()

        # Verify response structure
        assert "decision" in eval_result
        assert "signals" in eval_result
        assert "recommendations" in eval_result
        assert "evaluation_id" in eval_result

        # Verify decision
        decision = eval_result["decision"]["decision"]
        confidence = eval_result["decision"]["confidence"]
        assert decision in ["allow", "block", "review"], f"Invalid decision: {decision}"
        assert 0 <= confidence <= 100, f"Invalid confidence: {confidence}"

        print(f"✅ Evaluation complete: {decision} (confidence: {confidence}%)")
        print(f"   Evaluation ID: {eval_result['evaluation_id']}")
        print(f"   Signals: {len(eval_result['signals'])}")
        print(f"   Recommendations: {len(eval_result['recommendations'])}")

        # ====================================================================
        # STEP 3: Verify Database Persistence
        # ====================================================================

        # Get a fresh session from our test_db factory to check persistence
        db = client.app.test_db()
        try:
            # Verify tenant was stored
            stored_tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
            assert stored_tenant is not None, "Tenant not found in database"
            assert stored_tenant.name == "acme-corp/payment-service"
            assert stored_tenant.api_key == api_key

            # Verify evaluation was stored
            stored_eval = db.query(CiEvaluation).filter(
                CiEvaluation.tenant_id == tenant_id
            ).first()
            assert stored_eval is not None, "Evaluation not found in database"
            assert stored_eval.repo_name == "acme-corp/payment-service"
            assert stored_eval.commit_sha == "abc123def456abc123def456abc123def456abc1"
            assert stored_eval.decision == decision
            assert stored_eval.confidence == confidence

            # Verify signals were persisted as JSON
            signals_json = json.loads(stored_eval.signals_json)
            assert len(signals_json) > 0, "Signals not persisted"

            print(f"✅ Database persistence verified")
            print(f"   Tenant record: {stored_tenant.id}")
            print(f"   Evaluation record: {stored_eval.id}")
            print(f"   Signals stored: {len(signals_json)}")

        finally:
            db.close()

        # ====================================================================
        # STEP 4: Verify Authentication Enforcement
        # ====================================================================

        # Try to call evaluate-ci with invalid API key
        invalid_headers = {
            "Authorization": "Bearer mp_invalid_key_000000000000000000000000000000",
            "Content-Type": "application/json",
        }

        invalid_response = client.post(
            "/v1/mergeproof/evaluate-ci",
            json=ci_run,
            headers=invalid_headers
        )

        assert invalid_response.status_code == 403, \
            "Invalid API key should be rejected"

        print(f"✅ Authentication enforcement verified")
        print(f"   Invalid API key correctly rejected (403)")

        # ====================================================================
        # STEP 5: Verify Tenant Isolation
        # ====================================================================

        # Register a second tenant
        tenant2_request = {
            "name": "beta-startup/api-service",
            "description": "Beta startup API",
            "contact_email": "tech@beta.com",
        }

        tenant2_response = client.post(
            "/v1/mergeproof/register-repo",
            json=tenant2_request
        )

        tenant2_data = tenant2_response.json()
        tenant2_id = tenant2_data["id"]
        api_key2 = tenant2_data["api_key"]

        # Evaluate with tenant2
        eval2_response = client.post(
            "/v1/mergeproof/evaluate-ci",
            json={
                "repo_name": "beta-startup/api-service",
                "commit_sha": "def456abc123def456abc123def456abc123def4",
                "test_count": 50,
                "test_passed": 50,
                "test_failed": 0,
                "test_skipped": 0,
                "duration_seconds": 30.0,
            },
            headers={
                "Authorization": f"Bearer {api_key2}",
                "Content-Type": "application/json",
            }
        )

        assert eval2_response.status_code == 200

        # Verify tenant1 cannot see tenant2's evaluation
        db = client.app.test_db()
        try:
            # Tenant1 should have 1 evaluation
            tenant1_evals = db.query(CiEvaluation).filter(
                CiEvaluation.tenant_id == tenant_id
            ).all()
            assert len(tenant1_evals) == 1, \
                f"Tenant1 should have 1 evaluation, got {len(tenant1_evals)}"

            # Tenant2 should have 1 evaluation
            tenant2_evals = db.query(CiEvaluation).filter(
                CiEvaluation.tenant_id == tenant2_id
            ).all()
            assert len(tenant2_evals) == 1, \
                f"Tenant2 should have 1 evaluation, got {len(tenant2_evals)}"

            print(f"✅ Tenant isolation verified")
            print(f"   Tenant1 evaluations: {len(tenant1_evals)}")
            print(f"   Tenant2 evaluations: {len(tenant2_evals)}")

        finally:
            db.close()

        print(f"\n✅ END-TO-END WORKFLOW VALIDATION PASSED")
        print(f"   - Tenant registration works")
        print(f"   - API key generation works")
        print(f"   - CI evaluation works")
        print(f"   - Database persistence works")
        print(f"   - Authentication enforcement works")
        print(f"   - Tenant isolation works")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-p", "no:flask"])
