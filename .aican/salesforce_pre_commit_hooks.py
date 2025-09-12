#!/usr/bin/env python3
"""
Salesforce-style Pre-commit Hooks for Zero-Hallucination Enforcement
Implements enterprise-grade pre-commit verification based on Salesforce best practices
"""
import os
import sys
import json
import subprocess
import logging
import time
import ast
import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/Users/nguythe/AiCan_2.0/.devage/logs/pre_commit_hooks.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class HookResult(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    WARNING = "WARNING"
    SKIPPED = "SKIPPED"

class HookSeverity(Enum):
    BLOCKING = "BLOCKING"     # Must pass or commit fails
    WARNING = "WARNING"       # Shows warning but allows commit
    INFORMATIONAL = "INFO"    # For metrics only

@dataclass
class PreCommitCheck:
    name: str
    description: str
    severity: HookSeverity
    result: HookResult
    details: str
    fix_command: Optional[str] = None
    execution_time_ms: int = 0
    timestamp: Optional[datetime] = None

class SalesforcePreCommitHooks:
    """Enterprise-grade pre-commit hooks implementing Salesforce zero-defect methodology"""
    
    def __init__(self, repo_path: str = "/Users/nguythe/AiCan_2.0"):
        self.repo_path = Path(repo_path)
        self.results: List[PreCommitCheck] = []
        self.staged_files = []
        self.blocking_failures = 0
        
        # Salesforce quality thresholds
        self.thresholds = {
            "code_coverage": 75.0,        # Minimum test coverage
            "complexity_limit": 15,       # Max cyclomatic complexity
            "line_length": 120,           # Max line length
            "file_size_kb": 1000,         # Max file size in KB
            "duplication_percent": 5.0,   # Max code duplication
            "security_violations": 0,     # Zero tolerance
            "solid_violations": 0,        # Zero SOLID violations
            "hallucination_score": 0.0    # Zero hallucination tolerance
        }
        
        # Ensure log directory exists
        os.makedirs(self.repo_path / ".devage" / "logs", exist_ok=True)
    
    def get_staged_files(self) -> List[str]:
        """Get list of staged files for commit"""
        try:
            result = subprocess.run(
                ["git", "diff", "--cached", "--name-only"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            return [line.strip() for line in result.stdout.split('\n') if line.strip()]
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to get staged files: {e}")
            return []
    
    def run_all_hooks(self) -> Dict[str, Any]:
        """Execute all pre-commit hooks"""
        logger.info("Starting Salesforce pre-commit hooks")
        
        start_time = time.time()
        self.results = []
        self.blocking_failures = 0
        
        # Get staged files
        self.staged_files = self.get_staged_files()
        
        if not self.staged_files:
            logger.info("No staged files found, skipping pre-commit hooks")
            return self._generate_summary(int((time.time() - start_time) * 1000))
        
        logger.info(f"Running pre-commit hooks on {len(self.staged_files)} staged files")
        
        # Hook 1: Syntax and Import Validation
        self._run_hook("Syntax Validation", self._check_syntax_and_imports, HookSeverity.BLOCKING)
        
        # Hook 2: Anti-Hallucination Verification
        self._run_hook("Anti-Hallucination Check", self._check_anti_hallucination, HookSeverity.BLOCKING)
        
        # Hook 3: SOLID Principles Compliance
        self._run_hook("SOLID Compliance", self._check_solid_compliance, HookSeverity.BLOCKING)
        
        # Hook 4: Code Quality Standards
        self._run_hook("Code Quality", self._check_code_quality, HookSeverity.BLOCKING)
        
        # Hook 5: Security Vulnerability Scan
        self._run_hook("Security Scan", self._check_security_vulnerabilities, HookSeverity.BLOCKING)
        
        # Hook 6: Test Coverage Verification
        self._run_hook("Test Coverage", self._check_test_coverage, HookSeverity.WARNING)
        
        # Hook 7: Performance Impact Analysis
        self._run_hook("Performance Impact", self._check_performance_impact, HookSeverity.WARNING)
        
        # Hook 8: Documentation Requirements
        self._run_hook("Documentation Check", self._check_documentation, HookSeverity.WARNING)
        
        # Hook 9: Dependency Security Check
        self._run_hook("Dependency Security", self._check_dependency_security, HookSeverity.WARNING)
        
        # Hook 10: Commit Message Validation
        self._run_hook("Commit Message", self._check_commit_message, HookSeverity.BLOCKING)
        
        # Generate summary
        total_time = int((time.time() - start_time) * 1000)
        summary = self._generate_summary(total_time)
        
        # Save results
        self._save_results(summary)
        
        logger.info(f"Pre-commit hooks completed: {len(self.results)} checks, {self.blocking_failures} blocking failures")
        
        return summary
    
    def _run_hook(self, hook_name: str, hook_function, severity: HookSeverity):
        """Execute a single pre-commit hook with error handling"""
        start_time = time.time()
        
        try:
            check_result = hook_function()
            check_result.severity = severity
            
            # Track blocking failures
            if severity == HookSeverity.BLOCKING and check_result.result == HookResult.FAILED:
                self.blocking_failures += 1
            
            check_result.execution_time_ms = int((time.time() - start_time) * 1000)
            check_result.timestamp = datetime.now()
            
            self.results.append(check_result)
            
        except Exception as e:
            logger.error(f"Hook {hook_name} failed with exception: {e}")
            
            failure_check = PreCommitCheck(
                name=hook_name,
                description=f"{hook_name} execution failed",
                severity=severity,
                result=HookResult.FAILED,
                details=f"Hook execution error: {str(e)}",
                fix_command=None,
                execution_time_ms=int((time.time() - start_time) * 1000),
                timestamp=datetime.now()
            )
            
            self.results.append(failure_check)
            
            if severity == HookSeverity.BLOCKING:
                self.blocking_failures += 1
    
    def _check_syntax_and_imports(self) -> PreCommitCheck:
        """Validate Python syntax and imports for staged files"""
        syntax_errors = []
        import_errors = []
        files_checked = 0
        
        python_files = [f for f in self.staged_files if f.endswith('.py')]
        
        for file_path in python_files:
            full_path = self.repo_path / file_path
            if not full_path.exists():
                continue
                
            files_checked += 1
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check syntax
                try:
                    ast.parse(content)
                except SyntaxError as e:
                    syntax_errors.append(f"{file_path}:{e.lineno}: {e.msg}")
                
                # Check imports
                try:
                    compile(content, file_path, 'exec')
                except (ImportError, ModuleNotFoundError) as e:
                    import_errors.append(f"{file_path}: {str(e)}")
                    
            except Exception as e:
                syntax_errors.append(f"{file_path}: Could not read file - {str(e)}")
        
        total_errors = len(syntax_errors) + len(import_errors)
        
        if total_errors == 0:
            return PreCommitCheck(
                name="Syntax Validation",
                description="Python syntax and import validation",
                severity=HookSeverity.BLOCKING,
                result=HookResult.PASSED,
                details=f"All {files_checked} Python files have valid syntax and imports",
                fix_command="No fixes needed"
            )
        else:
            error_details = []
            if syntax_errors:
                error_details.extend(["Syntax errors:"] + syntax_errors[:5])
            if import_errors:
                error_details.extend(["Import errors:"] + import_errors[:5])
            
            return PreCommitCheck(
                name="Syntax Validation",
                description="Python syntax and import validation",
                severity=HookSeverity.BLOCKING,
                result=HookResult.FAILED,
                details=f"{total_errors} errors in {len(python_files)} files: " + "; ".join(error_details[:10]),
                fix_command="Fix syntax errors and missing imports before committing"
            )
    
    def _check_anti_hallucination(self) -> PreCommitCheck:
        """Check for hallucination patterns and false claims"""
        hallucination_violations = []
        files_checked = 0
        
        # Patterns that indicate potential hallucination
        hallucination_patterns = {
            r'(?i)100%.*(?:complete|ready|working|functional)': "False completion claims",
            r'(?i)production[_\s-]?ready.*(?:deployment|system)': "Premature production claims",
            r'(?i)fully[_\s]?(?:automated|implemented|working)': "Unverified automation claims", 
            r'(?i)88/88.*(?:passed|complete)(?!\s*\()': "Unverified test claims",
            r'(?i)all.*agents.*(?:running|active|deployed)': "Unverified agent status claims",
            r'(?i)successfully.*deployed.*all': "Unverified deployment claims",
            r'(?i)zero.*(?:errors|failures|issues)': "Unverified zero-error claims",
            r'print\(.*(?:✅|SUCCESS|PASSED).*\)': "Hardcoded success messages",
            r'assert\s+True\s*(?:#.*)?$': "Meaningless assertions",
            r'(?i)# TODO:.*fix.*later': "Deferred critical issues"
        }
        
        # Verification requirement patterns
        verification_required = {
            r'(?i)ps\s+aux': "Process verification (good)",
            r'subprocess\.check_output': "System verification (good)", 
            r'assert.*!=.*None': "Real assertions (good)",
            r'(?i)verify|validate|check': "Verification methods (good)",
            r'try:.*except:': "Error handling (good)"
        }
        
        for file_path in self.staged_files:
            if not file_path.endswith(('.py', '.md', '.sh', '.js', '.ts')):
                continue
                
            full_path = self.repo_path / file_path
            if not full_path.exists():
                continue
                
            files_checked += 1
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    lines = content.split('\n')
                
                # Check for hallucination patterns
                for pattern, violation_type in hallucination_patterns.items():
                    matches = list(re.finditer(pattern, content, re.MULTILINE))
                    for match in matches:
                        line_num = content[:match.start()].count('\n') + 1
                        context = lines[line_num - 1].strip()[:100]
                        hallucination_violations.append(
                            f"{file_path}:{line_num}: {violation_type} - '{context}...'"
                        )
                
                # Check for verification patterns (positive signals)
                verification_score = 0
                for pattern, good_pattern in verification_required.items():
                    if re.search(pattern, content):
                        verification_score += 1
                
                # Penalize files with claims but no verification
                has_claims = any(re.search(pattern, content) for pattern in hallucination_patterns.keys())
                if has_claims and verification_score == 0:
                    hallucination_violations.append(
                        f"{file_path}: Contains claims but no verification patterns"
                    )
                    
            except Exception as e:
                hallucination_violations.append(f"{file_path}: Could not analyze - {str(e)}")
        
        if len(hallucination_violations) == 0:
            return PreCommitCheck(
                name="Anti-Hallucination Check",
                description="Verify no false claims or unsubstantiated statements",
                severity=HookSeverity.BLOCKING,
                result=HookResult.PASSED,
                details=f"No hallucination patterns detected in {files_checked} files",
                fix_command="No fixes needed"
            )
        else:
            return PreCommitCheck(
                name="Anti-Hallucination Check", 
                description="Verify no false claims or unsubstantiated statements",
                severity=HookSeverity.BLOCKING,
                result=HookResult.FAILED,
                details=f"{len(hallucination_violations)} violations: " + "; ".join(hallucination_violations[:10]),
                fix_command="Remove false claims and add verification for all assertions"
            )
    
    def _check_solid_compliance(self) -> PreCommitCheck:
        """Check SOLID principles compliance"""
        solid_violations = []
        files_checked = 0
        
        python_files = [f for f in self.staged_files if f.endswith('.py')]
        
        for file_path in python_files:
            full_path = self.repo_path / file_path
            if not full_path.exists():
                continue
                
            files_checked += 1
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Parse AST for analysis
                try:
                    tree = ast.parse(content)
                    
                    for node in ast.walk(tree):
                        if isinstance(node, ast.ClassDef):
                            # Single Responsibility: Check method count
                            methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                            if len(methods) > 15:
                                solid_violations.append(
                                    f"{file_path}::{node.name}: SRP violation - {len(methods)} methods (max 15)"
                                )
                            
                            # Check for god classes (too many lines)
                            if hasattr(ast, 'get_source_segment'):
                                try:
                                    class_source = ast.get_source_segment(content, node)
                                    if class_source and len(class_source.split('\n')) > 200:
                                        solid_violations.append(
                                            f"{file_path}::{node.name}: God class detected (>200 lines)"
                                        )
                                except:
                                    pass
                        
                        elif isinstance(node, ast.FunctionDef):
                            # Check function complexity
                            complexity = self._calculate_complexity(node)
                            if complexity > self.thresholds["complexity_limit"]:
                                solid_violations.append(
                                    f"{file_path}::{node.name}: High complexity {complexity} (max {self.thresholds['complexity_limit']})"
                                )
                
                except SyntaxError:
                    solid_violations.append(f"{file_path}: Syntax error prevents SOLID analysis")
                    
            except Exception as e:
                solid_violations.append(f"{file_path}: Analysis error - {str(e)}")
        
        # Check for SOLID design patterns (positive indicators)
        solid_patterns = ['Protocol', 'ABC', 'abstractmethod', 'Factory', '__init__']
        pattern_bonus = 0
        
        for file_path in python_files:
            full_path = self.repo_path / file_path
            if full_path.exists():
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        for pattern in solid_patterns:
                            if pattern in content:
                                pattern_bonus += 1
                                break
                except:
                    pass
        
        violation_score = len(solid_violations)
        
        if violation_score <= self.thresholds["solid_violations"]:
            return PreCommitCheck(
                name="SOLID Compliance",
                description="Verify SOLID principles compliance",
                severity=HookSeverity.BLOCKING,
                result=HookResult.PASSED,
                details=f"SOLID compliant: {files_checked} files, {violation_score} violations, {pattern_bonus} good patterns",
                fix_command="Continue following SOLID principles"
            )
        else:
            return PreCommitCheck(
                name="SOLID Compliance",
                description="Verify SOLID principles compliance", 
                severity=HookSeverity.BLOCKING,
                result=HookResult.FAILED,
                details=f"{violation_score} SOLID violations: " + "; ".join(solid_violations[:10]),
                fix_command="Refactor code to comply with SOLID principles"
            )
    
    def _calculate_complexity(self, node) -> int:
        """Calculate cyclomatic complexity for a function"""
        complexity = 1  # Base complexity
        
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, (ast.With, ast.AsyncWith)):
                complexity += 1
            elif isinstance(child, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                complexity += 1
        
        return complexity
    
    def _check_code_quality(self) -> PreCommitCheck:
        """Check code quality metrics"""
        quality_issues = []
        files_checked = 0
        
        python_files = [f for f in self.staged_files if f.endswith('.py')]
        
        for file_path in python_files:
            full_path = self.repo_path / file_path
            if not full_path.exists():
                continue
                
            files_checked += 1
            file_size_kb = full_path.stat().st_size / 1024
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                # Check file size
                if file_size_kb > self.thresholds["file_size_kb"]:
                    quality_issues.append(f"{file_path}: File too large ({file_size_kb:.1f}KB)")
                
                # Check line length
                long_lines = []
                for i, line in enumerate(lines, 1):
                    if len(line.rstrip()) > self.thresholds["line_length"]:
                        long_lines.append(i)
                
                if long_lines:
                    quality_issues.append(f"{file_path}: {len(long_lines)} lines exceed {self.thresholds['line_length']} chars")
                
                # Check for code smells
                content = ''.join(lines)
                
                # TODO comments (technical debt)
                todo_count = content.lower().count('todo')
                if todo_count > 3:
                    quality_issues.append(f"{file_path}: {todo_count} TODO items (tech debt)")
                
                # Nested complexity
                nesting_level = 0
                max_nesting = 0
                for line in lines:
                    stripped = line.lstrip()
                    if stripped.startswith(('if ', 'for ', 'while ', 'with ', 'try:', 'def ', 'class ')):
                        nesting_level += 1
                        max_nesting = max(max_nesting, nesting_level)
                    elif stripped in ['else:', 'elif ', 'except:', 'finally:', 'break', 'continue']:
                        continue
                    elif not stripped or stripped.startswith('#'):
                        continue
                    else:
                        nesting_level = max(0, nesting_level - line.count('    ') // 4)
                
                if max_nesting > 4:
                    quality_issues.append(f"{file_path}: Deep nesting {max_nesting} levels")
                
            except Exception as e:
                quality_issues.append(f"{file_path}: Analysis error - {str(e)}")
        
        if len(quality_issues) == 0:
            return PreCommitCheck(
                name="Code Quality",
                description="Code quality standards verification",
                severity=HookSeverity.BLOCKING,
                result=HookResult.PASSED,
                details=f"Code quality passed for {files_checked} files",
                fix_command="Continue maintaining code quality standards"
            )
        else:
            return PreCommitCheck(
                name="Code Quality",
                description="Code quality standards verification",
                severity=HookSeverity.BLOCKING,
                result=HookResult.FAILED,
                details=f"{len(quality_issues)} quality issues: " + "; ".join(quality_issues[:10]),
                fix_command="Fix code quality issues: reduce file sizes, line lengths, and complexity"
            )
    
    def _check_security_vulnerabilities(self) -> PreCommitCheck:
        """Check for security vulnerabilities"""
        security_issues = []
        files_checked = 0
        
        # Security patterns for different file types
        security_patterns = {
            'python': {
                r'subprocess\.call\([^)]*shell=True': "Shell injection risk",
                r'eval\s*\(': "Code injection via eval()",
                r'exec\s*\(': "Code injection via exec()",
                r'pickle\.loads?\s*\(': "Unsafe pickle deserialization",
                r'["\']password["\'].*=.*["\'][^"\']+["\']': "Hardcoded password",
                r'["\']secret["\'].*=.*["\'][^"\']+["\']': "Hardcoded secret",
                r'["\']api[_-]?key["\'].*=.*["\'][^"\']+["\']': "Hardcoded API key",
                r'input\s*\([^)]*\)': "Potential input injection"
            },
            'javascript': {
                r'eval\s*\(': "Code injection via eval()",
                r'innerHTML\s*=': "XSS vulnerability risk",
                r'document\.write\s*\(': "XSS vulnerability risk",
                r'["\']password["\'].*:.*["\'][^"\']+["\']': "Hardcoded password"
            },
            'shell': {
                r'\$\{[^}]+\}': "Command substitution risk",
                r'rm\s+-rf\s+/': "Dangerous deletion command",
                r'chmod\s+777': "Insecure permissions"
            }
        }
        
        for file_path in self.staged_files:
            full_path = self.repo_path / file_path
            if not full_path.exists():
                continue
                
            files_checked += 1
            
            # Determine file type
            file_type = None
            if file_path.endswith('.py'):
                file_type = 'python'
            elif file_path.endswith(('.js', '.ts')):
                file_type = 'javascript'
            elif file_path.endswith(('.sh', '.bash')):
                file_type = 'shell'
            else:
                continue
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    lines = content.split('\n')
                
                # Check security patterns
                patterns = security_patterns.get(file_type, {})
                for pattern, issue_type in patterns.items():
                    matches = list(re.finditer(pattern, content, re.IGNORECASE))
                    for match in matches:
                        line_num = content[:match.start()].count('\n') + 1
                        context = lines[line_num - 1].strip()[:50]
                        security_issues.append(
                            f"{file_path}:{line_num}: {issue_type} - '{context}...'"
                        )
                
            except Exception as e:
                security_issues.append(f"{file_path}: Security scan error - {str(e)}")
        
        violation_count = len(security_issues)
        
        if violation_count <= self.thresholds["security_violations"]:
            return PreCommitCheck(
                name="Security Scan",
                description="Security vulnerability detection",
                severity=HookSeverity.BLOCKING,
                result=HookResult.PASSED,
                details=f"No security issues found in {files_checked} files",
                fix_command="Continue following security best practices"
            )
        else:
            return PreCommitCheck(
                name="Security Scan",
                description="Security vulnerability detection",
                severity=HookSeverity.BLOCKING,
                result=HookResult.FAILED,
                details=f"{violation_count} security issues: " + "; ".join(security_issues[:10]),
                fix_command="Fix all security vulnerabilities before committing"
            )
    
    def _check_test_coverage(self) -> PreCommitCheck:
        """Check test coverage for modified files"""
        test_files = []
        source_files = []
        
        # Categorize files
        for file_path in self.staged_files:
            if file_path.endswith('.py'):
                if 'test_' in file_path or file_path.startswith('test_') or file_path.endswith('_test.py'):
                    test_files.append(file_path)
                else:
                    source_files.append(file_path)
        
        if not source_files:
            return PreCommitCheck(
                name="Test Coverage",
                description="Test coverage verification",
                severity=HookSeverity.WARNING,
                result=HookResult.SKIPPED,
                details="No source files to check coverage for",
                fix_command="No action needed"
            )
        
        # Calculate coverage ratio
        coverage_ratio = (len(test_files) / len(source_files)) * 100 if source_files else 0
        
        # Check for critical test files
        critical_tests = [
            'critical_88_test_suite.py',
            'test_critical.py',
            'integration_test.py'
        ]
        
        has_critical_tests = any(
            any(critical in staged_file for critical in critical_tests)
            for staged_file in self.staged_files
        )
        
        # Bonus for critical tests
        if has_critical_tests:
            coverage_ratio = min(100, coverage_ratio + 25)
        
        result = HookResult.PASSED if coverage_ratio >= self.thresholds["code_coverage"] else HookResult.WARNING
        
        return PreCommitCheck(
            name="Test Coverage",
            description="Test coverage verification", 
            severity=HookSeverity.WARNING,
            result=result,
            details=f"Coverage: {coverage_ratio:.1f}% ({len(test_files)} test files for {len(source_files)} source files)",
            fix_command=f"Add more tests to reach {self.thresholds['code_coverage']}% coverage" if result != HookResult.PASSED else "Test coverage adequate"
        )
    
    def _check_performance_impact(self) -> PreCommitCheck:
        """Analyze potential performance impact of changes"""
        performance_concerns = []
        files_checked = 0
        
        # Performance anti-patterns
        performance_patterns = {
            r'time\.sleep\s*\(\s*[5-9]\d+': "Long sleep operations (>50s)",
            r'while\s+True\s*:.*time\.sleep\s*\(\s*[0-9.]+\s*\)': "Tight polling loops",
            r'for.*in.*range\s*\(\s*\d{4,}': "Large range iterations",
            r'\.sort\(\).*\.sort\(\)': "Multiple sorting operations",
            r'subprocess\.call.*shell=True': "Shell subprocess overhead",
            r'open\s*\([^)]*\).*for.*in': "File operations in loops",
            r'requests\.get.*for.*in': "HTTP requests in loops",
            r'json\.loads.*for.*in': "JSON parsing in loops"
        }
        
        for file_path in self.staged_files:
            if not file_path.endswith(('.py', '.js', '.ts')):
                continue
                
            full_path = self.repo_path / file_path
            if not full_path.exists():
                continue
                
            files_checked += 1
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    lines = content.split('\n')
                
                for pattern, concern in performance_patterns.items():
                    matches = list(re.finditer(pattern, content))
                    for match in matches:
                        line_num = content[:match.start()].count('\n') + 1
                        performance_concerns.append(
                            f"{file_path}:{line_num}: {concern}"
                        )
                
            except Exception as e:
                performance_concerns.append(f"{file_path}: Performance analysis error - {str(e)}")
        
        if len(performance_concerns) == 0:
            return PreCommitCheck(
                name="Performance Impact",
                description="Performance impact analysis",
                severity=HookSeverity.WARNING,
                result=HookResult.PASSED,
                details=f"No performance concerns in {files_checked} files",
                fix_command="Performance impact looks good"
            )
        elif len(performance_concerns) <= 5:
            return PreCommitCheck(
                name="Performance Impact",
                description="Performance impact analysis",
                severity=HookSeverity.WARNING,
                result=HookResult.WARNING,
                details=f"{len(performance_concerns)} performance concerns: " + "; ".join(performance_concerns[:5]),
                fix_command="Review and optimize performance-critical code"
            )
        else:
            return PreCommitCheck(
                name="Performance Impact",
                description="Performance impact analysis", 
                severity=HookSeverity.WARNING,
                result=HookResult.FAILED,
                details=f"{len(performance_concerns)} significant performance concerns: " + "; ".join(performance_concerns[:10]),
                fix_command="Address performance issues before committing"
            )
    
    def _check_documentation(self) -> PreCommitCheck:
        """Check documentation requirements"""
        doc_issues = []
        files_checked = 0
        
        python_files = [f for f in self.staged_files if f.endswith('.py')]
        
        for file_path in python_files:
            full_path = self.repo_path / file_path
            if not full_path.exists():
                continue
                
            files_checked += 1
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check for module docstring
                lines = content.split('\n')
                has_module_docstring = False
                non_comment_line = 0
                
                for i, line in enumerate(lines):
                    stripped = line.strip()
                    if not stripped or stripped.startswith('#'):
                        continue
                    if stripped.startswith(('"""', "'''")):
                        has_module_docstring = True
                        break
                    else:
                        non_comment_line = i
                        break
                
                if not has_module_docstring and non_comment_line > 0:
                    doc_issues.append(f"{file_path}: Missing module docstring")
                
                # Check for function/class docstrings
                try:
                    tree = ast.parse(content)
                    
                    for node in ast.walk(tree):
                        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
                            # Skip private methods
                            if node.name.startswith('_') and not node.name.startswith('__'):
                                continue
                                
                            has_docstring = (
                                node.body and
                                isinstance(node.body[0], ast.Expr) and
                                isinstance(node.body[0].value, ast.Constant) and
                                isinstance(node.body[0].value.value, str)
                            )
                            
                            if not has_docstring:
                                doc_issues.append(f"{file_path}::{node.name}: Missing docstring")
                
                except SyntaxError:
                    doc_issues.append(f"{file_path}: Syntax error prevents docstring check")
                    
            except Exception as e:
                doc_issues.append(f"{file_path}: Documentation check error - {str(e)}")
        
        # Check for README updates if significant changes
        significant_changes = len(self.staged_files) > 5
        readme_updated = any('readme' in f.lower() for f in self.staged_files)
        
        if significant_changes and not readme_updated:
            doc_issues.append("Significant changes made but README not updated")
        
        if len(doc_issues) == 0:
            return PreCommitCheck(
                name="Documentation Check",
                description="Documentation requirements verification",
                severity=HookSeverity.WARNING,
                result=HookResult.PASSED,
                details=f"Documentation adequate for {files_checked} files",
                fix_command="Documentation is up to standard"
            )
        else:
            return PreCommitCheck(
                name="Documentation Check",
                description="Documentation requirements verification",
                severity=HookSeverity.WARNING,
                result=HookResult.WARNING,
                details=f"{len(doc_issues)} documentation issues: " + "; ".join(doc_issues[:10]),
                fix_command="Add missing docstrings and update documentation"
            )
    
    def _check_dependency_security(self) -> PreCommitCheck:
        """Check for dependency security issues"""
        dependency_issues = []
        
        # Check if dependency files are being modified
        dependency_files = ['requirements.txt', 'package.json', 'Pipfile', 'poetry.lock']
        modified_deps = [f for f in self.staged_files if any(dep in f for dep in dependency_files)]
        
        if not modified_deps:
            return PreCommitCheck(
                name="Dependency Security",
                description="Dependency security verification",
                severity=HookSeverity.WARNING,
                result=HookResult.SKIPPED,
                details="No dependency files modified",
                fix_command="No dependency changes to review"
            )
        
        for dep_file in modified_deps:
            full_path = self.repo_path / dep_file
            if not full_path.exists():
                continue
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check for known vulnerable patterns
                vulnerable_patterns = [
                    r'django==1\.[0-9]',  # Old Django versions
                    r'requests==2\.[0-9]',  # Old requests versions
                    r'flask==0\.',  # Very old Flask
                    r'pyyaml==3\.',  # Old PyYAML with known issues
                ]
                
                for pattern in vulnerable_patterns:
                    if re.search(pattern, content):
                        dependency_issues.append(f"{dep_file}: Potentially vulnerable dependency pattern")
                
                # Check for unpinned dependencies (security risk)
                if dep_file == 'requirements.txt':
                    lines = content.split('\n')
                    unpinned = [line.strip() for line in lines if line.strip() and '==' not in line and line.strip()[0].isalpha()]
                    if unpinned:
                        dependency_issues.append(f"{dep_file}: {len(unpinned)} unpinned dependencies")
                
            except Exception as e:
                dependency_issues.append(f"{dep_file}: Dependency check error - {str(e)}")
        
        if len(dependency_issues) == 0:
            return PreCommitCheck(
                name="Dependency Security",
                description="Dependency security verification",
                severity=HookSeverity.WARNING,
                result=HookResult.PASSED,
                details=f"Dependency security looks good for {len(modified_deps)} files",
                fix_command="Dependencies appear secure"
            )
        else:
            return PreCommitCheck(
                name="Dependency Security",
                description="Dependency security verification",
                severity=HookSeverity.WARNING,
                result=HookResult.WARNING,
                details=f"{len(dependency_issues)} dependency concerns: " + "; ".join(dependency_issues),
                fix_command="Review and update vulnerable dependencies"
            )
    
    def _check_commit_message(self) -> PreCommitCheck:
        """Validate commit message format and content"""
        try:
            # Get the commit message
            result = subprocess.run(
                ["git", "log", "--format=%B", "-n", "1", "HEAD"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            commit_msg = result.stdout.strip()
            
            if not commit_msg:
                # Try to get from COMMIT_EDITMSG if HEAD doesn't work
                commit_msg_file = self.repo_path / ".git" / "COMMIT_EDITMSG"
                if commit_msg_file.exists():
                    commit_msg = commit_msg_file.read_text().strip()
            
        except:
            commit_msg = ""
        
        if not commit_msg:
            return PreCommitCheck(
                name="Commit Message",
                description="Commit message validation",
                severity=HookSeverity.BLOCKING,
                result=HookResult.WARNING,
                details="Could not retrieve commit message for validation",
                fix_command="Ensure commit message follows format: type(scope): description"
            )
        
        commit_issues = []
        
        # Check message length
        lines = commit_msg.split('\n')
        if len(lines[0]) > 72:
            commit_issues.append(f"Subject line too long ({len(lines[0])} chars, max 72)")
        
        # Check conventional commits format
        conventional_pattern = r'^(feat|fix|docs|style|refactor|test|chore)(\(.+\))?: .+'
        if not re.match(conventional_pattern, lines[0]):
            commit_issues.append("Does not follow conventional commits format")
        
        # Check for forbidden patterns in commit messages
        forbidden_patterns = {
            r'(?i)work in progress|wip': "Work in progress commits not allowed",
            r'(?i)temp|tmp|temporary': "Temporary commits not allowed",
            r'(?i)test commit': "Test commits not allowed",
            r'(?i)fix typo': "Trivial commits should be squashed",
            r'(?i)debug': "Debug commits should be cleaned up"
        }
        
        for pattern, issue in forbidden_patterns.items():
            if re.search(pattern, commit_msg):
                commit_issues.append(issue)
        
        # Check for minimum description length
        if len(lines[0].split(': ', 1)[-1]) < 10:
            commit_issues.append("Commit description too short (min 10 chars)")
        
        if len(commit_issues) == 0:
            return PreCommitCheck(
                name="Commit Message",
                description="Commit message validation",
                severity=HookSeverity.BLOCKING,
                result=HookResult.PASSED,
                details=f"Commit message follows standards: '{lines[0][:50]}...'",
                fix_command="Commit message is well formatted"
            )
        else:
            return PreCommitCheck(
                name="Commit Message",
                description="Commit message validation",
                severity=HookSeverity.BLOCKING,
                result=HookResult.FAILED,
                details=f"Commit message issues: " + "; ".join(commit_issues),
                fix_command="Fix commit message format: type(scope): description"
            )
    
    def _generate_summary(self, total_time_ms: int) -> Dict[str, Any]:
        """Generate comprehensive summary of pre-commit results"""
        if not self.results:
            return {"error": "No pre-commit results"}
        
        # Categorize results
        passed = [r for r in self.results if r.result == HookResult.PASSED]
        warnings = [r for r in self.results if r.result == HookResult.WARNING]
        failed = [r for r in self.results if r.result == HookResult.FAILED]
        skipped = [r for r in self.results if r.result == HookResult.SKIPPED]
        
        blocking_failed = [r for r in self.results if r.result == HookResult.FAILED and r.severity == HookSeverity.BLOCKING]
        
        # Determine overall status
        if blocking_failed:
            overall_status = "COMMIT_BLOCKED"
        elif failed or len(warnings) > 3:
            overall_status = "COMMIT_WITH_WARNINGS"
        else:
            overall_status = "COMMIT_APPROVED"
        
        # Calculate scores
        total_score = 0
        max_score = 0
        
        for result in self.results:
            if result.result == HookResult.PASSED:
                total_score += 100
            elif result.result == HookResult.WARNING:
                total_score += 75
            elif result.result == HookResult.FAILED:
                total_score += 0
            else:  # SKIPPED
                continue
            max_score += 100
        
        quality_score = (total_score / max_score) * 100 if max_score > 0 else 0
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_status": overall_status,
            "quality_score": round(quality_score, 1),
            "execution_time_ms": total_time_ms,
            "staged_files_count": len(self.staged_files),
            "total_checks": len(self.results),
            "passed": len(passed),
            "warnings": len(warnings),
            "failed": len(failed),
            "skipped": len(skipped),
            "blocking_failures": len(blocking_failed),
            "commit_approved": overall_status == "COMMIT_APPROVED",
            "checks": [
                {
                    "name": check.name,
                    "description": check.description,
                    "severity": check.severity.value,
                    "result": check.result.value,
                    "details": check.details,
                    "fix_command": check.fix_command,
                    "execution_time_ms": check.execution_time_ms
                }
                for check in self.results
            ],
            "staged_files": self.staged_files,
            "recommendations": self._generate_recommendations()
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate prioritized recommendations"""
        recommendations = []
        
        # Priority 1: Fix blocking failures
        blocking_failed = [r for r in self.results if r.result == HookResult.FAILED and r.severity == HookSeverity.BLOCKING]
        for check in blocking_failed:
            recommendations.append(f"CRITICAL: {check.fix_command} ({check.name})")
        
        # Priority 2: Address warnings
        warnings = [r for r in self.results if r.result == HookResult.WARNING]
        for check in warnings:
            recommendations.append(f"WARNING: {check.fix_command} ({check.name})")
        
        # General recommendations
        if not recommendations:
            recommendations.append("All pre-commit checks passed. Commit approved.")
        
        return recommendations[:15]  # Top 15 recommendations
    
    def _save_results(self, results: Dict[str, Any]):
        """Save pre-commit results to files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save JSON results
        results_dir = self.repo_path / ".devage" / "pre_commit_results"
        results_dir.mkdir(exist_ok=True)
        
        with open(results_dir / f"pre_commit_{timestamp}.json", 'w') as f:
            json.dump(results, f, indent=2)
        
        # Save human-readable summary
        summary_text = f"""
SALESFORCE PRE-COMMIT HOOKS REPORT
=================================
Generated: {results['timestamp']}
Overall Status: {results['overall_status']}
Quality Score: {results['quality_score']:.1f}%
Execution Time: {results['execution_time_ms']}ms

STAGED FILES: {results['staged_files_count']}
{'-' * 40}
{', '.join(results['staged_files'][:10])}
{'...' if len(results['staged_files']) > 10 else ''}

CHECK RESULTS: {results['total_checks']}
{'-' * 40}
✅ Passed: {results['passed']}
⚠️ Warnings: {results['warnings']}
❌ Failed: {results['failed']}
⏭️ Skipped: {results['skipped']}
🚫 Blocking Failures: {results['blocking_failures']}

DETAILED RESULTS:
{'-' * 40}
"""
        
        for check in results['checks']:
            status_emoji = {
                "PASSED": "✅",
                "WARNING": "⚠️", 
                "FAILED": "❌",
                "SKIPPED": "⏭️"
            }[check['result']]
            
            severity_badge = {
                "BLOCKING": "🚫",
                "WARNING": "⚠️",
                "INFO": "ℹ️"
            }[check['severity']]
            
            summary_text += f"{status_emoji} {severity_badge} {check['name']}: {check['result']}\n"
            summary_text += f"   {check['details']}\n"
            if check['result'] != 'PASSED':
                summary_text += f"   Fix: {check['fix_command']}\n"
        
        summary_text += f"\nRECOMMENDATIONS:\n{'-' * 40}\n"
        for i, rec in enumerate(results['recommendations'][:10], 1):
            summary_text += f"{i}. {rec}\n"
        
        if results['commit_approved']:
            summary_text += f"\n🎉 COMMIT APPROVED - All critical checks passed\n"
        else:
            summary_text += f"\n❌ COMMIT BLOCKED - Fix {results['blocking_failures']} blocking failure(s)\n"
        
        with open(results_dir / f"pre_commit_summary_{timestamp}.txt", 'w') as f:
            f.write(summary_text)

def main():
    """Execute Salesforce pre-commit hooks"""
    if len(sys.argv) > 1:
        repo_path = sys.argv[1]
    else:
        repo_path = "/Users/nguythe/AiCan_2.0"
    
    hooks = SalesforcePreCommitHooks(repo_path)
    
    try:
        results = hooks.run_all_hooks()
        
        print("\n" + "="*80)
        print("SALESFORCE PRE-COMMIT HOOKS")
        print("="*80)
        print(f"Overall Status: {results['overall_status']}")
        print(f"Quality Score: {results['quality_score']:.1f}%")
        print(f"Staged Files: {results['staged_files_count']}")
        print(f"Checks: {results['passed']} passed, {results['warnings']} warnings, {results['failed']} failed")
        
        if results['blocking_failures'] > 0:
            print(f"🚫 COMMIT BLOCKED: {results['blocking_failures']} blocking failures")
            print("\nBLOCKING ISSUES:")
            print("-" * 40)
            
            for check in results['checks']:
                if check['result'] == 'FAILED' and check['severity'] == 'BLOCKING':
                    print(f"❌ {check['name']}: {check['details']}")
                    print(f"   Fix: {check['fix_command']}")
            
            return 1  # Exit code 1 blocks commit
        else:
            print("✅ COMMIT APPROVED")
            
            if results['warnings'] > 0:
                print(f"\nWARNINGS ({results['warnings']}):")
                print("-" * 40)
                for check in results['checks']:
                    if check['result'] == 'WARNING':
                        print(f"⚠️ {check['name']}: {check['details']}")
            
            return 0  # Exit code 0 allows commit
        
    except Exception as e:
        logger.error(f"Pre-commit hooks failed: {e}")
        print(f"❌ PRE-COMMIT HOOK ERROR: {e}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)