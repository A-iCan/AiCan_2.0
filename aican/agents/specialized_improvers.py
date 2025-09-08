#!/usr/bin/env python3
"""
Specialized Code Improvement Agents
Each agent focuses on specific aspects of code quality
"""

import ast
import asyncio
import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class BaseImprover(ABC):
    """Base class for specialized code improvers"""

    @abstractmethod
    async def analyze(self, code: str, file_path: str) -> Dict[str, Any]:
        """Analyze code and return findings"""
        pass

    @abstractmethod
    async def improve(self, code: str, analysis: Dict[str, Any]) -> str:
        """Apply improvements to code"""
        pass

    @abstractmethod
    def get_priority(self) -> str:
        """Get the priority level of this improver"""
        pass


class SecurityImprover(BaseImprover):
    """Specializes in security improvements"""

    def get_priority(self) -> str:
        return "critical"

    async def analyze(self, code: str, file_path: str) -> Dict[str, Any]:
        """Analyze code for security issues"""

        issues = []

        # SQL Injection vulnerabilities
        sql_patterns = [
            (
                r'query\s*=\s*["\'].*%s.*["\']',
                "SQL injection vulnerability - use parameterized queries",
            ),
            (
                r'execute\(["\'].*\+.*["\']',
                "SQL injection risk - avoid string concatenation in queries",
            ),
            (r'f["\'].*SELECT.*{.*}', "SQL injection risk in f-string query"),
        ]

        for pattern, message in sql_patterns:
            if re.search(pattern, code):
                issues.append(
                    {
                        "type": "sql_injection",
                        "severity": "critical",
                        "message": message,
                    }
                )

        # XSS vulnerabilities
        if "render_template_string" in code:
            issues.append(
                {
                    "type": "xss",
                    "severity": "high",
                    "message": "render_template_string can lead to XSS - use render_template",
                }
            )

        # Path traversal
        if re.search(r"open\([^,]*\+[^,]*\)", code):
            issues.append(
                {
                    "type": "path_traversal",
                    "severity": "high",
                    "message": "Potential path traversal - validate file paths",
                }
            )

        # Hardcoded secrets
        secret_patterns = [
            (
                r'(password|secret|key|token)\s*=\s*["\'][^"\']+["\']',
                "Hardcoded secret detected",
            ),
            (r'api_key\s*=\s*["\'][^"\']+["\']', "Hardcoded API key detected"),
        ]

        for pattern, message in secret_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                issues.append(
                    {
                        "type": "hardcoded_secret",
                        "severity": "critical",
                        "message": message,
                    }
                )

        # Insecure random
        if "random.random" in code or "random.randint" in code:
            if "crypto" in file_path.lower() or "security" in file_path.lower():
                issues.append(
                    {
                        "type": "weak_random",
                        "severity": "high",
                        "message": "Use secrets module for cryptographic randomness",
                    }
                )

        # Command injection
        if re.search(r"os\.system\(.*\+.*\)", code) or re.search(
            r"subprocess\..*shell=True", code
        ):
            issues.append(
                {
                    "type": "command_injection",
                    "severity": "critical",
                    "message": "Potential command injection - avoid shell=True and string concatenation",
                }
            )

        return {
            "issues": issues,
            "score": 1.0 - (len(issues) * 0.2),  # Each issue reduces score
        }

    async def improve(self, code: str, analysis: Dict[str, Any]) -> str:
        """Apply security improvements"""

        improved = code

        # Replace eval with ast.literal_eval
        improved = re.sub(r"\beval\(", "ast.literal_eval(", improved)

        # Replace pickle with json for data serialization
        if "pickle.load" in improved and "# safe:" not in improved:
            improved = improved.replace("import pickle", "import json")
            improved = improved.replace("pickle.load", "json.load")
            improved = improved.replace("pickle.dump", "json.dump")

        # Add input validation comments
        if "input(" in improved or "request." in improved:
            lines = improved.split("\n")
            new_lines = []
            for line in lines:
                if "input(" in line or "request." in line:
                    new_lines.append(line + "  # TODO: Add input validation")
                else:
                    new_lines.append(line)
            improved = "\n".join(new_lines)

        return improved


