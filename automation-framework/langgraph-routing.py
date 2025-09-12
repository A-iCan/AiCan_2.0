#!/usr/bin/env python3

"""
LangGraph Routing Logic for AiCan Cloud Relay
Provides intelligent workflow routing and decision-making
"""

import os
import json
import asyncio
import logging
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum

import httpx
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolExecutor, ToolInvocation
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ActionType(Enum):
    """Supported automation actions"""
    SCAFFOLD = "scaffold"
    DEPLOY = "deploy"
    TEST = "test"
    BUILD = "build"
    STATUS = "status"
    HEALTH = "health"
    CUSTOM = "custom"

@dataclass
class AutomationRequest:
    """Structured request for automation"""
    action: ActionType
    parameters: Dict[str, Any]
    priority: int = 5  # 1-10 scale
    timeout: int = 30000  # milliseconds
    retry_count: int = 3
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        self.metadata['created_at'] = datetime.utcnow().isoformat()

@dataclass
class AutomationResult:
    """Result from automation execution"""
    success: bool
    action: ActionType
    output: Optional[str] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

class MCPRelayClient:
    """Client for MCP Cloud Relay API"""
    
    def __init__(self, base_url: str = "http://localhost:8888"):
        self.base_url = base_url
        self.timeout = httpx.Timeout(30.0)
        
    async def execute_aican_workflow(self, workflow: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute AiCan workflow via MCP relay"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/aican/{workflow}",
                    json={"params": params}
                )
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                logger.error(f"Request error for workflow {workflow}: {e}")
                raise
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error for workflow {workflow}: {e.response.status_code}")
                raise
                
    async def execute_custom_command(self, command: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """Execute custom command via MCP relay"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/execute",
                    json={"command": command, "options": options}
                )
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Error executing custom command: {e}")
                raise
                
    async def health_check(self) -> Dict[str, Any]:
        """Check MCP relay health"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/health")
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Health check failed: {e}")
                raise

class AutomationState(BaseModel):
    """State for automation workflow"""
    request: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    
