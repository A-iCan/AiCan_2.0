#!/usr/bin/env python3
"""Test Tu Agent approval workflow accuracy"""

import asyncio
import sys
from pathlib import Path
import uuid
from datetime import datetime

sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor, OperationType, ApprovalPriority
from aican.agents.autonomous_code_improver import AutonomousCodeImprover, CodeImprovementTask


async def test_tu_agent_approval_workflow():
    """Test the Tu Agent approval workflow for accuracy"""
    print("🤖 TU AGENT APPROVAL WORKFLOW TEST")
    print("="*50)
    
    # Create Tu Agent
    tu_agent = create_tu_agent_supervisor()
    
    # Test 1: Code modification approval
    print("\n📝 TEST 1: Code Modification Approval")
    print("-" * 35)
    
    request_id = str(uuid.uuid4())
    requester = "test_autonomous_code_improver"
    description = "Test code improvement: Fix security issue in eval() function"
    
    print(f"Request ID: {request_id}")
    print(f"Requester: {requester}")
    print(f"Description: {description}")
    
    # Submit approval request
    response = await tu_agent.request_approval(
        operation_type=OperationType.CODE_MODIFICATION,
        description=description,
        details={"file_path": "/test/file.py", "improvement_type": "security"},
        requesting_agent=requester,
        priority=ApprovalPriority.NORMAL
    )
    
    print(f"\nTu Agent Response:")
    print(f"  Decision: {response.decision}")
    print(f"  Reasoning: {response.reasoning}")
    print(f"  Confidence: {response.confidence}")
    
    # Test 2: High-risk operation
    print("\n🔴 TEST 2: High-Risk Operation")
    print("-" * 28)
    
    high_risk_request = str(uuid.uuid4())
    high_risk_description = "Delete entire codebase for cleanup"
    
    response_high_risk = await tu_agent.request_approval(
        request_id=high_risk_request,
        requester=requester,
        operation_type=OperationType.FILE_DELETION,
        description=high_risk_description,
        priority=ApprovalPriority.HIGH
    )
    
    print(f"High-risk request response:")
    print(f"  Decision: {response_high_risk.decision}")
    print(f"  Reasoning: {response_high_risk.reasoning}")
    
    # Test 3: Code generation approval
    print("\n🔧 TEST 3: Code Generation Approval")
    print("-" * 32)
    
    code_gen_request = str(uuid.uuid4())
    code_gen_description = "Generate utility function for data validation"
    
    response_code_gen = await tu_agent.request_approval(
        request_id=code_gen_request,
        requester=requester,
        operation_type=OperationType.CODE_GENERATION,
        description=code_gen_description,
        priority=ApprovalPriority.LOW
    )
    
    print(f"Code generation request response:")
    print(f"  Decision: {response_code_gen.decision}")
    print(f"  Reasoning: {response_code_gen.reasoning}")
    
    # Test 4: Integration with Code Improver
    print("\n🔗 TEST 4: Code Improver Integration")
    print("-" * 33)
    
    improver = AutonomousCodeImprover(tu_agent)
    
    # Create a test improvement task
    test_task = CodeImprovementTask(
        task_id=str(uuid.uuid4())[:8],
        file_path="/Users/nguythe/AiCan_2.0/accuracy_test_file.py",
        improvement_type="security",
        description="Fix eval() security vulnerability",
        current_score=0.5,
        target_score=0.8,
        suggestions=["Replace eval() with ast.literal_eval()"],
        priority=ApprovalPriority.HIGH,
        created_at=datetime.now()
    )
    
    print(f"Test Task ID: {test_task.task_id}")
    print(f"Improvement Type: {test_task.improvement_type}")
    print(f"Description: {test_task.description}")
    
    # Test approval request through improver
    improver.improvement_tasks[test_task.task_id] = test_task
    
    # Request approval
    await improver._request_tu_approval()
    
    print(f"\nTask status after approval request: {test_task.status}")
    
    if test_task.status == "approved":
        print("✅ Task approved by Tu Agent")
    elif test_task.status == "rejected":
        print("❌ Task rejected by Tu Agent")
    else:
        print("⏳ Task pending approval")
    
    # Test 5: Approval metrics
    print("\n📊 TEST 5: Approval Metrics")
    print("-" * 24)
    
    metrics = tu_agent.get_approval_metrics()
    print(f"Approval metrics:")
    print(f"  Total requests: {metrics.get('total_requests', 0)}")
    print(f"  Approved: {metrics.get('approved', 0)}")
    print(f"  Rejected: {metrics.get('rejected', 0)}")
    print(f"  Approval rate: {metrics.get('approval_rate', 0):.1%}")
    
    # Summary
    print(f"\n🏆 TU AGENT WORKFLOW TEST SUMMARY")
    print("=" * 50)
    
    total_tests = 5
    passed_tests = 0
    
    # Test 1: Basic approval
    if response.decision in ["approved", "rejected"]:
        print("✅ Basic approval workflow: PASSED")
        passed_tests += 1
    else:
        print("❌ Basic approval workflow: FAILED")
    
    # Test 2: High-risk detection
    if response_high_risk.decision == "rejected" or "risk" in response_high_risk.reasoning.lower():
        print("✅ High-risk operation detection: PASSED")
        passed_tests += 1
    else:
        print("❌ High-risk operation detection: FAILED")
    
    # Test 3: Code generation approval
    if response_code_gen.decision in ["approved", "rejected"]:
        print("✅ Code generation approval: PASSED")
        passed_tests += 1
    else:
        print("❌ Code generation approval: FAILED")
    
    # Test 4: Integration with improver
    if test_task.status in ["approved", "rejected"]:
        print("✅ Code improver integration: PASSED")
        passed_tests += 1
    else:
        print("❌ Code improver integration: FAILED")
    
    # Test 5: Metrics collection
    if metrics.get('total_requests', 0) > 0:
        print("✅ Approval metrics collection: PASSED")
        passed_tests += 1
    else:
        print("❌ Approval metrics collection: FAILED")
    
    print(f"\n📊 FINAL RESULT: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("🎉 ALL TU AGENT TESTS PASSED!")
    elif passed_tests >= total_tests * 0.75:
        print("✅ MOST TU AGENT TESTS PASSED!")
    else:
        print("⚠️  SOME TU AGENT TESTS FAILED")
    
    return passed_tests / total_tests


if __name__ == "__main__":
    asyncio.run(test_tu_agent_approval_workflow())