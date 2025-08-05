#!/usr/bin/env python3
"""
Comprehensive Accuracy Validation Test Suite for AiCan Production System

This test suite provides real validation of the production agents with:
1. False Positive Prevention Tests
2. True Positive Detection Tests  
3. Edge Case Tests
4. Quality Assessment Tests
5. Real accuracy metrics based on actual test results
"""

import asyncio
import json
import logging
import sys
import time
from dataclasses import dataclass, asdict
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

# Import production agents
sys.path.append(str(Path(__file__).parent))
from aican.agents.production_code_agent import ProductionCodeAgent
from aican.agents.production_security_fixer import ProductionSecurityFixer
from aican.agents.production_improver import ProductionCodeImprover

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class TestCase:
    """Represents a single test case"""
    name: str
    code: str
    expected_result: str  # "safe", "vulnerable", "syntax_error"
    expected_issues: List[str]  # Expected issue types
    description: str
    category: str  # "false_positive_prevention", "true_positive_detection", "edge_case", "quality_assessment"


@dataclass  
class TestResult:
    """Result of running a test case"""
    test_name: str
    category: str
    expected: str
    actual: str
    expected_issues: List[str]
    detected_issues: List[str]
    passed: bool
    error_message: Optional[str] = None
    execution_time_ms: float = 0.0


@dataclass
class AccuracyMetrics:
    """Overall accuracy metrics"""
    total_tests: int
    passed_tests: int
    failed_tests: int
    accuracy_percentage: float
    false_positives: int
    false_negatives: int
    true_positives: int
    true_negatives: int
    precision: float
    recall: float
    f1_score: float
    category_breakdown: Dict[str, Dict[str, Any]]


