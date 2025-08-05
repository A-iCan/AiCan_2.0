#!/usr/bin/env python3
"""
Tu Agent Communication Interface

Provides standardized communication protocols for agents to interact with Tu Agent
for troubleshooting, approvals, and system coordination.
"""

import asyncio
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

from ..core.message_types import AgentMessage, MessageType


class TuRequestType(Enum):
    TROUBLESHOOTING = "troubleshooting"
    APPROVAL = "approval"
    COORDINATION = "coordination"
    STATUS_UPDATE = "status_update"
    ESCALATION = "escalation"


class TuResponseType(Enum):
    APPROVED = "approved"
    DENIED = "denied"
    INVESTIGATE = "investigate"
    EXECUTE_ACTIONS = "execute_actions"
    ESCALATE_USER = "escalate_user"


@dataclass
class TuRequest:
    """Request structure for Tu Agent communication"""
    request_id: str
    request_type: TuRequestType
    priority: str  # critical, high, medium, low
    agent_name: str
    subject: str
    details: Dict[str, Any]
    suggested_actions: List[str]
    requires_immediate_attention: bool
    timestamp: datetime


@dataclass
class TuResponse:
    """Response structure from Tu Agent"""
    request_id: str
    response_type: TuResponseType
    decision: str
    actions_to_execute: List[str]
    additional_context: Dict[str, Any]
    follow_up_required: bool
    timestamp: datetime


