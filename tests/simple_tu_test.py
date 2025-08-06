#!/usr/bin/env python3
"""Simple Tu Agent test"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor, OperationType, ApprovalPriority


async def simple_tu_test():
    """Simple test of Tu Agent functionality"""
    print("🤖 SIMPLE TU AGENT TEST")
    print("="*30)
    
    # Create Tu Agent
    tu_agent = create_tu_agent_supervisor()
    
    print("✅ Tu Agent created successfully")
    print(f"Agent ID: {tu_agent.agent_id}")
    
    # Test approval request
    print("\n📝 Testing approval request...")
    
    request_id = await tu_agent.request_approval(
        operation_type=OperationType.CODE_MODIFICATION,
        description="Test code improvement: Fix security issue",
        details={"file_path": "/test/file.py", "type": "security"},
        requesting_agent="test_agent",
        priority=ApprovalPriority.NORMAL
    )
    
    print(f"✅ Approval request submitted: {request_id}")
    
    # Wait a moment for processing
    await asyncio.sleep(2)
    
    # Test metrics
    print("\n📊 Testing metrics...")
    metrics = tu_agent.get_approval_metrics()
    print(f"Metrics: {metrics}")
    
    print("\n🎉 Tu Agent basic functionality test completed!")


if __name__ == "__main__":
    asyncio.run(simple_tu_test())