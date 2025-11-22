#!/usr/bin/env python3
"""
MergeProof audit wrapper.

Minimal MVP:
- Runs Lighthouse CLI against a URL.
- Extracts key scores.
- Writes a compact metrics JSON to the given output path.

This script is intentionally small and testable.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def run_lighthouse(url: str, out_json: Path) -> None:
    # NOTE: For now, we depend on global `lighthouse` CLI being installed.
    # CU: If not installed in CI, guard with a clear error.
    tmp_path = out_json.with_suffix(".lighthouse.raw.json")

    cmd = [
        "lighthouse",
        url,
        "--output=json",
        f"--output-path={tmp_path}",
        "--quiet",
        "--chrome-flags=--headless=new",
    ]
    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError:
        raise SystemExit(
            "lighthouse CLI not found. Install via `npm install -g lighthouse` "
            "or configure CI image accordingly."
        )
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"Lighthouse failed with exit code {e.returncode}")

    with tmp_path.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    # Minimal extraction: adjust if the Lighthouse schema changes.
    categories = raw.get("categories", {})
    metrics = {
        "performance": categories.get("performance", {}).get("score"),
        "accessibility": categories.get("accessibility", {}).get("score"),
        "best_practices": categories.get("best-practices", {}).get("score"),
        "seo": categories.get("seo", {}).get("score"),
    }

    audits = raw.get("audits", {})
    # Optional key web vitals (may be missing)
    for key in ["first-contentful-paint", "largest-contentful-paint", "cumulative-layout-shift"]:
        if key in audits:
            metrics[key] = audits[key].get("numericValue")

    out_json.parent.mkdir(parents=True, exist_ok=True)
    with out_json.open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, sort_keys=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--repo-name", required=True)
    parser.add_argument(
        "--phase",
        required=True,
        choices=["baseline", "after"],
        help="Which phase of the audit this run represents.",
    )
    parser.add_argument(
        "--out",
        required=False,
        help="Optional explicit output path; if omitted, we write into DevAge/mergeproof_evals/<repo-name>/<phase>.json",
    )
    args = parser.parse_args(argv)

    if args.out:
        out_path = Path(args.out)
    else:
        out_path = (
            Path("DevAge")
            / "mergeproof_evals"
            / args.repo_name
            / f"{args.phase}.json"
        )

    run_lighthouse(args.url, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
