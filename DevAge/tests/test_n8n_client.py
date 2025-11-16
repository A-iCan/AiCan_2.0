import os
from aican.orchestration.n8n_client import N8nClient


def test_env_validation_missing_webhook(monkeypatch):
	monkeypatch.delenv("N8N_SOCIAL_WEBHOOK", raising=False)
	client = N8nClient(webhook_url="")
	ok, err = client.validate_environment()
	assert ok is False
	assert err == "missing_webhook_url"
	res = client.trigger_social_post({"campaign_id": "c1", "channel": "fb"})
	assert res["status"] == "FAILED"
	assert res["error"] == "missing_webhook_url"


def test_idempotency_and_initiation(monkeypatch):
	monkeypatch.setenv("N8N_SOCIAL_WEBHOOK", "https://example.com/hook")
	client = N8nClient()
	payload = {"campaign_id": "c42", "channel": "ig"}
	res = client.trigger_social_post(payload)
	assert res["status"] == "INITIATED"
	assert "external_id" in res and "workflow_id" in res
	assert "idempotency_key" in res
	# same payload -> same idempotency key
	res2 = client.trigger_social_post(payload)
	assert res2["idempotency_key"] == res["idempotency_key"]


