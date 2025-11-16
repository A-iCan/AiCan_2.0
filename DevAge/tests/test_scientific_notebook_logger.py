import sqlite3
from aican.utils.scientific_notebook_logger import ScientificNotebookLogger


def test_logger_writes_activity(tmp_path):
	db = tmp_path / "notebook.db"
	logger = ScientificNotebookLogger(str(db))
	logger.log_activity(
		agent_id="TEST_AGENT",
		action_type="UNIT_TEST",
		action_detail="write row",
		status="success",
		result={"ok": True},
		correlation_id="corr-123",
	)
	# verify
	with sqlite3.connect(str(db)) as conn:
		cur = conn.cursor()
		cur.execute("SELECT agent_id, action_type, correlation_id FROM activities ORDER BY id DESC LIMIT 1")
		row = cur.fetchone()
		assert row == ("TEST_AGENT", "UNIT_TEST", "corr-123")