class TuAgentInterface:
    """
    Interface for communicating with Tu Agent for troubleshooting and coordination
    """
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.tu_inbox_path = Path("/Users/nguythe/AiCan_2.0/data/tu_agent/inbox")
        self.tu_outbox_path = Path("/Users/nguythe/AiCan_2.0/data/tu_agent/outbox")
        self.responses_path = Path(f"/Users/nguythe/AiCan_2.0/data/tu_agent/responses/{agent_name}")
        
        # Create directories
        self.tu_inbox_path.mkdir(parents=True, exist_ok=True)
        self.tu_outbox_path.mkdir(parents=True, exist_ok=True)
        self.responses_path.mkdir(parents=True, exist_ok=True)
        
        self.pending_requests = {}
        self.response_timeout = 300  # 5 minutes
    
    async def send_troubleshooting_request(
        self,
        issue_type: str,
        symptoms: List[str],
        logs: List[str],
        suggested_actions: List[str],
        priority: str = "medium"
    ) -> str:
        """Send troubleshooting request to Tu Agent"""
        
        request = TuRequest(
            request_id=f"{self.agent_name}_{int(time.time())}_{issue_type}",
            request_type=TuRequestType.TROUBLESHOOTING,
            priority=priority,
            agent_name=self.agent_name,
            subject=f"Troubleshooting required: {issue_type}",
            details={
                "issue_type": issue_type,
                "symptoms": symptoms,
                "logs": logs,
                "error_analysis": await self._analyze_symptoms(symptoms)
            },
            suggested_actions=suggested_actions,
            requires_immediate_attention=priority in ["critical", "high"],
            timestamp=datetime.now()
        )
        
        await self._send_request(request)
        return request.request_id
    
    async def send_approval_request(
        self,
        action: str,
        rationale: str,
        impact_assessment: Dict[str, Any],
        priority: str = "medium"
    ) -> str:
        """Send approval request to Tu Agent"""
        
        request = TuRequest(
            request_id=f"{self.agent_name}_{int(time.time())}_approval",
            request_type=TuRequestType.APPROVAL,
            priority=priority,
            agent_name=self.agent_name,
            subject=f"Approval required: {action}",
            details={
                "requested_action": action,
                "rationale": rationale,
                "impact_assessment": impact_assessment,
                "risk_level": self._assess_risk_level(action, impact_assessment)
            },
            suggested_actions=[action],
            requires_immediate_attention=priority == "critical",
            timestamp=datetime.now()
        )
        
        await self._send_request(request)
        return request.request_id
    
    async def send_coordination_request(
        self,
        coordination_type: str,
        target_agents: List[str],
        coordination_details: Dict[str, Any],
        priority: str = "medium"
    ) -> str:
        """Send coordination request to Tu Agent"""
        
        request = TuRequest(
            request_id=f"{self.agent_name}_{int(time.time())}_coord",
            request_type=TuRequestType.COORDINATION,
            priority=priority,
            agent_name=self.agent_name,
            subject=f"Coordination required: {coordination_type}",
            details={
                "coordination_type": coordination_type,
                "target_agents": target_agents,
                "coordination_details": coordination_details,
                "expected_outcome": coordination_details.get("expected_outcome", "Unknown")
            },
            suggested_actions=[f"Coordinate with {', '.join(target_agents)}"],
            requires_immediate_attention=False,
            timestamp=datetime.now()
        )
        
        await self._send_request(request)
        return request.request_id
    
    async def send_status_update(
        self,
        status_type: str,
        status_details: Dict[str, Any],
        priority: str = "low"
    ) -> str:
        """Send status update to Tu Agent"""
        
        request = TuRequest(
            request_id=f"{self.agent_name}_{int(time.time())}_status",
            request_type=TuRequestType.STATUS_UPDATE,
            priority=priority,
            agent_name=self.agent_name,
            subject=f"Status update: {status_type}",
            details={
                "status_type": status_type,
                "status_details": status_details,
                "timestamp": datetime.now().isoformat()
            },
            suggested_actions=[],
            requires_immediate_attention=False,
            timestamp=datetime.now()
        )
        
        await self._send_request(request)
        return request.request_id
    
    async def escalate_to_tu(
        self,
        escalation_reason: str,
        context: Dict[str, Any],
        urgency: str = "high"
    ) -> str:
        """Escalate issue to Tu Agent for immediate attention"""
        
        request = TuRequest(
            request_id=f"{self.agent_name}_{int(time.time())}_escalation",
            request_type=TuRequestType.ESCALATION,
            priority="critical" if urgency == "critical" else "high",
            agent_name=self.agent_name,
            subject=f"ESCALATION: {escalation_reason}",
            details={
                "escalation_reason": escalation_reason,
                "context": context,
                "urgency_level": urgency,
                "escalation_time": datetime.now().isoformat()
            },
            suggested_actions=context.get("suggested_actions", []),
            requires_immediate_attention=True,
            timestamp=datetime.now()
        )
        
        await self._send_request(request)
        return request.request_id
    
    async def _send_request(self, request: TuRequest):
        """Send request to Tu Agent inbox"""
        
        # Save request to pending
        self.pending_requests[request.request_id] = request
        
        # Write to Tu Agent inbox
        request_file = self.tu_inbox_path / f"{request.request_id}.json"
        
        with open(request_file, 'w') as f:
            json.dump(asdict(request), f, indent=2, default=str)
        
        # Create high priority marker for urgent requests
        if request.requires_immediate_attention:
            priority_marker = self.tu_inbox_path / f"{request.request_id}.URGENT"
            priority_marker.touch()
        
        print(f"📨 Sent {request.request_type.value} request to Tu Agent: {request.request_id}")
    
    async def wait_for_response(self, request_id: str, timeout: int = None) -> Optional[TuResponse]:
        """Wait for response from Tu Agent"""
        
        timeout = timeout or self.response_timeout
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            response = await self._check_for_response(request_id)
            if response:
                return response
            
            await asyncio.sleep(5)  # Check every 5 seconds
        
        print(f"⏰ Timeout waiting for Tu Agent response to {request_id}")
        return None
    
    async def _check_for_response(self, request_id: str) -> Optional[TuResponse]:
        """Check for response from Tu Agent"""
        
        response_file = self.responses_path / f"{request_id}_response.json"
        
        if response_file.exists():
            try:
                with open(response_file, 'r') as f:
                    response_data = json.load(f)
                
                # Parse response
                response = TuResponse(
                    request_id=response_data['request_id'],
                    response_type=TuResponseType(response_data['response_type']),
                    decision=response_data['decision'],
                    actions_to_execute=response_data['actions_to_execute'],
                    additional_context=response_data.get('additional_context', {}),
                    follow_up_required=response_data.get('follow_up_required', False),
                    timestamp=datetime.fromisoformat(response_data['timestamp'])
                )
                
                # Clean up
                response_file.unlink()
                if request_id in self.pending_requests:
                    del self.pending_requests[request_id]
                
                return response
                
            except Exception as e:
                print(f"❌ Error parsing Tu Agent response: {e}")
                return None
        
        return None
    
    async def get_pending_requests(self) -> List[TuRequest]:
        """Get list of pending requests to Tu Agent"""
        return list(self.pending_requests.values())
    
    async def _analyze_symptoms(self, symptoms: List[str]) -> Dict[str, Any]:
        """Analyze symptoms to provide context for Tu Agent"""
        
        analysis = {
            "severity_indicators": [],
            "common_patterns": [],
            "potential_causes": []
        }
        
        for symptom in symptoms:
            symptom_lower = symptom.lower()
            
            # Severity indicators
            if any(word in symptom_lower for word in ['critical', 'failed', 'crashed', 'down']):
                analysis["severity_indicators"].append("High severity detected")
            
            # Common patterns
            if 'timeout' in symptom_lower:
                analysis["common_patterns"].append("Network/timeout issues")
                analysis["potential_causes"].append("Network connectivity or performance")
            
            if 'memory' in symptom_lower:
                analysis["common_patterns"].append("Memory-related issues")
                analysis["potential_causes"].append("Memory leak or insufficient resources")
            
            if 'permission' in symptom_lower or 'access' in symptom_lower:
                analysis["common_patterns"].append("Access control issues")
                analysis["potential_causes"].append("Permission or authentication problems")
        
        return analysis
    
    def _assess_risk_level(self, action: str, impact_assessment: Dict[str, Any]) -> str:
        """Assess risk level of requested action"""
        
        high_risk_keywords = ['delete', 'remove', 'kill', 'terminate', 'shutdown']
        medium_risk_keywords = ['restart', 'modify', 'update', 'change']
        
        action_lower = action.lower()
        
        if any(keyword in action_lower for keyword in high_risk_keywords):
            return "high"
        elif any(keyword in action_lower for keyword in medium_risk_keywords):
            return "medium"
        else:
            return "low"
    
    async def create_tu_communication_channel(self):
        """Create communication channel with Tu Agent"""
        
        # Create agent-specific directories
        agent_inbox = self.tu_outbox_path / self.agent_name
        agent_inbox.mkdir(exist_ok=True)
        
        # Create status file
        status_file = agent_inbox / "status.json"
        with open(status_file, 'w') as f:
            json.dump({
                "agent_name": self.agent_name,
                "status": "active",
                "last_communication": datetime.now().isoformat(),
                "pending_requests": len(self.pending_requests)
            }, f, indent=2)
        
        print(f"📡 Communication channel established with Tu Agent for {self.agent_name}")


