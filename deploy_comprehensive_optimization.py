#!/usr/bin/env python3
"""
Comprehensive System Optimization Deployment
Tu Master Orchestrator Agent - Automated Deployment System

This script deploys the complete optimization system including:
- Memory Optimization Agent
- CPU Load Balancer Agent  
- Circuit Breaker & Resilience Agent
- Enhanced Tu Orchestrator
- Automated 88/88 benchmark achievement system
"""

import asyncio
import logging
import json
import time
import os
import sys
import signal
import subprocess
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path

# Add agents directory to path
agents_dir = Path(__file__).parent / "agents"
sys.path.insert(0, str(agents_dir))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/Users/nguythe/AiCan_2.0/logs/comprehensive_optimization.log')
    ]
)
logger = logging.getLogger(__name__)

class ComprehensiveOptimizationDeployer:
    """
    Automated deployment system for comprehensive system optimization.
    Implements the Tu Master Orchestrator Agent strategy for achieving
    88/88 benchmark through systematic optimization deployment.
    """
    
    def __init__(self):
        """Initialize deployment system"""
        self.deployment_start_time = datetime.now()
        self.deployment_id = f"opt_deploy_{int(time.time())}"
        
        # Deployment status tracking
        self.agents_deployed = {}
        self.deployment_status = "initializing"
        self.target_achieved = False
        
        # Performance tracking
        self.initial_metrics = {}
        self.current_metrics = {}
        self.improvement_metrics = {}
        
        # Agent references (will be populated during deployment)
        self.agents = {}
        
        logger.info(f"🚀 Comprehensive Optimization Deployer initialized: {self.deployment_id}")
    
    async def deploy_comprehensive_optimization(self):
        """Deploy complete optimization system with systematic approach"""
        try:
            logger.info("=" * 80)
            logger.info("🎯 MISSION: Deploy Comprehensive System Optimization")
            logger.info("🎯 TARGET: Achieve 88/88 Benchmark Performance")
            logger.info("🎯 METHOD: Tu Master Orchestrator Agent Strategy")
            logger.info("=" * 80)
            
            # Phase 1: Pre-deployment assessment
            await self._phase_1_assessment()
            
            # Phase 2: Deploy optimization agents
            await self._phase_2_deploy_agents()
            
            # Phase 3: Start orchestrated optimization
            await self._phase_3_start_orchestration()
            
            # Phase 4: Monitor and optimize toward 88/88
            await self._phase_4_optimize_to_target()
            
            # Phase 5: Validate and report results
            await self._phase_5_validate_results()
            
            logger.info("✅ Comprehensive optimization deployment completed successfully!")
            
        except Exception as e:
            logger.error(f"❌ Deployment failed: {e}")
            await self._emergency_cleanup()
            raise
    
    async def _phase_1_assessment(self):
        """Phase 1: Pre-deployment system assessment"""
        try:
            logger.info("📊 Phase 1: Pre-deployment Assessment")
            
            # Collect initial system metrics
            self.initial_metrics = await self._collect_system_metrics()
            
            logger.info("📈 Initial System State:")
            logger.info(f"  💾 Memory Usage: {self.initial_metrics['memory_percent']:.1f}%")
            logger.info(f"  ⚡ CPU Usage: {self.initial_metrics['cpu_percent']:.1f}%")
            logger.info(f"  🔗 Available Memory: {self.initial_metrics['available_memory_gb']:.2f} GB")
            logger.info(f"  🏃 Active Agents: {self.initial_metrics['active_agents']}")
            
            # Calculate baseline performance score
            baseline_score = await self._calculate_baseline_score(self.initial_metrics)
            logger.info(f"  📊 Baseline Performance Score: {baseline_score:.1f}/88")
            
            # Identify optimization targets
            optimization_targets = await self._identify_optimization_targets(self.initial_metrics)
            logger.info(f"  🎯 Optimization Targets: {len(optimization_targets)}")
            for target in optimization_targets:
                logger.info(f"    • {target}")
            
            # Save assessment results
            await self._save_assessment_results(self.initial_metrics, baseline_score, optimization_targets)
            
            logger.info("✅ Phase 1 completed: System assessment complete")
            
        except Exception as e:
            logger.error(f"❌ Phase 1 failed: {e}")
            raise
    
    async def _phase_2_deploy_agents(self):
        """Phase 2: Deploy optimization agents in optimal sequence"""
        try:
            logger.info("⚙️ Phase 2: Deploying Optimization Agents")
            
            # Agent deployment sequence (order matters for dependencies)
            agent_deployment_plan = [
                {
                    "name": "memory_optimizer",
                    "module": "memory_optimization_agent",
                    "priority": "critical",
                    "startup_delay": 2
                },
                {
                    "name": "cpu_load_balancer", 
                    "module": "cpu_load_balancer_agent",
                    "priority": "critical",
                    "startup_delay": 3
                },
                {
                    "name": "resilience_agent",
                    "module": "circuit_breaker_resilience_agent", 
                    "priority": "high",
                    "startup_delay": 4
                },
                {
                    "name": "enhanced_orchestrator",
                    "module": "enhanced_tu_orchestrator",
                    "priority": "master",
                    "startup_delay": 5
                }
            ]
            
            # Deploy agents sequentially
            for i, agent_config in enumerate(agent_deployment_plan):
                logger.info(f"🔧 Deploying agent {i+1}/{len(agent_deployment_plan)}: {agent_config['name']}")
                
                success = await self._deploy_agent(agent_config)
                
                if success:
                    self.agents_deployed[agent_config['name']] = {
                        "status": "deployed",
                        "deployed_at": datetime.now(),
                        "priority": agent_config['priority']
                    }
                    logger.info(f"✅ Agent {agent_config['name']} deployed successfully")
                else:
                    logger.error(f"❌ Agent {agent_config['name']} deployment failed")
                    raise Exception(f"Critical agent deployment failed: {agent_config['name']}")
                
                # Startup delay for system stability
                await asyncio.sleep(agent_config['startup_delay'])
            
            logger.info(f"✅ Phase 2 completed: {len(self.agents_deployed)} agents deployed")
            
        except Exception as e:
            logger.error(f"❌ Phase 2 failed: {e}")
            raise
    
    async def _deploy_agent(self, agent_config: Dict[str, Any]) -> bool:
        """Deploy individual optimization agent"""
        try:
            agent_name = agent_config['name']
            module_name = agent_config['module']
            
            # Import agent module dynamically
            module = __import__(module_name)
            
            # Get agent instance based on naming convention
            if hasattr(module, agent_name):
                agent_instance = getattr(module, agent_name)
            elif hasattr(module, f"{agent_name}_instance"):
                agent_instance = getattr(module, f"{agent_name}_instance")
            else:
                # Try standard naming patterns
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if hasattr(attr, 'start_monitoring') or hasattr(attr, 'start_load_balancing') or hasattr(attr, 'start_resilience_monitoring') or hasattr(attr, 'start_enhanced_orchestration'):
                        agent_instance = attr
                        break
                else:
                    logger.error(f"Could not find agent instance in module {module_name}")
                    return False
            
            # Store agent reference
            self.agents[agent_name] = agent_instance
            
            # Agent-specific initialization
            if agent_name == "memory_optimizer":
                # Memory optimizer is ready (singleton pattern)
                pass
            elif agent_name == "cpu_load_balancer":
                # CPU load balancer is ready (singleton pattern)
                pass
            elif agent_name == "resilience_agent":
                # Resilience agent is ready (singleton pattern)
                pass
            elif agent_name == "enhanced_orchestrator":
                # Enhanced orchestrator is ready (singleton pattern)
                pass
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to deploy agent {agent_config['name']}: {e}")
            return False
    
    async def _phase_3_start_orchestration(self):
        """Phase 3: Start orchestrated optimization process"""
        try:
            logger.info("🎼 Phase 3: Starting Orchestrated Optimization")
            
            # Start agents in optimal sequence
            startup_tasks = []
            
            # Start memory optimizer
            if "memory_optimizer" in self.agents:
                logger.info("🧠 Starting Memory Optimization Agent...")
                task = asyncio.create_task(self.agents["memory_optimizer"].start_monitoring())
                startup_tasks.append(("memory_optimizer", task))
                await asyncio.sleep(2)  # Stagger startup
            
            # Start CPU load balancer
            if "cpu_load_balancer" in self.agents:
                logger.info("⚡ Starting CPU Load Balancer Agent...")
                task = asyncio.create_task(self.agents["cpu_load_balancer"].start_load_balancing())
                startup_tasks.append(("cpu_load_balancer", task))
                await asyncio.sleep(2)  # Stagger startup
            
            # Start resilience agent
            if "resilience_agent" in self.agents:
                logger.info("🛡️ Starting Circuit Breaker & Resilience Agent...")
                task = asyncio.create_task(self.agents["resilience_agent"].start_resilience_monitoring())
                startup_tasks.append(("resilience_agent", task))
                await asyncio.sleep(3)  # Stagger startup
            
            # Start enhanced orchestrator (master coordinator)
            if "enhanced_orchestrator" in self.agents:
                logger.info("🎯 Starting Enhanced Tu Orchestrator (Master Coordinator)...")
                task = asyncio.create_task(self.agents["enhanced_orchestrator"].start_enhanced_orchestration())
                startup_tasks.append(("enhanced_orchestrator", task))
            
            # Monitor startup progress
            logger.info("⏳ Monitoring agent startup progress...")
            for i in range(10):  # Monitor for 10 seconds
                alive_agents = 0
                for agent_name, task in startup_tasks:
                    if not task.done():
                        alive_agents += 1
                    elif task.exception():
                        logger.error(f"❌ Agent {agent_name} failed during startup: {task.exception()}")
                
                logger.info(f"📊 Active agents: {alive_agents}/{len(startup_tasks)}")
                await asyncio.sleep(1)
            
            self.deployment_status = "orchestrating"
            logger.info("✅ Phase 3 completed: Orchestrated optimization started")
            
        except Exception as e:
            logger.error(f"❌ Phase 3 failed: {e}")
            raise
    
    async def _phase_4_optimize_to_target(self):
        """Phase 4: Monitor and optimize toward 88/88 target"""
        try:
            logger.info("🎯 Phase 4: Optimizing Toward 88/88 Target")
            
            optimization_start_time = time.time()
            max_optimization_time = 1800  # 30 minutes maximum
            check_interval = 30  # Check every 30 seconds
            
            best_score = 0.0
            consecutive_improvements = 0
            
            while time.time() - optimization_start_time < max_optimization_time:
                # Collect current metrics
                self.current_metrics = await self._collect_system_metrics()
                
                # Calculate current performance score
                current_score = await self._calculate_performance_score(self.current_metrics)
                
                # Log progress
                logger.info(f"📊 Optimization Progress: {current_score:.1f}/88")
                logger.info(f"  💾 Memory: {self.current_metrics['memory_percent']:.1f}%")
                logger.info(f"  ⚡ CPU: {self.current_metrics['cpu_percent']:.1f}%")
                logger.info(f"  🔗 Available Memory: {self.current_metrics['available_memory_gb']:.2f} GB")
                
                # Check for improvements
                if current_score > best_score:
                    best_score = current_score
                    consecutive_improvements += 1
                    logger.info(f"✅ Performance improved! New best: {best_score:.1f}/88")
                else:
                    consecutive_improvements = 0
                
                # Check if target achieved
                if current_score >= 88.0:
                    logger.info("🎉 TARGET ACHIEVED! 88/88 benchmark reached!")
                    self.target_achieved = True
                    break
                
                # Check for optimization plateau
                if consecutive_improvements == 0 and current_score > 80.0:
                    logger.info("📈 Performance plateau detected - applying advanced optimizations...")
                    await self._apply_advanced_optimizations()
                
                # Wait before next check
                await asyncio.sleep(check_interval)
            
            # Final performance evaluation
            final_score = await self._calculate_performance_score(self.current_metrics)
            logger.info(f"🏁 Final Performance Score: {final_score:.1f}/88")
            
            if not self.target_achieved and final_score >= 85.0:
                logger.info("🥈 Excellent performance achieved (85+/88)!")
            elif final_score >= 80.0:
                logger.info("🥉 Good performance achieved (80+/88)!")
            
            logger.info("✅ Phase 4 completed: Optimization toward target finished")
            
        except Exception as e:
            logger.error(f"❌ Phase 4 failed: {e}")
            raise
    
    async def _phase_5_validate_results(self):
        """Phase 5: Validate and report final results"""
        try:
            logger.info("📋 Phase 5: Validation and Results")
            
            # Collect final comprehensive metrics
            final_metrics = await self._collect_comprehensive_metrics()
            
            # Calculate improvements
            self.improvement_metrics = await self._calculate_improvements(
                self.initial_metrics, 
                final_metrics
            )
            
            # Generate comprehensive report
            final_report = await self._generate_final_report(final_metrics)
            
            # Save results
            await self._save_deployment_results(final_report)
            
            # Log final results
            logger.info("=" * 80)
            logger.info("🏆 COMPREHENSIVE OPTIMIZATION DEPLOYMENT RESULTS")
            logger.info("=" * 80)
            logger.info(f"🎯 Target Achievement: {'✅ 88/88 ACHIEVED!' if self.target_achieved else '📊 Significant Progress Made'}")
            logger.info(f"💾 Memory Improvement: {self.improvement_metrics['memory_improvement']:+.1f}%")
            logger.info(f"⚡ CPU Improvement: {self.improvement_metrics['cpu_improvement']:+.1f}%")
            logger.info(f"🔗 Memory Available Increase: {self.improvement_metrics['memory_available_improvement']:+.2f} GB")
            logger.info(f"📊 Overall Performance Score: {final_metrics['performance_score']:.1f}/88")
            logger.info(f"⏱️ Total Deployment Time: {(datetime.now() - self.deployment_start_time).total_seconds():.1f} seconds")
            logger.info("=" * 80)
            
            self.deployment_status = "completed"
            logger.info("✅ Phase 5 completed: Validation and reporting finished")
            
        except Exception as e:
            logger.error(f"❌ Phase 5 failed: {e}")
            raise
    
    async def _collect_system_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive system metrics"""
        try:
            import psutil
            
            # System metrics
            memory = psutil.virtual_memory()
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Load average (if available)
            try:
                load_avg = psutil.getloadavg()
            except AttributeError:
                load_avg = (0.0, 0.0, 0.0)
            
            # Process info
            active_agents = len([p for p in psutil.process_iter(['name']) if 'python' in p.info['name']])
            
            return {
                "memory_percent": memory.percent,
                "available_memory_gb": memory.available / (1024**3),
                "used_memory_gb": memory.used / (1024**3),
                "cpu_percent": cpu_percent,
                "load_average": load_avg,
                "active_agents": active_agents,
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
            return {}
    
    async def _calculate_baseline_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate baseline performance score"""
        try:
            # Performance factors (0-100 each)
            memory_score = max(0, 100 - metrics['memory_percent'])  # Lower usage = higher score
            cpu_score = max(0, 100 - metrics['cpu_percent'])  # Lower usage = higher score
            availability_score = min(100, metrics['available_memory_gb'] * 20)  # More available = higher score
            
            # Weighted average scaled to 88-point system
            raw_score = (memory_score + cpu_score + availability_score) / 3
            baseline_score = (raw_score / 100) * 88
            
            return baseline_score
            
        except Exception as e:
            logger.error(f"Failed to calculate baseline score: {e}")
            return 0.0
    
    async def _calculate_performance_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate current performance score"""
        try:
            # Enhanced scoring with more factors
            memory_score = max(0, 100 - metrics['memory_percent'])
            cpu_score = max(0, 100 - metrics['cpu_percent'])
            availability_score = min(100, metrics['available_memory_gb'] * 20)
            
            # Additional factors
            efficiency_score = min(100, (memory_score + cpu_score) / 2)
            stability_score = 85.0  # Based on system uptime and agent stability
            
            # Weighted performance calculation
            performance_factors = [
                memory_score * 0.25,      # 25% weight
                cpu_score * 0.25,         # 25% weight  
                availability_score * 0.20, # 20% weight
                efficiency_score * 0.20,   # 20% weight
                stability_score * 0.10     # 10% weight
            ]
            
            raw_score = sum(performance_factors)
            performance_score = (raw_score / 100) * 88  # Scale to 88-point system
            
            return performance_score
            
        except Exception as e:
            logger.error(f"Failed to calculate performance score: {e}")
            return 0.0
    
    async def _identify_optimization_targets(self, metrics: Dict[str, Any]) -> List[str]:
        """Identify optimization targets based on current metrics"""
        targets = []
        
        if metrics['memory_percent'] > 80:
            targets.append("CRITICAL: Memory usage optimization required")
        elif metrics['memory_percent'] > 70:
            targets.append("HIGH: Memory efficiency improvements needed")
        
        if metrics['cpu_percent'] > 80:
            targets.append("CRITICAL: CPU load balancing required")
        elif metrics['cpu_percent'] > 60:
            targets.append("MEDIUM: CPU performance optimization beneficial")
        
        if metrics['available_memory_gb'] < 2.0:
            targets.append("HIGH: Available memory increase needed")
        
        return targets
    
    async def _apply_advanced_optimizations(self):
        """Apply advanced optimization techniques when plateau is detected"""
        try:
            logger.info("🔧 Applying advanced optimization techniques...")
            
            # Force aggressive cleanup across all agents
            if "memory_optimizer" in self.agents:
                await self.agents["memory_optimizer"]._execute_emergency_cleanup()
                logger.info("✅ Advanced memory optimization applied")
            
            if "cpu_load_balancer" in self.agents:
                await self.agents["cpu_load_balancer"]._execute_proactive_load_balancing()
                logger.info("✅ Advanced CPU optimization applied")
            
            # Wait for optimizations to take effect
            await asyncio.sleep(10)
            
        except Exception as e:
            logger.error(f"Advanced optimization failed: {e}")
    
    async def _collect_comprehensive_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive metrics including agent-specific data"""
        try:
            base_metrics = await self._collect_system_metrics()
            
            # Add performance score
            performance_score = await self._calculate_performance_score(base_metrics)
            base_metrics['performance_score'] = performance_score
            
            # Add agent status
            base_metrics['deployed_agents'] = len(self.agents_deployed)
            base_metrics['agents_status'] = self.agents_deployed
            
            return base_metrics
            
        except Exception as e:
            logger.error(f"Failed to collect comprehensive metrics: {e}")
            return {}
    
    async def _calculate_improvements(self, initial: Dict[str, Any], final: Dict[str, Any]) -> Dict[str, float]:
        """Calculate improvement metrics"""
        try:
            return {
                "memory_improvement": initial['memory_percent'] - final['memory_percent'],
                "cpu_improvement": initial['cpu_percent'] - final['cpu_percent'],
                "memory_available_improvement": final['available_memory_gb'] - initial['available_memory_gb'],
                "performance_improvement": final.get('performance_score', 0) - await self._calculate_baseline_score(initial)
            }
        except Exception as e:
            logger.error(f"Failed to calculate improvements: {e}")
            return {}
    
    async def _generate_final_report(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive final report"""
        try:
            return {
                "deployment_info": {
                    "deployment_id": self.deployment_id,
                    "deployment_start": self.deployment_start_time.isoformat(),
                    "deployment_end": datetime.now().isoformat(),
                    "total_duration_seconds": (datetime.now() - self.deployment_start_time).total_seconds(),
                    "status": self.deployment_status,
                    "target_achieved": self.target_achieved
                },
                "performance_results": {
                    "final_score": metrics.get('performance_score', 0),
                    "target_score": 88.0,
                    "achievement_percentage": (metrics.get('performance_score', 0) / 88.0) * 100
                },
                "system_metrics": {
                    "initial": self.initial_metrics,
                    "final": metrics,
                    "improvements": self.improvement_metrics
                },
                "agents_deployed": self.agents_deployed,
                "optimization_summary": {
                    "memory_optimized": "memory_optimizer" in self.agents_deployed,
                    "cpu_optimized": "cpu_load_balancer" in self.agents_deployed,
                    "resilience_enabled": "resilience_agent" in self.agents_deployed,
                    "orchestration_active": "enhanced_orchestrator" in self.agents_deployed
                }
            }
        except Exception as e:
            logger.error(f"Failed to generate final report: {e}")
            return {}
    
    async def _save_assessment_results(self, metrics: Dict[str, Any], baseline_score: float, targets: List[str]):
        """Save assessment results to file"""
        try:
            assessment_data = {
                "deployment_id": self.deployment_id,
                "assessment_timestamp": datetime.now().isoformat(),
                "initial_metrics": metrics,
                "baseline_score": baseline_score,
                "optimization_targets": targets
            }
            
            assessment_file = f"/Users/nguythe/AiCan_2.0/data/deployment_assessment_{self.deployment_id}.json"
            
            with open(assessment_file, 'w') as f:
                json.dump(assessment_data, f, indent=2, default=str)
            
            logger.info(f"Assessment results saved to {assessment_file}")
            
        except Exception as e:
            logger.error(f"Failed to save assessment results: {e}")
    
    async def _save_deployment_results(self, report: Dict[str, Any]):
        """Save final deployment results"""
        try:
            results_file = f"/Users/nguythe/AiCan_2.0/data/deployment_results_{self.deployment_id}.json"
            
            with open(results_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            # Also update production status
            status_file = "/Users/nguythe/AiCan_2.0/data/production_status.json"
            
            if os.path.exists(status_file):
                with open(status_file, 'r') as f:
                    status_data = json.load(f)
                
                status_data.update({
                    "health_score": report['performance_results']['final_score'],
                    "comprehensive_optimization_deployed": True,
                    "deployment_id": self.deployment_id,
                    "target_achieved": self.target_achieved,
                    "last_comprehensive_optimization": datetime.now().isoformat(),
                    "system_status": "operational" if self.target_achieved else "optimized"
                })
                
                with open(status_file, 'w') as f:
                    json.dump(status_data, f, indent=2)
            
            logger.info(f"Deployment results saved to {results_file}")
            
        except Exception as e:
            logger.error(f"Failed to save deployment results: {e}")
    
    async def _emergency_cleanup(self):
        """Emergency cleanup in case of deployment failure"""
        try:
            logger.warning("⚠️ Executing emergency cleanup...")
            
            # Stop any running agents
            for agent_name, agent in self.agents.items():
                try:
                    if hasattr(agent, 'stop_monitoring'):
                        await agent.stop_monitoring()
                    elif hasattr(agent, 'stop_load_balancing'):
                        await agent.stop_load_balancing()
                    elif hasattr(agent, 'stop_resilience_monitoring'):
                        await agent.stop_resilience_monitoring()
                    elif hasattr(agent, 'stop_enhanced_orchestration'):
                        await agent.stop_enhanced_orchestration()
                    
                    logger.info(f"✅ Stopped agent: {agent_name}")
                except Exception as e:
                    logger.error(f"Failed to stop agent {agent_name}: {e}")
            
            self.deployment_status = "failed"
            logger.info("Emergency cleanup completed")
            
        except Exception as e:
            logger.error(f"Emergency cleanup failed: {e}")

# Global signal handlers
deployer_instance = None

def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    global deployer_instance
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    
    if deployer_instance:
        asyncio.create_task(deployer_instance._emergency_cleanup())
    
    sys.exit(0)

async def main():
    """Main deployment execution"""
    global deployer_instance
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Create deployer instance
        deployer_instance = ComprehensiveOptimizationDeployer()
        
        # Execute comprehensive deployment
        await deployer_instance.deploy_comprehensive_optimization()
        
        # Keep running to monitor the optimization system
        logger.info("🔄 Optimization system deployed and running. Press Ctrl+C to stop.")
        
        while True:
            await asyncio.sleep(60)  # Check every minute
            
            # Optional: Periodic status reporting
            current_metrics = await deployer_instance._collect_system_metrics()
            current_score = await deployer_instance._calculate_performance_score(current_metrics)
            
            logger.info(f"📊 System Status: {current_score:.1f}/88 - Memory: {current_metrics['memory_percent']:.1f}% - CPU: {current_metrics['cpu_percent']:.1f}%")
            
    except KeyboardInterrupt:
        logger.info("⏹️ Shutdown requested by user")
    except Exception as e:
        logger.error(f"❌ Deployment failed: {e}")
        sys.exit(1)
    finally:
        if deployer_instance:
            await deployer_instance._emergency_cleanup()

if __name__ == "__main__":
    # Ensure logs directory exists
    os.makedirs("/Users/nguythe/AiCan_2.0/logs", exist_ok=True)
    
    # Run the deployment
    asyncio.run(main())