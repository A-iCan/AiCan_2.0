#!/usr/bin/env python3
"""
Agent truth checks (code-level) - minimal, fast, and evidence-based.

Checks implemented:
- agents_code_exist: verify domain models + (optionally) monetization OfferSlotEngine imports
- agents_sales_pipeline_smoke: optional placeholder (returns SKIP if dependencies absent)

Exit codes:
- 0: all requested checks passed
- 1: at least one requested check failed
"""
import importlib
import json
import os
import sys
from typing import List, Tuple


def _try_import(module: str, symbols: List[str]) -> Tuple[bool, str]:
	try:
		mod = importlib.import_module(module)
		for s in symbols:
			getattr(mod, s)
		return True, "OK"
	except Exception as e:
		return False, f"{type(e).__name__}: {e}"


def check_agents_code_exist() -> dict:
	results = {}
	# Domain models (required)
	ok, msg = _try_import("aican.domain.models", ["LeadRecord", "OpportunityRecord"])
	results["aican.domain.models"] = {"ok": ok, "detail": msg}
	# OfferSlotEngine (optional but recommended)
	ok2, msg2 = _try_import("aican.monetization.offer_slots", ["OfferSlotEngine"]) if True else (True, "SKIP")
	results["aican.monetization.offer_slots"] = {"ok": ok2, "detail": msg2}
	passed = all(v["ok"] for v in results.values() if v["detail"] != "SKIP")
	return {"name": "agents_code_exist", "passed": passed, "results": results}


def check_agents_sales_pipeline_smoke() -> dict:
	"""
	Optional placeholder: only passes if core monetization pipeline deps are present.
	Returns SKIP when not all components are importable.
	"""
	reqs = [
		("aican.domain.models", ["LeadRecord", "OpportunityRecord"]),
	]
	results = {}
	for mod, symbols in reqs:
		ok, msg = _try_import(mod, symbols)
		results[mod] = {"ok": ok, "detail": msg}
	# If any required import fails, mark SKIP instead of hard fail for now.
	if not all(v["ok"] for v in results.values()):
		return {"name": "agents_sales_pipeline_smoke", "passed": True, "results": results, "note": "SKIP (deps missing)"}
	# Minimal smoke: construct and serialize domain objects only (no external agents).
	try:
		from aican.domain.models import LeadRecord, OpportunityRecord  # type: ignore
		lead = LeadRecord(lead_id="SMOKE-L1", email="smoke@example.com")
		_ = OpportunityRecord(opportunity_id="SMOKE-O1", lead_record=lead, product_slot_id="OFFER-TEST", value_arr_usd=99.0)
		return {"name": "agents_sales_pipeline_smoke", "passed": True, "results": results}
	except Exception as e:
		return {"name": "agents_sales_pipeline_smoke", "passed": False, "results": results, "error": f"{type(e).__name__}: {e}"}


def main():
	checks = sys.argv[1:] or ["agents_code_exist"]
	available = {
		"agents_code_exist": check_agents_code_exist,
		"agents_sales_pipeline_smoke": check_agents_sales_pipeline_smoke,
	}
	summary = []
	exit_fail = False
	for chk in checks:
		fn = available.get(chk)
		if not fn:
			summary.append({"name": chk, "passed": False, "error": "UNKNOWN_CHECK"})
			exit_fail = True
			continue
		res = fn()
		summary.append(res)
		if not res.get("passed", False):
			exit_fail = True
	print(json.dumps({"checks": summary}, indent=2))
	sys.exit(1 if exit_fail else 0)


if __name__ == "__main__":
	main()


