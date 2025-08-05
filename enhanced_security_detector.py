#!/usr/bin/env python3
"""
Enhanced Security Detection System
Applies Best of N Pattern for accurate security vulnerability detection
"""

import ast
import re
import asyncio
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass


@dataclass
class SecurityIssue:
    """Represents a security vulnerability"""
    type: str
    severity: str
    description: str
    line: int
    function: str = ""


class EnhancedSecurityDetector:
    """
    Enhanced security detector using multiple detection strategies (Best of N Pattern)
    """
    
    def __init__(self):
        self.detection_strategies = [
            self._ast_based_detection,
            self._regex_based_detection,
            self._hybrid_detection
        ]
    
    async def detect_vulnerabilities(self, code: str) -> List[SecurityIssue]:
        """
        Use Best of N Pattern to detect vulnerabilities using multiple strategies
        """
        all_results = []
        
        # Run all detection strategies
        for strategy in self.detection_strategies:
            try:
                results = await strategy(code)
                all_results.extend(results)
            except Exception as e:
                print(f"Strategy failed: {e}")
                continue
        
        # Deduplicate and merge results
        unique_issues = self._deduplicate_issues(all_results)
        return unique_issues
    
    async def _ast_based_detection(self, code: str) -> List[SecurityIssue]:
        """Strategy 1: AST-based detection"""
        issues = []
        
        try:
            tree = ast.parse(code)
            
            for node in ast.walk(tree):
                # Enhanced pickle detection
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Attribute):
                        # pickle.loads(), pickle.load(), etc.
                        if (isinstance(node.func.value, ast.Name) and 
                            node.func.value.id == 'pickle' and
                            node.func.attr in ['loads', 'load', 'dumps', 'dump']):
                            issues.append(SecurityIssue(
                                type="pickle",
                                severity="critical",
                                description=f"pickle.{node.func.attr}() can execute arbitrary code",
                                line=node.lineno,
                                function=f"pickle.{node.func.attr}"
                            ))
                    
                    # Direct function calls
                    elif isinstance(node.func, ast.Name):
                        if node.func.id == 'eval':
                            issues.append(SecurityIssue(
                                type="eval",
                                severity="critical",
                                description="eval() can execute arbitrary code",
                                line=node.lineno,
                                function="eval"
                            ))
                        elif node.func.id == 'exec':
                            issues.append(SecurityIssue(
                                type="exec",
                                severity="critical",
                                description="exec() can execute arbitrary code",
                                line=node.lineno,
                                function="exec"
                            ))
                
                # Subprocess detection
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    if (isinstance(node.func.value, ast.Name) and 
                        node.func.value.id == 'subprocess'):
                        # Check for shell=True in keywords
                        for keyword in node.keywords:
                            if (keyword.arg == 'shell' and 
                                isinstance(keyword.value, ast.Constant) and 
                                keyword.value.value is True):
                                issues.append(SecurityIssue(
                                    type="subprocess",
                                    severity="high",
                                    description="subprocess with shell=True can lead to command injection",
                                    line=node.lineno,
                                    function=f"subprocess.{node.func.attr}"
                                ))
        
        except SyntaxError:
            # Let other strategies handle syntax errors
            pass
        
        return issues
    
    async def _regex_based_detection(self, code: str) -> List[SecurityIssue]:
        """Strategy 2: Regex-based detection"""
        issues = []
        lines = code.split('\n')
        
        patterns = {
            'pickle': {
                'pattern': r'pickle\.(loads?|dumps?)\s*\(',
                'severity': 'critical',
                'description': 'pickle operation detected'
            },
            'eval': {
                'pattern': r'(?<![\'"#])\beval\s*\(',
                'severity': 'critical',
                'description': 'eval() usage detected'
            },
            'exec': {
                'pattern': r'(?<![\'"#])\bexec\s*\(',
                'severity': 'critical',
                'description': 'exec() usage detected'
            },
            'subprocess': {
                'pattern': r'subprocess\.\w+\([^)]*shell\s*=\s*True',
                'severity': 'high',
                'description': 'subprocess with shell=True detected'
            }
        }
        
        for vuln_type, config in patterns.items():
            for line_num, line in enumerate(lines, 1):
                if re.search(config['pattern'], line):
                    issues.append(SecurityIssue(
                        type=vuln_type,
                        severity=config['severity'],
                        description=config['description'],
                        line=line_num
                    ))
        
        return issues
    
    async def _hybrid_detection(self, code: str) -> List[SecurityIssue]:
        """Strategy 3: Hybrid detection combining AST and regex"""
        issues = []
        
        # First, check imports to see what modules are used
        imported_modules = set()
        
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported_modules.add(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imported_modules.add(node.module)
        except SyntaxError:
            pass
        
        # Enhanced detection based on imports
        if 'pickle' in imported_modules:
            # If pickle is imported, be extra vigilant about pickle calls
            lines = code.split('\n')
            for line_num, line in enumerate(lines, 1):
                if re.search(r'pickle\.(loads?|dumps?)\s*\(', line):
                    issues.append(SecurityIssue(
                        type="pickle",
                        severity="critical",
                        description="pickle usage with imported module",
                        line=line_num,
                        function="pickle"
                    ))
        
        return issues
    
    def _deduplicate_issues(self, issues: List[SecurityIssue]) -> List[SecurityIssue]:
        """Deduplicate issues from multiple strategies"""
        seen = set()
        unique_issues = []
        
        for issue in issues:
            # Create a unique key for each issue
            key = (issue.type, issue.line, issue.severity)
            if key not in seen:
                seen.add(key)
                unique_issues.append(issue)
        
        return unique_issues


async def test_enhanced_detector():
    """Test the enhanced detector with the failing test cases"""
    detector = EnhancedSecurityDetector()
    
    # Test case 1: pickle vulnerability
    pickle_code = '''
import pickle

def load_data(data):
    obj = pickle.loads(data)  # Dangerous deserialization
    return obj
'''
    
    print("Testing pickle detection:")
    issues = await detector.detect_vulnerabilities(pickle_code)
    for issue in issues:
        print(f"  - {issue.type}: {issue.description} (line {issue.line})")
    
    # Test case 2: multiple vulnerabilities
    multi_vuln_code = '''
import subprocess
import pickle

def dangerous_function(user_input, data):
    # Multiple security issues
    result1 = eval(user_input)
    exec("print('executing')")
    obj = pickle.loads(data)
    subprocess.call(user_input, shell=True)
    return result1, obj
'''
    
    print("\nTesting multiple vulnerabilities:")
    issues = await detector.detect_vulnerabilities(multi_vuln_code)
    detected_types = [issue.type for issue in issues]
    print(f"  Detected types: {sorted(set(detected_types))}")
    
    return issues


if __name__ == "__main__":
    asyncio.run(test_enhanced_detector())
