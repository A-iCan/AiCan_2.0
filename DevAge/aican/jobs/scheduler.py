from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from apscheduler.schedulers.background import BackgroundScheduler  # type: ignore
from apscheduler.triggers.interval import IntervalTrigger  # type: ignore

from aican.jobs import db
from aican.agents.master_taa_agent import MasterTAAAgent  # type: ignore
from aican.agents.collaboration.collaboration_agent import CollaborationAgent  # type: ignore

_scheduler: BackgroundScheduler | None = None
_collab = CollaborationAgent()


def _update_job_record(job_id: str, status: str, next_run: datetime | None) -> None:
	db.upsert_job(task_id=job_id, status=status, last_run=datetime.utcnow(), next_run=next_run)


def task_taa_check_new_leads() -> None:
	# Consume lead_queue one item and run MasterTAAAgent as a proxy for processing
	item = db.pop_lead()
	if not item:
		_update_job_record("taa_check_new_leads", "IDLE", datetime.utcnow() + timedelta(minutes=5))
		return
	_, email = item
	agent = MasterTAAAgent()
	_ = agent.run_autonomous_loop()
	_update_job_record("taa_check_new_leads", f"PROCESSED:{email}", datetime.utcnow() + timedelta(minutes=5))


def task_sales_process_gumroad() -> None:
	# Placeholder; assume a queue exists; mark as checked
	_update_job_record("sales_process_gumroad", "CHECKED", datetime.utcnow() + timedelta(minutes=5))


def task_product_scan_gmail() -> None:
	# Placeholder; mark as scanned
	_update_job_record("product_scan_gmail", "SCANNED", datetime.utcnow() + timedelta(minutes=15))


def start_scheduler() -> None:
	global _scheduler
	if _scheduler is not None and _scheduler.running:
		return
	db.init_db()
	_scheduler = BackgroundScheduler(timezone="UTC")
	_scheduler.add_job(task_taa_check_new_leads, IntervalTrigger(minutes=5), id="taa_check_new_leads")
	_scheduler.add_job(task_sales_process_gumroad, IntervalTrigger(minutes=5), id="sales_process_gumroad")
	_scheduler.add_job(task_product_scan_gmail, IntervalTrigger(minutes=15), id="product_scan_gmail")
	# Prune stale collaboration nodes every 2 minutes
	_scheduler.add_job(lambda: _collab.prune_stale(), IntervalTrigger(minutes=2), id="collab_prune_nodes")
	_scheduler.start()


def get_status() -> list[dict[str, Any]]:
	return db.list_jobs()


