from pathlib import Path
from mergeproof.junit_parser import parse_junit_files


def test_parse_empty_file(tmp_path: Path) -> None:
    # Empty but well-formed JUnit file
    content = """<testsuites></testsuites>"""
    p = tmp_path / "empty.xml"
    p.write_text(content, encoding="utf-8")

    summary = parse_junit_files([p])
    assert summary.suites == []
    assert summary.cases == []


def test_parse_simple_suite(tmp_path: Path) -> None:
    content = """
    <testsuite name="example" tests="2" failures="1" errors="0" skipped="0" time="0.3">
      <testcase classname="x" name="test_ok" time="0.1" />
      <testcase classname="x" name="test_fail" time="0.2">
        <failure message="boom" />
      </testcase>
    </testsuite>
    """
    p = tmp_path / "suite.xml"
    p.write_text(content, encoding="utf-8")

    summary = parse_junit_files([p])
    assert len(summary.suites) == 1
    s = summary.suites[0]
    assert s.name == "example"
    assert s.total == 2
    assert s.failed == 1
    assert s.passed == 1
    assert len(summary.cases) == 2

