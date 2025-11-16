#!/usr/bin/env python3
"""Test actual code improvement application"""

import asyncio
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent))

# SimpleCodeAgent module doesn't exist - skip this import
# from aican.agents.simple_code_agent import SimpleCodeAgent


async def test_actual_improvement():
    # agent = SimpleCodeAgent()  # Commented out - module doesn't exist
    
    # Test documentation improvement - SKIPPED (SimpleCodeAgent doesn't exist)
    # test_code = '''
# def calculate_sum(a, b):
#     result = a + b
#     return result
#
# def process_data(data):
#     for item in data:
#         print(item)
# '''
#
#     print("Original code:")
#     print(test_code)
#     print("\n" + "="*50 + "\n")
#
#     # Test documentation generation
#     doc_result = await agent._generate_documentation(test_code)
#     print("Documented code:")
#     print(doc_result['documented_code'])
#     print(f"Functions documented: {doc_result['functions_documented']}")
#
#     print("\n" + "="*50 + "\n")
    
    # Test security fix
    security_code = '''
def evaluate_input(user_input):
    result = eval(user_input)
    return result
'''
    
    print("Code with security issue:")
    print(security_code)
    
    # Create a simple autonomous improver to test fix_security_issues
    from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
    from aican.agents.autonomous_code_improver import AutonomousCodeImprover
    
    tu_agent = create_tu_agent_supervisor()
    improver = AutonomousCodeImprover(tu_agent)
    
    fixed_code = await improver._fix_security_issues(security_code)
    print("\nFixed code:")
    print(fixed_code)
    
    print(f"\nImprovement applied: {'eval(' not in fixed_code}")


if __name__ == "__main__":
    asyncio.run(test_actual_improvement())