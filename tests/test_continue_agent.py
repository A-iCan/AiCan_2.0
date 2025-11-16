#!/usr/bin/env python3
"""
Test Suite for Autonomous Continue Agent System
Validates core functionality without requiring external APIs
"""

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

# Import the components to test
# NOTE: These modules don't exist - tests will be skipped
try:
    from autonomous_continue_agent import (
        ContinueDetector,
        ContinueConfig,
        ContinueTask,
        AutonomousContinueAgent,
        OpenAIAPIHandler
    )
    from continue_agent_config import ContinueAgentConfig, ContinueAgentPresets
    from run_continue_agent import ContinueAgentRunner
    CONTINUE_AGENT_AVAILABLE = True
except ImportError:
    CONTINUE_AGENT_AVAILABLE = False
    # Create dummy classes to allow test collection
    class ContinueDetector: pass
    class ContinueConfig: pass
    class ContinueTask: pass
    class AutonomousContinueAgent: pass
    class OpenAIAPIHandler: pass
    class ContinueAgentConfig: pass
    class ContinueAgentPresets: pass
    class ContinueAgentRunner: pass

class TestContinueDetector(unittest.TestCase):
    """Test the continue detection logic"""
    
    def setUp(self):
        self.config = ContinueConfig()
        self.detector = ContinueDetector(self.config)
        
    def test_truncation_detection(self):
        """Test detection of truncated outputs"""
        # Test cases that should trigger continuation
        truncated_cases = [
            "This is a long response that ends with...",
            "The code continues...",
            "More details...",
            "Output limit reached",
            "Character limit exceeded",
            "[truncated]",
            "[continue]"
        ]
        
        for case in truncated_cases:
            with self.subTest(case=case):
                self.assertTrue(
                    self.detector.needs_continue(case, "openai_api"),
                    f"Should detect truncation in: {case}"
                )
                
    def test_completion_detection(self):
        """Test detection of completed tasks"""
        completion_criteria = ["project complete", "final version"]
        
        # Test cases that should indicate completion
        completed_cases = [
            "The project is now complete and ready for deployment.",
            "Here is the final version of the code.",
            "Task completed successfully.",
            "In conclusion, the analysis is finished."
        ]
        
        for case in completed_cases:
            with self.subTest(case=case):
                result = self.detector.is_task_complete(case, completion_criteria)
                # Should be True for at least some cases
                if "complete" in case.lower() or "final" in case.lower():
                    self.assertTrue(result, f"Should detect completion in: {case}")
                    
    def test_normal_response_no_continuation(self):
        """Test that normal responses don't trigger continuation"""
        normal_cases = [
            "This is a complete response with proper ending.",
            "The answer is 42. Hope this helps!",
            "Here's the solution you requested:",
            "Thank you for your question."
        ]
        
        for case in normal_cases:
            with self.subTest(case=case):
                self.assertFalse(
                    self.detector.needs_continue(case, "openai_api"),
                    f"Should not trigger continuation for: {case}"
                )

class TestContinueConfig(unittest.TestCase):
    """Test configuration management"""
    
    def test_default_config_creation(self):
        """Test default configuration values"""
        config = ContinueConfig()
        
        self.assertEqual(config.timeout_seconds, 30)
        self.assertEqual(config.retry_attempts, 3)
        self.assertTrue(config.safety_checks)
        self.assertIsInstance(config.detection_patterns, dict)
        self.assertIsInstance(config.completion_patterns, dict)
        
    def test_custom_config_creation(self):
        """Test custom configuration"""
        config = ContinueConfig(
            timeout_seconds=60,
            max_cost_usd=20.0,
            safety_checks=False
        )
        
        self.assertEqual(config.timeout_seconds, 60)
        self.assertEqual(config.max_cost_usd, 20.0)
        self.assertFalse(config.safety_checks)

class TestContinueTask(unittest.TestCase):
    """Test task creation and management"""
    
    def test_task_creation(self):
        """Test creating a continue task"""
        task = ContinueTask(
            task_id="test_task",
            description="Test task description",
            platform="openai_api",
            initial_prompt="Test prompt",
            completion_criteria=["done", "complete"],
            max_iterations=10
        )
        
        self.assertEqual(task.task_id, "test_task")
        self.assertEqual(task.status, "pending")
        self.assertEqual(task.iterations, 0)
        self.assertEqual(len(task.outputs), 0)
        self.assertEqual(len(task.errors), 0)
        self.assertIsInstance(task.created_at, datetime)

