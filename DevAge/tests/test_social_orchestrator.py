from aican.monetization.social.orchestrator import execute_social_post_orchestration
import os


def test_orchestrator_dry_run():
	res = execute_social_post_orchestration(
		post_payload={"caption": "Hello"},
		guardrail_passed=True,
		dry_run=True,
		campaign_id="H64-1",
		channel="FACEBOOK",
	)
	assert res["status"] == "DRY_RUN"


def test_orchestrator_blocked_on_guardrail():
	res = execute_social_post_orchestration(
		post_payload={"caption": "Hello"},
		guardrail_passed=False,
		dry_run=False,
		campaign_id="H64-2",
		channel="FACEBOOK",
	)
	assert res["status"] == "BLOCKED"
	assert res["error"] == "guardrail_failed"


def test_orchestrator_fails_on_missing_content(monkeypatch):
	monkeypatch.setenv("N8N_SOCIAL_WEBHOOK", "https://example.com/hook")
	res = execute_social_post_orchestration(
		post_payload={},
		guardrail_passed=True,
		dry_run=False,
		campaign_id="H64-3",
		channel="FACEBOOK",
	)
	assert res["status"] == "FAILED"
	assert res["error"] == "missing_content"


def test_orchestrator_initiates(monkeypatch):
	monkeypatch.setenv("N8N_SOCIAL_WEBHOOK", "https://example.com/hook")
	res = execute_social_post_orchestration(
		post_payload={"caption": "Hello world"},
		guardrail_passed=True,
		dry_run=False,
		campaign_id="H64-4",
		channel="FACEBOOK",
	)
	assert res["status"] == "INITIATED"
	assert "external_id" in res and "workflow_id" in res and "idempotency_key" in res
	# No signature without secret
	assert res.get("signature") is None

def test_orchestrator_signature_when_secret(monkeypatch):
	monkeypatch.setenv("N8N_SOCIAL_WEBHOOK", "https://example.com/hook")
	monkeypatch.setenv("N8N_HMAC_SECRET", "test-secret")
	res = execute_social_post_orchestration(
		post_payload={"caption": "Hello world"},
		guardrail_passed=True,
		dry_run=False,
		campaign_id="H64-5",
		channel="FACEBOOK",
	)
	assert res["status"] == "INITIATED"
	assert isinstance(res.get("signature"), str) and len(res["signature"]) == 64


