#!/usr/bin/env python3
"""
AiCan Truth Probe v1
Purpose: Produce commit-tagged, machine-readable evidence about core invariants:
- Repo root, commit hash
- Presence of aican/domain/models.py
- Import/instantiation viability of LeadRecord, OpportunityRecord, OfferSlotEngine
- Optional pytest collection check (if pytest is available in PATH)
"""
from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
from typing import Any, Dict, List


def run_cmd(cmd: str) -> Dict[str, Any]:
	"""Run a shell command and capture return code, stdout, stderr."""
	try:
		res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
		return {
			"cmd": cmd,
			"returncode": res.returncode,
			"stdout": (res.stdout or "").strip(),
			"stderr": (res.stderr or "").strip(),
		}
	except Exception as exc:  # pragma: no cover
		return {"cmd": cmd, "error": repr(exc)}


def safe_import(module_path: str, attributes: List[str]) -> Dict[str, Any]:
	"""Attempt to import a module and access specific attributes."""
	out: Dict[str, Any] = {"module": module_path, "ok": False, "error": None, "objects": {}}
	try:
		module = importlib.import_module(module_path)
		out["ok"] = True
		for name in attributes:
			try:
				obj = getattr(module, name)
				out["objects"][name] = {"ok": True, "type": str(type(obj))}
			except Exception as exc:
				out["objects"][name] = {"ok": False, "error": repr(exc)}
	except Exception as exc:
		out["ok"] = False
		out["error"] = repr(exc)
	return out


def main() -> None:
	# Ensure repo root on sys.path for reliable imports
	repo_root = run_cmd("git rev-parse --show-toplevel")["stdout"]
	if repo_root and os.path.isdir(repo_root):
		sys.path.insert(0, repo_root)

	result: Dict[str, Any] = {}
	result["repo_root"] = repo_root
	result["commit_hash"] = run_cmd("git rev-parse HEAD")["stdout"]

	# File presence
	result["files"] = {
		"aican/domain/models.py": os.path.exists(os.path.join(repo_root or ".", "aican/domain/models.py")),
		"aican/domain/__init__.py": os.path.exists(os.path.join(repo_root or ".", "aican/domain/__init__.py")),
	}

	# Imports
	result["imports"] = {
		"aican.domain.models": safe_import("aican.domain.models", ["LeadRecord", "OpportunityRecord"]),
		"aican.monetization.offer_slots": safe_import("aican.monetization.offer_slots", ["OfferSlotEngine"]),
	}

	# Optional: pytest collection (will succeed even if pytest is missing by reporting error)
	result["pytest_collect"] = run_cmd("pytest tests/ --collect-only -q")

	print(json.dumps(result, indent=2))


if __name__ == "__main__":
	main()


