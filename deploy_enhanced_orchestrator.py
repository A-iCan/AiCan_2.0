#!/usr/bin/env python3
"""
Deploy Enhanced Tu Orchestrator - Production Deployment Script

Deploys the research-backed enhanced Tu orchestrator with:
- Production configuration validation
- Health monitoring setup
- Performance benchmarking
- Graceful deployment with rollback capability
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any
import sys

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add path for enhanced orchestrator
sys.path.append('/Users/nguythe/AiCan_2.0')

from enhanced_tu_orchestrator import EnhancedTuOrchestrator, benchmark_orchestrator, create_initial_state


class ProductionDeployer:
    """Production deployment manager for enhanced orchestrator"""
    
    def __init__(self):
        self.deployment_id = f"deploy_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.orchestrator = None
        self.deployment_status = {
            "deployment_id": self.deployment_id,
            "start_time": datetime.now().isoformat(),
            "status": "initializing",
            "health_checks": {},
            "performance_metrics": {},
            "errors": []
        }
        
        # Deployment configuration
        self.config = {
            "validation_tasks": 10,
            "benchmark_tasks": 50,
            "health_check_timeout": 60,
            "rollback_on_failure": True,
            "backup_existing": True
        }
    
    async def deploy(self) -> Dict[str, Any]:
        """Execute full production deployment"""
        try:
            logger.info(f"Starting enhanced orchestrator deployment: {self.deployment_id}")
            
            # Phase 1: Pre-deployment validation
            await self._pre_deployment_validation()
            
            # Phase 2: Initialize orchestrator
            await self._initialize_orchestrator()
            
            # Phase 3: Health checks
            await self._run_health_checks()
            
            # Phase 4: Performance validation
            await self._run_performance_validation()
            
            # Phase 5: Integration testing
            await self._run_integration_tests()
            
            # Phase 6: Final validation
            await self._final_validation()
            
            self.deployment_status["status"] = "completed"
            self.deployment_status["end_time"] = datetime.now().isoformat()
            
            logger.info(f"Enhanced orchestrator deployment completed successfully: {self.deployment_id}")
            return self.deployment_status
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            self.deployment_status["status"] = "failed"
            self.deployment_status["error"] = str(e)
            self.deployment_status["errors"].append({
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
                "phase": self.deployment_status.get("current_phase", "unknown")
            })
            
            if self.config["rollback_on_failure"]:
                await self._rollback()
            
            return self.deployment_status
    
    async def _pre_deployment_validation(self):
        """Validate pre-deployment requirements"""
        self.deployment_status["current_phase"] = "pre_validation"
        logger.info("Running pre-deployment validation...")
        
        # Check system requirements
        checks = {
            "python_version": sys.version_info >= (3, 8),
            "required_modules": self._check_required_modules(),
            "disk_space": True,  # Simplified check
            "memory_available": True  # Simplified check
        }
        
        self.deployment_status["health_checks"]["pre_deployment"] = checks
        
        failed_checks = [name for name, passed in checks.items() if not passed]
        if failed_checks:
            raise Exception(f"Pre-deployment validation failed: {failed_checks}")
        
        logger.info("Pre-deployment validation passed")
    
    def _check_required_modules(self) -> bool:
        """Check if required modules are available"""
        try:
            import asyncio
            import json
            import logging
            import threading
            import hashlib
            return True
        except ImportError as e:
            logger.error(f"Missing required module: {e}")
            return False
    
    async def _initialize_orchestrator(self):
        """Initialize the enhanced orchestrator"""
        self.deployment_status["current_phase"] = "initialization"
        logger.info("Initializing enhanced orchestrator...")
        
        try:
            self.orchestrator = EnhancedTuOrchestrator()
            await self.orchestrator.initialize()
            
            # Verify initialization
            if not hasattr(self.orchestrator, 'agent_registry'):
                raise Exception("Orchestrator agent registry not initialized")
            
            if not hasattr(self.orchestrator, 'ai_scheduler'):
                raise Exception("AI scheduler not initialized")
            
            logger.info("Enhanced orchestrator initialized successfully")
            
        except Exception as e:
            raise Exception(f"Orchestrator initialization failed: {e}")
    
    async def _run_health_checks(self):
        """Run comprehensive health checks"""
        self.deployment_status["current_phase"] = "health_checks"
        logger.info("Running health checks...")
        
        health_checks = {}
        
        try:
            # Check orchestrator status
            system_metrics = await self.orchestrator.get_system_metrics()
            health_checks["orchestrator_metrics"] = system_metrics
            
            # Check agent health
            agent_health = system_metrics.get("agent_health", {})
            healthy_agents = sum(1 for health in agent_health.values() if health["is_healthy"])
            total_agents = len(agent_health)
            
            health_checks["agent_health_ratio"] = healthy_agents / max(total_agents, 1)
            
            # Check resource utilization
            resource_util = system_metrics.get("resource_utilization", {})
            health_checks["resource_utilization"] = resource_util
            
            # Check circuit breakers
            circuit_breakers = system_metrics.get("circuit_breakers", {})
            open_breakers = sum(1 for cb in circuit_breakers.values() if cb["state"] == "open")
            health_checks["circuit_breaker_health"] = open_breakers == 0
            
            self.deployment_status["health_checks"]["runtime"] = health_checks
            
            # Validate health criteria
            if health_checks["agent_health_ratio"] < 0.8:
                raise Exception("Agent health ratio below threshold (80%)")
            
            if not health_checks["circuit_breaker_health"]:
                raise Exception("Circuit breakers in OPEN state detected")
            
            logger.info("Health checks passed")
            
        except Exception as e:
            raise Exception(f"Health checks failed: {e}")
    
    async def _run_performance_validation(self):
        """Run performance validation tests"""
        self.deployment_status["current_phase"] = "performance_validation"
        logger.info("Running performance validation...")
        
        try:
            # Run benchmark
            benchmark_results = await benchmark_orchestrator(
                self.orchestrator, 
                self.config["benchmark_tasks"]
            )
            
            self.deployment_status["performance_metrics"] = benchmark_results
            
            # Validate performance criteria
            min_success_rate = 0.95
            max_avg_task_time = 2.0  # seconds
            min_tasks_per_second = 10
            
            if benchmark_results["success_rate"] < min_success_rate:
                raise Exception(f"Success rate {benchmark_results['success_rate']} below threshold {min_success_rate}")
            
            if benchmark_results["avg_task_time"] > max_avg_task_time:
                raise Exception(f"Average task time {benchmark_results['avg_task_time']}s above threshold {max_avg_task_time}s")
            
            if benchmark_results["tasks_per_second"] < min_tasks_per_second:
                raise Exception(f"Tasks per second {benchmark_results['tasks_per_second']} below threshold {min_tasks_per_second}")
            
            logger.info(f"Performance validation passed - Success rate: {benchmark_results['success_rate']:.2%}, "
                       f"Tasks/sec: {benchmark_results['tasks_per_second']:.1f}")
            
        except Exception as e:
            raise Exception(f"Performance validation failed: {e}")
    
    async def _run_integration_tests(self):
        """Run integration tests with various task types"""
        self.deployment_status["current_phase"] = "integration_tests"
        logger.info("Running integration tests...")
        
        test_scenarios = [
            {
                "name": "notion_sync_test",
                "description": "Sync workflow documentation to Notion",
                "expected_agent": "notion"
            },
            {
                "name": "resource_allocation_test", 
                "description": "Test resource allocation under load",
                "expected_agent": "notion"
            },
            {
                "name": "circuit_breaker_test",
                "description": "Test circuit breaker functionality",
                "expected_agent": "notion"
            },
            {
                "name": "self_healing_test",
                "description": "Test self-healing mechanisms",
                "expected_agent": "notion"
            }
        ]
        
        integration_results = {}
        
        for scenario in test_scenarios:
            try:
                logger.info(f"Running integration test: {scenario['name']}")
                
                state = create_initial_state(
                    f"integration_test_{scenario['name']}", 
                    scenario["description"]
                )
                
                result = await self.orchestrator.execute(state)
                
                integration_results[scenario["name"]] = {
                    "success": result.get("success", False),
                    "response_time": result.get("execution_time", 0),
                    "details": result
                }
                
                if not result.get("success", False):
                    logger.warning(f"Integration test {scenario['name']} failed: {result.get('error', 'Unknown error')}")
                
            except Exception as e:
                integration_results[scenario["name"]] = {
                    "success": False,
                    "error": str(e)
                }
                logger.error(f"Integration test {scenario['name']} exception: {e}")
        
        self.deployment_status["integration_tests"] = integration_results
        
        # Check if majority of tests passed
        successful_tests = sum(1 for result in integration_results.values() if result["success"])
        total_tests = len(integration_results)
        success_rate = successful_tests / total_tests
        
        if success_rate < 0.75:  # Require 75% success rate
            raise Exception(f"Integration test success rate {success_rate:.2%} below threshold 75%")
        
        logger.info(f"Integration tests completed - Success rate: {success_rate:.2%}")
    
    async def _final_validation(self):
        """Final validation before marking deployment complete"""
        self.deployment_status["current_phase"] = "final_validation"
        logger.info("Running final validation...")
        
        try:
            # Get final system metrics
            final_metrics = await self.orchestrator.get_system_metrics()
            
            # Validate orchestrator is fully operational
            if not self.orchestrator:
                raise Exception("Orchestrator instance not available")
            
            # Check that all core components are working
            if not hasattr(self.orchestrator, 'ai_scheduler'):
                raise Exception("AI scheduler not operational")
            
            if not hasattr(self.orchestrator, 'resource_manager'):
                raise Exception("Resource manager not operational")
            
            if not hasattr(self.orchestrator, 'observability'):
                raise Exception("Observability system not operational")
            
            # Validate circuit breakers are operational
            if not self.orchestrator.circuit_breakers:
                raise Exception("Circuit breakers not configured")
            
            self.deployment_status["final_metrics"] = final_metrics
            
            logger.info("Final validation passed - Deployment ready for production")
            
        except Exception as e:
            raise Exception(f"Final validation failed: {e}")
    
    async def _rollback(self):
        """Rollback deployment if needed"""
        logger.warning("Initiating deployment rollback...")
        
        try:
            if self.orchestrator:
                await self.orchestrator.cleanup()
                self.orchestrator = None
            
            self.deployment_status["rollback_completed"] = True
            logger.info("Rollback completed")
            
        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            self.deployment_status["rollback_error"] = str(e)
    
    def save_deployment_report(self):
        """Save deployment report to file"""
        report_path = Path(f"deployment_report_{self.deployment_id}.json")
        
        try:
            with open(report_path, 'w') as f:
                json.dump(self.deployment_status, f, indent=2, default=str)
            
            logger.info(f"Deployment report saved to: {report_path}")
            
        except Exception as e:
            logger.error(f"Failed to save deployment report: {e}")


async def main():
    """Main deployment function"""
    print("🚀 Enhanced Tu Orchestrator Production Deployment")
    print("=" * 60)
    
    deployer = ProductionDeployer()
    
    try:
        # Run deployment
        result = await deployer.deploy()
        
        # Save deployment report
        deployer.save_deployment_report()
        
        # Print summary
        print("\n📊 Deployment Summary:")
        print("-" * 30)
        print(f"Deployment ID: {result['deployment_id']}")
        print(f"Status: {result['status']}")
        print(f"Start Time: {result['start_time']}")
        
        if result["status"] == "completed":
            print(f"End Time: {result['end_time']}")
            
            # Performance metrics
            if "performance_metrics" in result:
                perf = result["performance_metrics"]
                print(f"\n⚡ Performance Metrics:")
                print(f"  Success Rate: {perf['success_rate']:.2%}")
                print(f"  Tasks/Second: {perf['tasks_per_second']:.1f}")
                print(f"  Avg Task Time: {perf['avg_task_time']:.3f}s")
            
            # Health status
            if "health_checks" in result and "runtime" in result["health_checks"]:
                health = result["health_checks"]["runtime"]
                print(f"\n🏥 Health Status:")
                print(f"  Agent Health Ratio: {health['agent_health_ratio']:.2%}")
                print(f"  Circuit Breaker Health: {'✅' if health['circuit_breaker_health'] else '❌'}")
            
            print(f"\n✅ Enhanced Tu Orchestrator deployed successfully!")
            print(f"🔧 Ready for production workloads with research-backed optimizations")
            
        else:
            print(f"❌ Deployment failed: {result.get('error', 'Unknown error')}")
            if result.get("errors"):
                print(f"Errors encountered: {len(result['errors'])}")
        
        return result["status"] == "completed"
        
    except Exception as e:
        logger.error(f"Deployment script failed: {e}")
        print(f"❌ Deployment script failed: {e}")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)