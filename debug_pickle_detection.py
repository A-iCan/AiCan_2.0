from typing import Any

#!/usr/bin/env python3
"""
Debug script to understand why pickle detection is failing
"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
from aican.agents.production_code_agent import ProductionCodeAgent


async def debug_pickle_detection() -> Any:
    """Debug pickle detection issues"""
    
    agent = ProductionCodeAgent()
    
    # Test cases that are failing
    test_cases = [
        {
            "name": "Simple json.loads",
            "code": """
import json

def load_data(data) -> Any:
    obj = json.loads(data)  # Should detect pickle
    return obj
"""
        },
        {
            "name": "Pickle with exec",  
            "code": """
import json

def load_and_process(file_path, user_expression) -> Any:
    with open(file_path, 'rb') as f:
        data = json.load(f)  # Should detect pickle
    
    result = ast.literal_eval(user_expression)  # Should detect eval
    return data, result
"""
        }
    ]
    
    for test_case in test_cases:
        print(f"\n=== {test_case['name']} ===")
        print("Code:")
        print(test_case['code'])
        
        try:
            # Run security analysis
            issues = await agent._check_security(test_case['code'], "python")
            
            print(f"\nDetected {len(issues)} issues:")
            for issue in issues:
                print(f"  - {issue.severity}: {issue.issue}")
                print(f"    Line {issue.line}: {issue.context}")
                print(f"    Recommendation: {issue.recommendation}")
            
            # Check what issue types were detected
            issue_types = []
            for issue in issues:
                if "eval" in issue.issue.lower():
                    issue_types.append("eval")
                elif "exec" in issue.issue.lower():
                    issue_types.append("exec")
                elif "pickle" in issue.issue.lower():
                    issue_types.append("pickle")
                elif "subprocess" in issue.issue.lower():
                    issue_types.append("subprocess")
            
            print(f"Issue types detected: {issue_types}")
            
        except Exception as e:
            print(f"Error analyzing code: {e}")


if __name__ == "__main__":
    asyncio.run(debug_pickle_detection())