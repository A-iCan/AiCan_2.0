"""Production-level code improver with quality gates and validation"""
import warnings

import ast
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from .production_code_agent import (
    ProductionCodeAgent,
    SecurityIssue,
    PerformanceIssue,
)

logger = logging.getLogger(__name__)

warnings.warn(
    (
        "aican.agents.production_improver is consolidated into "
        "ProductionEngineeringAgent "
        "(aican.agents.production.engineering_agent)."
    ),
    DeprecationWarning,
    stacklevel=2,
)


@dataclass
class QualityMetrics:
    """Comprehensive quality metrics"""
    overall_score: float
    security_score: float
    documentation_score: float
    performance_score: float
    maintainability_score: float
    syntax_valid: bool
    critical_issues: int
    high_issues: int
    medium_issues: int
    
    def needs_improvement(self, threshold: float = 0.7) -> bool:
        """Check if code needs improvement"""
        return (
            self.overall_score < threshold
            or self.critical_issues > 0
            or not self.syntax_valid
        )
    
    def is_better_than(self, other: 'QualityMetrics') -> bool:
        """Check if these metrics are better than another set"""
        if not self.syntax_valid:
            return False  # Broken code is never better
        if not other.syntax_valid:
            return True   # Fixed code is always better
        
        # Must have fewer critical issues
        if self.critical_issues > other.critical_issues:
            return False
        
        # Overall score must improve
        return self.overall_score > other.overall_score


@dataclass
class ImprovementResult:
    """Result of code improvement attempt"""
    success: bool
    improved_code: str
    original_metrics: QualityMetrics
    improved_metrics: QualityMetrics
    fixes_applied: List[str]
    improvements_made: List[str]
    error_message: Optional[str] = None
    
    def quality_improved(self) -> bool:
        """Check if quality actually improved"""
        return self.success and self.improved_metrics.is_better_than(
            self.original_metrics
        )


