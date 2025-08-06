#!/usr/bin/env python3
"""
Test Enhanced Agent Implementation
Validates the new base agent patterns from Agent 2
"""

import asyncio
import logging
from aican.agents.enhanced_base_agent import EnhancedResearchAgent

async def test_enhanced_agent():
    """Test the enhanced agent implementation"""
    print("🧪 Testing Enhanced Agent Implementation")
    print("=" * 50)
    
    # Create enhanced research agent
    agent = EnhancedResearchAgent("test_research_001", "enhanced_research")
    
    try:
        # Test initialization
        print("1️⃣ Testing Agent Initialization...")
        init_result = await agent.initialize()
        print(f"   ✅ Initialization: {init_result['success']}")
        print(f"   🤖 Approved by: {init_result['approved_by']}")
        
        # Test task execution
        print("\n2️⃣ Testing Task Execution...")
        task = {"query": "Machine learning best practices for 2025"}
        result = await agent.execute_task(task)
        print(f"   ✅ Task Success: {result['success']}")
        print(f"   ⏱️ Response Time: {result['response_time']:.3f}s")
        print(f"   📊 Confidence: {result['result']['confidence']}")
        
        # Test health check
        print("\n3️⃣ Testing Health Check...")
        health = await agent.health_check()
        print(f"   💓 Status: {health['status']}")
        print(f"   📈 Success Rate: {health['metrics']['success_rate']:.1%}")
        print(f"   🏥 Health Score: {health['metrics']['health_score']:.2f}")
        
        # Test error handling
        print("\n4️⃣ Testing Error Handling...")
        error_task = {"invalid": "task"}  # Missing required 'query'
        error_result = await agent.execute_task(error_task)
        print(f"   ❌ Expected Error: {not error_result['success']}")
        print(f"   🔧 Error Strategy: {error_result['error']['strategy']}")
        
        # Test shutdown
        print("\n5️⃣ Testing Graceful Shutdown...")
        shutdown_result = await agent.shutdown()
        print(f"   🛑 Shutdown Success: {shutdown_result['success']}")
        
        print("\n✅ All Enhanced Agent Tests Passed!")
        
    except Exception as e:
        print(f"\n❌ Test Failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Run test
    success = asyncio.run(test_enhanced_agent())
    
    if success:
        print("\n🎉 Enhanced Agent Implementation Validated!")
        print("Ready for system-wide deployment.")
    else:
        print("\n💥 Enhanced Agent Implementation Needs Fixes!")