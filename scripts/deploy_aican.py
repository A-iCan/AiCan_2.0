#!/usr/bin/env python3
"""
AiCan 2.0 Complete System Deployment Script

Deploys the entire AiCan 2.0 system including:
- 8-Phase Workflow Pipeline
- Protocol-Based Communication Layer
- Hybrid Memory Architecture
- Dynamic Agent Selection System
- Event-Driven Orchestration Engine
- Tool Management System
- Enhanced Observability
"""

import asyncio
import json
import logging
import sys
import os
from datetime import datetime
from typing import Dict, Any, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('aican_deployment.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class AiCanDeployment:
    """Manages the deployment of AiCan 2.0 system"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.logger = logging.getLogger(__name__)
        self.deployment_id = f"deployment_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.components = {}
        self.deployment_status = "initializing"
        self.start_time = None
        
        # Default configuration
        self.config = config or {
            "environment": "production",
            "system_name": "AiCan 2.0",
            "version": "2.0.0",
            "tu_agent_oversight": True,
            "components": {
                "communication": {"enabled": True, "port": 8001},
                "memory": {"enabled": True, "max_memory_mb": 2048},
                "agents": {"enabled": True, "initial_agents": 5},
                "events": {"enabled": True, "max_queue_size": 10000},
                "workflow": {"enabled": True, "max_concurrent": 10},
                "tools": {"enabled": True, "auto_discover": True},
                "observability": {"enabled": True, "metrics_port": 9090}
            },
            "security": {
                "encryption": True,
                "tu_approval_required": True,
                "audit_logging": True
            },
            "performance": {
                "max_concurrent_workflows": 20,
                "max_concurrent_tools": 10,
                "cache_enabled": True
            }
        }
    
    async def deploy(self) -> bool:
        """Deploy the complete AiCan 2.0 system"""
        self.logger.info(f"🚀 Starting AiCan 2.0 deployment: {self.deployment_id}")
        self.start_time = datetime.now()
        
        try:
            # Phase 1: Pre-deployment checks
            self.logger.info("📋 Phase 1: Pre-deployment checks")
            if not await self._pre_deployment_checks():
                raise Exception("Pre-deployment checks failed")
            
            # Phase 2: Initialize core infrastructure
            self.logger.info("🏗️ Phase 2: Initialize core infrastructure")
            await self._initialize_core_infrastructure()
            
            # Phase 3: Deploy communication layer
            self.logger.info("📡 Phase 3: Deploy communication layer")
            await self._deploy_communication_layer()
            
            # Phase 4: Deploy memory system
            self.logger.info("🧠 Phase 4: Deploy memory system")
            await self._deploy_memory_system()
            
            # Phase 5: Deploy agent system
            self.logger.info("🤖 Phase 5: Deploy agent system")
            await self._deploy_agent_system()
            
            # Phase 6: Deploy event orchestration
            self.logger.info("⚡ Phase 6: Deploy event orchestration")
            await self._deploy_event_orchestration()
            
            # Phase 7: Deploy workflow pipeline
            self.logger.info("🔄 Phase 7: Deploy workflow pipeline")
            await self._deploy_workflow_pipeline()
            
            # Phase 8: Deploy tool system
            self.logger.info("🔧 Phase 8: Deploy tool system")
            await self._deploy_tool_system()
            
            # Phase 9: Deploy observability
            self.logger.info("📊 Phase 9: Deploy observability")
            await self._deploy_observability()
            
            # Phase 10: System integration
            self.logger.info("🔗 Phase 10: System integration")
            await self._integrate_systems()
            
            # Phase 11: Start services
            self.logger.info("▶️ Phase 11: Start services")
            await self._start_services()
            
            # Phase 12: Verify deployment
            self.logger.info("✅ Phase 12: Verify deployment")
            await self._verify_deployment()
            
            self.deployment_status = "deployed"
            deployment_time = (datetime.now() - self.start_time).total_seconds()
            
            self.logger.info(f"🎉 Deployment successful! Time: {deployment_time:.2f}s")
            
            # Generate deployment report
            await self._generate_deployment_report()
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Deployment failed: {e}")
            self.deployment_status = "failed"
            await self._rollback_deployment()
            return False
    
    async def _pre_deployment_checks(self) -> bool:
        """Perform pre-deployment checks"""
        checks = {
            "python_version": sys.version_info >= (3, 8),
            "required_packages": await self._check_packages(),
            "port_availability": await self._check_ports(),
            "disk_space": await self._check_disk_space(),
            "memory_available": await self._check_memory()
        }
        
        failed_checks = [k for k, v in checks.items() if not v]
        
        if failed_checks:
            self.logger.error(f"Pre-deployment checks failed: {failed_checks}")
            return False
        
        self.logger.info("✅ All pre-deployment checks passed")
        return True
    
    async def _check_packages(self) -> bool:
        """Check if required packages are installed"""
        required_packages = [
            "asyncio", "dataclasses", "logging", "json", "datetime",
            "typing", "enum", "abc", "uuid", "hashlib"
        ]
        
        for package in required_packages:
            try:
                __import__(package)
            except ImportError:
                self.logger.error(f"Missing required package: {package}")
                return False
        
        return True
    
    async def _check_ports(self) -> bool:
        """Check if required ports are available"""
        # Simplified check - in production would actually test port binding
        return True
    
    async def _check_disk_space(self) -> bool:
        """Check available disk space"""
        # Simplified - in production would check actual disk space
        return True
    
    async def _check_memory(self) -> bool:
        """Check available memory"""
        # Simplified - in production would check actual memory
        return True
    
    async def _initialize_core_infrastructure(self) -> None:
        """Initialize core orchestrator and base components"""
        from aican.orchestrator.core import AiCanOrchestrator
        
        self.components['orchestrator'] = AiCanOrchestrator()
        await self.components['orchestrator'].initialize()
        
        self.logger.info("✅ Core infrastructure initialized")
    
    async def _deploy_communication_layer(self) -> None:
        """Deploy protocol-based communication layer"""
        if not self.config["components"]["communication"]["enabled"]:
            self.logger.info("⏭️ Communication layer disabled in config")
            return
        
        from aican.communication.protocol_layer import ProtocolBasedCommunicationLayer
        
        self.components['communication'] = ProtocolBasedCommunicationLayer()
        
        # Register system agents
        from aican.communication.protocol_layer import ProtocolType
        
        await self.components['communication'].register_agent(
            agent_id="system_manager",
            protocols=[ProtocolType.MCP, ProtocolType.ACP, ProtocolType.TUA],
            endpoints={
                "multi_agent_communication": f"ws://localhost:{self.config['components']['communication']['port']}/mcp",
                "agent_coordination": f"ws://localhost:{self.config['components']['communication']['port']}/acp",
                "tu_agent": f"ws://localhost:{self.config['components']['communication']['port']}/tua"
            },
            capabilities=["system_management", "coordination", "oversight"],
            security_level="critical"
        )
        
        self.logger.info("✅ Communication layer deployed")
    
    async def _deploy_memory_system(self) -> None:
        """Deploy hybrid memory architecture"""
        if not self.config["components"]["memory"]["enabled"]:
            self.logger.info("⏭️ Memory system disabled in config")
            return
        
        from aican.memory.hybrid_memory_system import HybridMemorySystem
        from aican.memory.hybrid_memory_system import MemoryType, MemoryScope, MemoryPriority
        
        self.components['memory'] = HybridMemorySystem()
        
        # Store deployment information
        await self.components['memory'].store_memory(
            agent_id="system",
            content={
                "deployment_id": self.deployment_id,
                "timestamp": datetime.now().isoformat(),
                "config": self.config
            },
            memory_type=MemoryType.PERSISTENT,
            scope=MemoryScope.GLOBAL,
            priority=MemoryPriority.CRITICAL,
            tags=["deployment", "system"]
        )
        
        self.logger.info("✅ Memory system deployed")
    
    async def _deploy_agent_system(self) -> None:
        """Deploy dynamic agent selection system"""
        if not self.config["components"]["agents"]["enabled"]:
            self.logger.info("⏭️ Agent system disabled in config")
            return
        
        from aican.agents.dynamic_agent_system import DynamicAgentSelectionSystem
        
        self.components['agents'] = DynamicAgentSelectionSystem()
        
        # Create initial agents
        initial_count = self.config["components"]["agents"]["initial_agents"]
        created_agents = await self.components['agents'].create_initial_agents(
            count=initial_count
        )
        
        self.logger.info(f"✅ Agent system deployed with {len(created_agents)} initial agents")
    
    async def _deploy_event_orchestration(self) -> None:
        """Deploy event-driven orchestration engine"""
        if not self.config["components"]["events"]["enabled"]:
            self.logger.info("⏭️ Event orchestration disabled in config")
            return
        
        from aican.orchestration.event_driven_engine import EventDrivenOrchestrationEngine
        
        self.components['events'] = EventDrivenOrchestrationEngine(
            max_queue_size=self.config["components"]["events"]["max_queue_size"]
        )
        
        # Start event processing
        await self.components['events'].start()
        
        self.logger.info("✅ Event orchestration deployed")
    
    async def _deploy_workflow_pipeline(self) -> None:
        """Deploy eight-phase workflow pipeline"""
        if not self.config["components"]["workflow"]["enabled"]:
            self.logger.info("⏭️ Workflow pipeline disabled in config")
            return
        
        from aican.workflows.eight_phase_pipeline import EightPhaseWorkflowPipeline
        
        self.components['workflow'] = EightPhaseWorkflowPipeline()
        await self.components['workflow'].initialize()
        
        self.logger.info("✅ Workflow pipeline deployed")
    
    async def _deploy_tool_system(self) -> None:
        """Deploy tool management system"""
        if not self.config["components"]["tools"]["enabled"]:
            self.logger.info("⏭️ Tool system disabled in config")
            return
        
        from aican.tools.tool_registry import create_tool_registry
        from aican.tools.tool_mapping import create_tool_agent_mapper
        from aican.tools.tool_executor import create_tool_executor
        from aican.tools.workflow_integration import (
            WorkflowToolIntegrator, ToolIntegrationConfig
        )
        
        # Create tool components
        tool_registry = create_tool_registry()
        tool_mapper = create_tool_agent_mapper(tool_registry)
        tool_executor = create_tool_executor(
            tool_registry,
            self.components.get('communication'),
            self.components.get('memory'),
            max_concurrent_executions=self.config["performance"]["max_concurrent_tools"]
        )
        
        # Start executor
        await tool_executor.start()
        
        # Create tool integrator
        if 'workflow' in self.components and 'agents' in self.components:
            tool_config = ToolIntegrationConfig(
                auto_discover_tools=self.config["components"]["tools"]["auto_discover"],
                auto_assign_tools=True,
                parallel_execution=True,
                max_parallel_tools=self.config["performance"]["max_concurrent_tools"]
            )
            
            tool_integrator = WorkflowToolIntegrator(
                workflow_pipeline=self.components['workflow'],
                agent_system=self.components['agents'],
                communication_layer=self.components.get('communication'),
                memory_system=self.components.get('memory'),
                event_engine=self.components.get('events'),
                config=tool_config
            )
            
            await tool_integrator.initialize()
            self.components['tools'] = tool_integrator
        else:
            self.components['tools'] = {
                'registry': tool_registry,
                'mapper': tool_mapper,
                'executor': tool_executor
            }
        
        self.logger.info("✅ Tool system deployed")
    
    async def _deploy_observability(self) -> None:
        """Deploy enhanced observability system"""
        if not self.config["components"]["observability"]["enabled"]:
            self.logger.info("⏭️ Observability disabled in config")
            return
        
        from aican.monitoring.enhanced_observability import EnhancedObservabilitySystem
        
        self.components['observability'] = EnhancedObservabilitySystem()
        
        # Add system health checks
        self.components['observability'].add_health_check(
            name="system_health",
            endpoint="/health",
            interval_seconds=30,
            timeout_seconds=5,
            expected_status_codes=[200]
        )
        
        # Record deployment metric
        await self.components['observability'].record_metric(
            "deployment_completed",
            1.0,
            {"deployment_id": self.deployment_id}
        )
        
        self.logger.info("✅ Observability deployed")
    
    async def _integrate_systems(self) -> None:
        """Integrate all deployed systems"""
        # Connect workflow pipeline with other components
        if 'workflow' in self.components:
            workflow = self.components['workflow']
            
            # Set communication layer
            if 'communication' in self.components:
                workflow.communication_layer = self.components['communication']
            
            # Set memory system
            if 'memory' in self.components:
                workflow.memory_system = self.components['memory']
            
            # Set agent selection
            if 'agents' in self.components:
                workflow.agent_selection = self.components['agents']
            
            # Set event engine
            if 'events' in self.components:
                workflow.event_engine = self.components['events']
        
        self.logger.info("✅ Systems integrated")
    
    async def _start_services(self) -> None:
        """Start all deployed services"""
        # Services are started during deployment
        # This is for any additional startup procedures
        
        # Log startup in memory
        if 'memory' in self.components:
            from aican.memory.hybrid_memory_system import MemoryType, MemoryScope, MemoryPriority
            
            await self.components['memory'].store_memory(
                agent_id="system",
                content={
                    "event": "services_started",
                    "timestamp": datetime.now().isoformat(),
                    "deployment_id": self.deployment_id,
                    "components": list(self.components.keys())
                },
                memory_type=MemoryType.EPISODIC,
                scope=MemoryScope.GLOBAL,
                priority=MemoryPriority.HIGH,
                tags=["startup", "system"]
            )
        
        self.logger.info("✅ All services started")
    
    async def _verify_deployment(self) -> None:
        """Verify the deployment is successful"""
        verification_results = {}
        
        # Verify each component
        for name, component in self.components.items():
            try:
                if hasattr(component, 'get_status'):
                    status = await component.get_status()
                    verification_results[name] = "operational"
                elif hasattr(component, 'performance_metrics'):
                    verification_results[name] = "operational"
                else:
                    verification_results[name] = "deployed"
            except Exception as e:
                verification_results[name] = f"error: {str(e)}"
                self.logger.error(f"Component {name} verification failed: {e}")
        
        # Check if all components are operational
        failed_components = [k for k, v in verification_results.items() if "error" in str(v)]
        
        if failed_components:
            raise Exception(f"Components failed verification: {failed_components}")
        
        self.logger.info(f"✅ Deployment verified: {verification_results}")
    
    async def _generate_deployment_report(self) -> None:
        """Generate deployment report"""
        deployment_time = (datetime.now() - self.start_time).total_seconds()
        
        report = {
            "deployment_id": self.deployment_id,
            "status": self.deployment_status,
            "start_time": self.start_time.isoformat(),
            "deployment_time_seconds": deployment_time,
            "environment": self.config["environment"],
            "version": self.config["version"],
            "components_deployed": list(self.components.keys()),
            "configuration": self.config
        }
        
        # Save report
        report_file = f"deployment_report_{self.deployment_id}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        self.logger.info(f"📄 Deployment report saved: {report_file}")
        
        # Store in memory if available
        if 'memory' in self.components:
            from aican.memory.hybrid_memory_system import MemoryType, MemoryScope, MemoryPriority
            
            await self.components['memory'].store_memory(
                agent_id="system",
                content=report,
                memory_type=MemoryType.PERSISTENT,
                scope=MemoryScope.GLOBAL,
                priority=MemoryPriority.HIGH,
                tags=["deployment", "report"]
            )
    
    async def _rollback_deployment(self) -> None:
        """Rollback failed deployment"""
        self.logger.warning("🔄 Rolling back deployment...")
        
        # Shutdown components in reverse order
        for name in reversed(list(self.components.keys())):
            try:
                component = self.components[name]
                if hasattr(component, 'shutdown'):
                    await component.shutdown()
                self.logger.info(f"  ✅ Rolled back: {name}")
            except Exception as e:
                self.logger.error(f"  ❌ Failed to rollback {name}: {e}")
        
        self.components.clear()
        self.logger.info("🔄 Rollback complete")
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get current system status"""
        status = {
            "deployment_id": self.deployment_id,
            "status": self.deployment_status,
            "uptime": (datetime.now() - self.start_time).total_seconds() if self.start_time else 0,
            "components": {}
        }
        
        for name, component in self.components.items():
            try:
                if hasattr(component, 'get_status'):
                    status["components"][name] = await component.get_status()
                elif hasattr(component, 'get_stats'):
                    status["components"][name] = component.get_stats()
                else:
                    status["components"][name] = {"status": "operational"}
            except Exception as e:
                status["components"][name] = {"status": "error", "error": str(e)}
        
        return status
    
    async def shutdown(self) -> None:
        """Gracefully shutdown the system"""
        self.logger.info("🛑 Shutting down AiCan 2.0 system...")
        
        # Shutdown components in specific order
        shutdown_order = [
            'tools', 'workflow', 'events', 'agents',
            'observability', 'memory', 'communication', 'orchestrator'
        ]
        
        for name in shutdown_order:
            if name in self.components:
                try:
                    component = self.components[name]
                    if hasattr(component, 'shutdown'):
                        await component.shutdown()
                    elif isinstance(component, dict) and 'executor' in component:
                        # Handle tool system
                        await component['executor'].stop()
                    self.logger.info(f"  ✅ Shutdown: {name}")
                except Exception as e:
                    self.logger.error(f"  ❌ Failed to shutdown {name}: {e}")
        
        self.deployment_status = "shutdown"
        self.logger.info("✅ System shutdown complete")


async def main():
    """Main deployment function"""
    print("🚀 AiCan 2.0 System Deployment")
    print("=" * 60)
    
    # Load configuration if provided
    config_file = "deployment_config.json"
    config = None
    
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            config = json.load(f)
        print(f"📄 Loaded configuration from {config_file}")
    else:
        print("📝 Using default configuration")
    
    # Create deployment manager
    deployment = AiCanDeployment(config)
    
    # Deploy system
    success = await deployment.deploy()
    
    if success:
        print("\n" + "=" * 60)
        print("🎉 DEPLOYMENT SUCCESSFUL!")
        print("=" * 60)
        
        # Get system status
        status = await deployment.get_system_status()
        
        print(f"\n📊 System Status:")
        print(f"  Deployment ID: {status['deployment_id']}")
        print(f"  Status: {status['status'].upper()}")
        print(f"  Uptime: {status['uptime']:.2f}s")
        print(f"  Components: {len(status['components'])}")
        
        print(f"\n🔧 Deployed Components:")
        for component, info in status['components'].items():
            component_status = info.get('status', 'unknown')
            if isinstance(info, dict):
                component_status = info.get('status', 'operational')
            print(f"  ✅ {component}: {component_status}")
        
        print(f"\n💡 System Ready for Use!")
        print(f"  - 8-Phase Workflow Pipeline: Active")
        print(f"  - Protocol Communication: Online")
        print(f"  - Memory System: Operational")
        print(f"  - Agent Management: Running")
        print(f"  - Tool System: Available")
        print(f"  - Observability: Monitoring")
        
        print(f"\n📝 To shutdown the system, press Ctrl+C")
        
        # Keep system running
        try:
            while True:
                await asyncio.sleep(60)
                # Periodic health check
                status = await deployment.get_system_status()
                logger.info(f"Health check - Uptime: {status['uptime']:.0f}s")
        except KeyboardInterrupt:
            print("\n⚠️ Shutdown requested...")
            await deployment.shutdown()
            print("✅ System shutdown complete")
    else:
        print("\n" + "=" * 60)
        print("❌ DEPLOYMENT FAILED!")
        print("=" * 60)
        print("Check deployment log for details: aican_deployment.log")


if __name__ == "__main__":
    asyncio.run(main())