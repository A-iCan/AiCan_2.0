#!/usr/bin/env python3
"""
Tu Agent Refactored - Pure Master Orchestrator

Tu Agent is now a pure orchestrator that delegates all integration tasks
to specialized agents, maintaining clean separation of concerns.
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional, Union
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

# Add path for aican modules
import sys
sys.path.append('/Users/nguythe/AiCan_2.0/packages/aican-core')

from agents.specialized import BaseSpecializedAgent
from agents.state.models import AiCanAgentState, create_initial_state
from notion_integration_agent import NotionIntegrationAgent


class TaskType(Enum):
    """Types of tasks Tu can orchestrate"""
    CODE_GENERATION = "code_generation"
    CODE_REVIEW = "code_review"
    DOCUMENTATION = "documentation"
    TESTING = "testing"
    DEPLOYMENT = "deployment"
    MONITORING = "monitoring"
    DATA_ANALYSIS = "data_analysis"
    RESEARCH = "research"
    WORKFLOW_SYNC = "workflow_sync"
    INTEGRATION = "integration"
    ORCHESTRATION = "orchestration"


@dataclass
class TaskAnalysis:
    """Analysis of a task to determine routing"""
    primary_type: TaskType
    specialized_agents: List[str]
    confidence: float
    requires_notion: bool
    complexity: str  # simple, moderate, complex
    estimated_duration: int  # seconds


class TuMasterOrchestrator(BaseSpecializedAgent):
    """
    Tu - Master Orchestrator (Refactored)
    
    Pure orchestration agent that delegates all specialized tasks
    to appropriate agents without performing the tasks itself.
    """
    
    def __init__(self, agent_id: str = "tu_master_orchestrator_v2", llm_model=None):
        super().__init__(agent_id, llm_model)
        self.logger = logging.getLogger(__name__)
        
        # Registry of available specialized agents
        self.agent_registry = {}
        self.active_workflows = {}
        self.task_history = []
        
        # Initialize specialized agents
        self._initialize_agents()
    
    def _define_capabilities(self) -> Dict[str, float]:
        """Define Tu's orchestration capabilities"""
        return {
            # Pure orchestration capabilities
            "task_analysis": 0.96,
            "agent_selection": 0.94,
            "workflow_planning": 0.93,
            "parallel_coordination": 0.92,
            "resource_allocation": 0.91,
            "priority_management": 0.90,
            "delegation_optimization": 0.93,
            "multi_agent_coordination": 0.95,
            "decision_making": 0.94,
            "strategic_planning": 0.92,
            
            # Meta capabilities
            "self_improvement": 0.88,
            "learning_from_feedback": 0.87,
            "adaptive_orchestration": 0.89
        }
    
    def _initialize_agents(self):
        """Initialize registry of specialized agents"""
        # Core specialized agents
        self.agent_registry = {
            "notion": {
                "agent": NotionIntegrationAgent(),
                "capabilities": ["documentation", "workflow_sync", "integration"],
                "status": "available"
            },
            "code": {
                "agent": None,  # Would be CodeAgent()
                "capabilities": ["code_generation", "code_review", "refactoring"],
                "status": "available"
            },
            "test": {
                "agent": None,  # Would be TestingAgent()
                "capabilities": ["testing", "validation", "quality_assurance"],
                "status": "available"
            },
            "deploy": {
                "agent": None,  # Would be DeploymentAgent()
                "capabilities": ["deployment", "infrastructure", "scaling"],
                "status": "available"
            },
            "monitor": {
                "agent": None,  # Would be MonitoringAgent()
                "capabilities": ["monitoring", "alerting", "performance"],
                "status": "available"
            },
            "data": {
                "agent": None,  # Would be DataAgent()
                "capabilities": ["data_analysis", "visualization", "reporting"],
                "status": "available"
            },
            "research": {
                "agent": None,  # Would be ResearchAgent()
                "capabilities": ["research", "information_gathering", "analysis"],
                "status": "available"
            }
        }
        
        self.logger.info(f"Initialized {len(self.agent_registry)} specialized agents")
    
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """
        Execute orchestration by analyzing task and delegating to appropriate agents
        """
        workflow_id = f"workflow_{datetime.now().timestamp()}"
        
        try:
            # Step 1: Analyze the task
            task_analysis = await self._analyze_task(state)
            self.logger.info(f"Task analysis complete: {task_analysis}")
            
            # Step 2: Create execution plan
            execution_plan = await self._create_execution_plan(task_analysis, state)
            
            # Step 3: Execute plan by delegating to agents
            results = await self._execute_plan(execution_plan, state)
            
            # Step 4: Aggregate results
            final_result = await self._aggregate_results(results, workflow_id)
            
            # Step 5: Handle Notion sync if needed
            if task_analysis.requires_notion:
                await self._sync_to_notion(final_result, workflow_id)
            
            return final_result
            
        except Exception as e:
            self.logger.error(f"Orchestration failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "workflow_id": workflow_id,
                "orchestrator": self.agent_id
            }
    
    async def _analyze_task(self, state: AiCanAgentState) -> TaskAnalysis:
        """Analyze task to determine routing and requirements"""
        # Extract task description
        task_desc = self._extract_task_description(state)
        task_lower = task_desc.lower()
        
        # Determine primary task type
        primary_type = self._determine_task_type(task_lower)
        
        # Identify required agents
        required_agents = self._identify_required_agents(task_lower, primary_type)
        
        # Assess complexity
        complexity = self._assess_complexity(task_desc, required_agents)
        
        # Check if Notion sync is needed
        requires_notion = any(keyword in task_lower for keyword in 
                            ["document", "notion", "sync", "report", "track"])
        
        return TaskAnalysis(
            primary_type=primary_type,
            specialized_agents=required_agents,
            confidence=0.92,
            requires_notion=requires_notion,
            complexity=complexity,
            estimated_duration=self._estimate_duration(complexity, len(required_agents))
        )
    
    def _determine_task_type(self, task_lower: str) -> TaskType:
        """Determine the primary type of task"""
        type_keywords = {
            TaskType.CODE_GENERATION: ["generate", "create", "build", "implement"],
            TaskType.CODE_REVIEW: ["review", "analyze code", "code quality"],
            TaskType.DOCUMENTATION: ["document", "docs", "readme"],
            TaskType.TESTING: ["test", "validate", "verify"],
            TaskType.DEPLOYMENT: ["deploy", "release", "production"],
            TaskType.MONITORING: ["monitor", "track", "observe"],
            TaskType.DATA_ANALYSIS: ["analyze data", "metrics", "statistics"],
            TaskType.RESEARCH: ["research", "investigate", "explore"],
            TaskType.WORKFLOW_SYNC: ["sync", "workflow", "update"],
            TaskType.INTEGRATION: ["integrate", "connect", "api"]
        }
        
        for task_type, keywords in type_keywords.items():
            if any(keyword in task_lower for keyword in keywords):
                return task_type
        
        return TaskType.ORCHESTRATION
    
    def _identify_required_agents(self, task_desc: str, primary_type: TaskType) -> List[str]:
        """Identify which specialized agents are needed"""
        required = []
        
        # Map task types to agents
        type_to_agents = {
            TaskType.CODE_GENERATION: ["code"],
            TaskType.CODE_REVIEW: ["code", "test"],
            TaskType.DOCUMENTATION: ["notion"],
            TaskType.TESTING: ["test"],
            TaskType.DEPLOYMENT: ["deploy", "monitor"],
            TaskType.MONITORING: ["monitor"],
            TaskType.DATA_ANALYSIS: ["data"],
            TaskType.RESEARCH: ["research"],
            TaskType.WORKFLOW_SYNC: ["notion"],
            TaskType.INTEGRATION: ["code", "test", "deploy"]
        }
        
        # Get primary agents
        if primary_type in type_to_agents:
            required.extend(type_to_agents[primary_type])
        
        # Add additional agents based on keywords
        if "test" in task_desc and "test" not in required:
            required.append("test")
        if "deploy" in task_desc and "deploy" not in required:
            required.append("deploy")
        
        return list(set(required))  # Remove duplicates
    
    def _assess_complexity(self, task_desc: str, required_agents: List[str]) -> str:
        """Assess task complexity"""
        if len(required_agents) >= 3:
            return "complex"
        elif len(required_agents) == 2 or len(task_desc) > 200:
            return "moderate"
        else:
            return "simple"
    
    def _estimate_duration(self, complexity: str, agent_count: int) -> int:
        """Estimate task duration in seconds"""
        base_duration = {
            "simple": 300,  # 5 minutes
            "moderate": 900,  # 15 minutes
            "complex": 1800  # 30 minutes
        }
        
        # Add time for multi-agent coordination
        coordination_overhead = (agent_count - 1) * 120  # 2 min per additional agent
        
        return base_duration.get(complexity, 600) + coordination_overhead
    
    async def _create_execution_plan(self, analysis: TaskAnalysis, 
                                   state: AiCanAgentState) -> Dict[str, Any]:
        """Create detailed execution plan"""
        plan = {
            "workflow_id": f"plan_{datetime.now().timestamp()}",
            "analysis": analysis,
            "steps": [],
            "parallel_execution": len(analysis.specialized_agents) > 1,
            "estimated_duration": analysis.estimated_duration
        }
        
        # Create execution steps
        for agent_name in analysis.specialized_agents:
            if agent_name in self.agent_registry:
                step = {
                    "agent": agent_name,
                    "capabilities": self.agent_registry[agent_name]["capabilities"],
                    "priority": self._calculate_priority(agent_name, analysis),
                    "dependencies": self._identify_dependencies(agent_name, analysis)
                }
                plan["steps"].append(step)
        
        return plan
    
    def _calculate_priority(self, agent_name: str, analysis: TaskAnalysis) -> int:
        """Calculate execution priority for an agent"""
        # Higher number = higher priority
        priority_map = {
            "research": 5,  # Research first
            "code": 4,      # Then code
            "test": 3,      # Then test
            "deploy": 2,    # Then deploy
            "monitor": 1,   # Monitor last
            "notion": 0     # Documentation can happen anytime
        }
        return priority_map.get(agent_name, 0)
    
    def _identify_dependencies(self, agent_name: str, analysis: TaskAnalysis) -> List[str]:
        """Identify agent dependencies"""
        dependencies = {
            "test": ["code"],
            "deploy": ["code", "test"],
            "monitor": ["deploy"]
        }
        return dependencies.get(agent_name, [])
    
    async def _execute_plan(self, plan: Dict[str, Any], state: AiCanAgentState) -> List[Dict[str, Any]]:
        """Execute the plan by delegating to agents"""
        results = []
        
        # Sort steps by priority
        sorted_steps = sorted(plan["steps"], key=lambda x: x["priority"], reverse=True)
        
        for step in sorted_steps:
            agent_name = step["agent"]
            
            # Check dependencies
            deps_met = all(dep in [r["agent"] for r in results if r["success"]] 
                          for dep in step["dependencies"])
            
            if not deps_met:
                self.logger.warning(f"Skipping {agent_name} - dependencies not met")
                continue
            
            # Execute with agent
            result = await self._execute_with_agent(agent_name, state)
            result["agent"] = agent_name
            results.append(result)
        
        return results
    
    async def _execute_with_agent(self, agent_name: str, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute task with a specific agent"""
        if agent_name not in self.agent_registry:
            return {"success": False, "error": f"Agent {agent_name} not found"}
        
        agent_info = self.agent_registry[agent_name]
        
        # Special handling for Notion agent which is implemented
        if agent_name == "notion" and agent_info["agent"]:
            try:
                # Initialize if needed
                if not hasattr(agent_info["agent"], "_initialized"):
                    await agent_info["agent"].initialize()
                
                # Create Notion-specific state
                notion_state = state.copy()
                notion_state["notion_task"] = {
                    "type": "sync_workflow",
                    "data": {
                        "id": f"task_{datetime.now().timestamp()}",
                        "name": "Orchestrated Task",
                        "description": self._extract_task_description(state),
                        "orchestrator": self.agent_id,
                        "timestamp": datetime.now().isoformat()
                    }
                }
                
                return await agent_info["agent"].execute(notion_state)
                
            except Exception as e:
                return {"success": False, "error": str(e)}
        
        # Simulate other agents
        return {
            "success": True,
            "message": f"Task delegated to {agent_name} agent",
            "simulated": True,
            "confidence": 0.85
        }
    
    async def _aggregate_results(self, results: List[Dict[str, Any]], 
                                workflow_id: str) -> Dict[str, Any]:
        """Aggregate results from all agents"""
        successful = [r for r in results if r.get("success", False)]
        failed = [r for r in results if not r.get("success", False)]
        
        return {
            "success": len(successful) > 0,
            "workflow_id": workflow_id,
            "orchestrator": self.agent_id,
            "total_agents_used": len(results),
            "successful_executions": len(successful),
            "failed_executions": len(failed),
            "results_by_agent": {r["agent"]: r for r in results},
            "confidence": sum(r.get("confidence", 0.5) for r in successful) / max(len(successful), 1),
            "timestamp": datetime.now().isoformat()
        }
    
    async def _sync_to_notion(self, result: Dict[str, Any], workflow_id: str):
        """Sync orchestration results to Notion if needed"""
        if "notion" in self.agent_registry and self.agent_registry["notion"]["agent"]:
            notion_state = create_initial_state(workflow_id, "Sync orchestration results")
            notion_state["notion_task"] = {
                "type": "sync_workflow",
                "data": {
                    "id": workflow_id,
                    "name": f"Orchestration Results - {workflow_id}",
                    "type": "Orchestration Summary",
                    "results": result,
                    "synced_at": datetime.now().isoformat()
                }
            }
            
            await self.agent_registry["notion"]["agent"].execute(notion_state)
    
    def _extract_task_description(self, state: AiCanAgentState) -> str:
        """Extract task description from state"""
        if state.get("tasks"):
            return state["tasks"][-1]["description"]
        elif state.get("messages"):
            return state["messages"][-1]["content"]
        else:
            return "orchestration task"
    
    async def get_agent_status(self) -> Dict[str, Any]:
        """Get status of all registered agents"""
        status = {
            "orchestrator": self.agent_id,
            "registered_agents": len(self.agent_registry),
            "agents": {}
        }
        
        for name, info in self.agent_registry.items():
            status["agents"][name] = {
                "available": info["status"] == "available",
                "capabilities": info["capabilities"],
                "has_instance": info["agent"] is not None
            }
        
        return status
    
    async def register_agent(self, name: str, agent: BaseSpecializedAgent, 
                           capabilities: List[str]) -> bool:
        """Register a new specialized agent"""
        try:
            self.agent_registry[name] = {
                "agent": agent,
                "capabilities": capabilities,
                "status": "available"
            }
            self.logger.info(f"Registered new agent: {name}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to register agent {name}: {e}")
            return False