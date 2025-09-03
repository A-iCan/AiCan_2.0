"""Simplified Code Agent for autonomous code improvement"""

import ast
import re
from typing import Dict, Any, List, Optional


class SimpleCodeAgent:
    """Simplified code agent for code analysis and improvement"""

    async def _analyze_code(self, code: str) -> Dict[str, Any]:
        """Analyze code and return metrics"""
        lines = code.split("\n")

        # Basic analysis
        result = {
            "complexity": {"cyclomatic_complexity": self._calculate_complexity(code)},
            "issues": self._find_issues(code),
            "metrics": {
                "lines": len(lines),
                "functions": len(re.findall(r"def\s+\w+", code)),
                "classes": len(re.findall(r"class\s+\w+", code)),
            },
        }

        return result

    async def _check_security(self, code: str, language: str) -> List[Dict[str, Any]]:
        """Check for security issues"""
        issues = []

        # Common security patterns
        if "eval(" in code:
            issues.append(
                {
                    "severity": "critical",
                    "issue": "Use of eval() is a security risk",
                    "line": self._find_line_number(code, "eval("),
                }
            )

        if "exec(" in code:
            issues.append(
                {
                    "severity": "critical",
                    "issue": "Use of exec() is a security risk",
                    "line": self._find_line_number(code, "exec("),
                }
            )

        if re.search(r"pickle\.loads?\(", code):
            issues.append(
                {
                    "severity": "high",
                    "issue": "Pickle can execute arbitrary code",
                    "line": self._find_line_number(code, "pickle.load"),
                }
            )

        if "__import__" in code:
            issues.append(
                {
                    "severity": "medium",
                    "issue": "Dynamic imports can be risky",
                    "line": self._find_line_number(code, "__import__"),
                }
            )

        return issues

    async def _check_performance(
        self, code: str, language: str
    ) -> List[Dict[str, Any]]:
        """Check for performance issues"""
        issues = []

        # Common performance anti-patterns
        if re.search(r"for .+ in .+:\s*for .+ in .+:\s*for .+ in .+:", code):
            issues.append(
                {
                    "severity": "high",
                    "issue": "Triple nested loops detected",
                    "recommendation": "Consider algorithm optimization",
                }
            )

        if "time.sleep" in code and "async" not in code:
            issues.append(
                {
                    "severity": "medium",
                    "issue": "Blocking sleep in synchronous code",
                    "recommendation": "Use asyncio.sleep for async code",
                }
            )

        return issues

    async def _refactor_code(self, code: str) -> Dict[str, Any]:
        """Basic code refactoring"""
        refactored = code

        # Simple refactoring patterns
        # Add type hints for simple cases
        refactored = re.sub(r"def (\w+)\((.*?)\):", r"def \1(\2) -> Any:", refactored)

        return {"refactored_code": refactored, "changes": ["Added type hints"]}

    def _calculate_complexity(self, code: str) -> int:
        """Calculate cyclomatic complexity (simplified)"""
        complexity = 1  # Base complexity

        # Count decision points
        complexity += len(re.findall(r"\bif\b", code))
        complexity += len(re.findall(r"\belif\b", code))
        complexity += len(re.findall(r"\bfor\b", code))
        complexity += len(re.findall(r"\bwhile\b", code))
        complexity += len(re.findall(r"\bexcept\b", code))

        return complexity

    def _find_issues(self, code: str) -> List[Dict[str, Any]]:
        """Find basic code issues"""
        issues = []

        # Check for TODO/FIXME
        for i, line in enumerate(code.split("\n"), 1):
            if "TODO" in line or "FIXME" in line:
                issues.append(
                    {"line": i, "issue": "Unresolved TODO/FIXME", "severity": "minor"}
                )

        return issues

    def _find_line_number(self, code: str, pattern: str) -> int:
        """Find line number of pattern"""
        for i, line in enumerate(code.split("\n"), 1):
            if pattern in line:
                return i
        return 0

    async def _generate_documentation(self, code: str) -> Dict[str, Any]:
        """Generate documentation for code"""
        # Simple documentation generation
        lines = code.split("\n")
        documented_code = []

        for line in lines:
            documented_code.append(line)
            # Add simple docstrings after function definitions
            if line.strip().startswith("def ") and not any(
                documented_code[-2].strip().startswith(q) for q in ['"""', "'''"]
            ):
                indent = len(line) - len(line.lstrip())
                func_name = line.split("(")[0].replace("def ", "").strip()
                documented_code.append(
                    " " * (indent + 4) + f'"""Execute {func_name} function"""'
                )

        return {
            "documented_code": "\n".join(documented_code),
            "functions_documented": len(
                [l for l in lines if l.strip().startswith("def ")]
            ),
        }
