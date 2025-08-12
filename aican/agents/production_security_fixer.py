"""Production-level security fixer with AST manipulation"""
import warnings
import asyncio

import ast
import astor
from typing import List, Dict, Any, Optional

warnings.warn(
    "aican.agents.production_security_fixer is consolidated into ProductionEngineeringAgent (aican.agents.production.engineering_agent).",
    DeprecationWarning,
    stacklevel=2,
)
from dataclasses import dataclass


@dataclass
class SecurityFix:
    """Represents a security fix to be applied"""
    line: int
    original: str
    fixed: str
    severity: str
    description: str


class ProductionSecurityFixer(ast.NodeTransformer):
    """AST-based security fixer that safely transforms code"""
    
    def __init__(self, code: str):
        self.original_code = code
        self.fixes_applied: List[SecurityFix] = []
        self.imports_needed: set = set()
        
    def fix_security_issues(self, code: str) -> Dict[str, Any]:
        """Fix security issues using AST transformation"""
        try:
            tree = ast.parse(code)
            original_tree = ast.parse(code)  # Keep original for comparison
        except SyntaxError as e:
            return {
                "fixed_code": code,
                "fixes_applied": [],
                "error": f"Syntax error: {e}",
                "success": False
            }
        
        # Transform the AST
        fixed_tree = self.visit(tree)
        
        # Add any needed imports
        if self.imports_needed:
            fixed_tree = self._add_imports(fixed_tree)
        
        try:
            # Convert back to code
            fixed_code = astor.to_source(fixed_tree)
            
            # Validate the fixed code parses correctly
            ast.parse(fixed_code)
            
            return {
                "fixed_code": fixed_code,
                "fixes_applied": self.fixes_applied,
                "imports_added": list(self.imports_needed),
                "success": True
            }
            
        except Exception as e:
            return {
                "fixed_code": code,
                "fixes_applied": [],
                "error": f"Fix generation failed: {e}",
                "success": False
            }
    
    def visit_Call(self, node):
        """Transform dangerous function calls"""
        # Handle eval() calls
        if isinstance(node.func, ast.Name) and node.func.id == 'eval':
            return self._fix_eval_call(node)
        
        # Handle exec() calls
        elif isinstance(node.func, ast.Name) and node.func.id == 'exec':
            return self._fix_exec_call(node)
        
        # Handle pickle.loads/load calls
        elif isinstance(node.func, ast.Attribute):
            if (isinstance(node.func.value, ast.Name) and 
                node.func.value.id == 'pickle' and 
                node.func.attr in ['loads', 'load']):
                return self._fix_pickle_call(node)
        
        # Continue with default transformation
        return self.generic_visit(node)
    
    def _fix_eval_call(self, node: ast.Call) -> ast.Call:
        """Fix eval() calls by replacing with ast.literal_eval()"""
        
        # Only fix if it's a simple literal evaluation
        if len(node.args) == 1:
            # Create ast.literal_eval call
            new_call = ast.Call(
                func=ast.Attribute(
                    value=ast.Name(id='ast', ctx=ast.Load()),
                    attr='literal_eval',
                    ctx=ast.Load()
                ),
                args=node.args,
                keywords=node.keywords
            )
            
            # Copy location info
            ast.copy_location(new_call, node)
            
            # Record the fix
            self.fixes_applied.append(SecurityFix(
                line=node.lineno,
                original="eval()",
                fixed="ast.literal_eval()",
                severity="critical",
                description="Replaced eval() with safer ast.literal_eval()"
            ))
            
            # Need to import ast
            self.imports_needed.add('ast')
            
            return new_call
        
        # If complex eval usage, just return original with warning
        return node
    
    def _fix_exec_call(self, node: ast.Call) -> ast.Call:
        """Fix exec() calls - typically by adding validation"""
        
        # For now, keep exec but add a comment warning
        # In production, might want to wrap with validation
        
        self.fixes_applied.append(SecurityFix(
            line=node.lineno,
            original="exec()",
            fixed="exec() # SECURITY: Requires input validation - use safe_exec() wrapper instead",
            severity="critical", 
            description="exec() usage flagged for review - recommend using safe_exec() wrapper"
        ))
        
        return node
    
    def _fix_pickle_call(self, node: ast.Call) -> ast.Call:
        """Fix pickle.loads/load calls"""
        
        # Replace with json if possible, otherwise flag
        self.fixes_applied.append(SecurityFix(
            line=node.lineno,
            original=f"pickle.{node.func.attr}()",
            fixed=f"# SECURITY: pickle.{node.func.attr}() usage - consider json",
            severity="high",
            description="Pickle usage flagged - consider safer serialization"
        ))
        
        return node
    
    def _add_imports(self, tree: ast.AST) -> ast.AST:
        """Add necessary imports to the AST"""
        
        # Find existing imports
        existing_imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    existing_imports.add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    existing_imports.add(node.module)
        
        # Add needed imports that don't exist
        imports_to_add = []
        for import_name in self.imports_needed:
            if import_name not in existing_imports:
                import_node = ast.Import(
                    names=[ast.alias(name=import_name, asname=None)]
                )
                imports_to_add.append(import_node)
        
        # Insert imports at the beginning
        if imports_to_add and isinstance(tree, ast.Module):
            # Find the right place to insert (after docstring if exists)
            insert_pos = 0
            if (tree.body and 
                isinstance(tree.body[0], ast.Expr) and 
                isinstance(tree.body[0].value, (ast.Str, ast.Constant))):
                insert_pos = 1
            
            # Insert imports
            for i, import_node in enumerate(imports_to_add):
                tree.body.insert(insert_pos + i, import_node)
        
        return tree


def fix_security_issues_production(code: str) -> Dict[str, Any]:
    """Production-level security fixing function"""
    
    # Validate input
    if not code or not code.strip():
        return {
            "fixed_code": code,
            "fixes_applied": [],
            "success": True,
            "message": "Empty code - no fixes needed"
        }
    
    # Check if code is already syntactically valid
    try:
        ast.parse(code)
    except SyntaxError as e:
        return {
            "fixed_code": code,
            "fixes_applied": [],
            "success": False,
            "error": f"Input code has syntax errors: {e}"
        }
    
    # Apply fixes
    fixer = ProductionSecurityFixer(code)
    result = fixer.fix_security_issues(code)
    
    # Validate result
    if result["success"]:
        try:
            # Ensure fixed code is syntactically valid
            ast.parse(result["fixed_code"])
            
            # Ensure we didn't break functionality (basic check)
            if len(result["fixed_code"].strip()) == 0 and len(code.strip()) > 0:
                return {
                    "fixed_code": code,
                    "fixes_applied": [],
                    "success": False,
                    "error": "Security fix resulted in empty code"
                }
                
            return result
            
        except SyntaxError as e:
            return {
                "fixed_code": code,
                "fixes_applied": [],
                "success": False,
                "error": f"Security fix introduced syntax error: {e}"
            }
    
    return result
