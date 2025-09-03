#!/usr/bin/env python3
"""
Multi-Language Code Analyzer
Supports analysis and improvement of JavaScript, TypeScript, and Go code
"""

import re
import json
import logging
from typing import Dict, Any, List, Optional
from abc import ABC, abstractmethod
from pathlib import Path

logger = logging.getLogger(__name__)


class BaseLanguageAnalyzer(ABC):
    """Base class for language-specific analyzers"""

    @abstractmethod
    def get_file_extensions(self) -> List[str]:
        """Get supported file extensions"""
        pass

    @abstractmethod
    async def analyze_security(self, code: str) -> List[Dict[str, Any]]:
        """Analyze security issues"""
        pass

    @abstractmethod
    async def analyze_performance(self, code: str) -> List[Dict[str, Any]]:
        """Analyze performance issues"""
        pass

    @abstractmethod
    async def analyze_style(self, code: str) -> Dict[str, Any]:
        """Analyze code style"""
        pass

    @abstractmethod
    async def calculate_complexity(self, code: str) -> int:
        """Calculate cyclomatic complexity"""
        pass


class JavaScriptAnalyzer(BaseLanguageAnalyzer):
    """Analyzer for JavaScript and TypeScript"""

    def get_file_extensions(self) -> List[str]:
        return [".js", ".jsx", ".ts", ".tsx", ".mjs"]

    async def analyze_security(self, code: str) -> List[Dict[str, Any]]:
        """Analyze JavaScript security issues"""
        issues = []

        # eval usage
        if re.search(r"\beval\s*\(", code):
            issues.append(
                {
                    "type": "eval_usage",
                    "severity": "critical",
                    "message": "eval() is dangerous and should be avoided",
                }
            )

        # innerHTML without sanitization
        if re.search(r"\.innerHTML\s*=", code):
            issues.append(
                {
                    "type": "unsafe_html",
                    "severity": "high",
                    "message": "innerHTML can lead to XSS - use textContent or sanitize",
                }
            )

        # SQL injection in template literals
        if re.search(r"`.*SELECT.*\${.*}.*`", code):
            issues.append(
                {
                    "type": "sql_injection",
                    "severity": "critical",
                    "message": "SQL injection risk in template literal",
                }
            )

        # Hardcoded secrets
        if re.search(
            r'(apiKey|secret|password)\s*[:=]\s*["\'][^"\']+["\']', code, re.IGNORECASE
        ):
            issues.append(
                {
                    "type": "hardcoded_secret",
                    "severity": "critical",
                    "message": "Hardcoded secret detected",
                }
            )

        return issues

    async def analyze_performance(self, code: str) -> List[Dict[str, Any]]:
        """Analyze JavaScript performance issues"""
        issues = []

        # Nested loops
        if re.search(r"for\s*\(.*\)\s*{[^}]*for\s*\(.*\)\s*{[^}]*for\s*\(", code):
            issues.append(
                {
                    "type": "triple_nested_loop",
                    "severity": "high",
                    "message": "Triple nested loops detected - O(n³) complexity",
                }
            )

        # Array operations in loops
        if re.search(r"for\s*\([^)]+\)\s*{[^}]*\.(push|unshift)\(", code):
            issues.append(
                {
                    "type": "array_mutation_in_loop",
                    "severity": "medium",
                    "message": "Array mutations in loop can be inefficient",
                }
            )

        # Synchronous file operations
        if re.search(r"(readFileSync|writeFileSync)", code):
            issues.append(
                {
                    "type": "sync_file_operation",
                    "severity": "medium",
                    "message": "Synchronous file operations block the event loop",
                }
            )

        return issues

    async def analyze_style(self, code: str) -> Dict[str, Any]:
        """Analyze JavaScript code style"""
        issues = []

        # var usage
        if re.search(r"\bvar\s+\w+", code):
            issues.append(
                {"type": "var_usage", "message": "Use const/let instead of var"}
            )

        # == instead of ===
        if re.search(r"[^=!]==[^=]", code):
            issues.append(
                {"type": "loose_equality", "message": "Use === instead of =="}
            )

        # Missing semicolons (simple check)
        lines = code.split("\n")
        for i, line in enumerate(lines):
            if (
                line.strip()
                and not line.strip().endswith((";", "{", "}", ",", "//", "*/"))
                and not line.strip().startswith("//")
            ):
                if i + 1 < len(lines) and not lines[i + 1].strip().startswith(
                    (".", "[", "(")
                ):
                    issues.append(
                        {
                            "type": "missing_semicolon",
                            "line": i + 1,
                            "message": "Missing semicolon",
                        }
                    )

        return {"issues": issues, "score": max(0, 1.0 - len(issues) * 0.1)}

    async def calculate_complexity(self, code: str) -> int:
        """Calculate cyclomatic complexity for JavaScript"""
        complexity = 1

        # Count decision points
        complexity += len(re.findall(r"\bif\b", code))
        complexity += len(re.findall(r"\belse\s+if\b", code))
        complexity += len(re.findall(r"\bfor\b", code))
        complexity += len(re.findall(r"\bwhile\b", code))
        complexity += len(re.findall(r"\bcase\b", code))
        complexity += len(re.findall(r"\bcatch\b", code))
        complexity += len(re.findall(r"\?[^:]+:", code))  # Ternary operators

        return complexity


