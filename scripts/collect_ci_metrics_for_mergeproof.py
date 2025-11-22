#!/usr/bin/env python3
"""
collect_ci_metrics_for_mergeproof.py

Minimal CI metrics collector for MergeProof.

- Reads CI context from environment (GitHub Actions friendly).
- Optionally parses a JUnit XML report.
- Emits a single JSON object (one line) with normalized fields:
  - repo, branch, commit
  - ci_provider, workflow_name, run_id, attempt
  - status, duration_seconds
  - junit summary (tests, failures, errors, skipped, time_seconds)
  - derived metrics (e.g., failure_rate)

Designed to be:
- Safe: no network calls by default.
- Composable: output can be appended to a JSONL file or piped to a POST step.
"""

import argparse
import datetime as _dt
import json
import os
import sys
import uuid
import xml.etree.ElementTree as ET
from typing import Any, Dict, Optional


def _parse_junit(junit_path: str) -> Dict[str, Any]:
    """
    Parse a JUnit XML file and return aggregate stats.

    Supports both:
      <testsuite ...>  and
      <testsuites><testsuite .../></testsuites>
    """
    if not junit_path:
        return {}

    junit_path = os.path.abspath(junit_path)
    if not os.path.exists(junit_path):
        raise FileNotFoundError(f"JUnit file not found: {junit_path}")

    try:
        tree = ET.parse(junit_path)
    except Exception as exc:
        raise RuntimeError(f"Failed to parse JUnit XML at {junit_path}: {exc}") from exc

    root = tree.getroot()
    suites = []

    # JUnit is annoyingly inconsistent in root tag naming.
    if root.tag.lower().endswith("testsuite"):
        suites.append(root)
    elif root.tag.lower().endswith("testsuites"):
        suites.extend(list(root.findall(".//testsuite")))
    else:
        # Just try to find anything named testsuite.
        suites.extend(list(root.findall(".//testsuite")))

    total_tests = 0
    total_failures = 0
    total_errors = 0
    total_skipped = 0
    total_time = 0.0

    for ts in suites:
        attrs = ts.attrib
        # Robust against missing / non-int values.
        for key, target in [
            ("tests", "tests"),
            ("failures", "failures"),
            ("errors", "errors"),
            ("skipped", "skipped"),
            ("disabled", "skipped"),  # Some runners use "disabled".
        ]:
            if key in attrs:
                try:
                    value = int(attrs[key])
                except ValueError:
                    continue
                if target == "tests":
                    total_tests += value
                elif target == "failures":
                    total_failures += value
                elif target == "errors":
                    total_errors += value
                elif target == "skipped":
                    total_skipped += value

        if "time" in attrs:
            try:
                total_time += float(attrs["time"])
            except ValueError:
                pass

    return {
        "tests": total_tests,
        "failures": total_failures,
        "errors": total_errors,
        "skipped": total_skipped,
        "time_seconds": total_time,
    }


def _env_get(*keys: str) -> Optional[str]:
    """Return the first non-empty environment variable among keys, or None."""
    for key in keys:
        val = os.getenv(key)
        if val:
            return val
    return None


def _infer_branch_from_ref(ref: Optional[str]) -> Optional[str]:
    """
    Convert refs/heads/main -> main, refs/pull/123/merge -> pull/123/merge, etc.
    """
    if not ref:
        return None
    parts = ref.split("/")
    if len(parts) >= 3 and parts[0] == "refs":
        return "/".join(parts[2:])
    return ref