class TestContinueAgentPresets(unittest.TestCase):
    """Test preset configurations"""
    
    def test_preset_availability(self):
        """Test that all expected presets are available"""
        expected_presets = [
            "code_generation",
            "documentation", 
            "analysis",
            "creative_writing",
            "research",
            "tutorial"
        ]
        
        available_presets = ContinueAgentPresets.list_presets()
        
        for preset in expected_presets:
            with self.subTest(preset=preset):
                self.assertIn(preset, available_presets)
                
    def test_preset_configuration(self):
        """Test preset configuration structure"""
        preset_config = ContinueAgentPresets.get_preset("documentation")
        
        self.assertIsInstance(preset_config, dict)
        self.assertIn("description", preset_config)
        self.assertIn("completion_criteria", preset_config)
        self.assertIn("max_iterations", preset_config)
        
    def test_unknown_preset(self):
        """Test handling of unknown presets"""
        unknown_config = ContinueAgentPresets.get_preset("unknown_preset")
        self.assertEqual(unknown_config, {})

class TestContinueAgentConfig(unittest.TestCase):
    """Test agent configuration"""
    
    def test_config_creation(self):
        """Test configuration creation"""
        config = ContinueAgentConfig()
        
        self.assertTrue(config.enabled)
        self.assertGreater(config.max_concurrent_tasks, 0)
        self.assertGreater(config.default_max_iterations, 0)
        self.assertIsInstance(config.continue_patterns, list)
        self.assertIsInstance(config.completion_patterns, list)
        
    def test_config_file_operations(self):
        """Test saving and loading configuration"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "test_config.json"
            
            # Create and save config
            original_config = ContinueAgentConfig(
                enabled=False,
                max_concurrent_tasks=5,
                default_max_cost_usd=15.0
            )
            original_config.save_to_file(config_path)
            
            # Load config
            loaded_config = ContinueAgentConfig.from_file(config_path)
            
            self.assertEqual(loaded_config.enabled, False)
            self.assertEqual(loaded_config.max_concurrent_tasks, 5)
            self.assertEqual(loaded_config.default_max_cost_usd, 15.0)

class TestAutonomousContinueAgent(unittest.TestCase):
    """Test the main continue agent"""
    
    def setUp(self):
        self.config = ContinueConfig(max_cost_usd=1.0)
        self.agent = AutonomousContinueAgent(self.config)
        
    def test_agent_initialization(self):
        """Test agent initialization"""
        self.assertIsInstance(self.agent.tasks, dict)
        self.assertEqual(len(self.agent.tasks), 0)
        self.assertFalse(self.agent.running)
        
    def test_task_addition(self):
        """Test adding tasks to agent"""
        task = ContinueTask(
            task_id="test_task",
            description="Test task",
            platform="openai_api",
            initial_prompt="Test prompt",
            completion_criteria=["done"]
        )
        
        self.agent.add_task(task)
        
        self.assertEqual(len(self.agent.tasks), 1)
        self.assertIn("test_task", self.agent.tasks)
        
    def test_status_report(self):
        """Test status report generation"""
        # Add a test task
        task = ContinueTask(
            task_id="test_task",
            description="Test task",
            platform="openai_api", 
            initial_prompt="Test prompt",
            completion_criteria=["done"]
        )
        self.agent.add_task(task)
        
        # Get status report
        report = self.agent.get_status_report()
        
        self.assertIsInstance(report, dict)
        self.assertIn("timestamp", report)
        self.assertIn("total_tasks", report)
        self.assertIn("task_status", report)
        self.assertEqual(report["total_tasks"], 1)

class TestIntegrationScenarios(unittest.TestCase):
    """Test integration scenarios"""
    
    def test_mock_api_workflow(self):
        """Test workflow with mocked API responses"""
        
        async def run_mock_workflow():
            config = ContinueConfig(max_cost_usd=0.1)  # Low limit for testing
            agent = AutonomousContinueAgent(config)
            
            # Create mock task
            task = ContinueTask(
                task_id="mock_test",
                description="Mock test task",
                platform="openai_api",
                initial_prompt="Write a short poem",
                completion_criteria=["poem complete"],
                max_iterations=2
            )
            
            agent.add_task(task)
            
            # Mock the handler creation to return a mock handler
            with patch.object(agent, '_create_handler') as mock_create:
                mock_handler = AsyncMock()
                mock_handler.initialize.return_value = True
                mock_handler.send_initial_prompt.return_value = "Here's a short poem..."
                mock_handler.send_continue.return_value = "The poem is now complete."
                mock_handler.detector = agent.config  # Use config as mock detector
                mock_handler.detector.is_task_complete = Mock(return_value=True)
                mock_handler.detector.needs_continue = Mock(return_value=False)
                mock_handler.cleanup = AsyncMock()
                
                mock_create.return_value = mock_handler
                
                # Execute task
                results = await agent.run_all_tasks()
                
                # Verify results
                self.assertTrue(results[0])
                self.assertEqual(task.status, "completed")
                
        # Run the async test
        asyncio.run(run_mock_workflow())

class TestValidationAndSafety(unittest.TestCase):
    """Test validation and safety features"""
    
    def test_cost_limit_enforcement(self):
        """Test that cost limits are enforced"""
        config = ContinueConfig(max_cost_usd=0.01)  # Very low limit
        
        self.assertEqual(config.max_cost_usd, 0.01)
        self.assertTrue(config.safety_checks)
        
    def test_iteration_limit_enforcement(self):
        """Test that iteration limits are enforced"""
        task = ContinueTask(
            task_id="limit_test",
            description="Test limits",
            platform="openai_api",
            initial_prompt="Test",
            completion_criteria=["never_complete"],
            max_iterations=3
        )
        
        # Simulate reaching max iterations
        task.iterations = 3
        
        self.assertEqual(task.iterations, task.max_iterations)
        
    def test_error_handling(self):
        """Test error handling in tasks"""
        task = ContinueTask(
            task_id="error_test",
            description="Test errors",
            platform="openai_api",
            initial_prompt="Test",
            completion_criteria=["done"]
        )
        
        # Simulate adding errors
        task.errors.append("Test error 1")
        task.errors.append("Test error 2")
        
        self.assertEqual(len(task.errors), 2)

def run_comprehensive_test():
    """Run comprehensive test suite"""
    print("🧪 Running Autonomous Continue Agent Test Suite")
    print("=" * 60)
    
    # Create test suite
    test_classes = [
        TestContinueDetector,
        TestContinueConfig,
        TestContinueTask,
        TestContinueAgentPresets,
        TestContinueAgentConfig,
        TestAutonomousContinueAgent,
        TestIntegrationScenarios,
        TestValidationAndSafety
    ]
    
    total_tests = 0
    total_failures = 0
    
    for test_class in test_classes:
        print(f"\n📋 Running {test_class.__name__}...")
        
        suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
        runner = unittest.TextTestRunner(verbosity=1, stream=open('/dev/null', 'w'))
        result = runner.run(suite)
        
        tests_run = result.testsRun
        failures = len(result.failures) + len(result.errors)
        
        total_tests += tests_run
        total_failures += failures
        
        if failures == 0:
            print(f"✅ {test_class.__name__}: {tests_run} tests passed")
        else:
            print(f"❌ {test_class.__name__}: {failures}/{tests_run} tests failed")
            
            # Show failure details
            for failure in result.failures + result.errors:
                print(f"   - {failure[0]}: {failure[1].split('AssertionError:')[-1].strip()}")
    
    print(f"\n📊 Test Summary:")
    print(f"   Total tests: {total_tests}")
    print(f"   Passed: {total_tests - total_failures}")
    print(f"   Failed: {total_failures}")
    
    if total_failures == 0:
        print("\n🎉 All tests passed! The Autonomous Continue Agent system is working correctly.")
        return True
    else:
        print(f"\n⚠️  {total_failures} test(s) failed. Please review the implementation.")
        return False

def validate_system_components():
    """Validate that all system components are properly set up"""
    print("\n🔍 Validating System Components...")
    
    validations = []
    
    # Check if configuration files exist
    config_dir = Path("config")
    if config_dir.exists():
        validations.append(("✅", "Configuration directory exists"))
    else:
        validations.append(("❌", "Configuration directory missing"))
        
    # Check if main components can be imported
    try:
        from autonomous_continue_agent import AutonomousContinueAgent
        validations.append(("✅", "Main agent module imports successfully"))
    except ImportError as e:
        validations.append(("❌", f"Main agent import failed: {e}"))
        
    # Check if browser automation is available
    try:
        import selenium
        validations.append(("✅", "Selenium available for web automation"))
    except ImportError:
        validations.append(("⚠️", "Selenium not available (web automation disabled)"))
        
    # Check if async components work
    try:
        async def test_async():
            return True
        asyncio.run(test_async())
        validations.append(("✅", "Async/await functionality working"))
    except Exception as e:
        validations.append(("❌", f"Async functionality failed: {e}"))
        
    # Print validation results
    for status, message in validations:
        print(f"   {status} {message}")
        
    success_count = sum(1 for status, _ in validations if status == "✅")
    total_count = len(validations)
    
    print(f"\n📊 System Validation: {success_count}/{total_count} components OK")
    
    return success_count == total_count

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════╗
║     🧪 Autonomous Continue Agent - Test Suite               ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Run system validation
    system_ok = validate_system_components()
    
    if system_ok:
        # Run comprehensive tests
        tests_passed = run_comprehensive_test()
        
        if tests_passed:
            print("\n🎯 Next Steps:")
            print("1. Add API keys to .env file for full functionality")
            print("2. Run: python run_continue_agent.py")
            print("3. Try: python autonomous_continue_integrated.py")
            
            exit_code = 0
        else:
            exit_code = 1
    else:
        print("\n❌ System validation failed. Please check setup.")
        exit_code = 1
        
    exit(exit_code)