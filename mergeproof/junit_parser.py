from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List


@dataclass
class TestCaseResult:
    suite: str
    name: str
    time: float
    status: str  # "passed", "failed", "skipped", "error"
    message: str = ""


@dataclass
class SuiteSummary:
    name: str
    total: int
    passed: int
    failed: int
    skipped: int
    errors: int
    total_time: float


@dataclass
class JUnitSummary:
    suites: List[SuiteSummary]
    cases: List[TestCaseResult]


def _parse_single_junit(path: Path) -> JUnitSummary:
    tree = ET.parse(path)
    root = tree.getroot()
    cases: List[TestCaseResult] = []
    suites: Dict[str, SuiteSummary] = {}

    # JUnit variants: <testsuites> with nested <testsuite>, or just <testsuite>
    testsuites = []
    if root.tag == "testsuite":
        testsuites = [root]
    elif root.tag == "testsuites":
        testsuites = list(root.findall("testsuite"))

    for ts in testsuites:
        suite_name = ts.attrib.get("name", path.stem)
        total = int(ts.attrib.get("tests", "0") or 0)
        failures = int(ts.attrib.get("failures", "0") or 0)
        errors = int(ts.attrib.get("errors", "0") or 0)
        skipped = int(ts.attrib.get("skipped", "0") or 0)
        time = float(ts.attrib.get("time", "0") or 0.0)

        passed = max(total - failures - errors - skipped, 0)

        suites[suite_name] = SuiteSummary(
            name=suite_name,
            total=total,
            passed=passed,
            failed=failures,
            skipped=skipped,
            errors=errors,
            total_time=time,
        )

        for tc in ts.iter("testcase"):
            case_name = tc.attrib.get("name", "unknown")
            case_time = float(tc.attrib.get("time", "0") or 0.0)
            status = "passed"
            message = ""

            failure = tc.find("failure")
            error = tc.find("error")
            skipped_el = tc.find("skipped")

            if failure is not None:
                status = "failed"
                message = failure.attrib.get("message", "").strip()
            elif error is not None:
                status = "error"
                message = error.attrib.get("message", "").strip()
            elif skipped_el is not None:
                status = "skipped"
                message = skipped_el.attrib.get("message", "").strip()

            cases.append(
                TestCaseResult(
                    suite=suite_name,
                    name=case_name,
                    time=case_time,
                    status=status,
                    message=message,
                )
            )

    return JUnitSummary(suites=list(suites.values()), cases=cases)


def parse_junit_files(paths: Iterable[Path]) -> JUnitSummary:
    """Aggregate multiple JUnit XML files into a single summary."""
    all_cases: List[TestCaseResult] = []
    suite_index: Dict[str, SuiteSummary] = {}

    for path in paths:
        if not path.is_file():
            # Ignore missing files; callers can warn
            continue
        summary = _parse_single_junit(path)
        all_cases.extend(summary.cases)

        for s in summary.suites:
            existing = suite_index.get(s.name)
            if not existing:
                suite_index[s.name] = s
            else:
                suite_index[s.name] = SuiteSummary(
                    name=s.name,
                    total=existing.total + s.total,
                    passed=existing.passed + s.passed,
                    failed=existing.failed + s.failed,
                    skipped=existing.skipped + s.skipped,
                    errors=existing.errors + s.errors,
                    total_time=existing.total_time + s.total_time,
                )

    return JUnitSummary(suites=list(suite_index.values()), cases=all_cases)

