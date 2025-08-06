#!/usr/bin/env python3
"""
Deploy Real Notion Integration with AiCan Central Hub

This script connects the Tu agent system to your actual Notion workspace
using the credentials from the .env file to make real page edits.
"""

import asyncio
import os
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_orchestrator import TuAgent, NotionIntegrationEngine, create_tu_agent
from aican_central_hub_notion_workflow import AiCanCentralHubArchitect
from comprehensive_notion_workflow import ComprehensiveNotionWorkflow


class RealNotionIntegration:
    """Real Notion integration using actual API credentials"""
    
    def __init__(self):
        # Load real credentials from environment
        self.notion_token = os.getenv("NOTION_API_TOKEN")
        self.notion_database_id = os.getenv("NOTION_DATABASE_ID")
        self.n8n_webhook_url = os.getenv("N8N_WEBHOOK_URL")
        
        if not self.notion_token:
            raise ValueError("NOTION_API_TOKEN not found in environment variables")
        
        print(f"🔑 Loaded Notion credentials")
        print(f"📊 Database ID: {self.notion_database_id[:8]}...")
        print(f"🔗 N8N Webhook: {self.n8n_webhook_url}")
    
    async def deploy_real_central_hub(self):
        """Deploy AiCan Central Hub to real Notion workspace"""
        
        print("🌟 DEPLOYING TO REAL NOTION WORKSPACE")
        print("=" * 50)
        
        # Create Tu agent with real credentials
        tu_agent = TuAgent(
            agent_id="tu_master_orchestrator_real",
            llm_model=None
        )
        
        # Configure real Notion engine
        tu_agent.notion_engine = NotionIntegrationEngine(
            api_token=self.notion_token,
            n8n_webhook_url=self.n8n_webhook_url
        )
        
        # Create hub architect with real agent
        hub_architect = AiCanCentralHubArchitect(tu_agent)
        
        try:
            # Phase 1: Create real Notion pages
            print("📝 Phase 1: Creating Real Notion Pages...")
            hub_structure = await hub_architect.create_central_hub_structure()
            
            print(f"✅ Created {hub_structure['total_pages']} real Notion pages")
            print(f"📝 Master page: {hub_structure['notion_sync']['url']}")
            
            # Phase 2: Create live dashboard
            print("\n🔴 Phase 2: Creating Live Dashboard...")
            dashboard = await hub_architect.create_live_workflow_dashboard()
            
            print(f"✅ Live dashboard: {dashboard['notion_page']['url']}")
            print(f"⚡ Auto-refresh: {dashboard['refresh_interval']}s")
            
            # Phase 3: Test real workflow execution
            print("\n🧪 Phase 3: Testing Real Workflow Execution...")
            test_result = await hub_architect.deploy_workflow_from_notion(
                "Real Notion Integration Test",
                "Deploy and validate AiCan Central Hub with real Notion API integration"
            )
            
            print(f"✅ Test workflow: {test_result['deployment_status']}")
            print(f"📝 Real documentation: {test_result['notion_update']['url']}")
            
            return {
                "success": True,
                "hub_structure": hub_structure,
                "dashboard": dashboard,
                "test_result": test_result,
                "real_notion_pages_created": True
            }
            
        except Exception as e:
            print(f"❌ Deployment failed: {str(e)}")
            print("💡 Check your Notion API token and permissions")
            return {
                "success": False,
                "error": str(e),
                "real_notion_pages_created": False
            }
    
    async def execute_real_workflow(self, workflow_type: str, task_description: str):
        """Execute a workflow with real Notion documentation"""
        
        print(f"🚀 EXECUTING REAL WORKFLOW: {workflow_type}")
        print("=" * 50)
        
        # Create workflow system with real credentials
        workflow_system = ComprehensiveNotionWorkflow()
        
        # Update Tu agent with real credentials
        workflow_system.tu_agent.notion_engine = NotionIntegrationEngine(
            api_token=self.notion_token,
            n8n_webhook_url=self.n8n_webhook_url
        )
        
        try:
            # Execute workflow with real Notion integration
            execution = await workflow_system.execute_workflow_from_notion(
                workflow_type,
                task_description
            )
            
            print(f"✅ Workflow Status: {execution.status}")
            print(f"📊 Confidence: {execution.confidence_score:.0%}")
            print(f"📝 Real Notion Doc: {execution.notion_documentation}")
            print(f"🤖 Agents Used: {', '.join(execution.agents_deployed)}")
            print(f"⚙️ Tools Used: {', '.join(execution.tools_used)}")
            
            return execution
            
        except Exception as e:
            print(f"❌ Workflow execution failed: {str(e)}")
            return None
    
    async def validate_notion_connection(self):
        """Validate connection to Notion API"""
        
        print("🔍 VALIDATING NOTION CONNECTION")
        print("=" * 30)
        
        try:
            # Test basic Notion integration
            notion_engine = NotionIntegrationEngine(
                api_token=self.notion_token,
                n8n_webhook_url=self.n8n_webhook_url
            )
            
            # Test workflow sync
            test_data = {
                "id": "connection_test",
                "name": "Notion Connection Test",
                "description": "Testing real Notion API connection",
                "type": "Connection Test",
                "status": "Testing",
                "timestamp": datetime.now().isoformat()
            }
            
            result = await notion_engine.sync_workflow_to_notion(test_data)
            
            print(f"✅ Connection successful!")
            print(f"📝 Test page: {result.url}")
            print(f"🆔 Page ID: {result.id}")
            
            return True
            
        except Exception as e:
            print(f"❌ Connection failed: {str(e)}")
            print("💡 Possible issues:")
            print("   - Invalid API token")
            print("   - Insufficient permissions")
            print("   - Network connectivity")
            return False


