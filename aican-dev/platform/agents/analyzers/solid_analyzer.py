#!/usr/bin/env python3
"""
SOLID-compliant SOLID analyzer implementation.
Single Responsibility: Only analyzes SOLID principles compliance.
"""

import ast
import re
from datetime import datetime
from typing import Any, Dict, List

from ..interfaces import AnalysisResult, BaseAnalyzer, ISOLIDAnalyzer


class SOLIDRulesEngine:
    """Single Responsibility: SOLID rules evaluation engine"""

    def __init__(self):
        self.rules = {
            "single_responsibility": self._check_single_responsibility,
            "open_closed": self._check_open_closed,
            "liskov_substitution": self._check_liskov_substitution,
            "interface_segregation": self._check_interface_segregation,
            "dependency_inversion": self._check_dependency_inversion,
        }

    def evaluate_all_rules(
        self, code: str, ast_tree: ast.AST
    ) -> Dict[str, Dict[str, Any]]:
        """Evaluate all SOLID rules against the code"""
        results = {}

        for rule_name, rule_func in self.rules.items():
            try:
                results[rule_name] = rule_func(code, ast_tree)
            except Exception as e:
                results[rule_name] = {
                    "score": 0.0,
                    "violations": [f"Error evaluating rule: {str(e)}"],
                    "recommendations": ["Fix syntax errors before analysis"],
                }

        return results

    def _check_single_responsibility(
        self, code: str, ast_tree: ast.AST
    ) -> Dict[str, Any]:
        """Check Single Responsibility Principle violations"""
        violations = []
        recommendations = []
        score = 1.0

        for node in ast.walk(ast_tree):
            if isinstance(node, ast.ClassDef):
                methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                if len(methods) > 7:  # Research-backed threshold
                    violations.append(
                        f"Class '{node.name}' has {len(methods)} methods (max recommended: 7)"
                    )
                    score -= 0.2
                    recommendations.append(
                        f"Split '{node.name}' into smaller, focused classes"
                    )

        return {
            "score": max(0.0, score),
            "violations": violations,
            "recommendations": recommendations,
        }

    def _check_open_closed(self, code: str, ast_tree: ast.AST) -> Dict[str, Any]:
        """Check Open/Closed Principle violations"""
        violations = []
        recommendations = []
        score = 1.0

        # Look for modification of existing classes via direct edits
        for node in ast.walk(ast_tree):
            if isinstance(node, ast.ClassDef):
                # Check for hardcoded conditionals that suggest modification
                for child in ast.walk(node):
                    if isinstance(child, ast.If):
                        # Look for type checking patterns that violate OCP
                        if self._has_type_checking(child):
                            violations.append(
                                f"Class '{node.name}' contains type-checking logic"
                            )
                            score -= 0.3
                            recommendations.append(
                                "Use polymorphism instead of type checking"
                            )

        return {
            "score": max(0.0, score),
            "violations": violations,
            "recommendations": recommendations,
        }

    def _check_liskov_substitution(
        self, code: str, ast_tree: ast.AST
    ) -> Dict[str, Any]:
        """Check Liskov Substitution Principle violations"""
        violations = []
        recommendations = []
        score = 1.0

        # Look for inheritance relationships that might violate LSP
        inheritance_map = {}

        for node in ast.walk(ast_tree):
            if isinstance(node, ast.ClassDef) and node.bases:
                for base in node.bases:
                    if isinstance(base, ast.Name):
                        inheritance_map[node.name] = base.id

        # Check for methods that throw NotImplementedError in subclasses
        for node in ast.walk(ast_tree):
            if isinstance(node, ast.ClassDef):
                for method in node.body:
                    if isinstance(method, ast.FunctionDef):
                        for stmt in ast.walk(method):
                            if isinstance(stmt, ast.Raise) and isinstance(
                                stmt.exc, ast.Name
                            ):
                                if stmt.exc.id == "NotImplementedError":
                                    violations.append(
                                        f"Method '{method.name}' in '{node.name}' raises NotImplementedError"
                                    )
                                    score -= 0.4
                                    recommendations.append(
                                        "Ensure subclasses can substitute their base class completely"
                                    )

        return {
            "score": max(0.0, score),
            "violations": violations,
            "recommendations": recommendations,
        }

    def _check_interface_segregation(
        self, code: str, ast_tree: ast.AST
    ) -> Dict[str, Any]:
        """Check Interface Segregation Principle violations"""
        violations = []
        recommendations = []
        score = 1.0

        # Look for large interfaces (classes with many abstract methods)
        for node in ast.walk(ast_tree):
            if isinstance(node, ast.ClassDef):
                abstract_methods = 0
                for method in node.body:
                    if isinstance(method, ast.FunctionDef):
                        # Check for @abstractmethod decorator
                        for decorator in method.decorator_list:
                            if (
                                isinstance(decorator, ast.Name)
                                and decorator.id == "abstractmethod"
                            ):
                                abstract_methods += 1

                if abstract_methods > 5:  # Research threshold for interface size
                    violations.append(
                        f"Interface '{node.name}' has {abstract_methods} abstract methods"
                    )
                    score -= 0.3
                    recommendations.append(
                        f"Split '{node.name}' into smaller, focused interfaces"
                    )

        return {
            "score": max(0.0, score),
            "violations": violations,
            "recommendations": recommendations,
        }

    def _check_dependency_inversion(
        self, code: str, ast_tree: ast.AST
    ) -> Dict[str, Any]:
        """Check Dependency Inversion Principle violations"""
        violations = []
        recommendations = []
        score = 1.0

        # Look for direct instantiation of concrete classes in constructors
        for node in ast.walk(ast_tree):
            if isinstance(node, ast.FunctionDef) and node.name == "__init__":
                for stmt in node.body:
                    if isinstance(stmt, ast.Assign):
                        for target in stmt.targets:
                            if isinstance(target, ast.Attribute) and isinstance(
                                stmt.value, ast.Call
                            ):
                                if isinstance(stmt.value.func, ast.Name):
                                    # Direct instantiation detected
                                    violations.append(
                                        f"Direct instantiation of '{stmt.value.func.id}' in constructor"
                                    )
                                    score -= 0.3
                                    recommendations.append(
                                        "Use dependency injection instead of direct instantiation"
                                    )

        return {
            "score": max(0.0, score),
            "violations": violations,
            "recommendations": recommendations,
        }

    def _has_type_checking(self, if_node: ast.If) -> bool:
        """Helper to detect type checking patterns"""
        # Look for isinstance() or type() calls
        if isinstance(if_node.test, ast.Call):
            if isinstance(if_node.test.func, ast.Name):
                return if_node.test.func.id in ["isinstance", "type"]
        return False