class AiCanAutomationRouter:
    """LangGraph-based router for AiCan automation workflows"""
    
    def __init__(self, mcp_client: MCPRelayClient = None):
        self.mcp_client = mcp_client or MCPRelayClient()
        self.graph = self._build_graph()
        
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(AutomationState)
        
        # Add nodes
        workflow.add_node("validate_request", self._validate_request)
        workflow.add_node("route_action", self._route_action)
        workflow.add_node("execute_scaffold", self._execute_scaffold)
        workflow.add_node("execute_deploy", self._execute_deploy)
        workflow.add_node("execute_test", self._execute_test)
        workflow.add_node("execute_custom", self._execute_custom)
        workflow.add_node("handle_error", self._handle_error)
        workflow.add_node("format_response", self._format_response)
        
        # Set entry point
        workflow.set_entry_point("validate_request")
        
        # Add edges
        workflow.add_edge("validate_request", "route_action")
        
        # Conditional routing based on action type
        workflow.add_conditional_edges(
            "route_action",
            self._route_decision,
            {
                "scaffold": "execute_scaffold",
                "deploy": "execute_deploy", 
                "test": "execute_test",
                "custom": "execute_custom",
                "error": "handle_error"
            }
        )
        
        # All execution nodes go to response formatting
        for node in ["execute_scaffold", "execute_deploy", "execute_test", "execute_custom"]:
            workflow.add_edge(node, "format_response")
            
        workflow.add_edge("handle_error", "format_response")
        workflow.add_edge("format_response", END)
        
        return workflow.compile()
    
    async def _validate_request(self, state: AutomationState) -> Dict[str, Any]:
        """Validate incoming automation request"""
        logger.info("Validating automation request")
        
        if not state.request:
            return {"error": "No request provided"}
            
        required_fields = ["action"]
        for field in required_fields:
            if field not in state.request:
                return {"error": f"Missing required field: {field}"}
        
        # Validate action type
        action = state.request.get("action")
        if action not in [e.value for e in ActionType]:
            return {"error": f"Invalid action: {action}. Supported: {[e.value for e in ActionType]}"}
            
        logger.info(f"Request validated successfully: {action}")
        return state.dict()
    
    def _route_decision(self, state: AutomationState) -> str:
        """Decide which execution path to take"""
        if state.error:
            return "error"
            
        action = state.request.get("action")
        logger.info(f"Routing to action: {action}")
        
        # Map actions to execution nodes
        action_mapping = {
            ActionType.SCAFFOLD.value: "scaffold",
            ActionType.DEPLOY.value: "deploy",
            ActionType.TEST.value: "test",
            ActionType.BUILD.value: "custom",  # Build uses custom execution
            ActionType.STATUS.value: "custom",
            ActionType.HEALTH.value: "custom",
            ActionType.CUSTOM.value: "custom"
        }
        
        return action_mapping.get(action, "error")
    
    async def _route_action(self, state: AutomationState) -> Dict[str, Any]:
        """Route action - no processing needed"""
        return state.dict()
    
    async def _execute_scaffold(self, state: AutomationState) -> Dict[str, Any]:
        """Execute scaffold workflow"""
        logger.info("Executing scaffold workflow")
        
        try:
            params = state.request.get("parameters", {})
            result = await self.mcp_client.execute_aican_workflow("scaffold", params)
            
            return {
                **state.dict(),
                "result": result
            }
        except Exception as e:
            logger.error(f"Scaffold execution failed: {e}")
            return {
                **state.dict(),
                "error": str(e)
            }
    
    async def _execute_deploy(self, state: AutomationState) -> Dict[str, Any]:
        """Execute deploy workflow"""
        logger.info("Executing deploy workflow")
        
        try:
            params = state.request.get("parameters", {})
            result = await self.mcp_client.execute_aican_workflow("deploy", params)
            
            return {
                **state.dict(),
                "result": result
            }
        except Exception as e:
            logger.error(f"Deploy execution failed: {e}")
            return {
                **state.dict(),
                "error": str(e)
            }
    
    async def _execute_test(self, state: AutomationState) -> Dict[str, Any]:
        """Execute test workflow"""
        logger.info("Executing test workflow")
        
        try:
            params = state.request.get("parameters", {})
            result = await self.mcp_client.execute_aican_workflow("test", params)
            
            return {
                **state.dict(),
                "result": result
            }
        except Exception as e:
            logger.error(f"Test execution failed: {e}")
            return {
                **state.dict(),
                "error": str(e)
            }
    
    async def _execute_custom(self, state: AutomationState) -> Dict[str, Any]:
        """Execute custom command"""
        logger.info("Executing custom command")
        
        try:
            command = state.request.get("command")
            if not command:
                # For non-custom actions, build the command
                action = state.request.get("action")
                params = state.request.get("parameters", {})
                
                if action == "build":
                    target = params.get("target", "development")
                    command = f"./bin/aican build {target}"
                elif action == "status":
                    command = "./bin/aican status"
                elif action == "health":
                    command = "./scripts/comprehensive_health_check.sh"
                else:
                    raise ValueError(f"Cannot build command for action: {action}")
            
            options = state.request.get("options", {})
            result = await self.mcp_client.execute_custom_command(command, options)
            
            return {
                **state.dict(),
                "result": result
            }
        except Exception as e:
            logger.error(f"Custom execution failed: {e}")
            return {
                **state.dict(),
                "error": str(e)
            }
    
    async def _handle_error(self, state: AutomationState) -> Dict[str, Any]:
        """Handle execution errors with retry logic"""
        logger.error(f"Handling error: {state.error}")
        
        # Check retry logic
        if state.retry_count < state.max_retries:
            logger.info(f"Retrying... attempt {state.retry_count + 1}/{state.max_retries}")
            
            # Increment retry count and try again
            new_state = AutomationState(
                **state.dict(),
                retry_count=state.retry_count + 1,
                error=None  # Clear error for retry
            )
            
            # Route back to action execution
            return await self._route_action(new_state)
        
        logger.error("Max retries exceeded")
        return state.dict()
    
    async def _format_response(self, state: AutomationState) -> Dict[str, Any]:
        """Format final response"""
        logger.info("Formatting response")
        
        if state.error:
            return {
                "success": False,
                "error": state.error,
                "retry_count": state.retry_count,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        return {
            "success": True,
            "action": state.request.get("action"),
            "result": state.result,
            "retry_count": state.retry_count,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process automation request through LangGraph"""
        logger.info(f"Processing automation request: {request.get('action', 'unknown')}")
        
        initial_state = AutomationState(request=request)
        
        try:
            final_state = await self.graph.ainvoke(initial_state.dict())
            return final_state
        except Exception as e:
            logger.error(f"Graph execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }

# Example usage and testing
async def main():
    """Test the automation router"""
    router = AiCanAutomationRouter()
    
    # Test requests
    test_requests = [
        {
            "action": "scaffold",
            "parameters": {"featureName": "user-auth"}
        },
        {
            "action": "test",
            "parameters": {"testSuite": "unit"}
        },
        {
            "action": "custom",
            "command": "echo 'Hello from LangGraph!'",
            "options": {"timeout": 5000}
        }
    ]
    
    for request in test_requests:
        print(f"\n🔄 Testing request: {request}")
        result = await router.process_request(request)
        print(f"✅ Result: {json.dumps(result, indent=2)}")

if __name__ == "__main__":
    asyncio.run(main())