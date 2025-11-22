#!/usr/bin/env python3
"""
Agent Deployment Verifier
Checks:
  - API /healthz reachable and OK
  - API /registry/counters reachable
  - MasterTAAAgent daemon log shows recent cycles
  - Required env vars present (N8N_SOCIAL_WEBHOOK)
Prints JSON summary and exits 0 on success, 1 on failure.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


API_BASE = os.environ.get("AICAN_API_BASE", "http://localhost:8000")
DAEMON_LOG = Path(os.environ.get("AICAN_DAEMON_LOG", "/Users/nguythe/DevAge/logs/master_agent_daemon.log"))
REQUIRED_ENVS = ["N8N_SOCIAL_WEBHOOK"]


def http_get_json(path: str, timeout: float = 2.0) -> Tuple[bool, Any, str]:
    url = f"{API_BASE.rstrip('/')}/{path.lstrip('/')}"
    try:
        req = Request(url, headers={"Accept": "application/json"})
        with urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        try:
            return True, json.loads(data.decode("utf-8")), ""
        except Exception:
            return False, None, f"invalid_json:{url}"
    except HTTPError as e:
        return False, None, f"http_error:{url}:{e.code}"
    except URLError as e:
        return False, None, f"url_error:{url}:{getattr(e, 'reason', e)}"
    except Exception as e:
        return False, None, f"error:{url}:{e}"


def check_api_health() -> Dict[str, Any]:
    ok, data, err = http_get_json("/healthz", timeout=2.0)
    return {
        "ok": ok and isinstance(data, dict) and data.get("status") == "ok",
        "endpoint": f"{API_BASE}/healthz",
        "error": None if ok else err or f"unexpected:{data}",
    }


def check_registry_counters() -> Dict[str, Any]:
    ok, data, err = http_get_json("/registry/counters", timeout=2.0)
    return {
        "ok": ok and isinstance(data, dict) and all(k in data for k in ("fast_path_hits", "fallback_hits")),
        "endpoint": f"{API_BASE}/registry/counters",
        "error": None if ok else err or f"unexpected:{data}",
        "sample": data if ok else None,
    }


def check_daemon_log(lines: int = 200) -> Dict[str, Any]:
    if not DAEMON_LOG.exists():
        return {"ok": False, "path": str(DAEMON_LOG), "error": "log_missing"}
    try:
        tail = DAEMON_LOG.read_text(encoding="utf-8", errors="ignore").splitlines()[-lines:]
        marker = "[MasterTAAAgent] Monetized opportunities this cycle:"
        ok = any(marker in ln for ln in tail)
        return {"ok": ok, "path": str(DAEMON_LOG), "error": None if ok else "marker_not_found"}
    except Exception as e:
        return {"ok": False, "path": str(DAEMON_LOG), "error": f"read_error:{e}"}


def check_envs() -> Dict[str, Any]:
    missing = [k for k in REQUIRED_ENVS if not os.environ.get(k)]
    return {"ok": len(missing) == 0, "missing": missing}


def main() -> None:
    start = time.time()
    results = {
        "api_health": check_api_health(),
        "registry_counters": check_registry_counters(),
        "daemon_log": check_daemon_log(),
        "envs": check_envs(),
    }
    overall = all(
        section.get("ok")
        for section in results.values()
    )
    summary = {
        "overall_ok": overall,
        "elapsed_s": round(time.time() - start, 3),
        "results": results,
    }
    print(json.dumps(summary, indent=2))
    sys.exit(0 if overall else 1)


if __name__ == "__main__":
    main()


