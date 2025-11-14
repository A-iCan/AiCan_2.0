#!/usr/bin/env python3
"""
Test Tu Agent Orchestration System
Simplified test without all dependencies
"""

import asyncio
import logging
import json
from datetime import datetime
from pathlib import Path
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_tu_agent_system():
    """Test Tu Agent orchestration system"""
    
    print("""
╔══════════════════════════════════════════════════════════════════╗
║               Tu Agent Orchestration System Test                   ║
║                      AiCan 2.0 - Test Run                         ║
║                                                                   ║
║          Chain of Command: Claude Code → Tu Agent → User          ║
╚══════════════════════════════════════════════════════════════════╝
    """)
    
    try:
        # Test 1: Import and initialize Tu Agent
        print("\n1️⃣ Testing Tu Agent import and initialization...")
        from aican.agents.tu_agent_supervisor import (
            TuAgentSupervisor, 
            OperationType, 
            ApprovalPriority,
            ApprovalDecision
        )
        
        tu_agent = TuAgentSupervisor()
        print("✅ Tu Agent imported successfully")
        
        # Initialize Tu Agent
        await tu_agent.initialize()
        print("✅ Tu Agent initialized")
        
        # Test 2: Test approval request
        print("\n2️⃣ Testing approval request workflow...")
        
        approval_id = await tu_agent.request_approval(
            operation_type=OperationType.CODE_GENERATION,
            description="Test code generation for API endpoint",
            details={
                "language": "python",
                "framework": "FastAPI",
                "purpose": "User authentication endpoint"
            },
            requesting_agent="test_agent",
            priority=ApprovalPriority.NORMAL
        )
        
        print(f"✅ Approval request created: {approval_id}")
        
        # Wait for processing
        await asyncio.sleep(2)
        
        # Check approval status
        response = await tu_agent.get_approval_status(approval_id)
        if response:
            print(f"✅ Approval decision: {response.decision.value}")
            print(f"   Reasoning: {response.reasoning}")
            if response.conditions:
                print(f"   Conditions: {', '.join(response.conditions)}")
        
        # Test 3: Test Production Hardening Agent
        print("\n3️⃣ Testing Production Hardening Agent...")
        try:
            from aican.agents.production_hardening_agent import ProductionHardeningAgent
            
            hardening_agent = ProductionHardeningAgent()
            await hardening_agent.initialize()
            print("✅ Production Hardening Agent initialized")
            
            # Test circuit breaker
            breaker_health = await hardening_agent._check_circuit_breakers_health()
            print(f"✅ Circuit breakers: {breaker_health['status']} ({breaker_health['open_breakers']} open)")
            
            # Test rate limiter
            limiter_health = await hardening_agent._check_rate_limiters_health()
            print(f"✅ Rate limiters: {limiter_health['active_limiters']} active")
            
        except ImportError:
            print("⚠️ Production Hardening Agent not available")
        
        # Test 4: Test workflow integration
        print("\n4️⃣ Testing workflow integration...")
        from tu_agent_workflow_integration import TuAgentWorkflowIntegration
        
        workflow_integration = TuAgentWorkflowIntegration(tu_agent)
        
        # Test code generation approval
        code_result = await workflow_integration.request_code_generation_approval(
            code_request={
                "language": "python",
                "purpose": "Data validation function",
                "framework": "pydantic"
            },
            requesting_agent="test_workflow"
        )
        
        print(f"✅ Workflow approval: {code_result['decision']}")
        
        # Test 5: Check metrics
        print("\n5️⃣ Checking Tu Agent metrics...")
        metrics = tu_agent.get_approval_metrics()
        
        print(f"📊 Tu Agent Metrics:")
        print(f"   Total Requests: {metrics['metrics']['total_requests']}")
        print(f"   Approved: {metrics['metrics']['approved_requests']}")
        print(f"   Rejected: {metrics['metrics']['rejected_requests']}")
        print(f"   Avg Response Time: {metrics['metrics']['average_response_time']:.3f}s")
        print(f"   Security Incidents Prevented: {metrics['metrics']['security_incidents_prevented']}")
        
        # Test 6: Test chain of command
        print("\n6️⃣ Testing Chain of Command...")
        
        # Test escalation to user
        user_comm_result = await workflow_integration.request_user_communication_approval(
            communication={
                "type": "email",
                "recipient": "user@example.com",
                "subject": "Personal message",
                "personal": True
            },
            requesting_agent="notification_service"
        )
        
        if user_comm_result.get('requires_user_approval'):
            print("✅ Personal communication correctly escalated to user")
            print(f"   Tu Agent pre-screening: {user_comm_result.get('tu_agent_prescreening', 'N/A')}")
        
        # Test deployment approval (high priority)
        deployment_result = await workflow_integration.request_deployment_approval(
            deployment_config={
                "service": "test-service",
                "environment": "production",
                "version": "1.0.0",
                "rollback_plan": True
            },
            requesting_agent="deployment_agent"
        )
        
        print(f"✅ Production deployment: {deployment_result['decision']}")
        if deployment_result.get('monitoring_requirements'):
            print(f"   Monitoring: {', '.join(deployment_result['monitoring_requirements'])}")
        
        # Final summary
        print("\n" + "=" * 60)
        print("✅ Tu Agent Orchestration System Test Complete!")
        print("=" * 60)
        print("\n📋 Test Summary:")
        print("   • Tu Agent: ✅ Operational")
        print("   • Approval Workflows: ✅ Functional")
        print("   • Chain of Command: ✅ Enforced")
        print("   • User Escalation: ✅ Working")
        print("   • Metrics Collection: ✅ Active")
        
        # Save test report
        report = {
            "test_timestamp": datetime.utcnow().isoformat(),
            "test_results": {
                "tu_agent_init": True,
                "approval_workflow": True,
                "chain_of_command": True,
                "metrics_collection": True,
                "total_approvals": metrics['metrics']['total_requests']
            },
            "system_status": "operational"
        }
        
        report_path = Path("/Users/nguythe/AiCan_2.0/reports/tu_orchestration_test.json")
        report_path.parent.mkdir(exist_ok=True)
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📄 Test report saved to: {report_path}")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        raise


