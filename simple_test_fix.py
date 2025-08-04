#!/usr/bin/env python3
"""Simple test to verify improvements work"""

import asyncio
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent))

from aican.agents.simple_code_agent import SimpleCodeAgent


async def test_simple_fix():
    agent = SimpleCodeAgent()
    
    # Test code with security issue
    test_code = '''
def dangerous_eval(user_input):
    result = eval(user_input)  # Security issue
    return result

def nested_loops(data):
    for i in range(len(data)):
        for j in range(len(data)):
            for k in range(len(data)):  # Performance issue
                print(data[i], data[j], data[k])
'''
    
    print("Original code:")
    print(test_code)
    print("\n" + "="*50 + "\n")
    
    # Test security check
    security_issues = await agent._check_security(test_code, "python")
    print(f"Security issues found: {len(security_issues)}")
    for issue in security_issues:
        print(f"  - {issue['issue']} (severity: {issue['severity']})")
    
    # Test performance check
    performance_issues = await agent._check_performance(test_code, "python")
    print(f"\nPerformance issues found: {len(performance_issues)}")
    for issue in performance_issues:
        print(f"  - {issue['issue']}")
    
    # Test refactoring
    refactor_result = await agent._refactor_code(test_code)
    print(f"\nRefactored code:")
    print(refactor_result['refactored_code'])
    print(f"Changes made: {refactor_result['changes']}")


if __name__ == "__main__":
    asyncio.run(test_simple_fix())