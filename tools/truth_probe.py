#!/usr/bin/env python3
"""
AiCan Truth Probe (v1)

Single-source-of-truth snapshot for:
- Domain models (LeadRecord, OpportunityRecord)
- Monetization OfferSlotEngine
- Basic pytest collection status

Emits JSON to stdout for use by agents, CI, and bus messages.
"""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


def run_cmd(cmd, cwd=None) -> Dict[str, Any]:
    try:
        completed = subprocess.run(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        return {
            "cmd": cmd,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
    except Exception as e:
        return {
            "cmd": cmd,
            "error": str(e),
        }


def git_info() -> Dict[str, Any]:
    def g(args):
        r = run_cmd(["git"] + args)
        return r["stdout"].strip() if r.get("returncode") == 0 else None

    return {
        "sha": g(["rev-parse", "HEAD"]),
        "branch": g(["rev-parse", "--abbrev-ref", "HEAD"]),
        "remote": g(["remote", "-v"]),
    }


def probe_domain_models() -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "import_ok": False,
        "LeadRecord": False,
        "OpportunityRecord": False,
        "error": None,
    }
    try:
        from aican.domain.models import LeadRecord, OpportunityRecord  # type: ignore

        result["import_ok"] = True

        try:
            lead = LeadRecord(
                id="truth-probe",
                email="probe@example.com",
            )
            opp = OpportunityRecord(
                id="truth-probe-opp",
                lead_id=getattr(lead, "id", "truth-probe"),
                stage="qualified",
                product_sku="aican-pro-monthly",
            )
            result["LeadRecord"] = lead is not None
            result["OpportunityRecord"] = opp is not None
        except Exception as e:
            result["error"] = f"Instantiation error: {e}"

    except Exception as e:
        result["error"] = f"Import error: {e}"

    return result


def probe_offerslots() -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "import_ok": False,
        "engine_instantiates": False,
        "error": None,
    }
    try:
        from aican.monetization.offer_slots import OfferSlotEngine  # type: ignore

        result["import_ok"] = True
        try:
            engine = OfferSlotEngine()
            result["engine_instantiates"] = engine is not None
        except Exception as e:
            result["error"] = f"Engine instantiation error: {e}"

    except Exception as e:
        result["error"] = f"Import error: {e}"

    return result


def probe_pytest_collect() -> Dict[str, Any]:
    cmd = ["pytest", "tests/", "--collect-only", "-q"]
    res = run_cmd(cmd)
    # Very lightweight parser: look for "collected X items" and "errors" if present
    collected = None
    errors = 0

    stdout = res.get("stdout", "") or ""
    stderr = res.get("stderr", "") or ""

    for line in (stdout + "\n" + stderr).splitlines():
        line = line.strip()
        if line.startswith("collected ") and " items" in line:
            try:
                collected = int(line.split("collected ")[1].split(" items")[0])
            except Exception:
                pass
        if "ERROR" in line or "error" in line.lower():
            errors += 1

    return {
        "cmd": cmd,
        "returncode": res.get("returncode"),
        "collected": collected,
        "error_lines_seen": errors,
        "raw_stdout": stdout[-1000:],  # tail for debugging
        "raw_stderr": stderr[-1000:],  # tail for debugging
    }


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    os.chdir(root)

    data: Dict[str, Any] = {
        "schema": "truth_probe.v1",
        "repo_root": str(root),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "git": git_info(),
        "modules": {
            "aican.domain.models": probe_domain_models(),
            "aican.monetization.offer_slots": probe_offerslots(),
        },
        "tests": {
            "collect_only": probe_pytest_collect(),
        },
    }

    json.dump(data, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