class TuAgentCommunicationMixin:
    """
    Mixin class to add Tu Agent communication capabilities to any agent
    """
    
    def __init_tu_interface__(self, agent_name: str):
        """Initialize Tu Agent interface"""
        self.tu_interface = TuAgentInterface(agent_name)
    
    async def request_tu_troubleshooting(self, issue_type: str, symptoms: List[str], logs: List[str]):
        """Request troubleshooting assistance from Tu Agent"""
        request_id = await self.tu_interface.send_troubleshooting_request(
            issue_type=issue_type,
            symptoms=symptoms,
            logs=logs,
            suggested_actions=self._generate_troubleshooting_actions(issue_type),
            priority="high"
        )
        
        # Wait for Tu Agent response
        response = await self.tu_interface.wait_for_response(request_id)
        
        if response:
            await self._handle_tu_response(response)
            return response
        else:
            print(f"⚠️ No response from Tu Agent for troubleshooting request {request_id}")
            return None
    
    async def request_tu_approval(self, action: str, rationale: str, impact: Dict[str, Any]):
        """Request approval from Tu Agent"""
        request_id = await self.tu_interface.send_approval_request(
            action=action,
            rationale=rationale,
            impact_assessment=impact,
            priority="medium"
        )
        
        response = await self.tu_interface.wait_for_response(request_id)
        
        if response and response.response_type == TuResponseType.APPROVED:
            return True
        else:
            return False
    
    async def escalate_to_tu(self, reason: str, context: Dict[str, Any]):
        """Escalate issue to Tu Agent"""
        request_id = await self.tu_interface.escalate_to_tu(
            escalation_reason=reason,
            context=context,
            urgency="high"
        )
        
        return request_id
    
    def _generate_troubleshooting_actions(self, issue_type: str) -> List[str]:
        """Generate suggested troubleshooting actions"""
        # Override in implementing classes
        return [
            "Check system logs",
            "Verify service status",
            "Test connectivity",
            "Review configuration"
        ]
    
    async def _handle_tu_response(self, response: TuResponse):
        """Handle response from Tu Agent"""
        # Override in implementing classes
        print(f"📥 Received Tu Agent response: {response.decision}")
        
        if response.actions_to_execute:
            print(f"🔧 Tu Agent recommended actions: {', '.join(response.actions_to_execute)}")
        
        if response.follow_up_required:
            print("🔄 Tu Agent requires follow-up")