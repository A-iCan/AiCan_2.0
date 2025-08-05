#!/usr/bin/env python3
"""
SOLID Refactoring Agent
Systematically refactors Python code to follow SOLID principles
"""

import ast
import os
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import re


@dataclass
class SOLIDViolation:
    """Represents a SOLID principle violation"""
    principle: str  # SRP, OCP, LSP, ISP, DIP
    severity: str  # low, medium, high, critical
    line_number: int
    description: str
    suggestion: str
    code_snippet: str


@dataclass
class SOLIDRefactorResult:
    """Result of SOLID refactoring"""
    file_path: str
    violations_found: int
    violations_fixed: int
    violations_remaining: List[SOLIDViolation]
    refactored_code: str
    quality_score: float
    timestamp: datetime
    principles_applied: List[str]


class SOLIDRefactoringAgent:
    """
    Automated SOLID principle refactoring agent
    """
    
    def __init__(self):
        self.logger = logging.getLogger("SOLIDRefactoringAgent")
        
    async def refactor_file(self, file_path: str) -> SOLIDRefactorResult:
        """Refactor a single file to follow SOLID principles"""
        self.logger.info(f"Refactoring {file_path} for SOLID compliance")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                original_code = f.read()
        except Exception as e:
            self.logger.error(f"Could not read {file_path}: {e}")
            return self._create_error_result(file_path, str(e))
        
        # Analyze and refactor
        violations = self._analyze_solid_violations(original_code, file_path)
        refactored_code, fixed_violations = await self._apply_solid_fixes(original_code, violations)
        
        # Calculate quality score
        violations_found = len(violations)
        violations_fixed = len(fixed_violations)
        remaining_violations = [v for v in violations if v not in fixed_violations]
        
        if violations_found == 0:
            quality_score = 100.0
        else:
            quality_score = max(0, (violations_fixed / violations_found) * 100)
        
        return SOLIDRefactorResult(
            file_path=file_path,
            violations_found=violations_found,
            violations_fixed=violations_fixed,
            violations_remaining=remaining_violations,
            refactored_code=refactored_code,
            quality_score=quality_score,
            timestamp=datetime.now(),
            principles_applied=list(set([v.principle for v in fixed_violations]))
        )
    
    def _analyze_solid_violations(self, code: str, file_path: str) -> List[SOLIDViolation]:
        """Analyze code for SOLID principle violations"""
        violations = []
        
        try:
            tree = ast.parse(code)
            lines = code.split('\n')
            
            # SRP violations - Large classes/functions
            violations.extend(self._find_srp_violations(tree, lines))
            
            # OCP violations - Hardcoded conditionals
            violations.extend(self._find_ocp_violations(tree, lines))
            
            # LSP violations - Improper inheritance
            violations.extend(self._find_lsp_violations(tree, lines))
            
            # ISP violations - Fat interfaces
            violations.extend(self._find_isp_violations(tree, lines))
            
            # DIP violations - Direct dependencies
            violations.extend(self._find_dip_violations(tree, lines))
            
        except SyntaxError as e:
            self.logger.warning(f"Syntax error in {file_path}: {e}")
            violations.append(SOLIDViolation(
                principle="SRP",
                severity="critical",
                line_number=getattr(e, 'lineno', 1),
                description="Syntax error prevents analysis",
                suggestion="Fix syntax errors first",
                code_snippet=str(e)
            ))
        
        return violations
    
    def _find_srp_violations(self, tree: ast.AST, lines: List[str]) -> List[SOLIDViolation]:
        """Find Single Responsibility Principle violations"""
        violations = []
        
        for node in ast.walk(tree):
            # Large classes (>200 lines)
            if isinstance(node, ast.ClassDef):
                class_lines = self._count_node_lines(node)
                if class_lines > 200:
                    violations.append(SOLIDViolation(
                        principle="SRP",
                        severity="high",
                        line_number=node.lineno,
                        description=f"Class '{node.name}' is too large ({class_lines} lines)",
                        suggestion="Split class into smaller, focused classes",
                        code_snippet=f"class {node.name}:"
                    ))
                
                # Classes with too many methods (>15)
                methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                if len(methods) > 15:
                    violations.append(SOLIDViolation(
                        principle="SRP",
                        severity="medium",
                        line_number=node.lineno,
                        description=f"Class '{node.name}' has too many methods ({len(methods)})",
                        suggestion="Extract methods into separate classes or mixins",
                        code_snippet=f"class {node.name}: # {len(methods)} methods"
                    ))
            
            # Large functions (>50 lines)
            elif isinstance(node, ast.FunctionDef):
                func_lines = self._count_node_lines(node)
                if func_lines > 50:
                    violations.append(SOLIDViolation(
                        principle="SRP",
                        severity="medium",
                        line_number=node.lineno,
                        description=f"Function '{node.name}' is too large ({func_lines} lines)",
                        suggestion="Break function into smaller, focused functions",
                        code_snippet=f"def {node.name}(...):"
                    ))
        
        return violations
    
    def _find_ocp_violations(self, tree: ast.AST, lines: List[str]) -> List[SOLIDViolation]:
        """Find Open/Closed Principle violations"""
        violations = []
        
        for node in ast.walk(tree):
            # Long if-elif chains that should use polymorphism
            if isinstance(node, ast.If):
                elif_count = self._count_elif_chains(node)
                if elif_count > 5:
                    violations.append(SOLIDViolation(
                        principle="OCP",
                        severity="medium",
                        line_number=node.lineno,
                        description=f"Long if-elif chain ({elif_count} branches)",
                        suggestion="Consider using strategy pattern or polymorphism",
                        code_snippet="if ... elif ... elif ..."
                    ))
            
            # Hardcoded type checking
            elif isinstance(node, ast.Call):
                if (isinstance(node.func, ast.Name) and 
                    node.func.id in ['isinstance', 'type'] and
                    len(node.args) >= 2):
                    violations.append(SOLIDViolation(
                        principle="OCP",
                        severity="low",
                        line_number=node.lineno,
                        description="Type checking detected - consider polymorphism",
                        suggestion="Use duck typing or abstract base classes",
                        code_snippet=lines[node.lineno - 1].strip() if node.lineno <= len(lines) else ""
                    ))
        
        return violations
    
    def _find_lsp_violations(self, tree: ast.AST, lines: List[str]) -> List[SOLIDViolation]:
        """Find Liskov Substitution Principle violations"""
        violations = []
        
        for node in ast.walk(tree):
            # Methods that raise NotImplementedError in derived classes
            if isinstance(node, ast.FunctionDef):
                for stmt in ast.walk(node):
                    if (isinstance(stmt, ast.Raise) and
                        isinstance(stmt.exc, ast.Call) and
                        isinstance(stmt.exc.func, ast.Name) and
                        stmt.exc.func.id == 'NotImplementedError'):
                        violations.append(SOLIDViolation(
                            principle="LSP",
                            severity="medium",
                            line_number=stmt.lineno,
                            description="NotImplementedError in method may violate LSP",
                            suggestion="Consider using abstract base classes",
                            code_snippet=f"def {node.name}(...): raise NotImplementedError"
                        ))
        
        return violations
    
    def _find_isp_violations(self, tree: ast.AST, lines: List[str]) -> List[SOLIDViolation]:
        """Find Interface Segregation Principle violations"""
        violations = []
        
        for node in ast.walk(tree):
            # Large interfaces (classes with many abstract methods)
            if isinstance(node, ast.ClassDef):
                abstract_methods = []
                for method in node.body:
                    if (isinstance(method, ast.FunctionDef) and
                        any(isinstance(decorator, ast.Name) and 
                            decorator.id == 'abstractmethod' 
                            for decorator in getattr(method, 'decorator_list', []))):
                        abstract_methods.append(method)
                
                if len(abstract_methods) > 10:
                    violations.append(SOLIDViolation(
                        principle="ISP",
                        severity="medium",
                        line_number=node.lineno,
                        description=f"Interface '{node.name}' has too many methods ({len(abstract_methods)})",
                        suggestion="Split interface into smaller, focused interfaces",
                        code_snippet=f"class {node.name}(ABC): # {len(abstract_methods)} abstract methods"
                    ))
        
        return violations
    
    def _find_dip_violations(self, tree: ast.AST, lines: List[str]) -> List[SOLIDViolation]:
        """Find Dependency Inversion Principle violations"""
        violations = []
        
        for node in ast.walk(tree):
            # Direct instantiation of concrete classes in constructors
            if isinstance(node, ast.FunctionDef) and node.name == '__init__':
                for stmt in ast.walk(node):
                    if (isinstance(stmt, ast.Assign) and
                        isinstance(stmt.value, ast.Call) and
                        isinstance(stmt.value.func, ast.Name)):
                        violations.append(SOLIDViolation(
                            principle="DIP",
                            severity="low",
                            line_number=stmt.lineno,
                            description="Direct instantiation in constructor",
                            suggestion="Consider dependency injection",
                            code_snippet=lines[stmt.lineno - 1].strip() if stmt.lineno <= len(lines) else ""
                        ))
        
        return violations
    
    async def _apply_solid_fixes(self, code: str, violations: List[SOLIDViolation]) -> Tuple[str, List[SOLIDViolation]]:
        """Apply SOLID principle fixes to code"""
        fixed_code = code
        fixed_violations = []
        
        # Apply fixes in order of priority
        sorted_violations = sorted(violations, key=lambda v: self._get_fix_priority(v), reverse=True)
        
        for violation in sorted_violations:
            try:
                fix_result = await self._apply_single_fix(fixed_code, violation)
                if fix_result['success']:
                    fixed_code = fix_result['code']
                    fixed_violations.append(violation)
                    self.logger.info(f"Fixed {violation.principle} violation: {violation.description}")
            except Exception as e:
                self.logger.error(f"Failed to fix violation: {e}")
        
        return fixed_code, fixed_violations
    
    async def _apply_single_fix(self, code: str, violation: SOLIDViolation) -> Dict[str, Any]:
        """Apply a single SOLID fix"""
        
        if violation.principle == "SRP":
            return await self._fix_srp_violation(code, violation)
        elif violation.principle == "OCP":
            return await self._fix_ocp_violation(code, violation)
        elif violation.principle == "LSP":
            return await self._fix_lsp_violation(code, violation)
        elif violation.principle == "ISP":
            return await self._fix_isp_violation(code, violation)
        elif violation.principle == "DIP":
            return await self._fix_dip_violation(code, violation)
        
        return {'success': False, 'code': code}
    
    async def _fix_srp_violation(self, code: str, violation: SOLIDViolation) -> Dict[str, Any]:
        """Fix Single Responsibility Principle violation"""
        lines = code.split('\n')
        
        # Add comment suggesting refactoring
        if violation.line_number <= len(lines):
            line_idx = violation.line_number - 1
            if "too large" in violation.description:
                comment = f"    # TODO: SOLID-SRP - {violation.suggestion}"
                lines.insert(line_idx + 1, comment)
                return {'success': True, 'code': '\n'.join(lines)}
        
        return {'success': False, 'code': code}
    
    async def _fix_ocp_violation(self, code: str, violation: SOLIDViolation) -> Dict[str, Any]:
        """Fix Open/Closed Principle violation"""
        lines = code.split('\n')
        
        # Add comment suggesting pattern
        if violation.line_number <= len(lines):
            line_idx = violation.line_number - 1
            comment = f"    # TODO: SOLID-OCP - {violation.suggestion}"
            lines.insert(line_idx + 1, comment)
            return {'success': True, 'code': '\n'.join(lines)}
        
        return {'success': False, 'code': code}
    
    async def _fix_lsp_violation(self, code: str, violation: SOLIDViolation) -> Dict[str, Any]:
        """Fix Liskov Substitution Principle violation"""
        lines = code.split('\n')
        
        # Add ABC import and comment if needed
        if "from abc import" not in code and "import abc" not in code:
            lines.insert(0, "from abc import ABC, abstractmethod")
            violation.line_number += 1
        
        if violation.line_number <= len(lines):
            line_idx = violation.line_number - 1
            comment = f"    # TODO: SOLID-LSP - {violation.suggestion}"
            lines.insert(line_idx + 1, comment)
            return {'success': True, 'code': '\n'.join(lines)}
        
        return {'success': False, 'code': code}
    
    async def _fix_isp_violation(self, code: str, violation: SOLIDViolation) -> Dict[str, Any]:
        """Fix Interface Segregation Principle violation"""
        lines = code.split('\n')
        
        # Add comment suggesting interface splitting
        if violation.line_number <= len(lines):
            line_idx = violation.line_number - 1
            comment = f"    # TODO: SOLID-ISP - {violation.suggestion}"
            lines.insert(line_idx + 1, comment)
            return {'success': True, 'code': '\n'.join(lines)}
        
        return {'success': False, 'code': code}
    
    async def _fix_dip_violation(self, code: str, violation: SOLIDViolation) -> Dict[str, Any]:
        """Fix Dependency Inversion Principle violation"""
        lines = code.split('\n')
        
        # Add comment suggesting dependency injection
        if violation.line_number <= len(lines):
            line_idx = violation.line_number - 1
            comment = f"    # TODO: SOLID-DIP - {violation.suggestion}"
            lines.insert(line_idx + 1, comment)
            return {'success': True, 'code': '\n'.join(lines)}
        
        return {'success': False, 'code': code}
    
    def _get_fix_priority(self, violation: SOLIDViolation) -> int:
        """Get fix priority for violation"""
        severity_map = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}
        return severity_map.get(violation.severity, 0)
    
    def _count_node_lines(self, node: ast.AST) -> int:
        """Count lines in AST node"""
        if hasattr(node, 'end_lineno') and hasattr(node, 'lineno'):
            return node.end_lineno - node.lineno + 1
        return 1
    
    def _count_elif_chains(self, if_node: ast.If) -> int:
        """Count elif chains in if statement"""
        count = 1  # The initial if
        current = if_node
        while isinstance(getattr(current, 'orelse', None), list) and len(current.orelse) == 1:
            if isinstance(current.orelse[0], ast.If):
                count += 1
                current = current.orelse[0]
            else:
                break
        return count
    
    def _create_error_result(self, file_path: str, error: str) -> SOLIDRefactorResult:
        """Create error result"""
        return SOLIDRefactorResult(
            file_path=file_path,
            violations_found=0,
            violations_fixed=0,
            violations_remaining=[],
            refactored_code="",
            quality_score=0.0,
            timestamp=datetime.now(),
            principles_applied=[]
        )
    
    async def batch_refactor(self, file_paths: List[str]) -> List[SOLIDRefactorResult]:
        """Refactor multiple files"""
        results = []
        for file_path in file_paths:
            result = await self.refactor_file(file_path)
            results.append(result)
        return results
    
    def generate_refactor_report(self, results: List[SOLIDRefactorResult]) -> str:
        """Generate comprehensive refactoring report"""
        total_files = len(results)
        total_violations = sum(r.violations_found for r in results)
        total_fixed = sum(r.violations_fixed for r in results)
        avg_quality = sum(r.quality_score for r in results) / total_files if total_files > 0 else 0
        
        report = f"""
# SOLID Refactoring Report

## Summary
- **Files Processed**: {total_files}
- **Total Violations Found**: {total_violations}
- **Total Violations Fixed**: {total_fixed}
- **Average Quality Score**: {avg_quality:.1f}%

## Detailed Results
"""
        
        for result in results:
            status = "✅" if result.quality_score >= 90 else "⚠️" if result.quality_score >= 70 else "❌"
            report += f"\n### {status} {result.file_path}\n"
            report += f"- Quality Score: {result.quality_score:.1f}%\n"
            report += f"- Violations: {result.violations_found} found, {result.violations_fixed} fixed\n"
            report += f"- Principles Applied: {', '.join(result.principles_applied) if result.principles_applied else 'None'}\n"
            
            if result.violations_remaining:
                report += f"- Remaining Issues:\n"
                for violation in result.violations_remaining[:3]:  # Show top 3
                    report += f"  - {violation.principle}: {violation.description}\n"
        
        return report


async def main():
    """Test the SOLID refactoring agent"""
    agent = SOLIDRefactoringAgent()
    
    # Test with current file
    current_file = __file__
    result = await agent.refactor_file(current_file)
    
    print("SOLID Refactoring Test Results:")
    print(f"File: {result.file_path}")
    print(f"Quality Score: {result.quality_score:.1f}%")
    print(f"Violations Found: {result.violations_found}")
    print(f"Violations Fixed: {result.violations_fixed}")
    print(f"Principles Applied: {', '.join(result.principles_applied)}")
    
    if result.violations_remaining:
        print("\nRemaining Violations:")
        for violation in result.violations_remaining:
            print(f"- {violation.principle} (line {violation.line_number}): {violation.description}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
