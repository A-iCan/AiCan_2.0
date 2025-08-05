"""
Multi-Agent Workflow Examples

This module demonstrates various workflows using the AiCan 2.0 multi-agent system,
showcasing coordination between specialized agents for different scenarios.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Any
from pathlib import Path

from aican.agents.tu_orchestrator import TuOrchestratorAgent, WorkflowStep
from aican.agents.base_specialized_agent import BaseSpecializedAgent, MessagePriority
from aican.communication.message_router import MessageRouter, DeliveryMode
from aican.registry.agent_registry import AgentRegistry
from aican.monitoring.health_monitor import HealthMonitor
from aican.utils.logger import get_logger


class WebsiteAgent(BaseSpecializedAgent):
    """Example Website Development Agent"""
    
    async def _agent_specific_init(self) -> None:
        """Initialize website agent"""
        self.register_handler("build_frontend", self._handle_build_frontend)
        self.register_handler("deploy_website", self._handle_deploy_website)
        self.register_handler("update_ui", self._handle_update_ui)
    
    async def _handle_build_frontend(self, message) -> None:
        """Handle frontend build request"""
        self.logger.info(f"Building frontend for: {message.payload.get('project_name')}")
        await asyncio.sleep(2)  # Simulate build time
        
        await self.send_message(
            recipient=message.sender,
            action="build_complete",
            payload={
                "status": "success",
                "build_time": 120,
                "artifacts": ["bundle.js", "styles.css", "index.html"]
            }
        )
    
    async def _handle_deploy_website(self, message) -> None:
        """Handle website deployment"""
        self.logger.info(f"Deploying website: {message.payload.get('url')}")
        await asyncio.sleep(3)  # Simulate deployment
        
        await self.send_message(
            recipient=message.sender,
            action="deployment_complete",
            payload={
                "status": "success",
                "url": f"https://{message.payload.get('domain', 'example.com')}",
                "deployment_id": "deploy_123"
            }
        )
    
    async def _handle_update_ui(self, message) -> None:
        """Handle UI update request"""
        self.logger.info(f"Updating UI components: {message.payload.get('components')}")
        await asyncio.sleep(1)  # Simulate update
        
        await self.send_message(
            recipient=message.sender,
            action="ui_updated",
            payload={
                "status": "success",
                "updated_components": message.payload.get('components', [])
            }
        )
    
    async def _agent_specific_health_check(self) -> Dict[str, Any]:
        return {"build_queue_size": 0, "active_deployments": 1}
    
    async def _get_agent_state(self) -> Dict[str, Any]:
        return {"projects": [], "deployments": []}
    
    async def _restore_agent_state(self, state: Dict[str, Any]) -> None:
        pass
    
    async def _agent_specific_shutdown(self) -> None:
        self.logger.info("Website agent shutting down")


class SecurityAgent(BaseSpecializedAgent):
    """Example Security Agent"""
    
    async def _agent_specific_init(self) -> None:
        """Initialize security agent"""
        self.register_handler("security_scan", self._handle_security_scan)
        self.register_handler("vulnerability_check", self._handle_vulnerability_check)
        self.register_handler("compliance_audit", self._handle_compliance_audit)
    
    async def _handle_security_scan(self, message) -> None:
        """Handle security scan request"""
        target = message.payload.get('target', '')
        self.logger.info(f"Performing security scan on: {target}")
        await asyncio.sleep(5)  # Simulate scan time
        
        # Simulate scan results
        vulnerabilities = [
            {"type": "XSS", "severity": "medium", "file": "login.js", "line": 42},
            {"type": "SQL Injection", "severity": "high", "file": "api.py", "line": 156}
        ]
        
        await self.send_message(
            recipient=message.sender,
            action="scan_complete",
            payload={
                "status": "success",
                "target": target,
                "vulnerabilities_found": len(vulnerabilities),
                "vulnerabilities": vulnerabilities,
                "scan_duration": 300
            }
        )
    
    async def _handle_vulnerability_check(self, message) -> None:
        """Handle vulnerability check"""
        dependencies = message.payload.get('dependencies', [])
        self.logger.info(f"Checking {len(dependencies)} dependencies for vulnerabilities")
        await asyncio.sleep(2)
        
        await self.send_message(
            recipient=message.sender,
            action="vulnerability_report",
            payload={
                "status": "success",
                "total_dependencies": len(dependencies),
                "vulnerable_dependencies": 1,
                "critical_vulnerabilities": 0,
                "high_vulnerabilities": 1
            }
        )
    
    async def _handle_compliance_audit(self, message) -> None:
        """Handle compliance audit"""
        standards = message.payload.get('standards', ['OWASP'])
        self.logger.info(f"Performing compliance audit for: {standards}")
        await asyncio.sleep(4)
        
        await self.send_message(
            recipient=message.sender,
            action="audit_complete",
            payload={
                "status": "success",
                "standards": standards,
                "compliance_score": 85,
                "findings": 3,
                "recommendations": 5
            }
        )
    
    async def _agent_specific_health_check(self) -> Dict[str, Any]:
        return {"scan_queue_size": 0, "database_updated": True}
    
    async def _get_agent_state(self) -> Dict[str, Any]:
        return {"scans_completed": 10, "vulnerabilities_found": 25}
    
    async def _restore_agent_state(self, state: Dict[str, Any]) -> None:
        pass
    
    async def _agent_specific_shutdown(self) -> None:
        self.logger.info("Security agent shutting down")


class DeploymentAgent(BaseSpecializedAgent):
    """Example Deployment Agent"""
    
    async def _agent_specific_init(self) -> None:
        """Initialize deployment agent"""
        self.register_handler("deploy_application", self._handle_deploy_application)
        self.register_handler("rollback_deployment", self._handle_rollback_deployment)
        self.register_handler("scale_service", self._handle_scale_service)
    
    async def _handle_deploy_application(self, message) -> None:
        """Handle application deployment"""
        app_name = message.payload.get('app_name', '')
        version = message.payload.get('version', '1.0.0')
        self.logger.info(f"Deploying {app_name} version {version}")
        await asyncio.sleep(10)  # Simulate deployment time
        
        await self.send_message(
            recipient=message.sender,
            action="deployment_success",
            payload={
                "status": "success",
                "app_name": app_name,
                "version": version,
                "deployment_id": f"deploy_{datetime.utcnow().timestamp()}",
                "instances": 3,
                "health_check_url": f"https://{app_name}.example.com/health"
            }
        )
    
    async def _handle_rollback_deployment(self, message) -> None:
        """Handle deployment rollback"""
        deployment_id = message.payload.get('deployment_id', '')
        self.logger.info(f"Rolling back deployment: {deployment_id}")
        await asyncio.sleep(5)
        
        await self.send_message(
            recipient=message.sender,
            action="rollback_complete",
            payload={
                "status": "success",
                "deployment_id": deployment_id,
                "rolled_back_to": "1.2.1",
                "rollback_time": 300
            }
        )
    
    async def _handle_scale_service(self, message) -> None:
        """Handle service scaling"""
        service_name = message.payload.get('service_name', '')
        replicas = message.payload.get('replicas', 1)
        self.logger.info(f"Scaling {service_name} to {replicas} replicas")
        await asyncio.sleep(3)
        
        await self.send_message(
            recipient=message.sender,
            action="scaling_complete",
            payload={
                "status": "success",
                "service_name": service_name,
                "replicas": replicas,
                "scaling_time": 180
            }
        )
    
    async def _agent_specific_health_check(self) -> Dict[str, Any]:
        return {"active_deployments": 2, "cluster_status": "healthy"}
    
    async def _get_agent_state(self) -> Dict[str, Any]:
        return {"deployments": [], "services": []}
    
    async def _restore_agent_state(self, state: Dict[str, Any]) -> None:
        pass
    
    async def _agent_specific_shutdown(self) -> None:
        self.logger.info("Deployment agent shutting down")


class MultiAgentWorkflowExamples:
    """Examples of multi-agent workflows"""
    
    def __init__(self):
        self.logger = get_logger("WorkflowExamples")
        
        # Initialize system components
        self.config = {
            "redis": {"host": "localhost", "port": 6379, "db": 0},
            "check_interval": 10,
            "max_concurrent_workflows": 5
        }
        
        self.message_router = None
        self.agent_registry = None
        self.health_monitor = None
        self.orchestrator = None
        self.agents = {}
    
    async def setup_system(self) -> None:
        """Set up the multi-agent system"""
        self.logger.info("Setting up multi-agent system...")
        
        # Initialize core components
        self.message_router = MessageRouter(self.config)
        self.agent_registry = AgentRegistry(self.config)
        self.health_monitor = HealthMonitor(self.config)
        
        # Start core services
        await self.agent_registry.start()
        await self.message_router.start()
        await self.health_monitor.start()
        
        # Initialize orchestrator
        self.orchestrator = TuOrchestratorAgent(self.config)
        await self.orchestrator.initialize()
        
        # Initialize specialized agents
        self.agents = {
            "website": WebsiteAgent({"agent_id": "website_001", "agent_type": "WebsiteAgent"}),
            "security": SecurityAgent({"agent_id": "security_001", "agent_type": "SecurityAgent"}),
            "deployment": DeploymentAgent({"agent_id": "deployment_001", "agent_type": "DeploymentAgent"})
        }
        
        # Initialize all agents
        for agent in self.agents.values():
            await agent.initialize()
        
        # Register agents with orchestrator
        for agent_id, agent in self.agents.items():
            await self.orchestrator.register_agent(
                agent_id=agent.agent_id,
                agent_type=agent.agent_type,
                capabilities=[f"{agent_id}_operations"],
                config={}
            )
        
        # Register with health monitor
        for agent in self.agents.values():
            self.health_monitor.register_agent(agent.agent_id, agent.agent_type)
        
        self.logger.info("Multi-agent system setup complete")
    
    async def teardown_system(self) -> None:
        """Tear down the multi-agent system"""
        self.logger.info("Tearing down multi-agent system...")
        
        # Shutdown agents
        for agent in self.agents.values():
            await agent.shutdown()
        
        # Shutdown orchestrator
        if self.orchestrator:
            await self.orchestrator.shutdown()
        
        # Stop core services
        if self.health_monitor:
            await self.health_monitor.stop()
        if self.message_router:
            await self.message_router.stop()
        if self.agent_registry:
            await self.agent_registry.stop()
        
        self.logger.info("System teardown complete")
    
    async def workflow_1_secure_deployment(self) -> str:
        """
        Workflow 1: Secure Application Deployment
        
        Steps:
        1. Security scan of application code
        2. Build frontend if security passes
        3. Deploy application
        4. Verify deployment health
        """
        self.logger.info("Starting Secure Deployment Workflow")
        
        workflow_steps = [
            {
                "step_id": "security_scan",
                "agent_id": "security_001",
                "action": "security_scan",
                "payload": {"target": "web_application", "scan_type": "full"},
                "dependencies": [],
                "timeout": 600
            },
            {
                "step_id": "build_frontend",
                "agent_id": "website_001",
                "action": "build_frontend",
                "payload": {"project_name": "secure_app", "environment": "production"},
                "dependencies": ["security_scan"],
                "timeout": 300
            },
            {
                "step_id": "deploy_app",
                "agent_id": "deployment_001",
                "action": "deploy_application",
                "payload": {"app_name": "secure_app", "version": "2.1.0"},
                "dependencies": ["build_frontend"],
                "timeout": 900
            }
        ]
        
        workflow_id = await self.orchestrator.create_workflow(
            name="Secure Application Deployment",
            description="Deploy application with security scanning and frontend build",
            steps=workflow_steps,
            priority=MessagePriority.HIGH
        )
        
        self.logger.info(f"Created secure deployment workflow: {workflow_id}")
        return workflow_id
    
    async def workflow_2_compliance_audit(self) -> str:
        """
        Workflow 2: Compliance Audit and Remediation
        
        Steps:
        1. Perform compliance audit
        2. Check dependencies for vulnerabilities
        3. Update UI components if needed
        4. Re-deploy with fixes
        """
        self.logger.info("Starting Compliance Audit Workflow")
        
        workflow_steps = [
            {
                "step_id": "compliance_audit",
                "agent_id": "security_001",
                "action": "compliance_audit",
                "payload": {"standards": ["SOC2", "GDPR", "OWASP"]},
                "dependencies": [],
                "timeout": 600
            },
            {
                "step_id": "vulnerability_check",
                "agent_id": "security_001",
                "action": "vulnerability_check",
                "payload": {"dependencies": ["react", "express", "mongoose"]},
                "dependencies": ["compliance_audit"],
                "timeout": 300
            },
            {
                "step_id": "update_ui",
                "agent_id": "website_001",
                "action": "update_ui",
                "payload": {"components": ["login", "dashboard", "settings"]},
                "dependencies": ["vulnerability_check"],
                "timeout": 200
            },
            {
                "step_id": "redeploy",
                "agent_id": "deployment_001",
                "action": "deploy_application",
                "payload": {"app_name": "compliant_app", "version": "2.1.1"},
                "dependencies": ["update_ui"],
                "timeout": 900
            }
        ]
        
        workflow_id = await self.orchestrator.create_workflow(
            name="Compliance Audit and Remediation",
            description="Perform compliance audit and fix issues",
            steps=workflow_steps,
            priority=MessagePriority.MEDIUM
        )
        
        self.logger.info(f"Created compliance audit workflow: {workflow_id}")
        return workflow_id
    
    async def workflow_3_scaling_deployment(self) -> str:
        """
        Workflow 3: Load-Based Scaling
        
        Steps:
        1. Deploy application
        2. Monitor initial deployment
        3. Scale based on load
        4. Update frontend for load balancing
        """
        self.logger.info("Starting Load-Based Scaling Workflow")
        
        workflow_steps = [
            {
                "step_id": "initial_deploy",
                "agent_id": "deployment_001",
                "action": "deploy_application",
                "payload": {"app_name": "scalable_app", "version": "1.0.0"},
                "dependencies": [],
                "timeout": 900
            },
            {
                "step_id": "scale_service",
                "agent_id": "deployment_001",
                "action": "scale_service",
                "payload": {"service_name": "scalable_app", "replicas": 5},
                "dependencies": ["initial_deploy"],
                "timeout": 300
            },
            {
                "step_id": "update_load_balancer",
                "agent_id": "website_001",
                "action": "update_ui",
                "payload": {"components": ["load_balancer_config"]},
                "dependencies": ["scale_service"],
                "timeout": 200
            }
        ]
        
        workflow_id = await self.orchestrator.create_workflow(
            name="Load-Based Scaling",
            description="Deploy and scale application based on load",
            steps=workflow_steps,
            priority=MessagePriority.MEDIUM
        )
        
        self.logger.info(f"Created scaling workflow: {workflow_id}")
        return workflow_id
    
    async def monitor_workflow_progress(self, workflow_id: str, timeout: int = 300) -> Dict[str, Any]:
        """Monitor workflow progress until completion"""
        start_time = datetime.utcnow()
        
        while (datetime.utcnow() - start_time).total_seconds() < timeout:
            # Check if workflow exists in active workflows
            if workflow_id in self.orchestrator.active_workflows:
                workflow = self.orchestrator.active_workflows[workflow_id]
                
                self.logger.info(f"Workflow {workflow_id} status: {workflow.status.value}")
                
                # Print step status
                for step_id, step in workflow.steps.items():
                    self.logger.info(f"  Step {step_id}: {step.status.value}")
                
                # Check if completed
                if workflow.status.value in ["completed", "failed", "cancelled"]:
                    return {
                        "workflow_id": workflow_id,
                        "status": workflow.status.value,
                        "results": workflow.results,
                        "execution_time": (workflow.completed_at - workflow.started_at).total_seconds() if workflow.completed_at else None
                    }
            
            await asyncio.sleep(5)  # Check every 5 seconds
        
        return {"workflow_id": workflow_id, "status": "timeout", "results": {}}
    
    async def run_example_workflows(self) -> None:
        """Run all example workflows"""
        try:
            # Set up system
            await self.setup_system()
            
            # Wait for system to stabilize
            await asyncio.sleep(2)
            
            # Run workflows
            workflows = []
            
            # Start workflows
            wf1_id = await self.workflow_1_secure_deployment()
            workflows.append(("Secure Deployment", wf1_id))
            
            await asyncio.sleep(1)  # Stagger workflow starts
            
            wf2_id = await self.workflow_2_compliance_audit()
            workflows.append(("Compliance Audit", wf2_id))
            
            await asyncio.sleep(1)
            
            wf3_id = await self.workflow_3_scaling_deployment()
            workflows.append(("Scaling Deployment", wf3_id))
            
            # Monitor all workflows
            self.logger.info("Monitoring workflow execution...")
            
            # Wait for all workflows to complete
            await asyncio.sleep(30)  # Give workflows time to complete
            
            # Print final status
            self.logger.info("\n=== WORKFLOW EXECUTION SUMMARY ===")
            for name, workflow_id in workflows:
                result = await self.monitor_workflow_progress(workflow_id, timeout=1)
                self.logger.info(f"{name}: {result['status']}")
            
            # Print system health summary
            health_summary = self.health_monitor.get_system_health_summary()
            self.logger.info(f"\n=== SYSTEM HEALTH SUMMARY ===")
            self.logger.info(f"Total Agents: {health_summary['agent_count']}")
            self.logger.info(f"Health Distribution: {health_summary['health_distribution']}")
            
        except Exception as e:
            self.logger.error(f"Error running workflows: {e}")
        finally:
            # Clean up
            await self.teardown_system()


async def main():
    """Main example execution"""
    examples = MultiAgentWorkflowExamples()
    await examples.run_example_workflows()


if __name__ == "__main__":
    asyncio.run(main())