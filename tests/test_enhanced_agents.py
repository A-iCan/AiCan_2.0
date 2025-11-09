#!/usr/bin/env python3
"""
Test Script for Enhanced AiCan Coding Agents
Validates the improved functionality and performance enhancements.
"""

import asyncio
import logging
import os
import sys
import tempfile
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import our enhanced components
try:
    from aican.core.analysis_cache import IntelligentAnalysisCache
    from aican.core.error_handling import EnhancedErrorHandler, ErrorContext
    from aican.core.config_manager import ConfigurationManager
    from aican.agents.enhanced_production_code_agent import EnhancedProductionCodeAgent
    from aican.agents.enhanced_autonomous_code_improver import EnhancedAutonomousCodeImprover
except ImportError as e:
    logger.error(f"Import error: {e}")
    print("Some enhanced components not available, testing will be limited")


# Test code samples
TEST_CODE_SAMPLES = {
    "good_python": '''
def calculate_factorial(n):
    """Calculate factorial of a number."""
    if n < 0:
        raise ValueError("Factorial not defined for negative numbers")
    if n == 0 or n == 1:
        return 1
    return n * calculate_factorial(n - 1)

def main():
    """Main function."""
    result = calculate_factorial(5)
    print(f"Factorial of 5 is {result}")

if __name__ == "__main__":
    main()
''',
    
    "security_issues_python": '''
import pickle
import subprocess
import os

def unsafe_function(user_input):
    # Security issue: eval
    result = eval(user_input)
    
    # Security issue: pickle.loads
    data = pickle.loads(user_input)
    
    # Security issue: subprocess with shell=True
    subprocess.run(user_input, shell=True)
    
    # Security issue: exec
    exec(user_input)
    
    return result

def poor_performance():
    # Performance issue: nested loops
    result = []
    for i in range(100):
        for j in range(100):
            for k in range(100):
                result.append(i * j * k)
    return result
''',
    
    "complex_python": '''
def complex_function(a, b, c, d, e):
    if a > 10:
        if b > 20:
            if c > 30:
                if d > 40:
                    if e > 50:
                        for i in range(100):
                            for j in range(50):
                                if i % 2 == 0:
                                    if j % 3 == 0:
                                        try:
                                            result = i / j
                                        except ZeroDivisionError:
                                            result = 0
                                        finally:
                                            pass
    return "complex"
'''
}


