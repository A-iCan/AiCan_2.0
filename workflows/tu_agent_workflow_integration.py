#!/usr/bin/env python3
"""
Tu Agent Workflow Integration
Implements approval workflows for all AiCan 2.0 operations
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import (
    TuAgentSupervisor, 
    OperationType, 
    ApprovalPriority,
    ApprovalDecision
)

logger = logging.getLogger(__name__)


class TuAgentWorkflowIntegration:
    """Integrates Tu Agent approval workflows into all system operations"""
    
    def __init__(self, tu_agent: TuAgentSupervisor):
        self.tu_agent = tu_agent
        self.workflow_configs = {}
        self.load_chain_of_command()
        
    def load_chain_of_command(self):
        """Load chain of command configuration"""
        config_path = Path(__file__).parent / "tu_agent_chain_of_command.json"
        with open(config_path, 'r') as f:
            self.chain_config = json.load(f)
        logger.info("✅ Chain of command configuration loaded")
    
    async def request_code_generation_approval(self, 
                                             code_request: Dict[str, Any],
                                             requesting_agent: str) -> Dict[str, Any]:
        """Request Tu Agent approval for code generation"""
        
        # Prepare approval request
        approval_id = await self.tu_agent.request_approval(
            operation_type=OperationType.CODE_GENERATION,
            description=f"Generate {code_request.get('language', 'code')} for {code_request.get('purpose', 'task')}",
            details={
                **code_request,
                "workflow": "code_generation",
                "timestamp": datetime.utcnow().isoformat()
            },
            requesting_agent=requesting_agent,
            priority=self._determine_priority(code_request)
        )
        
        # Wait for approval
        response = await self._wait_for_approval(approval_id)
        
        return {
            "approved": response.decision == ApprovalDecision.APPROVED,
            "approval_id": approval_id,
            "decision": response.decision.value,
            "reasoning": response.reasoning,
            "conditions": response.conditions,
            "modifications_required": response.modifications_required
        }
    
    async def request_deployment_approval(self,
                                        deployment_config: Dict[str, Any],
                                        requesting_agent: str) -> Dict[str, Any]:
        """Request Tu Agent approval for deployment operations"""
        
        # Determine deployment criticality
        is_production = deployment_config.get('environment', '').lower() == 'production'
        priority = ApprovalPriority.CRITICAL if is_production else ApprovalPriority.HIGH
        
        # Prepare approval request
        approval_id = await self.tu_agent.request_approval(
            operation_type=OperationType.DEPLOYMENT_OPERATION,
            description=f"Deploy {deployment_config.get('service', 'service')} to {deployment_config.get('environment', 'environment')}",
            details={
                **deployment_config,
                "workflow": "deployment",
                "production_deployment": is_production,
                "timestamp": datetime.utcnow().isoformat()
            },
            requesting_agent=requesting_agent,
            priority=priority
        )
        
        # Wait for approval with extended timeout for production
        timeout = 60 if is_production else 30
        response = await self._wait_for_approval(approval_id, timeout=timeout)
        
        return {
            "approved": response.decision == ApprovalDecision.APPROVED,
            "approval_id": approval_id,
            "decision": response.decision.value,
            "reasoning": response.reasoning,
            "conditions": response.conditions,
            "monitoring_requirements": response.monitoring_requirements
        }
    
    async def request_data_operation_approval(self,
                                            data_operation: Dict[str, Any],
                                            requesting_agent: str) -> Dict[str, Any]:
        """Request Tu Agent approval for data operations"""
        
        # Check if operation involves sensitive data
        is_sensitive = any(keyword in str(data_operation).lower() 
                          for keyword in ['personal', 'private', 'sensitive', 'confidential'])
        
        # Prepare approval request
        approval_id = await self.tu_agent.request_approval(
            operation_type=OperationType.DATA_PROCESSING,
            description=data_operation.get('description', 'Data processing operation'),
            details={
                **data_operation,
                "workflow": "data_operation",
                "sensitive_data": is_sensitive,
                "timestamp": datetime.utcnow().isoformat()
            },
            requesting_agent=requesting_agent,
            priority=ApprovalPriority.HIGH if is_sensitive else ApprovalPriority.NORMAL
        )
        
        # Wait for approval
        response = await self._wait_for_approval(approval_id)
        
        # Check if escalation to user is required
        if response.decision == ApprovalDecision.ESCALATE_TO_USER:
            return {
                "approved": False,
                "requires_user_approval": True,
                "approval_id": approval_id,
                "decision": response.decision.value,
                "reasoning": response.reasoning,
                "user_prompt": "This operation requires direct user approval due to sensitive data access"
            }
        
        return {
            "approved": response.decision == ApprovalDecision.APPROVED,
            "approval_id": approval_id,
            "decision": response.decision.value,
            "reasoning": response.reasoning,
            "conditions": response.conditions
        }
    
    async def request_api_integration_approval(self,
                                             api_config: Dict[str, Any],
                                             requesting_agent: str) -> Dict[str, Any]:
        """Request Tu Agent approval for API integrations"""
        
        # Prepare approval request
        approval_id = await self.tu_agent.request_approval(
            operation_type=OperationType.API_INTEGRATION,
            description=f"Integrate with {api_config.get('api_name', 'external API')}",
            details={
                **api_config,
                "workflow": "api_integration",
                "external_service": True,
                "timestamp": datetime.utcnow().isoformat()
            },
            requesting_agent=requesting_agent,
            priority=self._determine_priority(api_config)
        )
        
        # Wait for approval
        response = await self._wait_for_approval(approval_id)
        
        return {
            "approved": response.decision == ApprovalDecision.APPROVED,
            "approval_id": approval_id,
            "decision": response.decision.value,
            "reasoning": response.reasoning,
            "conditions": response.conditions,
            "security_requirements": response.conditions  # API-specific security conditions
        }
    
    async def request_workflow_execution_approval(self,
                                                workflow: Dict[str, Any],
                                                requesting_agent: str) -> Dict[str, Any]:
        """Request Tu Agent approval for workflow execution"""
        
        # Analyze workflow complexity
        num_steps = len(workflow.get('steps', []))
        involves_external = any('external' in str(step).lower() for step in workflow.get('steps', []))
        
        # Prepare approval request
        approval_id = await self.tu_agent.request_approval(
            operation_type=OperationType.WORKFLOW_EXECUTION,
            description=workflow.get('name', 'Automated workflow'),
            details={
                **workflow,
                "workflow_type": "automated",
                "num_steps": num_steps,
                "involves_external_services": involves_external,
                "timestamp": datetime.utcnow().isoformat()
            },
            requesting_agent=requesting_agent,
            priority=ApprovalPriority.HIGH if involves_external else ApprovalPriority.NORMAL
        )
        
        # Wait for approval
        response = await self._wait_for_approval(approval_id)
        
        return {
            "approved": response.decision == ApprovalDecision.APPROVED,
            "approval_id": approval_id,
            "decision": response.decision.value,
            "reasoning": response.reasoning,
            "conditions": response.conditions,
            "monitoring_requirements": response.monitoring_requirements
        }
    
    async def request_security_operation_approval(self,
                                                security_op: Dict[str, Any],
                                                requesting_agent: str) -> Dict[str, Any]:
        """Request Tu Agent approval for security operations"""
        
        # Security operations always have critical priority
        approval_id = await self.tu_agent.request_approval(
            operation_type=OperationType.SECURITY_OPERATION,
            description=security_op.get('description', 'Security operation'),
            details={
                **security_op,
                "workflow": "security",
                "critical_operation": True,
                "timestamp": datetime.utcnow().isoformat()
            },
            requesting_agent=requesting_agent,
            priority=ApprovalPriority.CRITICAL
        )
        
        # Wait for approval with extended timeout
        response = await self._wait_for_approval(approval_id, timeout=60)
        
        return {
            "approved": response.decision == ApprovalDecision.APPROVED,
            "approval_id": approval_id,
            "decision": response.decision.value,
            "reasoning": response.reasoning,
            "conditions": response.conditions,
            "security_validation": response.decision == ApprovalDecision.APPROVED,
            "audit_requirements": response.monitoring_requirements
        }
    
    async def request_user_communication_approval(self,
                                                communication: Dict[str, Any],
                                                requesting_agent: str) -> Dict[str, Any]:
        """Request approval for user communications"""
        
        # Check if it's personal communication
        is_personal = any(keyword in str(communication).lower() 
                         for keyword in ['email', 'personal', 'private', 'message'])
        
        # Prepare approval request
        approval_id = await self.tu_agent.request_approval(
            operation_type=OperationType.USER_COMMUNICATION,
            description=communication.get('type', 'User communication'),
            details={
                **communication,
                "workflow": "user_communication",
                "personal_communication": is_personal,
                "timestamp": datetime.utcnow().isoformat()
            },
            requesting_agent=requesting_agent,
            priority=ApprovalPriority.HIGH if is_personal else ApprovalPriority.NORMAL
        )
        
        # Wait for approval
        response = await self._wait_for_approval(approval_id)
        
        # Personal communications require user approval
        if is_personal and response.decision != ApprovalDecision.REJECTED:
            return {
                "approved": False,
                "requires_user_approval": True,
                "approval_id": approval_id,
                "decision": ApprovalDecision.ESCALATE_TO_USER.value,
                "reasoning": "Personal communications require direct user approval",
                "tu_agent_prescreening": response.decision.value
            }
        
        return {
            "approved": response.decision == ApprovalDecision.APPROVED,
            "approval_id": approval_id,
            "decision": response.decision.value,
            "reasoning": response.reasoning,
            "conditions": response.conditions
        }
    
    def _determine_priority(self, request: Dict[str, Any]) -> ApprovalPriority:
        """Determine approval priority based on request characteristics"""
        
        # Check for priority indicators
        if any(keyword in str(request).lower() for keyword in ['urgent', 'critical', 'emergency']):
            return ApprovalPriority.CRITICAL
        elif any(keyword in str(request).lower() for keyword in ['production', 'security', 'sensitive']):
            return ApprovalPriority.HIGH
        elif any(keyword in str(request).lower() for keyword in ['test', 'development', 'documentation']):
            return ApprovalPriority.LOW
        else:
            return ApprovalPriority.NORMAL
    
    async def _wait_for_approval(self, approval_id: str, timeout: int = 30) -> Any:
        """Wait for Tu Agent approval with timeout"""
        start_time = asyncio.get_event_loop().time()
        
        while asyncio.get_event_loop().time() - start_time < timeout:
            response = await self.tu_agent.get_approval_status(approval_id)
            
            if response and response.decision != ApprovalDecision.PENDING_REVIEW:
                return response
            
            await asyncio.sleep(0.5)
        
        # Timeout - return pending status
        from aican.agents.tu_agent_supervisor import ApprovalResponse
        return ApprovalResponse(
            request_id=approval_id,
            decision=ApprovalDecision.PENDING_REVIEW,
            reasoning="Approval request timed out - manual review required"
        )
    
    async def batch_approval_request(self,
                                   requests: List[Dict[str, Any]],
                                   requesting_agent: str) -> List[Dict[str, Any]]:
        """Submit multiple approval requests in batch"""
        
        results = []
        approval_tasks = []
        
        for request in requests:
            operation_type = request.get('operation_type', 'unknown')
            
            if operation_type == 'code_generation':
                task = self.request_code_generation_approval(request, requesting_agent)
            elif operation_type == 'deployment':
                task = self.request_deployment_approval(request, requesting_agent)
            elif operation_type == 'data_operation':
                task = self.request_data_operation_approval(request, requesting_agent)
            elif operation_type == 'api_integration':
                task = self.request_api_integration_approval(request, requesting_agent)
            elif operation_type == 'workflow_execution':
                task = self.request_workflow_execution_approval(request, requesting_agent)
            elif operation_type == 'security':
                task = self.request_security_operation_approval(request, requesting_agent)
            elif operation_type == 'user_communication':
                task = self.request_user_communication_approval(request, requesting_agent)
            else:
                # Generic approval request
                task = self._generic_approval_request(request, requesting_agent)
            
            approval_tasks.append(task)
        
        # Process all requests concurrently
        results = await asyncio.gather(*approval_tasks)
        
        return results
    
    async def _generic_approval_request(self,
                                      request: Dict[str, Any],
                                      requesting_agent: str) -> Dict[str, Any]:
        """Handle generic approval requests"""
        
        # Map to appropriate operation type
        operation_type = OperationType.WORKFLOW_EXECUTION  # Default
        
        approval_id = await self.tu_agent.request_approval(
            operation_type=operation_type,
            description=request.get('description', 'Generic operation'),
            details=request,
            requesting_agent=requesting_agent,
            priority=self._determine_priority(request)
        )
        
        response = await self._wait_for_approval(approval_id)
        
        return {
            "approved": response.decision == ApprovalDecision.APPROVED,
            "approval_id": approval_id,
            "decision": response.decision.value,
            "reasoning": response.reasoning,
            "conditions": response.conditions
        }


# Example usage
async def demonstrate_workflows():
    """Demonstrate Tu Agent workflow integration"""
    
    # Initialize Tu Agent
    tu_agent = TuAgentSupervisor()
    await tu_agent.initialize()
    
    # Create workflow integration
    workflow_integration = TuAgentWorkflowIntegration(tu_agent)
    
    print("🔄 Demonstrating Tu Agent Workflow Integration")
    print("=" * 50)
    
    # Example 1: Code Generation Approval
    print("\n1️⃣ Code Generation Approval")
    code_result = await workflow_integration.request_code_generation_approval(
        code_request={
            "language": "python",
            "purpose": "API endpoint for user authentication",
            "framework": "FastAPI",
            "security_requirements": ["JWT", "rate_limiting"]
        },
        requesting_agent="code_generator"
    )
    print(f"Result: {json.dumps(code_result, indent=2)}")
    
    # Example 2: Deployment Approval
    print("\n2️⃣ Deployment Approval")
    deployment_result = await workflow_integration.request_deployment_approval(
        deployment_config={
            "service": "aikara-karaoke",
            "environment": "production",
            "version": "2.0.0",
            "rollback_plan": True,
            "health_checks": ["api", "database", "cache"]
        },
        requesting_agent="deployment_agent"
    )
    print(f"Result: {json.dumps(deployment_result, indent=2)}")
    
    # Example 3: Data Operation Approval
    print("\n3️⃣ Data Operation Approval")
    data_result = await workflow_integration.request_data_operation_approval(
        data_operation={
            "description": "Process user analytics data",
            "operation": "aggregation",
            "data_source": "user_events",
            "contains_pii": False
        },
        requesting_agent="data_processor"
    )
    print(f"Result: {json.dumps(data_result, indent=2)}")
    
    # Example 4: User Communication (should escalate)
    print("\n4️⃣ User Communication Approval")
    comm_result = await workflow_integration.request_user_communication_approval(
        communication={
            "type": "email",
            "recipient": "user@example.com",
            "subject": "Account update notification",
            "personal": True
        },
        requesting_agent="notification_service"
    )
    print(f"Result: {json.dumps(comm_result, indent=2)}")
    
    # Example 5: Batch Approval
    print("\n5️⃣ Batch Approval Request")
    batch_requests = [
        {
            "operation_type": "code_generation",
            "language": "javascript",
            "purpose": "utility functions"
        },
        {
            "operation_type": "api_integration",
            "api_name": "Stripe API",
            "purpose": "payment processing"
        },
        {
            "operation_type": "workflow_execution",
            "name": "data_backup_workflow",
            "steps": ["snapshot", "upload", "verify"]
        }
    ]
    
    batch_results = await workflow_integration.batch_approval_request(
        batch_requests,
        requesting_agent="automation_service"
    )
    
    for i, result in enumerate(batch_results):
        print(f"\nBatch Request {i+1}:")
        print(f"  Approved: {result['approved']}")
        print(f"  Decision: {result['decision']}")


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run demonstration
    asyncio.run(demonstrate_workflows())