class TypeScriptAnalyzer(JavaScriptAnalyzer):
    """Analyzer for TypeScript (extends JavaScript analyzer)"""

    async def analyze_style(self, code: str) -> Dict[str, Any]:
        """Analyze TypeScript code style"""
        # Get JavaScript style issues
        js_result = await super().analyze_style(code)
        issues = js_result["issues"]

        # TypeScript-specific checks

        # any type usage
        if re.search(r":\s*any\b", code):
            issues.append({"type": "any_type", "message": "Avoid using 'any' type"})

        # Missing type annotations
        function_pattern = (
            r"(function\s+\w+|const\s+\w+\s*=\s*(?:async\s*)?\([^)]*\)\s*=>)"
        )
        functions = re.findall(function_pattern, code)
        for func in functions:
            if ":" not in func:
                issues.append(
                    {
                        "type": "missing_type_annotation",
                        "message": f"Missing type annotation in: {func[:30]}...",
                    }
                )

        return {"issues": issues, "score": max(0, 1.0 - len(issues) * 0.1)}


class GoAnalyzer(BaseLanguageAnalyzer):
    """Analyzer for Go code"""

    def get_file_extensions(self) -> List[str]:
        return [".go"]

    async def analyze_security(self, code: str) -> List[Dict[str, Any]]:
        """Analyze Go security issues"""
        issues = []

        # SQL injection
        if re.search(r"(Query|Exec)\([^)]*\+[^)]*\)", code):
            issues.append(
                {
                    "type": "sql_injection",
                    "severity": "critical",
                    "message": "Potential SQL injection - use parameterized queries",
                }
            )

        # Command injection
        if re.search(r"exec\.Command\([^)]*\+[^)]*\)", code):
            issues.append(
                {
                    "type": "command_injection",
                    "severity": "critical",
                    "message": "Potential command injection",
                }
            )

        # Hardcoded credentials
        if re.search(r'(password|secret|apikey)\s*:?=\s*"[^"]+"', code, re.IGNORECASE):
            issues.append(
                {
                    "type": "hardcoded_secret",
                    "severity": "critical",
                    "message": "Hardcoded credential detected",
                }
            )

        # Weak random
        if re.search(r"rand\.(Int|Float)", code) and not re.search(
            r"crypto/rand", code
        ):
            issues.append(
                {
                    "type": "weak_random",
                    "severity": "high",
                    "message": "Use crypto/rand for security-sensitive randomness",
                }
            )

        return issues

    async def analyze_performance(self, code: str) -> List[Dict[str, Any]]:
        """Analyze Go performance issues"""
        issues = []

        # String concatenation in loops
        if re.search(r'for\s+.*{[^}]*\+=\s*"', code):
            issues.append(
                {
                    "type": "string_concat_loop",
                    "severity": "medium",
                    "message": "String concatenation in loop - use strings.Builder",
                }
            )

        # defer in loops
        if re.search(r"for\s+.*{[^}]*defer\s+", code):
            issues.append(
                {
                    "type": "defer_in_loop",
                    "severity": "high",
                    "message": "defer in loop can cause memory issues",
                }
            )

        # Unbuffered channels
        if re.search(r"make\(chan\s+\w+\)", code):
            issues.append(
                {
                    "type": "unbuffered_channel",
                    "severity": "low",
                    "message": "Consider buffering channels for better performance",
                }
            )

        return issues

    async def analyze_style(self, code: str) -> Dict[str, Any]:
        """Analyze Go code style"""
        issues = []

        # Error handling
        if re.search(r"if\s+err\s*!=\s*nil\s*{\s*}", code):
            issues.append(
                {
                    "type": "empty_error_handling",
                    "message": "Empty error handling block",
                }
            )

        # Naked returns
        if re.search(r"^\s*return\s*$", code, re.MULTILINE):
            issues.append(
                {"type": "naked_return", "message": "Avoid naked returns for clarity"}
            )

        # Variable names
        if re.search(r"\b[a-z]\s*:=", code):
            issues.append(
                {
                    "type": "single_letter_var",
                    "message": "Avoid single letter variable names",
                }
            )

        return {"issues": issues, "score": max(0, 1.0 - len(issues) * 0.1)}

    async def calculate_complexity(self, code: str) -> int:
        """Calculate cyclomatic complexity for Go"""
        complexity = 1

        # Count decision points
        complexity += len(re.findall(r"\bif\b", code))
        complexity += len(re.findall(r"\bfor\b", code))
        complexity += len(re.findall(r"\bswitch\b", code))
        complexity += len(re.findall(r"\bcase\b", code))
        complexity += len(re.findall(r"\bselect\b", code))

        return complexity


