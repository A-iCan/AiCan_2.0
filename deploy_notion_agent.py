#!/usr/bin/env python3
"""Deploy Notion Integration Agent to production"""

import asyncio
import json
import sys
import os
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.append(str(Path(__file__).parent))
sys.path.append('/Users/nguythe/AiCan_2.0/packages/aican-core')

from notion_integration_agent import NotionIntegrationAgent
from agent_persistence_system import AgentPersistenceManager

async def deploy_notion_agent():
    """Deploy Notion Integration Agent with persistence"""
    print("🚀 Deploying Notion Integration Agent...")
    
    # Initialize persistence manager
    persistence = AgentPersistenceManager()
    
    # Initialize Notion agent
    notion_agent = NotionIntegrationAgent()
    
    # Configure agent with persistence
    agent_config = {
        "name": "notion_integration_agent",
        "module": "notion_integration_agent",
        "class": "NotionIntegrationAgent",
        "priority": "high",
        "restart_on_failure": True,
        "health_check_interval": 60,
        "capabilities": {
            "notion_page_creation": 0.95,
            "notion_database_sync": 0.92,
            "documentation_generation": 0.93,
            "workflow_tracking": 0.94,
            "integration_management": 0.91,
            "llm_output_summarization": 0.90,
            "data_filtering": 0.92
        }
    }
    
    # Deploy with persistence
    result = await persistence.deploy_agent(agent_config)
    
    if result["success"]:
        print(f"✅ Notion Integration Agent deployed successfully (PID: {result['pid']})")
        
        # Save deployment status
        status = {
            "status": "active",
            "pid": result["pid"],
            "deployed_at": datetime.now().isoformat(),
            "capabilities": agent_config["capabilities"]
        }
        
        with open("/Users/nguythe/AiCan_2.0/data/agents/notion_agent_status.json", "w") as f:
            json.dump(status, f, indent=2)
            
        print("📊 Agent status saved to data/agents/notion_agent_status.json")
    else:
        print(f"❌ Deployment failed: {result.get('error', 'Unknown error')}")
        return False
        
    return True

if __name__ == "__main__":
    from datetime import datetime
    success = asyncio.run(deploy_notion_agent())
    sys.exit(0 if success else 1)