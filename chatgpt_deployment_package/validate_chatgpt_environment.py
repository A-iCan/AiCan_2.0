#!/usr/bin/env python3
"""
ChatGPT Environment Validation Script
Validates that the MANU-compliant agent system can run in ChatGPT Agent environments.
"""

import asyncio
import json
import logging
import os
import sys
import traceback
from pathlib import Path
from typing import Dict, List, Any

def validate_python_version():
    """Validate Python version compatibility."""
    print("🐍 Checking Python version...")
    version_info = sys.version_info
    
    if version_info.major < 3 or (version_info.major == 3 and version_info.minor < 8):
        print(f"❌ Python {version_info.major}.{version_info.minor} detected. Requires Python 3.8+")
        return False
    else:
        print(f"✅ Python {version_info.major}.{version_info.minor}.{version_info.micro} - Compatible")
        return True

def validate_required_modules():
    """Validate required Python modules are available."""
    print("\n📦 Checking required modules...")
    
    required_modules = {
        'asyncio': 'Built-in async support',
        'json': 'JSON processing',
        'logging': 'Logging support', 
        'pathlib': 'Path handling',
        'typing': 'Type hints',
        'datetime': 'Date/time handling'
    }
    
    missing_modules = []
    
    for module, description in required_modules.items():
        try:
            __import__(module)
            print(f"✅ {module}: {description}")
        except ImportError:
            print(f"❌ {module}: Missing - {description}")
            missing_modules.append(module)
    
    return len(missing_modules) == 0

def validate_file_permissions():
    """Validate file system permissions for agent operations."""
    print("\n📁 Checking file system permissions...")
    
    test_dir = Path.home() / ".chatgpt_agents_test"
    
    try:
        # Test directory creation
        test_dir.mkdir(parents=True, exist_ok=True)
        print(f"✅ Directory creation: {test_dir}")
        
        # Test file writing
        test_file = test_dir / "test_file.json"
        test_data = {"test": True, "timestamp": "2025-08-21"}
        
        with test_file.open("w") as f:
            json.dump(test_data, f)
        print(f"✅ File writing: {test_file}")
        
        # Test file reading
        with test_file.open("r") as f:
            read_data = json.load(f)
        
        if read_data == test_data:
            print("✅ File reading: Data integrity verified")
        else:
            print("❌ File reading: Data integrity failed")
            return False
        
        # Cleanup
        test_file.unlink()
        test_dir.rmdir()
        print("✅ Cleanup: Test files removed")
        
        return True
        
    except Exception as e:
        print(f"❌ File system test failed: {e}")
        return False

def validate_async_support():
    """Validate async/await functionality."""
    print("\n⚡ Checking async/await support...")
    
    async def test_async_function():
        await asyncio.sleep(0.01)
        return "async_test_passed"
    
    try:
        # Check if we're already in an event loop
        try:
            asyncio.get_running_loop()
            # Already in a loop - async support is available
            print("✅ Async/await: Running in existing event loop (functional)")
            return True
        except RuntimeError:
            # No running loop, create one
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(test_async_function())
            loop.close()
            
            if result == "async_test_passed":
                print("✅ Async/await: Fully functional")
                return True
            else:
                print("❌ Async/await: Unexpected result")
                return False
            
    except Exception as e:
        print(f"❌ Async/await: Failed - {e}")
        return False

def validate_logging_system():
    """Validate logging configuration."""
    print("\n📝 Checking logging system...")
    
    try:
        # Create test logger
        test_logger = logging.getLogger("chatgpt_test")
        test_logger.setLevel(logging.INFO)
        
        # Create test handler
        log_dir = Path.home() / ".chatgpt_agents_test_logs"
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / "test.log"
        handler = logging.FileHandler(log_file)
        formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        handler.setFormatter(formatter)
        test_logger.addHandler(handler)
        
        # Test logging
        test_logger.info("Test log message")
        test_logger.warning("Test warning message")
        
        # Verify log file
        if log_file.exists() and log_file.stat().st_size > 0:
            print("✅ Logging: File creation and writing successful")
            
            # Cleanup
            handler.close()
            test_logger.removeHandler(handler)
            log_file.unlink()
            log_dir.rmdir()
            
            return True
        else:
            print("❌ Logging: File creation failed")
            return False
            
    except Exception as e:
        print(f"❌ Logging: Configuration failed - {e}")
        return False

