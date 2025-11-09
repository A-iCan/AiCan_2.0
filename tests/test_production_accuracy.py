#!/usr/bin/env python3
"""
Production-Level Accuracy Validation Test
Validates that the production fixes address the critical accuracy issues identified.
"""

import asyncio
import ast
import tempfile
import os
from typing import Dict, List, Any

# Import the production components
from aican.agents.production_code_agent import ProductionCodeAgent
from aican.agents.production_improver import ProductionCodeImprover
from aican.agents.production_security_fixer import fix_security_issues_production


class ProductionAccuracyValidator:
    """Validates production-level accuracy improvements"""
    
    def __init__(self):
        self.code_agent = ProductionCodeAgent()
        self.improver = ProductionCodeImprover()
        self.test_results = []
        
    async def run_comprehensive_accuracy_test(self) -> Dict[str, Any]:
        """Run comprehensive accuracy validation"""
        
        print("🔍 Starting Production-Level Accuracy Validation...")
        print("=" * 60)
        
        # Test cases based on critical issues identified
        test_cases = [
            self.test_false_positive_reduction(),
            self.test_context_aware_security_analysis(),
            self.test_intelligent_documentation(),
            self.test_ast_based_analysis(),
            self.test_quality_gates(),
            self.test_syntax_preservation(),
            self.test_edge_cases()
        ]
        
        results = {}
        for test_case in test_cases:
            test_name = test_case.__name__.replace('test_', '')
            print(f"\n📋 Running {test_name}...")
            try:
                result = await test_case
                results[test_name] = result
                status = "✅ PASS" if result["passed"] else "❌ FAIL"
                print(f"   {status} - {result['summary']}")
                if not result["passed"]:
                    print(f"   Error: {result.get('error', 'Unknown error')}")
            except Exception as e:
                results[test_name] = {"passed": False, "error": str(e), "summary": "Test exception"}
                print(f"   ❌ FAIL - Exception: {e}")
        
        # Calculate overall accuracy
        passed_tests = sum(1 for r in results.values() if r["passed"])
        total_tests = len(results)
        accuracy = (passed_tests / total_tests) * 100
        
        print(f"\n📊 PRODUCTION ACCURACY RESULTS")
        print("=" * 60)
        print(f"Tests Passed: {passed_tests}/{total_tests}")
        print(f"Accuracy: {accuracy:.1f}%")
        print(f"Target: ≥95% (Production Ready)")
        
        production_ready = accuracy >= 95
        status = "🟢 PRODUCTION READY" if production_ready else "🔴 NOT PRODUCTION READY"
        print(f"Status: {status}")
        
        return {
            "accuracy": accuracy,
            "production_ready": production_ready,
            "passed_tests": passed_tests,
            "total_tests": total_tests,
            "detailed_results": results
        }
    
    async def test_false_positive_reduction(self) -> Dict[str, Any]:
        """Test that false positives are significantly reduced"""
        
        # Test cases that should NOT be flagged as security issues
        false_positive_cases = [
            'print("Warning: eval() is dangerous")',  # String literal
            '# This function does not use eval()',      # Comment
            'def evaluate_expression(expr): pass',      # Function name similarity
            'result = "eval() should be avoided"',      # String content
            'logger.info("eval() found in code")'       # Log message
        ]
        
        false_positives = 0
        total_cases = len(false_positive_cases)
        
        for code in false_positive_cases:
            try:
                # Check if security analysis incorrectly flags this
                security_issues = await self.code_agent._check_security(code, "python")
                
                # Count critical eval-related issues (should be 0 for these cases)
                eval_issues = [i for i in security_issues if 'eval' in i.issue.lower() and i.severity == 'critical']
                
                if len(eval_issues) > 0:
                    false_positives += 1
                    
            except Exception as e:
                false_positives += 1  # Analysis failure counts as false positive
        
        false_positive_rate = (false_positives / total_cases) * 100
        passed = false_positive_rate <= 20  # Max 20% false positive rate
        
        return {
            "passed": passed,
            "false_positive_rate": false_positive_rate,
            "false_positives": false_positives,
            "total_cases": total_cases,
            "summary": f"False positive rate: {false_positive_rate:.1f}% (target: ≤20%)"
        }
    
    async def test_context_aware_security_analysis(self) -> Dict[str, Any]:
        """Test that security analysis is context-aware"""
        
        # Test case with actual security issue
        dangerous_code = '''
def process_data(user_input):
    result = eval(user_input)  # This SHOULD be flagged
    return result
'''
        
        # Test case without security issue
        safe_code = '''
def process_data(user_input):
    """This function processes user input safely"""
    # eval() is dangerous and should not be used
    result = json.loads(user_input)
    return result
'''
        
        try:
            # Dangerous code should be flagged
            dangerous_issues = await self.code_agent._check_security(dangerous_code, "python")
            dangerous_eval_issues = [i for i in dangerous_issues if 'eval' in i.issue.lower() and i.severity == 'critical']
            
            # Safe code should not be flagged
            safe_issues = await self.code_agent._check_security(safe_code, "python")
            safe_eval_issues = [i for i in safe_issues if 'eval' in i.issue.lower() and i.severity == 'critical']
            
            # Should detect dangerous but not safe
            correctly_detected_danger = len(dangerous_eval_issues) > 0
            correctly_ignored_safe = len(safe_eval_issues) == 0
            
            passed = correctly_detected_danger and correctly_ignored_safe
            
            return {
                "passed": passed,
                "detected_danger": correctly_detected_danger,
                "ignored_safe": correctly_ignored_safe,
                "summary": f"Context awareness: {'Good' if passed else 'Poor'}"
            }
            
        except Exception as e:
            return {
                "passed": False,
                "error": str(e),
                "summary": "Context awareness test failed"
            }
    
    async def test_intelligent_documentation(self) -> Dict[str, Any]:
        """Test that documentation generation is intelligent"""
        
        # Test function that needs documentation
        undocumented_code = '''
def calculate_total_price(items, tax_rate, discount=0.0):
    subtotal = sum(item.price * item.quantity for item in items)
    discounted = subtotal * (1 - discount)
    total = discounted * (1 + tax_rate)
    return total
'''
        
        try:
            doc_result = await self.code_agent._generate_documentation(undocumented_code)
            documented_code = doc_result.get("documented_code", "")
            
            # Check if documentation is meaningful (not generic)
            has_docstring = '"""' in documented_code or "'''" in documented_code
            is_meaningful = (
                "calculate" in documented_code.lower() or
                "total" in documented_code.lower() or
                "price" in documented_code.lower()
            )
            not_generic = "Execute calculate_total_price function" not in documented_code
            
            # Check syntax validity
            syntax_valid = True
            try:
                ast.parse(documented_code)
            except SyntaxError:
                syntax_valid = False
            
            passed = has_docstring and is_meaningful and not_generic and syntax_valid
            
            return {
                "passed": passed,
                "has_docstring": has_docstring,
                "is_meaningful": is_meaningful,
                "not_generic": not_generic,
                "syntax_valid": syntax_valid,
                "summary": f"Documentation: {'Intelligent' if passed else 'Generic/Broken'}"
            }
            
        except Exception as e:
            return {
                "passed": False,
                "error": str(e),
                "summary": "Documentation test failed"
            }
    
    async def test_ast_based_analysis(self) -> Dict[str, Any]:
        """Test that analysis uses AST instead of simple text matching"""
        
        # Code that would confuse text-based analysis
        tricky_code = '''
def safe_function():
    """
    This function demonstrates eval() usage in various contexts.
    eval() in strings should not be flagged.
    """
    message = "Never use eval() in production"
    # eval() in comments should not be flagged
    
    # But this should be flagged:
    user_input = input("Enter expression: ")
    result = eval(user_input)  # ACTUAL security issue
    
    return result
'''
        
        try:
            security_issues = await self.code_agent._check_security(tricky_code, "python")
            
            # Should find exactly 1 critical eval issue (the actual function call)
            eval_issues = [i for i in security_issues if 'eval' in i.issue.lower() and i.severity == 'critical']
            
            # Check that it found the issue on the correct line (where actual eval() call is)
            correct_detection = len(eval_issues) == 1
            if correct_detection and eval_issues:
                # The actual eval() call should be around line 10-12
                issue_line = eval_issues[0].line
                correct_line = 8 <= issue_line <= 12  # Approximate range
            else:
                correct_line = False
            
            passed = correct_detection and correct_line
            
            return {
                "passed": passed,
                "issues_found": len(eval_issues),
                "correct_detection": correct_detection,
                "correct_line": correct_line,
                "summary": f"AST analysis: {'Accurate' if passed else 'Inaccurate'}"
            }
            
        except Exception as e:
            return {
                "passed": False,
                "error": str(e),
                "summary": "AST analysis test failed"
            }
    
    async def test_quality_gates(self) -> Dict[str, Any]:
        """Test that quality gates prevent poor improvements"""
        
        # High quality code that doesn't need improvement
        good_code = '''
def calculate_fibonacci(n: int) -> int:
    """
    Calculate the nth Fibonacci number using dynamic programming.
    
    Args:
        n: The position in the Fibonacci sequence
        
    Returns:
        The nth Fibonacci number
    """
    if n <= 1:
        return n
    
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    
    return b
'''
        
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(good_code)
                temp_file = f.name
            
            try:
                # Try to improve already good code
                result = await self.improver.improve_code_with_quality_gates(good_code, temp_file)
                
                # Should either not make changes or recognize no improvement needed
                no_unnecessary_changes = (
                    not result.success or  # No changes made
                    result.improved_code == good_code or  # Code unchanged
                    "No improvements needed" in str(result.improvements_made)  # Recognized as good
                )
                
                passed = no_unnecessary_changes
                
                return {
                    "passed": passed,
                    "no_unnecessary_changes": no_unnecessary_changes,
                    "result_success": result.success,
                    "improvements_made": result.improvements_made,
                    "summary": f"Quality gates: {'Working' if passed else 'Broken'}"
                }
                
            finally:
                os.unlink(temp_file)
                
        except Exception as e:
            return {
                "passed": False,
                "error": str(e),
                "summary": "Quality gates test failed"
            }
    
    async def test_syntax_preservation(self) -> Dict[str, Any]:
        """Test that syntax is preserved during improvements"""
        
        # Code with potential for syntax-breaking fixes
        risky_code = '''
def process_user_data(data):
    # This has a security issue but must maintain syntax
    result = eval(data)  # Security issue
    return result

def helper_function():
    """Already documented function"""
    return "helper"
'''
        
        try:
            # Apply security fixes
            fix_result = fix_security_issues_production(risky_code)
            
            syntax_preserved = True
            if fix_result["success"]:
                try:
                    ast.parse(fix_result["fixed_code"])
                except SyntaxError:
                    syntax_preserved = False
            else:
                syntax_preserved = False
            
            passed = syntax_preserved
            
            return {
                "passed": passed,
                "syntax_preserved": syntax_preserved,
                "fix_success": fix_result["success"],
                "summary": f"Syntax preservation: {'Good' if passed else 'Broken'}"
            }
            
        except Exception as e:
            return {
                "passed": False,
                "error": str(e),
                "summary": "Syntax preservation test failed"
            }
    
    async def test_edge_cases(self) -> Dict[str, Any]:
        """Test handling of edge cases"""
        
        edge_cases = [
            "",  # Empty code
            "# Just a comment",  # Comment only
            "x = 1",  # Single line
            "def f():\n    pass",  # Minimal function
            "eval",  # Just the word (not a call)
        ]
        
        passed_cases = 0
        total_cases = len(edge_cases)
        
        for i, code in enumerate(edge_cases):
            try:
                # Should handle without crashing
                if code.strip():  # Only analyze non-empty code
                    analysis = await self.code_agent._analyze_code(code)
                    security_issues = await self.code_agent._check_security(code, "python")
                    
                # If we get here without exception, it passed
                passed_cases += 1
                
            except Exception as e:
                # Edge case handling failed
                print(f"   Edge case {i+1} failed: {e}")
        
        edge_case_accuracy = (passed_cases / total_cases) * 100
        passed = edge_case_accuracy >= 80  # 80% edge case success rate
        
        return {
            "passed": passed,
            "edge_case_accuracy": edge_case_accuracy,
            "passed_cases": passed_cases,
            "total_cases": total_cases,
            "summary": f"Edge cases: {edge_case_accuracy:.1f}% success (target: ≥80%)"
        }


async def main():
    """Run the production accuracy validation"""
    validator = ProductionAccuracyValidator()
    results = await validator.run_comprehensive_accuracy_test()
    
    print(f"\n🎯 FINAL ASSESSMENT")
    print("=" * 60)
    
    if results["production_ready"]:
        print("✅ PRODUCTION-LEVEL ACCURACY ACHIEVED")
        print("   System is ready for production deployment")
        print(f"   Accuracy: {results['accuracy']:.1f}% (≥95% required)")
    else:
        print("❌ PRODUCTION-LEVEL ACCURACY NOT ACHIEVED")
        print("   Additional fixes required before production deployment")
        print(f"   Accuracy: {results['accuracy']:.1f}% (≥95% required)")
        
        # Show which tests failed
        failed_tests = [name for name, result in results["detailed_results"].items() if not result["passed"]]
        if failed_tests:
            print(f"   Failed tests: {', '.join(failed_tests)}")
    
    return results


if __name__ == "__main__":
    asyncio.run(main())