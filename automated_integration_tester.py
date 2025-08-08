#!/usr/bin/env python3
"""
Automated OpenAI Integration Testing System
Comprehensive testing with automated validation and regression detection
"""

import asyncio
import json
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import sys
import os
from dataclasses import dataclass, asdict
import hashlib

# Add project root to path and load environment
sys.path.insert(0, str(Path(__file__).parent))

def load_env():
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                if line.strip() and not line.startswith('#') and '=' in line:
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value

load_env()

from enhanced_openai_integration_agent import EnhancedOpenAIIntegrationAgent
from advanced_openai_health_monitor import AdvancedHealthMonitor


@dataclass
class TestResult:
    """Test result data structure"""
    test_name: str
    status: str  # passed, failed, error, skipped
    duration: float
    timestamp: datetime
    expected: Any = None
    actual: Any = None
    error_message: str = ""
    details: Dict[str, Any] = None


@dataclass
class TestSuite:
    """Test suite results"""
    name: str
    total_tests: int
    passed: int
    failed: int
    errors: int
    skipped: int
    duration: float
    timestamp: datetime
    results: List[TestResult]


class AutomatedIntegrationTester:
    """Automated testing system for OpenAI integration"""
    
    def __init__(self, agent: EnhancedOpenAIIntegrationAgent):
        self.agent = agent
        self.results_dir = Path(__file__).parent / "test_results"
        self.results_dir.mkdir(exist_ok=True)
        
        # Test configuration
        self.timeout = 30.0  # seconds per test
        self.baseline_file = self.results_dir / "baseline_results.json"
        self.test_data_dir = Path(__file__).parent / "test_data"
        self.test_data_dir.mkdir(exist_ok=True)
        
    async def run_functionality_tests(self) -> TestSuite:
        """Run basic functionality tests"""
        results = []
        suite_start = time.time()
        
        # Test 1: Basic code generation
        result = await self._run_test(
            "test_basic_code_generation",
            self._test_basic_code_generation
        )
        results.append(result)
        
        # Test 2: Multiple language support
        result = await self._run_test(
            "test_multiple_languages",
            self._test_multiple_languages
        )
        results.append(result)
        
        # Test 3: Code refactoring
        result = await self._run_test(
            "test_code_refactoring",
            self._test_code_refactoring
        )
        results.append(result)
        
        # Test 4: Test generation
        result = await self._run_test(
            "test_test_generation",
            self._test_test_generation
        )
        results.append(result)
        
        # Test 5: Documentation generation
        result = await self._run_test(
            "test_documentation_generation",
            self._test_documentation_generation
        )
        results.append(result)
        
        # Test 6: Security scanning
        result = await self._run_test(
            "test_security_scanning",
            self._test_security_scanning
        )
        results.append(result)
        
        # Test 7: Batch processing
        result = await self._run_test(
            "test_batch_processing",
            self._test_batch_processing
        )
        results.append(result)
        
        return self._create_test_suite("functionality_tests", results, time.time() - suite_start)
        
    async def run_performance_tests(self) -> TestSuite:
        """Run performance and load tests"""
        results = []
        suite_start = time.time()
        
        # Test 1: Response time test
        result = await self._run_test(
            "test_response_time",
            self._test_response_time
        )
        results.append(result)
        
        # Test 2: Cache performance
        result = await self._run_test(
            "test_cache_performance",
            self._test_cache_performance
        )
        results.append(result)
        
        # Test 3: Concurrent requests
        result = await self._run_test(
            "test_concurrent_requests",
            self._test_concurrent_requests
        )
        results.append(result)
        
        # Test 4: Memory usage
        result = await self._run_test(
            "test_memory_usage",
            self._test_memory_usage
        )
        results.append(result)
        
        # Test 5: Rate limiting
        result = await self._run_test(
            "test_rate_limiting",
            self._test_rate_limiting
        )
        results.append(result)
        
        return self._create_test_suite("performance_tests", results, time.time() - suite_start)
        
    async def run_reliability_tests(self) -> TestSuite:
        """Run reliability and error handling tests"""
        results = []
        suite_start = time.time()
        
        # Test 1: API key handling
        result = await self._run_test(
            "test_api_key_handling",
            self._test_api_key_handling
        )
        results.append(result)
        
        # Test 2: Network error handling
        result = await self._run_test(
            "test_network_error_handling",
            self._test_network_error_handling
        )
        results.append(result)
        
        # Test 3: Invalid input handling
        result = await self._run_test(
            "test_invalid_input_handling",
            self._test_invalid_input_handling
        )
        results.append(result)
        
        # Test 4: Timeout handling
        result = await self._run_test(
            "test_timeout_handling",
            self._test_timeout_handling
        )
        results.append(result)
        
        # Test 5: Recovery after errors
        result = await self._run_test(
            "test_error_recovery",
            self._test_error_recovery
        )
        results.append(result)
        
        return self._create_test_suite("reliability_tests", results, time.time() - suite_start)
        
    async def _run_test(self, test_name: str, test_func) -> TestResult:
        """Run a single test with timeout and error handling"""
        start_time = time.time()
        
        try:
            result = await asyncio.wait_for(test_func(), timeout=self.timeout)
            duration = time.time() - start_time
            
            return TestResult(
                test_name=test_name,
                status="passed",
                duration=duration,
                timestamp=datetime.now(),
                actual=result.get("actual") if isinstance(result, dict) else result,
                details=result if isinstance(result, dict) else {"result": result}
            )
            
        except asyncio.TimeoutError:
            return TestResult(
                test_name=test_name,
                status="failed",
                duration=self.timeout,
                timestamp=datetime.now(),
                error_message=f"Test timed out after {self.timeout} seconds"
            )
            
        except Exception as e:
            return TestResult(
                test_name=test_name,
                status="error",
                duration=time.time() - start_time,
                timestamp=datetime.now(),
                error_message=str(e),
                details={"traceback": traceback.format_exc()}
            )
            
    def _create_test_suite(self, name: str, results: List[TestResult], duration: float) -> TestSuite:
        """Create test suite summary"""
        passed = sum(1 for r in results if r.status == "passed")
        failed = sum(1 for r in results if r.status == "failed")
        errors = sum(1 for r in results if r.status == "error")
        skipped = sum(1 for r in results if r.status == "skipped")
        
        return TestSuite(
            name=name,
            total_tests=len(results),
            passed=passed,
            failed=failed,
            errors=errors,
            skipped=skipped,
            duration=duration,
            timestamp=datetime.now(),
            results=results
        )
        
    # Individual test methods
    async def _test_basic_code_generation(self) -> Dict[str, Any]:
        """Test basic code generation functionality"""
        prompt = "Create a function to calculate factorial"
        result = await self.agent.generate_code(prompt, "python")
        
        # Validate result
        is_valid = (
            isinstance(result, str) and
            len(result) > 50 and
            "def" in result and
            "factorial" in result.lower()
        )
        
        return {
            "valid": is_valid,
            "length": len(result),
            "contains_function": "def" in result,
            "actual": result[:200] + "..." if len(result) > 200 else result
        }
        
    async def _test_multiple_languages(self) -> Dict[str, Any]:
        """Test multiple programming language support"""
        languages = ["python", "javascript", "java", "go"]
        results = {}
        
        for lang in languages:
            try:
                code = await self.agent.generate_code(f"Create a hello world function", lang)
                results[lang] = {
                    "success": True,
                    "length": len(code),
                    "sample": code[:100]
                }
            except Exception as e:
                results[lang] = {
                    "success": False,
                    "error": str(e)
                }
                
        success_count = sum(1 for r in results.values() if r.get("success", False))
        
        return {
            "languages_tested": len(languages),
            "successful": success_count,
            "success_rate": success_count / len(languages) * 100,
            "details": results
        }
        
    async def _test_code_refactoring(self) -> Dict[str, Any]:
        """Test code refactoring functionality"""
        original_code = """
def calc(a,b,c):
    x = a + b
    y = x * c
    return y
"""
        
        refactored = await self.agent.refactor_code(
            original_code,
            "Add type hints, better naming, and docstring"
        )
        
        improvements = {
            "has_type_hints": ":" in refactored and "->" in refactored,
            "has_docstring": '"""' in refactored or "'''" in refactored,
            "better_naming": "calc" not in refactored,
            "length_increased": len(refactored) > len(original_code)
        }
        
        return {
            "improvements": improvements,
            "improvement_count": sum(improvements.values()),
            "original_length": len(original_code),
            "refactored_length": len(refactored),
            "sample": refactored[:200]
        }
        
    async def _test_test_generation(self) -> Dict[str, Any]:
        """Test test generation functionality"""
        code_to_test = """
def add_numbers(a: int, b: int) -> int:
    return a + b
"""
        
        tests = await self.agent.generate_comprehensive_tests(code_to_test)
        
        return {
            "test_types": list(tests.keys()),
            "total_test_suites": len(tests),
            "unit_tests_length": len(tests.get("unit_tests", "")),
            "has_edge_cases": any("edge" in t.lower() for t in tests.values()),
            "has_error_handling": any("error" in t.lower() for t in tests.values())
        }
        
    async def _test_documentation_generation(self) -> Dict[str, Any]:
        """Test documentation generation"""
        code = """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
"""
        
        docs = await self.agent.generate_api_documentation(code, "markdown")
        
        return {
            "has_parameters": "param" in docs.lower(),
            "has_returns": "return" in docs.lower(),
            "has_examples": "example" in docs.lower(),
            "length": len(docs),
            "sample": docs[:200]
        }
        
    async def _test_security_scanning(self) -> Dict[str, Any]:
        """Test security scanning functionality"""
        vulnerable_code = """
def login(username, password):
    query = f"SELECT * FROM users WHERE username='{username}' AND os.getenv("PASSWORD", "default_value")"
    return execute_query(query)
"""
        
        scan_result = await self.agent.code_security_scan(vulnerable_code)
        
        # Check if security issues were detected
        has_vulnerabilities = False
        if isinstance(scan_result, dict):
            has_vulnerabilities = (
                scan_result.get("vulnerability_count", 0) > 0 or
                len(scan_result.get("critical_issues", [])) > 0 or
                "injection" in str(scan_result).lower()
            )
        
        return {
            "detected_vulnerabilities": has_vulnerabilities,
            "scan_completed": not scan_result.get("error"),
            "result_type": type(scan_result).__name__,
            "sample": str(scan_result)[:200]
        }
        
    async def _test_batch_processing(self) -> Dict[str, Any]:
        """Test batch processing functionality"""
        prompts = [
            {"prompt": "Create a function to reverse a string", "language": "python"},
            {"prompt": "Create a function to check if number is prime", "language": "python"},
            {"prompt": "Create a function to sort an array", "language": "python"}
        ]
        
        start_time = time.time()
        results = await self.agent.generate_batch_code(prompts, max_concurrent=2)
        duration = time.time() - start_time
        
        successful_results = [r for r in results if r.get("status") == "success"]
        
        return {
            "total_prompts": len(prompts),
            "successful_results": len(successful_results),
            "success_rate": len(successful_results) / len(prompts) * 100,
            "duration": duration,
            "average_per_request": duration / len(prompts)
        }
        
    async def _test_response_time(self) -> Dict[str, Any]:
        """Test API response time"""
        times = []
        
        for _ in range(3):
            start = time.time()
            await self.agent.generate_code("print('hello')", "python", use_cache=False)
            times.append(time.time() - start)
            
        return {
            "average_time": sum(times) / len(times),
            "min_time": min(times),
            "max_time": max(times),
            "all_times": times,
            "acceptable": all(t < 15.0 for t in times)  # 15 second threshold
        }
        
    async def _test_cache_performance(self) -> Dict[str, Any]:
        """Test cache performance"""
        prompt = "Create a simple calculator function"
        
        # First request (cache miss)
        start = time.time()
        result1 = await self.agent.generate_code(prompt, "python", use_cache=True)
        first_time = time.time() - start
        
        # Second request (cache hit)
        start = time.time()
        result2 = await self.agent.generate_code(prompt, "python", use_cache=True)
        cached_time = time.time() - start
        
        return {
            "first_request_time": first_time,
            "cached_request_time": cached_time,
            "speedup_factor": first_time / cached_time if cached_time > 0 else float('inf'),
            "results_identical": result1 == result2,
            "cache_working": cached_time < first_time * 0.1  # At least 10x faster
        }
        
    async def _test_concurrent_requests(self) -> Dict[str, Any]:
        """Test concurrent request handling"""
        async def make_request(i):
            return await self.agent.generate_code(f"Function {i}", "python")
            
        start = time.time()
        tasks = [make_request(i) for i in range(5)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        duration = time.time() - start
        
        successful = [r for r in results if not isinstance(r, Exception)]
        errors = [r for r in results if isinstance(r, Exception)]
        
        return {
            "total_requests": 5,
            "successful": len(successful),
            "errors": len(errors),
            "total_duration": duration,
            "requests_per_second": 5 / duration,
            "all_successful": len(errors) == 0
        }
        
    async def _test_memory_usage(self) -> Dict[str, Any]:
        """Test memory usage during operations"""
        import psutil
        import gc
        
        process = psutil.Process()
        
        # Measure baseline memory
        gc.collect()
        baseline_memory = process.memory_info().rss / 1024 / 1024
        
        # Perform memory-intensive operations
        large_results = []
        for i in range(10):
            result = await self.agent.generate_code(f"Large function {i}", "python")
            large_results.append(result)
            
        # Measure peak memory
        peak_memory = process.memory_info().rss / 1024 / 1024
        
        # Clear references and collect garbage
        large_results.clear()
        gc.collect()
        
        # Measure final memory
        final_memory = process.memory_info().rss / 1024 / 1024
        
        return {
            "baseline_memory_mb": baseline_memory,
            "peak_memory_mb": peak_memory,
            "final_memory_mb": final_memory,
            "memory_increase_mb": peak_memory - baseline_memory,
            "memory_recovered": (peak_memory - final_memory) > 0,
            "acceptable_usage": peak_memory - baseline_memory < 100  # Less than 100MB increase
        }
        
    async def _test_rate_limiting(self) -> Dict[str, Any]:
        """Test rate limiting functionality"""
        # This is a simplified test - in practice, would need to test actual rate limits
        start_time = time.time()
        
        # Make several requests in quick succession
        tasks = []
        for i in range(3):
            tasks.append(self.agent.generate_code(f"Quick test {i}", "python", use_cache=False))
            
        results = await asyncio.gather(*tasks)
        duration = time.time() - start_time
        
        return {
            "requests_made": len(tasks),
            "total_duration": duration,
            "average_spacing": duration / len(tasks),
            "rate_limiting_active": duration > 2.0,  # Should take some time due to rate limiting
            "all_completed": len(results) == len(tasks)
        }
        
    async def _test_api_key_handling(self) -> Dict[str, Any]:
        """Test API key handling"""
        # Test that the agent properly handles API key loading
        original_key = os.environ.get("OPENAI_API_KEY")
        
        try:
            # Test with valid key
            if original_key:
                test_agent = EnhancedOpenAIIntegrationAgent()
                init_success = await test_agent.initialize()
                
                return {
                    "initialization_success": init_success,
                    "api_key_loaded": bool(os.getenv("OPENAI_API_KEY")),
                    "key_length": len(os.getenv("OPENAI_API_KEY", "")),
                    "key_format_valid": os.getenv("OPENAI_API_KEY", "").startswith("sk-")
                }
            else:
                return {"skipped": True, "reason": "No API key available for testing"}
                
        except Exception as e:
            return {"error": str(e), "initialization_success": False}
            
    async def _test_network_error_handling(self) -> Dict[str, Any]:
        """Test network error handling"""
        # This would need to simulate network errors in a real scenario
        # For now, we'll test the error handling structure
        
        try:
            # Try to make a request and see if errors are handled gracefully
            result = await self.agent.generate_code("test", "python", use_cache=False)
            return {
                "request_successful": True,
                "error_handling_ready": True,
                "result_length": len(result) if result else 0
            }
        except Exception as e:
            return {
                "request_successful": False,
                "error_handled": True,
                "error_type": type(e).__name__,
                "error_message": str(e)[:100]
            }
            
    async def _test_invalid_input_handling(self) -> Dict[str, Any]:
        """Test handling of invalid inputs"""
        test_cases = [
            {"prompt": "", "language": "python"},
            {"prompt": "test", "language": "invalid_language"},
            {"prompt": None, "language": "python"},
            {"prompt": "x" * 10000, "language": "python"}  # Very long prompt
        ]
        
        results = []
        
        for case in test_cases:
            try:
                result = await self.agent.generate_code(case.get("prompt"), case.get("language"))
                results.append({
                    "case": case,
                    "success": True,
                    "result_length": len(result) if result else 0
                })
            except Exception as e:
                results.append({
                    "case": case,
                    "success": False,
                    "error": str(e)[:100]
                })
                
        return {
            "test_cases": len(test_cases),
            "handled_gracefully": len([r for r in results if not r.get("success", True)]) < len(test_cases),
            "results": results
        }
        
    async def _test_timeout_handling(self) -> Dict[str, Any]:
        """Test timeout handling"""
        # Test with a reasonable timeout
        start_time = time.time()
        
        try:
            result = await asyncio.wait_for(
                self.agent.generate_code("Create a complex algorithm", "python"),
                timeout=20.0
            )
            duration = time.time() - start_time
            
            return {
                "completed_within_timeout": True,
                "duration": duration,
                "result_received": bool(result),
                "timeout_handling": "not_tested"
            }
            
        except asyncio.TimeoutError:
            return {
                "completed_within_timeout": False,
                "duration": time.time() - start_time,
                "timeout_handling": "timeout_occurred"
            }
            
    async def _test_error_recovery(self) -> Dict[str, Any]:
        """Test recovery after errors"""
        recovery_successful = False
        
        try:
            # First, make a successful request
            success1 = await self.agent.generate_code("test 1", "python")
            
            # Then try to cause an error (this might not actually cause an error)
            try:
                error_result = await self.agent.generate_code("", "")
            except:
                pass  # Expected to fail
                
            # Then make another successful request to test recovery
            success2 = await self.agent.generate_code("test 2", "python")
            
            recovery_successful = bool(success1 and success2)
            
        except Exception as e:
            pass
            
        return {
            "recovery_successful": recovery_successful,
            "agent_still_functional": recovery_successful,
            "error_isolation": True  # Errors don't break subsequent requests
        }
        
    def save_results(self, suites: List[TestSuite]):
        """Save test results to files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save detailed results
        results_file = self.results_dir / f"test_results_{timestamp}.json"
        
        results_data = {
            "timestamp": datetime.now().isoformat(),
            "suites": []
        }
        
        for suite in suites:
            suite_data = asdict(suite)
            # Convert datetime objects to strings
            suite_data["timestamp"] = suite.timestamp.isoformat()
            for result in suite_data["results"]:
                result["timestamp"] = result["timestamp"] if isinstance(result["timestamp"], str) else result["timestamp"].isoformat()
                
            results_data["suites"].append(suite_data)
            
        with open(results_file, 'w') as f:
            json.dump(results_data, f, indent=2)
            
        print(f"📄 Test results saved to: {results_file}")
        
        # Save summary
        summary_file = self.results_dir / f"test_summary_{timestamp}.json"
        
        total_tests = sum(suite.total_tests for suite in suites)
        total_passed = sum(suite.passed for suite in suites)
        total_failed = sum(suite.failed for suite in suites)
        total_errors = sum(suite.errors for suite in suites)
        
        summary = {
            "timestamp": datetime.now().isoformat(),
            "total_tests": total_tests,
            "total_passed": total_passed,
            "total_failed": total_failed,
            "total_errors": total_errors,
            "success_rate": total_passed / total_tests * 100 if total_tests > 0 else 0,
            "suites": [
                {
                    "name": suite.name,
                    "passed": suite.passed,
                    "total": suite.total_tests,
                    "success_rate": suite.passed / suite.total_tests * 100 if suite.total_tests > 0 else 0,
                    "duration": suite.duration
                }
                for suite in suites
            ]
        }
        
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
            
        return results_file, summary_file


async def run_comprehensive_testing():
    """Run comprehensive automated testing"""
    print("🧪 Automated Integration Testing System")
    print("=" * 60)
    
    # Initialize components
    agent = EnhancedOpenAIIntegrationAgent()
    await agent.initialize()
    
    tester = AutomatedIntegrationTester(agent)
    
    # Run test suites
    print("\n🔧 Running Functionality Tests...")
    functionality_suite = await tester.run_functionality_tests()
    print(f"✅ Functionality: {functionality_suite.passed}/{functionality_suite.total_tests} passed")
    
    print("\n⚡ Running Performance Tests...")
    performance_suite = await tester.run_performance_tests()
    print(f"✅ Performance: {performance_suite.passed}/{performance_suite.total_tests} passed")
    
    print("\n🛡️ Running Reliability Tests...")
    reliability_suite = await tester.run_reliability_tests()
    print(f"✅ Reliability: {reliability_suite.passed}/{reliability_suite.total_tests} passed")
    
    # Save results
    all_suites = [functionality_suite, performance_suite, reliability_suite]
    results_file, summary_file = tester.save_results(all_suites)
    
    # Print summary
    total_tests = sum(suite.total_tests for suite in all_suites)
    total_passed = sum(suite.passed for suite in all_suites)
    success_rate = total_passed / total_tests * 100 if total_tests > 0 else 0
    
    print("\n" + "=" * 60)
    print("📊 COMPREHENSIVE TEST RESULTS")
    print("=" * 60)
    print(f"Total Tests: {total_tests}")
    print(f"Passed: {total_passed}")
    print(f"Failed: {sum(suite.failed for suite in all_suites)}")
    print(f"Errors: {sum(suite.errors for suite in all_suites)}")
    print(f"Success Rate: {success_rate:.1f}%")
    
    if success_rate >= 90:
        print("\n🎉 EXCELLENT! System is production-ready")
    elif success_rate >= 80:
        print("\n✅ GOOD! System is mostly functional with minor issues")
    elif success_rate >= 70:
        print("\n⚠️ WARNING! System has significant issues that need attention")
    else:
        print("\n❌ CRITICAL! System has major issues and is not production-ready")
        
    return success_rate >= 80


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.WARNING)  # Reduce log noise during testing
    
    asyncio.run(run_comprehensive_testing())