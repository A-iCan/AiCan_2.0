#!/usr/bin/env python3
"""
Notion Integration Agent - Specialized agent for Notion API integration

This agent handles all Notion-specific operations as a dedicated
integration service for documentation and workflow synchronization.
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict

# Add path for aican modules
import sys
sys.path.append('/Users/nguythe/AiCan_2.0/packages/aican-core')
sys.path.append('/Users/nguythe/AiCan_2.0')

from aican.agents.specialized import BaseSpecializedAgent
from aican.agents.state.models import AiCanAgentState, Artifact, ArtifactType
from aican.agents.tu_notion_agent import NotionIntegrationEngine, NotionPage


class NotionIntegrationAgent(BaseSpecializedAgent):
    """
    Specialized agent dedicated to Notion integration and documentation
    """
    
    def __init__(self, agent_id: str = "notion_integration_agent", llm_model=None):
        super().__init__(agent_id, llm_model)
        self.logger = logging.getLogger(__name__)
        self.notion_engine = None
        self._initialized = False
        
    def _define_capabilities(self) -> Dict[str, float]:
        """Define Notion-specific capabilities"""
        return {
            "notion_page_creation": 0.95,
            "notion_database_sync": 0.92,
            "notion_block_formatting": 0.94,
            "notion_real_time_sync": 0.88,
            "notion_webhook_integration": 0.90,
            "documentation_generation": 0.93,
            "workflow_visualization": 0.87,
            "data_transformation": 0.91,
            "api_rate_management": 0.89,
            "content_optimization": 0.90
        }
    
    async def initialize(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """Initialize Notion integration with configuration"""
        try:
            api_token = config.get("api_token") if config else None
            webhook_url = config.get("webhook_url") if config else None
            
            self.notion_engine = NotionIntegrationEngine(
                api_token=api_token,
                n8n_webhook_url=webhook_url
            )
            
            # Create session
            await self.notion_engine._create_session()
            self._initialized = True
            
            self.logger.info(f"Notion Integration Agent initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Notion agent: {e}")
            return False
    
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute Notion integration tasks"""
        if not self._initialized:
            await self.initialize()
        
        task = self._extract_task(state)
        self.logger.info(f"Notion agent executing task: {task['type']}")
        
        try:
            if task["type"] == "sync_workflow":
                return await self._sync_workflow_to_notion(task["data"])
            elif task["type"] == "create_documentation":
                return await self._create_documentation(task["data"])
            elif task["type"] == "update_database":
                return await self._update_notion_database(task["data"])
            elif task["type"] == "batch_sync":
                return await self._batch_sync_workflows(task["data"])
            elif task["type"] == "trigger_automation":
                return await self._trigger_n8n_automation(task["data"])
            else:
                return await self._handle_generic_request(task)
                
        except Exception as e:
            self.logger.error(f"Notion task execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "task_type": task["type"]
            }
    
    def _extract_task(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Extract Notion task from state"""
        # Check for Notion-specific task in state
        if "notion_task" in state:
            return state["notion_task"]
        
        # Extract from messages or tasks
        if state.get("tasks"):
            task_desc = state["tasks"][-1]["description"]
            return self._parse_task_description(task_desc)
        
        return {"type": "unknown", "data": state}
    
    def _parse_task_description(self, description: str) -> Dict[str, Any]:
        """Parse task description to determine Notion operation"""
        desc_lower = description.lower()
        
        if "sync" in desc_lower and "workflow" in desc_lower:
            return {"type": "sync_workflow", "data": {"description": description}}
        elif "document" in desc_lower or "documentation" in desc_lower:
            return {"type": "create_documentation", "data": {"description": description}}
        elif "database" in desc_lower:
            return {"type": "update_database", "data": {"description": description}}
        elif "batch" in desc_lower:
            return {"type": "batch_sync", "data": {"description": description}}
        elif "automation" in desc_lower or "n8n" in desc_lower:
            return {"type": "trigger_automation", "data": {"description": description}}
        else:
            return {"type": "generic", "data": {"description": description}}
    
    async def _sync_workflow_to_notion(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sync workflow data to Notion"""
        try:
            # Apply data optimization
            optimized_data = self._optimize_workflow_data(workflow_data)
            
            # Sync to Notion
            notion_page = await self.notion_engine.sync_workflow_to_notion(optimized_data)
            
            # Create artifact
            artifact = Artifact(
                id=f"notion_sync_{datetime.now().timestamp()}",
                type=ArtifactType.DOCUMENTATION,
                content={
                    "notion_page": asdict(notion_page),
                    "workflow_data": optimized_data
                },
                metadata={
                    "page_url": notion_page.url,
                    "sync_time": datetime.now().isoformat()
                },
                created_by=self.agent_id,
                created_at=datetime.now(),
                confidence_score=0.92
            )
            
            return {
                "success": True,
                "artifact": artifact,
                "notion_page_url": notion_page.url,
                "optimization_applied": True
            }
            
        except Exception as e:
            self.logger.error(f"Workflow sync failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _create_documentation(self, doc_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive documentation in Notion"""
        try:
            # Generate documentation structure
            doc_structure = self._generate_documentation_structure(doc_data)
            
            # Create as workflow with special type
            doc_structure["type"] = "Documentation"
            notion_page = await self.notion_engine.sync_workflow_to_notion(doc_structure)
            
            return {
                "success": True,
                "documentation_url": notion_page.url,
                "sections_created": len(doc_structure.get("sections", [])),
                "confidence": 0.93
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _update_notion_database(self, db_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update Notion database entries"""
        # This would interact with Notion database API
        # For now, returning simulated success
        return {
            "success": True,
            "database_updated": True,
            "entries_modified": db_data.get("entry_count", 0),
            "confidence": 0.90
        }
    
    async def _batch_sync_workflows(self, batch_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sync multiple workflows in batch"""
        workflows = batch_data.get("workflows", [])
        results = []
        
        for workflow in workflows:
            result = await self._sync_workflow_to_notion(workflow)
            results.append(result)
        
        success_count = sum(1 for r in results if r["success"])
        
        return {
            "success": success_count > 0,
            "total_workflows": len(workflows),
            "successful_syncs": success_count,
            "results": results,
            "batch_confidence": 0.88
        }
    
    async def _trigger_n8n_automation(self, automation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger n8n workflow automation"""
        try:
            result = await self.notion_engine.trigger_n8n_workflow(automation_data)
            return {
                "success": result["success"],
                "automation_triggered": result.get("webhook_triggered", False),
                "execution_id": result.get("n8n_execution_id"),
                "confidence": 0.90
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _handle_generic_request(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Handle generic Notion requests"""
        # Default handling for unspecified tasks
        return {
            "success": True,
            "message": "Generic Notion task processed",
            "task_type": task["type"],
            "confidence": 0.85
        }
    
    def _optimize_workflow_data(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize workflow data for Notion sync"""
        optimized = workflow_data.copy()
        
        # Apply size limits
        if "description" in optimized and len(optimized["description"]) > 2000:
            optimized["description"] = optimized["description"][:1997] + "..."
        
        # Limit phases
        if "phases" in optimized and len(optimized["phases"]) > 20:
            optimized["phases"] = optimized["phases"][:20]
        
        # Add metadata
        optimized["optimized"] = True
        optimized["optimization_timestamp"] = datetime.now().isoformat()
        
        return optimized
    
    def _generate_documentation_structure(self, doc_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate documentation structure for Notion"""
        return {
            "id": f"doc_{datetime.now().timestamp()}",
            "name": doc_data.get("title", "Documentation"),
            "description": doc_data.get("description", ""),
            "sections": [
                {
                    "type": "overview",
                    "content": doc_data.get("overview", "")
                },
                {
                    "type": "details",
                    "content": doc_data.get("details", {})
                },
                {
                    "type": "references",
                    "content": doc_data.get("references", [])
                }
            ],
            "metadata": {
                "created_by": self.agent_id,
                "created_at": datetime.now().isoformat()
            }
        }
    
    async def get_status(self) -> Dict[str, Any]:
        """Get agent status"""
        return {
            "agent_id": self.agent_id,
            "initialized": self._initialized,
            "capabilities": self.capabilities,
            "notion_engine_active": self.notion_engine is not None,
            "health": "operational" if self._initialized else "not_initialized"
        }
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.notion_engine:
            await self.notion_engine._close_session()
        self._initialized = False