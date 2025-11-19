#!/usr/bin/env python3
"""Compute before/after Lighthouse deltas for MergeProof audits."""

import json
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
EVAL_DIR = BASE_DIR / "DevAge" / "mergeproof_evals"


def load_summaries():
    for path in sorted(EVAL_DIR.glob("*_summary.json")):
        yield json.loads(path.read_text())


def main() -> None:
    entries = defaultdict(lambda: {"baseline": {}, "after": {}})
    for summary in load_summaries():
        key = (summary.get("repo_name"), summary.get("url"))
        tag = summary.get("tag")
        if tag not in {"baseline", "after"}:
            continue
        entries[key][tag] = summary.get("scores", {})

    report = []
    for (repo, url), scores in entries.items():
        delta = {}
        for metric in set(scores["baseline"].keys()) | set(scores["after"].keys()):
            delta[metric] = (scores["after"].get(metric) or 0) - (scores["baseline"].get(metric) or 0)
        report.append({
            "repo_name": repo,
            "url": url,
            "baseline": scores["baseline"],
            "after": scores["after"],
            "deltas": delta,
        })

    out_path = EVAL_DIR / "mergeproof_validation_report.json"
    out_path.write_text(json.dumps(report, indent=2))
    print(f"[validate_mergeproof_claims] Wrote {out_path}")


if __name__ == "__main__":
    main()
