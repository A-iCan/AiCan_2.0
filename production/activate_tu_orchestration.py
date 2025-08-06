#!/usr/bin/env python3
"""
Tu Agent Orchestration Activation Script
This script activates Tu Agent as the primary orchestrator for all AiCan 2.0 agents

Chain of Command: Claude Code → Tu Agent → User
Tu Agent has full system access and approval authority for all technical operations
"""

import asyncio
import logging
import json
from pathlib import Path
import sys
from datetime import datetime

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import TuAgentSupervisor
from aican.orchestrator.core import AiCanOrchestrator
from aican.workflows.eight_phase_pipeline import EightPhaseWorkflowPipeline
from aican.agents.dynamic_agent_system import DynamicAgentSelectionSystem
from aican.memory.hybrid_memory_system import HybridMemorySystem
from aican.communication.protocol_layer import ProtocolBasedCommunicationLayer
from multi_claude_orchestrator import MultiClaudeOrchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TuOrchestrationSystem:
    """Main orchestration system with Tu Agent as primary authority"""
    
    def __init__(self):
        self.tu_agent = None
        self.orchestrator = None
        self.workflow_pipeline = None
        self.agent_system = None
        self.memory_system = None
        self.communication_layer = None
        self.multi_claude = None
        self.agents = {}
        
    async def initialize(self):
        """Initialize the complete Tu orchestration system"""
        logger.info("🚀 Initializing Tu Agent Orchestration System")
        logger.info("🔗 Chain of Command: Claude Code → Tu Agent → User")
        
        # Initialize core components
        logger.info("📦 Initializing core components...")
        
        # 1. Initialize memory system
        self.memory_system = HybridMemorySystem()
        await self.memory_system.initialize()
        logger.info("✅ Memory system initialized")
        
        # 2. Initialize communication layer
        self.communication_layer = ProtocolBasedCommunicationLayer()
        await self.communication_layer.initialize()
        logger.info("✅ Communication layer initialized")
        
        # 3. Initialize orchestrator
        self.orchestrator = AiCanOrchestrator()
        await self.orchestrator.initialize()
        logger.info("✅ Core orchestrator initialized")
        
        # 4. Initialize workflow pipeline
        self.workflow_pipeline = EightPhaseWorkflowPipeline()
        await self.workflow_pipeline.initialize()
        logger.info("✅ Workflow pipeline initialized")
        
        # 5. Initialize agent system
        self.agent_system = DynamicAgentSelectionSystem()
        await self.agent_system.initialize()
        logger.info("✅ Agent system initialized")
        
        # 6. Initialize Tu Agent Supervisor
        logger.info("👑 Initializing Tu Agent Supervisor with full system access...")
        self.tu_agent = TuAgentSupervisor()
        
        # Integrate Tu Agent with all systems
        # Note: Direct integration method removed, using inline integration
        self.tu_agent.orchestrator = self.orchestrator
        self.tu_agent.workflow_pipeline = self.workflow_pipeline
        self.tu_agent.agent_system = self.agent_system
        self.tu_agent.memory_system = self.memory_system
        self.tu_agent.communication_layer = self.communication_layer
        logger.info("✅ Tu Agent integrated with full system access")
        
        # 7. Initialize Multi-Claude orchestrator
        logger.info("🤖 Initializing Multi-Claude orchestrator...")
        self.multi_claude = MultiClaudeOrchestrator({
            "compliance_mode": "enterprise",
            "max_parallel_tasks": 10,
            "default_timeout": 300,
            "enable_audit_logging": True
        })
        logger.info("✅ Multi-Claude orchestrator initialized")
        
        # Load and register all available agents
        await self._register_all_agents()
        
        logger.info("🎉 Tu Agent Orchestration System fully initialized")
        
    async def _register_all_agents(self):
        """Register all available agents with Tu Agent supervision"""
        logger.info("📋 Registering all agents under Tu supervision...")
        
        # Agent configurations
        agent_configs = [
            {
                "name": "karaoke_agent",
                "module": "aican.agents.karaoke_agent",
                "capabilities": ["audio_processing", "lyrics_sync", "video_generation"]
            },
            {
                "name": "workflow_agent",
                "module": "aican.agents.workflow_automation_agent",
                "capabilities": ["workflow_design", "automation", "integration"]
            },
            {
                "name": "deployment_agent",
                "module": "aican.agents.deployment_orchestration_agent",
                "capabilities": ["deployment", "infrastructure", "monitoring"]
            },
            {
                "name": "code_evaluator",
                "module": "aican.agents.code_evaluator_improver",
                "capabilities": ["code_review", "improvement", "quality_assessment"]
            },
            {
                "name": "monitoring_agent",
                "module": "aican.agents.intelligent_agent_monitor",
                "capabilities": ["system_monitoring", "performance_tracking", "alerting"]
            },
            {
                "name": "safety_agent",
                "module": "aican.security.constitutional_ai",
                "capabilities": ["safety_validation", "security_checks", "compliance"]
            }
        ]
        
        for config in agent_configs:
            try:
                # Register with agent system
                agent_id = await self.agent_system.register_agent(config)
                self.agents[config["name"]] = agent_id
                logger.info(f"✅ Registered {config['name']}: {agent_id}")
                
                # Request Tu Agent approval for agent activation
                from aican.agents.tu_agent_supervisor import OperationType, ApprovalPriority
                
                approval_request = await self.tu_agent.request_approval(
                    operation_type=OperationType.WORKFLOW_EXECUTION,
                    description=f"Activate {config['name']} agent",
                    details={
                        "agent_name": config["name"],
                        "capabilities": config["capabilities"],
                        "module": config["module"]
                    },
                    requesting_agent="tu_orchestration_system",
                    priority=ApprovalPriority.HIGH
                )
                
                logger.info(f"🔄 Tu Agent approval requested for {config['name']}: {approval_request}")
                
            except Exception as e:
                logger.error(f"❌ Failed to register {config['name']}: {e}")
    
    async def activate_agent_orchestration(self):
        """Activate the complete agent orchestration system"""
        logger.info("🎯 Activating agent orchestration...")
        
        # Start Multi-Claude orchestrator
        await self.multi_claude.start(num_workers=5)
        logger.info("✅ Multi-Claude orchestrator started")
        
        # Register Claude instances
        claude_instances = [
            {
                "name": "claude-primary",
                "port": 8001,
                "max_concurrent_tasks": 5,
                "capabilities": ["general", "code_generation", "analysis"]
            },
            {
                "name": "claude-specialist",
                "port": 8002,
                "max_concurrent_tasks": 3,
                "capabilities": ["specialized", "optimization", "security"]
            },
            {
                "name": "claude-monitor",
                "port": 8003,
                "max_concurrent_tasks": 2,
                "capabilities": ["monitoring", "reporting", "alerting"]
            }
        ]
        
        for instance in claude_instances:
            instance_id = await self.multi_claude.register_claude_instance(instance)
            logger.info(f"✅ Registered Claude instance: {instance['name']} ({instance_id})")
        
        # Start workflow pipeline
        await self.workflow_pipeline.start()
        logger.info("✅ Workflow pipeline started")
        
        # Activate Tu Agent monitoring
        monitoring_task = {
            "type": "system_monitoring",
            "monitoring_type": "system_health",
            "interval": 60  # Check every minute
        }
        
        await self.tu_agent.process_task(monitoring_task)
        logger.info("✅ Tu Agent system monitoring activated")
        
        logger.info("🎉 Agent orchestration fully activated")
    
    async def demonstrate_tu_approval_workflow(self):
        """Demonstrate Tu Agent approval workflow"""
        logger.info("\n📋 Demonstrating Tu Agent Approval Workflow")
        logger.info("=" * 50)
        
        # Example 1: Code generation request
        logger.info("\n1️⃣ Code Generation Request")
        from aican.agents.tu_agent_supervisor import OperationType, ApprovalPriority
        
        code_gen_task = {
            "type": "approval_request",
            "operation_type": OperationType.CODE_GENERATION.value,
            "description": "Generate Python API endpoint for user authentication",
            "details": {
                "language": "python",
                "framework": "FastAPI",
                "security_requirements": ["JWT", "rate_limiting"]
            },
            "requesting_agent": "code_generator",
            "priority": ApprovalPriority.NORMAL.value,
            "wait_for_approval": True,
            "timeout": 10
        }
        
        result = await self.tu_agent.process_task(code_gen_task)
        logger.info(f"Result: {json.dumps(result, indent=2)}")
        
        # Example 2: Deployment operation
        logger.info("\n2️⃣ Deployment Operation Request")
        
        deployment_task = {
            "type": "approval_request",
            "operation_type": OperationType.DEPLOYMENT_OPERATION.value,
            "description": "Deploy karaoke service to production",
            "details": {
                "service": "aikara-karaoke",
                "environment": "production",
                "version": "2.0.0",
                "rollback_plan": True
            },
            "requesting_agent": "deployment_agent",
            "priority": ApprovalPriority.HIGH.value,
            "wait_for_approval": True,
            "timeout": 10
        }
        
        result = await self.tu_agent.process_task(deployment_task)
        logger.info(f"Result: {json.dumps(result, indent=2)}")
        
        # Example 3: Security operation (should require extra scrutiny)
        logger.info("\n3️⃣ Security Operation Request")
        
        security_task = {
            "type": "approval_request",
            "operation_type": OperationType.SECURITY_OPERATION.value,
            "description": "Update API access tokens and rotate secrets",
            "details": {
                "scope": "all_services",
                "rotation_policy": "immediate",
                "backup_required": True
            },
            "requesting_agent": "security_agent",
            "priority": ApprovalPriority.CRITICAL.value,
            "wait_for_approval": True,
            "timeout": 10
        }
        
        result = await self.tu_agent.process_task(security_task)
        logger.info(f"Result: {json.dumps(result, indent=2)}")
    
    async def get_system_status(self):
        """Get comprehensive system status"""
        logger.info("\n📊 System Status Report")
        logger.info("=" * 50)
        
        # Tu Agent metrics
        tu_metrics = self.tu_agent.get_approval_metrics()
        logger.info(f"\n👑 Tu Agent Status:")
        logger.info(f"  • Total Requests: {tu_metrics['metrics']['total_requests']}")
        logger.info(f"  • Approved: {tu_metrics['metrics']['approved_requests']}")
        logger.info(f"  • Rejected: {tu_metrics['metrics']['rejected_requests']}")
        logger.info(f"  • Escalated: {tu_metrics['metrics']['escalated_requests']}")
        logger.info(f"  • Avg Response Time: {tu_metrics['metrics']['average_response_time']:.2f}s")
        logger.info(f"  • Pending Approvals: {tu_metrics['pending_requests']}")
        
        # Multi-Claude metrics
        claude_metrics = await self.multi_claude.get_metrics()
        logger.info(f"\n🤖 Multi-Claude Status:")
        logger.info(f"  • Total Tasks: {claude_metrics['total_tasks']}")
        logger.info(f"  • Successful: {claude_metrics['successful_tasks']}")
        logger.info(f"  • Failed: {claude_metrics['failed_tasks']}")
        logger.info(f"  • Queue Size: {claude_metrics['queue_size']}")
        logger.info(f"  • Active Instances: {claude_metrics['active_instances']}")
        
        # Agent system status
        logger.info(f"\n🤝 Registered Agents: {len(self.agents)}")
        for agent_name, agent_id in self.agents.items():
            logger.info(f"  • {agent_name}: {agent_id}")
        
        return {
            "tu_agent": tu_metrics,
            "multi_claude": claude_metrics,
            "agents": self.agents,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def shutdown(self):
        """Gracefully shutdown the orchestration system"""
        logger.info("\n🛑 Shutting down Tu Agent Orchestration System...")
        
        # Stop Multi-Claude orchestrator
        if self.multi_claude:
            await self.multi_claude.stop()
        
        # Stop workflow pipeline
        if self.workflow_pipeline:
            await self.workflow_pipeline.stop()
        
        # Shutdown Tu Agent
        if self.tu_agent:
            await self.tu_agent.shutdown()
        
        logger.info("✅ Tu Agent Orchestration System shutdown complete")


async def main():
    """Main execution function"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║                 Tu Agent Orchestration System                     ║
║                      AiCan 2.0 - 100% Functional                  ║
║                                                                   ║
║          Chain of Command: Claude Code → Tu Agent → User          ║
║             Tu Agent has full system access and authority         ║
╚══════════════════════════════════════════════════════════════════╝
    """)
    
    # Initialize system
    system = TuOrchestrationSystem()
    
    try:
        # Initialize all components
        await system.initialize()
        
        # Activate orchestration
        await system.activate_agent_orchestration()
        
        # Demonstrate approval workflows
        await system.demonstrate_tu_approval_workflow()
        
        # Show system status
        await system.get_system_status()
        
        # Keep system running
        logger.info("\n✅ Tu Agent Orchestration System is now active")
        logger.info("🔄 System is running. Press Ctrl+C to shutdown.")
        
        # Run for demonstration (in production, this would run indefinitely)
        await asyncio.sleep(30)
        
    except KeyboardInterrupt:
        logger.info("\n⚠️ Shutdown requested...")
    except Exception as e:
        logger.error(f"❌ Error: {e}")
    finally:
        await system.shutdown()


if __name__ == "__main__":
    asyncio.run(main())