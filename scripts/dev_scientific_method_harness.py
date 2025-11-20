#!/usr/bin/env python3
"""[A]iCan Dev Scientific Method harness.

Unifies scientific pruner + monetization guardrails so devs, agents, and CI can
run the same evidence pipeline. All logic stays in existing scripts; this file
just orchestrates them with consistent logging + exit codes.
"""

from __future__ import annotations

import argparse
import importlib
import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

LOG = logging.getLogger("dev_scientific_method_harness")
REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
    )


def _ensure_repo_on_path() -> None:
    root_str = str(REPO_ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
        LOG.debug("Added %s to sys.path", root_str)


def _run_module(module_name: str, description: str, *, required: bool) -> bool:
    """Best-effort runner for existing scripts with run()/main()."""
    script_path = SCRIPTS_DIR / f"{module_name.split('.')[-1]}.py"
    if not script_path.exists():
        if required:
            LOG.error("%s not found at %s (required)", description, script_path)
            return False
        LOG.warning("%s not found at %s; skipping optional step", description, script_path)
        return True

    _ensure_repo_on_path()
    argv_backup = sys.argv[:]
    sys.argv = [str(script_path)]
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:  # pragma: no cover - defensive
        LOG.exception("Failed to import %s: %s", module_name, exc)
        sys.argv = argv_backup
        return False

    entrypoint = getattr(module, "run", None) or getattr(module, "main", None)
    if entrypoint is None:
        sys.argv = argv_backup
        LOG.warning("%s has no run()/main(); executing as CLI", module_name)
        import subprocess as _subprocess, sys as _sys
        proc = _subprocess.run([_sys.executable, str(script_path)], check=False)
        return proc.returncode == 0

    LOG.info("Running %s...", description)
    try:
        result = entrypoint()
    except SystemExit as exc:  # allow CLI-style scripts
        code = int(getattr(exc, "code", 1) or 0)
        LOG.info("%s exited with code %s", description, code)
        return code == 0
    except Exception as exc:  # pragma: no cover - defensive
        LOG.exception("%s raised %s", description, exc)
        return False
    finally:
        sys.argv = argv_backup

    if isinstance(result, bool):
        return result
    return True


def _run_pytest() -> bool:
    LOG.info("Running pytest test suite...")
    result = subprocess.run(["pytest", "-q"], check=False)
    if result.returncode == 0:
        LOG.info("pytest suite passed")
        return True
    LOG.error("pytest suite failed with exit code %s", result.returncode)
    return False


def _run_scientific_pruner() -> bool:
    return _run_module(
        "scripts.scientific_pruner",
        "Scientific Pruner (K/I/O gate)",
        required=True,
    )


def _run_monetization_guardrails(strict_missing: bool) -> bool:
    ok = True
    ok &= _run_module(
        "scripts.verify_monetization_metrics",
        "Monetization metrics verification",
        required=not strict_missing,
    )
    ok &= _run_module(
        "scripts.measure_monetization_experiments",
        "Monetization experiment statistical check",
        required=False,
    )
    ok &= _run_module(
        "scripts.verify_claim",
        "Claim / promise consistency check",
        required=False,
    )
    return ok


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="[A]iCan Dev Scientific Method harness",
    )
    parser.add_argument(
        "--mode",
        choices=["full", "ci", "pruner-only", "monetization-only"],
        default="full",
        help="Subset of checks to run (default: full)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )
    parser.add_argument(
        "--strict-missing",
        action="store_true",
        help="Fail if optional scripts are missing",
    )
    parser.add_argument(
        "--include-tests",
        action="store_true",
        help="Run pytest -q before pruner (opt-in)",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    _configure_logging(args.verbose)
    os.environ.setdefault("AICAN_DEV_SCI_METHOD", "1")

    LOG.info("Dev Scientific Method harness starting (mode=%s)", args.mode)

    run_pruner = args.mode in {"full", "ci", "pruner-only"}
    run_monet = args.mode in {"full", "ci", "monetization-only"}

    success = True
    if args.include_tests:
        tests_ok = _run_pytest()
        success &= tests_ok

    if run_pruner:
        pruner_ok = _run_scientific_pruner()
        success &= pruner_ok
        LOG.info("Scientific pruner result: %s", "PASS" if pruner_ok else "FAIL")

    if run_monet:
        monet_ok = _run_monetization_guardrails(args.strict_missing)
        success &= monet_ok
        LOG.info("Monetization guardrails result: %s", "PASS" if monet_ok else "FAIL")

    if not success:
        LOG.error("Dev Scientific Method harness detected failures (mode=%s)", args.mode)
        return 1

    LOG.info("Dev Scientific Method harness completed successfully (mode=%s)", args.mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
