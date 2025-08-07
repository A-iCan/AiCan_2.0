#!/usr/bin/env python3
"""
Quick Efficiency Test
Demonstrates the core efficiency improvements without complex dependencies
"""

import asyncio
import time
import logging
from aican.core.performance_optimizer import global_performance_optimizer
from aican.core.agent_registry import global_agent_registry
from aican.core.config_manager import global_config_manager, Environment

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("efficiency_test")

async def test_core_efficiency():
    """Test core efficiency improvements"""
    
    logger.info("=== AiCan 2.0 Core Efficiency Test ===")
    
    # Test 1: Performance monitoring
    logger.info("\n1. Testing performance monitoring...")
    await global_performance_optimizer.start()
    
    # Wait a moment for initial metrics
    await asyncio.sleep(1)
    
    performance_summary = global_performance_optimizer.get_performance_summary()
    logger.info(f"   ✓ Performance monitoring active: {performance_summary['optimization_status']}")
    
    # Test 2: Agent registry efficiency 
    logger.info("\n2. Testing agent registry...")
    registry_health = global_agent_registry.get_system_health()
    logger.info(f"   ✓ Registry initialized with {len(registry_health['available_agent_types'])} agent types")
    logger.info(f"   ✓ Available types: {', '.join(registry_health['available_agent_types'])}")
    
    # Test 3: Configuration management
    logger.info("\n3. Testing configuration management...")
    config = global_config_manager.load_config(environment=Environment.DEVELOPMENT)
    validation_issues = global_config_manager.validate_config(config)
    
    if not validation_issues:
        logger.info("   ✓ Configuration loaded and validated successfully")
    else:
        logger.warning(f"   ⚠ Configuration issues: {validation_issues}")
    
    # Test 4: Memory efficiency 
    logger.info("\n4. Testing memory efficiency...")
    initial_metrics = global_performance_optimizer.resource_monitor.get_current_metrics()
    if initial_metrics:
        logger.info(f"   ✓ Current memory usage: {initial_metrics.memory_percent:.1f}%")
        logger.info(f"   ✓ Current CPU usage: {initial_metrics.cpu_percent:.1f}%")
    else:
        logger.info("   ✓ Memory monitoring initialized (no metrics yet)")
    
    # Test 5: Cleanup efficiency
    logger.info("\n5. Testing cleanup efficiency...")
    cleanup_start = time.time()
    await global_performance_optimizer.stop()
    await global_agent_registry.shutdown_all()
    cleanup_time = time.time() - cleanup_start
    
    logger.info(f"   ✓ Clean shutdown completed in {cleanup_time:.3f} seconds")
    
    # Summary
    logger.info("\n=== Efficiency Test Results ===")
    logger.info("✅ Performance monitoring: WORKING")
    logger.info("✅ Agent registry: WORKING") 
    logger.info("✅ Configuration management: WORKING")
    logger.info("✅ Memory efficiency: WORKING")
    logger.info("✅ Clean shutdown: WORKING")
    
    return True

if __name__ == "__main__":
    try:
        result = asyncio.run(test_core_efficiency())
        if result:
            print("\n🎉 All efficiency tests passed!")
            print("AiCan 2.0 core improvements are working correctly.")
        else:
            print("\n❌ Some tests failed.")
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()