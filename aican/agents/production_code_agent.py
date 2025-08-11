"""Production-Level Code Agent with AST-based analysis"""
import warnings

import ast
import re
import logging
from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

warnings.warn(
    "aican.agents.production_code_agent is consolidated into ProductionEngineeringAgent (aican.agents.production.engineering_agent).",
    DeprecationWarning,
    stacklevel=2,
)


@dataclass
class SecurityIssue:
    """Structured security issue"""
    severity: str
    issue: str
    line: int
    column: int
    context: str
    recommendation: str


@dataclass
class PerformanceIssue:
    """Structured performance issue"""
    severity: str
    issue: str
    line: int
    complexity: str
    recommendation: str


class SecurityConfig:
    """Configuration for security analysis."""
    
    def __init__(self) -> None:
        self.dangerous_functions = {
            'eval': 'critical',
            'exec': 'critical', 
            'compile': 'high',
            '__import__': 'medium'
        }
        
        self.dangerous_modules = {
            'pickle': ['loads', 'load'],
            'marshal': ['loads', 'load'],
            'subprocess': ['call', 'run', 'Popen']
        }


class ProductionCodeAgent:
    """Production-level code agent with AST-based analysis.
    
    Provides comprehensive code analysis including security, performance,
    and documentation analysis using AST parsing.
    """
    
    def __init__(self, security_config: Optional[SecurityConfig] = None) -> None:
        """Initialize the production code agent.
        
        Args:
            security_config: Optional security configuration, uses default if None
        """
        self.security_config = security_config or SecurityConfig()
        self._analyzers = self._initialize_analyzers()
    
    def _initialize_analyzers(self) -> Dict[str, Any]:
        """Initialize analysis components."""
        return {
            'ast': ASTAnalyzer,
            'security': SecurityAnalyzer,
            'performance': PerformanceAnalyzer,
            'documentation': IntelligentDocGenerator,
            'refactoring': SafeRefactorer
        }
    
    async def _analyze_code(self, code: str) -> Dict[str, Any]:
        """Comprehensive AST-based code analysis with error handling.
        
        Args:
            code: Source code to analyze
            
        Returns:
            Dictionary containing analysis results including complexity,
            issues, and metrics
        """
        if not code or not code.strip():
            return self._empty_analysis_result()
        
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return {
                "syntax_error": str(e),
                "complexity": {"cyclomatic_complexity": 0},
                "issues": [],
                "metrics": {"lines": 0, "functions": 0, "classes": 0}
            }
        
        analyzer = ASTAnalyzer()
        return analyzer.analyze(tree, code)
    
    def _empty_analysis_result(self) -> Dict[str, Any]:
        """Return empty analysis result for invalid code."""
        return {
            "syntax_error": "Empty or invalid code",
            "complexity": {"cyclomatic_complexity": 0},
            "issues": [],
            "metrics": {"lines": 0, "functions": 0, "classes": 0}
        }
    
    async def _check_security(self, code: str, language: str) -> List[SecurityIssue]:
        """AST-based security analysis with language validation.
        
        Args:
            code: Source code to analyze
            language: Programming language (currently supports 'python')
            
        Returns:
            List of identified security issues
        """
        if language.lower() != "python":
            return []
            
        if not code or not code.strip():
            return []
            
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return []
        
        security_analyzer = SecurityAnalyzer(code, self.security_config)
        return security_analyzer.analyze(tree)
    
    async def _check_performance(self, code: str, language: str) -> List[PerformanceIssue]:
        """AST-based performance analysis"""
        if language != "python":
            return []
            
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return []
        
        performance_analyzer = PerformanceAnalyzer(code)
        return performance_analyzer.analyze(tree)
    
    async def _generate_documentation(self, code: str) -> Dict[str, Any]:
        """Intelligent documentation generation"""
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return {"documented_code": code, "functions_documented": 0}
        
        doc_generator = IntelligentDocGenerator(code)
        return doc_generator.generate_docs(tree)
    
    async def _refactor_code(self, code: str) -> Dict[str, Any]:
        """Safe AST-based code refactoring"""
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return {"refactored_code": code, "changes": []}
        
        refactorer = SafeRefactorer(code)
        return refactorer.refactor(tree)


