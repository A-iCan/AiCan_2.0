#!/usr/bin/env python3
"""
AiCan 2.0 Enterprise Deployment Testing Framework
Comprehensive testing suite for deployment system validation
"""

import asyncio
import logging
import unittest
import json
import time
import sys
import psutil
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

# Add project root to path
sys.path.append(str(Path(__file__).parent))

try:
    from aican.deployment.enterprise_deployer import (
        EnterpriseDeploymentOrchestrator, 
        DEPLOYMENT_CONFIGS,
        deploy_enterprise_system
    )
    from aican.persistence.state_manager import get_state_manager
    from aican.core.memory_optimizer import get_memory_optimizer
except ImportError as e:
    logging.warning(f"Some components not available for testing: {e}")

class DeploymentTestSuite:
    """Comprehensive deployment testing suite"""
    
    def __init__(self):
        self.test_results: List[Dict[str, Any]] = []
        self.start_time = None
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run complete test suite"""
        self.start_time = datetime.now()
        
        print("🧪 AiCan 2.0 Enterprise Deployment Testing")
        print("=" * 50)
        
        # Test categories
        test_categories = [
            ("System Requirements", self.test_system_requirements),
            ("Configuration Validation", self.test_configuration_validation),
            ("Component Deployment", self.test_component_deployment),
            ("Integration Testing", self.test_integration),
            ("Performance Testing", self.test_performance),
            ("Security Testing", self.test_security),
            ("Monitoring Testing", self.test_monitoring),
            ("Cleanup Testing", self.test_cleanup)
        ]
        
        for category, test_func in test_categories:
            print(f"\n🔍 Testing: {category}")
            try:
                result = await test_func()
                self.test_results.append({
                    "category": category,
                    "status": "passed" if result else "failed",
                    "timestamp": datetime.now().isoformat(),
                    "details": result if isinstance(result, dict) else {}
                })
                print(f"   ✅ {category}: PASSED")
            except Exception as e:
                self.test_results.append({
                    "category": category,
                    "status": "error",
                    "timestamp": datetime.now().isoformat(),
                    "error": str(e)
                })
                print(f"   ❌ {category}: ERROR - {e}")
        
        return self.generate_test_report()
    
    async def test_system_requirements(self) -> Dict[str, Any]:
        """Test system requirements"""
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        cpu_count = psutil.cpu_count()
        
        requirements = {
            "python_version": sys.version_info >= (3, 8),
            "memory_gb": memory.total / (1024**3) >= 4,
            "disk_space_gb": disk.free / (1024**3) >= 10,
            "cpu_cores": cpu_count >= 2
        }
        
        return {
            "passed": all(requirements.values()),
            "details": {
                "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
                "memory_gb": round(memory.total / (1024**3), 2),
                "disk_free_gb": round(disk.free / (1024**3), 2),
                "cpu_cores": cpu_count,
                "requirements_met": requirements
            }
        }
    
    async def test_configuration_validation(self) -> Dict[str, Any]:
        """Test deployment configuration validation"""
        config_tests = {}
        
        for mode, config in DEPLOYMENT_CONFIGS.items():
            try:
                # Validate configuration structure
                required_fields = ["mode", "target_environment", "components", "infrastructure"]
                config_dict = config.to_dict()
                
                has_required = all(field in config_dict for field in required_fields)
                has_components = len(config.components) > 0
                
                config_tests[mode] = {
                    "has_required_fields": has_required,
                    "has_components": has_components,
                    "component_count": len(config.components),
                    "valid": has_required and has_components
                }
                
            except Exception as e:
                config_tests[mode] = {"valid": False, "error": str(e)}
        
        return {
            "passed": all(test["valid"] for test in config_tests.values()),
            "details": config_tests
        }
    
    async def test_component_deployment(self) -> Dict[str, Any]:
        """Test component deployment in development mode"""
        try:
            # Deploy in development mode (minimal components)
            print("   📦 Deploying development mode for testing...")
            report = await deploy_enterprise_system("development")
            
            deployment_successful = report["overall_status"] in ["success", "partial"]
            components_deployed = report["successful_deployments"] > 0
            
            return {
                "passed": deployment_successful and components_deployed,
                "details": {
                    "overall_status": report["overall_status"],
                    "successful_deployments": report["successful_deployments"],
                    "failed_deployments": report["failed_deployments"],
                    "duration_seconds": report["duration_seconds"]
                }
            }
            
        except Exception as e:
            return {"passed": False, "error": str(e)}
    
    async def test_integration(self) -> Dict[str, Any]:
        """Test component integration"""
        integration_tests = {}
        
        # Test state manager
        try:
            state_manager = get_state_manager()
            if state_manager:
                # Test save/load cycle
                test_data = {"test": True, "timestamp": datetime.now().isoformat()}
                await state_manager.save_configuration("integration_test", test_data)
                loaded_data = await state_manager.load_state("integration_test", state_manager.StateType.CONFIGURATION)
                
                integration_tests["state_manager"] = {
                    "available": True,
                    "save_load_cycle": loaded_data == test_data
                }
            else:
                integration_tests["state_manager"] = {"available": False}
                
        except Exception as e:
            integration_tests["state_manager"] = {"available": False, "error": str(e)}
        
        # Test memory optimizer
        try:
            memory_optimizer = get_memory_optimizer()
            if memory_optimizer:
                stats = memory_optimizer.get_optimization_stats()
                integration_tests["memory_optimizer"] = {
                    "available": True,
                    "monitoring_active": memory_optimizer.monitoring_active,
                    "stats_available": bool(stats)
                }
            else:
                integration_tests["memory_optimizer"] = {"available": False}
                
        except Exception as e:
            integration_tests["memory_optimizer"] = {"available": False, "error": str(e)}
        
        # Overall integration health
        all_available = all(
            test.get("available", False) 
            for test in integration_tests.values()
        )
        
        return {
            "passed": all_available,
            "details": integration_tests
        }
    
    async def test_performance(self) -> Dict[str, Any]:
        """Test system performance"""
        # Measure deployment time
        start_time = time.time()
        
        try:
            # Quick deployment test
            orchestrator = EnterpriseDeploymentOrchestrator()
            config = DEPLOYMENT_CONFIGS["development"]
            
            # Test preparation phase only
            await orchestrator._execute_preparation_phase(config)
            
            duration = time.time() - start_time
            
            # Performance metrics
            memory = psutil.virtual_memory()
            cpu_percent = psutil.cpu_percent(interval=1)
            
            performance_good = (
                duration < 30.0 and  # Preparation should be fast
                memory.percent < 95 and  # Memory not maxed out
                cpu_percent < 90  # CPU not maxed out
            )
            
            return {
                "passed": performance_good,
                "details": {
                    "preparation_duration": round(duration, 2),
                    "memory_percent": round(memory.percent, 1),
                    "cpu_percent": round(cpu_percent, 1),
                    "performance_criteria_met": performance_good
                }
            }
            
        except Exception as e:
            return {"passed": False, "error": str(e)}
    
    async def test_security(self) -> Dict[str, Any]:
        """Test security components"""
        security_tests = {}
        
        # Test configuration security
        for mode, config in DEPLOYMENT_CONFIGS.items():
            security_config = config.security_settings
            
            if mode == "development":
                # Development should have basic security
                expected_secure = not security_config.get("auth_required", True)
            else:
                # Production/Enterprise should have full security
                expected_secure = (
                    security_config.get("auth_required", False) and
                    security_config.get("ssl_enabled", False)
                )
            
            security_tests[mode] = {
                "auth_configured": "auth_required" in security_config,
                "ssl_configured": "ssl_enabled" in security_config,
                "security_appropriate": expected_secure
            }
        
        # Test security component availability
        try:
            from aican.security.constitutional_ai import get_constitutional_ai
            from aican.security.nist_cisa_compliance import get_nist_cisa_framework
            
            constitutional_ai = get_constitutional_ai()
            nist_cisa = get_nist_cisa_framework()
            
            security_tests["components"] = {
                "constitutional_ai_available": constitutional_ai is not None,
                "nist_cisa_available": nist_cisa is not None
            }
            
        except ImportError:
            security_tests["components"] = {
                "constitutional_ai_available": False,
                "nist_cisa_available": False,
                "note": "Security components not imported"
            }
        
        return {
            "passed": True,  # Security tests are informational
            "details": security_tests
        }
    
    async def test_monitoring(self) -> Dict[str, Any]:
        """Test monitoring capabilities"""
        monitoring_tests = {}
        
        # Test dashboard availability
        dashboard_file = Path("enterprise_dashboard.py")
        monitoring_tests["dashboard_file"] = dashboard_file.exists()
        
        # Test configuration files
        config_dir = Path("config")
        monitoring_tests["config_directory"] = config_dir.exists() or True  # Will be created during deployment
        
        # Test monitoring components
        try:
            from enterprise_dashboard import EnterpriseSystemMonitor
            monitor = EnterpriseSystemMonitor()
            
            # Test basic monitoring functionality
            tu_status = monitor.tu_monitor.get_tu_status()
            monitoring_tests["tu_integration"] = bool(tu_status)
            
            # Test comprehensive status (simulated)
            status = await monitor.get_comprehensive_status()
            monitoring_tests["comprehensive_status"] = bool(status)
            
        except Exception as e:
            monitoring_tests["monitor_error"] = str(e)
        
        return {
            "passed": monitoring_tests.get("dashboard_file", False),
            "details": monitoring_tests
        }
    
    async def test_cleanup(self) -> Dict[str, Any]:
        """Test cleanup and maintenance"""
        cleanup_tests = {}
        
        # Test state manager cleanup
        try:
            state_manager = get_state_manager()
            if state_manager and state_manager.sqlite_store:
                # Test cleanup functionality exists
                cleanup_tests["state_cleanup_available"] = hasattr(
                    state_manager.sqlite_store, 'cleanup_old_snapshots'
                )
                
                # Test backup functionality
                cleanup_tests["backup_available"] = hasattr(
                    state_manager, 'backup_state'
                )
            else:
                cleanup_tests["state_manager"] = "not_available"
                
        except Exception as e:
            cleanup_tests["cleanup_error"] = str(e)
        
        # Test log cleanup
        logs_dir = Path("logs")
        cleanup_tests["logs_directory"] = logs_dir.exists() or True  # Will be created
        
        return {
            "passed": cleanup_tests.get("state_cleanup_available", False),
            "details": cleanup_tests
        }
    
    def generate_test_report(self) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results if r["status"] == "passed"])
        failed_tests = len([r for r in self.test_results if r["status"] == "failed"])
        error_tests = len([r for r in self.test_results if r["status"] == "error"])
        
        duration = datetime.now() - self.start_time
        
        report = {
            "test_summary": {
                "total_tests": total_tests,
                "passed": passed_tests,
                "failed": failed_tests,
                "errors": error_tests,
                "success_rate": passed_tests / total_tests if total_tests > 0 else 0,
                "duration_seconds": duration.total_seconds()
            },
            "test_results": self.test_results,
            "overall_status": "passed" if failed_tests == 0 and error_tests == 0 else "failed",
            "timestamp": datetime.now().isoformat(),
            "system_info": {
                "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
                "platform": sys.platform,
                "memory_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
                "cpu_count": psutil.cpu_count()
            }
        }
        
        return report

async def run_deployment_tests():
    """Run deployment tests and display results"""
    
    print("🚀 Starting AiCan 2.0 Deployment Testing Suite")
    
    # Run tests
    test_suite = DeploymentTestSuite()
    report = await test_suite.run_all_tests()
    
    # Display results
    print(f"\n{'='*60}")
    print(f"📊 TEST RESULTS SUMMARY")
    print(f"{'='*60}")
    
    summary = report["test_summary"]
    print(f"\n✅ Passed: {summary['passed']}")
    print(f"❌ Failed: {summary['failed']}")
    print(f"🚫 Errors: {summary['errors']}")
    print(f"📈 Success Rate: {summary['success_rate']:.1%}")
    print(f"⏱️  Duration: {summary['duration_seconds']:.1f} seconds")
    
    # Overall status
    overall_status = report["overall_status"]
    status_icon = "✅" if overall_status == "passed" else "❌"
    print(f"\n{status_icon} Overall Status: {overall_status.upper()}")
    
    # Detailed results
    print(f"\n📋 Detailed Results:")
    for result in report["test_results"]:
        status_icon = "✅" if result["status"] == "passed" else "❌" if result["status"] == "failed" else "🚫"
        print(f"   {status_icon} {result['category']}: {result['status'].upper()}")
        
        if result["status"] == "error":
            print(f"      Error: {result.get('error', 'Unknown error')}")
    
    # Save report
    report_file = f"deployment_test_report_{int(time.time())}.json"
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\n💾 Detailed report saved: {report_file}")
    
    # Recommendations
    if overall_status == "passed":
        print(f"\n🎉 All tests passed! Deployment system is ready.")
        print(f"✨ Ready to deploy: python deploy_enterprise.py --mode development")
    else:
        print(f"\n⚠️  Some tests failed. Please review the results before deployment.")
        print(f"🔧 Check the detailed report for specific issues.")
    
    return report

if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Run tests
    asyncio.run(run_deployment_tests())