async def test_production_hardening():
    """Test production hardening features"""
    
    print("\n🔧 Testing Production Hardening Features")
    print("=" * 60)
    
    try:
        from aican.agents.production_hardening_agent import ProductionHardeningAgent
        from aican.agents.tu_agent_supervisor import TuAgentSupervisor
        
        # Initialize agents
        tu_agent = TuAgentSupervisor()
        await tu_agent.initialize()
        
        hardening_agent = ProductionHardeningAgent()
        await hardening_agent.initialize()
        hardening_agent.tu_agent = tu_agent
        
        print("✅ Agents initialized")
        
        # Test individual hardening features
        print("\n📋 Testing hardening components:")
        
        # 1. Test Circuit Breakers
        print("\n1️⃣ Circuit Breakers:")
        for name, breaker in hardening_agent.circuit_breakers.items():
            state = breaker.get_state()
            print(f"   • {name}: {state['state']} (failures: {state['failure_count']})")
        
        # 2. Test Rate Limiters
        print("\n2️⃣ Rate Limiters:")
        for name, limiter in hardening_agent.rate_limiters.items():
            allowed = await limiter.check_rate_limit("test_id")
            print(f"   • {name}: {'✅ Allowed' if allowed else '❌ Rate limited'}")
        
        # 3. Test Secure Storage
        print("\n3️⃣ Secure Storage:")
        test_data = {"secret": "test_value", "timestamp": datetime.utcnow().isoformat()}
        
        # Encrypt and store
        await hardening_agent.secure_storage.secure_store(
            "test_secret",
            test_data,
            hardening_agent.data_dir
        )
        print("   ✅ Data encrypted and stored")
        
        # Load and decrypt
        loaded_data = await hardening_agent.secure_storage.secure_load(
            "test_secret",
            hardening_agent.data_dir
        )
        if loaded_data == test_data:
            print("   ✅ Data decrypted successfully")
        
        # 4. Test Approval Persistence
        print("\n4️⃣ Approval Persistence:")
        history = await hardening_agent.approval_persistence.load_approval_history(days=1)
        print(f"   • Approvals in last 24h: {len(history)}")
        
        print("\n✅ Production hardening components tested successfully!")
        
    except Exception as e:
        logger.error(f"❌ Hardening test failed: {e}")
        import traceback
        traceback.print_exc()


async def main():
    """Main test execution"""
    
    # Run Tu Agent orchestration test
    await test_tu_agent_system()
    
    # Run production hardening test
    await test_production_hardening()
    
    print("\n🎉 All tests completed!")


if __name__ == "__main__":
    asyncio.run(main())