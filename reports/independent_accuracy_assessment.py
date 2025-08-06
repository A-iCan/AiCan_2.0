#!/usr/bin/env python3
"""
Independent Accuracy Assessment of AiCan 2.0 Code Improvement System
Critical evaluation with edge cases and real-world scenarios
"""

import asyncio
import sys
from pathlib import Path
import ast
import tempfile
import subprocess
import json

sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
from aican.agents.autonomous_code_improver import AutonomousCodeImprover


class AccuracyAssessment:
    def __init__(self):
        self.results = {}
        self.edge_cases = []
        self.false_positives = []
        self.false_negatives = []
        
    async def run_comprehensive_assessment(self):
        """Run comprehensive accuracy assessment"""
        print("🔍 INDEPENDENT ACCURACY ASSESSMENT")
        print("="*50)
        print("Critical evaluation of AiCan 2.0 improvement accuracy")
        
        # Initialize system
        tu_agent = create_tu_agent_supervisor()
        improver = AutonomousCodeImprover(tu_agent)
        
        # Test 1: Edge Case Analysis
        await self.test_edge_cases(improver)
        
        # Test 2: False Positive Detection
        await self.test_false_positives(improver)
        
        # Test 3: False Negative Detection  
        await self.test_false_negatives(improver)
        
        # Test 4: Real-world Code Assessment
        await self.test_real_world_accuracy(improver)
        
        # Test 5: Improvement Quality Validation
        await self.validate_improvement_quality(improver)
        
        # Generate assessment report
        self.generate_assessment_report()
        
    async def test_edge_cases(self, improver):
        """Test edge cases that might break the system"""
        print("\n🔬 TEST 1: Edge Case Analysis")
        print("-" * 30)
        
        edge_cases = [
            # Case 1: eval() in string literals (should NOT be flagged)
            {
                "name": "eval_in_string",
                "code": '''
def print_warning():
    print("Warning: eval() is dangerous")
    return "eval() should be avoided"
''',
                "should_flag": False,
                "description": "eval() in string literals should not trigger security fixes"
            },
            
            # Case 2: eval() in comments (should NOT be flagged)
            {
                "name": "eval_in_comments", 
                "code": '''
def safe_function():
    # This function doesn't use eval() like the old version
    return "safe"
''',
                "should_flag": False,
                "description": "eval() in comments should not trigger fixes"
            },
            
            # Case 3: Complex nested eval() (SHOULD be flagged)
            {
                "name": "nested_eval",
                "code": '''
def complex_eval():
    x = eval(eval("'2+2'"))  # Nested eval - very dangerous
    return x
''',
                "should_flag": True,
                "description": "Nested eval() should be detected"
            },
            
            # Case 4: Empty functions (should not break)
            {
                "name": "empty_function",
                "code": '''
def empty_func():
    pass

def another_empty():
    """Docstring only"""
    pass
''',
                "should_flag": False,
                "description": "Empty functions should not cause errors"
            },
            
            # Case 5: Already well-documented code (should not over-document)
            {
                "name": "well_documented",
                "code": '''
def well_documented_function(x: int, y: int) -> int:
    """
    Calculate the sum of two integers.
    
    Args:
        x: First integer
        y: Second integer
        
    Returns:
        Sum of x and y
    """
    return x + y
''',
                "should_flag": False,
                "description": "Well-documented code should not be over-documented"
            }
        ]
        
        for case in edge_cases:
            print(f"\n  Testing: {case['name']}")
            
            # Test security analysis
            security_issues = await improver.code_agent._check_security(case['code'], "python")
            has_security_flag = len(security_issues) > 0
            
            # Test documentation analysis
            doc_result = await improver.code_agent._generate_documentation(case['code'])
            original_docstrings = case['code'].count('"""')
            improved_docstrings = doc_result['documented_code'].count('"""')
            has_doc_flag = improved_docstrings > original_docstrings
            
            # Evaluate accuracy
            expected_flag = case['should_flag']
            actual_flag = has_security_flag or has_doc_flag
            
            if expected_flag == actual_flag:
                print(f"    ✅ CORRECT: {case['description']}")
            else:
                print(f"    ❌ INCORRECT: {case['description']}")  
                if expected_flag and not actual_flag:
                    self.false_negatives.append(case)
                elif not expected_flag and actual_flag:
                    self.false_positives.append(case)
                    
            self.edge_cases.append({
                **case,
                "expected": expected_flag,
                "actual": actual_flag,
                "correct": expected_flag == actual_flag
            })
            
    async def test_false_positives(self, improver):
        """Test for false positive detections"""
        print("\n🚨 TEST 2: False Positive Detection")
        print("-" * 35)
        
        # Test cases that should NOT be flagged as issues
        clean_codes = [
            {
                "name": "mathematical_evaluation",
                "code": '''
import math
def calculate_area(radius):
    """Calculate circle area"""
    return math.pi * radius ** 2
''',
                "expected_issues": 0
            },
            
            {
                "name": "proper_error_handling",
                "code": '''
import json
def load_config(filename):
    """Load configuration file safely"""
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
''',
                "expected_issues": 0
            },
            
            {
                "name": "well_structured_code",
                "code": '''
from typing import List, Optional

def process_items(items: List[str]) -> Optional[List[str]]:
    """Process a list of items safely"""
    if not items:
        return None
    
    result = []
    for item in items:
        if item and item.strip():
            result.append(item.strip().lower())
    
    return result if result else None
''',
                "expected_issues": 0
            }
        ]
        
        false_positive_count = 0
        
        for case in clean_codes:
            print(f"\n  Testing: {case['name']}")
            
            # Check for security issues
            security_issues = await improver.code_agent._check_security(case['code'], "python")
            performance_issues = await improver.code_agent._check_performance(case['code'], "python")
            
            total_issues = len(security_issues) + len(performance_issues)
            
            if total_issues > case['expected_issues']:
                print(f"    ❌ FALSE POSITIVE: Found {total_issues} issues, expected {case['expected_issues']}")
                false_positive_count += 1
                
                for issue in security_issues:
                    print(f"      - Security: {issue['issue']}")
                for issue in performance_issues:
                    print(f"      - Performance: {issue['issue']}")
            else:
                print(f"    ✅ CORRECT: No false issues detected")
                
        print(f"\n  False Positive Rate: {false_positive_count}/{len(clean_codes)} = {false_positive_count/len(clean_codes)*100:.1f}%")
        
    async def test_false_negatives(self, improver):
        """Test for false negative detections (missed issues)"""
        print("\n🎯 TEST 3: False Negative Detection")
        print("-" * 34)
        
        # Test cases with KNOWN issues that MUST be detected
        problematic_codes = [
            {
                "name": "obvious_eval_security",
                "code": '''
def dangerous_calc(user_input):
    return eval(user_input)  # MUST be detected
''',
                "expected_security_issues": 1,
                "expected_performance_issues": 0
            },
            
            {
                "name": "obvious_performance_issue",
                "code": '''
def slow_algorithm(data):
    result = []
    for i in range(len(data)):
        for j in range(len(data)):
            for k in range(len(data)):  # MUST be detected
                result.append(data[i] + data[j] + data[k])
    return result
''',
                "expected_security_issues": 0,
                "expected_performance_issues": 1
            },
            
            {
                "name": "multiple_security_issues",
                "code": '''
import pickle
def unsafe_operations(user_data, user_code):
    obj = pickle.loads(user_data)  # MUST be detected
    result = eval(user_code)       # MUST be detected
    exec(user_code)               # MUST be detected
    return obj, result
''',
                "expected_security_issues": 3,
                "expected_performance_issues": 0
            }
        ]
        
        false_negative_count = 0
        
        for case in problematic_codes:
            print(f"\n  Testing: {case['name']}")
            
            security_issues = await improver.code_agent._check_security(case['code'], "python")
            performance_issues = await improver.code_agent._check_performance(case['code'], "python")
            
            security_found = len(security_issues)
            performance_found = len(performance_issues)
            
            security_missed = max(0, case['expected_security_issues'] - security_found)
            performance_missed = max(0, case['expected_performance_issues'] - performance_found)
            
            if security_missed > 0 or performance_missed > 0:
                print(f"    ❌ FALSE NEGATIVE: Missed {security_missed} security, {performance_missed} performance issues")
                false_negative_count += 1
            else:
                print(f"    ✅ CORRECT: Found {security_found} security, {performance_found} performance issues")
                
        print(f"\n  False Negative Rate: {false_negative_count}/{len(problematic_codes)} = {false_negative_count/len(problematic_codes)*100:.1f}%")
        
    async def test_real_world_accuracy(self, improver):
        """Test accuracy on real project files"""
        print("\n🌍 TEST 4: Real-World Code Assessment")
        print("-" * 37)
        
        # Find actual Python files in the project
        python_files = list(Path(".").glob("**/*.py"))
        
        # Filter to reasonable sized files for testing
        test_files = []
        for file_path in python_files[:10]:  # Test first 10 files
            try:
                if file_path.stat().st_size < 50000:  # Under 50KB
                    test_files.append(file_path)
            except:
                continue
                
        print(f"  Testing {len(test_files)} real project files...")
        
        successful_analyses = 0
        analysis_errors = 0
        syntax_errors_introduced = 0
        
        for file_path in test_files:
            try:
                print(f"\n    Analyzing: {file_path.name}")
                
                # Read file
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    code = f.read()
                
                # Test if original code is valid Python
                try:
                    ast.parse(code)
                    original_valid = True
                except:
                    original_valid = False
                    print(f"      ⚠️  Original file has syntax issues")
                    continue
                
                # Run analysis
                security_issues = await improver.code_agent._check_security(code, "python")
                performance_issues = await improver.code_agent._check_performance(code, "python")
                
                # Test improvements don't break syntax
                if len(security_issues) > 0:
                    try:
                        improved_code = await improver._fix_security_issues(code)
                        ast.parse(improved_code)  # Verify still valid
                        print(f"      ✅ Security fixes preserve syntax")
                    except Exception as e:
                        syntax_errors_introduced += 1
                        print(f"      ❌ Security fix broke syntax: {e}")
                
                # Test documentation improvements
                try:
                    doc_result = await improver.code_agent._generate_documentation(code)
                    documented_code = doc_result['documented_code']
                    ast.parse(documented_code)  # Verify still valid
                    print(f"      ✅ Documentation additions preserve syntax")
                except Exception as e:
                    syntax_errors_introduced += 1
                    print(f"      ❌ Documentation broke syntax: {e}")
                
                successful_analyses += 1
                
            except Exception as e:
                analysis_errors += 1
                print(f"      ❌ Analysis failed: {e}")
                
        print(f"\n  Real-world accuracy summary:")
        print(f"    Successful analyses: {successful_analyses}/{len(test_files)}")
        print(f"    Analysis errors: {analysis_errors}")
        print(f"    Syntax errors introduced: {syntax_errors_introduced}")
        print(f"    Success rate: {successful_analyses/len(test_files)*100:.1f}%")
        
    async def validate_improvement_quality(self, improver):
        """Validate that improvements actually improve code quality"""
        print("\n📈 TEST 5: Improvement Quality Validation")
        print("-" * 40)
        
        test_cases = [
            {
                "name": "security_improvement",
                "original": '''
def unsafe_eval(user_input):
    return eval(user_input)
''',
                "improvement_type": "security"
            },
            
            {
                "name": "documentation_improvement", 
                "original": '''
def calculate_total(items):
    total = 0
    for item in items:
        total += item
    return total
''',
                "improvement_type": "documentation"
            }
        ]
        
        quality_improvements = 0
        
        for case in test_cases:
            print(f"\n    Testing: {case['name']}")
            
            # Calculate original metrics
            original_metrics = await improver._calculate_metrics("test.py", case['original'])
            original_score = original_metrics.overall_score
            
            # Apply improvement
            if case['improvement_type'] == "security":
                improved_code = await improver._fix_security_issues(case['original'])
            elif case['improvement_type'] == "documentation":
                improved_code = await improver._improve_documentation(case['original'])
            
            # Calculate improved metrics
            improved_metrics = await improver._calculate_metrics("test.py", improved_code)
            improved_score = improved_metrics.overall_score
            
            improvement_delta = improved_score - original_score
            
            print(f"      Original score: {original_score:.3f}")
            print(f"      Improved score: {improved_score:.3f}")
            print(f"      Improvement: {improvement_delta:+.3f}")
            
            if improvement_delta > 0:
                print(f"      ✅ Quality improved")
                quality_improvements += 1
            else:
                print(f"      ❌ Quality did not improve")
                
        print(f"\n  Quality improvement rate: {quality_improvements}/{len(test_cases)} = {quality_improvements/len(test_cases)*100:.1f}%")
        
    def generate_assessment_report(self):
        """Generate comprehensive assessment report"""
        print("\n" + "="*60)
        print("🎯 INDEPENDENT ACCURACY ASSESSMENT REPORT")
        print("="*60)
        
        # Calculate overall metrics
        total_edge_cases = len(self.edge_cases)
        correct_edge_cases = sum(1 for case in self.edge_cases if case['correct'])
        edge_case_accuracy = correct_edge_cases / total_edge_cases * 100 if total_edge_cases > 0 else 0
        
        false_positive_rate = len(self.false_positives) / total_edge_cases * 100 if total_edge_cases > 0 else 0
        false_negative_rate = len(self.false_negatives) / total_edge_cases * 100 if total_edge_cases > 0 else 0
        
        print(f"\n📊 ACCURACY METRICS:")
        print(f"   Edge Case Accuracy: {edge_case_accuracy:.1f}%")
        print(f"   False Positive Rate: {false_positive_rate:.1f}%") 
        print(f"   False Negative Rate: {false_negative_rate:.1f}%")
        
        print(f"\n🔍 DETAILED FINDINGS:")
        
        if len(self.false_positives) > 0:
            print(f"\n❌ FALSE POSITIVES DETECTED ({len(self.false_positives)}):")
            for fp in self.false_positives:
                print(f"   - {fp['name']}: {fp['description']}")
                
        if len(self.false_negatives) > 0:
            print(f"\n❌ FALSE NEGATIVES DETECTED ({len(self.false_negatives)}):")
            for fn in self.false_negatives:
                print(f"   - {fn['name']}: {fn['description']}")
                
        if len(self.false_positives) == 0 and len(self.false_negatives) == 0:
            print("\n✅ NO FALSE POSITIVES OR NEGATIVES DETECTED")
            
        # Overall assessment
        print(f"\n🏆 OVERALL ASSESSMENT:")
        
        if edge_case_accuracy >= 95 and false_positive_rate < 5 and false_negative_rate < 5:
            print("✅ EXCELLENT ACCURACY - System performs at production quality")
        elif edge_case_accuracy >= 85 and false_positive_rate < 10 and false_negative_rate < 10:
            print("✅ GOOD ACCURACY - System performs well with minor issues")
        elif edge_case_accuracy >= 70:
            print("⚠️  MODERATE ACCURACY - System needs improvement before production")
        else:
            print("❌ POOR ACCURACY - System requires significant fixes")
            
        print(f"\n📋 RECOMMENDATIONS:")
        if false_positive_rate > 5:
            print("   - Reduce false positive rate by improving detection specificity")
        if false_negative_rate > 5:
            print("   - Reduce false negative rate by expanding detection coverage")
        if edge_case_accuracy < 90:
            print("   - Improve edge case handling for production readiness")
            
        return {
            "edge_case_accuracy": edge_case_accuracy,
            "false_positive_rate": false_positive_rate,
            "false_negative_rate": false_negative_rate,
            "false_positives": self.false_positives,
            "false_negatives": self.false_negatives
        }


async def main():
    """Run independent accuracy assessment"""
    assessment = AccuracyAssessment()
    await assessment.run_comprehensive_assessment()


if __name__ == "__main__":
    asyncio.run(main())