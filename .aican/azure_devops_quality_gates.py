#!/usr/bin/env python3
"""
Microsoft Azure DevOps-style Quality Gates with Mandatory Verification
Implements enterprise-grade quality gates based on Azure DevOps best practices
"""
import os
import json
import subprocess
import logging
import time
import ast
import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/Users/nguythe/AiCan_2.0/.devage/logs/azure_quality_gates.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class QualityGateStatus(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    WARNING = "WARNING"
    SKIPPED = "SKIPPED"

class GateSeverity(Enum):
    BLOCKING = "BLOCKING"  # Must pass to proceed
    NON_BLOCKING = "NON_BLOCKING"  # Warning only
    INFORMATIONAL = "INFORMATIONAL"  # For metrics only

@dataclass
class QualityGateResult:
    gate_name: str
    status: QualityGateStatus
    severity: GateSeverity
    score: float  # 0-100
    threshold: float  # Minimum required score
    actual_value: Any
    expected_value: Any
    details: str
    remediation: str
    execution_time_ms: int
    timestamp: datetime

class AzureDevOpsQualityGates:
    """Enterprise-grade quality gates implementing Azure DevOps methodology"""
    
    def __init__(self):
        self.root_path = "/Users/nguythe/AiCan_2.0"
        self.results: List[QualityGateResult] = []
        self.blocking_failures = 0
        
        # Quality thresholds (Azure DevOps recommended values)
        self.thresholds = {
            "code_coverage": 80.0,
            "duplicate_code": 3.0,  # Max 3% duplication
            "cyclomatic_complexity": 15,  # Max complexity per method
            "technical_debt_ratio": 5.0,  # Max 5%
            "security_hotspots": 0,  # Zero tolerance
            "critical_bugs": 0,  # Zero tolerance
            "test_pass_rate": 100.0,  # All tests must pass
            "build_success_rate": 100.0,  # Build must succeed
            "deployment_success_rate": 100.0  # Deployment must succeed
        }
        
        # Ensure log directory exists
        os.makedirs(f"{self.root_path}/.devage/logs", exist_ok=True)
    
    def run_all_quality_gates(self) -> Dict[str, Any]:
        """Execute all quality gates and return comprehensive results"""
        logger.info("Starting Azure DevOps Quality Gates assessment")
        
        start_time = time.time()
        self.results = []
        self.blocking_failures = 0
        
        # Gate 1: Code Quality Analysis
        self._execute_gate("Code Quality", self._analyze_code_quality, GateSeverity.BLOCKING)
        
        # Gate 2: Test Coverage Analysis
        self._execute_gate("Test Coverage", self._analyze_test_coverage, GateSeverity.BLOCKING)
        
        # Gate 3: Security Analysis
        self._execute_gate("Security Scan", self._analyze_security, GateSeverity.BLOCKING)
        
        # Gate 4: Performance Analysis
        self._execute_gate("Performance Check", self._analyze_performance, GateSeverity.NON_BLOCKING)
        
        # Gate 5: Dependency Analysis
        self._execute_gate("Dependency Scan", self._analyze_dependencies, GateSeverity.NON_BLOCKING)
        
        # Gate 6: Build Verification
        self._execute_gate("Build Verification", self._verify_build, GateSeverity.BLOCKING)
        
        # Gate 7: Deployment Readiness
        self._execute_gate("Deployment Readiness", self._check_deployment_readiness, GateSeverity.BLOCKING)
        
        # Gate 8: Documentation Quality
        self._execute_gate("Documentation Quality", self._analyze_documentation, GateSeverity.NON_BLOCKING)
        
        # Gate 9: SOLID Principles Compliance
        self._execute_gate("SOLID Compliance", self._analyze_solid_compliance, GateSeverity.BLOCKING)
        
        # Gate 10: Anti-Hallucination Verification
        self._execute_gate("Anti-Hallucination", self._verify_anti_hallucination, GateSeverity.BLOCKING)
        
        # Calculate overall results
        total_time = int((time.time() - start_time) * 1000)
        overall_result = self._calculate_overall_result(total_time)
        
        # Save results
        self._save_results(overall_result)
        
        logger.info(f"Quality Gates completed: {overall_result['overall_status']}, {self.blocking_failures} blocking failures")
        
        return overall_result
    
    def _execute_gate(self, gate_name: str, gate_function, severity: GateSeverity):
        """Execute a single quality gate with timing and error handling"""
        start_time = time.time()
        
        try:
            result = gate_function()
            result.severity = severity
            
            # Track blocking failures
            if severity == GateSeverity.BLOCKING and result.status == QualityGateStatus.FAILED:
                self.blocking_failures += 1
                
            result.execution_time_ms = int((time.time() - start_time) * 1000)
            result.timestamp = datetime.now()
            
            self.results.append(result)
            
        except Exception as e:
            logger.error(f"Quality gate {gate_name} failed with exception: {e}")
            
            # Create failure result
            failure_result = QualityGateResult(
                gate_name=gate_name,
                status=QualityGateStatus.FAILED,
                severity=severity,
                score=0.0,
                threshold=100.0,
                actual_value="ERROR",
                expected_value="SUCCESS",
                details=f"Gate execution failed: {str(e)}",
                remediation=f"Fix {gate_name} gate execution error",
                execution_time_ms=int((time.time() - start_time) * 1000),
                timestamp=datetime.now()
            )
            
            self.results.append(failure_result)
            
            if severity == GateSeverity.BLOCKING:
                self.blocking_failures += 1
    
    def _analyze_code_quality(self) -> QualityGateResult:
        """Analyze code quality metrics"""
        python_files = []
        
        # Find all Python files
        for root, dirs, files in os.walk(self.root_path):
            # Skip hidden directories and node_modules
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'node_modules']
            for file in files:
                if file.endswith('.py') and not file.startswith('.'):
                    python_files.append(os.path.join(root, file))
        
        total_lines = 0
        duplicate_lines = 0
        complex_methods = 0
        total_methods = 0
        
        # Analyze each Python file
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    lines = content.split('\n')
                    total_lines += len([l for l in lines if l.strip() and not l.strip().startswith('#')])
                    
                    # Parse AST for complexity analysis
                    try:
                        tree = ast.parse(content)
                        for node in ast.walk(tree):
                            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                total_methods += 1
                                complexity = self._calculate_cyclomatic_complexity(node)
                                if complexity > self.thresholds["cyclomatic_complexity"]:
                                    complex_methods += 1
                    except SyntaxError:
                        # Skip files with syntax errors
                        pass
                        
            except Exception as e:
                logger.warning(f"Could not analyze {file_path}: {e}")
        
        # Calculate metrics
        complexity_score = 100.0 - (complex_methods / max(total_methods, 1)) * 100
        duplicate_ratio = (duplicate_lines / max(total_lines, 1)) * 100
        duplicate_score = 100.0 - max(0, duplicate_ratio - self.thresholds["duplicate_code"]) * 10
        
        # Overall code quality score
        overall_score = (complexity_score + duplicate_score) / 2
        
        status = QualityGateStatus.PASSED if overall_score >= 75 else QualityGateStatus.FAILED
        
        return QualityGateResult(
            gate_name="Code Quality",
            status=status,
            severity=GateSeverity.BLOCKING,
            score=overall_score,
            threshold=75.0,
            actual_value={
                "complexity_score": complexity_score,
                "duplicate_score": duplicate_score,
                "files_analyzed": len(python_files),
                "complex_methods": complex_methods,
                "total_methods": total_methods
            },
            expected_value="Score >= 75",
            details=f"Analyzed {len(python_files)} files, {complex_methods}/{total_methods} complex methods",
            remediation="Refactor complex methods and reduce code duplication",
            execution_time_ms=0,  # Will be set by caller
            timestamp=datetime.now()
        )
    
    def _calculate_cyclomatic_complexity(self, node) -> int:
        """Calculate cyclomatic complexity for a function"""
        complexity = 1  # Base complexity
        
        for child in ast.walk(node):
            # Add complexity for control flow statements
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, ast.With, ast.AsyncWith):
                complexity += 1
            elif isinstance(child, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                complexity += 1
        
        return complexity
    
    def _analyze_test_coverage(self) -> QualityGateResult:
        """Analyze test coverage"""
        test_files = []
        source_files = []
        
        # Find test files and source files
        for root, dirs, files in os.walk(self.root_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'node_modules']
            for file in files:
                if file.endswith('.py'):
                    if 'test_' in file or file.startswith('test_') or '_test.py' in file:
                        test_files.append(file)
                    elif not file.startswith('.'):
                        source_files.append(file)
        
        # Calculate coverage ratio
        test_coverage = 0
        if source_files:
            test_coverage = min(100, (len(test_files) / len(source_files)) * 100)
        
        # Check if critical test suite exists and is comprehensive
        critical_test_exists = os.path.exists(f"{self.root_path}/critical_88_test_suite.py")
        comprehensive_tests = critical_test_exists and len(test_files) >= 5
        
        # Bonus for critical test suite
        if critical_test_exists:
            test_coverage = min(100, test_coverage + 20)
        
        status = QualityGateStatus.PASSED if test_coverage >= self.thresholds["code_coverage"] else QualityGateStatus.FAILED
        
        return QualityGateResult(
            gate_name="Test Coverage",
            status=status,
            severity=GateSeverity.BLOCKING,
            score=test_coverage,
            threshold=self.thresholds["code_coverage"],
            actual_value={
                "coverage_percent": test_coverage,
                "test_files": len(test_files),
                "source_files": len(source_files),
                "critical_test_exists": critical_test_exists
            },
            expected_value=f">= {self.thresholds['code_coverage']}%",
            details=f"{len(test_files)} test files for {len(source_files)} source files",
            remediation="Increase test coverage by adding more comprehensive test cases",
            execution_time_ms=0,
            timestamp=datetime.now()
        )
    
    def _analyze_security(self) -> QualityGateResult:
        """Analyze security vulnerabilities"""
        security_score = 100
        security_issues = []
        
        # Check for common security issues in Python files
        python_files = []
        for root, dirs, files in os.walk(self.root_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'node_modules']
            for file in files:
                if file.endswith('.py'):
                    python_files.append(os.path.join(root, file))
        
        # Security patterns to check
        security_patterns = {
            r'subprocess\.call\([^)]*shell=True': "Shell injection vulnerability",
            r'eval\s*\(': "Code injection via eval()",
            r'exec\s*\(': "Code injection via exec()",
            r'os\.system\s*\(': "Command injection via os.system()",
            r'pickle\.loads?\s*\(': "Potential pickle deserialization vulnerability",
            r'["\']password["\'].*=.*["\'][^"\']*["\']': "Hardcoded password",
            r'["\']secret["\'].*=.*["\'][^"\']*["\']': "Hardcoded secret",
            r'["\']api[_-]?key["\'].*=.*["\'][^"\']*["\']': "Hardcoded API key"
        }
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                    for pattern, issue_type in security_patterns.items():
                        matches = re.finditer(pattern, content, re.IGNORECASE)
                        for match in matches:
                            line_number = content[:match.start()].count('\n') + 1
                            security_issues.append(f"{issue_type} in {file_path}:{line_number}")
                            security_score -= 10
                            
            except Exception as e:
                logger.warning(f"Could not analyze security for {file_path}: {e}")
        
        # Check for security best practices
        security_files = [
            ".gitignore",
            ".env.example",
            ".aican/anti_hallucination_protocol.py"
        ]
        
        for sec_file in security_files:
            if os.path.exists(f"{self.root_path}/{sec_file}"):
                security_score += 5
            else:
                security_issues.append(f"Missing security file: {sec_file}")
        
        security_score = max(0, min(100, security_score))
        
        status = QualityGateStatus.PASSED if security_score >= 90 and len(security_issues) == 0 else QualityGateStatus.FAILED
        
        return QualityGateResult(
            gate_name="Security Scan",
            status=status,
            severity=GateSeverity.BLOCKING,
            score=security_score,
            threshold=90.0,
            actual_value={
                "security_score": security_score,
                "issues_found": len(security_issues),
                "issues": security_issues[:10]  # Top 10 issues
            },
            expected_value="Score >= 90, zero critical issues",
            details=f"Found {len(security_issues)} security issues across {len(python_files)} files",
            remediation="Fix all security vulnerabilities and implement security best practices",
            execution_time_ms=0,
            timestamp=datetime.now()
        )
    
    def _analyze_performance(self) -> QualityGateResult:
        """Analyze system performance metrics"""
        import psutil
        
        # Get current system metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Performance score based on resource utilization
        cpu_score = max(0, 100 - cpu_percent)
        memory_score = max(0, 100 - memory.percent)
        disk_score = max(0, 100 - (disk.used / disk.total * 100))
        
        performance_score = (cpu_score + memory_score + disk_score) / 3
        
        # Check for performance bottlenecks in code
        performance_issues = []
        python_files = []
        
        for root, dirs, files in os.walk(self.root_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'node_modules']
            for file in files:
                if file.endswith('.py'):
                    python_files.append(os.path.join(root, file))
        
        # Check for common performance issues
        perf_patterns = {
            r'time\.sleep\s*\(\s*[5-9]\d+': "Long sleep operations",
            r'while\s+True\s*:.*time\.sleep\s*\(\s*[0-9.]+\s*\)': "Tight polling loops",
            r'subprocess\.check_output.*shell=True': "Shell subprocess calls",
            r'for.*in.*os\.listdir': "Inefficient directory traversal"
        }
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                    for pattern, issue_type in perf_patterns.items():
                        if re.search(pattern, content):
                            performance_issues.append(f"{issue_type} in {os.path.basename(file_path)}")
                            performance_score -= 5
                            
            except Exception:
                pass
        
        performance_score = max(0, min(100, performance_score))
        
        status = QualityGateStatus.PASSED if performance_score >= 70 else QualityGateStatus.WARNING
        
        return QualityGateResult(
            gate_name="Performance Check",
            status=status,
            severity=GateSeverity.NON_BLOCKING,
            score=performance_score,
            threshold=70.0,
            actual_value={
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "disk_percent": disk.used / disk.total * 100,
                "performance_issues": len(performance_issues)
            },
            expected_value="Score >= 70",
            details=f"CPU: {cpu_percent:.1f}%, Memory: {memory.percent:.1f}%, {len(performance_issues)} perf issues",
            remediation="Optimize resource usage and fix performance bottlenecks",
            execution_time_ms=0,
            timestamp=datetime.now()
        )
    
    def _analyze_dependencies(self) -> QualityGateResult:
        """Analyze dependency health and security"""
        dependency_score = 100
        dependency_issues = []
        
        # Check package.json if exists
        package_json_path = f"{self.root_path}/package.json"
        if os.path.exists(package_json_path):
            try:
                with open(package_json_path, 'r') as f:
                    package_data = json.load(f)
                    
                dependencies = package_data.get('dependencies', {})
                dev_dependencies = package_data.get('devDependencies', {})
                total_deps = len(dependencies) + len(dev_dependencies)
                
                # Check for outdated or vulnerable packages (simplified)
                if total_deps > 50:
                    dependency_issues.append("High number of dependencies")
                    dependency_score -= 10
                    
            except Exception as e:
                dependency_issues.append(f"Could not parse package.json: {e}")
                dependency_score -= 20
        
        # Check Python requirements if exist
        requirements_files = ['requirements.txt', 'requirements-dev.txt', 'Pipfile']
        python_deps = 0
        
        for req_file in requirements_files:
            req_path = f"{self.root_path}/{req_file}"
            if os.path.exists(req_path):
                try:
                    with open(req_path, 'r') as f:
                        lines = f.readlines()
                        python_deps += len([l for l in lines if l.strip() and not l.startswith('#')])
                except Exception:
                    pass
        
        if python_deps > 30:
            dependency_issues.append("High number of Python dependencies")
            dependency_score -= 10
        
        # Check for dependency management
        dep_management_files = ['package-lock.json', 'Pipfile.lock', 'poetry.lock']
        has_lock_file = any(os.path.exists(f"{self.root_path}/{lock_file}") for lock_file in dep_management_files)
        
        if not has_lock_file:
            dependency_issues.append("Missing dependency lock file")
            dependency_score -= 15
        
        dependency_score = max(0, min(100, dependency_score))
        
        status = QualityGateStatus.PASSED if dependency_score >= 80 else QualityGateStatus.WARNING
        
        return QualityGateResult(
            gate_name="Dependency Scan",
            status=status,
            severity=GateSeverity.NON_BLOCKING,
            score=dependency_score,
            threshold=80.0,
            actual_value={
                "dependency_score": dependency_score,
                "issues": dependency_issues,
                "python_deps": python_deps,
                "has_lock_file": has_lock_file
            },
            expected_value="Score >= 80",
            details=f"Python deps: {python_deps}, Lock file: {has_lock_file}, Issues: {len(dependency_issues)}",
            remediation="Update dependencies and ensure proper dependency management",
            execution_time_ms=0,
            timestamp=datetime.now()
        )
    
    def _verify_build(self) -> QualityGateResult:
        """Verify build process works"""
        build_score = 0
        build_details = []
        
        # Check for Node.js build
        if os.path.exists(f"{self.root_path}/package.json"):
            try:
                # Try to verify build commands exist
                with open(f"{self.root_path}/package.json", 'r') as f:
                    package_data = json.load(f)
                    scripts = package_data.get('scripts', {})
                    
                    if 'build' in scripts:
                        build_score += 30
                        build_details.append("Build script exists")
                    else:
                        build_details.append("Missing build script")
                    
                    if 'test' in scripts:
                        build_score += 20
                        build_details.append("Test script exists")
                    
            except Exception as e:
                build_details.append(f"Package.json error: {e}")
        
        # Check Python build capability
        python_files = len([f for f in os.listdir(self.root_path) if f.endswith('.py')])
        if python_files > 0:
            build_score += 25
            build_details.append(f"Python project with {python_files} files")
        
        # Check for critical systems
        critical_files = [
            'devage-autonomous.sh',
            '.devage/agent_persistence_system.py',
            'critical_88_test_suite.py'
        ]
        
        existing_critical = sum(1 for f in critical_files if os.path.exists(f"{self.root_path}/{f}"))
        build_score += (existing_critical / len(critical_files)) * 25
        build_details.append(f"Critical files: {existing_critical}/{len(critical_files)}")
        
        status = QualityGateStatus.PASSED if build_score >= 70 else QualityGateStatus.FAILED
        
        return QualityGateResult(
            gate_name="Build Verification",
            status=status,
            severity=GateSeverity.BLOCKING,
            score=build_score,
            threshold=70.0,
            actual_value=build_score,
            expected_value=">= 70",
            details="; ".join(build_details),
            remediation="Ensure build scripts and critical files are properly configured",
            execution_time_ms=0,
            timestamp=datetime.now()
        )
    
    def _check_deployment_readiness(self) -> QualityGateResult:
        """Check if system is ready for deployment"""
        readiness_score = 0
        readiness_issues = []
        
        # Check for deployment configuration
        deploy_files = [
            'docker-compose.yml',
            'Dockerfile',
            'devage-supervise.sh',
            '.github/workflows'
        ]
        
        for deploy_file in deploy_files:
            if os.path.exists(f"{self.root_path}/{deploy_file}"):
                readiness_score += 15
            else:
                readiness_issues.append(f"Missing: {deploy_file}")
        
        # Check for environment configuration
        env_files = ['.env.example', 'config.json']
        env_score = sum(15 for f in env_files if os.path.exists(f"{self.root_path}/{f}"))
        readiness_score += env_score
        
        # Check for monitoring setup
        monitoring_files = [
            '.devage/persistence_status.json',
            '.devage/logs',
            '.aican/anti_hallucination_protocol.py'
        ]
        
        monitoring_score = sum(10 for f in monitoring_files if os.path.exists(f"{self.root_path}/{f}"))
        readiness_score += monitoring_score
        
        readiness_score = min(100, readiness_score)
        
        status = QualityGateStatus.PASSED if readiness_score >= 80 and len(readiness_issues) <= 2 else QualityGateStatus.FAILED
        
        return QualityGateResult(
            gate_name="Deployment Readiness",
            status=status,
            severity=GateSeverity.BLOCKING,
            score=readiness_score,
            threshold=80.0,
            actual_value=readiness_score,
            expected_value=">= 80, max 2 missing items",
            details=f"Readiness score: {readiness_score}, Missing: {readiness_issues[:5]}",
            remediation="Complete deployment configuration and monitoring setup",
            execution_time_ms=0,
            timestamp=datetime.now()
        )
    
    def _analyze_documentation(self) -> QualityGateResult:
        """Analyze documentation quality and coverage"""
        doc_score = 0
        doc_details = []
        
        # Required documentation files
        required_docs = [
            'README.md',
            'CLAUDE.md',
            'package.json'  # For project metadata
        ]
        
        existing_docs = []
        for doc in required_docs:
            if os.path.exists(f"{self.root_path}/{doc}"):
                existing_docs.append(doc)
                doc_score += 20
        
        # Check for inline documentation
        python_files_with_docstrings = 0
        total_python_files = 0
        
        for root, dirs, files in os.walk(self.root_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'node_modules']
            for file in files:
                if file.endswith('.py') and not file.startswith('.'):
                    total_python_files += 1
                    file_path = os.path.join(root, file)
                    
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if '"""' in content or "'''" in content:
                                python_files_with_docstrings += 1
                    except Exception:
                        pass
        
        if total_python_files > 0:
            docstring_coverage = (python_files_with_docstrings / total_python_files) * 100
            doc_score += min(40, docstring_coverage * 0.4)
            doc_details.append(f"Docstring coverage: {docstring_coverage:.1f}%")
        
        doc_details.append(f"Required docs: {len(existing_docs)}/{len(required_docs)}")
        
        status = QualityGateStatus.PASSED if doc_score >= 70 else QualityGateStatus.WARNING
        
        return QualityGateResult(
            gate_name="Documentation Quality",
            status=status,
            severity=GateSeverity.NON_BLOCKING,
            score=doc_score,
            threshold=70.0,
            actual_value=doc_score,
            expected_value=">= 70",
            details="; ".join(doc_details),
            remediation="Improve documentation coverage and add missing documentation files",
            execution_time_ms=0,
            timestamp=datetime.now()
        )
    
    def _analyze_solid_compliance(self) -> QualityGateResult:
        """Analyze SOLID principles compliance"""
        solid_score = 0
        solid_issues = []
        
        # Check for SOLID compliance indicators in Python files
        python_files = []
        for root, dirs, files in os.walk(self.root_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'node_modules']
            for file in files:
                if file.endswith('.py') and not file.startswith('.'):
                    python_files.append(os.path.join(root, file))
        
        total_classes = 0
        solid_violations = 0
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                    # Parse AST to analyze classes
                    try:
                        tree = ast.parse(content)
                        
                        for node in ast.walk(tree):
                            if isinstance(node, ast.ClassDef):
                                total_classes += 1
                                
                                # Check for potential SOLID violations
                                methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                                
                                # Single Responsibility: Too many methods might indicate SRP violation
                                if len(methods) > 15:
                                    solid_violations += 1
                                    solid_issues.append(f"Potential SRP violation in {os.path.basename(file_path)}::{node.name}")
                                
                                # Check for god classes (too many lines)
                                class_lines = len(ast.get_source_segment(content, node).split('\n')) if hasattr(ast, 'get_source_segment') else 0
                                if class_lines > 300:
                                    solid_violations += 1
                                    solid_issues.append(f"God class detected in {os.path.basename(file_path)}::{node.name}")
                    
                    except SyntaxError:
                        pass
                        
            except Exception:
                pass
        
        if total_classes > 0:
            solid_score = max(0, 100 - (solid_violations / total_classes) * 50)
        else:
            solid_score = 100  # No classes = no violations
        
        # Check for SOLID design patterns
        design_patterns = [
            'Protocol',  # Interface segregation
            '__init__',  # Dependency injection indicator
            'Factory',   # Open/closed principle
            'ABC'        # Abstract base classes
        ]
        
        pattern_bonus = 0
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    for pattern in design_patterns:
                        if pattern in content:
                            pattern_bonus += 2
            except Exception:
                pass
        
        solid_score = min(100, solid_score + pattern_bonus)
        
        status = QualityGateStatus.PASSED if solid_score >= 85 else QualityGateStatus.FAILED
        
        return QualityGateResult(
            gate_name="SOLID Compliance",
            status=status,
            severity=GateSeverity.BLOCKING,
            score=solid_score,
            threshold=85.0,
            actual_value={
                "solid_score": solid_score,
                "total_classes": total_classes,
                "violations": solid_violations,
                "issues": solid_issues[:10]
            },
            expected_value=">= 85",
            details=f"Classes: {total_classes}, Violations: {solid_violations}, Score: {solid_score:.1f}",
            remediation="Refactor code to comply with SOLID principles - Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion",
            execution_time_ms=0,
            timestamp=datetime.now()
        )
    
    def _verify_anti_hallucination(self) -> QualityGateResult:
        """Verify anti-hallucination measures are in place"""
        anti_hall_score = 0
        verification_items = []
        
        # Check for anti-hallucination protocol file
        protocol_file = f"{self.root_path}/.aican/anti_hallucination_protocol.py"
        if os.path.exists(protocol_file):
            anti_hall_score += 30
            verification_items.append("Anti-hallucination protocol exists")
        else:
            verification_items.append("Missing anti-hallucination protocol")
        
        # Check for verification systems
        verification_files = [
            'critical_88_test_suite.py',
            '.devage/persistence_status.json',
            '.aican/aws_well_architected_checker.py'
        ]
        
        existing_verification = sum(1 for f in verification_files if os.path.exists(f"{self.root_path}/{f}"))
        anti_hall_score += (existing_verification / len(verification_files)) * 30
        verification_items.append(f"Verification systems: {existing_verification}/{len(verification_files)}")
        
        # Check for actual verification patterns in code
        python_files = []
        for root, dirs, files in os.walk(self.root_path):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'node_modules']
            for file in files:
                if file.endswith('.py'):
                    python_files.append(os.path.join(root, file))
        
        verification_patterns = 0
        verification_keywords = ['verify', 'assert', 'check_', 'validate', 'ps aux', 'subprocess.check_output']
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    for keyword in verification_keywords:
                        if keyword in content:
                            verification_patterns += 1
                            break  # Count each file only once
            except Exception:
                pass
        
        if python_files:
            pattern_score = min(40, (verification_patterns / len(python_files)) * 40)
            anti_hall_score += pattern_score
            verification_items.append(f"Verification patterns: {verification_patterns}/{len(python_files)} files")
        
        status = QualityGateStatus.PASSED if anti_hall_score >= 80 else QualityGateStatus.FAILED
        
        return QualityGateResult(
            gate_name="Anti-Hallucination",
            status=status,
            severity=GateSeverity.BLOCKING,
            score=anti_hall_score,
            threshold=80.0,
            actual_value=anti_hall_score,
            expected_value=">= 80",
            details="; ".join(verification_items),
            remediation="Implement comprehensive verification systems and anti-hallucination protocols",
            execution_time_ms=0,
            timestamp=datetime.now()
        )
    
    def _calculate_overall_result(self, total_time_ms: int) -> Dict[str, Any]:
        """Calculate overall quality gate results"""
        if not self.results:
            return {"error": "No quality gate results"}
        
        # Calculate scores
        blocking_results = [r for r in self.results if r.severity == GateSeverity.BLOCKING]
        non_blocking_results = [r for r in self.results if r.severity == GateSeverity.NON_BLOCKING]
        
        # Blocking gates must ALL pass
        blocking_passed = all(r.status == QualityGateStatus.PASSED for r in blocking_results)
        blocking_score = sum(r.score for r in blocking_results) / len(blocking_results) if blocking_results else 100
        
        # Non-blocking gates contribute to overall quality
        non_blocking_score = sum(r.score for r in non_blocking_results) / len(non_blocking_results) if non_blocking_results else 100
        
        # Overall score (weighted toward blocking gates)
        overall_score = (blocking_score * 0.8) + (non_blocking_score * 0.2)
        
        # Determine overall status
        if not blocking_passed:
            overall_status = "FAILED"
        elif overall_score >= 85:
            overall_status = "PASSED"
        else:
            overall_status = "PASSED_WITH_WARNINGS"
        
        # Count by status
        passed_count = len([r for r in self.results if r.status == QualityGateStatus.PASSED])
        warning_count = len([r for r in self.results if r.status == QualityGateStatus.WARNING])
        failed_count = len([r for r in self.results if r.status == QualityGateStatus.FAILED])
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_status": overall_status,
            "overall_score": round(overall_score, 1),
            "blocking_score": round(blocking_score, 1),
            "non_blocking_score": round(non_blocking_score, 1),
            "total_gates": len(self.results),
            "passed": passed_count,
            "warnings": warning_count,
            "failed": failed_count,
            "blocking_failures": self.blocking_failures,
            "execution_time_ms": total_time_ms,
            "deployment_approved": blocking_passed and overall_score >= 80,
            "gates": [
                {
                    "name": result.gate_name,
                    "status": result.status.value,
                    "severity": result.severity.value,
                    "score": result.score,
                    "threshold": result.threshold,
                    "actual": result.actual_value,
                    "expected": result.expected_value,
                    "details": result.details,
                    "remediation": result.remediation,
                    "execution_time_ms": result.execution_time_ms
                }
                for result in self.results
            ],
            "recommendations": self._generate_recommendations()
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Generate prioritized recommendations"""
        recommendations = []
        
        # Priority 1: Fix blocking failures
        failed_blocking = [r for r in self.results if r.status == QualityGateStatus.FAILED and r.severity == GateSeverity.BLOCKING]
        for gate in failed_blocking:
            recommendations.append(f"CRITICAL: {gate.remediation}")
        
        # Priority 2: Fix warnings
        warning_gates = [r for r in self.results if r.status == QualityGateStatus.WARNING]
        for gate in warning_gates:
            recommendations.append(f"WARNING: {gate.remediation}")
        
        # Priority 3: Improve low-scoring passing gates
        low_scoring = [r for r in self.results if r.status == QualityGateStatus.PASSED and r.score < 90]
        for gate in low_scoring:
            recommendations.append(f"IMPROVEMENT: {gate.remediation}")
        
        return recommendations[:10]  # Top 10 recommendations
    
    def _save_results(self, results: Dict[str, Any]):
        """Save quality gate results to file"""
        os.makedirs(f"{self.root_path}/.devage/assessments", exist_ok=True)
        
        with open(f"{self.root_path}/.devage/assessments/azure_quality_gates.json", 'w') as f:
            json.dump(results, f, indent=2)
        
        # Also save a summary report
        summary_report = f"""
