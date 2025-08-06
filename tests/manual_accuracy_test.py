#!/usr/bin/env python3
"""Manual accuracy test of improvement functions"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
from aican.agents.autonomous_code_improver import AutonomousCodeImprover


async def test_improvement_accuracy():
    """Test the accuracy of individual improvement functions"""
    print("🧪 MANUAL ACCURACY TEST")
    print("="*50)
    
    # Create improver
    tu_agent = create_tu_agent_supervisor()
    improver = AutonomousCodeImprover(tu_agent)
    
    # Test 1: Security improvements
    print("\n🛡️  TEST 1: Security Improvements")
    print("-" * 30)
    
    security_test_code = '''
def dangerous_function(user_input):
    result = eval(user_input)  # Security risk
    return result

def execute_code(code):
    exec(code)  # Another security risk
'''
    
    print("Original code:")
    print(security_test_code)
    
    fixed_code = await improver._fix_security_issues(security_test_code)
    print("\nFixed code:")
    print(fixed_code)
    
    # Verify fixes
    security_improvements = []
    if "eval(" in security_test_code and "ast.literal_eval(" in fixed_code:
        security_improvements.append("✅ eval() → ast.literal_eval()")
    if "eval(" in security_test_code and "eval(" not in fixed_code:
        security_improvements.append("✅ eval() removed")
    
    print(f"\nSecurity improvements: {len(security_improvements)}")
    for improvement in security_improvements:
        print(f"  {improvement}")
    
    # Test 2: Documentation improvements
    print("\n📝 TEST 2: Documentation Improvements")
    print("-" * 35)
    
    doc_test_code = '''
def calculate_sum(a, b):
    return a + b

def process_data(items):
    result = []
    for item in items:
        if item:
            result.append(item.strip())
    return result

class DataHandler:
    def __init__(self):
        self.data = []
    
    def add_item(self, item):
        self.data.append(item)
'''
    
    print("Original code (no docstrings):")
    print(doc_test_code)
    
    documented_code = await improver._improve_documentation(doc_test_code)
    print("\nDocumented code:")
    print(documented_code)
    
    # Count docstrings added
    original_docstrings = doc_test_code.count('"""')
    improved_docstrings = documented_code.count('"""')
    docstrings_added = improved_docstrings - original_docstrings
    
    print(f"\nDocumentation improvements:")
    print(f"  ✅ Docstrings added: {docstrings_added}")
    
    # Test 3: Code analysis accuracy
    print("\n📊 TEST 3: Code Analysis Accuracy")
    print("-" * 32)
    
    analysis_test_code = '''
def complex_function(data):
    # Triple nested loop (performance issue)
    for i in range(len(data)):
        for j in range(len(data)):
            for k in range(len(data)):
                print(data[i], data[j], data[k])
    
    # Security issue
    user_input = input("Enter expression: ")
    result = eval(user_input)
    
    return result
'''
    
    # Test security analysis
    security_issues = await improver.code_agent._check_security(analysis_test_code, "python")
    print(f"Security issues detected: {len(security_issues)}")
    for i, issue in enumerate(security_issues, 1):
        print(f"  {i}. {issue['issue']} (severity: {issue['severity']})")
    
    # Test performance analysis
    performance_issues = await improver.code_agent._check_performance(analysis_test_code, "python")
    print(f"\nPerformance issues detected: {len(performance_issues)}")
    for i, issue in enumerate(performance_issues, 1):
        print(f"  {i}. {issue['issue']}")
    
    # Test 4: Quality scoring accuracy
    print("\n📈 TEST 4: Quality Scoring Accuracy")
    print("-" * 32)
    
    # Test with our accuracy test file
    with open("/Users/nguythe/AiCan_2.0/accuracy_test_file.py", 'r') as f:
        test_file_code = f.read()
    
    metrics = await improver._calculate_metrics("/Users/nguythe/AiCan_2.0/accuracy_test_file.py", test_file_code)
    
    print(f"Test file quality metrics:")
    print(f"  Overall Score: {metrics.overall_score:.3f}")
    print(f"  Needs Improvement: {metrics.needs_improvement()}")
    print(f"  Threshold: {improver.min_quality_threshold}")
    
    # Test improvement after fixes
    fixed_test_code = await improver._fix_security_issues(test_file_code)
    documented_test_code = await improver._improve_documentation(fixed_test_code)
    
    improved_metrics = await improver._calculate_metrics("/Users/nguythe/AiCan_2.0/accuracy_test_file.py", documented_test_code)
    
    print(f"\nAfter improvements:")
    print(f"  Improved Score: {improved_metrics.overall_score:.3f}")
    print(f"  Score Change: {improved_metrics.overall_score - metrics.overall_score:+.3f}")
    
    # Summary
    print(f"\n🏆 ACCURACY TEST SUMMARY")
    print("=" * 50)
    
    total_tests = 4
    passed_tests = 0
    
    # Test 1: Security
    if len(security_improvements) > 0:
        print("✅ Security improvements: PASSED")
        passed_tests += 1
    else:
        print("❌ Security improvements: FAILED")
    
    # Test 2: Documentation
    if docstrings_added > 0:
        print("✅ Documentation improvements: PASSED")
        passed_tests += 1
    else:
        print("❌ Documentation improvements: FAILED")
    
    # Test 3: Analysis
    if len(security_issues) > 0 and len(performance_issues) > 0:
        print("✅ Code analysis detection: PASSED")
        passed_tests += 1
    else:
        print("❌ Code analysis detection: FAILED")
    
    # Test 4: Quality scoring
    if improved_metrics.overall_score > metrics.overall_score:
        print("✅ Quality improvement scoring: PASSED")
        passed_tests += 1
    else:
        print("❌ Quality improvement scoring: FAILED")
    
    print(f"\n📊 FINAL RESULT: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("🎉 ALL ACCURACY TESTS PASSED!")
    elif passed_tests >= total_tests * 0.75:
        print("✅ MOST ACCURACY TESTS PASSED!")
    else:
        print("⚠️  SOME ACCURACY TESTS FAILED")
    
    return passed_tests / total_tests


if __name__ == "__main__":
    asyncio.run(test_improvement_accuracy())