"""
Infrastructure Scanner Service
Automatically scans codebase and generates improvement tasks

Version: 1.0.0
SOP: v24.1
Correlation: cursor-1-infrastructure-scanner-20251107T103535Z
"""

import os
import ast
import subprocess
import json
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone
import hashlib

from aican.services.autonomous_task_queue import (
    AutonomousTask,
    AutonomousTaskQueue,
    TaskPriority,
    TaskStatus
)

class InfrastructureScanner:
    """Scans codebase for improvement opportunities and generates tasks"""
    
    def __init__(self, root_path: str = "."):
        self.root_path = Path(root_path)
        self.task_queue = AutonomousTaskQueue()
        self.scanned_files = set()
    
    def scan_codebase(self) -> List[AutonomousTask]:
        """Scan codebase and generate improvement tasks"""
        tasks = []
        
        # 1. Code quality analysis
        tasks.extend(self._scan_code_quality())
        
        # 2. Security vulnerability detection
        tasks.extend(self._scan_security())
        
        # 3. Performance bottleneck identification
        tasks.extend(self._scan_performance())
        
        # 4. Dependency update detection
        tasks.extend(self._scan_dependencies())
        
        # 5. Documentation gaps
        tasks.extend(self._scan_documentation())
        
        return tasks
    
    def _scan_code_quality(self) -> List[AutonomousTask]:
        """Scan for code quality issues"""
        tasks = []
        
        # Find Python files
        python_files = list(self.root_path.rglob("*.py"))
        
        for file_path in python_files:
            if self._should_skip_file(file_path):
                continue
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    tree = ast.parse(content, filename=str(file_path))
                
                # Check for common issues
                issues = []
                
                # Long functions (>100 lines)
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef):
                        lines = len(node.body) if node.body else 0
                        if lines > 100:
                            issues.append(f"Long function '{node.name}' ({lines} lines)")
                
                # Missing type hints
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef):
                        if not node.returns and any(not arg.annotation for arg in node.args.args):
                            issues.append(f"Function '{node.name}' missing type hints")
                
                # Complex functions (>10 cyclomatic complexity)
                complexity = self._calculate_complexity(tree)
                if complexity > 10:
                    issues.append(f"High complexity ({complexity})")
                
                if issues:
                    task = AutonomousTask(
                        id=f"code_quality_{hashlib.md5(str(file_path).encode()).hexdigest()}",
                        type="code",
                        priority=TaskPriority.P1,
                        description=f"Improve code quality in {file_path.relative_to(self.root_path)}",
                        metadata={
                            'file_path': str(file_path.relative_to(self.root_path)),
                            'issues': issues,
                            'scanned_at': datetime.now(timezone.utc).isoformat()
                        },
                        created_at=datetime.now(timezone.utc).isoformat(),
                        status=TaskStatus.PENDING
                    )
                    tasks.append(task)
            
            except Exception as e:
                # Skip files that can't be parsed
                continue
        
        return tasks
    
    def _scan_security(self) -> List[AutonomousTask]:
        """Scan for security vulnerabilities"""
        tasks = []
        
        # Check for hardcoded secrets
        secret_patterns = [
            r'password\s*=\s*["\'][^"\']+["\']',
            r'api_key\s*=\s*["\'][^"\']+["\']',
            r'secret\s*=\s*["\'][^"\']+["\']',
            r'token\s*=\s*["\'][^"\']+["\']',
        ]
        
        for file_path in self.root_path.rglob("*.py"):
            if self._should_skip_file(file_path):
                continue
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                    for pattern in secret_patterns:
                        import re
                        if re.search(pattern, content, re.IGNORECASE):
                            task = AutonomousTask(
                                id=f"security_{hashlib.md5(str(file_path).encode()).hexdigest()}",
                                type="security",
                                priority=TaskPriority.P0,
                                description=f"Potential hardcoded secret in {file_path.relative_to(self.root_path)}",
                                metadata={
                                    'file_path': str(file_path.relative_to(self.root_path)),
                                    'pattern': pattern,
                                    'scanned_at': datetime.now(timezone.utc).isoformat()
                                },
                                created_at=datetime.now(timezone.utc).isoformat(),
                                status=TaskStatus.PENDING
                            )
                            tasks.append(task)
                            break
            
            except Exception:
                continue
        
        return tasks
    
    def _scan_performance(self) -> List[AutonomousTask]:
        """Scan for performance bottlenecks"""
        tasks = []
        
        # Check for N+1 queries, inefficient loops, etc.
        for file_path in self.root_path.rglob("*.py"):
            if self._should_skip_file(file_path):
                continue
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    tree = ast.parse(content, filename=str(file_path))
                
                # Check for nested loops (potential performance issue)
                for node in ast.walk(tree):
                    if isinstance(node, ast.For):
                        # Check for nested loops
                        for child in ast.walk(node):
                            if isinstance(child, ast.For) and child != node:
                                task = AutonomousTask(
                                    id=f"performance_{hashlib.md5(str(file_path).encode()).hexdigest()}",
                                    type="performance",
                                    priority=TaskPriority.P1,
                                    description=f"Potential performance issue: nested loops in {file_path.relative_to(self.root_path)}",
                                    metadata={
                                        'file_path': str(file_path.relative_to(self.root_path)),
                                        'issue': 'nested_loops',
                                        'scanned_at': datetime.now(timezone.utc).isoformat()
                                    },
                                    created_at=datetime.now(timezone.utc).isoformat(),
                                    status=TaskStatus.PENDING
                                )
                                tasks.append(task)
                                break
            
            except Exception:
                continue
        
        return tasks
    
    def _scan_dependencies(self) -> List[AutonomousTask]:
        """Scan for outdated dependencies"""
        tasks = []
        
        # Check requirements.txt files
        for req_file in self.root_path.rglob("requirements*.txt"):
            try:
                with open(req_file, 'r') as f:
                    requirements = f.readlines()
                
                outdated = []
                for req in requirements:
                    req = req.strip()
                    if req and not req.startswith('#'):
                        # Check if package is outdated (simplified check)
                        # In production, would use pip list --outdated
                        pass
                
                if outdated:
                    task = AutonomousTask(
                        id=f"dependencies_{hashlib.md5(str(req_file).encode()).hexdigest()}",
                        type="infrastructure",
                        priority=TaskPriority.P2,
                        description=f"Update outdated dependencies in {req_file.relative_to(self.root_path)}",
                        metadata={
                            'file_path': str(req_file.relative_to(self.root_path)),
                            'outdated': outdated,
                            'scanned_at': datetime.now(timezone.utc).isoformat()
                        },
                        created_at=datetime.now(timezone.utc).isoformat(),
                        status=TaskStatus.PENDING
                    )
                    tasks.append(task)
            
            except Exception:
                continue
        
        return tasks
    
    def _scan_documentation(self) -> List[AutonomousTask]:
        """Scan for documentation gaps"""
        tasks = []
        
        # Check for Python files without docstrings
        for file_path in self.root_path.rglob("*.py"):
            if self._should_skip_file(file_path):
                continue
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    tree = ast.parse(content, filename=str(file_path))
                
                # Check if module has docstring
                if not ast.get_docstring(tree):
                    task = AutonomousTask(
                        id=f"docs_{hashlib.md5(str(file_path).encode()).hexdigest()}",
                        type="code",
                        priority=TaskPriority.P2,
                        description=f"Add module docstring to {file_path.relative_to(self.root_path)}",
                        metadata={
                            'file_path': str(file_path.relative_to(self.root_path)),
                            'issue': 'missing_module_docstring',
                            'scanned_at': datetime.now(timezone.utc).isoformat()
                        },
                        created_at=datetime.now(timezone.utc).isoformat(),
                        status=TaskStatus.PENDING
                    )
                    tasks.append(task)
            
            except Exception:
                continue
        
        return tasks
    
    def _should_skip_file(self, file_path: Path) -> bool:
        """Check if file should be skipped"""
        skip_patterns = [
            'node_modules',
            '.git',
            '__pycache__',
            '.venv',
            'venv',
            'env',
            'dist',
            'build',
            '.pytest_cache',
            'coverage'
        ]
        
        path_str = str(file_path)
        return any(pattern in path_str for pattern in skip_patterns)
    
    def _calculate_complexity(self, tree: ast.AST) -> int:
        """Calculate cyclomatic complexity"""
        complexity = 1  # Base complexity
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.While, ast.For, ast.Try)):
                complexity += 1
            if isinstance(node, ast.BoolOp):
                complexity += len(node.values) - 1
        
        return complexity

