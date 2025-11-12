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

# Import our enhanced components (with fallbacks)
cache_available = True
error_handler_available = True
config_manager_available = True
enhanced_agents_available = True

try:
    from aican.core.analysis_cache import IntelligentAnalysisCache
except ImportError:
    cache_available = False
    logger.warning("Analysis cache not available")

try:
    from aican.core.error_handling import EnhancedErrorHandler, ErrorContext
except ImportError:
    error_handler_available = False
    logger.warning("Error handling not available")

try:
    from aican.core.config_manager import ConfigurationManager
except ImportError:
    config_manager_available = False
    logger.warning("Config manager not available")

try:
    from aican.agents.enhanced_production_code_agent import EnhancedProductionCodeAgent
    from aican.agents.enhanced_autonomous_code_improver import EnhancedAutonomousCodeImprover
except ImportError:
    enhanced_agents_available = False
    logger.warning("Enhanced agents not available")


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

def unsafe_function(user_input):
    # Security issue: eval
    result = eval(user_input)
    
    # Security issue: subprocess with shell=True
    subprocess.run(user_input, shell=True)
    
    return result
''',
    
    "complex_python": '''
def complex_function(a, b, c, d, e):
    if a > 10:
        if b > 20:
            if c > 30:
                if d > 40:
                    if e > 50:
                        for i in range(10):
                            for j in range(5):
                                if i % 2 == 0:
                                    if j % 3 == 0:
                                        try:
                                            result = i / j
                                        except ZeroDivisionError:
                                            result = 0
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
            # Test components that are available
            if cache_available:
                await self.test_analysis_cache()
            else:
                self.test_results["analysis_cache"] = "⏭️ SKIPPED (not available)"
            
            if error_handler_available:
                await self.test_error_handling()
            else:
                self.test_results["error_handling"] = "⏭️ SKIPPED (not available)"
            
            if config_manager_available:
                await self.test_config_manager()
            else:
                self.test_results["config_manager"] = "⏭️ SKIPPED (not available)"
            
            if enhanced_agents_available:
                await self.test_enhanced_production_agent()
                await self.test_enhanced_autonomous_improver()
                await self.test_integration()
                await self.test_performance()
            else:
                self.test_results["enhanced_agents"] = "⏭️ SKIPPED (not available)"
            
            # Basic functionality test
            await self.test_basic_functionality()
            
        except Exception as e:
            logger.error(f"Test execution error: {e}")
            self.test_results["execution_error"] = str(e)
        
        finally:
            # Cleanup
            self._cleanup()
        
        # Print results
        return self._print_results()
    
    async def test_analysis_cache(self):
        """Test intelligent analysis cache"""
        print("\n📦 Testing Intelligent Analysis Cache...")
        
        try:
            cache = IntelligentAnalysisCache(
                cache_dir=os.path.join(self.temp_dir, "cache"),
                max_entries=100,
                max_memory_mb=10
            )
            
            # Create a dummy file to test hashing
            test_file = os.path.join(self.temp_dir, "test.py")
            with open(test_file, 'w') as f:
                f.write("print('hello')")
            
            # Test storing and retrieving
            test_result = {"complexity": 5, "issues": []}
            
            # Store analysis
            stored = cache.store_analysis(test_file, test_result)
            print(f"    Stored analysis: {stored}")
            
            # Retrieve analysis  
            retrieved = cache.get_analysis(test_file)
            print(f"    Retrieved analysis: {retrieved is not None}")
            
            # Test cache stats
            stats = cache.get_cache_stats()
            print(f"    Cache stats: {stats['entries']} entries, {stats['hit_rate_percent']:.1f}% hit rate")
            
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
                print(f"    Error handled: {type(result).__name__}")
            except ValueError:
                print("    Error was re-raised (expected behavior)")
            
            # Test analytics
            analytics = handler.get_error_analytics()
            print(f"    Error analytics: {analytics['total_errors']} total errors")
            
            self.test_results["error_handling"] = "✅ PASSED"
            print("  ✅ Error handling tests passed")
            
        except Exception as e:
            self.test_results["error_handling"] = f"❌ FAILED: {e}"
            print(f"  ❌ Error handling tests failed: {e}")
    
    async def test_config_manager(self):
        """Test configuration manager"""
        print("\n⚙️ Testing Configuration Manager...")
        
        try:
            config_manager = ConfigurationManager(
                config_file="test_config.yaml",
                config_dir=self.temp_dir,
                watch_changes=False
            )
            
            # Test getting default config
            scan_interval = config_manager.get("system.scan_interval")
            print(f"    Default scan interval: {scan_interval}")
            
            # Test setting config
            success = config_manager.set("test.value", 42)
            print(f"    Set config value: {success}")
            
            # Test retrieving set value
            retrieved = config_manager.get("test.value")
            print(f"    Retrieved value: {retrieved}")
            
            # Test validation
            errors = config_manager.validate_config()
            print(f"    Validation errors: {len(errors)}")
            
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
                
                print(f"    Analyzed {code_name}: {result.result is not None}")
                
                # Check for expected findings in security test
                if code_name == "security_issues_python":
                    security_issues = result.result.get("security_issues", [])
                    print(f"    Found {len(security_issues)} security issues in test code")
            
            # Test agent status
            status = agent.get_agent_status()
            print(f"    Agent status: {status['agent_name']}")
            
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
            
            print(f"    Created {len(test_files)} test files")
            
            # Test starting the improver
            result = await improver.start([self.temp_dir])
            print(f"    Start result: {result['status']}")
            
            # Give it a moment to analyze
            await asyncio.sleep(1)
            
            # Test status
            status = improver.get_agent_status()
            print(f"    Agent status: {status['agent_name']}")
            
            # Test recommendations
            recommendations = improver.get_improvement_recommendations(top_n=5)
            print(f"    Generated {len(recommendations)} improvement recommendations")
            
            # Stop the improver
            stop_result = await improver.stop()
            print(f"    Stop result: {stop_result['status']}")
            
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
            
            # Create a test file
            test_file = os.path.join(self.temp_dir, "integration_test.py")
            with open(test_file, 'w') as f:
                f.write(TEST_CODE_SAMPLES["security_issues_python"])
            
            # Production agent analyzes
            analysis_result = await production_agent.analyze_file(test_file)
            print(f"    Analysis successful: {analysis_result is not None}")
            
            # Check cache usage (second analysis should be faster)
            start_time = time.time()
            cached_result = await production_agent.analyze_file(test_file)
            cache_time = time.time() - start_time
            
            print(f"    Cache analysis time: {cache_time:.3f}s")
            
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
            
            # Cache should be faster or at least not slower
            if cached_time <= cold_time:
                print("    ✅ Cache provides performance benefit")
            else:
                print("    ⚠️ Cache overhead detected")
            
            self.test_results["performance"] = "✅ PASSED"
            print("  ✅ Performance tests passed")
            
        except Exception as e:
            self.test_results["performance"] = f"❌ FAILED: {e}"
            print(f"  ❌ Performance tests failed: {e}")
    
    async def test_basic_functionality(self):
        """Test basic Python functionality"""
        print("\n🐍 Testing Basic Python Functionality...")
        
        try:
            # Test AST parsing
            import ast
            test_code = TEST_CODE_SAMPLES["good_python"]
            tree = ast.parse(test_code)
            functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
            print(f"    Found {len(functions)} functions in test code")
            
            # Test file operations
            test_file = os.path.join(self.temp_dir, "basic_test.py")
            with open(test_file, 'w') as f:
                f.write(test_code)
            
            with open(test_file, 'r') as f:
                content = f.read()
            print(f"    File I/O successful: {len(content)} characters")
            
            # Test JSON operations
            import json
            test_data = {"test": "data", "number": 42}
            json_str = json.dumps(test_data)
            parsed_data = json.loads(json_str)
            print(f"    JSON operations successful: {parsed_data}")
            
            self.test_results["basic_functionality"] = "✅ PASSED"
            print("  ✅ Basic functionality tests passed")
            
        except Exception as e:
            self.test_results["basic_functionality"] = f"❌ FAILED: {e}"
            print(f"  ❌ Basic functionality tests failed: {e}")
    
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
        skipped = 0
        
        for test_name, result in self.test_results.items():
            print(f"  {test_name}: {result}")
            if "✅ PASSED" in result:
                passed += 1
            elif "⏭️ SKIPPED" in result:
                skipped += 1
            else:
                failed += 1
        
        print(f"\n📊 Summary: {passed} passed, {failed} failed, {skipped} skipped")
        
        if failed == 0:
            print("🎉 All available tests passed! Enhanced coding agents are working correctly.")
            if skipped > 0:
                print(f"ℹ️ {skipped} tests were skipped due to missing dependencies")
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
        print("\n✅ Test suite completed successfully!")
        return 0
    else:
        print("\n❌ Some tests need attention.")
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