class PerformanceImprover(BaseImprover):
    """Specializes in performance optimizations"""

    def get_priority(self) -> str:
        return "medium"

    async def analyze(self, code: str, file_path: str) -> Dict[str, Any]:
        """Analyze code for performance issues"""

        issues = []

        # Nested loops
        if re.search(r"for .+ in .+:\s*for .+ in .+:\s*for .+ in .+:", code):
            issues.append(
                {
                    "type": "triple_nested_loop",
                    "severity": "high",
                    "message": "Triple nested loops detected - O(n³) complexity",
                }
            )

        # List comprehension opportunities
        simple_append = re.findall(
            r"(\w+)\s*=\s*\[\]\s*\n\s*for .+ in .+:\s*\n\s*\1\.append\(", code
        )
        if simple_append:
            issues.append(
                {
                    "type": "list_append_loop",
                    "severity": "low",
                    "message": "Loop with append can be replaced with list comprehension",
                }
            )

        # String concatenation in loops
        if re.search(r'for .+ in .+:.*\n.*\+=\s*["\']', code):
            issues.append(
                {
                    "type": "string_concat_loop",
                    "severity": "medium",
                    "message": "String concatenation in loop - use join() instead",
                }
            )

        # Repeated attribute access
        if re.search(r"(\w+\.\w+\.\w+).*\n.*\1.*\n.*\1", code):
            issues.append(
                {
                    "type": "repeated_attribute_access",
                    "severity": "low",
                    "message": "Repeated attribute access - consider caching",
                }
            )

        return {"issues": issues, "opportunities": len(issues)}

    async def improve(self, code: str, analysis: Dict[str, Any]) -> str:
        """Apply performance improvements"""

        improved = code

        # Simple list comprehension conversion
        # This is a simplified example - real implementation would use AST
        simple_pattern = r"(\w+)\s*=\s*\[\]\s*\n\s*for\s+(\w+)\s+in\s+(\w+):\s*\n\s*\s*\1\.append\(([^)]+)\)"

        def replace_with_comprehension(match):
            var_name = match.group(1)
            loop_var = match.group(2)
            iterable = match.group(3)
            append_expr = match.group(4)
            return f"{var_name} = [{append_expr} for {loop_var} in {iterable}]"

        improved = re.sub(simple_pattern, replace_with_comprehension, improved)

        return improved


class DocumentationImprover(BaseImprover):
    """Specializes in documentation improvements"""

    def get_priority(self) -> str:
        return "low"

    async def analyze(self, code: str, file_path: str) -> Dict[str, Any]:
        """Analyze code for documentation issues"""

        try:
            tree = ast.parse(code)
        except:
            return {"error": "Could not parse code", "missing_docs": []}

        missing_docs = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if not ast.get_docstring(node):
                    missing_docs.append(
                        {
                            "type": type(node).__name__,
                            "name": node.name,
                            "line": getattr(node, "lineno", 0),
                        }
                    )

        return {
            "missing_docs": missing_docs,
            "doc_coverage": 1.0
            - (
                len(missing_docs)
                / max(
                    1,
                    len(
                        [
                            n
                            for n in ast.walk(tree)
                            if isinstance(
                                n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                            )
                        ]
                    ),
                )
            ),
        }

    async def improve(self, code: str, analysis: Dict[str, Any]) -> str:
        """Add basic documentation"""

        # For now, just return the code
        # Real implementation would add docstrings
        return code


class TypeHintImprover(BaseImprover):
    """Specializes in adding type hints"""

    def get_priority(self) -> str:
        return "medium"

    async def analyze(self, code: str, file_path: str) -> Dict[str, Any]:
        """Analyze code for missing type hints"""

        try:
            tree = ast.parse(code)
        except:
            return {"error": "Could not parse code", "missing_hints": []}

        missing_hints = []

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Check for return type
                if node.returns is None and node.name != "__init__":
                    missing_hints.append(
                        {
                            "function": node.name,
                            "missing": "return_type",
                            "line": getattr(node, "lineno", 0),
                        }
                    )

                # Check for argument types
                for arg in node.args.args:
                    if arg.annotation is None and arg.arg != "self":
                        missing_hints.append(
                            {
                                "function": node.name,
                                "argument": arg.arg,
                                "missing": "arg_type",
                                "line": getattr(node, "lineno", 0),
                            }
                        )

        return {
            "missing_hints": missing_hints,
            "type_coverage": 0.5,  # Simplified calculation
        }

    async def improve(self, code: str, analysis: Dict[str, Any]) -> str:
        """Add basic type hints"""

        # Simple regex-based type hint addition
        # Real implementation would use AST transformation

        # Add return type hints for simple cases
        improved = re.sub(r"def (\w+)\(([^)]*)\):", r"def \1(\2) -> Any:", code)

        # Ensure Any is imported if we added it
        if "-> Any:" in improved and "from typing import" not in improved:
            improved = "from typing import Any\n\n" + improved

        return improved


