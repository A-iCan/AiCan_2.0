#!/usr/bin/env python3
"""Evaluate MergeProof Lighthouse runs for claims compliance."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
EVAL_DIR = BASE_DIR / "DevAge" / "mergeproof_evals"
OUTPUT_PATH = EVAL_DIR / "mergeproof_eval_metrics.json"

MIN_CATEGORY_IMPROVEMENTS = 2
MIN_IMPROVEMENT_POINTS = 5
MAX_REGRESSION_POINTS = 2


@dataclass
class PairResult:
    repo: str
    url: str
    deltas: Dict[str, float]

    @property
    def passed(self) -> bool:
        improvements = [delta for delta in self.deltas.values() if delta >= MIN_IMPROVEMENT_POINTS]
        regressions = [delta for delta in self.deltas.values() if delta < 0]
        if len(improvements) < MIN_CATEGORY_IMPROVEMENTS:
            return False
        if any(abs(delta) > MAX_REGRESSION_POINTS for delta in regressions):
            return False
        return True


def _load_pairs() -> List[PairResult]:
    data: Dict[Tuple[str, str], Dict[str, Dict[str, float]]] = {}
    if not EVAL_DIR.exists():
        return []
    for summary_path in sorted(EVAL_DIR.glob("*_summary.json")):
        try:
            summary = json.loads(summary_path.read_text())
        except json.JSONDecodeError:
            continue
        repo = summary.get("repo_name")
        url = summary.get("url")
        tag = summary.get("tag")
        scores = summary.get("scores") or {}
        if not repo or not url or tag not in {"baseline", "after"}:
            continue
        data.setdefault((repo, url), {})[tag] = scores

    pairs: List[PairResult] = []
    for (repo, url), runs in data.items():
        baseline = runs.get("baseline")
        after = runs.get("after")
        if not baseline or not after:
            continue
        deltas: Dict[str, float] = {}
        for metric in set(baseline) | set(after):
            delta = (after.get(metric) or 0) - (baseline.get(metric) or 0)
            deltas[metric] = delta * 100 if abs(delta) <= 1 else delta
        pairs.append(PairResult(repo=repo, url=url, deltas=deltas))
    return pairs


def main() -> int:
    pairs = _load_pairs()
    if not pairs:
        print("[mergeproof_eval] No baseline/after pairs found. Run audit_wrapper first.")
        return 1

    report = []
    overall = True
    for pair in pairs:
        passed = pair.passed
        report.append({
            "repo": pair.repo,
            "url": pair.url,
            "deltas": pair.deltas,
            "passed": passed,
        })
        overall = overall and passed

    OUTPUT_PATH.write_text(json.dumps({"pairs": report}, indent=2))
    print(f"[mergeproof_eval] Wrote {OUTPUT_PATH}")
    if not overall:
        print("[mergeproof_eval] One or more pairs failed guardrails.")
        return 1
    print("[mergeproof_eval] All pairs satisfy guardrails.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