class ProductionCodeImprover:
    """Production-level code improver with comprehensive quality gates"""
    
    def __init__(self):
        self.code_agent = ProductionCodeAgent()
        self.quality_threshold = 0.7
        self.min_improvement_delta = 0.05
        
    async def improve_code_with_quality_gates(
        self, code: str, file_path: str
    ) -> ImprovementResult:
        """Improve code with comprehensive quality validation"""
        
        # Step 1: Validate input
        if not code or not code.strip():
            return ImprovementResult(
                success=False,
                improved_code=code,
                original_metrics=self._empty_metrics(),
                improved_metrics=self._empty_metrics(),
                fixes_applied=[],
                improvements_made=[],
                error_message="Empty code provided"
            )
        
        # Step 2: Calculate original metrics
        try:
            original_metrics = await self._calculate_comprehensive_metrics(
                code, file_path
            )
        except Exception as e:
            return ImprovementResult(
                success=False,
                improved_code=code,
                original_metrics=self._empty_metrics(),
                improved_metrics=self._empty_metrics(),
                fixes_applied=[],
                improvements_made=[],
                error_message=f"Failed to analyze original code: {e}"
            )
        
        # Step 3: Determine improvement strategy
        improvement_plan = self._create_improvement_plan(
            original_metrics, code
        )
        
        if not improvement_plan:
            return ImprovementResult(
                success=True,
                improved_code=code,
                original_metrics=original_metrics,
                improved_metrics=original_metrics,
                fixes_applied=[],
                improvements_made=[
                    "No improvements needed - code already "
                    "meets quality standards"
                ],
                error_message=None
            )
        
        # Step 4: Apply improvements incrementally
        current_code = code
        all_fixes_applied = []
        all_improvements_made = []
        
        for improvement_type in improvement_plan:
            try:
                if improvement_type == "security":
                    result = await self._apply_security_fixes(current_code)
                    if result["success"]:
                        current_code = result["fixed_code"]
                        all_fixes_applied.extend(
                            result.get("fixes_applied", [])
                        )
                        all_improvements_made.append("Applied security fixes")
                
                elif improvement_type == "documentation":
                    result = await self._apply_documentation_improvements(
                        current_code
                    )
                    if result["success"]:
                        current_code = result["documented_code"]
                        all_improvements_made.append(
                            "Added %d docstrings"
                            % result.get("functions_documented", 0)
                        )
                
                elif improvement_type == "performance":
                    result = await self._apply_performance_improvements(
                        current_code
                    )
                    if result["success"]:
                        current_code = result["improved_code"]
                        all_improvements_made.extend(
                            result.get("improvements", [])
                        )
                
            except Exception as e:
                logger.warning(
                    "Failed to apply %s improvements: %s",
                    improvement_type,
                    e,
                )
                continue
        
        # Step 5: Validate improved code
        try:
            improved_metrics = await self._calculate_comprehensive_metrics(
                current_code, file_path
            )
        except Exception as e:
            return ImprovementResult(
                success=False,
                improved_code=code,
                original_metrics=original_metrics,
                improved_metrics=original_metrics,
                fixes_applied=all_fixes_applied,
                improvements_made=all_improvements_made,
                error_message=f"Failed to analyze improved code: {e}"
            )
        
    # Step 6: Quality gate - only return improvement if it's actually
    # better
        if improved_metrics.is_better_than(original_metrics):
            return ImprovementResult(
                success=True,
                improved_code=current_code,
                original_metrics=original_metrics,
                improved_metrics=improved_metrics,
                fixes_applied=all_fixes_applied,
                improvements_made=all_improvements_made
            )
        else:
            # Improvement didn't help - return original
            return ImprovementResult(
                success=False,
                improved_code=code,
                original_metrics=original_metrics,
                improved_metrics=improved_metrics,
                fixes_applied=all_fixes_applied,
                improvements_made=all_improvements_made,
                error_message="Improvements did not increase code quality"
            )
    
    async def _calculate_comprehensive_metrics(self, code: str, file_path: str) -> QualityMetrics:
        """Calculate comprehensive quality metrics"""
        
        # Check syntax validity
        syntax_valid = True
        try:
            ast.parse(code)
        except SyntaxError:
            syntax_valid = False
        
        if not syntax_valid:
            return QualityMetrics(
                overall_score=0.0,
                security_score=0.0,
                documentation_score=0.0,
                performance_score=0.0,
                maintainability_score=0.0,
                syntax_valid=False,
                critical_issues=1,
                high_issues=0,
                medium_issues=0
            )
        
        # Analyze with production code agent
        analysis = await self.code_agent._analyze_code(code)
        security_issues = await self.code_agent._check_security(code, "python")
        performance_issues = await self.code_agent._check_performance(code, "python")
        
        # Count issues by severity
        critical_issues = len([i for i in security_issues if i.severity == 'critical'])
        high_issues = len([i for i in security_issues if i.severity == 'high']) + \
                     len([i for i in performance_issues if i.severity == 'high'])
        medium_issues = len([i for i in security_issues if i.severity == 'medium'])
        
        # Calculate component scores
        security_score = self._calculate_security_score(security_issues)
        documentation_score = self._calculate_documentation_score(code, analysis)
        performance_score = self._calculate_performance_score(performance_issues, analysis)
        maintainability_score = self._calculate_maintainability_score(analysis)
        
        # Calculate overall score (weighted average)
        overall_score = (
            security_score * 0.35 +
            documentation_score * 0.25 +
            performance_score * 0.20 + 
            maintainability_score * 0.20
        )
        
        return QualityMetrics(
            overall_score=overall_score,
            security_score=security_score,
            documentation_score=documentation_score,
            performance_score=performance_score,
            maintainability_score=maintainability_score,
            syntax_valid=syntax_valid,
            critical_issues=critical_issues,
            high_issues=high_issues,
            medium_issues=medium_issues
        )
    
    def _calculate_security_score(self, issues: List[SecurityIssue]) -> float:
        """Calculate security score from issues"""
        if not issues:
            return 1.0
        
        # Penalize based on severity
        penalty = 0.0
        for issue in issues:
            if issue.severity == 'critical':
                penalty += 0.4
            elif issue.severity == 'high':
                penalty += 0.2
            elif issue.severity == 'medium':
                penalty += 0.1
        
        return max(0.0, 1.0 - penalty)
    
    def _calculate_documentation_score(self, code: str, analysis: Dict[str, Any]) -> float:
        """Calculate documentation score"""
        lines = code.split('\n')
        
        # Count docstrings and comments
        docstring_count = code.count('"""') + code.count("'''")
        comment_count = len([l for l in lines if l.strip().startswith('#')])
        
        # Count functions/classes that need documentation
        total_functions = analysis.get('metrics', {}).get('functions', 0)
        total_classes = analysis.get('metrics', {}).get('classes', 0)
        
        if total_functions + total_classes == 0:
            return 1.0  # No functions/classes to document
        
        # Simple documentation ratio
        documented_ratio = min(1.0, (docstring_count + comment_count * 0.1) / (total_functions + total_classes))
        
        return documented_ratio
    
    def _calculate_performance_score(self, issues: List[PerformanceIssue], analysis: Dict[str, Any]) -> float:
        """Calculate performance score"""
        if not issues:
            return 1.0
        
        # Penalize based on complexity and issues
        complexity = analysis.get('complexity', {}).get('cyclomatic_complexity', 1)
        complexity_penalty = min(0.3, (complexity - 10) * 0.02) if complexity > 10 else 0
        
        issue_penalty = len(issues) * 0.1
        
        return max(0.0, 1.0 - complexity_penalty - issue_penalty)
    
    def _calculate_maintainability_score(self, analysis: Dict[str, Any]) -> float:
        """Calculate maintainability score"""
        complexity = analysis.get('complexity', {}).get('cyclomatic_complexity', 1)
        metrics = analysis.get('metrics', {})
        
        # Penalize high complexity
        complexity_score = max(0.0, 1.0 - (complexity - 10) * 0.05) if complexity > 10 else 1.0
        
        # Factor in code size (very large functions are harder to maintain)
        lines = metrics.get('lines', 0)
        functions = metrics.get('functions', 1)
        avg_function_size = lines / functions if functions > 0 else 0
        
        size_score = max(0.5, 1.0 - (avg_function_size - 20) * 0.01) if avg_function_size > 20 else 1.0
        
        return (complexity_score + size_score) / 2
    
    def _create_improvement_plan(self, metrics: QualityMetrics, code: str) -> List[str]:
        """Create improvement plan based on metrics"""
        plan = []
        
        # Critical security issues always get fixed first
        if metrics.critical_issues > 0:
            plan.append("security")
        
        # Documentation if score is low
        if metrics.documentation_score < 0.6:
            plan.append("documentation")
        
        # Performance if there are issues
        if metrics.performance_score < 0.8:
            plan.append("performance")
        
        return plan
    
    async def _apply_security_fixes(self, code: str) -> Dict[str, Any]:
        """Apply security fixes using production security fixer"""
        # Lazy import to avoid early DeprecationWarning consumption which
        # interferes with tests that assert on first import.
        from .production_security_fixer import (
            fix_security_issues_production,
        )

        return fix_security_issues_production(code)
    
    async def _apply_documentation_improvements(self, code: str) -> Dict[str, Any]:
        """Apply documentation improvements"""
        try:
            result = await self.code_agent._generate_documentation(code)
            return {
                "success": True,
                "documented_code": result["documented_code"],
                "functions_documented": result["functions_documented"]
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _apply_performance_improvements(self, code: str) -> Dict[str, Any]:
        """Apply performance improvements"""
        # For now, just return the original code
        # In production, would implement specific performance optimizations
        return {
            "success": True,
            "improved_code": code,
            "improvements": []
        }
    
    def _empty_metrics(self) -> QualityMetrics:
        """Return empty metrics for error cases"""
        return QualityMetrics(
            overall_score=0.0,
            security_score=0.0,
            documentation_score=0.0,
            performance_score=0.0,
            maintainability_score=0.0,
            syntax_valid=False,
            critical_issues=0,
            high_issues=0,
            medium_issues=0
        )
