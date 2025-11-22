# scripts/mergeproof_pilot_abstract.py
#
# Role: turn real pilot metrics into a human-readable abstract.
# This script MUST NOT fabricate numbers; it only reads
# DevAge/monetization/mergeproof_pilot_results.json (generated elsewhere).

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_PATH = REPO_ROOT / "DevAge" / "monetization" / "mergeproof_pilot_results.json"
ABSTRACT_PATH = REPO_ROOT / "docs" / "MERGEPROOF_PILOT_ABSTRACT.md"


def _load_results() -> Dict[str, Any]:
    if not RESULTS_PATH.exists():
        raise SystemExit(
            f"[mergeproof_pilot_abstract] results file missing: {RESULTS_PATH}"
        )
    try:
        with RESULTS_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise SystemExit(
            f"[mergeproof_pilot_abstract] invalid JSON in {RESULTS_PATH}: {e}"
        )


def _validate_schema_optional(data: Dict[str, Any]) -> bool:
    """
    Optional schema validation when jsonschema is available.
    Returns True if validation passed or unavailable, False if validation failed.
    """
    try:
        import jsonschema
        schema_path = REPO_ROOT / "DevAge" / "monetization" / "MERGEPROOF_PILOT_RESULTS_SCHEMA.json"
        if schema_path.exists():
            with schema_path.open("r", encoding="utf-8") as f:
                schema = json.load(f)
            jsonschema.validate(data, schema)
            return True
    except ImportError:
        # jsonschema not available - skip validation (acceptable for sandbox)
        return True
    except jsonschema.ValidationError:
        # Validation failed - log but don't crash (advisory)
        print(f"[mergeproof_pilot_abstract] WARNING: JSON does not conform to schema", file=sys.stderr)
        return False
    except Exception:
        # Schema file issue - skip validation (advisory)
        return True
    return True


def _format_percent(x: float | None) -> str:
    if x is None:
        return "n/a"
    return f"{x * 100:.1f}%"


