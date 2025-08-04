#!/usr/bin/env python3
"""
Tu Agent Integration Manager
Connects Tu Agent with all AiCan 2.0 agents for unified orchestration
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import sys
import json
from datetime import datetime

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import TuAgentSupervisor, OperationType, ApprovalPriority
from tu_agent_workflow_integration import TuAgentWorkflowIntegration

logger = logging.getLogger(__name__)


class AgentIntegrationConfig:
    """Configuration for individual agent integration"""
    
    def __init__(self, agent_name: str, config: Dict[str, Any]):
        self.agent_name = agent_name
        self.module_path = config.get('module_path')
        self.capabilities = config.get('capabilities', [])
        self.requires_approval_for = config.get('requires_approval_for', [])
        self.auto_approve_operations = config.get('auto_approve_operations', [])
        self.priority_mapping = config.get('priority_mapping', {})
        self.monitoring_level = config.get('monitoring_level', 'standard')


class TuAgentIntegrationManager:
    """Manages integration between Tu Agent and all system agents"""
    
    def __init__(self, tu_agent: TuAgentSupervisor):
        self.tu_agent = tu_agent
        self.workflow_integration = TuAgentWorkflowIntegration(tu_agent)
        self.agent_configs: Dict[str, AgentIntegrationConfig] = {}
        self.active_agents: Dict[str, Any] = {}
        self.integration_status: Dict[str, Dict[str, Any]] = {}
        
    async def initialize(self):
        """Initialize the integration manager"""
        logger.info("🚀 Initializing Tu Agent Integration Manager")
        
        # Load agent configurations
        await self._load_agent_configurations()
        
        # Initialize monitoring
        await self._initialize_monitoring()
        
        logger.info("✅ Tu Agent Integration Manager initialized")
    
    async def _load_agent_configurations(self):
        """Load configurations for all agents"""
        
        agent_configs = {
            "karaoke_agent": {
                "module_path": "aican.agents.karaoke_agent",
                "capabilities": [
                    "audio_processing",
                    "lyrics_synchronization", 
                    "video_generation",
                    "vietnamese_language_support"
                ],
                "requires_approval_for": [
                    "youtube_download",
                    "video_generation",
                    "api_calls"
                ],
                "auto_approve_operations": [
                    "audio_analysis",
                    "lyrics_display"
                ],
                "priority_mapping": {
                    "production_video": "high",
                    "test_processing": "low"
                },
                "monitoring_level": "standard"
            },
            "workflow_automation_agent": {
                "module_path": "aican.agents.workflow_automation_agent",
                "capabilities": [
                    "workflow_design",
                    "automation_execution",
                    "integration_management",
                    "notion_api_integration"
                ],
                "requires_approval_for": [
                    "workflow_deployment",
                    "external_api_calls",
                    "data_modifications"
                ],
                "auto_approve_operations": [
                    "workflow_validation",
                    "status_checks"
                ],
                "priority_mapping": {
                    "critical_workflow": "critical",
                    "scheduled_automation": "normal"
                },
                "monitoring_level": "enhanced"
            },
            "deployment_orchestration_agent": {
                "module_path": "aican.agents.deployment_orchestration_agent",
                "capabilities": [
                    "deployment_management",
                    "infrastructure_provisioning",
                    "rollback_operations",
                    "health_monitoring"
                ],
                "requires_approval_for": [
                    "production_deployment",
                    "infrastructure_changes",
                    "security_configurations"
                ],
                "auto_approve_operations": [
                    "health_checks",
                    "log_analysis"
                ],
                "priority_mapping": {
                    "production_deployment": "critical",
                    "staging_deployment": "high",
                    "development_deployment": "normal"
                },
                "monitoring_level": "intensive"
            },
            "code_evaluator_improver": {
                "module_path": "aican.agents.code_evaluator_improver",
                "capabilities": [
                    "code_analysis",
                    "quality_assessment",
                    "improvement_suggestions",
                    "security_scanning"
                ],
                "requires_approval_for": [
                    "code_modifications",
                    "dependency_updates",
                    "security_fixes"
                ],
                "auto_approve_operations": [
                    "code_analysis",
                    "report_generation"
                ],
                "priority_mapping": {
                    "security_fix": "critical",
                    "performance_improvement": "normal"
                },
                "monitoring_level": "standard"
            },
            "intelligent_agent_monitor": {
                "module_path": "aican.agents.intelligent_agent_monitor",
                "capabilities": [
                    "system_monitoring",
                    "performance_tracking",
                    "anomaly_detection",
                    "alert_management"
                ],
                "requires_approval_for": [
                    "system_interventions",
                    "agent_restarts",
                    "configuration_changes"
                ],
                "auto_approve_operations": [
                    "metric_collection",
                    "status_reporting",
                    "log_aggregation"
                ],
                "priority_mapping": {
                    "critical_alert": "critical",
                    "performance_issue": "high",
                    "routine_check": "low"
                },
                "monitoring_level": "minimal"  # Avoid recursive monitoring
            },
            "constitutional_ai_safety": {
                "module_path": "aican.security.constitutional_ai",
                "capabilities": [
                    "safety_validation",
                    "ethical_compliance",
                    "security_enforcement",
                    "policy_validation"
                ],
                "requires_approval_for": [
                    "policy_updates",
                    "security_overrides",
                    "compliance_exceptions"
                ],
                "auto_approve_operations": [
                    "safety_checks",
                    "compliance_validation"
                ],
                "priority_mapping": {
                    "security_violation": "critical",
                    "policy_update": "high"
                },
                "monitoring_level": "enhanced"
            }
        }
        
        # Create agent configurations
        for agent_name, config in agent_configs.items():
            self.agent_configs[agent_name] = AgentIntegrationConfig(agent_name, config)
            logger.info(f"✅ Loaded configuration for {agent_name}")
    
    async def integrate_agent(self, agent_name: str, agent_instance: Any) -> bool:
        """Integrate a specific agent with Tu Agent supervision"""
        
        if agent_name not in self.agent_configs:
            logger.error(f"❌ No configuration found for agent: {agent_name}")
            return False
        
        config = self.agent_configs[agent_name]
        
        try:
            # Request Tu Agent approval for agent integration
            approval_result = await self.workflow_integration.request_workflow_execution_approval(
                workflow={
                    "name": f"Integrate {agent_name}",
                    "steps": [
                        f"Load {agent_name} module",
                        "Establish communication channel",
                        "Configure approval workflows",
                        "Set up monitoring"
                    ],
                    "agent_config": {
                        "capabilities": config.capabilities,
                        "approval_requirements": config.requires_approval_for,
                        "monitoring_level": config.monitoring_level
                    }
                },
                requesting_agent="integration_manager"
            )
            
            if not approval_result['approved']:
                logger.warning(f"❌ Tu Agent rejected integration of {agent_name}: {approval_result['reasoning']}")
                return False
            
            # Store active agent reference
            self.active_agents[agent_name] = agent_instance
            
            # Set up approval interceptor
            await self._setup_approval_interceptor(agent_name, agent_instance, config)
            
            # Initialize monitoring for the agent
            await self._initialize_agent_monitoring(agent_name, config)
            
            # Update integration status
            self.integration_status[agent_name] = {
                "status": "integrated",
                "integration_time": datetime.utcnow().isoformat(),
                "approval_id": approval_result['approval_id'],
                "monitoring_active": True
            }
            
            logger.info(f"✅ Successfully integrated {agent_name} with Tu Agent supervision")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to integrate {agent_name}: {e}")
            self.integration_status[agent_name] = {
                "status": "failed",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
            return False
    
    async def _setup_approval_interceptor(self, agent_name: str, 
                                        agent_instance: Any, 
                                        config: AgentIntegrationConfig):
        """Set up approval interceptor for agent operations"""
        
        # Create wrapper for agent operations requiring approval
        original_process = getattr(agent_instance, 'process_task', None)
        
        if original_process:
            async def approved_process_task(task: Dict[str, Any]) -> Dict[str, Any]:
                """Wrapper that requests Tu Agent approval before processing"""
                
                # Check if operation requires approval
                operation_type = task.get('operation_type', 'unknown')
                
                if operation_type in config.requires_approval_for:
                    # Determine priority based on configuration
                    priority = config.priority_mapping.get(
                        task.get('priority_key', ''), 
                        'normal'
                    )
                    
                    # Request approval
                    approval_result = await self._request_operation_approval(
                        agent_name, operation_type, task, priority
                    )
                    
                    if not approval_result['approved']:
                        return {
                            "status": "rejected",
                            "reason": approval_result['reasoning'],
                            "approval_id": approval_result['approval_id']
                        }
                    
                    # Add approval context to task
                    task['tu_agent_approval'] = approval_result
                
                # Process with original method
                return await original_process(task)
            
            # Replace method with approved version
            setattr(agent_instance, 'process_task', approved_process_task)
            logger.info(f"✅ Approval interceptor set up for {agent_name}")
    
    async def _request_operation_approval(self, agent_name: str,
                                        operation_type: str,
                                        task: Dict[str, Any],
                                        priority: str) -> Dict[str, Any]:
        """Request Tu Agent approval for specific operation"""
        
        # Map to Tu Agent operation types
        operation_mapping = {
            "youtube_download": OperationType.API_INTEGRATION,
            "video_generation": OperationType.DATA_PROCESSING,
            "workflow_deployment": OperationType.WORKFLOW_EXECUTION,
            "production_deployment": OperationType.DEPLOYMENT_OPERATION,
            "code_modifications": OperationType.CODE_MODIFICATION,
            "security_configurations": OperationType.SECURITY_OPERATION
        }
        
        tu_operation_type = operation_mapping.get(
            operation_type, 
            OperationType.WORKFLOW_EXECUTION
        )
        
        # Map priority
        priority_mapping = {
            "critical": ApprovalPriority.CRITICAL,
            "high": ApprovalPriority.HIGH,
            "normal": ApprovalPriority.NORMAL,
            "low": ApprovalPriority.LOW
        }
        
        tu_priority = priority_mapping.get(priority, ApprovalPriority.NORMAL)
        
        # Request approval
        approval_id = await self.tu_agent.request_approval(
            operation_type=tu_operation_type,
            description=f"{agent_name}: {operation_type}",
            details={
                "agent": agent_name,
                "operation": operation_type,
                "task": task
            },
            requesting_agent=agent_name,
            priority=tu_priority
        )
        
        # Wait for approval
        timeout = 30 if tu_priority == ApprovalPriority.CRITICAL else 20
        response = await self._wait_for_approval(approval_id, timeout)
        
        return {
            "approved": response.decision.value == "approved",
            "approval_id": approval_id,
            "decision": response.decision.value,
            "reasoning": response.reasoning,
            "conditions": response.conditions
        }
    
    async def _wait_for_approval(self, approval_id: str, timeout: int):
        """Wait for Tu Agent approval"""
        start_time = asyncio.get_event_loop().time()
        
        while asyncio.get_event_loop().time() - start_time < timeout:
            response = await self.tu_agent.get_approval_status(approval_id)
            
            if response and response.decision.value != "pending_review":
                return response
            
            await asyncio.sleep(0.5)
        
        # Return timeout response
        from aican.agents.tu_agent_supervisor import ApprovalResponse, ApprovalDecision
        return ApprovalResponse(
            request_id=approval_id,
            decision=ApprovalDecision.PENDING_REVIEW,
            reasoning="Approval request timed out"
        )
    
    async def _initialize_agent_monitoring(self, agent_name: str, 
                                         config: AgentIntegrationConfig):
        """Initialize monitoring for integrated agent"""
        
        monitoring_config = {
            "agent_name": agent_name,
            "monitoring_level": config.monitoring_level,
            "metrics_to_track": [
                "request_count",
                "approval_rate",
                "error_rate",
                "response_time"
            ],
            "alert_thresholds": {
                "error_rate": 0.1,  # 10% error rate
                "response_time": 5000,  # 5 seconds
                "approval_rate": 0.5  # 50% approval rate
            }
        }
        
        # Request Tu Agent to monitor this agent
        monitoring_task = {
            "type": "system_monitoring",
            "monitoring_type": "agent_performance",
            "target_agent": agent_name,
            "config": monitoring_config
        }
        
        await self.tu_agent.process_task(monitoring_task)
        logger.info(f"📊 Monitoring initialized for {agent_name}")
    
    async def _initialize_monitoring(self):
        """Initialize overall integration monitoring"""
        
        async def monitor_integrations():
            """Monitor all agent integrations"""
            while True:
                try:
                    # Check integration health
                    for agent_name, status in self.integration_status.items():
                        if status.get('status') == 'integrated':
                            # Verify agent is still responsive
                            agent = self.active_agents.get(agent_name)
                            if agent and hasattr(agent, 'health_check'):
                                health = await agent.health_check()
                                if not health.get('healthy', True):
                                    logger.warning(f"⚠️ Agent {agent_name} health check failed")
                    
                    await asyncio.sleep(60)  # Check every minute
                    
                except Exception as e:
                    logger.error(f"❌ Integration monitoring error: {e}")
                    await asyncio.sleep(60)
        
        # Start monitoring task
        asyncio.create_task(monitor_integrations())
        logger.info("📊 Integration monitoring started")
    
    async def get_integration_status(self) -> Dict[str, Any]:
        """Get status of all agent integrations"""
        
        status_report = {
            "total_agents": len(self.agent_configs),
            "integrated_agents": len([s for s in self.integration_status.values() 
                                    if s.get('status') == 'integrated']),
            "failed_integrations": len([s for s in self.integration_status.values() 
                                      if s.get('status') == 'failed']),
            "agent_details": self.integration_status,
            "tu_agent_metrics": self.tu_agent.get_approval_metrics(),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return status_report
    
    async def coordinate_multi_agent_workflow(self, 
                                            workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Coordinate a workflow involving multiple agents"""
        
        workflow_name = workflow_config.get('name', 'Multi-agent workflow')
        steps = workflow_config.get('steps', [])
        
        logger.info(f"🔄 Coordinating multi-agent workflow: {workflow_name}")
        
        # Request Tu Agent approval for entire workflow
        approval_result = await self.workflow_integration.request_workflow_execution_approval(
            workflow={
                "name": workflow_name,
                "steps": steps,
                "agents_involved": [step.get('agent') for step in steps],
                "coordination_type": "sequential"
            },
            requesting_agent="integration_manager"
        )
        
        if not approval_result['approved']:
            return {
                "status": "rejected",
                "reason": approval_result['reasoning'],
                "approval_id": approval_result['approval_id']
            }
        
        # Execute workflow steps
        results = []
        for i, step in enumerate(steps):
            agent_name = step.get('agent')
            task = step.get('task')
            
            if agent_name not in self.active_agents:
                results.append({
                    "step": i,
                    "status": "failed",
                    "error": f"Agent {agent_name} not found"
                })
                continue
            
            agent = self.active_agents[agent_name]
            
            try:
                # Add workflow context
                task['workflow_context'] = {
                    "workflow_name": workflow_name,
                    "step_number": i,
                    "total_steps": len(steps),
                    "tu_agent_approval": approval_result['approval_id']
                }
                
                # Execute task
                result = await agent.process_task(task)
                results.append({
                    "step": i,
                    "agent": agent_name,
                    "status": "completed",
                    "result": result
                })
                
            except Exception as e:
                results.append({
                    "step": i,
                    "agent": agent_name,
                    "status": "failed",
                    "error": str(e)
                })
        
        return {
            "workflow_name": workflow_name,
            "approval_id": approval_result['approval_id'],
            "steps_completed": len([r for r in results if r['status'] == 'completed']),
            "total_steps": len(steps),
            "results": results,
            "timestamp": datetime.utcnow().isoformat()
        }


