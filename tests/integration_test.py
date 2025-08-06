#!/usr/bin/env python3
"""
AiCan 2.0 Enterprise Integration Test
Quick integration test for enterprise deployment system
"""

import sys
import psutil
import json
from pathlib import Path
from datetime import datetime

def test_system_requirements():
    """Test basic system requirements"""
    print("🔍 Testing System Requirements...")
    
    # Python version
    python_ok = sys.version_info >= (3, 8)
    print(f"   Python {sys.version_info.major}.{sys.version_info.minor}: {'✅' if python_ok else '❌'}")
    
    # Memory
    memory = psutil.virtual_memory()
    memory_gb = memory.total / (1024**3)
    memory_ok = memory_gb >= 4
    print(f"   Memory {memory_gb:.1f}GB: {'✅' if memory_ok else '❌'}")
    
    # Disk space
    disk = psutil.disk_usage('/')
    disk_gb = disk.free / (1024**3)
    disk_ok = disk_gb >= 10
    print(f"   Disk {disk_gb:.1f}GB free: {'✅' if disk_ok else '❌'}")
    
    # CPU cores
    cpu_count = psutil.cpu_count()
    cpu_ok = cpu_count >= 2
    print(f"   CPU {cpu_count} cores: {'✅' if cpu_ok else '❌'}")
    
    return python_ok and memory_ok and disk_ok and cpu_ok

def test_file_structure():
    """Test deployment file structure"""
    print("\n🗂️  Testing File Structure...")
    
    required_files = [
        "deploy_enterprise.py",
        "enterprise_dashboard.py", 
        "ENTERPRISE_DEPLOYMENT_GUIDE.md",
        "aican/deployment/enterprise_deployer.py",
        "aican/persistence/state_manager.py",
        "aican/core/memory_optimizer.py"
    ]
    
    all_exist = True
    for file_path in required_files:
        exists = Path(file_path).exists()
        print(f"   {file_path}: {'✅' if exists else '❌'}")
        if not exists:
            all_exist = False
    
    return all_exist

def test_import_structure():
    """Test import structure"""
    print("\n🔧 Testing Import Structure...")
    
    imports_ok = True
    
    # Test basic imports
    try:
        from aican.persistence.state_manager import get_state_manager
        print("   State Manager import: ✅")
    except Exception as e:
        print(f"   State Manager import: ❌ ({e})")
        imports_ok = False
    
    try:
        from aican.core.memory_optimizer import get_memory_optimizer
        print("   Memory Optimizer import: ✅")
    except Exception as e:
        print(f"   Memory Optimizer import: ❌ ({e})")
        imports_ok = False
    
    try:
        from aican.deployment.enterprise_deployer import DEPLOYMENT_CONFIGS
        print("   Deployment Config import: ✅")
    except Exception as e:
        print(f"   Deployment Config import: ❌ ({e})")
        imports_ok = False
    
    return imports_ok

def test_deployment_configs():
    """Test deployment configurations"""
    print("\n⚙️  Testing Deployment Configurations...")
    
    try:
        from aican.deployment.enterprise_deployer import DEPLOYMENT_CONFIGS
        
        expected_modes = ["development", "production", "enterprise"]
        configs_ok = True
        
        for mode in expected_modes:
            if mode in DEPLOYMENT_CONFIGS:
                config = DEPLOYMENT_CONFIGS[mode]
                print(f"   {mode} config: ✅ ({len(config.components)} components)")
            else:
                print(f"   {mode} config: ❌")
                configs_ok = False
        
        return configs_ok
        
    except Exception as e:
        print(f"   Configuration test failed: ❌ ({e})")
        return False

def test_tu_integration():
    """Test Tu Agent integration"""
    print("\n🤖 Testing Tu Agent Integration...")
    
    tu_status_file = "/Users/nguythe/AgentsToolkitProjects/[A]iCan/tu_health_status.json"
    
    try:
        if Path(tu_status_file).exists():
            with open(tu_status_file, 'r') as f:
                tu_status = json.load(f)
            
            operational = tu_status.get("tu_status", {}).get("operational", False)
            iq_level = tu_status.get("tu_status", {}).get("iq_level", "Unknown")
            agents = tu_status.get("quantum_agents", {})
            
            print(f"   Tu System operational: {'✅' if operational else '❌'}")
            print(f"   IQ Level: {iq_level}")
            print(f"   Quantum Agents: {agents.get('active', 0)}/{agents.get('total', 0)}")
            
            return operational
        else:
            print(f"   Tu status file not found: ❌")
            return False
            
    except Exception as e:
        print(f"   Tu integration test failed: ❌ ({e})")
        return False

def run_integration_test():
    """Run complete integration test"""
    print("🚀 AiCan 2.0 Enterprise Integration Test")
    print("=" * 50)
    
    tests = [
        ("System Requirements", test_system_requirements),
        ("File Structure", test_file_structure), 
        ("Import Structure", test_import_structure),
        ("Deployment Configs", test_deployment_configs),
        ("Tu Integration", test_tu_integration)
    ]
    
    results = {}
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
            if result:
                passed += 1
        except Exception as e:
            print(f"   Test failed with exception: {e}")
            results[test_name] = False
    
    # Summary
    print(f"\n{'='*50}")
    print(f"📊 Integration Test Summary")
    print(f"{'='*50}")
    
    success_rate = passed / total
    print(f"✅ Passed: {passed}/{total} ({success_rate:.1%})")
    
    if success_rate >= 0.8:
        print("🎉 Integration test PASSED - System ready for deployment!")
        print("🚀 Next step: python3 deploy_enterprise.py --interactive")
    else:
        print("⚠️  Integration test FAILED - Please fix issues before deployment")
        
        failed_tests = [name for name, result in results.items() if not result]
        print("❌ Failed tests:", ", ".join(failed_tests))
    
    # Save test report
    report = {
        "timestamp": datetime.now().isoformat(),
        "results": results,
        "success_rate": success_rate,
        "passed": passed,
        "total": total,
        "status": "passed" if success_rate >= 0.8 else "failed"
    }
    
    with open("integration_test_report.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print(f"\n💾 Test report saved: integration_test_report.json")
    
    return success_rate >= 0.8

if __name__ == "__main__":
    success = run_integration_test()
    sys.exit(0 if success else 1)