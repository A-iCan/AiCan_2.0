from mergeproof.junit_parser import JUnitSummary, SuiteSummary, TestCaseResult
from mergeproof.report import generate_report_markdown


def test_generate_report_markdown_basic() -> None:
    suites = [
        SuiteSummary(
            name="example",
            total=2,
            passed=1,
            failed=1,
            skipped=0,
            errors=0,
            total_time=0.3,
        )
    ]
    cases = [
        TestCaseResult(suite="example", name="test_ok", time=0.1, status="passed"),
        TestCaseResult(suite="example", name="test_fail", time=0.2, status="failed", message="boom"),
    ]
    summary = JUnitSummary(suites=suites, cases=cases)
    md = generate_report_markdown("Demo", summary)

    assert "MergeProof CI Report – Demo" in md
    assert "Total tests observed: **2**" in md
    assert "Failed: **1**" in md
    assert "example" in md
    assert "test_fail" in md
    assert "boom" in md

