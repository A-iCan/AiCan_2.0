#!/usr/bin/env python3
"""
Tu Agent Supervisor System
AiCan 2.0 - Primary approval authority with full system access

Chain of Command Implementation:
Claude Code → Tu Agent → User
- Tu Agent has full access to all system data, resources, API keys, and secrets
- All technical operations must be approved by Tu Agent before user interaction
- Sequential task processing ensures proper oversight and control

Tu Agent Authorization Scope:
- Code generation, modification, and deployment
- API integrations and external service calls
- File system operations and repository management
- Data processing and analysis tasks
- Automated workflows and system operations
- Infrastructure and deployment changes
- All technical operations and decisions
"""

import asyncio
import json
import logging
import time
import threading
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Set, Callable, Union
from dataclasses import dataclass, field
from uuid import uuid4
from collections import deque

from aican.orchestrator.core import BaseAgent, AiCanOrchestrator
from aican.workflows.eight_phase_pipeline import EightPhaseWorkflowPipeline
from aican.agents.dynamic_agent_system import DynamicAgentSelectionSystem
from aican.memory.hybrid_memory_system import HybridMemorySystem
from aican.communication.protocol_layer import ProtocolBasedCommunicationLayer


class ApprovalDecision(Enum):
    """Tu Agent approval decisions"""
    APPROVED = "approved"
    REJECTED = "rejected"  
    REQUIRES_MODIFICATION = "requires_modification"
    ESCALATE_TO_USER = "escalate_to_user"
    PENDING_REVIEW = "pending_review"


class OperationType(Enum):
    """Types of operations requiring approval"""
    CODE_GENERATION = auto()
    CODE_MODIFICATION = auto()
    FILE_SYSTEM_OPERATION = auto()
    API_INTEGRATION = auto()
    DATA_PROCESSING = auto()
    WORKFLOW_EXECUTION = auto()
    INFRASTRUCTURE_CHANGE = auto()
    DEPLOYMENT_OPERATION = auto()
    SECURITY_OPERATION = auto()
    USER_COMMUNICATION = auto()


class ApprovalPriority(Enum):
    """Priority levels for approval requests"""
    CRITICAL = "critical"    # Security, data integrity
    HIGH = "high"           # Production deployments
    NORMAL = "normal"       # Standard operations
    LOW = "low"            # Documentation, minor changes


@dataclass
class ApprovalRequest:
    """Request for Tu Agent approval"""
    request_id: str
    operation_type: OperationType
    priority: ApprovalPriority
    description: str
    details: Dict[str, Any]
    requesting_agent: str
    timestamp: datetime
    deadline: Optional[datetime] = None
    context: Dict[str, Any] = field(default_factory=dict)
    security_implications: List[str] = field(default_factory=list)
    risk_assessment: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ApprovalResponse:
    """Tu Agent approval response"""
    request_id: str
    decision: ApprovalDecision
    reasoning: str
    conditions: List[str] = field(default_factory=list)
    modifications_required: List[str] = field(default_factory=list)
    approved_by: str = "tu_agent"
    timestamp: datetime = field(default_factory=datetime.now)
    validity_duration: Optional[timedelta] = None
    monitoring_requirements: List[str] = field(default_factory=list)