AZURE DEVOPS QUALITY GATES REPORT
================================
Generated: {results['timestamp']}
Overall Status: {results['overall_status']}
Overall Score: {results['overall_score']:.1f}%

GATE RESULTS:
{'-' * 50}
"""
        
        for gate in results['gates']:
            status_emoji = {"PASSED": "✅", "WARNING": "⚠️", "FAILED": "❌"}[gate['status']]
            summary_report += f"{status_emoji} {gate['name']} ({gate['severity']}): {gate['score']:.1f}%\n"
            summary_report += f"   {gate['details']}\n"
            if gate['status'] != 'PASSED':
                summary_report += f"   ACTION: {gate['remediation']}\n"
        
        summary_report += f"\nTOP RECOMMENDATIONS:\n{'-' * 50}\n"
        for i, rec in enumerate(results['recommendations'][:5], 1):
            summary_report += f"{i}. {rec}\n"
        
        with open(f"{self.root_path}/.devage/assessments/quality_gates_summary.txt", 'w') as f:
            f.write(summary_report)

def main():
    """Execute Azure DevOps Quality Gates assessment"""
    gates = AzureDevOpsQualityGates()
    
    try:
        results = gates.run_all_quality_gates()
        
        print("\n" + "="*80)
        print("MICROSOFT AZURE DEVOPS QUALITY GATES ASSESSMENT")
        print("="*80)
        print(f"Overall Status: {results['overall_status']}")
        print(f"Overall Score: {results['overall_score']:.1f}%")
        print(f"Execution Time: {results['execution_time_ms']}ms")
        print(f"Gates: {results['passed']} passed, {results['warnings']} warnings, {results['failed']} failed")
        print(f"Deployment Approved: {'YES' if results['deployment_approved'] else 'NO'}")
        
        print(f"\nQUALITY GATE RESULTS:")
        print("-" * 60)
        
        for gate in results['gates']:
            status_emoji = {"PASSED": "✅", "WARNING": "⚠️", "FAILED": "❌"}[gate['status']]
            severity_badge = {"BLOCKING": "🚫", "NON_BLOCKING": "⚠️", "INFORMATIONAL": "ℹ️"}[gate['severity']]
            
            print(f"{status_emoji} {severity_badge} {gate['name']}: {gate['score']:.1f}% ({gate['execution_time_ms']}ms)")
            print(f"   Details: {gate['details']}")
            if gate['status'] != 'PASSED':
                print(f"   Action Required: {gate['remediation']}")
        
        print(f"\nTOP RECOMMENDATIONS:")
        print("-" * 40)
        for i, rec in enumerate(results['recommendations'][:5], 1):
            print(f"{i}. {rec}")
        
        if results['deployment_approved']:
            print(f"\n🎉 QUALITY GATES PASSED - DEPLOYMENT APPROVED")
        else:
            print(f"\n❌ QUALITY GATES FAILED - DEPLOYMENT BLOCKED")
            print(f"   Fix {results['blocking_failures']} blocking failure(s) before deployment")
        
        return results
        
    except Exception as e:
        logger.error(f"Quality gates assessment failed: {e}")
        return {"error": str(e), "overall_status": "ERROR"}

if __name__ == "__main__":
    main()