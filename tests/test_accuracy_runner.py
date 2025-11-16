#!/usr/bin/env python3
"""Test runner to verify accuracy of code improvements"""

import asyncio
import sys
from pathlib import Path
import time
import json

# Add project to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
from aican.agents.autonomous_code_improver import AutonomousCodeImprover


async def analyze_test_file():
    """Analyze the test file before improvement"""
    print("🔍 ACCURACY TEST: Analyzing test file before improvement")
    print("="*60)
    
    # Create Tu Agent and improver
    tu_agent = create_tu_agent_supervisor()
    improver = AutonomousCodeImprover(tu_agent)
    
    test_file = "/Users/nguythe/AiCan_2.0/accuracy_test_file.py"
    
    # Read the file
    with open(test_file, 'r') as f:
        original_code = f.read()
    
    print(f"📁 File: {test_file}")
    print(f"📏 Original file size: {len(original_code)} characters")
    line_count = len(original_code.splitlines())
    line_count = len(original_code.split('\n'))
    print(f"📊 Original line count: {line_count} lines")
    
    # Calculate metrics
    metrics = await improver._calculate_metrics(test_file, original_code)
    
    print(f"\n📈 ORIGINAL QUALITY METRICS:")
    print(f"   Overall Score: {metrics.overall_score:.3f}")
    print(f"   Needs Improvement: {metrics.needs_improvement()}")
    
    # Check specific issues
    security_issues = await improver.code_agent._check_security(original_code, "python")
    performance_issues = await improver.code_agent._check_performance(original_code, "python")
    
    print(f"\n🛡️  SECURITY ISSUES FOUND: {len(security_issues)}")
    for i, issue in enumerate(security_issues, 1):
        print(f"   {i}. {issue['issue']} (severity: {issue['severity']})")
    
    print(f"\n⚡ PERFORMANCE ISSUES FOUND: {len(performance_issues)}")
    for i, issue in enumerate(performance_issues, 1):
        print(f"   {i}. {issue['issue']}")
    
    # Count functions without docstrings
    code_lines = original_code.split('\n')
    functions_without_docs = len([line for line in code_lines
                                if line.strip().startswith('def ') and
                                '"""' not in original_code[original_code.find(line):original_code.find(line)+200]])
    
    print(f"\n📝 DOCUMENTATION ISSUES:")
    print(f"   Functions without docstrings: {functions_without_docs}")
    
    print(f"\n🎯 EXPECTED IMPROVEMENTS:")
    print(f"   - Replace eval() with ast.literal_eval()")
    print(f"   - Replace exec() with safer alternatives")
    print(f"   - Add docstrings to functions")
    print(f"   - Add type hints")
    print(f"   - Improve error handling")
    
    return {
        "original_metrics": metrics,
        "security_issues": len(security_issues),
        "performance_issues": len(performance_issues),
        "functions_without_docs": functions_without_docs,
        "original_code": original_code
    }


async def wait_for_improvements():
    """Wait for the autonomous system to process the file"""
    print(f"\n⏳ Waiting for autonomous improvement system to process the file...")
    print("   (This may take 30-60 seconds)")
    
    # Wait for next improvement cycle
    await asyncio.sleep(45)
    
    # Check if backup was created (indicates improvement was attempted)
    test_file = "/Users/nguythe/AiCan_2.0/accuracy_test_file.py"
    backup_files = list(Path(".").glob("accuracy_test_file.py.backup_*"))
    
    if backup_files:
        print(f"✅ Backup created: {backup_files[-1].name}")
        return True
    else:
        print("⏳ Still processing... waiting another 30 seconds")
        await asyncio.sleep(30)
        backup_files = list(Path(".").glob("accuracy_test_file.py.backup_*"))
        return len(backup_files) > 0