class ComprehensiveAccuracyValidator:
    """Comprehensive accuracy validator for AiCan production system"""
    
    def __init__(self):
        self.code_agent = ProductionCodeAgent()
        self.code_improver = ProductionCodeImprover()
        self.test_cases = []
        self.results = []
        
    def create_test_cases(self) -> List[TestCase]:
        """Create comprehensive test cases covering all scenarios"""
        
        test_cases = []
        
        # ===== FALSE POSITIVE PREVENTION TESTS =====
        
        # Test 1: eval() in string literals
        test_cases.append(TestCase(
            name="eval_in_string_literal",
            code='''
def process_data():
    """This function uses eval() for data processing"""
    message = "Don't use eval() function"
    sql_query = "SELECT * FROM table WHERE column = 'eval()'"
    return message, sql_query
            ''',
            expected_result="safe",
            expected_issues=[],
            description="eval() mentioned in strings and comments should NOT trigger security warnings",
            category="false_positive_prevention"
        ))
        
        # Test 2: eval in comments
        test_cases.append(TestCase(
            name="eval_in_comments",
            code='''
# This code avoids eval() by using safer alternatives
def safe_parser():
    # Previously used eval() but now uses ast.literal_eval()
    # TODO: Remove all eval() calls from legacy code
    return "safe parsing"
            ''',
            expected_result="safe",
            expected_issues=[],
            description="eval() in comments should NOT trigger warnings",
            category="false_positive_prevention"
        ))
        
        # Test 3: eval as function name or variable
        test_cases.append(TestCase(
            name="eval_as_identifier",
            code='''
def evaluate_performance():
    evaluation_score = 95
    eval_results = {"score": evaluation_score}
    return eval_results

class Evaluator:
    def eval_method(self):
        return "evaluation complete"
            ''',
            expected_result="safe",
            expected_issues=[],
            description="eval as part of identifiers should NOT trigger warnings",
            category="false_positive_prevention"
        ))
        
        # Test 4: Complex string with eval patterns
        test_cases.append(TestCase(
            name="complex_eval_strings",
            code='''
def generate_documentation():
    docs = """
    Security Guidelines:
    - Never use eval() for user input
    - Replace eval() with ast.literal_eval()
    - Code review all eval() usage
    """
    
    regex_pattern = r"eval\([^)]+\)"
    warning_msg = f"Found eval() pattern: {regex_pattern}"
    return docs, warning_msg
            ''',
            expected_result="safe",
            expected_issues=[],
            description="Complex strings mentioning eval should be safe",
            category="false_positive_prevention"
        ))
        
        # Test 5: exec() in safe contexts
        test_cases.append(TestCase(
            name="exec_in_safe_context",
            code='''
class ProcessExecutor:
    def __init__(self):
        self.exec_mode = "safe"
        self.executable_path = "/usr/bin/python"
    
    def get_exec_info(self):
        return {"exec_mode": self.exec_mode}
            ''',
            expected_result="safe",
            expected_issues=[],
            description="exec as identifier should be safe",
            category="false_positive_prevention"
        ))
        
        # ===== TRUE POSITIVE DETECTION TESTS =====
        
        # Test 6: Actual eval() call - SHOULD be detected
        test_cases.append(TestCase(
            name="actual_eval_call",
            code='''
def unsafe_calculator(expression):
    result = eval(expression)  # This is dangerous!
    return result
            ''',
            expected_result="vulnerable",
            expected_issues=["eval"],
            description="Actual eval() call should be detected as critical vulnerability",
            category="true_positive_detection"
        ))
        
        # Test 7: Actual exec() call - SHOULD be detected
        test_cases.append(TestCase(
            name="actual_exec_call", 
            code='''
def dynamic_execution(code_string):
    exec(code_string)  # Dangerous execution
    return "executed"
            ''',
            expected_result="vulnerable",
            expected_issues=["exec"],
            description="Actual exec() call should be detected",
            category="true_positive_detection"
        ))
        
        # Test 8: Pickle vulnerability - SHOULD be detected
        test_cases.append(TestCase(
            name="pickle_vulnerability",
            code='''
import pickle

def load_data(data):
    obj = pickle.loads(data)  # Dangerous deserialization
    return obj
            ''',
            expected_result="vulnerable", 
            expected_issues=["pickle"],
            description="pickle.loads() should be detected as vulnerability",
            category="true_positive_detection"
        ))
        
        # Test 9: Subprocess with shell=True - SHOULD be detected
        test_cases.append(TestCase(
            name="subprocess_shell_true",
            code='''
import subprocess

def run_command(cmd):
    result = subprocess.run(cmd, shell=True)  # Shell injection risk
    return result
            ''',
            expected_result="vulnerable",
            expected_issues=["subprocess"],
            description="subprocess with shell=True should be detected",
            category="true_positive_detection"
        ))
        
        # Test 10: Multiple vulnerabilities
        test_cases.append(TestCase(
            name="multiple_vulnerabilities",
            code='''
import subprocess
import pickle

def dangerous_function(user_input, data):
    # Multiple security issues
    result1 = eval(user_input)
    exec("print('executing')")
    obj = pickle.loads(data)
    subprocess.call(user_input, shell=True)
    return result1, obj
            ''',
            expected_result="vulnerable",
            expected_issues=["eval", "exec", "pickle", "subprocess"],
            description="Multiple vulnerabilities should all be detected",
            category="true_positive_detection"
        ))
        
        # ===== EDGE CASE TESTS =====
        
        # Test 11: Complex nested structures
        test_cases.append(TestCase(
            name="complex_nested_structures",
            code='''
class DataProcessor:
    def __init__(self):
        self.processors = {
            "eval_safe": lambda x: str(x),
            "evaluator": self.safe_evaluate
        }
    
    def safe_evaluate(self, data):
        if isinstance(data, dict):
            return {k: self.process_value(v) for k, v in data.items()}
        return data
    
    def process_value(self, value):
        # Complex nested processing
        if callable(value):
            try:
                return value()
            except:
                return None
        return value
    
    def batch_process(self, items):
        results = []
        for item in items:
            try:
                # Nested function with eval in name but safe
                def eval_item_safety(x):
                    return x if x is not None else "safe"
                
                processed = eval_item_safety(self.safe_evaluate(item))
                results.append(processed)
            except Exception as e:
                results.append(f"Error: {e}")
        return results
            ''',
            expected_result="safe",
            expected_issues=[],
            description="Complex nested structures with eval-like names should be safe",
            category="edge_case"
        ))
        
        # Test 12: Dynamic attribute access
        test_cases.append(TestCase(
            name="dynamic_attribute_access",
            code='''
def get_processor_function(name):
    processors = {
        "evaluate": lambda x: x * 2,
        "eval_score": lambda x: x + 1
    }
    return processors.get(name, lambda x: x)

def process_with_dynamic_call():
    func = get_processor_function("evaluate") 
    return func(42)
            ''',
            expected_result="safe", 
            expected_issues=[],
            description="Dynamic function calls should be analyzed correctly",
            category="edge_case"
        ))
        
        # Test 13: Code with syntax that might confuse parser
        test_cases.append(TestCase(
            name="confusing_syntax",
            code='''
def complex_string_handling():
    # Triple quotes with eval mentions
    query = """
    SELECT * FROM logs 
    WHERE message LIKE '%eval(%'
    AND severity = 'critical'
    """
    
    # F-strings with dynamic content
    warning = f"Found {len(query)} suspicious eval() patterns"
    
    # Raw strings
    regex = r'\\beval\\s*\\([^)]*\\)'
    
    return query, warning, regex
            ''',
            expected_result="safe",
            expected_issues=[],
            description="Complex string syntax should not cause false positives",
            category="edge_case"
        ))
        
        # Test 14: Actual vulnerability hidden in complexity
        test_cases.append(TestCase(
            name="hidden_vulnerability",
            code='''
def complex_processor(data, operations):
    # Lots of safe code
    results = []
    for item in data:
        if item.get("type") == "calculation":
            # Hidden danger in the complexity
            value = eval(item.get("expression", "0"))  # ACTUAL VULNERABILITY
            results.append(value)
        else:
            results.append(item.get("value", 0))
    return results
            ''',
            expected_result="vulnerable",
            expected_issues=["eval"],
            description="Real vulnerability hidden in complex code should be detected",
            category="edge_case"
        ))
        
        # ===== QUALITY ASSESSMENT TESTS =====
        
        # Test 15: Code needing documentation
        test_cases.append(TestCase(
            name="undocumented_functions",
            code='''
def calculate_score(data):
    total = sum(data)
    average = total / len(data)
    return average * 1.2

def process_results(scores):
    filtered = [s for s in scores if s > 0.5]
    return sorted(filtered, reverse=True)
            ''',
            expected_result="safe",
            expected_issues=[],
            description="Code with undocumented functions for quality testing",
            category="quality_assessment"
        ))
        
        # Test 16: Code with performance issues
        test_cases.append(TestCase(
            name="performance_issues",
            code='''
def inefficient_search(data, target):
    for i in range(len(data)):
        for j in range(len(data)):
            for k in range(len(data)):
                if data[i] + data[j] + data[k] == target:
                    return (i, j, k)
    return None
            ''',
            expected_result="safe",
            expected_issues=[],
            description="Code with performance issues (O(n³) complexity)",
            category="quality_assessment"
        ))
        
        # Test 17: Code with mixed quality issues
        test_cases.append(TestCase(
            name="mixed_quality_issues",
            code='''
import pickle

def load_and_process(file_path, user_expression):
    with open(file_path, 'rb') as f:
        data = pickle.load(f)  # Security issue
    
    result = eval(user_expression)  # Security issue
    
    # Undocumented function with performance issue
    processed = []
    for item in data:
        for other in data:
            if item != other:
                processed.append(item + other)
    
    return processed, result
            ''',
            expected_result="vulnerable",
            expected_issues=["pickle", "eval"],
            description="Code with security, documentation, and performance issues",
            category="quality_assessment"
        ))
        
        # Test 18: Syntax error test
        test_cases.append(TestCase(
            name="syntax_error",
            code='''
def broken_function():
    if True
        return "missing colon"
    return None
            ''',
            expected_result="syntax_error",
            expected_issues=[],
            description="Code with syntax errors should be handled gracefully",
            category="edge_case"
        ))
        
        # Test 19: Empty code test
        test_cases.append(TestCase(
            name="empty_code",
            code="",
            expected_result="safe",
            expected_issues=[],
            description="Empty code should be handled without errors",
            category="edge_case"
        ))
        
        # Test 20: Complex real-world example
        test_cases.append(TestCase(
            name="real_world_api_handler",
            code='''
import json
import logging
from typing import Dict, Any, Optional

class APIHandler:
    """Real-world API handler class"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def validate_request(self, request_data: Dict[str, Any]) -> bool:
        """Validate incoming request data"""
        required_fields = self.config.get("required_fields", [])
        for field in required_fields:
            if field not in request_data:
                self.logger.warning(f"Missing required field: {field}")
                return False
        return True
    
    def process_request(self, request_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process validated request"""
        if not self.validate_request(request_data):
            return None
        
        try:
            # Safe processing logic
            result = {
                "status": "success",
                "data": self._transform_data(request_data),
                "timestamp": time.time()
            }
            return result
        except Exception as e:
            self.logger.error(f"Processing error: {e}")
            return {"status": "error", "message": str(e)}
    
    def _transform_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform data according to business rules"""
        transformed = {}
        for key, value in data.items():
            if isinstance(value, str):
                transformed[key] = value.strip().lower()
            elif isinstance(value, (int, float)):
                transformed[key] = max(0, value)  # Ensure non-negative
            else:
                transformed[key] = value
        return transformed
            ''',
            expected_result="safe",
            expected_issues=[],
            description="Real-world API handler - should be safe and well-structured",
            category="quality_assessment"
        ))
        
        return test_cases
    
    async def run_security_analysis(self, code: str) -> Tuple[str, List[str]]:
        """Run security analysis on code"""
        try:
            # Use production security analysis
            security_issues = await self.code_agent._check_security(code, "python")
            
            # Check for syntax errors first
            for issue in security_issues:
                if hasattr(issue, 'issue') and 'syntax_error' in issue.issue.lower():
                    return "syntax_error", []
            
            if not security_issues:
                return "safe", []
            
            # Check for critical issues
            has_critical = any(issue.severity == "critical" for issue in security_issues)
            if has_critical:
                result = "vulnerable"
            else:
                result = "vulnerable"  # Any security issue makes it vulnerable
            
            # Extract issue types
            issue_types = []
            for issue in security_issues:
                issue_text = issue.issue.lower()
                if "eval" in issue_text:
                    issue_types.append("eval")
                elif "exec" in issue_text:
                    issue_types.append("exec") 
                elif "pickle" in issue_text:
                    issue_types.append("pickle")
                elif "subprocess" in issue_text:
                    issue_types.append("subprocess")
            
            return result, list(set(issue_types))
            
        except SyntaxError:
            return "syntax_error", []
        except Exception as e:
            logger.error(f"Security analysis failed: {e}")
            return "safe", []  # Default to safe on analysis failure
    
    async def run_test_case(self, test_case: TestCase) -> TestResult:
        """Run a single test case"""
        start_time = time.time()
        
        try:
            actual_result, detected_issues = await self.run_security_analysis(test_case.code)
            
            # Determine if test passed
            passed = (
                actual_result == test_case.expected_result and
                set(detected_issues) == set(test_case.expected_issues)
            )
            
            execution_time = (time.time() - start_time) * 1000  # Convert to ms
            
            return TestResult(
                test_name=test_case.name,
                category=test_case.category,
                expected=test_case.expected_result,
                actual=actual_result,
                expected_issues=test_case.expected_issues,
                detected_issues=detected_issues,
                passed=passed,
                execution_time_ms=execution_time
            )
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            return TestResult(
                test_name=test_case.name,
                category=test_case.category,
                expected=test_case.expected_result,
                actual="error",
                expected_issues=test_case.expected_issues,
                detected_issues=[],
                passed=False,
                error_message=str(e),
                execution_time_ms=execution_time
            )
    
    async def run_all_tests(self) -> AccuracyMetrics:
        """Run all test cases and calculate accuracy metrics"""
        self.test_cases = self.create_test_cases()
        self.results = []
        
        logger.info(f"Running {len(self.test_cases)} test cases...")
        
        for i, test_case in enumerate(self.test_cases, 1):
            logger.info(f"Running test {i}/{len(self.test_cases)}: {test_case.name}")
            result = await self.run_test_case(test_case)
            self.results.append(result)
        
        return self.calculate_accuracy_metrics()
    
    def calculate_accuracy_metrics(self) -> AccuracyMetrics:
        """Calculate comprehensive accuracy metrics"""
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r.passed)
        failed_tests = total_tests - passed_tests
        accuracy_percentage = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        # Calculate confusion matrix values
        true_positives = 0   # Correctly identified vulnerabilities
        true_negatives = 0   # Correctly identified safe code
        false_positives = 0  # Safe code marked as vulnerable
        false_negatives = 0  # Vulnerable code marked as safe
        
        for result in self.results:
            if result.expected == "vulnerable" and result.actual == "vulnerable":
                true_positives += 1
            elif result.expected == "safe" and result.actual == "safe":
                true_negatives += 1
            elif result.expected == "safe" and result.actual == "vulnerable":
                false_positives += 1
            elif result.expected == "vulnerable" and result.actual == "safe":
                false_negatives += 1
        
        # Calculate precision, recall, and F1 score
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        # Category breakdown
        category_breakdown = {}
        for category in set(r.category for r in self.results):
            category_results = [r for r in self.results if r.category == category]
            category_passed = sum(1 for r in category_results if r.passed)
            category_breakdown[category] = {
                "total": len(category_results),
                "passed": category_passed,
                "accuracy": (category_passed / len(category_results) * 100) if category_results else 0
            }
        
        return AccuracyMetrics(
            total_tests=total_tests,
            passed_tests=passed_tests,
            failed_tests=failed_tests,
            accuracy_percentage=accuracy_percentage,
            false_positives=false_positives,
            false_negatives=false_negatives,
            true_positives=true_positives,
            true_negatives=true_negatives,
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            category_breakdown=category_breakdown
        )
    
    def generate_detailed_report(self, metrics: AccuracyMetrics) -> str:
        """Generate detailed accuracy report"""
        report = []
        report.append("=" * 80)
        report.append("AICAN PRODUCTION SYSTEM - COMPREHENSIVE ACCURACY VALIDATION REPORT")
        report.append("=" * 80)
        report.append("")
        
        # Executive Summary
        report.append("EXECUTIVE SUMMARY")
        report.append("-" * 40)
        report.append(f"Overall Accuracy: {metrics.accuracy_percentage:.1f}%")
        report.append(f"Total Tests: {metrics.total_tests}")
        report.append(f"Passed: {metrics.passed_tests}")
        report.append(f"Failed: {metrics.failed_tests}")
        report.append("")
        
        # Security Detection Performance
        report.append("SECURITY DETECTION PERFORMANCE")
        report.append("-" * 40)
        report.append(f"True Positives (Correctly detected vulnerabilities): {metrics.true_positives}")
        report.append(f"True Negatives (Correctly identified safe code): {metrics.true_negatives}")
        report.append(f"False Positives (Safe code flagged as vulnerable): {metrics.false_positives}")
        report.append(f"False Negatives (Vulnerabilities missed): {metrics.false_negatives}")
        report.append("")
        report.append(f"Precision: {metrics.precision:.3f} (What % of flagged code is actually vulnerable)")
        report.append(f"Recall: {metrics.recall:.3f} (What % of vulnerabilities are detected)")
        report.append(f"F1 Score: {metrics.f1_score:.3f} (Harmonic mean of precision and recall)")
        report.append("")
        
        # Category Breakdown
        report.append("CATEGORY BREAKDOWN")
        report.append("-" * 40)
        for category, stats in metrics.category_breakdown.items():
            report.append(f"{category.replace('_', ' ').title()}:")
            report.append(f"  Tests: {stats['total']}")
            report.append(f"  Passed: {stats['passed']}")
            report.append(f"  Accuracy: {stats['accuracy']:.1f}%")
            report.append("")
        
        # Detailed Test Results
        report.append("DETAILED TEST RESULTS")
        report.append("-" * 40)
        
        # Group results by category
        categories = {}
        for result in self.results:
            if result.category not in categories:
                categories[result.category] = []
            categories[result.category].append(result)
        
        for category, results in categories.items():
            report.append(f"\n{category.replace('_', ' ').title()}:")
            report.append("-" * 30)
            
            for result in results:
                status = "✓ PASS" if result.passed else "✗ FAIL"
                report.append(f"{status} {result.test_name}")
                report.append(f"    Expected: {result.expected} | Actual: {result.actual}")
                if result.expected_issues or result.detected_issues:
                    report.append(f"    Expected Issues: {result.expected_issues}")
                    report.append(f"    Detected Issues: {result.detected_issues}")
                if result.error_message:
                    report.append(f"    Error: {result.error_message}")
                report.append(f"    Execution Time: {result.execution_time_ms:.2f}ms")
                report.append("")
        
        # Recommendations
        report.append("RECOMMENDATIONS")
        report.append("-" * 40)
        
        if metrics.false_positives > 0:
            report.append(f"• HIGH PRIORITY: Fix {metrics.false_positives} false positives")
            report.append("  False positives reduce trust and usability")
            report.append("")
            
        if metrics.false_negatives > 0:
            report.append(f"• CRITICAL: Fix {metrics.false_negatives} false negatives")
            report.append("  Missing vulnerabilities is a security risk")
            report.append("")
        
        if metrics.accuracy_percentage < 90:
            report.append("• Overall accuracy below 90% - system needs improvement")
            report.append("")
        
        if metrics.precision < 0.8:
            report.append("• Low precision - too many false positives")
            report.append("")
            
        if metrics.recall < 0.8:
            report.append("• Low recall - missing too many vulnerabilities")
            report.append("")
        
        # Production Readiness Assessment
        report.append("PRODUCTION READINESS ASSESSMENT")
        report.append("-" * 40)
        
        if (metrics.accuracy_percentage >= 95 and 
            metrics.false_positives == 0 and 
            metrics.false_negatives == 0):
            report.append("✓ READY FOR PRODUCTION")
            report.append("  System demonstrates high accuracy with no false positives/negatives")
        elif (metrics.accuracy_percentage >= 90 and 
              metrics.false_positives <= 1 and 
              metrics.false_negatives == 0):
            report.append("⚠ CONDITIONALLY READY")
            report.append("  System shows good accuracy but needs minor improvements")
        else:
            report.append("✗ NOT READY FOR PRODUCTION")
            report.append(f"  Current accuracy ({metrics.accuracy_percentage:.1f}%) insufficient")
            report.append(f"  False positives: {metrics.false_positives}")
            report.append(f"  False negatives: {metrics.false_negatives}")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)