class ErrorHandlingImprover(BaseImprover):
    """Specializes in error handling improvements"""

    def get_priority(self) -> str:
        return "high"

    async def analyze(self, code: str, file_path: str) -> Dict[str, Any]:
        """Analyze error handling patterns"""

        issues = []

        # Bare except clauses
        if re.search(r"except\s*:", code):
            issues.append(
                {
                    "type": "bare_except",
                    "severity": "medium",
                    "message": "Bare except clause - specify exception types",
                }
            )

        # Silent failures
        if re.search(r"except.*:\s*\n\s*pass", code):
            issues.append(
                {
                    "type": "silent_failure",
                    "severity": "high",
                    "message": "Silent exception handling - log or handle errors properly",
                }
            )

        # Missing error handling for file operations
        if "open(" in code and "try:" not in code:
            issues.append(
                {
                    "type": "unprotected_file_operation",
                    "severity": "medium",
                    "message": "File operation without error handling",
                }
            )

        return {"issues": issues, "error_handling_score": 1.0 - (len(issues) * 0.25)}

    async def improve(self, code: str, analysis: Dict[str, Any]) -> str:
        """Improve error handling"""

        improved = code

        # Replace bare except with Exception
        improved = re.sub(r"except\s*:", "except Exception:", improved)

        # Add logging to silent failures
        improved = re.sub(
            r"except(.*):\s*\n\s*pass",
            r'except\1 as e:\n        logger.warning(f"Ignored exception: {e}")',
            improved,
        )

        return improved


class CodeStyleImprover(BaseImprover):
    """Specializes in code style improvements"""

    def get_priority(self) -> str:
        return "low"

    async def analyze(self, code: str, file_path: str) -> Dict[str, Any]:
        """Analyze code style issues"""

        issues = []

        # Long lines
        for i, line in enumerate(code.split("\n"), 1):
            if len(line) > 100:
                issues.append({"type": "long_line", "line": i, "length": len(line)})

        # Variable naming
        if re.search(r"\b[a-z]\b\s*=", code):  # Single letter variables
            issues.append(
                {
                    "type": "poor_naming",
                    "message": "Single letter variable names detected",
                }
            )

        return {
            "style_issues": issues,
            "style_score": max(0, 1.0 - (len(issues) * 0.1)),
        }

    async def improve(self, code: str, analysis: Dict[str, Any]) -> str:
        """Apply style improvements"""

        # For now, just return the code
        # Real implementation would apply style fixes
        return code


class ImprovementOrchestrator:
    """Orchestrates multiple specialized improvers"""

    def __init__(self):
        self.improvers = {
            "security": SecurityImprover(),
            "performance": PerformanceImprover(),
            "documentation": DocumentationImprover(),
            "type_hints": TypeHintImprover(),
            "error_handling": ErrorHandlingImprover(),
            "code_style": CodeStyleImprover(),
        }

    async def analyze_all(self, code: str, file_path: str) -> Dict[str, Any]:
        """Run all analyzers on the code"""

        results = {}

        # Run analyzers in parallel
        tasks = []
        for name, improver in self.improvers.items():
            task = asyncio.create_task(improver.analyze(code, file_path))
            tasks.append((name, task))

        for name, task in tasks:
            try:
                results[name] = await task
            except Exception as e:
                logger.error(f"Error in {name} analyzer: {e}")
                results[name] = {"error": str(e)}

        return results

    async def improve(
        self, code: str, file_path: str, improvement_types: List[str] = None
    ) -> Tuple[str, List[str]]:
        """Apply improvements to code"""

        if improvement_types is None:
            improvement_types = list(self.improvers.keys())

        improved_code = code
        applied_improvements = []

        # First analyze
        analysis = await self.analyze_all(code, file_path)

        # Apply improvements by priority
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        sorted_improvers = sorted(
            [
                (name, imp)
                for name, imp in self.improvers.items()
                if name in improvement_types
            ],
            key=lambda x: priority_order.get(x[1].get_priority(), 4),
        )

        for name, improver in sorted_improvers:
            if name in analysis and "error" not in analysis[name]:
                try:
                    new_code = await improver.improve(improved_code, analysis[name])
                    if new_code != improved_code:
                        improved_code = new_code
                        applied_improvements.append(name)
                except Exception as e:
                    logger.error(f"Error applying {name} improvements: {e}")

        return improved_code, applied_improvements


# Global instance
_orchestrator = None


def get_improvement_orchestrator() -> ImprovementOrchestrator:
    """Get or create global improvement orchestrator"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = ImprovementOrchestrator()
    return _orchestrator