# Example usage
async def demonstrate_integration():
    """Demonstrate Tu Agent integration with multiple agents"""
    
    # Initialize Tu Agent
    tu_agent = TuAgentSupervisor()
    await tu_agent.initialize()
    
    # Create integration manager
    integration_manager = TuAgentIntegrationManager(tu_agent)
    await integration_manager.initialize()
    
    print("🔧 Tu Agent Integration Manager Demo")
    print("=" * 50)
    
    # Simulate agent integrations
    print("\n📋 Integrating agents...")
    
    # Mock agent instances (in production, these would be real agent instances)
    class MockAgent:
        def __init__(self, name):
            self.name = name
        
        async def process_task(self, task):
            return {"status": "completed", "agent": self.name, "task": task}
        
        async def health_check(self):
            return {"healthy": True, "agent": self.name}
    
    # Integrate agents
    agents_to_integrate = [
        "karaoke_agent",
        "workflow_automation_agent",
        "deployment_orchestration_agent",
        "code_evaluator_improver"
    ]
    
    for agent_name in agents_to_integrate:
        mock_agent = MockAgent(agent_name)
        success = await integration_manager.integrate_agent(agent_name, mock_agent)
        print(f"  {'✅' if success else '❌'} {agent_name}")
    
    # Show integration status
    print("\n📊 Integration Status:")
    status = await integration_manager.get_integration_status()
    print(f"  Total agents: {status['total_agents']}")
    print(f"  Integrated: {status['integrated_agents']}")
    print(f"  Failed: {status['failed_integrations']}")
    
    # Demonstrate multi-agent workflow
    print("\n🔄 Multi-Agent Workflow Demo:")
    workflow_result = await integration_manager.coordinate_multi_agent_workflow({
        "name": "Complete Karaoke Production",
        "steps": [
            {
                "agent": "karaoke_agent",
                "task": {
                    "operation_type": "audio_analysis",
                    "input": "song.mp3"
                }
            },
            {
                "agent": "workflow_automation_agent",
                "task": {
                    "operation_type": "workflow_validation",
                    "workflow": "karaoke_production"
                }
            },
            {
                "agent": "code_evaluator_improver",
                "task": {
                    "operation_type": "code_analysis",
                    "target": "karaoke_processing_code"
                }
            },
            {
                "agent": "deployment_orchestration_agent",
                "task": {
                    "operation_type": "health_checks",
                    "service": "karaoke_service"
                }
            }
        ]
    })
    
    print(f"  Workflow: {workflow_result['workflow_name']}")
    print(f"  Completed: {workflow_result['steps_completed']}/{workflow_result['total_steps']} steps")


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run demonstration
    asyncio.run(demonstrate_integration())