def validate_agent_integration():
    """Validate the core agent integration."""
    print("\n🤖 Checking agent integration...")
    
    try:
        # Try to import the main integration
        current_dir = Path(__file__).parent
        sys.path.insert(0, str(current_dir))
        
        from chatgpt_agent_integration import ChatGPTAgentOrchestrator
        print("✅ Import: ChatGPTAgentOrchestrator imported successfully")
        
        # Test orchestrator creation
        orchestrator = ChatGPTAgentOrchestrator()
        print("✅ Instantiation: Orchestrator created successfully")
        
        # Test agent availability
        status = orchestrator.get_status()
        expected_agents = ["code_quality", "workflow", "research"]
        
        if all(agent in status["agent_list"] for agent in expected_agents):
            print(f"✅ Agents: All {len(expected_agents)} agents available")
            return True
        else:
            print(f"❌ Agents: Missing agents. Expected: {expected_agents}, Got: {status['agent_list']}")
            return False
            
    except ImportError as e:
        print(f"❌ Import: Failed to import ChatGPTAgentOrchestrator - {e}")
        return False
    except Exception as e:
        print(f"❌ Integration: Unexpected error - {e}")
        return False

async def validate_agent_execution():
    """Validate agent execution functionality."""
    print("\n🔄 Checking agent execution...")
    
    try:
        from chatgpt_agent_integration import ChatGPTAgentOrchestrator
        
        orchestrator = ChatGPTAgentOrchestrator()
        
        # Test each agent
        test_tasks = {
            "code_quality": {
                "description": "Test code analysis",
                "code": "def test(): return 'hello world'"
            },
            "workflow": {
                "description": "Test workflow processing",
                "workflow_type": "test"
            },
            "research": {
                "description": "Test research capability", 
                "query": "test query"
            }
        }
        
        results = {}
        for agent_name, task_data in test_tasks.items():
            try:
                result = await orchestrator.execute_agent_task(agent_name, task_data)
                if result["success"]:
                    print(f"✅ {agent_name}: Execution successful")
                    results[agent_name] = True
                else:
                    print(f"❌ {agent_name}: Execution failed - {result.get('error', 'Unknown error')}")
                    results[agent_name] = False
            except Exception as e:
                print(f"❌ {agent_name}: Exception during execution - {e}")
                results[agent_name] = False
        
        # Test workflow execution
        try:
            workflow_data = {
                "id": "validation_test",
                "steps": [
                    {"agent": "research", "task": {"query": "test"}},
                    {"agent": "code_quality", "task": {"code": "test"}}
                ]
            }
            
            workflow_result = await orchestrator.execute_workflow(workflow_data)
            if workflow_result["status"] == "completed":
                print("✅ Workflow: Multi-agent workflow execution successful")
                results["workflow_execution"] = True
            else:
                print("❌ Workflow: Multi-agent workflow execution failed")
                results["workflow_execution"] = False
                
        except Exception as e:
            print(f"❌ Workflow: Exception during workflow execution - {e}")
            results["workflow_execution"] = False
        
        # Return overall success
        return all(results.values())
        
    except Exception as e:
        print(f"❌ Execution validation: Unexpected error - {e}")
        traceback.print_exc()
        return False

