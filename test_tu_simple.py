#!/usr/bin/env python3
"""
Simple Tu Agent Test - Core functionality only
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent))

async def main():
    print("""
╔══════════════════════════════════════════════════════════════════╗
║                  Tu Agent Core Functionality Test                  ║
║                                                                   ║
║          Chain of Command: Claude Code → Tu Agent → User          ║
╚══════════════════════════════════════════════════════════════════╝
    """)
    
    # Test 1: Tu Agent Basic Operations
    print("\n🧪 Test 1: Tu Agent Core Operations")
    print("=" * 50)
    
    from aican.agents.tu_agent_supervisor import (
        TuAgentSupervisor, 
        OperationType, 
        ApprovalPriority
    )
    
    tu_agent = TuAgentSupervisor()
    await tu_agent.initialize()
    print("✅ Tu Agent initialized")
    
    # Test different operation types
    test_operations = [
        {
            "type": OperationType.CODE_GENERATION,
            "desc": "Generate Python API endpoint",
            "priority": ApprovalPriority.NORMAL
        },
        {
            "type": OperationType.DEPLOYMENT_OPERATION,
            "desc": "Deploy to production",
            "priority": ApprovalPriority.CRITICAL
        },
        {
            "type": OperationType.SECURITY_OPERATION,
            "desc": "Update API keys",
            "priority": ApprovalPriority.CRITICAL
        },
        {
            "type": OperationType.USER_COMMUNICATION,
            "desc": "Send user email",
            "priority": ApprovalPriority.HIGH
        }
    ]
    
    results = []
    for op in test_operations:
        approval_id = await tu_agent.request_approval(
            operation_type=op["type"],
            description=op["desc"],
            details={"test": True},
            requesting_agent="test",
            priority=op["priority"]
        )
        
        await asyncio.sleep(0.5)
        response = await tu_agent.get_approval_status(approval_id)
        
        results.append({
            "operation": op["type"].name,
            "priority": op["priority"].value,
            "decision": response.decision.value if response else "pending",
            "reasoning": response.reasoning if response else "N/A"
        })
        
        status = "✅" if response and response.decision.value == "approved" else "❌"
        print(f"{status} {op['type'].name}: {response.decision.value if response else 'pending'}")
    
    # Test 2: Chain of Command
    print("\n🧪 Test 2: Chain of Command Verification")
    print("=" * 50)
    
    from tu_agent_workflow_integration import TuAgentWorkflowIntegration
    
    workflow = TuAgentWorkflowIntegration(tu_agent)
    
    # Test user communication (should escalate)
    user_comm = await workflow.request_user_communication_approval(
        communication={
            "type": "email",
            "recipient": "user@example.com",
            "personal": True
        },
        requesting_agent="test"
    )
    
    if user_comm.get('requires_user_approval'):
        print("✅ Personal communication correctly escalated to user")
    else:
        print("❌ Personal communication not escalated")
    
    # Test 3: Metrics
    print("\n🧪 Test 3: Tu Agent Metrics")
    print("=" * 50)
    
    metrics = tu_agent.get_approval_metrics()
    print(f"📊 Approval Metrics:")
    print(f"   Total Requests: {metrics['metrics']['total_requests']}")
    print(f"   Approved: {metrics['metrics']['approved_requests']}")
    print(f"   Rejected: {metrics['metrics']['rejected_requests']}")
    print(f"   Escalated: {metrics['metrics']['escalated_requests']}")
    print(f"   Avg Response Time: {metrics['metrics']['average_response_time']:.3f}s")
    
    # Save test results
    test_report = {
        "test_timestamp": datetime.utcnow().isoformat(),
        "chain_of_command": "Claude Code → Tu Agent → User",
        "test_results": results,
        "metrics": metrics['metrics'],
        "user_escalation_working": user_comm.get('requires_user_approval', False)
    }
    
    report_path = Path("reports/tu_test_simple.json")
    report_path.parent.mkdir(exist_ok=True)
    with open(report_path, 'w') as f:
        json.dump(test_report, f, indent=2)
    
    print(f"\n📄 Test report saved to: {report_path}")
    print("\n✅ Tu Agent Core Test Complete!")

if __name__ == "__main__":
    asyncio.run(main())