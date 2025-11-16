import json
from pathlib import Path

from aican.agents.gumroad_sale_listener import find_gumroad_sales, trigger_audit
from aican.utils.scientific_notebook_logger import ScientificNotebookLogger


def test_find_gumroad_sales_filters_new(tmp_path, monkeypatch):
	# Prepare messages
	msgs = [
		{"from":"GUMROAD_WEBHOOK","type":"TELEMETRY","body":{"action":"SALE","sale_id":"s1","email":"u@e.com","product_id":"sku1","price":49.0},"ts":"2025-11-16T00:00:00Z"},
		{"from":"OTHER","type":"NOPE"}
	]
	processed = set()
	sales = find_gumroad_sales(msgs, processed)
	assert len(sales) == 1
	assert sales[0]["sale_id"] == "s1"


def test_trigger_audit_logs_and_posts(monkeypatch, tmp_path):
	# Fake out post_bus_message and logger DB path
	calls = {}
	def fake_post_bus_message(**kwargs):
		calls["posted"] = kwargs
		return "cid-123"
	monkeypatch.setattr("aican.agents.gumroad_sale_listener.post_bus_message", lambda **k: fake_post_bus_message(**k))

	db = tmp_path / "notebook.db"
	monkeypatch.setattr("aican.agents.gumroad_sale_listener.logger", ScientificNotebookLogger(str(db)))

	ok = trigger_audit({"sale_id":"s2","email":"x@y.com","product_id":"sku2","price":99.0,"timestamp":"2025-11-16T00:01:00Z"})
	assert ok is True
	assert "posted" in calls
	assert calls["posted"]["body"]["lead"]["email"] == "x@y.com"