class ASTAnalyzer(ast.NodeVisitor):
    """AST-based code analysis"""
    
    def __init__(self):
        self.complexity = 1
        self.functions = 0
        self.classes = 0
        self.issues = []
    
    def analyze(self, tree: ast.AST, code: str) -> Dict[str, Any]:
        """Analyze AST and return metrics"""
        self.visit(tree)
        
        lines = code.split('\n')
        loc = len([l for l in lines if l.strip() and not l.strip().startswith('#')])
        
        return {
            "complexity": {"cyclomatic_complexity": self.complexity},
            "issues": self.issues,
            "metrics": {
                "lines": loc,
                "functions": self.functions,
                "classes": self.classes
            }
        }
    
    def visit_FunctionDef(self, node):
        self.functions += 1
        self.generic_visit(node)
    
    def visit_AsyncFunctionDef(self, node):
        self.functions += 1
        self.generic_visit(node)
    
    def visit_ClassDef(self, node):
        self.classes += 1
        self.generic_visit(node)
    
    def visit_If(self, node):
        self.complexity += 1
        self.generic_visit(node)
    
    def visit_For(self, node):
        self.complexity += 1
        self.generic_visit(node)
    
    def visit_While(self, node):
        self.complexity += 1
        self.generic_visit(node)
    
    def visit_ExceptHandler(self, node):
        self.complexity += 1
        self.generic_visit(node)


class SecurityAnalyzer(ast.NodeVisitor):
    """AST-based security analysis with configurable rules.
    
    Analyzes Python AST for security vulnerabilities including
    dangerous function calls, unsafe module usage, and shell injection risks.
    """
    
    def __init__(self, code: str, security_config: SecurityConfig) -> None:
        """Initialize security analyzer.
        
        Args:
            code: Source code to analyze
            security_config: Security configuration with rules
        """
        self.code = code
        self.lines = code.split('\n')
        self.issues: List[SecurityIssue] = []
        self.config = security_config
        
    def analyze(self, tree: ast.AST) -> List[SecurityIssue]:
        """Analyze AST for security issues"""
        self.visit(tree)
        return self.issues
    
    def visit_Call(self, node: ast.Call) -> None:
        """Check function calls for security issues.
        
        Args:
            node: AST call node to analyze
        """
        # Check direct dangerous functions
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            if func_name in self.config.dangerous_functions:
                severity = self.config.dangerous_functions[func_name]
                self.issues.append(SecurityIssue(
                    severity=severity,
                    issue=f'Use of {func_name}() is a security risk',
                    line=node.lineno,
                    column=node.col_offset,
                    context=self._get_line_context(node.lineno),
                    recommendation=f'Replace {func_name}() with safer alternatives'
                ))
        
        # Check module.function calls
        elif isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name):
                module_name = node.func.value.id
                func_name = node.func.attr
                
                # Check dangerous module functions
                if module_name in self.config.dangerous_modules:
                    dangerous_funcs = self.config.dangerous_modules[module_name]
                    if func_name in dangerous_funcs:
                        severity = 'high' if module_name == 'pickle' else 'medium'
                        issue_msg = self._get_module_security_message(module_name, func_name)
                        recommendation = self._get_module_security_recommendation(module_name)
                        
                        self.issues.append(SecurityIssue(
                            severity=severity,
                            issue=issue_msg,
                            line=node.lineno,
                            column=node.col_offset,
                            context=self._get_line_context(node.lineno),
                            recommendation=recommendation
                        ))
                
                # Special handling for subprocess with shell=True
                if module_name == 'subprocess' and func_name in ['call', 'run', 'Popen']:
                    self._check_subprocess_shell(node)
        
        self.generic_visit(node)
    
    def _get_module_security_message(self, module_name: str, func_name: str) -> str:
        """Get security message for dangerous module function."""
        messages = {
            'pickle': f'Pickle.{func_name}() can execute arbitrary code',
            'marshal': f'Marshal.{func_name}() can execute arbitrary code',
            'subprocess': f'Subprocess.{func_name}() can be dangerous'
        }
        return messages.get(module_name, f'{module_name}.{func_name}() may be unsafe')
    
    def _get_module_security_recommendation(self, module_name: str) -> str:
        """Get security recommendation for dangerous module."""
        recommendations = {
            'pickle': 'Use json or other safer serialization methods',
            'marshal': 'Use json or other safer serialization methods',
            'subprocess': 'Validate all inputs and use shell=False'
        }
        return recommendations.get(module_name, 'Review usage for security implications')
    
    def _check_subprocess_shell(self, node: ast.Call) -> None:
        """Check subprocess calls for shell=True."""
        for keyword in node.keywords:
            if keyword.arg == 'shell' and isinstance(keyword.value, ast.Constant):
                if keyword.value.value is True:
                    self.issues.append(SecurityIssue(
                        severity='critical',
                        issue='subprocess with shell=True is dangerous',
                        line=node.lineno,
                        column=node.col_offset,
                        context=self._get_line_context(node.lineno),
                        recommendation='Use shell=False or validate inputs'
                    ))
    
    def _get_line_context(self, line_no: int) -> str:
        """Get context around the line with bounds checking.
        
        Args:
            line_no: Line number to get context for
            
        Returns:
            String containing the line content or empty string if invalid
        """
        if 1 <= line_no <= len(self.lines):
            return self.lines[line_no - 1].strip()
        return ""