async def main():
    """Main deployment function for real Notion integration"""
    
    print("🌟 AICAN REAL NOTION INTEGRATION DEPLOYMENT")
    print("=" * 60)
    
    try:
        # Initialize real integration
        integration = RealNotionIntegration()
        
        # Step 1: Validate connection
        print("Step 1: Validating Notion Connection...")
        connection_valid = await integration.validate_notion_connection()
        
        if not connection_valid:
            print("❌ Cannot proceed without valid Notion connection")
            return False
        
        # Step 2: Deploy Central Hub
        print("\nStep 2: Deploying Central Hub...")
        hub_result = await integration.deploy_real_central_hub()
        
        if not hub_result["success"]:
            print("❌ Central Hub deployment failed")
            return False
        
        # Step 3: Execute sample workflows
        print("\nStep 3: Executing Sample Workflows...")
        
        sample_workflows = [
            ("8_phase_workflow", "Create AI-powered customer support system"),
            ("enterprise_remote_dev", "Set up secure remote development for team"),
            ("notion_integration", "Test real-time Notion synchronization")
        ]
        
        successful_workflows = 0
        
        for workflow_type, task in sample_workflows:
            print(f"\n🔄 Testing {workflow_type}...")
            result = await integration.execute_real_workflow(workflow_type, task)
            if result and result.status == "completed":
                successful_workflows += 1
        
        # Summary
        print("\n" + "=" * 60)
        print("🎉 REAL NOTION INTEGRATION DEPLOYMENT COMPLETE")
        print("=" * 60)
        
        print(f"✅ Central Hub: {'Deployed' if hub_result['success'] else 'Failed'}")
        print(f"✅ Real Notion Pages: {hub_result.get('real_notion_pages_created', False)}")
        print(f"✅ Sample Workflows: {successful_workflows}/{len(sample_workflows)} successful")
        
        if hub_result["success"]:
            print(f"\n📝 Access your Central Hub:")
            print(f"   Master Dashboard: {hub_result['hub_structure']['notion_sync']['url']}")
            print(f"   Live Dashboard: {hub_result['dashboard']['notion_page']['url']}")
            
            print(f"\n🚀 System Features Now Live:")
            print(f"   ✅ Real Notion page creation and editing")
            print(f"   ✅ Tu Agent orchestration with live documentation")
            print(f"   ✅ Workflow execution with real-time updates")
            print(f"   ✅ n8n automation triggers")
            print(f"   ✅ Live performance monitoring")
        
        return hub_result["success"]
        
    except Exception as e:
        print(f"❌ Deployment failed: {str(e)}")
        return False


if __name__ == "__main__":
    # Check if .env file exists
    if not os.path.exists(".env"):
        print("❌ .env file not found!")
        print("💡 Make sure your .env file is in the project root")
        sys.exit(1)
    
    # Run deployment
    success = asyncio.run(main())
    sys.exit(0 if success else 1)