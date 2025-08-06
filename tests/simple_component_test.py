#!/usr/bin/env python3
"""
Simple Component Test for AiCan 2.0 Advanced Features

Tests the core functionality of the advanced components with minimal dependencies.
"""

import asyncio
import json
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_protocol_communication():
    """Test protocol-based communication"""
    try:
        from aican.communication.protocol_layer import (
            ProtocolBasedCommunicationLayer, 
            ProtocolType, 
            MessageType, 
            MessagePriority
        )
        
        comm_layer = ProtocolBasedCommunicationLayer()
        
        # Test basic functionality
        message_id = await comm_layer.send_message(
            sender_id="test_sender",
            receiver_id="test_receiver",
            protocol=ProtocolType.MCP,
            message_type=MessageType.REQUEST,
            payload={"test": "message"},
            priority=MessagePriority.NORMAL
        )
        
        await comm_layer.shutdown()
        return message_id != ""
        
    except Exception as e:
        logger.error(f"Protocol communication test failed: {e}")
        return False

async def test_hybrid_memory():
    """Test hybrid memory system"""
    try:
        from aican.memory.hybrid_memory_system import (
            HybridMemorySystem,
            MemoryType,
            MemoryScope,
            MemoryPriority
        )
        
        memory_system = HybridMemorySystem()
        
        # Test memory operations
        memory_id = await memory_system.store_memory(
            agent_id="test_agent",
            content={"data": "test_content"},
            memory_type=MemoryType.WORKING,
            scope=MemoryScope.PRIVATE,
            priority=MemoryPriority.NORMAL
        )
        
        memories = await memory_system.retrieve_memory(
            agent_id="test_agent",
            query_text="test",
            max_results=5
        )
        
        await memory_system.shutdown()
        return memory_id != "" and len(memories) > 0
        
    except Exception as e:
        logger.error(f"Hybrid memory test failed: {e}")
        return False

async def test_event_orchestration():
    """Test event-driven orchestration"""
    try:
        from aican.orchestration.event_driven_engine import (
            EventDrivenOrchestrationEngine,
            EventType,
            EventPriority
        )
        
        engine = EventDrivenOrchestrationEngine()
        
        # Test event emission
        event_id = await engine.emit_event(
            event_type=EventType.WORKFLOW_STARTED,
            source="test_source",
            payload={"test": "data"},
            priority=EventPriority.NORMAL
        )
        
        # Test handler registration
        async def simple_handler(event):
            return True
        
        handler_id = await engine.register_handler(
            name="test_handler",
            event_types=[EventType.WORKFLOW_STARTED],
            handler_func=simple_handler
        )
        
        await asyncio.sleep(0.1)  # Allow processing
        await engine.shutdown()
        
        return event_id != "" and handler_id != ""
        
    except Exception as e:
        logger.error(f"Event orchestration test failed: {e}")
        return False

async def test_dynamic_agents():
    """Test dynamic agent system with simplified setup"""
    try:
        from aican.agents.dynamic_agent_system import (
            StandardAgentFactory,
            AgentType,
            ResourceType
        )
        
        factory = StandardAgentFactory()
        
        # Test agent creation with proper resource limits
        agent_profile = await factory.create_agent(
            agent_type=AgentType.WORKFLOW,
            capabilities=["test_capability"],
            resource_limits={
                ResourceType.CPU: 0.3,
                ResourceType.MEMORY: 0.4,
                ResourceType.NETWORK: 0.2,
                ResourceType.STORAGE: 0.1,
                ResourceType.GPU: 0.1
            }
        )
        
        success = agent_profile is not None
        
        if success:
            await factory.destroy_agent(agent_profile.agent_id)
        
        return success
        
    except Exception as e:
        logger.error(f"Dynamic agents test failed: {e}")
        return False

async def test_eight_phase_pipeline():
    """Test eight-phase pipeline with minimal setup"""
    try:
        from aican.workflows.eight_phase_pipeline import EightPhaseWorkflowPipeline
        
        pipeline = EightPhaseWorkflowPipeline()
        
        # Test pipeline initialization
        await pipeline.initialize()
        
        # Test basic configuration
        workflow_config = {
            "workflow_id": "test_workflow",
            "goals": ["test_goal"],
            "constraints": {"time_limit": 60}
        }
        
        # Test a single phase
        ideation_result = await pipeline.ideation_phase(workflow_config)
        
        return ideation_result["status"] == "completed"
        
    except Exception as e:
        logger.error(f"Eight-phase pipeline test failed: {e}")
        return False

async def main():
    """Run all simple tests"""
    print("🚀 AiCan 2.0 Simple Component Tests")
    print("=" * 50)
    
    tests = [
        ("Protocol Communication", test_protocol_communication),
        ("Hybrid Memory System", test_hybrid_memory),
        ("Event Orchestration", test_event_orchestration),
        ("Dynamic Agent System", test_dynamic_agents),
        ("Eight-Phase Pipeline", test_eight_phase_pipeline)
    ]
    
    results = {}
    passed = 0
    
    for test_name, test_func in tests:
        logger.info(f"Testing {test_name}...")
        try:
            result = await test_func()
            results[test_name] = result
            if result:
                passed += 1
                logger.info(f"✅ {test_name}: PASSED")
            else:
                logger.error(f"❌ {test_name}: FAILED")
        except Exception as e:
            logger.error(f"❌ {test_name}: ERROR - {e}")
            results[test_name] = False
    
    print("\n" + "=" * 50)
    print("📊 SIMPLE TEST RESULTS")
    print("=" * 50)
    print(f"Total Tests: {len(tests)}")
    print(f"Passed: {passed}")
    print(f"Failed: {len(tests) - passed}")
    print(f"Success Rate: {passed/len(tests):.1%}")
    
    if passed == len(tests):
        print("\n🎉 All components working correctly!")
    else:
        print(f"\n⚠️  {len(tests) - passed} components need attention")
    
    return results

if __name__ == "__main__":
    asyncio.run(main())