class PerformanceAnalyzer(ast.NodeVisitor):
    """AST-based performance analysis"""
    
    def __init__(self, code: str):
        self.code = code
        self.lines = code.split('\n')
        self.issues: List[PerformanceIssue] = []
        self.loop_depth = 0
        self.max_loop_depth = 0
        
    def analyze(self, tree: ast.AST) -> List[PerformanceIssue]:
        """Analyze AST for performance issues"""
        self.visit(tree)
        
        # Check for excessive loop nesting
        if self.max_loop_depth >= 3:
            self.issues.append(PerformanceIssue(
                severity='high',
                issue=f'Loop nesting depth of {self.max_loop_depth} detected',
                line=0,  # Would need to track specific location
                complexity='O(n^' + str(self.max_loop_depth) + ')',
                recommendation='Consider algorithm optimization or caching'
            ))
        
        return self.issues
    
    def visit_For(self, node):
        self.loop_depth += 1
        self.max_loop_depth = max(self.max_loop_depth, self.loop_depth)
        self.generic_visit(node)
        self.loop_depth -= 1
    
    def visit_While(self, node):
        self.loop_depth += 1
        self.max_loop_depth = max(self.max_loop_depth, self.loop_depth)
        self.generic_visit(node)
        self.loop_depth -= 1


