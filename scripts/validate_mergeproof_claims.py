#!/usr/bin/env python3
"""
Compare baseline vs after metrics against a small set of explicit claims.

This is MVP: we hard-code a few claims. Later we can load from YAML.
"""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict


@dataclass
class ClaimResult:
    name: str
    passed: bool
    detail: str


def load_metrics(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_claims(baseline: Dict[str, Any], after: Dict[str, Any]) -> list[ClaimResult]:
    results: list[ClaimResult] = []

    def get_score(data: Dict[str, Any], key: str) -> float | None:
        score = data.get(key)
        if score is None:
            return None
        # Lighthouse scores are often 0-1; keep as-is.
        return float(score)

    # Claim 1: Performance improves by at least 0.1
    b_perf = get_score(baseline, "performance")
    a_perf = get_score(after, "performance")
    if b_perf is not None and a_perf is not None:
        delta = a_perf - b_perf
        passed = delta >= 0.1
        results.append(
            ClaimResult(
                name="perf_delta_ge_0_1",
                passed=passed,
                detail=f"Performance delta={delta:.3f} (baseline={b_perf:.3f}, after={a_perf:.3f})",
            )
        )

    # Claim 2: No category regresses by more than 0.02
    for cat in ["performance", "accessibility", "best_practices", "seo"]:
        b = get_score(baseline, cat)
        a = get_score(after, cat)
        if b is None or a is None:
            continue
        delta = a - b
        passed = delta >= -0.02
        results.append(
            ClaimResult(
                name=f"{cat}_no_large_regression",
                passed=passed,
                detail=f"{cat} delta={delta:.3f} (baseline={b:.3f}, after={a:.3f})",
            )
        )

    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--after", required=True)
    parser.add_argument("--out-json", required=False)
    args = parser.parse_args(argv)

    baseline = load_metrics(Path(args.baseline))
    after = load_metrics(Path(args.after))
    results = evaluate_claims(baseline, after)

    summary = {
        "claims": [
            {"name": r.name, "passed": r.passed, "detail": r.detail}
            for r in results
        ]
    }

    if args.out_json:
        out_path = Path(args.out_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    else:
        for r in results:
            status = "✅" if r.passed else "❌"
            print(f"{status} {r.name}: {r.detail}")

    # Non-zero exit if any hard claim fails? For now, always 0; CI can decide.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