class MultiLanguageAnalyzer:
    """Orchestrates analysis across multiple languages"""

    def __init__(self):
        self.analyzers = {
            "javascript": JavaScriptAnalyzer(),
            "typescript": TypeScriptAnalyzer(),
            "go": GoAnalyzer(),
        }

        # Map extensions to analyzers
        self.extension_map = {}
        for name, analyzer in self.analyzers.items():
            for ext in analyzer.get_file_extensions():
                self.extension_map[ext] = analyzer

    def get_analyzer_for_file(self, file_path: str) -> Optional[BaseLanguageAnalyzer]:
        """Get appropriate analyzer for a file"""
        ext = Path(file_path).suffix.lower()
        return self.extension_map.get(ext)

    async def analyze_file(self, file_path: str, code: str) -> Dict[str, Any]:
        """Analyze a file with the appropriate analyzer"""

        analyzer = self.get_analyzer_for_file(file_path)
        if not analyzer:
            return {"error": f"No analyzer for file type: {file_path}"}

        # Run all analyses
        security_issues = await analyzer.analyze_security(code)
        performance_issues = await analyzer.analyze_performance(code)
        style_result = await analyzer.analyze_style(code)
        complexity = await analyzer.calculate_complexity(code)

        # Calculate overall score
        security_score = max(0, 1.0 - len(security_issues) * 0.2)
        performance_score = max(0, 1.0 - len(performance_issues) * 0.15)
        style_score = style_result["score"]
        complexity_score = max(0, 1.0 - (complexity / 20.0))

        overall_score = (
            security_score * 0.4
            + performance_score * 0.2
            + style_score * 0.2
            + complexity_score * 0.2
        )

        return {
            "file_path": file_path,
            "language": self._detect_language(file_path),
            "security_issues": security_issues,
            "performance_issues": performance_issues,
            "style_issues": style_result["issues"],
            "complexity": complexity,
            "scores": {
                "security": security_score,
                "performance": performance_score,
                "style": style_score,
                "complexity": complexity_score,
                "overall": overall_score,
            },
        }

    def _detect_language(self, file_path: str) -> str:
        """Detect language from file extension"""
        ext = Path(file_path).suffix.lower()

        if ext in [".ts", ".tsx"]:
            return "typescript"
        elif ext in [".js", ".jsx", ".mjs"]:
            return "javascript"
        elif ext == ".go":
            return "go"
        else:
            return "unknown"

    def get_supported_extensions(self) -> List[str]:
        """Get all supported file extensions"""
        return list(self.extension_map.keys())


# Global instance
_multi_analyzer = None


def get_multi_language_analyzer() -> MultiLanguageAnalyzer:
    """Get or create global multi-language analyzer"""
    global _multi_analyzer
    if _multi_analyzer is None:
        _multi_analyzer = MultiLanguageAnalyzer()
    return _multi_analyzer