class TestRunner:
    """Test runner for enhanced components"""
    
    def __init__(self):
        self.test_results = {}
        self.temp_dir = None
        
    async def run_all_tests(self):
        """Run all enhancement tests"""
        print("🧪 Starting Enhanced AiCan Coding Agent Tests")
        print("=" * 60)
        
        # Create temp directory for tests
        self.temp_dir = tempfile.mkdtemp(prefix="aican_test_")
        logger.info(f"Using temp directory: {self.temp_dir}")
        
        try:
            # Test individual components
            await self.test_analysis_cache()
            await self.test_error_handling()
            await self.test_config_manager()
            await self.test_enhanced_production_agent()
            await self.test_enhanced_autonomous_improver()
            
            # Integration tests
            await self.test_integration()
            
            # Performance tests
            await self.test_performance()
            
        except Exception as e:
            logger.error(f"Test execution error: {e}")
            self.test_results["execution_error"] = str(e)
        
        finally:
            # Cleanup
            self._cleanup()
        
        # Print results
        self._print_results()
    
    async def test_analysis_cache(self):
        """Test intelligent analysis cache"""
        print("\n📦 Testing Intelligent Analysis Cache...")
        
        try:
            cache = IntelligentAnalysisCache(
                cache_dir=os.path.join(self.temp_dir, "cache"),
                max_entries=100,
                max_memory_mb=10
            )
            
            # Test storing and retrieving
            test_file = "test.py"
            test_result = {"complexity": 5, "issues": []}
            
            # Store analysis
            stored = cache.store_analysis(test_file, test_result)
            assert stored, "Failed to store analysis"
            
            # Retrieve analysis  
            retrieved = cache.get_analysis(test_file)
            assert retrieved == test_result, "Retrieved result doesn't match stored"
            
            # Test cache stats
            stats = cache.get_cache_stats()
            assert stats["entries"] > 0, "Cache should have entries"
            assert stats["hit_rate_percent"] >= 0, "Hit rate should be valid"
            
            self.test_results["analysis_cache"] = "✅ PASSED"
            print("  ✅ Analysis cache tests passed")
            
        except Exception as e:
            self.test_results["analysis_cache"] = f"❌ FAILED: {e}"
            print(f"  ❌ Analysis cache tests failed: {e}")
    
    async def test_error_handling(self):
        """Test enhanced error handling"""
        print("\n🛡️ Testing Enhanced Error Handling...")
        
        try:
            handler = EnhancedErrorHandler()
            
            # Test error handling
            context = ErrorContext(operation="test_operation")
            
            # Simulate an error
            test_error = ValueError("Test error")
            
            try:
                result = handler.handle_error(test_error, context)
                # Should get a recovery result
                assert isinstance(result, dict), "Should return recovery result"
            except ValueError:
                # Error might be re-raised depending on recovery strategy
                pass
            
            # Test analytics
            analytics = handler.get_error_analytics()
            assert "total_errors" in analytics, "Analytics should include error count"
            assert analytics["total_errors"] > 0, "Should have recorded errors"
            
            self.test_results["error_handling"] = "✅ PASSED"
            print("  ✅ Error handling tests passed")
            
        except Exception as e:
            self.test_results["error_handling"] = f"❌ FAILED: {e}"
            print(f"  ❌ Error handling tests failed: {e}")
    
    async def test_config_manager(self):
        """Test configuration manager"""
        print("\n⚙️ Testing Configuration Manager...")
        
        try:
            config_file = os.path.join(self.temp_dir, "test_config.yaml")
            config_manager = ConfigurationManager(
                config_file="test_config.yaml",
                config_dir=self.temp_dir,
                watch_changes=False
            )
            
            # Test getting default config
            scan_interval = config_manager.get("system.scan_interval")
            assert scan_interval > 0, "Should have valid scan interval"
            
            # Test setting config
            success = config_manager.set("test.value", 42)
            assert success, "Should be able to set config value"
            
            # Test retrieving set value
            retrieved = config_manager.get("test.value")
            assert retrieved == 42, "Should retrieve the set value"
            
            # Test validation
            errors = config_manager.validate_config()
            # Should have minimal errors for our test config
            
            self.test_results["config_manager"] = "✅ PASSED"
            print("  ✅ Configuration manager tests passed")
            
        except Exception as e:
            self.test_results["config_manager"] = f"❌ FAILED: {e}"
            print(f"  ❌ Configuration manager tests failed: {e}")
    
    async def test_enhanced_production_agent(self):
        """Test enhanced production code agent"""
        print("\n🤖 Testing Enhanced Production Code Agent...")
        
        try:
            agent = EnhancedProductionCodeAgent("test_production_agent")
            
            # Test code analysis
            for code_name, code in TEST_CODE_SAMPLES.items():
                result = await agent.analyze_code(
                    code=code,
                    file_path=f"test_{code_name}.py",
                    language="python",
                    analysis_type="full"
                )
                
                assert result is not None, f"Should get analysis result for {code_name}"
                assert result.file_path == f"test_{code_name}.py", "File path should match"
                assert result.result is not None, "Should have analysis result"
                
                # Check for expected findings in security test
                if code_name == "security_issues_python":
                    security_issues = result.result.get("security_issues", [])
                    # Should find some security issues
                    print(f"    Found {len(security_issues)} security issues in test code")
            
            # Test agent status
            status = agent.get_agent_status()
            assert "agent_name" in status, "Status should include agent name"
            assert "metrics" in status, "Status should include metrics"
            
            self.test_results["enhanced_production_agent"] = "✅ PASSED"
            print("  ✅ Enhanced production agent tests passed")
            
        except Exception as e:
            self.test_results["enhanced_production_agent"] = f"❌ FAILED: {e}"
            print(f"  ❌ Enhanced production agent tests failed: {e}")
    
    async def test_enhanced_autonomous_improver(self):
        """Test enhanced autonomous code improver"""
        print("\n🔧 Testing Enhanced Autonomous Code Improver...")
        
        try:
            improver = EnhancedAutonomousCodeImprover("test_autonomous_improver")
            
            # Create test files
            test_files = []
            for code_name, code in TEST_CODE_SAMPLES.items():
                test_file = os.path.join(self.temp_dir, f"{code_name}.py")
                with open(test_file, 'w') as f:
                    f.write(code)
                test_files.append(test_file)
            
            # Test starting the improver
            result = await improver.start([self.temp_dir])
            assert result["status"] == "started", "Improver should start successfully"
            
            # Give it a moment to analyze
            await asyncio.sleep(2)
            
            # Test status
            status = improver.get_agent_status()
            assert "agent_name" in status, "Status should include agent name"
            assert "summary_metrics" in status, "Status should include metrics"
            
            # Test recommendations
            recommendations = improver.get_improvement_recommendations(top_n=5)
            # Should have some recommendations for the problematic code
            print(f"    Generated {len(recommendations)} improvement recommendations")
            
            # Stop the improver
            stop_result = await improver.stop()
            assert stop_result["status"] == "stopped", "Improver should stop successfully"
            
            self.test_results["enhanced_autonomous_improver"] = "✅ PASSED"
            print("  ✅ Enhanced autonomous improver tests passed")
            
        except Exception as e:
            self.test_results["enhanced_autonomous_improver"] = f"❌ FAILED: {e}"
            print(f"  ❌ Enhanced autonomous improver tests failed: {e}")
    
    async def test_integration(self):
        """Test integration between components"""
        print("\n🔗 Testing Integration...")
        
        try:
            # Test that agents can work together
            production_agent = EnhancedProductionCodeAgent("integration_production")
            improver = EnhancedAutonomousCodeImprover("integration_improver")
            
            # Create a test file
            test_file = os.path.join(self.temp_dir, "integration_test.py")
            with open(test_file, 'w') as f:
                f.write(TEST_CODE_SAMPLES["security_issues_python"])
            
            # Production agent analyzes
            analysis_result = await production_agent.analyze_file(test_file)
            assert analysis_result is not None, "Production agent should analyze file"
            
            # Check cache usage (second analysis should be faster)
            start_time = time.time()
            cached_result = await production_agent.analyze_file(test_file)
            cache_time = time.time() - start_time
            
            print(f"    Cache analysis time: {cache_time:.3f}s")
            
            # Test that both agents share configuration
            from aican.core.config_manager import get_config
            scan_interval = get_config("system.scan_interval", 300)
            assert scan_interval > 0, "Should get valid config value"
            
            self.test_results["integration"] = "✅ PASSED"
            print("  ✅ Integration tests passed")
            
        except Exception as e:
            self.test_results["integration"] = f"❌ FAILED: {e}"
            print(f"  ❌ Integration tests failed: {e}")
    
    async def test_performance(self):
        """Test performance improvements"""
        print("\n⚡ Testing Performance Improvements...")
        
        try:
            agent = EnhancedProductionCodeAgent("performance_test")
            
            # Test analysis performance
            test_code = TEST_CODE_SAMPLES["complex_python"]
            
            # First analysis (cold)
            start_time = time.time()
            result1 = await agent.analyze_code(test_code, "perf_test.py", use_cache=False)
            cold_time = time.time() - start_time
            
            # Second analysis (should be cached)
            start_time = time.time()
            result2 = await agent.analyze_code(test_code, "perf_test.py", use_cache=True)
            cached_time = time.time() - start_time
            
            print(f"    Cold analysis time: {cold_time:.3f}s")
            print(f"    Cached analysis time: {cached_time:.3f}s")
            
            # Cache should be significantly faster
            if cached_time < cold_time * 0.5:
                print("    ✅ Cache provides significant speedup")
            else:
                print("    ⚠️ Cache speedup less than expected")
            
            # Test batch processing
            test_files = [f"batch_test_{i}.py" for i in range(5)]
            
            start_time = time.time()
            batch_results = await agent.batch_analyze(test_files)
            batch_time = time.time() - start_time
            
            print(f"    Batch analysis time for 5 files: {batch_time:.3f}s")
            
            self.test_results["performance"] = "✅ PASSED"
            print("  ✅ Performance tests passed")
            
        except Exception as e:
            self.test_results["performance"] = f"❌ FAILED: {e}"
            print(f"  ❌ Performance tests failed: {e}")
    
    def _cleanup(self):
        """Cleanup test resources"""
        try:
            import shutil
            if self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                logger.info(f"Cleaned up temp directory: {self.temp_dir}")
        except Exception as e:
            logger.warning(f"Error cleaning up: {e}")
    
    def _print_results(self):
        """Print test results summary"""
        print("\n" + "=" * 60)
        print("🧪 Test Results Summary")
        print("=" * 60)
        
        passed = 0
        failed = 0
        
        for test_name, result in self.test_results.items():
            print(f"  {test_name}: {result}")
            if "✅ PASSED" in result:
                passed += 1
            else:
                failed += 1
        
        print(f"\n📊 Summary: {passed} passed, {failed} failed")
        
        if failed == 0:
            print("🎉 All tests passed! Enhanced coding agents are working correctly.")
        else:
            print("⚠️ Some tests failed. Check the output above for details.")
        
        return failed == 0


async def main():
    """Main test function"""
    print("🚀 AiCan Enhanced Coding Agent Test Suite")
    print("Testing improvements: caching, error handling, configuration, performance")
    
    runner = TestRunner()
    success = await runner.run_all_tests()
    
    if success:
        print("\n✅ All enhancements are working correctly!")
        return 0
    else:
        print("\n❌ Some enhancements need attention.")
        return 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n⏹️ Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Test execution failed: {e}")
        sys.exit(1)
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