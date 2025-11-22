from __future__ import annotations

from collections import Counter
from typing import List

from .junit_parser import JUnitSummary, SuiteSummary, TestCaseResult


def _summarize_status(cases: List[TestCaseResult]) -> Counter:
    c = Counter()
    for tc in cases:
        c[tc.status] += 1
    return c


def generate_report_markdown(
    project_name: str,
    summary: JUnitSummary,
    baseline_label: str = "baseline",
) -> str:
    """
    Produce a Markdown report string for MergeProof pilot sprints.
    """
    status_counts = _summarize_status(summary.cases)
    total_tests = sum(status_counts.values())

    lines: List[str] = []
    lines.append(f"# MergeProof CI Report – {project_name}")
    lines.append("")
    lines.append(f"**Run label:** `{baseline_label}`")
    lines.append("")
    lines.append("## 1. High-Level Summary")
    lines.append("")
    lines.append(f"- Total tests observed: **{total_tests}**")
    for status in ("passed", "failed", "error", "skipped"):
        if status_counts[status]:
            lines.append(f"- {status.capitalize()}: **{status_counts[status]}**")

    lines.append("")
    lines.append("## 2. Suite Breakdown")
    lines.append("")

    if not summary.suites:
        lines.append("_No test suites found in JUnit reports._")
    else:
        lines.append("| Suite | Total | Passed | Failed | Errors | Skipped | Time (s) |")
        lines.append("|-------|-------|--------|--------|--------|---------|----------|")
        for s in sorted(summary.suites, key=lambda x: x.name):
            lines.append(
                f"| {s.name} | {s.total} | {s.passed} | {s.failed} | {s.errors} | {s.skipped} | {s.total_time:.2f} |"
            )

    lines.append("")
    lines.append("## 3. Top Failing / Erroring Tests")
    lines.append("")

    failing_cases = [tc for tc in summary.cases if tc.status in ("failed", "error")]
    if not failing_cases:
        lines.append("_No failing or erroring tests detected._")
    else:
        lines.append("| Suite | Test | Status | Message |")
        lines.append("|-------|------|--------|---------|")
        for tc in failing_cases[:50]:
            msg = (tc.message or "").replace("\n", " ").strip()
            if len(msg) > 120:
                msg = msg[:117] + "..."
            lines.append(f"| {tc.suite} | {tc.name} | {tc.status} | {msg} |")

    lines.append("")
    lines.append("> NOTE: This is a P0 MergeProof report. It does not yet include flakiness analysis or pre/post comparisons.")
    lines.append("> Use this as a baseline when running future sprints.")
    lines.append("")

    return "\n".join(lines)