class IntelligentDocGenerator(ast.NodeVisitor):
    """Intelligent documentation generator"""
    
    def __init__(self, code: str):
        self.code = code
        self.lines = code.split('\n')
        self.functions_to_document = []
        
    def generate_docs(self, tree: ast.AST) -> Dict[str, Any]:
        """Generate intelligent documentation"""
        self.visit(tree)
        
        if not self.functions_to_document:
            return {"documented_code": self.code, "functions_documented": 0}
        
        # Apply documentation improvements
        documented_lines = self.lines.copy()
        functions_documented = 0
        
        # Sort by line number in reverse to maintain line numbers
        self.functions_to_document.sort(key=lambda x: x['line'], reverse=True)
        
        for func_info in self.functions_to_document:
            docstring = self._generate_intelligent_docstring(func_info)
            insert_line = func_info['line']  # Line after function definition
            
            # Insert docstring with proper indentation
            indent = ' ' * (func_info['indent'] + 4)
            docstring_lines = [
                f'{indent}"""',
                f'{indent}{docstring}',
                f'{indent}"""'
            ]
            
            # Insert in reverse order
            for i, doc_line in enumerate(docstring_lines):
                documented_lines.insert(insert_line + i, doc_line)
            
            functions_documented += 1
        
        return {
            "documented_code": '\n'.join(documented_lines),
            "functions_documented": functions_documented
        }
    
    def visit_FunctionDef(self, node):
        """Check if function needs documentation"""
        # Check if function already has docstring
        has_docstring = (
            node.body and 
            isinstance(node.body[0], ast.Expr) and 
            isinstance(node.body[0].value, ast.Str)
        )
        
        if not has_docstring:
            # Analyze function to generate appropriate documentation
            func_info = self._analyze_function(node)
            if func_info:
                self.functions_to_document.append(func_info)
        
        self.generic_visit(node)
    
    def visit_AsyncFunctionDef(self, node):
        """Check async functions too"""
        self.visit_FunctionDef(node)
    
    def _analyze_function(self, node: ast.FunctionDef) -> Optional[Dict[str, Any]]:
        """Analyze function to determine documentation needs"""
        # Skip private functions with obvious names
        if node.name.startswith('_') and len(node.name) > 10:
            return None
            
        # Skip test functions
        if node.name.startswith('test_'):
            return None
        
        # Get function signature info
        args = [arg.arg for arg in node.args.args]
        returns_value = self._has_return_statement(node)
        
        # Calculate indentation
        line_content = self.lines[node.lineno - 1] if node.lineno <= len(self.lines) else ""
        indent = len(line_content) - len(line_content.lstrip())
        
        return {
            'name': node.name,
            'line': node.lineno,
            'indent': indent,
            'args': args,
            'returns': returns_value,
            'node': node
        }
    
    def _generate_intelligent_docstring(self, func_info: Dict[str, Any]) -> str:
        """Generate intelligent docstring based on function analysis"""
        name = func_info['name']
        args = func_info['args']
        returns = func_info['returns']
        
        # Generate description based on function name
        description = self._generate_description(name, args, returns)
        
        # Add parameter documentation if function has parameters
        if args and len(args) > 1:  # Skip 'self' only functions
            param_docs = []
            for arg in args:
                if arg != 'self':
                    param_docs.append(f"    {arg}: {self._guess_param_type(arg)}")
            
            if param_docs:
                description += f"\n\nArgs:\n" + "\n".join(param_docs)
        
        # Add return documentation if function returns something
        if returns:
            description += f"\n\nReturns:\n    {self._guess_return_type(name)}"
        
        return description
    
    def _generate_description(self, name: str, args: List[str], returns: bool) -> str:
        """Generate description based on function name and signature"""
        # Convert snake_case to words
        words = name.replace('_', ' ')
        
        # Common patterns
        if name.startswith('get_'):
            return f"Get {words[4:]}"
        elif name.startswith('set_'):
            return f"Set {words[4:]}"
        elif name.startswith('create_'):
            return f"Create {words[7:]}"
        elif name.startswith('delete_'):
            return f"Delete {words[7:]}"
        elif name.startswith('update_'):
            return f"Update {words[7:]}"
        elif name.startswith('is_') or name.startswith('has_'):
            return f"Check if {words[3:] if name.startswith('is_') else words[4:]}"
        elif name.startswith('calculate_'):
            return f"Calculate {words[10:]}"
        elif name.startswith('process_'):
            return f"Process {words[8:]}"
        elif name.startswith('validate_'):
            return f"Validate {words[9:]}"
        else:
            # Generic description
            return f"{words.capitalize()}"
    
    def _guess_param_type(self, param_name: str) -> str:
        """Guess parameter type from name"""
        if 'id' in param_name.lower():
            return "Identifier"
        elif 'name' in param_name.lower():
            return "Name string"
        elif 'path' in param_name.lower():
            return "File path"
        elif 'data' in param_name.lower():
            return "Data to process"
        elif 'config' in param_name.lower():
            return "Configuration"
        else:
            return "Parameter"
    
    def _guess_return_type(self, func_name: str) -> str:
        """Guess return type from function name"""
        if func_name.startswith('is_') or func_name.startswith('has_'):
            return "bool: True if condition met"
        elif func_name.startswith('get_'):
            return "Retrieved value"
        elif func_name.startswith('create_'):
            return "Created object"
        elif func_name.startswith('calculate_'):
            return "Calculated result"
        else:
            return "Result of operation"
    
    def _has_return_statement(self, node: ast.FunctionDef) -> bool:
        """Check if function has non-None return statements"""
        for child in ast.walk(node):
            if isinstance(child, ast.Return) and child.value is not None:
                return True
        return False


class SafeRefactorer:
    """Safe AST-based code refactoring"""
    
    def __init__(self, code: str):
        self.code = code
        
    def refactor(self, tree: ast.AST) -> Dict[str, Any]:
        """Safely refactor code with AST manipulation"""
        # For now, return original code - will implement specific refactoring
        return {
            "refactored_code": self.code,
            "changes": []
        }
