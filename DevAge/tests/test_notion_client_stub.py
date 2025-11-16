from aican.integrations.notion_client import NotionClient


def test_notion_client_stub_happy_path():
	client = NotionClient(api_key="test", database_id="db")
	ok = client.log_social_post_result({"campaign_id": "H64-1", "status": "SUCCESS", "channel": "FACEBOOK"})
	assert ok is True


def test_notion_client_stub_missing_required():
	client = NotionClient()
	assert client.log_social_post_result({"status": "SUCCESS"}) is False
	assert client.log_social_post_result({"campaign_id": "H64-1"}) is False