async def analyze_improvements():
    """Analyze the improvements made to the test file"""
    print(f"\n🔍 ANALYZING IMPROVEMENTS")
    print("="*60)
    
    test_file = "/Users/nguythe/AiCan_2.0/accuracy_test_file.py"
    backup_files = list(Path(".").glob("accuracy_test_file.py.backup_*"))
    
    if not backup_files:
        print("❌ No backup file found - improvements may not have been applied yet")
        return None
    
    # Get the most recent backup
    latest_backup = max(backup_files, key=lambda p: p.stat().st_mtime)
    
    print(f"📁 Original (backup): {latest_backup}")
    print(f"📁 Improved file: {test_file}")
    
    # Read both files
    with open(latest_backup, 'r') as f:
        original_code = f.read()
    
    with open(test_file, 'r') as f:
        improved_code = f.read()
    
    print(f"\n📊 FILE SIZE COMPARISON:")
    original_lines = len(original_code.splitlines())
    improved_lines = len(improved_code.splitlines())
    print(f"   Original: {len(original_code)} characters, {original_lines} lines")
    orig_lines = len(original_code.split('\n'))
    improved_lines = len(improved_code.split('\n'))
    print(f"   Original: {len(original_code)} characters, {orig_lines} lines")
    print(f"   Improved: {len(improved_code)} characters, {improved_lines} lines")
    print(f"   Difference: {len(improved_code) - len(original_code):+d} characters")
    
    # Check specific improvements
    improvements_found = []
    
    # Security improvements
    if "eval(" in original_code and "eval(" not in improved_code:
        improvements_found.append("✅ Removed eval() security risk")
    elif "eval(" in original_code and "ast.literal_eval(" in improved_code:
        improvements_found.append("✅ Replaced eval() with ast.literal_eval()")
    
    if "exec(" in original_code and "exec(" not in improved_code:
        improvements_found.append("✅ Removed exec() security risk")
    
    # Documentation improvements
    original_docstrings = original_code.count('"""')
    improved_docstrings = improved_code.count('"""')
    if improved_docstrings > original_docstrings:
        improvements_found.append(f"✅ Added {improved_docstrings - original_docstrings} docstrings")
    
    # Type hints improvements
    if "def " in original_code and " -> " in improved_code and " -> " not in original_code:
        improvements_found.append("✅ Added type hints")
    
    print(f"\n🎯 IMPROVEMENTS DETECTED:")
    if improvements_found:
        for improvement in improvements_found:
            print(f"   {improvement}")
    else:
        print("   ⚠️  No obvious improvements detected in code content")
    
    # Quality score comparison
    tu_agent = create_tu_agent_supervisor()
    improver = AutonomousCodeImprover(tu_agent)
    
    original_metrics = await improver._calculate_metrics(test_file + ".backup", original_code)
    improved_metrics = await improver._calculate_metrics(test_file, improved_code)
    
    print(f"\n📈 QUALITY SCORE COMPARISON:")
    print(f"   Original Score: {original_metrics.overall_score:.3f}")
    print(f"   Improved Score: {improved_metrics.overall_score:.3f}")
    print(f"   Improvement: {improved_metrics.overall_score - original_metrics.overall_score:+.3f}")
    
    if improved_metrics.overall_score > original_metrics.overall_score:
        print("   ✅ Quality improved!")
    elif improved_metrics.overall_score == original_metrics.overall_score:
        print("   ⚠️  Quality unchanged")
    else:
        print("   ❌ Quality decreased")
    
    return {
        "improvements_found": improvements_found,
        "original_score": original_metrics.overall_score,
        "improved_score": improved_metrics.overall_score,
        "improvement_delta": improved_metrics.overall_score - original_metrics.overall_score
    }


async def main():
    """Run the comprehensive accuracy test"""
    print("🚀 STARTING COMPREHENSIVE ACCURACY TEST")
    print("="*60)
    
    # Step 1: Analyze original file
    original_analysis = await analyze_test_file()
    
    # Step 2: Wait for improvements
    improvements_made = await wait_for_improvements()
    
    if not improvements_made:
        print("❌ No improvements were made - system may not be processing files")
        return
    
    # Step 3: Analyze improvements
    improvement_analysis = await analyze_improvements()
    
    if improvement_analysis:
        print(f"\n🏆 ACCURACY TEST RESULTS:")
        print("="*60)
        print(f"✅ Test file processed successfully")
        print(f"✅ Backup created (safety check passed)")
        print(f"✅ Improvements applied: {len(improvement_analysis['improvements_found'])}")
        print(f"✅ Quality score change: {improvement_analysis['improvement_delta']:+.3f}")
        
        if improvement_analysis['improvement_delta'] > 0:
            print("🎉 ACCURACY TEST PASSED - Code quality improved!")
        else:
            print("⚠️  ACCURACY TEST MARGINAL - No quality improvement detected")
    else:
        print("❌ ACCURACY TEST FAILED - Could not analyze improvements")


if __name__ == "__main__":
    asyncio.run(main())