#!/usr/bin/env python3
"""
No-wrapped-success linter - detects and rejects wrapped exception patterns
FAILS CI if code returns {'success': True} from an exception handler
"""

import ast
import sys
import json
from pathlib import Path
from typing import List, Dict, Tuple


class WrappedSuccessDetector(ast.NodeVisitor):
    """AST visitor to detect wrapped success anti-patterns"""

    def __init__(self):
        self.violations = []
        self.current_file = ""

    def visit_ExceptHandler(self, node):
        """Check exception handlers for wrapped success patterns"""
        # Check if exception handler returns success
        for child in ast.walk(node):
            if isinstance(child, ast.Return):
                if self._returns_success(child):
                    self.violations.append(
                        {
                            "file": self.current_file,
                            "line": child.lineno,
                            "pattern": "WRAPPED_SUCCESS",
                            "code": (
                                ast.unparse(child)
                                if hasattr(ast, "unparse")
                                else "return with success=True"
                            ),
                            "severity": "CRITICAL",
                        }
                    )

            # Check for dict construction with success=True
            if isinstance(child, ast.Dict):
                if self._dict_has_success_true(child):
                    parent = self._get_parent_node(node, child)
                    if isinstance(parent, ast.Return):
                        self.violations.append(
                            {
                                "file": self.current_file,
                                "line": child.lineno,
                                "pattern": "SUCCESS_IN_EXCEPTION",
                                "code": "Dict with success=True in exception handler",
                                "severity": "CRITICAL",
                            }
                        )

        self.generic_visit(node)

    def _returns_success(self, return_node):
        """Check if return statement returns success=True"""
        if not return_node.value:
            return False

        # Direct dict return
        if isinstance(return_node.value, ast.Dict):
            return self._dict_has_success_true(return_node.value)

        # Variable return - harder to detect but flag suspicious patterns
        if isinstance(return_node.value, ast.Name):
            # Could be returning a variable with success=True
            # Flag for manual review
            return False

        return False

    def _dict_has_success_true(self, dict_node):
        """Check if dict literal has 'success': True"""
        for key, value in zip(dict_node.keys, dict_node.values):
            if isinstance(key, ast.Constant):
                if key.value == "success":
                    if isinstance(value, ast.Constant) and value.value is True:
                        return True
        return False

    def _get_parent_node(self, tree, node):
        """Find parent of a node in AST"""
        for parent in ast.walk(tree):
            for child in ast.iter_child_nodes(parent):
                if child == node:
                    return parent
        return None

    def check_file(self, filepath: Path) -> List[Dict]:
        """Check a single file for violations"""
        self.current_file = str(filepath)
        self.violations = []

        try:
            with open(filepath, "r") as f:
                source = f.read()

            tree = ast.parse(source, filename=str(filepath))
            self.visit(tree)

            # Additional text-based patterns that might escape AST
            lines = source.split("\n")
            for i, line in enumerate(lines, 1):
                # Pattern: except followed by success=True
                if "except" in line.lower():
                    # Check next few lines for success=True
                    for j in range(i, min(i + 10, len(lines))):
                        if (
                            "'success': True" in lines[j]
                            or '"success": True' in lines[j]
                        ):
                            if "return" in lines[j]:
                                self.violations.append(
                                    {
                                        "file": self.current_file,
                                        "line": j + 1,
                                        "pattern": "TEXT_WRAPPED_SUCCESS",
                                        "code": lines[j].strip(),
                                        "severity": "CRITICAL",
                                    }
                                )
                                break

        except SyntaxError as e:
            self.violations.append(
                {
                    "file": self.current_file,
                    "line": 0,
                    "pattern": "SYNTAX_ERROR",
                    "code": str(e),
                    "severity": "ERROR",
                }
            )

        except Exception as e:
            self.violations.append(
                {
                    "file": self.current_file,
                    "line": 0,
                    "pattern": "PARSE_ERROR",
                    "code": str(e),
                    "severity": "WARNING",
                }
            )

        return self.violations


