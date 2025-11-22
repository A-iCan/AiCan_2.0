from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from .config import Config
from .junit_parser import parse_junit_files
from .report import generate_report_markdown


def _parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a MergeProof CI analysis over JUnit XML files.")
    parser.add_argument(
        "--junit",
        nargs="+",
        required=True,
        help="Paths to JUnit XML files.",
    )
    parser.add_argument(
        "--output-report",
        required=True,
        help="Path to output Markdown report.",
    )
    parser.add_argument(
        "--project-name",
        default="Unnamed Project",
        help="Project name to include in the report title.",
    )
    parser.add_argument(
        "--baseline-label",
        default="baseline",
        help="Label for this run (e.g. 'baseline', 'post-sprint').",
    )
    return parser.parse_args(argv)


def run_mergeproof(argv: List[str] | None = None) -> int:
    args = _parse_args(argv)
    config = Config.from_args(
        junit_paths=args.junit,
        output_report=args.output_report,
        project_name=args.project_name,
        baseline_label=args.baseline_label,
    )

    summary = parse_junit_files(config.junit_paths)
    markdown = generate_report_markdown(
        project_name=config.project_name,
        summary=summary,
        baseline_label=config.baseline_label,
    )

    config.output_report.parent.mkdir(parents=True, exist_ok=True)
    config.output_report.write_text(markdown, encoding="utf-8")
    print(f"[mergeproof] Report written to {config.output_report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_mergeproof())