def _build_ci_payload(args: argparse.Namespace, junit_stats: Dict[str, Any]) -> Dict[str, Any]:
    now = _dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

    repo = args.repo or _env_get("GITHUB_REPOSITORY")
    branch = args.branch or _env_get("GITHUB_REF_NAME")
    if not branch:
        branch = _infer_branch_from_ref(_env_get("GITHUB_REF"))

    commit = args.commit or _env_get("GITHUB_SHA")
    ci_provider = args.ci_provider or "github_actions"

    status = args.status or _env_get("CI_JOB_STATUS", "GITHUB_JOB_STATUS") or "unknown"

    duration_seconds: Optional[float]
    if args.duration_seconds is not None:
        duration_seconds = args.duration_seconds
    else:
        # If no explicit duration given, fall back to JUnit aggregate time if present.
        try:
            duration_seconds = float(junit_stats.get("time_seconds", 0.0)) if junit_stats else None
        except Exception:
            duration_seconds = None

    run_id = (
        args.run_id
        or _env_get("GITHUB_RUN_ID", "BUILD_ID")
        or str(uuid.uuid4())
    )

    attempt = args.attempt or _env_get("GITHUB_RUN_ATTEMPT")

    workflow_name = args.workflow_name or _env_get("GITHUB_WORKFLOW")

    payload: Dict[str, Any] = {
        "schema": "mergeproof_ci_run_v1",
        "collected_at": now,
        "ci_provider": ci_provider,
        "repo": repo,
        "branch": branch,
        "commit": commit,
        "status": status,
        "duration_seconds": duration_seconds,
        "workflow_name": workflow_name,
        "run_id": run_id,
        "attempt": attempt,
        "junit": junit_stats or None,
    }

    # Derived metrics (safe / defensive).
    if junit_stats:
        tests = junit_stats.get("tests")
        failures = junit_stats.get("failures", 0) or 0
        errors = junit_stats.get("errors", 0) or 0
        total_bad = 0
        if isinstance(failures, int):
            total_bad += failures
        if isinstance(errors, int):
            total_bad += errors

        if isinstance(tests, int) and tests > 0:
            payload["failure_rate"] = total_bad / float(tests)

    return payload


def _parse_args(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect CI metrics for MergeProof (CI → JSONL).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--repo",
        help="Repository full name (e.g., A-iCan/AiCan_2.0). "
             "Defaults to $GITHUB_REPOSITORY when running in GitHub Actions.",
    )
    parser.add_argument(
        "--branch",
        help="Branch name, e.g., main. "
             "Defaults to $GITHUB_REF_NAME or derived from $GITHUB_REF.",
    )
    parser.add_argument(
        "--commit",
        help="Commit SHA for this CI run. Defaults to $GITHUB_SHA.",
    )
    parser.add_argument(
        "--ci-provider",
        default="github_actions",
        help="CI provider identifier for downstream analytics.",
    )
    parser.add_argument(
        "--status",
        help="Job status (e.g., success, failure). "
             "Defaults to $CI_JOB_STATUS/$GITHUB_JOB_STATUS if available.",
    )
    parser.add_argument(
        "--duration-seconds",
        type=float,
        dest="duration_seconds",
        help="Total CI duration in seconds. "
             "If omitted, will attempt to use JUnit total time.",
    )
    parser.add_argument(
        "--run-id",
        help="CI run identifier (e.g., GitHub Actions run ID). "
             "Defaults to $GITHUB_RUN_ID or a random UUID.",
    )
    parser.add_argument(
        "--attempt",
        type=int,
        help="Run attempt count (e.g., $GITHUB_RUN_ATTEMPT).",
    )
    parser.add_argument(
        "--workflow-name",
        help="CI workflow name (e.g., $GITHUB_WORKFLOW).",
    )
    parser.add_argument(
        "--junit-path",
        help="Path to JUnit XML report. If omitted, junit stats will be empty.",
    )
    parser.add_argument(
        "--output-jsonl",
        help="If set, append the JSON record to this JSONL file. "
             "If omitted, print to stdout.",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON (for debugging).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print payload but do not write to file.",
    )

    return parser.parse_args(argv)


def main(argv: Optional[list] = None) -> int:
    args = _parse_args(argv)

    junit_stats: Dict[str, Any] = {}
    if args.junit_path:
        try:
            junit_stats = _parse_junit(args.junit_path)
        except Exception as exc:
            # Adversarial stance: log loudly but do not kill CI by default.
            print(
                f"[mergeproof] WARNING: Failed to parse JUnit at {args.junit_path}: {exc}",
                file=sys.stderr,
            )
            junit_stats = {}

    payload = _build_ci_payload(args, junit_stats)

    if args.pretty:
        json_str = json.dumps(payload, indent=2, sort_keys=True)
    else:
        json_str = json.dumps(payload, separators=(",", ":"), sort_keys=True)

    # Always echo to stdout for observability.
    print(json_str)

    if args.dry_run:
        return 0

    if args.output_jsonl:
        # Append mode so multiple jobs can share the same file.
        output_path = os.path.abspath(args.output_jsonl)
        output_dir = os.path.dirname(output_path) or "."
        os.makedirs(output_dir, exist_ok=True)
        with open(output_path, "a", encoding="utf-8") as f:
            f.write(json_str + "\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