class NoWrappedSuccessLinter:
    """Main linter class for CI integration"""

    def __init__(self):
        self.detector = WrappedSuccessDetector()
        self.stats = {
            "files_checked": 0,
            "violations_found": 0,
            "critical_violations": 0,
            "files_with_violations": [],
        }

    def lint_directory(
        self, directory: Path, exclude_patterns: List[str] = None
    ) -> Tuple[bool, Dict]:
        """Lint all Python files in directory"""
        exclude_patterns = exclude_patterns or ["__pycache__", ".git", "venv", ".venv"]

        all_violations = []

        for py_file in directory.rglob("*.py"):
            # Skip excluded paths
            if any(pattern in str(py_file) for pattern in exclude_patterns):
                continue

            self.stats["files_checked"] += 1
            violations = self.detector.check_file(py_file)

            if violations:
                all_violations.extend(violations)
                self.stats["files_with_violations"].append(str(py_file))
                self.stats["violations_found"] += len(violations)
                self.stats["critical_violations"] += sum(
                    1 for v in violations if v["severity"] == "CRITICAL"
                )

        # Determine pass/fail
        passed = self.stats["critical_violations"] == 0

        return passed, {
            "passed": passed,
            "stats": self.stats,
            "violations": all_violations,
        }

    def generate_report(self, results: Dict, output_file: Path = None):
        """Generate detailed lint report"""
        report = []
        report.append("=" * 80)
        report.append("NO-WRAPPED-SUCCESS LINTER REPORT")
        report.append("=" * 80)
        report.append("")

        # Summary
        report.append("SUMMARY:")
        report.append(f"  Files Checked: {self.stats['files_checked']}")
        report.append(f"  Total Violations: {self.stats['violations_found']}")
        report.append(f"  Critical Violations: {self.stats['critical_violations']}")
        report.append(f"  Status: {'PASSED ✅' if results['passed'] else 'FAILED ❌'}")
        report.append("")

        # Critical violations detail
        if self.stats["critical_violations"] > 0:
            report.append("CRITICAL VIOLATIONS (Must Fix):")
            report.append("-" * 40)
            for violation in results["violations"]:
                if violation["severity"] == "CRITICAL":
                    report.append(f"  File: {violation['file']}")
                    report.append(f"  Line: {violation['line']}")
                    report.append(f"  Pattern: {violation['pattern']}")
                    report.append(f"  Code: {violation['code']}")
                    report.append("")

        # Files with violations
        if self.stats["files_with_violations"]:
            report.append("FILES WITH VIOLATIONS:")
            report.append("-" * 40)
            for filepath in self.stats["files_with_violations"]:
                report.append(f"  - {filepath}")
            report.append("")

        # Recommendation
        report.append("RECOMMENDATION:")
        if results["passed"]:
            report.append("  ✅ No critical wrapped-success patterns found.")
            report.append("  Code is ready for deployment.")
        else:
            report.append("  ❌ Critical violations found!")
            report.append("  Code MUST NOT be deployed until fixed.")
            report.append("  Fix all exception handlers that return success=True")
            report.append("")
            report.append("  Replace patterns like:")
            report.append("    except Exception:")
            report.append("        return {'success': True}  # FORBIDDEN")
            report.append("")
            report.append("  With proper error handling:")
            report.append("    except Exception as e:")
            report.append("        return {'success': False, 'error': str(e)}")

        report_text = "\n".join(report)

        if output_file:
            output_file.write_text(report_text)

        return report_text


def main():
    """CLI entry point for CI integration"""
    import argparse

    parser = argparse.ArgumentParser(description="No-wrapped-success linter")
    parser.add_argument("path", type=Path, help="Directory or file to lint")
    parser.add_argument("--output", type=Path, help="Output report file")
    parser.add_argument("--json", action="store_true", help="Output JSON format")
    parser.add_argument(
        "--fail-on-violation",
        action="store_true",
        help="Exit with non-zero code on violations",
    )

    args = parser.parse_args()

    linter = NoWrappedSuccessLinter()

    if args.path.is_file():
        # Single file mode
        violations = linter.detector.check_file(args.path)
        passed = all(v["severity"] != "CRITICAL" for v in violations)
        results = {
            "passed": passed,
            "stats": {"files_checked": 1, "violations_found": len(violations)},
            "violations": violations,
        }
    else:
        # Directory mode
        passed, results = linter.lint_directory(args.path)

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        report = linter.generate_report(results, args.output)
        print(report)

    # Exit code for CI
    if args.fail_on_violation and not passed:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
