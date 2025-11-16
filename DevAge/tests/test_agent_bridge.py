from aican.monetization.social.agent_bridge import orchestrate_facebook, orchestrate_instagram


def test_bridge_facebook_dry_run(monkeypatch):
	monkeypatch.setenv("N8N_SOCIAL_WEBHOOK", "https://example.com/hook")
	res = orchestrate_facebook(
		caption="hello fb",
		guardrail_passed=True,
		dry_run=True,
		campaign_id="H64-10",
	)
	assert res["status"] == "DRY_RUN"


def test_bridge_instagram_initiates(monkeypatch):
	monkeypatch.setenv("N8N_SOCIAL_WEBHOOK", "https://example.com/hook")
	res = orchestrate_instagram(
		caption="hello ig",
		guardrail_passed=True,
		dry_run=False,
		campaign_id="H65-11",
	)
	assert res["status"] == "INITIATED"
	assert "external_id" in res and "workflow_id" in res


