#!/usr/bin/env python3
"""
Production Code Improver Agent
Advanced code quality improvement and optimization for production environments.
"""

import ast
import re
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import logging


@dataclass
class CodeImprovement:
    """Represents a code improvement applied."""
    improvement_type: str
    category: str
    original_code: str
    improved_code: str
    line_number: int
    description: str
    quality_impact: float
    confidence: float


@dataclass
class ImprovementResult:
    """Result of code improvement process."""
    file_path: str
    original_quality_score: float
    improved_quality_score: float
    improvements_applied: List[CodeImprovement]
    suggestions: List[str]
    performance_gains: Dict[str, Any]
    timestamp: datetime


class ProductionCodeImprover:
    """
    Production-grade code quality improver.
    Implements safe code transformations and optimizations.
    """
    
    def __init__(self):
        self.logger = logging.getLogger("ProductionCodeImprover")
        
        # Code improvement patterns
        self.improvements = {
            'add_docstrings': {
                'category': 'documentation',
                'description': 'Add missing docstrings to functions and classes',
                'priority': 'high',
                'apply_function': self._add_docstrings
            },
            'optimize_imports': {
                'category': 'structure',
                'description': 'Optimize and organize import statements',
                'priority': 'medium',
                'apply_function': self._optimize_imports
            },
            'add_type_hints': {
                'category': 'type_safety',
                'description': 'Add type hints to function parameters and returns',
                'priority': 'high',
                'apply_function': self._add_type_hints
            },
            'improve_error_handling': {
                'category': 'reliability',
                'description': 'Improve error handling and exception management',
                'priority': 'high',
                'apply_function': self._improve_error_handling
            },
            'optimize_loops': {
                'category': 'performance',
                'description': 'Optimize loop constructs for better performance',
                'priority': 'medium',
                'apply_function': self._optimize_loops
            },
            'add_logging': {
                'category': 'observability',
                'description': 'Add structured logging for better observability',
                'priority': 'medium',
                'apply_function': self._add_logging
            }
        }
    
    async def improve_code(self, code: str, file_path: str, options: Optional[Dict[str, Any]] = None) -> Tuple[ImprovementResult, str]:
        """
        Improve code quality with various enhancements.
        """
        self.logger.info(f"Improving code quality: {file_path}")
        
        options = options or {}
        improvements_applied = []
        suggestions = []
        improved_code = code
        
        # Calculate original quality score
        original_quality = await self._calculate_quality_score(code)
        
        try:
            # Parse the code to AST for analysis
            tree = ast.parse(code)
            
            # Apply improvements based on options and priorities
            for improvement_type, config in self.improvements.items():
                if options.get(f'enable_{improvement_type}', True):
                    try:
                        improvement_result = await config['apply_function'](
                            improved_code, tree, file_path
                        )
                        
                        if improvement_result['applied']:
                            improvements_applied.extend(improvement_result['improvements'])
                            improved_code = improvement_result['code']
                            suggestions.extend(improvement_result.get('suggestions', []))
                            
                            # Update AST for next improvements
                            tree = ast.parse(improved_code)
                            
                    except Exception as e:
                        self.logger.error(f"Error applying {improvement_type}: {e}")
                        suggestions.append(f"Could not apply {improvement_type}: {str(e)}")
            
        except SyntaxError as e:
            self.logger.error(f"Syntax error in {file_path}: {e}")
            suggestions.append(f"Fix syntax error at line {e.lineno}: {e.msg}")
        
        # Calculate improved quality score
        improved_quality = await self._calculate_quality_score(improved_code)
        
        # Calculate performance gains
        performance_gains = await self._estimate_performance_gains(improvements_applied)
        
        result = ImprovementResult(
            file_path=file_path,
            original_quality_score=original_quality,
            improved_quality_score=improved_quality,
            improvements_applied=improvements_applied,
            suggestions=suggestions,
            performance_gains=performance_gains,
            timestamp=datetime.now()
        )
        
        return result, improved_code
    
    async def _calculate_quality_score(self, code: str) -> float:
        """Calculate code quality score based on various metrics."""
        score = 100.0
        
        try:
            tree = ast.parse(code)
            
            # Metrics that affect quality score
            functions_without_docstrings = 0
            functions_without_type_hints = 0
            long_functions = 0
            nested_complexity = 0
            total_functions = 0
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    total_functions += 1
                    
                    # Check for missing docstring
                    if not ast.get_docstring(node):
                        functions_without_docstrings += 1
                    
                    # Check for missing type hints
                    if not node.returns and not any(arg.annotation for arg in node.args.args):
                        functions_without_type_hints += 1
                    
                    # Check function length
                    if hasattr(node, 'end_lineno') and hasattr(node, 'lineno'):
                        length = (node.end_lineno or 0) - node.lineno
                        if length > 50:
                            long_functions += 1
                    
                    # Check nesting complexity
                    complexity = self._calculate_function_complexity(node)
                    if complexity > 10:
                        nested_complexity += 1
            
            # Apply penalties
            if total_functions > 0:
                score -= (functions_without_docstrings / total_functions) * 20
                score -= (functions_without_type_hints / total_functions) * 15
                score -= (long_functions / total_functions) * 10
                score -= (nested_complexity / total_functions) * 15
            
            # Additional checks
            lines = code.split('\n')
            if len(lines) > 1000:
                score -= 5  # Large file penalty
            
            # Check for basic error handling
            has_error_handling = any('try:' in line for line in lines)
            if not has_error_handling and total_functions > 3:
                score -= 10
            
        except SyntaxError:
            score = 0  # Syntax errors result in zero quality
        except Exception as e:
            self.logger.error(f"Error calculating quality score: {e}")
            score = 50  # Default score on calculation error
        
        return max(0, min(100, score))
    
    def _calculate_function_complexity(self, node: ast.FunctionDef) -> int:
        """Calculate cyclomatic complexity for a function."""
        complexity = 1  # Base complexity
        
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, ast.With):
                complexity += 1
        
        return complexity
    
    async def _add_docstrings(self, code: str, tree: ast.AST, file_path: str) -> Dict[str, Any]:
        """Add docstrings to functions and classes without them."""
        improvements = []
        suggestions = []
        improved_code = code
        lines = code.split('\n')
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                if not ast.get_docstring(node):
                    # Generate appropriate docstring
                    if isinstance(node, ast.FunctionDef):
                        docstring = self._generate_function_docstring(node)
                        node_type = "function"
                    else:
                        docstring = self._generate_class_docstring(node)
                        node_type = "class"
                    
                    # Find insertion point (first line after def/class)
                    insert_line = node.lineno
                    indent = self._get_indentation(lines[insert_line - 1]) + "    "
                    
                    # Create docstring lines
                    docstring_lines = [
                        f'{indent}"""',
                        f'{indent}{docstring}',
                        f'{indent}"""'
                    ]
                    
                    # Insert docstring
                    lines[insert_line:insert_line] = docstring_lines
                    
                    improvements.append(CodeImprovement(
                        improvement_type='add_docstrings',
                        category='documentation',
                        original_code=f"# No docstring for {node.name}",
                        improved_code='\n'.join(docstring_lines),
                        line_number=node.lineno,
                        description=f"Added docstring to {node_type} '{node.name}'",
                        quality_impact=5.0,
                        confidence=0.9
                    ))
        
        return {
            'applied': len(improvements) > 0,
            'improvements': improvements,
            'suggestions': suggestions,
            'code': '\n'.join(lines)
        }
    
    def _generate_function_docstring(self, node: ast.FunctionDef) -> str:
        """Generate a basic docstring for a function."""
        # Analyze function to generate appropriate docstring
        has_args = len(node.args.args) > 0
        has_return = any(isinstance(n, ast.Return) for n in ast.walk(node) if isinstance(n, ast.Return))
        
        docstring_parts = [f"{node.name.replace('_', ' ').title()}."]
        
        if has_args:
            docstring_parts.append("\n    \n    Args:")
            for arg in node.args.args:
                if arg.arg != 'self':
                    docstring_parts.append(f"\n        {arg.arg}: Description of {arg.arg}.")
        
        if has_return:
            docstring_parts.append("\n    \n    Returns:")
            docstring_parts.append("\n        Description of return value.")
        
        return ''.join(docstring_parts)
    
    def _generate_class_docstring(self, node: ast.ClassDef) -> str:
        """Generate a basic docstring for a class."""
        return f"{node.name.replace('_', ' ').title()} class.\n    \n    Provides functionality for {node.name.lower()}."
    
    def _get_indentation(self, line: str) -> str:
        """Get the indentation of a line."""
        return line[:len(line) - len(line.lstrip())]
    
    async def _optimize_imports(self, code: str, tree: ast.AST, file_path: str) -> Dict[str, Any]:
        """Optimize import statements."""
        improvements = []
        suggestions = []
        lines = code.split('\n')
        
        # Find all imports
        imports = []
        from_imports = {}
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append((node.lineno, f"import {alias.name}"))
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ''
                if module not in from_imports:
                    from_imports[module] = []
                for alias in node.names:
                    from_imports[module].append(alias.name)
        
        # Check for optimization opportunities
        if len(imports) > 1:
            suggestions.append("Consider organizing imports in alphabetical order")
        
        if len(from_imports) > 3:
            suggestions.append("Consider grouping related from imports")
        
        return {
            'applied': False,  # Conservative approach - suggest rather than auto-fix
            'improvements': improvements,
            'suggestions': suggestions,
            'code': code
        }
    
    async def _add_type_hints(self, code: str, tree: ast.AST, file_path: str) -> Dict[str, Any]:
        """Add basic type hints to functions."""
        improvements = []
        suggestions = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                if not node.returns and not any(arg.annotation for arg in node.args.args):
                    suggestions.append(f"Consider adding type hints to function '{node.name}' at line {node.lineno}")
        
        return {
            'applied': False,  # Type hint addition requires careful analysis
            'improvements': improvements,
            'suggestions': suggestions,
            'code': code
        }
    
    async def _improve_error_handling(self, code: str, tree: ast.AST, file_path: str) -> Dict[str, Any]:
        """Improve error handling in the code."""
        improvements = []
        suggestions = []
        
        # Find functions without try-except blocks
        functions_without_error_handling = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                has_try_except = any(isinstance(child, ast.Try) for child in ast.walk(node))
                if not has_try_except and len(node.body) > 3:  # Only for non-trivial functions
                    functions_without_error_handling.append(node.name)
        
        if functions_without_error_handling:
            suggestions.append(f"Consider adding error handling to functions: {', '.join(functions_without_error_handling[:3])}")
        
        return {
            'applied': False,  # Error handling requires understanding of specific error conditions
            'improvements': improvements,
            'suggestions': suggestions,
            'code': code
        }
    
    async def _optimize_loops(self, code: str, tree: ast.AST, file_path: str) -> Dict[str, Any]:
        """Optimize loop constructs."""
        improvements = []
        suggestions = []
        
        # Find optimization opportunities
        for node in ast.walk(tree):
            if isinstance(node, ast.For):
                # Check for range(len()) pattern
                if (isinstance(node.iter, ast.Call) and
                    isinstance(node.iter.func, ast.Name) and
                    node.iter.func.id == 'range' and
                    len(node.iter.args) == 1):
                    
                    arg = node.iter.args[0]
                    if (isinstance(arg, ast.Call) and
                        isinstance(arg.func, ast.Name) and
                        arg.func.id == 'len'):
                        
                        suggestions.append(f"Consider using enumerate() instead of range(len()) at line {node.lineno}")
        
        return {
            'applied': False,  # Loop optimization requires careful analysis
            'improvements': improvements,
            'suggestions': suggestions,
            'code': code
        }
    
    async def _add_logging(self, code: str, tree: ast.AST, file_path: str) -> Dict[str, Any]:
        """Add structured logging to functions."""
        improvements = []
        suggestions = []
        
        # Check if logging is already imported
        has_logging_import = False
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == 'logging':
                        has_logging_import = True
        
        if not has_logging_import:
            suggestions.append("Consider adding import logging for better observability")
        
        return {
            'applied': False,  # Logging addition requires understanding of function purposes
            'improvements': improvements,
            'suggestions': suggestions,
            'code': code
        }
    
    async def _estimate_performance_gains(self, improvements: List[CodeImprovement]) -> Dict[str, Any]:
        """Estimate performance gains from applied improvements."""
        gains = {
            'readability': 0,
            'maintainability': 0,
            'performance': 0,
            'reliability': 0
        }
        
        for improvement in improvements:
            if improvement.category == 'documentation':
                gains['readability'] += 10
                gains['maintainability'] += 5
            elif improvement.category == 'type_safety':
                gains['reliability'] += 15
                gains['maintainability'] += 10
            elif improvement.category == 'performance':
                gains['performance'] += 20
            elif improvement.category == 'reliability':
                gains['reliability'] += 25
        
        return gains
    
    async def batch_improve(self, files: List[Dict[str, str]], options: Optional[Dict[str, Any]] = None) -> List[Tuple[ImprovementResult, str]]:
        """
        Improve multiple files in batch.
        """
        results = []
        
        for file_info in files:
            try:
                result, improved_code = await self.improve_code(
                    file_info['content'],
                    file_info['path'],
                    options
                )
                results.append((result, improved_code))
                
            except Exception as e:
                self.logger.error(f"Error improving {file_info['path']}: {e}")
                # Create error result
                error_result = ImprovementResult(
                    file_path=file_info['path'],
                    original_quality_score=0,
                    improved_quality_score=0,
                    improvements_applied=[],
                    suggestions=[f"Improvement failed: {str(e)}"],
                    performance_gains={},
                    timestamp=datetime.now()
                )
                results.append((error_result, file_info['content']))
        
        return results
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get current agent status."""
        return {
            'name': 'ProductionCodeImprover',
            'status': 'active',
            'version': '1.0.0',
            'capabilities': [
                'docstring_addition',
                'import_optimization',
                'type_hint_suggestions',
                'error_handling_improvements',
                'loop_optimization',
                'logging_addition',
                'quality_scoring',
                'batch_processing'
            ],
            'improvement_categories': list(self.improvements.keys()),
            'timestamp': datetime.now().isoformat()
        }


# Example usage and testing
async def main():
    """Test the production code improver."""
    improver = ProductionCodeImprover()
    
    # Test code that needs improvements
    test_code = '''
import os
import sys

def calculate_something(x, y):
    if x > 0:
        result = x * y
        for i in range(len(str(result))):
            print(i)
        return result
    return 0

class DataProcessor:
    def process_data(self, data):
        processed = []
        for item in data:
            if item:
                processed.append(item * 2)
        return processed
'''
    
    print("Testing Production Code Improver...")
    result, improved_code = await improver.improve_code(test_code, "test.py")
    
    print(f"\nCode Improvement Results:")
    print(f"- Original Quality Score: {result.original_quality_score:.1f}")
    print(f"- Improved Quality Score: {result.improved_quality_score:.1f}")
    print(f"- Quality Improvement: +{result.improved_quality_score - result.original_quality_score:.1f}")
    
    print(f"\nImprovements Applied ({len(result.improvements_applied)}):")
    for improvement in result.improvements_applied:
        print(f"  - {improvement.improvement_type}: {improvement.description}")
        print(f"    Quality Impact: +{improvement.quality_impact}, Confidence: {improvement.confidence:.1f}")
    
    print(f"\nSuggestions ({len(result.suggestions)}):")
    for suggestion in result.suggestions:
        print(f"  - {suggestion}")
    
    print(f"\nPerformance Gains:")
    for category, gain in result.performance_gains.items():
        if gain > 0:
            print(f"  - {category.title()}: +{gain}%")
    
    print(f"\nImproved Code Preview:")
    print("=" * 50)
    print(improved_code[:800] + "..." if len(improved_code) > 800 else improved_code)
    
    print(f"\nAgent Status: {improver.get_agent_status()}")


if __name__ == "__main__":
    asyncio.run(main())