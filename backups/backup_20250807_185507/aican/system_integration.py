#!/usr/bin/env python3
"""
AiCan 2.0 System Integration Module

Integrates all components of the AiCan workflow system:
- Tu Agent Supervisor (primary approval authority)
- Eight-Phase Workflow Pipeline
- Enhanced WorkflowExecutor with multiple strategies
- Specialized agents (code evaluation, karaoke, data analysis)
- Tool-workflow integration
- Multi-Claude deployment capability

Chain of Command: Claude Code → Tu Agent → User
All operations follow Tu Agent approval workflow.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

from aican.orchestrator.core import AiCanOrchestrator, WorkflowExecutor
from aican.workflows.eight_phase_pipeline import EightPhaseWorkflowPipeline, create_eight_phase_pipeline
from aican.agents.tu_agent_supervisor import TuAgentSupervisor, create_tu_agent_supervisor, integrate_tu_agent_with_system
from aican.agents.specialized_workflow_agents import (
    SpecializedAgentRegistry, create_specialized_agent_system,
    create_code_evaluator_agent, create_vietnamese_karaoke_agent, create_data_analysis_agent
)
from aican.agents.dynamic_agent_system import DynamicAgentSelectionSystem
from aican.tools.workflow_integration import WorkflowToolIntegrator, create_workflow_tool_integrator
from aican.memory.hybrid_memory_system import HybridMemorySystem
from aican.communication.protocol_layer import ProtocolBasedCommunicationLayer
from aican.orchestration.event_driven_engine import EventDrivenOrchestrationEngine


class AiCanSystemIntegrator:
    """
    Main system integrator for AiCan 2.0
    
    Coordinates all components and ensures proper Tu Agent oversight
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or self._load_default_config()
        self.logger = logging.getLogger(__name__)
        
        # Core components (initialized during startup)
        self.tu_agent: Optional[TuAgentSupervisor] = None
        self.orchestrator: Optional[AiCanOrchestrator] = None
        self.workflow_pipeline: Optional[EightPhaseWorkflowPipeline] = None
        self.workflow_executor: Optional[WorkflowExecutor] = None
        self.agent_system: Optional[DynamicAgentSelectionSystem] = None
        self.specialized_agents: Optional[SpecializedAgentRegistry] = None
        self.tool_integrator: Optional[WorkflowToolIntegrator] = None
        
        # Optional components
        self.memory_system: Optional[HybridMemorySystem] = None
        self.communication_layer: Optional[ProtocolBasedCommunicationLayer] = None
        self.event_engine: Optional[EventDrivenOrchestrationEngine] = None
        
        # System state
        self.is_initialized = False
        self.initialization_time: Optional[datetime] = None
        self.system_metrics = {
            "workflows_executed": 0,
            "agents_deployed": 0,
            "tu_approvals_granted": 0,
            "system_uptime": 0.0
        }
    
    async def initialize_system(self) -> bool:
        """Initialize the complete AiCan 2.0 system"""
        try:
            self.logger.info("Initializing AiCan 2.0 System...")
            
            # Step 1: Initialize Tu Agent (Primary Authority)
            self.logger.info("1. Initializing Tu Agent Supervisor...")
            self.tu_agent = create_tu_agent_supervisor()
            await self.tu_agent.initialize()
            
            # Step 2: Initialize Core Orchestrator
            self.logger.info("2. Initializing Core Orchestrator...")
            self.orchestrator = AiCanOrchestrator()
            await self.orchestrator.initialize()
            
            # Step 3: Initialize Workflow Components
            self.logger.info("3. Initializing Workflow Pipeline...")
            self.workflow_pipeline = create_eight_phase_pipeline()
            self.workflow_executor = WorkflowExecutor()
            
            # Step 4: Initialize Agent System
            self.logger.info("4. Initializing Agent System...")
            self.agent_system = DynamicAgentSelectionSystem()
            await self.agent_system.initialize()
            
            # Step 5: Initialize Specialized Agents
            self.logger.info("5. Initializing Specialized Agents...")
            self.specialized_agents = await create_specialized_agent_system(self.tu_agent)
            
            # Step 6: Initialize Optional Components
            await self._initialize_optional_components()
            
            # Step 7: Initialize Tool Integration
            self.logger.info("6. Initializing Tool Integration...")
            self.tool_integrator = create_workflow_tool_integrator(
                workflow_pipeline=self.workflow_pipeline,
                agent_system=self.agent_system,
                communication_layer=self.communication_layer,
                memory_system=self.memory_system,
                event_engine=self.event_engine
            )
            await self.tool_integrator.initialize()
            
            # Step 8: Integrate Tu Agent with System
            self.logger.info("7. Integrating Tu Agent with System...")
            await integrate_tu_agent_with_system(
                tu_agent=self.tu_agent,
                orchestrator=self.orchestrator,
                workflow_pipeline=self.workflow_pipeline,
                agent_system=self.agent_system,
                memory_system=self.memory_system,
                communication_layer=self.communication_layer
            )
            
            # Step 9: Final System Validation
            validation_result = await self._validate_system_integration()
            if not validation_result["success"]:
                raise Exception(f"System validation failed: {validation_result['errors']}")
            
            self.is_initialized = True
            self.initialization_time = datetime.now()
            
            self.logger.info("AiCan 2.0 System initialization completed successfully!")
            await self._log_system_status()
            
            return True
            
        except Exception as e:
            self.logger.error(f"System initialization failed: {e}")
            await self._cleanup_partial_initialization()
            return False
    
    async def _initialize_optional_components(self):
        """Initialize optional system components"""
        if self.config.get("enable_memory_system", True):
            self.logger.info("   Initializing Memory System...")
            # self.memory_system = HybridMemorySystem()
            # await self.memory_system.initialize()
        
        if self.config.get("enable_communication_layer", True):
            self.logger.info("   Initializing Communication Layer...")
            # self.communication_layer = ProtocolBasedCommunicationLayer()
            # await self.communication_layer.initialize()
        
        if self.config.get("enable_event_engine", True):
            self.logger.info("   Initializing Event Engine...")
            # self.event_engine = EventDrivenOrchestrationEngine()
            # await self.event_engine.initialize()
    
    async def _validate_system_integration(self) -> Dict[str, Any]:
        """Validate that all system components are properly integrated"""
        validation_result = {
            "success": True,
            "errors": [],
            "warnings": [],
            "component_status": {}
        }
        
        # Validate core components
        components = {
            "tu_agent": self.tu_agent,
            "orchestrator": self.orchestrator,
            "workflow_pipeline": self.workflow_pipeline,
            "workflow_executor": self.workflow_executor,
            "agent_system": self.agent_system,
            "specialized_agents": self.specialized_agents,
            "tool_integrator": self.tool_integrator
        }
        
        for name, component in components.items():
            if component is None:
                validation_result["errors"].append(f"{name} is not initialized")
                validation_result["success"] = False
            else:
                validation_result["component_status"][name] = "initialized"
        
        # Test Tu Agent approval workflow
        try:
            approval_test = await self._test_tu_agent_approval()
            if not approval_test:
                validation_result["warnings"].append("Tu Agent approval workflow may have issues")
        except Exception as e:
            validation_result["errors"].append(f"Tu Agent approval test failed: {e}")
        
        return validation_result
    
    async def _test_tu_agent_approval(self) -> bool:
        """Test Tu Agent approval workflow"""
        if not self.tu_agent:
            return False
        
        # Test approval request
        from aican.agents.tu_agent_supervisor import OperationType, ApprovalPriority
        
        request_id = await self.tu_agent.request_approval(
            operation_type=OperationType.WORKFLOW_EXECUTION,
            description="System integration test",
            details={"test": True},
            requesting_agent="system_integrator",
            priority=ApprovalPriority.LOW
        )
        
        # Wait for approval
        await asyncio.sleep(1)
        response = await self.tu_agent.get_approval_status(request_id)
        
        return response is not None and response.decision.value in ["approved", "rejected"]
    
    async def execute_workflow(self, workflow_request: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a workflow through the integrated system"""
        if not self.is_initialized:
            return {
                "status": "error",
                "message": "System not initialized"
            }
        
        workflow_id = workflow_request.get("workflow_id", f"workflow_{int(datetime.now().timestamp())}")
        user_input = workflow_request.get("user_input", "")
        workflow_type = workflow_request.get("type", "eight_phase")
        
        self.logger.info(f"Executing workflow {workflow_id}: {workflow_type}")
        
        try:
            # Route to appropriate workflow executor
            if workflow_type == "eight_phase":
                result = await self.workflow_pipeline.execute_pipeline(
                    user_input=user_input,
                    context=workflow_request.get("context", {})
                )
            elif workflow_type == "custom":
                result = await self.workflow_executor.execute_workflow(workflow_request)
            elif workflow_type == "specialized":
                result = await self._execute_specialized_workflow(workflow_request)
            else:
                return {
                    "status": "error",
                    "message": f"Unknown workflow type: {workflow_type}"
                }
            
            # Update system metrics
            self.system_metrics["workflows_executed"] += 1
            
            self.logger.info(f"Workflow {workflow_id} completed with status: {result.get('success', 'unknown')}")
            
            return {
                "status": "completed",
                "workflow_id": workflow_id,
                "result": result,
                "system_metrics": self.get_system_metrics()
            }
            
        except Exception as e:
            self.logger.error(f"Workflow execution failed: {e}")
            return {
                "status": "failed",
                "workflow_id": workflow_id,
                "error": str(e)
            }
    
    async def _execute_specialized_workflow(self, workflow_request: Dict[str, Any]) -> Dict[str, Any]:
        """Execute workflow using specialized agents"""
        agent_type = workflow_request.get("agent_type", "code_evaluator")
        task = workflow_request.get("task", {})
        
        if not self.specialized_agents:
            raise Exception("Specialized agents not initialized")
        
        # Get appropriate specialized agent
        if agent_type == "code_evaluator":
            agent = self.specialized_agents.get_agent("code_evaluator_agent")
        elif agent_type == "vietnamese_karaoke":
            agent = self.specialized_agents.get_agent("vietnamese_karaoke_agent")
        elif agent_type == "data_analysis":
            agent = self.specialized_agents.get_agent("data_analysis_agent")
        else:
            raise Exception(f"Unknown specialized agent type: {agent_type}")
        
        if not agent:
            raise Exception(f"Specialized agent {agent_type} not found")
        
        # Execute task through specialized agent
        result = await agent.process_task(task)
        
        return result
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        status = {
            "system_initialized": self.is_initialized,
            "initialization_time": self.initialization_time.isoformat() if self.initialization_time else None,
            "uptime_seconds": (datetime.now() - self.initialization_time).total_seconds() if self.initialization_time else 0,
            "components": {},
            "metrics": self.system_metrics
        }
        
        # Component status
        if self.tu_agent:
            status["components"]["tu_agent"] = await self.tu_agent.get_status()
        
        if self.orchestrator:
            status["components"]["orchestrator"] = await self.orchestrator.get_status()
        
        if self.workflow_executor:
            status["components"]["workflow_executor"] = self.workflow_executor.get_performance_metrics()
        
        if self.agent_system:
            status["components"]["agent_system"] = await self.agent_system.get_system_status()
        
        if self.tool_integrator:
            status["components"]["tool_integrator"] = self.tool_integrator.get_integration_statistics()
        
        return status
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get current system metrics"""
        metrics = self.system_metrics.copy()
        
        if self.initialization_time:
            metrics["system_uptime"] = (datetime.now() - self.initialization_time).total_seconds()
        
        # Add component-specific metrics
        if self.tu_agent:
            tu_metrics = self.tu_agent.get_approval_metrics()
            metrics["tu_approvals_granted"] = tu_metrics["metrics"]["approved_requests"]
        
        if self.specialized_agents:
            metrics["agents_deployed"] = len(self.specialized_agents.get_all_agents())
        
        return metrics
    
    async def shutdown_system(self):
        """Gracefully shutdown the system"""
        self.logger.info("Shutting down AiCan 2.0 System...")
        
        try:
            # Shutdown components in reverse order
            if self.tool_integrator:
                await self.tool_integrator.shutdown()
            
            if self.specialized_agents:
                # Shutdown specialized agents
                for agent in self.specialized_agents.get_all_agents():
                    if hasattr(agent, 'shutdown'):
                        await agent.shutdown()
            
            if self.event_engine:
                await self.event_engine.shutdown()
            
            if self.communication_layer:
                await self.communication_layer.shutdown()
            
            if self.memory_system:
                await self.memory_system.shutdown()
            
            if self.agent_system:
                await self.agent_system.shutdown()
            
            if self.orchestrator:
                await self.orchestrator.shutdown()
            
            # Tu Agent shuts down last (maintains oversight until the end)
            if self.tu_agent:
                # Log final system metrics before shutdown
                final_metrics = self.get_system_metrics()
                self.logger.info(f"Final system metrics: {final_metrics}")
                # Tu Agent doesn't have explicit shutdown, but we can mark it inactive
                self.tu_agent.is_active = False
            
            self.is_initialized = False
            self.logger.info("AiCan 2.0 System shutdown completed")
            
        except Exception as e:
            self.logger.error(f"Error during system shutdown: {e}")
    
    async def _cleanup_partial_initialization(self):
        """Clean up after partial initialization failure"""
        self.logger.info("Cleaning up partial initialization...")
        
        try:
            if self.tool_integrator:
                await self.tool_integrator.shutdown()
            
            if self.orchestrator:
                await self.orchestrator.shutdown()
            
            self.is_initialized = False
            
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")
    
    async def _log_system_status(self):
        """Log current system status"""
        status = await self.get_system_status()
        
        self.logger.info("=== AiCan 2.0 System Status ===")
        self.logger.info(f"Initialized: {status['system_initialized']}")
        self.logger.info(f"Components active: {len(status['components'])}")
        self.logger.info(f"Tu Agent active: {'tu_agent' in status['components']}")
        self.logger.info(f"Workflow capabilities: Eight-phase pipeline, Enhanced executor, Specialized agents")
        self.logger.info(f"Chain of command: Claude Code → Tu Agent → User")
        self.logger.info("===========================")
    
    def _load_default_config(self) -> Dict[str, Any]:
        """Load default system configuration"""
        return {
            "enable_memory_system": True,
            "enable_communication_layer": True,
            "enable_event_engine": True,
            "log_level": "INFO",
            "workflow_timeout": 300,
            "max_concurrent_workflows": 10
        }


# Factory function and main integration
async def create_aican_system(config: Optional[Dict[str, Any]] = None) -> AiCanSystemIntegrator:
    """Create and initialize the complete AiCan 2.0 system"""
    integrator = AiCanSystemIntegrator(config)
    
    success = await integrator.initialize_system()
    if not success:
        raise Exception("Failed to initialize AiCan 2.0 system")
    
    return integrator


# Example usage and testing
async def example_system_usage():
    """Example of how to use the integrated AiCan system"""
    
    # Create and initialize system
    system = await create_aican_system()
    
    try:
        # Example 1: Execute eight-phase workflow
        workflow_result = await system.execute_workflow({
            "workflow_id": "example_workflow_1",
            "type": "eight_phase",
            "user_input": "Create a web application for data visualization with interactive charts",
            "context": {"priority": "high", "deadline": "2024-01-15"}
        })
        
        print(f"Workflow 1 result: {workflow_result['status']}")
        
        # Example 2: Execute specialized agent workflow
        specialized_result = await system.execute_workflow({
            "workflow_id": "code_eval_1",
            "type": "specialized",
            "agent_type": "code_evaluator",
            "task": {
                "type": "code_analysis",
                "description": "Analyze Python code quality",
                "code": "def calculate_average(numbers):\n    return sum(numbers) / len(numbers)",
                "language": "python"
            }
        })
        
        print(f"Specialized workflow result: {specialized_result['status']}")
        
        # Example 3: Get system status
        status = await system.get_system_status()
        print(f"System uptime: {status['uptime_seconds']:.1f} seconds")
        print(f"Workflows executed: {status['metrics']['workflows_executed']}")
        
    finally:
        # Always shutdown gracefully
        await system.shutdown_system()


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run example
    asyncio.run(example_system_usage())