"""Lightweight best-practices analyzer for Python code.

No external dependencies. Designed for offline CI use.
Checks:
- Syntax validity (AST parse)
- Docstring presence on top-level functions
- Type hints on args and return
- Dangerous calls (eval/exec)
- Basic cyclomatic complexity estimate
- Max line length threshold
"""

from __future__ import annotations

from typing import Any, Dict, List
import ast


def analyze_python_best_practices(
    code_text: str, max_line_len: int = 100
) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "syntax_ok": False,
        "top_level_functions": [],
        "docstrings": {},
        "type_hints": {},
        "dangerous_calls": [],
        "complexity": {},
        "max_line_length": max((len(l) for l in code_text.splitlines()), default=0),
        "line_length_ok": True,
        "score": 0.0,
    }
    try:
        tree = ast.parse(code_text)
        result["syntax_ok"] = True
    except SyntaxError as e:
        result["error"] = f"syntax_error: {e}"
        result["line_length_ok"] = result["max_line_length"] <= max_line_len
        return result

    funcs: List[ast.FunctionDef] = [
        n for n in tree.body if isinstance(n, ast.FunctionDef)
    ]
    result["top_level_functions"] = [f.name for f in funcs]

    # Docstrings and type hints per function
    for f in funcs:
        ds = ast.get_docstring(f) or ""
        hinted = all((arg.annotation is not None) for arg in f.args.args) and (
            f.returns is not None
        )
        result["docstrings"][f.name] = bool(ds.strip())
        result["type_hints"][f.name] = bool(hinted)

    # Dangerous calls
    dangerous: List[str] = []

    class DangerVisitor(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call):
            try:
                if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                    dangerous.append(node.func.id)
            except Exception:
                pass
            self.generic_visit(node)

    DangerVisitor().visit(tree)
    result["dangerous_calls"] = dangerous

    # Complexity
    comp = {"if": 0, "for": 0, "while": 0, "try": 0, "and_or": 0, "total": 1}

    class ComplexityVisitor(ast.NodeVisitor):
        def visit_If(self, node: ast.If):
            comp["if"] += 1
            self.generic_visit(node)

        def visit_For(self, node: ast.For):
            comp["for"] += 1
            self.generic_visit(node)

        def visit_While(self, node: ast.While):
            comp["while"] += 1
            self.generic_visit(node)

        def visit_Try(self, node: ast.Try):
            comp["try"] += 1
            self.generic_visit(node)

        def visit_BoolOp(self, node: ast.BoolOp):
            comp["and_or"] += 1
            self.generic_visit(node)

    ComplexityVisitor().visit(tree)
    comp["total"] += (
        comp["if"] + comp["for"] + comp["while"] + comp["try"] + comp["and_or"]
    )
    result["complexity"] = comp

    # Line length policy
    result["line_length_ok"] = result["max_line_length"] <= max_line_len

    # Aggregate score (simple heuristic 0..1) with small complexity penalty
    fn_ok = all(result["docstrings"].values()) if result["docstrings"] else True
    hints_ok = all(result["type_hints"].values()) if result["type_hints"] else True
    sec_ok = len(dangerous) == 0
    len_ok = result["line_length_ok"]
    syntax_ok = result["syntax_ok"]
    cx = result["complexity"].get("total", 1)
    cx_penalty = 0.0 if cx <= 5 else min(0.5, (cx - 5) * 0.05)
    score = (
        (1.0 if syntax_ok else 0.0) * 0.3
        + (1.0 if fn_ok else 0.0) * 0.15
        + (1.0 if hints_ok else 0.0) * 0.25
        + (1.0 if sec_ok else 0.0) * 0.2
        + (1.0 if len_ok else 0.0) * 0.1
    )
    result["score"] = max(0.0, round(score - cx_penalty, 3))
    return result