class TuAgentSupervisor(BaseAgent):
    """
    Tu Agent - Primary approval authority for AiCan 2.0 system
    
    Implements the sequential chain of command:
    Claude Code → Tu Agent → User (for restricted operations only)
    """
    
    def __init__(self):
        super().__init__("tu_agent_supervisor")
        self.logger = logging.getLogger(__name__)
        
        # Thread-safe locks for shared state
        self._pending_lock = threading.RLock()
        self._history_lock = threading.RLock()
        self._metrics_lock = threading.RLock()
        self._sessions_lock = threading.RLock()
        
        # Approval system components with bounded collections
        self.pending_requests: Dict[str, ApprovalRequest] = {}
        self.approval_history: deque = deque(maxlen=10000)  # Bounded history
        self.approval_policies: Dict[OperationType, Dict[str, Any]] = {}
        
        # System access and monitoring
        self.system_access_level = "FULL"  # Full system access
        self.monitored_operations: Set[str] = set()
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        
        # Performance metrics
        self.metrics = {
            "total_requests": 0,
            "approved_requests": 0,
            "rejected_requests": 0,
            "escalated_requests": 0,
            "average_response_time": 0.0,
            "security_incidents_prevented": 0
        }
        
        # Integration points
        self.orchestrator: Optional[AiCanOrchestrator] = None
        self.workflow_pipeline: Optional[EightPhaseWorkflowPipeline] = None
        self.agent_system: Optional[DynamicAgentSelectionSystem] = None
        self.memory_system: Optional[HybridMemorySystem] = None
        self.communication_layer: Optional[ProtocolBasedCommunicationLayer] = None
        
        # Decision-making components
        self.risk_analyzer = TuRiskAnalyzer()
        self.policy_engine = TuPolicyEngine()
        self.security_monitor = TuSecurityMonitor()
        
    async def initialize(self):
        """Initialize Tu Agent with full system access"""
        await super().initialize()
        
        # Load approval policies
        await self._load_approval_policies()
        
        # Initialize security monitoring
        await self.security_monitor.initialize()
        
        # Set up risk analysis
        await self.risk_analyzer.initialize()
        
        # Initialize policy engine
        await self.policy_engine.initialize()
        
        self.is_active = True
        self.logger.info("Tu Agent Supervisor initialized with full system access")
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process tasks through Tu Agent approval workflow"""
        task_type = task.get("type", "unknown")
        
        if task_type == "approval_request":
            return await self._handle_approval_request(task)
        elif task_type == "system_monitoring":
            return await self._handle_system_monitoring(task)
        elif task_type == "policy_update":
            return await self._handle_policy_update(task)
        else:
            return await self._handle_general_task(task)
    
    async def get_capabilities(self) -> List[str]:
        """Get Tu Agent capabilities"""
        return [
            "system_approval_authority",
            "full_system_access",
            "security_monitoring",
            "risk_assessment",
            "policy_enforcement",
            "workflow_orchestration",
            "agent_supervision",
            "infrastructure_management",
            "deployment_authorization",
            "data_access_control"
        ]
    
    async def request_approval(self, 
                             operation_type: OperationType,
                             description: str,
                             details: Dict[str, Any],
                             requesting_agent: str,
                             priority: ApprovalPriority = ApprovalPriority.NORMAL,
                             deadline: Optional[datetime] = None) -> str:
        """Request approval from Tu Agent"""
        
        request_id = str(uuid4())
        
        # Create approval request
        request = ApprovalRequest(
            request_id=request_id,
            operation_type=operation_type,
            priority=priority,
            description=description,
            details=details,
            requesting_agent=requesting_agent,
            timestamp=datetime.now(),
            deadline=deadline
        )
        
        # Perform risk assessment
        request.risk_assessment = await self.risk_analyzer.assess_risk(request)
        request.security_implications = await self.security_monitor.analyze_security_implications(request)
        
        # Store request with thread safety
        with self._pending_lock:
            self.pending_requests[request_id] = request
        
        with self._metrics_lock:
            self.metrics["total_requests"] += 1
        
        # Log approval request
        self.logger.info(f"Approval request {request_id} from {requesting_agent}: {description}")
        
        # Process approval based on priority
        if priority == ApprovalPriority.CRITICAL:
            # Immediate processing for critical requests
            response = await self._process_approval_request(request)
            return response.request_id
        else:
            # Queue for processing
            asyncio.create_task(self._process_approval_request(request))
            return request_id
    
    async def get_approval_status(self, request_id: str) -> Optional[ApprovalResponse]:
        """Get approval status for a request"""
        # Check approval history with thread safety
        with self._history_lock:
            for response in self.approval_history:
                if response.request_id == request_id:
                    return response
        
        # Check if still pending
        with self._pending_lock:
            if request_id in self.pending_requests:
                return ApprovalResponse(
                    request_id=request_id,
                    decision=ApprovalDecision.PENDING_REVIEW,
                    reasoning="Request is pending Tu Agent review"
                )
        
        return None
    
    async def _handle_approval_request(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle approval request task"""
        operation_type = OperationType(task.get("operation_type"))
        description = task.get("description", "")
        details = task.get("details", {})
        requesting_agent = task.get("requesting_agent", "unknown")
        priority = ApprovalPriority(task.get("priority", "normal"))
        
        request_id = await self.request_approval(
            operation_type=operation_type,
            description=description,
            details=details,
            requesting_agent=requesting_agent,
            priority=priority
        )
        
        # Wait for approval if synchronous request
        if task.get("wait_for_approval", False):
            timeout = task.get("timeout", 30)
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                response = await self.get_approval_status(request_id)
                if response and response.decision != ApprovalDecision.PENDING_REVIEW:
                    return {
                        "status": "completed",
                        "approval_response": {
                            "request_id": response.request_id,
                            "decision": response.decision.value,
                            "reasoning": response.reasoning,
                            "conditions": response.conditions,
                            "modifications_required": response.modifications_required
                        }
                    }
                await asyncio.sleep(0.5)
            
            return {
                "status": "timeout",
                "message": "Approval request timed out",
                "request_id": request_id
            }
        
        return {
            "status": "submitted",
            "request_id": request_id,
            "message": "Approval request submitted to Tu Agent"
        }
    
    async def _process_approval_request(self, request: ApprovalRequest) -> ApprovalResponse:
        """Process approval request with Tu Agent decision logic"""
        start_time = time.time()
        
        try:
            # Apply policy evaluation
            policy_result = await self.policy_engine.evaluate_request(request)
            
            # Determine approval decision
            decision = await self._make_approval_decision(request, policy_result)
            
            # Create response
            response = ApprovalResponse(
                request_id=request.request_id,
                decision=decision,
                reasoning=await self._generate_approval_reasoning(request, policy_result, decision)
            )
            
            # Add conditions and modifications if needed
            if decision == ApprovalDecision.REQUIRES_MODIFICATION:
                response.modifications_required = await self._generate_required_modifications(request)
            elif decision == ApprovalDecision.APPROVED:
                response.conditions = await self._generate_approval_conditions(request)
                response.monitoring_requirements = await self._generate_monitoring_requirements(request)
            
            # Store response and update metrics with thread safety
            with self._history_lock:
                self.approval_history.append(response)
            
            with self._pending_lock:
                if request.request_id in self.pending_requests:
                    del self.pending_requests[request.request_id]
            
            # Update metrics with thread safety
            with self._metrics_lock:
                if decision == ApprovalDecision.APPROVED:
                    self.metrics["approved_requests"] += 1
                elif decision == ApprovalDecision.REJECTED:
                    self.metrics["rejected_requests"] += 1
                elif decision == ApprovalDecision.ESCALATE_TO_USER:
                    self.metrics["escalated_requests"] += 1
                
                response_time = time.time() - start_time
                self.metrics["average_response_time"] = (
                    (self.metrics["average_response_time"] * (self.metrics["total_requests"] - 1) + response_time) /
                    self.metrics["total_requests"]
                )
            
            # Log decision
            self.logger.info(f"Tu Agent decision for {request.request_id}: {decision.value} - {response.reasoning}")
            
            # Notify requesting agent
            await self._notify_requesting_agent(request, response)
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error processing approval request {request.request_id}: {e}")
            
            # Create error response with thread safety
            error_response = ApprovalResponse(
                request_id=request.request_id,
                decision=ApprovalDecision.REJECTED,
                reasoning=f"Processing error: {str(e)}"
            )
            
            with self._history_lock:
                self.approval_history.append(error_response)
            
            with self._pending_lock:
                if request.request_id in self.pending_requests:
                    del self.pending_requests[request.request_id]
            
            return error_response
    
    async def _make_approval_decision(self, 
                                    request: ApprovalRequest, 
                                    policy_result: Dict[str, Any]) -> ApprovalDecision:
        """Make approval decision using Tu Agent logic"""
        
        # Check for automatic rejections
        if policy_result.get("auto_reject", False):
            return ApprovalDecision.REJECTED
        
        # Check security implications
        if request.security_implications:
            high_risk_implications = [
                imp for imp in request.security_implications 
                if "critical" in imp.lower() or "security" in imp.lower()
            ]
            if high_risk_implications:
                # Security-sensitive operations require careful review
                if request.priority == ApprovalPriority.CRITICAL:
                    # Allow critical security operations with monitoring
                    return ApprovalDecision.APPROVED
                else:
                    return ApprovalDecision.REQUIRES_MODIFICATION
        
        # Check risk assessment
        risk_score = request.risk_assessment.get("overall_risk", 0.0)
        
        if risk_score >= 0.8:
            return ApprovalDecision.REJECTED
        elif risk_score >= 0.6:
            return ApprovalDecision.REQUIRES_MODIFICATION
        elif risk_score >= 0.4:
            return ApprovalDecision.APPROVED  # With conditions
        else:
            return ApprovalDecision.APPROVED
    
    async def _generate_approval_reasoning(self, 
                                         request: ApprovalRequest,
                                         policy_result: Dict[str, Any],
                                         decision: ApprovalDecision) -> str:
        """Generate reasoning for approval decision"""
        
        base_reasoning = f"Tu Agent evaluation of {request.operation_type.name} operation"
        
        if decision == ApprovalDecision.APPROVED:
            return f"{base_reasoning}: Operation approved. Risk level acceptable, security requirements met."
        elif decision == ApprovalDecision.REJECTED:
            risk_score = request.risk_assessment.get("overall_risk", 0.0)
            return f"{base_reasoning}: Operation rejected. High risk score ({risk_score:.2f}) or policy violation."
        elif decision == ApprovalDecision.REQUIRES_MODIFICATION:
            return f"{base_reasoning}: Operation requires modifications to meet security and policy requirements."
        elif decision == ApprovalDecision.ESCALATE_TO_USER:
            return f"{base_reasoning}: Operation requires direct user approval due to sensitivity."
        else:
            return f"{base_reasoning}: Operation pending review."
    
    async def _generate_required_modifications(self, request: ApprovalRequest) -> List[str]:
        """Generate required modifications for approval"""
        modifications = []
        
        # Security-based modifications
        if request.security_implications:
            modifications.append("Add security validation checks")
            modifications.append("Implement audit logging")
        
        # Risk-based modifications
        risk_score = request.risk_assessment.get("overall_risk", 0.0)
        if risk_score > 0.5:
            modifications.append("Add rollback mechanism")
            modifications.append("Implement staged deployment")
        
        # Operation-specific modifications
        if request.operation_type == OperationType.CODE_MODIFICATION:
            modifications.append("Add code review requirements")
            modifications.append("Include test coverage validation")
        elif request.operation_type == OperationType.DEPLOYMENT_OPERATION:
            modifications.append("Add deployment monitoring")
            modifications.append("Implement health checks")
        
        return modifications
    
    async def _generate_approval_conditions(self, request: ApprovalRequest) -> List[str]:
        """Generate conditions for approved operations"""
        conditions = []
        
        # Always require monitoring for approved operations
        conditions.append("Operation must be monitored by Tu Agent")
        
        # Add operation-specific conditions
        if request.operation_type == OperationType.INFRASTRUCTURE_CHANGE:
            conditions.append("Changes must be reversible")
            conditions.append("Backup required before execution")
        elif request.operation_type == OperationType.API_INTEGRATION:
            conditions.append("API calls must be rate-limited")
            conditions.append("Error handling must be implemented")
        
        return conditions
    
    async def _generate_monitoring_requirements(self, request: ApprovalRequest) -> List[str]:
        """Generate monitoring requirements for approved operations"""
        monitoring = []
        
        # Standard monitoring
        monitoring.append("Log all operation activities")
        monitoring.append("Track execution metrics")
        
        # Operation-specific monitoring
        if request.operation_type in [OperationType.DEPLOYMENT_OPERATION, OperationType.INFRASTRUCTURE_CHANGE]:
            monitoring.append("Monitor system health metrics")
            monitoring.append("Alert on anomalies")
        
        return monitoring
    
    async def _notify_requesting_agent(self, request: ApprovalRequest, response: ApprovalResponse):
        """Notify requesting agent of approval decision"""
        if self.communication_layer:
            try:
                await self.communication_layer.send_message(
                    recipient=request.requesting_agent,
                    message={
                        "type": "approval_response",
                        "request_id": request.request_id,
                        "decision": response.decision.value,
                        "reasoning": response.reasoning,
                        "conditions": response.conditions,
                        "modifications_required": response.modifications_required
                    },
                    priority="high"
                )
            except Exception as e:
                self.logger.error(f"Failed to notify requesting agent {request.requesting_agent}: {e}")
    
    async def _load_approval_policies(self):
        """Load approval policies for different operation types"""
        
        # Define default policies
        self.approval_policies = {
            OperationType.CODE_GENERATION: {
                "auto_approve_threshold": 0.3,
                "require_review_threshold": 0.6,
                "required_checks": ["syntax_validation", "security_scan"]
            },
            OperationType.CODE_MODIFICATION: {
                "auto_approve_threshold": 0.2,
                "require_review_threshold": 0.5,
                "required_checks": ["diff_analysis", "impact_assessment", "test_coverage"]
            },
            OperationType.FILE_SYSTEM_OPERATION: {
                "auto_approve_threshold": 0.4,
                "require_review_threshold": 0.7,
                "required_checks": ["permission_validation", "backup_verification"]
            },
            OperationType.API_INTEGRATION: {
                "auto_approve_threshold": 0.3,
                "require_review_threshold": 0.6,
                "required_checks": ["authentication_check", "rate_limit_validation"]
            },
            OperationType.DEPLOYMENT_OPERATION: {
                "auto_approve_threshold": 0.1,
                "require_review_threshold": 0.4,
                "required_checks": ["staging_validation", "rollback_plan", "monitoring_setup"]
            },
            OperationType.SECURITY_OPERATION: {
                "auto_approve_threshold": 0.0,  # Always require review
                "require_review_threshold": 0.0,
                "required_checks": ["security_impact_analysis", "audit_trail"]
            }
        }
        
        self.logger.info("Tu Agent approval policies loaded")
    
    async def _handle_system_monitoring(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle system monitoring tasks"""
        monitoring_type = task.get("monitoring_type", "general")
        
        if monitoring_type == "agent_performance":
            return await self._monitor_agent_performance()
        elif monitoring_type == "system_health":
            return await self._monitor_system_health()
        elif monitoring_type == "security_status":
            return await self._monitor_security_status()
        else:
            return {"status": "unknown_monitoring_type"}
    
    async def _monitor_agent_performance(self) -> Dict[str, Any]:
        """Monitor agent performance across the system"""
        if not self.agent_system:
            return {"error": "Agent system not available"}
        
        # Get agent performance metrics
        agents = await self.agent_system.get_all_agents()
        performance_data = {}
        
        for agent in agents:
            agent_metrics = await self.agent_system.get_agent_metrics(agent.agent_id)
            performance_data[agent.agent_id] = {
                "status": agent.status,
                "success_rate": agent_metrics.get("success_rate", 0.0),
                "average_response_time": agent_metrics.get("avg_response_time", 0.0),
                "total_tasks": agent_metrics.get("total_tasks", 0)
            }
        
        return {
            "status": "completed",
            "monitoring_type": "agent_performance",
            "data": performance_data,
            "timestamp": datetime.now().isoformat()
        }
    
    async def _monitor_system_health(self) -> Dict[str, Any]:
        """Monitor overall system health"""
        health_data = {
            "tu_agent_status": "active",
            "pending_approvals": len(self.pending_requests),
            "approval_metrics": self.metrics,
            "system_load": "normal",  # Would integrate with actual system monitoring
            "memory_usage": "acceptable",
            "active_workflows": len(self.active_sessions)
        }
        
        return {
            "status": "completed",
            "monitoring_type": "system_health",
            "data": health_data,
            "timestamp": datetime.now().isoformat()
        }
    
    async def _monitor_security_status(self) -> Dict[str, Any]:
        """Monitor security status"""
        security_data = await self.security_monitor.get_security_status()
        
        return {
            "status": "completed",
            "monitoring_type": "security_status",
            "data": security_data,
            "timestamp": datetime.now().isoformat()
        }
    
    async def _handle_policy_update(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle policy update tasks"""
        policy_type = task.get("policy_type")
        policy_data = task.get("policy_data", {})
        
        if policy_type in self.approval_policies:
            self.approval_policies[policy_type].update(policy_data)
            
            return {
                "status": "completed",
                "message": f"Policy {policy_type} updated successfully"
            }
        else:
            return {
                "status": "error",
                "message": f"Unknown policy type: {policy_type}"
            }
    
    async def _handle_general_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle general tasks"""
        task_description = task.get("description", "")
        
        # Tu Agent can handle general coordination and oversight tasks
        return {
            "status": "completed",
            "message": f"Tu Agent processed task: {task_description}",
            "timestamp": datetime.now().isoformat()
        }
    
    def get_approval_metrics(self) -> Dict[str, Any]:
        """Get approval system metrics"""
        with self._metrics_lock:
            metrics_copy = self.metrics.copy()
        
        with self._pending_lock:
            pending_count = len(self.pending_requests)
        
        with self._history_lock:
            history_count = len(self.approval_history)
        
        with self._sessions_lock:
            sessions_count = len(self.active_sessions)
        
        return {
            "metrics": metrics_copy,
            "pending_requests": pending_count,
            "total_history": history_count,
            "active_sessions": sessions_count,
            "policies_loaded": len(self.approval_policies)
        }


class TuRiskAnalyzer:
    """Risk analysis component for Tu Agent"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.risk_factors = {}
    
    async def initialize(self):
        """Initialize risk analyzer"""
        self.risk_factors = {
            "security_impact": 0.3,
            "system_stability": 0.25,
            "data_integrity": 0.2,
            "user_impact": 0.15,
            "reversibility": 0.1
        }
        self.logger.info("Tu Risk Analyzer initialized")
    
    async def assess_risk(self, request: ApprovalRequest) -> Dict[str, Any]:
        """Assess risk for approval request"""
        risk_scores = {}
        
        # Assess security impact
        risk_scores["security_impact"] = self._assess_security_risk(request)
        
        # Assess system stability
        risk_scores["system_stability"] = self._assess_stability_risk(request)
        
        # Assess data integrity
        risk_scores["data_integrity"] = self._assess_data_risk(request)
        
        # Assess user impact
        risk_scores["user_impact"] = self._assess_user_impact(request)
        
        # Assess reversibility
        risk_scores["reversibility"] = self._assess_reversibility(request)
        
        # Calculate overall risk
        overall_risk = sum(
            risk_scores[factor] * weight 
            for factor, weight in self.risk_factors.items()
        )
        
        return {
            "individual_scores": risk_scores,
            "overall_risk": overall_risk,
            "risk_level": self._categorize_risk(overall_risk),
            "risk_factors": list(self.risk_factors.keys())
        }
    
    def _assess_security_risk(self, request: ApprovalRequest) -> float:
        """Assess security risk"""
        if request.operation_type == OperationType.SECURITY_OPERATION:
            return 0.8  # High security risk
        elif "security" in request.description.lower():
            return 0.6
        elif request.operation_type in [OperationType.API_INTEGRATION, OperationType.DEPLOYMENT_OPERATION]:
            return 0.4
        else:
            return 0.2
    
    def _assess_stability_risk(self, request: ApprovalRequest) -> float:
        """Assess system stability risk"""
        if request.operation_type == OperationType.INFRASTRUCTURE_CHANGE:
            return 0.7
        elif request.operation_type == OperationType.DEPLOYMENT_OPERATION:
            return 0.5
        elif request.operation_type == OperationType.CODE_MODIFICATION:
            return 0.3
        else:
            return 0.1
    
    def _assess_data_risk(self, request: ApprovalRequest) -> float:
        """Assess data integrity risk"""
        if request.operation_type == OperationType.DATA_PROCESSING:
            return 0.6
        elif "data" in request.description.lower():
            return 0.4
        else:
            return 0.1
    
    def _assess_user_impact(self, request: ApprovalRequest) -> float:
        """Assess user impact"""
        if request.operation_type == OperationType.USER_COMMUNICATION:
            return 0.3  # Direct user interaction
        elif request.operation_type == OperationType.DEPLOYMENT_OPERATION:
            return 0.5  # May affect user experience
        else:
            return 0.2
    
    def _assess_reversibility(self, request: ApprovalRequest) -> float:
        """Assess operation reversibility"""
        if request.operation_type == OperationType.INFRASTRUCTURE_CHANGE:
            return 0.8  # Hard to reverse
        elif request.operation_type == OperationType.DEPLOYMENT_OPERATION:
            return 0.4  # Can be rolled back
        else:
            return 0.2  # Generally reversible
    
    def _categorize_risk(self, risk_score: float) -> str:
        """Categorize risk level"""
        if risk_score >= 0.8:
            return "CRITICAL"
        elif risk_score >= 0.6:
            return "HIGH"
        elif risk_score >= 0.4:
            return "MEDIUM"
        elif risk_score >= 0.2:
            return "LOW"
        else:
            return "MINIMAL"


class TuPolicyEngine:
    """Policy evaluation engine for Tu Agent"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.policies = {}
    
    async def initialize(self):
        """Initialize policy engine"""
        self.logger.info("Tu Policy Engine initialized")
    
    async def evaluate_request(self, request: ApprovalRequest) -> Dict[str, Any]:
        """Evaluate request against policies"""
        # Simple policy evaluation
        return {
            "compliant": True,
            "violations": [],
            "recommendations": [],
            "auto_reject": False
        }


class TuSecurityMonitor:
    """Security monitoring component for Tu Agent"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.security_events = []
    
    async def initialize(self):
        """Initialize security monitor"""
        self.logger.info("Tu Security Monitor initialized")
    
    async def analyze_security_implications(self, request: ApprovalRequest) -> List[str]:
        """Analyze security implications of request"""
        implications = []
        
        if request.operation_type == OperationType.SECURITY_OPERATION:
            implications.append("Direct security operation - requires careful review")
        
        if "password" in request.description.lower() or "secret" in request.description.lower():
            implications.append("Involves sensitive credentials")
        
        if request.operation_type == OperationType.API_INTEGRATION:
            implications.append("External API access - potential data exposure")
        
        return implications
    
    async def get_security_status(self) -> Dict[str, Any]:
        """Get current security status"""
        return {
            "security_level": "NORMAL",
            "active_threats": 0,
            "recent_events": len(self.security_events),
            "security_policies_active": True
        }


# Factory function
def create_tu_agent_supervisor() -> TuAgentSupervisor:
    """Create Tu Agent Supervisor with full system access"""
    return TuAgentSupervisor()


# Integration helper
async def integrate_tu_agent_with_system(
    tu_agent: TuAgentSupervisor,
    orchestrator: AiCanOrchestrator,
    workflow_pipeline: EightPhaseWorkflowPipeline,
    agent_system: DynamicAgentSelectionSystem,
    memory_system: Optional[HybridMemorySystem] = None,
    communication_layer: Optional[ProtocolBasedCommunicationLayer] = None
):
    """Integrate Tu Agent with the AiCan system"""
    
    # Set system references
    tu_agent.orchestrator = orchestrator
    tu_agent.workflow_pipeline = workflow_pipeline
    tu_agent.agent_system = agent_system
    tu_agent.memory_system = memory_system
    tu_agent.communication_layer = communication_layer
    
    # Register Tu Agent with orchestrator
    orchestrator.register_agent("tu_agent_supervisor", tu_agent)
    
    # Initialize Tu Agent
    await tu_agent.initialize()
    
    # Set up approval workflows in the system
    # This would integrate with the actual workflow pipeline
    
    logging.getLogger(__name__).info("Tu Agent integrated with AiCan system")


if __name__ == "__main__":
    # Example usage
    async def example_tu_agent_usage():
        tu_agent = create_tu_agent_supervisor()
        await tu_agent.initialize()
        
        # Example approval request
        request_id = await tu_agent.request_approval(
            operation_type=OperationType.CODE_GENERATION,
            description="Generate Python function for data processing",
            details={"language": "python", "function_type": "data_processing"},
            requesting_agent="code_generator_agent",
            priority=ApprovalPriority.NORMAL
        )
        
        # Wait for approval
        await asyncio.sleep(2)
        response = await tu_agent.get_approval_status(request_id)
        
        print(f"Approval decision: {response.decision.value}")
        print(f"Reasoning: {response.reasoning}")
        
        return response
    
    asyncio.run(example_tu_agent_usage())