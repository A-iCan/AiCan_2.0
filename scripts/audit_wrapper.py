#!/usr/bin/env python3
"""Minimal MergeProof audit wrapper.

Runs Lighthouse CLI for a given URL and tag (baseline/after) and stores
raw + summary JSON in DevAge/mergeproof_evals/.
"""

import argparse
import json
import shutil
import subprocess
import time
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
EVAL_DIR = BASE_DIR / "DevAge" / "mergeproof_evals"
EVAL_DIR.mkdir(parents=True, exist_ok=True)


def run_lighthouse(url: str, repo_name: str, tag: str) -> None:
    timestamp = int(time.time())
    raw_path = EVAL_DIR / f"lh_{repo_name}_{tag}_{timestamp}.json"
    summary_path = EVAL_DIR / f"lh_{repo_name}_{tag}_{timestamp}_summary.json"

    # Use npx as fallback if lighthouse not in PATH
    lighthouse_cmd = ["lighthouse"] if shutil.which("lighthouse") else ["npx", "--yes", "lighthouse"]
    cmd = lighthouse_cmd + [
        url,
        "--quiet",
        "--chrome-flags=--headless --disable-gpu --no-sandbox",
        "--output=json",
        f"--output-path={raw_path}",
    ]

    print(f"[audit_wrapper] Running Lighthouse for {url} ({tag})...")
    subprocess.run(cmd, check=True)

    data = json.loads(raw_path.read_text())
    categories = data.get("categories", {})
    summary = {
        "url": url,
        "repo_name": repo_name,
        "tag": tag,
        "timestamp": timestamp,
        "scores": {
            k: (v.get("score") * 100 if isinstance(v.get("score"), (int, float)) else None)
            for k, v in categories.items()
        },
    }
    summary_path.write_text(json.dumps(summary, indent=2))
    print(f"[audit_wrapper] Raw -> {raw_path}")
    print(f"[audit_wrapper] Summary -> {summary_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--repo-name", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--baseline", action="store_true")
    group.add_argument("--after", action="store_true")
    args = parser.parse_args()

    tag = "baseline" if args.baseline else "after"
    run_lighthouse(args.url, args.repo_name, tag)


if __name__ == "__main__":
    main()