class SOLIDAnalyzer(BaseAnalyzer, ISOLIDAnalyzer):
    """
    SOLID-compliant SOLID analyzer.
    Single Responsibility: Analyzes SOLID principles compliance only.
    Dependency Inversion: Depends on SOLIDRulesEngine abstraction.
    """

    def __init__(self, rules_engine: SOLIDRulesEngine):
        super().__init__("solid_analyzer")
        self._rules_engine = rules_engine  # Dependency injection
        self._capabilities = ["solid_compliance_analysis"]

    async def analyze(self, code: str, context: Dict[str, Any]) -> AnalysisResult:
        """Analyze SOLID principles compliance"""
        try:
            # Parse code into AST
            ast_tree = ast.parse(code)

            # Evaluate all SOLID rules
            rule_results = self._rules_engine.evaluate_all_rules(code, ast_tree)

            # Calculate overall score
            total_score = sum(result["score"] for result in rule_results.values())
            overall_score = total_score / len(rule_results) if rule_results else 0.0

            # Collect all violations and recommendations
            all_violations = []
            all_recommendations = []

            for rule_name, result in rule_results.items():
                for violation in result["violations"]:
                    all_violations.append(f"[{rule_name.upper()}] {violation}")
                for rec in result["recommendations"]:
                    all_recommendations.append(f"[{rule_name.upper()}] {rec}")

            # Update metrics
            self._metrics["solid_score"] = overall_score
            self._metrics["violations_count"] = len(all_violations)

            return AnalysisResult(
                score=overall_score,
                issues=all_violations,
                recommendations=all_recommendations,
                metadata={
                    "analyzer": self._name,
                    "rule_scores": {
                        rule: result["score"] for rule, result in rule_results.items()
                    },
                    "analysis_type": "solid_compliance",
                },
                timestamp=datetime.now(),
            )

        except SyntaxError as e:
            return AnalysisResult(
                score=0.0,
                issues=[f"Syntax error: {str(e)}"],
                recommendations=["Fix syntax errors before SOLID analysis"],
                metadata={"analyzer": self._name, "error": "syntax_error"},
                timestamp=datetime.now(),
            )

    async def analyze_solid_compliance(self, code: str) -> AnalysisResult:
        """Interface implementation for SOLID compliance analysis"""
        return await self.analyze(code, {})


# Factory for creating SOLID analyzer (Dependency Injection)
class SOLIDAnalyzerFactory:
    """Factory for creating SOLID analyzers with proper dependency injection"""

    @staticmethod
    def create() -> ISOLIDAnalyzer:
        """Create a SOLID analyzer with all dependencies"""
        rules_engine = SOLIDRulesEngine()
        return SOLIDAnalyzer(rules_engine)