def validate_environment_variables():
    """Validate environment configuration."""
    print("\n🌍 Checking environment configuration...")
    
    # Check optional environment variables
    env_vars = {
        "CHATGPT_AGENTS_BASE_DIR": "Base directory for agents (optional)",
        "CHATGPT_AGENTS_LOG_LEVEL": "Logging level (optional)",
        "PYTHONPATH": "Python path configuration (optional)"
    }
    
    for var, description in env_vars.items():
        value = os.environ.get(var)
        if value:
            print(f"✅ {var}: {value} - {description}")
        else:
            print(f"ℹ️  {var}: Not set - {description}")
    
    # All environment variables are optional, so always return True
    print("✅ Environment: Configuration checked")
    return True

def validate_resource_availability():
    """Validate system resource availability."""
    print("\n💾 Checking system resources...")
    
    try:
        import psutil
        
        # Memory check
        memory = psutil.virtual_memory()
        memory_gb = memory.total / (1024**3)
        memory_available_gb = memory.available / (1024**3)
        
        print(f"✅ Memory: {memory_available_gb:.1f}GB available of {memory_gb:.1f}GB total")
        
        # Disk check
        disk = psutil.disk_usage('/')
        disk_free_gb = disk.free / (1024**3)
        disk_total_gb = disk.total / (1024**3)
        
        print(f"✅ Disk: {disk_free_gb:.1f}GB available of {disk_total_gb:.1f}GB total")
        
        # CPU check
        cpu_count = psutil.cpu_count()
        print(f"✅ CPU: {cpu_count} cores available")
        
        return True
        
    except ImportError:
        print("ℹ️  psutil not available - skipping detailed resource check")
        return True
    except Exception as e:
        print(f"⚠️  Resource check warning: {e}")
        return True  # Non-critical

async def run_comprehensive_validation():
    """Run all validation checks."""
    print("🔍 ChatGPT Agent Environment Validation")
    print("=" * 50)
    
    validation_checks = [
        ("Python Version", validate_python_version),
        ("Required Modules", validate_required_modules),
        ("File Permissions", validate_file_permissions),
        ("Async Support", validate_async_support),
        ("Logging System", validate_logging_system),
        ("Agent Integration", validate_agent_integration),
        ("Environment Variables", validate_environment_variables),
        ("System Resources", validate_resource_availability)
    ]
    
    results = {}
    
    # Run synchronous checks
    for check_name, check_function in validation_checks:
        try:
            results[check_name] = check_function()
        except Exception as e:
            print(f"❌ {check_name}: Unexpected error - {e}")
            results[check_name] = False
    
    # Run async checks
    try:
        results["Agent Execution"] = await validate_agent_execution()
    except Exception as e:
        print(f"❌ Agent Execution: Unexpected error - {e}")
        results["Agent Execution"] = False
    
    # Generate report
    print("\n" + "=" * 50)
    print("📊 VALIDATION REPORT")
    print("=" * 50)
    
    passed_checks = 0
    total_checks = len(results)
    
    for check_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} {check_name}")
        if passed:
            passed_checks += 1
    
    print(f"\nSummary: {passed_checks}/{total_checks} checks passed")
    success_rate = (passed_checks / total_checks) * 100
    print(f"Success Rate: {success_rate:.1f}%")
    
    if success_rate >= 90:
        print("\n🎉 VALIDATION SUCCESSFUL")
        print("Your ChatGPT Agent environment is ready for MANU-compliant agent deployment!")
        return True
    elif success_rate >= 70:
        print("\n⚠️  VALIDATION PARTIAL")
        print("Your environment has some issues but may still work. Review failed checks.")
        return False
    else:
        print("\n❌ VALIDATION FAILED")
        print("Your environment requires attention before deployment. Fix failed checks.")
        return False

if __name__ == "__main__":
    print("🚀 Starting ChatGPT Agent Environment Validation...")
    print("This script will verify your environment is ready for MANU-compliant agents.\n")
    
    try:
        success = asyncio.run(run_comprehensive_validation())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⚠️  Validation interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Validation failed with unexpected error: {e}")
        traceback.print_exc()
        sys.exit(1)