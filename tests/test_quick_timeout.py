#!/usr/bin/env python3
"""
Quick test to verify timeout functionality
"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from aican.orchestrator.core import WorkflowExecutor

async def test_timeout():
    """Test timeout handling"""
    executor = WorkflowExecutor()
    
    # Create a step config with very short timeout
    step_config = {
        "id": "timeout_test", 
        "type": "slow_operation",
        "timeout": 0.01  # 10ms timeout
    }
    
    # The _execute_step_logic method should take longer than timeout
    async def slow_logic(step_config, context=None):
        await asyncio.sleep(0.1)  # 100ms - longer than timeout
        return "completed"
    
    # Replace the method
    executor._execute_step_logic = slow_logic
    
    # Execute and check result
    result = await executor.execute_step(step_config)
    
    print(f"Result: {result}")
    
    if result["status"] == "timeout":
        print("✅ Timeout handling works correctly")
        return True
    else:
        print(f"❌ Expected 'timeout', got '{result['status']}'")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_timeout())
    sys.exit(0 if success else 1)