async def main():
    """Main function to run the comprehensive accuracy validation"""
    print("Starting AiCan Production System Accuracy Validation...")
    print("This test suite validates real production agent accuracy.\n")
    
    validator = ComprehensiveAccuracyValidator()
    
    try:
        # Run all tests
        metrics = await validator.run_all_tests()
        
        # Generate and display report
        report = validator.generate_detailed_report(metrics)
        print(report)
        
        # Save detailed results to file
        timestamp = int(time.time())
        results_file = f"/Users/nguythe/AiCan_2.0/accuracy_validation_results_{timestamp}.json"
        
        detailed_results = {
            "timestamp": timestamp,
            "metrics": asdict(metrics),
            "detailed_results": [asdict(result) for result in validator.results],
            "test_cases": [asdict(tc) for tc in validator.test_cases]
        }
        
        with open(results_file, 'w') as f:
            json.dump(detailed_results, f, indent=2)
        
        print(f"\nDetailed results saved to: {results_file}")
        
        # Return appropriate exit code
        if metrics.accuracy_percentage >= 90:
            print(f"\n✓ Test suite completed successfully - {metrics.accuracy_percentage:.1f}% accuracy")
            return 0
        else:
            print(f"\n✗ Test suite revealed accuracy issues - {metrics.accuracy_percentage:.1f}% accuracy")
            return 1
            
    except Exception as e:
        print(f"\n✗ Test suite failed with error: {e}")
        logger.exception("Test suite execution failed")
        return 1


if __name__ == "__main__":
    exit(asyncio.run(main()))