def _aggregate_pilots(pilots: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Very simple aggregation across completed pilots.
    We only compute a few headline metrics.
    """
    completed = [p for p in pilots if p.get("status") == "completed"]
    if not completed:
        return {
            "pilot_count": 0,
            "repos": [],
            "headline": None,
        }

    # Defensive: only include pilots with required fields
    valid_completed = [
        p for p in completed
        if p.get("repo_full_name") and p.get("metrics", {}).get("delta")
    ]
    if not valid_completed:
        return {
            "pilot_count": 0,
            "repos": [],
            "headline": None,
        }

    repos = [p["repo_full_name"] for p in valid_completed]
    deltas = [p["metrics"]["delta"] for p in valid_completed]

    def avg(field: str) -> float | None:
        vals = [d.get(field) for d in deltas if d.get(field) is not None]
        if not vals:
            return None
        return sum(vals) / len(vals)

    return {
        "pilot_count": len(completed),
        "repos": repos,
        "headline": {
            "avg_test_pass_rate_abs": avg("test_pass_rate_abs"),
            "avg_test_pass_rate_rel": avg("test_pass_rate_rel"),
            "avg_time_to_green_p50_delta": avg("time_to_green_p50_minutes_delta"),
            "avg_time_to_green_p90_delta": avg("time_to_green_p90_minutes_delta"),
            "avg_flake_rate_abs": avg("flake_rate_abs"),
            "avg_flake_rate_rel": avg("flake_rate_rel"),
        },
    }


def _render_abstract(data: Dict[str, Any]) -> str:
    version = data.get("version")
    generated_at = data.get("generated_at")
    pilots = data.get("pilots", [])

    agg = _aggregate_pilots(pilots)
    pilot_count = agg["pilot_count"]
    repos = agg["repos"]
    headline = agg["headline"]

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    if not headline:
        # No completed pilots yet; be honest.
        return f"""# MergeProof Pilot Abstract

_Last updated: {now_str}_

## Abstract

MergeProof is currently in **SaaS-backed pilot** phase. At this time, no external pilot
engagements have completed with sufficient data for statistically meaningful results.

We are actively onboarding a small number of early adopters and will publish aggregated
metrics here once we have completed pilots with real CI data.

## Current Status

- Pilot status: **in progress**
- Completed pilots: 0
- External repos: none yet

## Limitations

This page deliberately avoids synthetic benchmarks or toy examples. Only real-world
pilot results will be published here.
"""

    # We have at least one completed pilot; surface conservative, average stats.
    h = headline
    avg_pass_abs = h["avg_test_pass_rate_abs"]
    avg_pass_rel = h["avg_test_pass_rate_rel"]
    avg_p50 = h["avg_time_to_green_p50_delta"]
    avg_p90 = h["avg_time_to_green_p90_delta"]
    avg_flake_abs = h["avg_flake_rate_abs"]
    avg_flake_rel = h["avg_flake_rate_rel"]

    # Format for human readers.
    pass_abs_str = f"{avg_pass_abs:+.3f}" if avg_pass_abs is not None else "n/a"
    pass_rel_str = _format_percent(avg_pass_rel)
    p50_str = f"{avg_p50:+.1f} min" if avg_p50 is not None else "n/a"
    p90_str = f"{avg_p90:+.1f} min" if avg_p90 is not None else "n/a"
    flake_abs_str = f"{avg_flake_abs:+.3f}" if avg_flake_abs is not None else "n/a"
    flake_rel_str = _format_percent(avg_flake_rel)

    repo_list = ", ".join(repos)

    return f"""# MergeProof Pilot Abstract

_Last updated: {now_str}_  
_Data generated from mergeproof_pilot_results.json (version {version}, generated_at {generated_at})._

## Abstract

MergeProof is a **SaaS-backed CI guardrail pilot** that hardens test suites and enforces
scientifically designed merge gates. We evaluated MergeProof on {pilot_count} completed
pilot engagement(s) across the following repositories:

- {repo_list}

Across these pilots, we observed:

- **Test pass rate** change at merge time: {pass_abs_str} absolute ({pass_rel_str} relative)
- **Median time-to-green (P50)** change: {p50_str}
- **Tail time-to-green (P90)** change: {p90_str}
- **Flake rate** change: {flake_abs_str} absolute ({flake_rel_str} relative)

These results are directional and reflect early adopters only. They should not be
interpreted as guarantees for all codebases or CI setups.

## Methods

- Design: pre/post analysis using a baseline window (no MergeProof) vs. a treatment
  window (MergeProof-enabled gates) on each repository.
- Metrics:
  - Test pass rate at merge time (fraction of PRs green on final merge attempt).
  - Time-to-green (P50 and P90) in minutes.
  - Flake rate (fraction of PRs with at least one flaky failure) and retries per PR.
- Instrumentation:
  - Data collected from CI logs and MergeProof's internal harness, as defined in
    `bus/PROTOCOL_AGENT_BUS_v1.md` and associated test harness documentation.
  - All pilots were run on production CI for the participating teams.

## Results

See summary above. Detailed per-pilot metrics, including sample sizes and experiment
arms, are available on request. Each pilot entry in
`DevAge/monetization/mergeproof_pilot_results.json` includes:

- Sample sizes (PR counts),
- Baseline and treatment metric snapshots,
- Delta values (absolute and relative),
- Experiment EV estimates and realized revenue.

## Limitations

- Small number of early adopters; results are **not** yet statistically robust.
- All current pilots run on a limited set of CI systems and tech stacks.
- No randomized control groups; analyses are based on time-window comparisons.

## Enrollment

MergeProof is currently offered as a **SaaS-backed pilot** with guarded scope
(limited number of concurrent customers). To discuss a pilot:

1. Share your GitHub org and primary CI system.
2. We will run a harness and readiness check (as automated by mergeproof_saas_build_cu.py).
3. If your repo qualifies, we schedule a scoped pilot and add a new entry to
   `mergeproof_pilot_results.json`.

We will update this abstract as additional pilot data becomes available.
"""


def main() -> int:
    data = _load_results()
    
    # Optional schema validation (advisory, doesn't block if unavailable)
    _validate_schema_optional(data)
    
    md = _render_abstract(data)
    ABSTRACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    ABSTRACT_PATH.write_text(md, encoding="utf-8")
    print(f"[mergeproof_pilot_abstract] wrote {ABSTRACT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

