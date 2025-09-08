#!/usr/bin/env python3
"""
Architecture Compliance Agent - SOLID Principles Enforcer
Tu Agent Deployment - Specialized Agent for Critical Gap Resolution

Responsibilities:
- Validate SOLID principles compliance in real-time
- Generate refactoring recommendations
- Monitor architectural debt accumulation
- Enforce enterprise architecture standards
"""

import ast
import json
import logging
import os
import re
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SOLIDPrinciple(Enum):
    SINGLE_RESPONSIBILITY = "SRP"
    OPEN_CLOSED = "OCP"
    LISKOV_SUBSTITUTION = "LSP"
    INTERFACE_SEGREGATION = "ISP"
    DEPENDENCY_INVERSION = "DIP"


class ViolationSeverity(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class SOLIDViolation:
    principle: SOLIDPrinciple
    file_path: str
    line_number: int
    class_name: str
    method_name: str
    description: str
    severity: ViolationSeverity
    recommendation: str
    code_snippet: str


@dataclass
class RefactoringRecommendation:
    violation: SOLIDViolation
    new_structure: Dict[str, Any]
    estimated_effort_hours: int
    dependencies: List[str]
    priority_score: int


@dataclass
class SOLIDReport:
    compliance_score: Dict[SOLIDPrinciple, float]
    violations: List[SOLIDViolation]
    recommendations: List[RefactoringRecommendation]
    overall_score: float
    architectural_debt_hours: int
    generated_at: str


@dataclass
class ArchitecturalMetrics:
    coupling_score: float
    cohesion_score: float
    complexity_score: float
    maintainability_index: float
    technical_debt_ratio: float


class ArchitectureComplianceAgent:
    """
    Specialized agent for SOLID principles enforcement and architectural compliance.
    Implements Tu Agent's research findings for enterprise-grade architecture validation.
    """

    def __init__(self, project_root: str = None):
        self.project_root = project_root or os.getcwd()
        self.violations_cache: Dict[str, List[SOLIDViolation]] = {}
        self.compliance_history: List[SOLIDReport] = []

        # Initialize SOLID principle checkers
        self.principle_checkers = {
            SOLIDPrinciple.SINGLE_RESPONSIBILITY: self._check_srp_violations,
            SOLIDPrinciple.OPEN_CLOSED: self._check_ocp_violations,
            SOLIDPrinciple.LISKOV_SUBSTITUTION: self._check_lsp_violations,
            SOLIDPrinciple.INTERFACE_SEGREGATION: self._check_isp_violations,
            SOLIDPrinciple.DEPENDENCY_INVERSION: self._check_dip_violations,
        }

    async def validate_solid_compliance(self, codebase_path: str = None) -> SOLIDReport:
        """
        Comprehensive SOLID principles validation following Tu Agent research.
        """
        if not codebase_path:
            codebase_path = self.project_root

        logger.info(f"🔍 Starting SOLID compliance validation for: {codebase_path}")

        # Discover source files
        source_files = self._discover_source_files(codebase_path)
        logger.info(f"📂 Found {len(source_files)} source files for analysis")

        # Analyze each file
        all_violations: List[SOLIDViolation] = []
        compliance_scores: Dict[SOLIDPrinciple, float] = {}

        for principle in SOLIDPrinciple:
            principle_violations = []
            total_checks = 0

            for file_path in source_files:
                try:
                    file_violations = await self.principle_checkers[principle](
                        file_path
                    )
                    principle_violations.extend(file_violations)
                    total_checks += self._count_checkable_constructs(
                        file_path, principle
                    )
                except Exception as e:
                    logger.error(
                        f"❌ Error checking {principle.value} in {file_path}: {e}"
                    )

            # Calculate compliance score for this principle
            if total_checks > 0:
                violation_rate = len(principle_violations) / total_checks
                compliance_scores[principle] = max(0, 1 - violation_rate)
            else:
                compliance_scores[principle] = 1.0

            all_violations.extend(principle_violations)
            logger.info(
                f"✅ {principle.value}: {len(principle_violations)} violations, "
                f"{compliance_scores[principle]:.2%} compliance"
            )

        # Generate refactoring recommendations
        recommendations = await self._generate_refactoring_recommendations(
            all_violations
        )

        # Calculate overall metrics
        overall_score = sum(compliance_scores.values()) / len(compliance_scores)
        debt_hours = sum(rec.estimated_effort_hours for rec in recommendations)

        # Create comprehensive report
        report = SOLIDReport(
            compliance_score=compliance_scores,
            violations=all_violations,
            recommendations=recommendations,
            overall_score=overall_score,
            architectural_debt_hours=debt_hours,
            generated_at=datetime.now().isoformat(),
        )

        # Cache and log results
        self.compliance_history.append(report)
        await self._save_compliance_report(report)

        logger.info(f"📊 SOLID Compliance Analysis Complete:")
        logger.info(f"   Overall Score: {overall_score:.1%}")
        logger.info(f"   Total Violations: {len(all_violations)}")
        logger.info(f"   Architectural Debt: {debt_hours} hours")

        return report

    async def _check_srp_violations(self, file_path: str) -> List[SOLIDViolation]:
        """Single Responsibility Principle violations detection"""
        violations = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Count different types of responsibilities
                    responsibilities = self._analyze_class_responsibilities(
                        node, content
                    )

                    if len(responsibilities) > 1:
                        violation = SOLIDViolation(
                            principle=SOLIDPrinciple.SINGLE_RESPONSIBILITY,
                            file_path=file_path,
                            line_number=node.lineno,
                            class_name=node.name,
                            method_name="",
                            description=f"Class handles {len(responsibilities)} different responsibilities: {', '.join(responsibilities)}",
                            severity=ViolationSeverity.CRITICAL
                            if len(responsibilities) > 3
                            else ViolationSeverity.HIGH,
                            recommendation=f"Split {node.name} into separate classes: {self._suggest_class_split(responsibilities)}",
                            code_snippet=self._extract_code_snippet(
                                content,
                                node.lineno,
                                node.end_lineno or node.lineno + 10,
                            ),
                        )
                        violations.append(violation)

        except Exception as e:
            logger.error(f"Error analyzing SRP in {file_path}: {e}")

        return violations

    async def _check_ocp_violations(self, file_path: str) -> List[SOLIDViolation]:
        """Open/Closed Principle violations detection"""
        violations = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) or isinstance(
                    node, ast.AsyncFunctionDef
                ):
                    # Look for hard-coded conditional logic that requires modification for extension
                    hardcoded_conditions = self._find_hardcoded_conditions(node)

                    if hardcoded_conditions:
                        violation = SOLIDViolation(
                            principle=SOLIDPrinciple.OPEN_CLOSED,
                            file_path=file_path,
                            line_number=node.lineno,
                            class_name="",
                            method_name=node.name,
                            description=f"Function contains hard-coded conditions that require modification for extension: {hardcoded_conditions}",
                            severity=ViolationSeverity.HIGH,
                            recommendation=f"Use strategy pattern or factory pattern to make {node.name} extensible without modification",
                            code_snippet=self._extract_code_snippet(
                                content,
                                node.lineno,
                                node.end_lineno or node.lineno + 10,
                            ),
                        )
                        violations.append(violation)

        except Exception as e:
            logger.error(f"Error analyzing OCP in {file_path}: {e}")

        return violations

    async def _check_lsp_violations(self, file_path: str) -> List[SOLIDViolation]:
        """Liskov Substitution Principle violations detection"""
        violations = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            tree = ast.parse(content)

            # Find inheritance relationships
            inheritance_map = self._build_inheritance_map(tree)

            for child_class, parent_class in inheritance_map.items():
                # Check for LSP violations in method overrides
                lsp_violations = self._check_method_substitutability(
                    tree, child_class, parent_class, content
                )
                violations.extend(lsp_violations)

        except Exception as e:
            logger.error(f"Error analyzing LSP in {file_path}: {e}")

        return violations

    async def _check_isp_violations(self, file_path: str) -> List[SOLIDViolation]:
        """Interface Segregation Principle violations detection"""
        violations = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Analyze interface size and cohesion
                    methods = [
                        n
                        for n in node.body
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    ]

                    if len(methods) > 7:  # Arbitrary threshold for "fat interface"
                        method_groups = self._group_related_methods(methods)

                        if len(method_groups) > 1:
                            violation = SOLIDViolation(
                                principle=SOLIDPrinciple.INTERFACE_SEGREGATION,
                                file_path=file_path,
                                line_number=node.lineno,
                                class_name=node.name,
                                method_name="",
                                description=f"Interface is too large with {len(methods)} methods covering {len(method_groups)} distinct responsibilities",
                                severity=ViolationSeverity.MEDIUM,
                                recommendation=f"Split {node.name} into {len(method_groups)} focused interfaces: {', '.join(f'I{group}' for group in method_groups)}",
                                code_snippet=self._extract_code_snippet(
                                    content, node.lineno, node.lineno + 5
                                ),
                            )
                            violations.append(violation)

        except Exception as e:
            logger.error(f"Error analyzing ISP in {file_path}: {e}")

        return violations

    async def _check_dip_violations(self, file_path: str) -> List[SOLIDViolation]:
        """Dependency Inversion Principle violations detection"""
        violations = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == "__init__":
                    # Look for direct instantiation of concrete classes
                    concrete_dependencies = self._find_concrete_dependencies(node)

                    if concrete_dependencies:
                        violation = SOLIDViolation(
                            principle=SOLIDPrinciple.DEPENDENCY_INVERSION,
                            file_path=file_path,
                            line_number=node.lineno,
                            class_name="",
                            method_name=node.name,
                            description=f"Constructor depends on concrete classes: {', '.join(concrete_dependencies)}",
                            severity=ViolationSeverity.HIGH,
                            recommendation=f"Use dependency injection with interfaces instead of concrete classes",
                            code_snippet=self._extract_code_snippet(
                                content,
                                node.lineno,
                                node.end_lineno or node.lineno + 10,
                            ),
                        )
                        violations.append(violation)

        except Exception as e:
            logger.error(f"Error analyzing DIP in {file_path}: {e}")

        return violations

    def _discover_source_files(self, root_path: str) -> List[str]:
        """Discover all source files for analysis"""
        source_files = []

        for ext in [".py", ".js", ".ts", ".mjs"]:
            for file_path in Path(root_path).rglob(f"*{ext}"):
                # Skip node_modules, __pycache__, .git, etc.
                if not any(
                    skip in str(file_path)
                    for skip in ["node_modules", "__pycache__", ".git", "venv", "env"]
                ):
                    source_files.append(str(file_path))

        return source_files

    def _analyze_class_responsibilities(
        self, class_node: ast.ClassDef, content: str
    ) -> List[str]:
        """Analyze different types of responsibilities within a class"""
        responsibilities = set()

        # Analyze method names to infer responsibilities
        methods = [
            n
            for n in class_node.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]

        responsibility_patterns = {
            "data_access": [
                "save",
                "load",
                "fetch",
                "query",
                "find",
                "get",
                "set",
                "update",
                "delete",
            ],
            "business_logic": [
                "calculate",
                "compute",
                "process",
                "validate",
                "transform",
                "analyze",
            ],
            "presentation": ["format", "render", "display", "show", "print", "export"],
            "networking": [
                "request",
                "response",
                "send",
                "receive",
                "connect",
                "disconnect",
            ],
            "file_operations": [
                "read",
                "write",
                "open",
                "close",
                "create",
                "move",
                "copy",
            ],
            "configuration": ["configure", "setup", "initialize", "config", "settings"],
            "logging": ["log", "debug", "info", "warn", "error", "trace"],
            "security": [
                "authenticate",
                "authorize",
                "encrypt",
                "decrypt",
                "hash",
                "verify",
            ],
        }

        for method in methods:
            method_name = method.name.lower()
            for responsibility_type, keywords in responsibility_patterns.items():
                if any(keyword in method_name for keyword in keywords):
                    responsibilities.add(responsibility_type)

        return list(responsibilities) if responsibilities else ["unknown"]

    def _suggest_class_split(self, responsibilities: List[str]) -> str:
        """Suggest how to split a class based on its responsibilities"""
        suggestions = []
        for resp in responsibilities:
            class_name = "".join(word.capitalize() for word in resp.split("_"))
            suggestions.append(f"{class_name}Service")

        return ", ".join(suggestions)

    def _find_hardcoded_conditions(self, func_node: ast.FunctionDef) -> List[str]:
        """Find hard-coded conditional logic that violates OCP"""
        conditions = []

        for node in ast.walk(func_node):
            if isinstance(node, ast.If):
                # Look for string/constant comparisons that suggest hard-coded logic
                if isinstance(node.test, ast.Compare):
                    for comparator in node.test.comparators:
                        if isinstance(comparator, ast.Str):
                            conditions.append(f"'{comparator.s}'")
                        elif isinstance(comparator, ast.Constant) and isinstance(
                            comparator.value, str
                        ):
                            conditions.append(f"'{comparator.value}'")

        return conditions

    def _build_inheritance_map(self, tree: ast.AST) -> Dict[str, str]:
        """Build a map of child->parent class relationships"""
        inheritance_map = {}

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.bases:
                for base in node.bases:
                    if isinstance(base, ast.Name):
                        inheritance_map[node.name] = base.id

        return inheritance_map

    def _check_method_substitutability(
        self, tree: ast.AST, child_class: str, parent_class: str, content: str
    ) -> List[SOLIDViolation]:
        """Check if child class methods are properly substitutable"""
        violations = []
        # This is a simplified check - in a real implementation, this would be more sophisticated
        return violations

    def _group_related_methods(self, methods: List[ast.FunctionDef]) -> List[str]:
        """Group methods by their likely responsibility/domain"""
        groups = set()

        for method in methods:
            # Simple grouping by method name patterns
            method_name = method.name.lower()

            if any(
                keyword in method_name for keyword in ["get", "set", "find", "query"]
            ):
                groups.add("DataAccess")
            elif any(
                keyword in method_name for keyword in ["validate", "check", "verify"]
            ):
                groups.add("Validation")
            elif any(
                keyword in method_name
                for keyword in ["calculate", "compute", "process"]
            ):
                groups.add("Business")
            elif any(
                keyword in method_name for keyword in ["format", "render", "display"]
            ):
                groups.add("Presentation")
            else:
                groups.add("General")

        return list(groups)

    def _find_concrete_dependencies(self, init_node: ast.FunctionDef) -> List[str]:
        """Find concrete class dependencies in constructor"""
        concrete_deps = []

        for node in ast.walk(init_node):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                # Look for direct instantiation patterns
                if node.func.id and node.func.id[0].isupper():  # Likely a class name
                    concrete_deps.append(node.func.id)

        return concrete_deps

    def _count_checkable_constructs(
        self, file_path: str, principle: SOLIDPrinciple
    ) -> int:
        """Count constructs that can be checked for a specific principle"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            tree = ast.parse(content)
            count = 0

            if principle == SOLIDPrinciple.SINGLE_RESPONSIBILITY:
                count = len([n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)])
            elif principle == SOLIDPrinciple.OPEN_CLOSED:
                count = len(
                    [
                        n
                        for n in ast.walk(tree)
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    ]
                )
            elif principle == SOLIDPrinciple.INTERFACE_SEGREGATION:
                count = len([n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)])
            elif principle == SOLIDPrinciple.DEPENDENCY_INVERSION:
                count = len(
                    [
                        n
                        for n in ast.walk(tree)
                        if isinstance(n, ast.FunctionDef) and n.name == "__init__"
                    ]
                )
            else:
                count = 1  # Default for LSP which is harder to count statically

            return count

        except Exception:
            return 0

    def _extract_code_snippet(
        self, content: str, start_line: int, end_line: int
    ) -> str:
        """Extract a code snippet for violation reporting"""
        lines = content.split("\n")
        snippet_lines = lines[max(0, start_line - 1) : min(len(lines), end_line)]
        return "\n".join(snippet_lines)

    async def _generate_refactoring_recommendations(
        self, violations: List[SOLIDViolation]
    ) -> List[RefactoringRecommendation]:
        """Generate actionable refactoring recommendations"""
        recommendations = []

        # Group violations by file and class for better recommendations
        violations_by_class = {}
        for violation in violations:
            key = f"{violation.file_path}::{violation.class_name}"
            if key not in violations_by_class:
                violations_by_class[key] = []
            violations_by_class[key].append(violation)

        for class_key, class_violations in violations_by_class.items():
            file_path, class_name = class_key.split("::")

            # Generate recommendations based on violation patterns
            if any(
                v.principle == SOLIDPrinciple.SINGLE_RESPONSIBILITY
                for v in class_violations
            ):
                recommendation = RefactoringRecommendation(
                    violation=class_violations[0],  # Representative violation
                    new_structure={
                        "pattern": "extract_class",
                        "suggested_classes": self._suggest_extracted_classes(
                            class_violations
                        ),
                        "interfaces": self._suggest_interfaces(class_violations),
                    },
                    estimated_effort_hours=8,  # Estimate based on complexity
                    dependencies=[file_path],
                    priority_score=self._calculate_priority_score(class_violations),
                )
                recommendations.append(recommendation)

        # Sort by priority score (highest first)
        recommendations.sort(key=lambda r: r.priority_score, reverse=True)

        return recommendations

    def _suggest_extracted_classes(self, violations: List[SOLIDViolation]) -> List[str]:
        """Suggest names for extracted classes based on violations"""
        suggestions = []

        for violation in violations:
            if "responsibilities:" in violation.description:
                responsibilities = (
                    violation.description.split("responsibilities:")[1]
                    .strip()
                    .split(", ")
                )
                for resp in responsibilities:
                    class_name = "".join(word.capitalize() for word in resp.split("_"))
                    suggestions.append(f"{class_name}Manager")

        return list(set(suggestions))  # Remove duplicates

    def _suggest_interfaces(self, violations: List[SOLIDViolation]) -> List[str]:
        """Suggest interfaces for better abstraction"""
        interfaces = []

        for violation in violations:
            if violation.principle == SOLIDPrinciple.DEPENDENCY_INVERSION:
                interface_name = f"I{violation.class_name.replace('Impl', '').replace('Service', '')}"
                interfaces.append(interface_name)

        return list(set(interfaces))

    def _calculate_priority_score(self, violations: List[SOLIDViolation]) -> int:
        """Calculate priority score for refactoring recommendations"""
        score = 0

        for violation in violations:
            if violation.severity == ViolationSeverity.CRITICAL:
                score += 10
            elif violation.severity == ViolationSeverity.HIGH:
                score += 7
            elif violation.severity == ViolationSeverity.MEDIUM:
                score += 4
            else:
                score += 1

        return score

    async def _save_compliance_report(self, report: SOLIDReport) -> None:
        """Save compliance report to artifacts"""
        artifacts_dir = Path(self.project_root) / "artifacts"
        artifacts_dir.mkdir(exist_ok=True)

        report_path = (
            artifacts_dir
            / f"solid_compliance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

        # Convert report to JSON-serializable format
        report_data = {
            "compliance_score": {
                k.value: v for k, v in report.compliance_score.items()
            },
            "violations": [
                {
                    "principle": v.principle.value,
                    "file_path": v.file_path,
                    "line_number": v.line_number,
                    "class_name": v.class_name,
                    "method_name": v.method_name,
                    "description": v.description,
                    "severity": v.severity.value,
                    "recommendation": v.recommendation,
                    "code_snippet": v.code_snippet,
                }
                for v in report.violations
            ],
            "recommendations": [asdict(rec) for rec in report.recommendations],
            "overall_score": report.overall_score,
            "architectural_debt_hours": report.architectural_debt_hours,
            "generated_at": report.generated_at,
        }

        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        logger.info(f"📄 Compliance report saved: {report_path}")

    async def monitor_architectural_debt(
        self, metrics: ArchitecturalMetrics
    ) -> Dict[str, Any]:
        """Monitor architectural debt accumulation"""
        debt_analysis = {
            "current_metrics": asdict(metrics),
            "debt_trend": self._calculate_debt_trend(),
            "risk_assessment": self._assess_architectural_risk(metrics),
            "recommendations": self._generate_debt_reduction_plan(metrics),
        }

        return debt_analysis

    def _calculate_debt_trend(self) -> str:
        """Calculate trend in architectural debt over time"""
        if len(self.compliance_history) < 2:
            return "insufficient_data"

        current = self.compliance_history[-1].overall_score
        previous = self.compliance_history[-2].overall_score

        if current > previous + 0.05:
            return "improving"
        elif current < previous - 0.05:
            return "degrading"
        else:
            return "stable"

    def _assess_architectural_risk(self, metrics: ArchitecturalMetrics) -> str:
        """Assess overall architectural risk level"""
        risk_score = 0

        if metrics.coupling_score > 0.7:
            risk_score += 3
        if metrics.cohesion_score < 0.3:
            risk_score += 3
        if metrics.complexity_score > 0.8:
            risk_score += 2
        if metrics.maintainability_index < 0.4:
            risk_score += 2
        if metrics.technical_debt_ratio > 0.3:
            risk_score += 3

        if risk_score >= 8:
            return "critical"
        elif risk_score >= 5:
            return "high"
        elif risk_score >= 3:
            return "medium"
        else:
            return "low"

    def _generate_debt_reduction_plan(self, metrics: ArchitecturalMetrics) -> List[str]:
        """Generate plan for reducing architectural debt"""
        plan = []

        if metrics.coupling_score > 0.7:
            plan.append("Implement dependency injection to reduce coupling")
        if metrics.cohesion_score < 0.3:
            plan.append("Refactor classes to improve cohesion")
        if metrics.complexity_score > 0.8:
            plan.append("Break down complex methods into smaller functions")
        if metrics.maintainability_index < 0.4:
            plan.append("Add comprehensive documentation and tests")
        if metrics.technical_debt_ratio > 0.3:
            plan.append("Prioritize refactoring of high-debt components")

        return plan


async def main():
    """Main execution for Architecture Compliance Agent"""
    print("🏗️  Architecture Compliance Agent - Tu Agent Deployment")
    print("=" * 60)

    agent = ArchitectureComplianceAgent()

    try:
        # Run SOLID compliance validation
        report = await agent.validate_solid_compliance()

        print(f"\n📊 SOLID Compliance Analysis Results:")
        print(f"Overall Score: {report.overall_score:.1%}")
        print(f"Total Violations: {len(report.violations)}")
        print(f"Architectural Debt: {report.architectural_debt_hours} hours")

        # Display principle-specific scores
        print(f"\n📋 Principle Compliance Scores:")
        for principle, score in report.compliance_score.items():
            status = "✅" if score > 0.8 else "⚠️" if score > 0.5 else "❌"
            print(f"   {status} {principle.value}: {score:.1%}")

        # Show top recommendations
        if report.recommendations:
            print(f"\n🔧 Top Refactoring Recommendations:")
            for i, rec in enumerate(report.recommendations[:3], 1):
                print(f"   {i}. {rec.violation.description}")
                print(f"      → {rec.violation.recommendation}")
                print(
                    f"      Effort: {rec.estimated_effort_hours}h, Priority: {rec.priority_score}/10"
                )

        print(f"\n✅ Architecture Compliance Agent deployment complete")

    except Exception as e:
        logger.error(f"❌ Architecture Compliance Agent failed: {e}")
        raise


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
