#!/usr/bin/env python3
from __future__ import annotations

import importlib
import json
import os
import sys
from typing import Any, Dict, List


def probe_import(path: string) -> Dict[str, Any]:  # type: ignore[name-defined]
	try:
		mod = importlib.import_module(path)
		return {"module": path, "ok": True, "error": None, "attrs": dir(mod)[:50]}
	except Exception as exc:
		return {"module": path, "ok": False, "error": repr(exc)}


def try_construct(cls_path: str, kwargs: Dict[str, Any] | None = None) -> Dict[str, Any]:
	try:
		mod_name, _, cls_name = cls_path.rpartition(".")
		mod = importlib.import_module(mod_name)
		cls = getattr(mod, cls_name)
		kwargs = kwargs or {}
		obj = cls(**kwargs)
		return {"class": cls_path, "ok": True, "error": None, "repr": repr(obj)[:200]}
	except Exception as exc:
		return {"class": cls_path, "ok": False, "error": repr(exc)}


def main() -> None:
	# Allow override of repo root
	repo_root = os.environ.get("AICAN_REPO_ROOT")
	if repo_root and repo_root not in sys.path:
		sys.path.insert(0, repo_root)

	results: Dict[str, Any] = {"imports": [], "constructors": []}

	# Key modules to import
	import_targets: List[str] = [
		"aican.domain.models",
		"aican.monetization.offer_slots",
		"aican.agents.master_taa_agent",
		"aican.agents.social.facebook_agent",
		"aican.agents.social.instagram_agent",
		"aican.agents.integrations.gmail_product_agent",
		"aican.agents.integrations.n8n_automation_agent",
	]
	for m in import_targets:
		results["imports"].append(probe_import(m))

	# Constructors (smoke)
	constructor_targets: List[Dict[str, Any]] = [
		{"cls": "aican.agents.master_taa_agent.MasterTAAAgent", "kwargs": {}},
		{"cls": "aican.agents.social.facebook_agent.FacebookAgent", "kwargs": {"dry_run": True}},
		{"cls": "aican.agents.social.instagram_agent.InstagramAgent", "kwargs": {"dry_run": True}},
		{"cls": "aican.agents.integrations.gmail_product_agent.GmailProductAgent", "kwargs": {"dry_run": True}},
		{"cls": "aican.agents.integrations.n8n_automation_agent.N8nAutomationAgent", "kwargs": {}},
	]
	for spec in constructor_targets:
		results["constructors"].append(try_construct(spec["cls"], spec.get("kwargs")))

	overall_ok = all(it["ok"] for it in results["imports"]) and all(ct["ok"] for ct in results["constructors"])
	results["overall_ok"] = overall_ok
	print(json.dumps(results, indent=2))
	# Do not hard-fail by default to keep CI informational; strict mode enabled via flag
	if "--strict" in sys.argv and not overall_ok:
		sys.exit(1)


if __name__ == "__main__":
	main()


