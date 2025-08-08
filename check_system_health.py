#!/usr/bin/env python3
"""
AiCan 2.0 System Health Check Utility
Comprehensive system validation and health reporting
"""

import asyncio
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

# Add the project root to sys.path
sys.path.insert(0, str(Path(__file__).parent))

def check_dependencies() -> Dict[str, bool]:
    """Check if all required dependencies are installed"""
    dependencies = {
        'langgraph': False,
        'langchain': False,
        'langchain_openai': False,
        'aiohttp': False,
        'fastapi': False,
        'uvicorn': False,
        'pytest': False,
        'redis': False,
        'pydantic': False,
        'psutil': False
    }
    
    for dep in dependencies:
        try:
            __import__(dep)
            dependencies[dep] = True
        except ImportError:
            dependencies[dep] = False
    
    return dependencies

def check_core_imports() -> Dict[str, bool]:
    """Check if core AiCan modules can be imported"""
    modules = {
        'aican': False,
        'aican.orchestrator.core': False,
        'aican.agents.registry': False,
        'aican.state.models': False
    }
    
    for module in modules:
        try:
            __import__(module)
            modules[module] = True
        except ImportError as e:
            print(f"Import error for {module}: {e}")
            modules[module] = False
    
    return modules

def check_system_resources() -> Dict[str, any]:
    """Check system resource availability"""
    try:
        import psutil
        return {
            'memory_available_mb': psutil.virtual_memory().available / 1024 / 1024,
            'memory_percent': psutil.virtual_memory().percent,
            'cpu_count': psutil.cpu_count(),
            'disk_usage_percent': psutil.disk_usage('/').percent
        }
    except ImportError:
        return {'error': 'psutil not available'}

async def test_orchestrator() -> bool:
    """Test basic orchestrator functionality"""
    try:
        from aican.orchestrator.core import AiCanOrchestrator
        orchestrator = AiCanOrchestrator()
        return True
    except Exception as e:
        print(f"Orchestrator test failed: {e}")
        return False

def run_health_check():
    """Run comprehensive health check"""
    print("🔍 AiCan 2.0 System Health Check")
    print("=" * 50)
    
    # Check dependencies
    print("\n📦 Dependency Check:")
    deps = check_dependencies()
    for dep, status in deps.items():
        status_icon = "✅" if status else "❌"
        print(f"  {status_icon} {dep}")
    
    missing_deps = [dep for dep, status in deps.items() if not status]
    if missing_deps:
        print(f"\n⚠️  Missing dependencies: {', '.join(missing_deps)}")
        print("Install missing dependencies with:")
        print(f"  pip install {' '.join(missing_deps)}")
    
    # Check core imports
    print("\n🔧 Core Module Check:")
    modules = check_core_imports()
    for module, status in modules.items():
        status_icon = "✅" if status else "❌"
        print(f"  {status_icon} {module}")
    
    # Check system resources
    print("\n💻 System Resources:")
    resources = check_system_resources()
    if 'error' not in resources:
        print(f"  Memory Available: {resources['memory_available_mb']:.1f} MB")
        print(f"  Memory Usage: {resources['memory_percent']:.1f}%")
        print(f"  CPU Cores: {resources['cpu_count']}")
        print(f"  Disk Usage: {resources['disk_usage_percent']:.1f}%")
    else:
        print(f"  ❌ {resources['error']}")
    
    # Test orchestrator
    print("\n🤖 Orchestrator Test:")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        orchestrator_ok = loop.run_until_complete(test_orchestrator())
        status_icon = "✅" if orchestrator_ok else "❌"
        print(f"  {status_icon} Orchestrator initialization")
    finally:
        loop.close()
    
    # Overall status
    all_deps_ok = all(deps.values())
    all_modules_ok = all(modules.values())
    
    print("\n📊 Overall System Status:")
    if all_deps_ok and all_modules_ok and orchestrator_ok:
        print("  ✅ System is healthy and ready for use!")
        return True
    else:
        print("  ❌ System has issues that need attention")
        if not all_deps_ok:
            print("    - Missing dependencies")
        if not all_modules_ok:
            print("    - Import failures")
        if not orchestrator_ok:
            print("    - Orchestrator initialization failed")
        return False

if __name__ == "__main__":
    success = run_health_check()
    sys.exit(0 if success else 1)