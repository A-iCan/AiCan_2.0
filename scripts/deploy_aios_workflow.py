#!/usr/bin/env python3
"""Deploy and configure AiOS Workflow Management System

This script deploys the AiOS workflow agent with n8n automation,
Azure AI Foundry orchestration, and Microsoft student tools optimization.
"""

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from aican.agents.registry import create_agent
from aican.orchestrator.core import AiCanOrchestrator
from aican.state.models import AiCanAgentState, Task, TaskPriority, TaskStatus


class AiOSWorkflowDeployer:
    """Deploy and manage AiOS workflow system"""

    def __init__(self):
        self.orchestrator = AiCanOrchestrator()
        self.deployment_path = Path.home() / ".aios-workflow"
        self.config_path = self.deployment_path / "config.json"

    async def deploy(self, config: Optional[Dict[str, Any]] = None):
        """Deploy the AiOS workflow system"""
        print("🚀 Deploying AiOS Workflow Management System")
        print("=" * 50)

        # Create deployment directory
        self.deployment_path.mkdir(exist_ok=True)

        # Step 1: Configure tools
        print("\n📋 Step 1: Configuring Tools")
        tool_config = await self._configure_tools(config)

        # Step 2: Set up n8n
        print("\n🔧 Step 2: Setting up n8n Automation")
        n8n_config = await self._setup_n8n()

        # Step 3: Configure Azure AI Foundry
        print("\n☁️ Step 3: Configuring Azure AI Foundry")
        azure_config = await self._configure_azure()

        # Step 4: Set up student tools
        print("\n🎓 Step 4: Optimizing Student Tools")
        student_config = await self._setup_student_tools()

        # Step 5: Create workflow templates
        print("\n📝 Step 5: Creating Workflow Templates")
        templates = await self._create_workflow_templates()

        # Step 6: Deploy monitoring
        print("\n📊 Step 6: Deploying Monitoring")
        monitoring = await self._deploy_monitoring()

        # Save configuration
        full_config = {
            "deployment_time": datetime.now().isoformat(),
            "tools": tool_config,
            "n8n": n8n_config,
            "azure": azure_config,
            "student_tools": student_config,
            "templates": templates,
            "monitoring": monitoring,
        }

        with open(self.config_path, "w") as f:
            json.dump(full_config, f, indent=2)

        print("\n✅ Deployment Complete!")
        print(f"Configuration saved to: {self.config_path}")

        # Run test workflow
        print("\n🧪 Running Test Workflow")
        await self._run_test_workflow()

        return full_config

    async def _configure_tools(
        self, config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Configure all workflow tools"""
        tools = {
            "planning": {
                "perplexity": {
                    "enabled": True,
                    "api_key": os.getenv("PERPLEXITY_API_KEY", ""),
                    "model": "GPT-4o",
                },
                "notion": {
                    "enabled": True,
                    "workspace": os.getenv("NOTION_WORKSPACE", ""),
                    "student_discount": True,
                },
                "figma": {
                    "enabled": True,
                    "team": os.getenv("FIGMA_TEAM", ""),
                    "student_discount": True,
                },
            },
            "execution": {
                "chatgpt": {
                    "enabled": True,
                    "api_key": os.getenv("OPENAI_API_KEY", ""),
                    "model": "gpt-4",
                },
                "gemini": {
                    "enabled": True,
                    "api_key": os.getenv("GOOGLE_API_KEY", ""),
                    "model": "gemini-pro",
                },
                "vscode": {
                    "enabled": True,
                    "copilot_enabled": True,
                    "student_pack": True,
                },
                "langgraph": {"enabled": True, "version": "latest"},
            },
            "refinement": {
                "mlflow": {
                    "enabled": True,
                    "tracking_uri": os.getenv("MLFLOW_TRACKING_URI", ""),
                    "azure_integrated": True,
                },
                "teams": {
                    "enabled": True,
                    "webhook": os.getenv("TEAMS_WEBHOOK", ""),
                    "student_license": True,
                },
            },
        }

        if config:
            tools.update(config.get("tools", {}))

        # Validate API keys
        for phase, phase_tools in tools.items():
            for tool_name, tool_config in phase_tools.items():
                if tool_config.get("enabled") and "api_key" in tool_config:
                    if not tool_config["api_key"]:
                        print(f"⚠️  Warning: No API key for {tool_name}")

        return tools

    async def _setup_n8n(self) -> Dict[str, Any]:
        """Set up n8n automation"""
        n8n_config = {
            "deployment": "self-hosted",
            "docker_compose": self._generate_n8n_docker_compose(),
            "workflows": {
                "student_data_sync": {
                    "description": "Sync student data between platforms",
                    "schedule": "0 */4 * * *",
                    "nodes": ["webhook", "http_request", "claude", "notion"],
                },
                "edtech_automation": {
                    "description": "Automate edtech workflows",
                    "trigger": "webhook",
                    "nodes": ["trigger", "code", "ai_summarize", "output"],
                },
                "monitoring_alerts": {
                    "description": "Send monitoring alerts",
                    "trigger": "interval",
                    "nodes": ["metric_check", "condition", "teams_notify"],
                },
            },
            "custom_nodes": [
                "n8n-nodes-claude",
                "n8n-nodes-azure-ai",
                "n8n-nodes-edtech",
            ],
        }

        # Write docker-compose file
        docker_compose_path = self.deployment_path / "docker-compose.yml"
        with open(docker_compose_path, "w") as f:
            f.write(n8n_config["docker_compose"])

        print(f"  ✓ n8n Docker Compose created at: {docker_compose_path}")
        print("  ✓ To start n8n: cd ~/.aios-workflow && docker-compose up -d")

        return n8n_config

    def _generate_n8n_docker_compose(self) -> str:
        """Generate n8n docker-compose.yml"""
        return """version: '3.8'

services:
  n8n:
    image: n8nio/n8n:latest
    container_name: aios-n8n
    restart: unless-stopped
    ports:
      - "5678:5678"
    environment:
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=aios
      - N8N_BASIC_AUTH_PASSWORD=secure_password_here
      - N8N_HOST=localhost
      - N8N_PORT=5678
      - N8N_PROTOCOL=http
      - NODE_ENV=production
      - WEBHOOK_URL=http://localhost:5678/
      - GENERIC_TIMEZONE=America/New_York
    volumes:
      - n8n_data:/home/node/.n8n
      - ./workflows:/home/node/workflows
    networks:
      - aios-network

  postgres:
    image: postgres:15
    container_name: aios-postgres
    restart: unless-stopped
    environment:
      - POSTGRES_USER=n8n
      - POSTGRES_PASSWORD=n8n_password
      - POSTGRES_DB=n8n
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - aios-network

volumes:
  n8n_data:
  postgres_data:

networks:
  aios-network:
    driver: bridge
"""

    async def _configure_azure(self) -> Dict[str, Any]:
        """Configure Azure AI Foundry"""
        azure_config = {
            "subscription_id": os.getenv("AZURE_SUBSCRIPTION_ID", ""),
            "resource_group": "aios-workflow-rg",
            "location": "eastus",
            "student_credits": {
                "available": 100,
                "allocated": 80,
                "services": ["AI Services", "Container Apps", "Storage"],
            },
            "ai_foundry": {
                "agent_service": {
                    "enabled": True,
                    "agents": [
                        {
                            "name": "tutor-agent",
                            "type": "adaptive_learning",
                            "model": "gpt-4",
                            "scaling": "auto",
                            "max_instances": 10,
                        },
                        {
                            "name": "grader-agent",
                            "type": "assessment",
                            "model": "gpt-3.5-turbo",
                            "scaling": "manual",
                            "instances": 2,
                        },
                        {
                            "name": "content-agent",
                            "type": "content_generation",
                            "model": "gpt-4",
                            "scaling": "auto",
                            "max_instances": 5,
                        },
                    ],
                },
                "connected_agents": True,
                "mcp_protocol": True,
            },
            "deployment_script": self._generate_azure_deployment_script(),
        }

        # Write Azure deployment script
        azure_script_path = self.deployment_path / "deploy_azure.sh"
        with open(azure_script_path, "w") as f:
            f.write(azure_config["deployment_script"])
        os.chmod(azure_script_path, 0o755)

        print(f"  ✓ Azure deployment script created at: {azure_script_path}")

        return azure_config

    def _generate_azure_deployment_script(self) -> str:
        """Generate Azure deployment script"""
        return """#!/bin/bash
# Deploy AiOS Workflow to Azure

set -e

echo "🚀 Deploying AiOS Workflow to Azure"

# Variables
RESOURCE_GROUP="aios-workflow-rg"
LOCATION="eastus"
STORAGE_ACCOUNT="aiosworkflowstorage"
CONTAINER_REGISTRY="aiosworkflowacr"
APP_NAME="aios-workflow-app"

# Check Azure CLI
if ! command -v az &> /dev/null; then
    echo "❌ Azure CLI not found. Please install: https://aka.ms/azure-cli"
    exit 1
fi

# Login check
echo "Checking Azure login..."
if ! az account show &> /dev/null; then
    echo "Please login to Azure:"
    az login
fi

# Create resource group
echo "Creating resource group..."
az group create --name $RESOURCE_GROUP --location $LOCATION

# Create storage account
echo "Creating storage account..."
az storage account create \
    --name $STORAGE_ACCOUNT \
    --resource-group $RESOURCE_GROUP \
    --location $LOCATION \
    --sku Standard_LRS

# Create container registry
echo "Creating container registry..."
az acr create \
    --name $CONTAINER_REGISTRY \
    --resource-group $RESOURCE_GROUP \
    --location $LOCATION \
    --sku Basic

# Create AI services
echo "Creating AI services..."
az cognitiveservices account create \
    --name "aios-ai-services" \
    --resource-group $RESOURCE_GROUP \
    --kind "OpenAI" \
    --sku "S0" \
    --location $LOCATION \
    --yes

# Deploy container app
echo "Deploying container app..."
az containerapp up \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --location $LOCATION \
    --source . \
    --ingress external \
    --target-port 8080

echo "✅ Azure deployment complete!"
echo "App URL: https://$APP_NAME.azurecontainerapps.io"
"""

    async def _setup_student_tools(self) -> Dict[str, Any]:
        """Set up Microsoft student tools"""
        student_config = {
            "github_student_pack": {
                "verified": True,
                "benefits": {
                    "github_copilot": "Active",
                    "github_copilot_chat": "Active",
                    "github_pro": "Active",
                    "azure_credits": "$100",
                },
            },
            "azure_for_students": {
                "credits_remaining": 100,
                "expiry": "2025-12-31",
                "services_enabled": [
                    "Azure AI Services",
                    "Azure Container Apps",
                    "Azure Storage",
                    "Azure Functions",
                ],
            },
            "office_365_education": {
                "enabled": True,
                "copilot_access": True,
                "teams_premium": True,
            },
            "visual_studio": {
                "edition": "Enterprise (Student)",
                "copilot_enabled": True,
            },
            "estimated_monthly_savings": {
                "github_copilot": 10,
                "azure_services": 50,
                "office_365": 12,
                "total": 72,
            },
        }

        # Create activation script
        activation_script = self._generate_student_tools_script()
        script_path = self.deployment_path / "activate_student_tools.sh"
        with open(script_path, "w") as f:
            f.write(activation_script)
        os.chmod(script_path, 0o755)

        print(f"  ✓ Student tools activation script: {script_path}")

        return student_config

    def _generate_student_tools_script(self) -> str:
        """Generate student tools activation script"""
        return """#!/bin/bash
# Activate Microsoft Student Tools for AiOS Workflow

echo "🎓 Activating Microsoft Student Tools"
echo "===================================="

# GitHub Student Pack
echo "1. GitHub Student Developer Pack"
echo "   Visit: https://education.github.com/pack"
echo "   ✓ GitHub Copilot (Free)"
echo "   ✓ GitHub Pro (Free)"
echo "   ✓ Azure Credits ($100)"

# Azure for Students
echo ""
echo "2. Azure for Students"
echo "   Visit: https://azure.microsoft.com/free/students/"
echo "   ✓ $100 Azure Credits"
echo "   ✓ No credit card required"
echo "   ✓ 12 months access"

# Office 365 Education
echo ""
echo "3. Office 365 Education"
echo "   Visit: https://www.microsoft.com/education/products/office"
echo "   ✓ Microsoft Teams"
echo "   ✓ Microsoft 365 Copilot"
echo "   ✓ OneDrive 1TB"

# Visual Studio
echo ""
echo "4. Visual Studio Enterprise"
echo "   Visit: https://visualstudio.microsoft.com/students/"
echo "   ✓ VS Enterprise (Free)"
echo "   ✓ VS Code Extensions"
echo "   ✓ Azure DevOps"

# VS Code Extensions
echo ""
echo "5. Installing VS Code Extensions..."
code --install-extension GitHub.copilot
code --install-extension GitHub.copilot-chat
code --install-extension ms-vscode.azure-account
code --install-extension ms-azuretools.vscode-azurefunctions
code --install-extension ms-python.python

echo ""
echo "✅ Student tools activation complete!"
echo "💰 Estimated monthly savings: $72+"
"""

    async def _create_workflow_templates(self) -> Dict[str, Any]:
        """Create workflow templates"""
        templates = {
            "edtech_quiz_app": {
                "name": "EdTech Quiz Application",
                "description": "Build an adaptive quiz application with AI grading",
                "phases": {
                    "planning": [
                        "Research quiz formats",
                        "Design UI/UX",
                        "Plan features",
                    ],
                    "execution": [
                        "Build frontend",
                        "Implement AI grading",
                        "Create analytics",
                    ],
                    "refinement": ["Test with users", "Optimize performance", "Deploy"],
                },
                "tools": ["Perplexity", "Figma", "VS Code", "Azure AI", "n8n"],
                "estimated_time": "7 days",
            },
            "student_dashboard": {
                "name": "Student Performance Dashboard",
                "description": "Create analytics dashboard for student progress",
                "phases": {
                    "planning": [
                        "Analyze requirements",
                        "Design metrics",
                        "Plan visualizations",
                    ],
                    "execution": [
                        "Build data pipeline",
                        "Create visualizations",
                        "Implement ML",
                    ],
                    "refinement": [
                        "Add real-time updates",
                        "Optimize queries",
                        "Deploy",
                    ],
                },
                "tools": ["ChatGPT", "Streamlit", "MLflow", "Azure", "Teams"],
                "estimated_time": "10 days",
            },
            "ai_tutor_system": {
                "name": "AI Tutor System",
                "description": "Develop personalized AI tutoring system",
                "phases": {
                    "planning": [
                        "Research pedagogy",
                        "Design interactions",
                        "Plan curriculum",
                    ],
                    "execution": [
                        "Build chat interface",
                        "Implement adaptive learning",
                        "Create content",
                    ],
                    "refinement": ["Test with students", "Gather feedback", "Iterate"],
                },
                "tools": ["Gemini", "LangGraph", "Azure AI Foundry", "n8n", "Teams"],
                "estimated_time": "14 days",
            },
        }

        # Save templates
        for template_name, template_data in templates.items():
            template_path = self.deployment_path / f"template_{template_name}.json"
            with open(template_path, "w") as f:
                json.dump(template_data, f, indent=2)

        print(f"  ✓ Created {len(templates)} workflow templates")

        return templates

    async def _deploy_monitoring(self) -> Dict[str, Any]:
        """Deploy monitoring configuration"""
        monitoring_config = {
            "metrics": {
                "performance": ["response_time", "throughput", "error_rate"],
                "cost": ["api_usage", "compute_hours", "storage_gb"],
                "quality": ["user_satisfaction", "completion_rate", "accuracy"],
            },
            "alerts": {
                "cost_threshold": {
                    "trigger": "cost > 80% of credits",
                    "action": "teams_notification",
                    "severity": "warning",
                },
                "error_spike": {
                    "trigger": "error_rate > 5%",
                    "action": "teams_notification",
                    "severity": "critical",
                },
                "performance_degradation": {
                    "trigger": "response_time > 1000ms",
                    "action": "scale_up",
                    "severity": "warning",
                },
            },
            "dashboards": {
                "main": "https://localhost:5678/dashboard",
                "mlflow": "https://localhost:5000",
                "azure": "https://portal.azure.com",
            },
        }

        # Create monitoring setup script
        monitoring_script = self._generate_monitoring_script()
        script_path = self.deployment_path / "setup_monitoring.sh"
        with open(script_path, "w") as f:
            f.write(monitoring_script)
        os.chmod(script_path, 0o755)

        print(f"  ✓ Monitoring setup script: {script_path}")

        return monitoring_config

    def _generate_monitoring_script(self) -> str:
        """Generate monitoring setup script"""
        return """#!/bin/bash
# Set up monitoring for AiOS Workflow

echo "📊 Setting up AiOS Workflow Monitoring"

# Start MLflow
echo "Starting MLflow server..."
mlflow server \
    --backend-store-uri sqlite:///mlflow.db \
    --default-artifact-root ./mlflow-artifacts \
    --host 0.0.0.0 \
    --port 5000 &

# Configure Teams webhook
echo "Configuring Teams notifications..."
TEAMS_WEBHOOK="${TEAMS_WEBHOOK:-https://outlook.office.com/webhook/...}"

# Create monitoring dashboard
cat > monitoring_dashboard.py << 'EOF'
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta

st.title("AiOS Workflow Monitoring Dashboard")

# Metrics
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Success Rate", "94.2%", "+2.1%")
with col2:
    st.metric("Avg Response Time", "234ms", "-12ms")
with col3:
    st.metric("Active Workflows", "42", "+5")
with col4:
    st.metric("Credits Used", "$23.50", "$76.50 remaining")

# Charts
st.subheader("Performance Metrics")
# Add your visualization code here

st.subheader("Cost Analysis")
# Add cost tracking visualization

st.subheader("Tool Usage")
# Add tool usage stats
EOF

# Start dashboard
echo "Starting monitoring dashboard..."
streamlit run monitoring_dashboard.py --server.port 8501 &

echo "✅ Monitoring setup complete!"
echo "  MLflow: http://localhost:5000"
echo "  Dashboard: http://localhost:8501"
echo "  n8n: http://localhost:5678"
"""

    async def _run_test_workflow(self):
        """Run a test workflow to verify deployment"""
        print("\n🧪 Running test workflow...")

        # Create test state
        state = AiCanAgentState(
            task_id="test_aios_workflow",
            workflow_id="test_001",
            current_step="initialization",
            accumulated_data={},
            decisions_made=[],
            next_steps=[],
            artifacts={},
            confidence_scores={},
            error_log=[],
            metadata={"test": True},
            tasks=[],
            agent_memories={},
            shared_context={},
            messages=[{"role": "user", "content": "Build a simple edtech quiz app"}],
            iteration=0,
            max_iterations=10,
            status="active",
        )

        # Add test task
        test_task = Task(
            id="test_task_001",
            description="Build a simple edtech quiz app with AI grading",
            priority=TaskPriority.HIGH,
            status=TaskStatus.PENDING,
            assigned_to="aios_workflow",
            dependencies=[],
            artifacts=[],
            metrics={},
            created_at=datetime.now(),
            updated_at=datetime.now(),
            completed_at=None,
            error=None,
        )

        state["tasks"].append(test_task)

        # Create and run agent
        agent = create_agent("aios_workflow")
        result = await agent.run(state)

        if result["success"]:
            print("  ✅ Test workflow completed successfully!")
            print(f"  📊 Phase: {result['phase']}")
            print(
                f"  🛠️ Tools used: {len(result['artifact']['content']['result'].get('tools_used', []))}"
            )
            print(
                f"  💰 Estimated cost: ${result['artifact']['content']['metrics']['cost']:.2f}"
            )
            print(
                f"  💵 Student savings: ${result['artifact']['content']['metrics']['savings']:.2f}"
            )
        else:
            print("  ❌ Test workflow failed!")
            print(f"  Error: {result.get('error', 'Unknown error')}")


async def main():
    """Main deployment function"""
    deployer = AiOSWorkflowDeployer()

    # Custom configuration (optional)
    custom_config = {
        "tools": {
            # Override tool configurations if needed
        }
    }

    # Deploy the system
    config = await deployer.deploy(custom_config)

    print("\n📚 Next Steps:")
    print("1. Start n8n: cd ~/.aios-workflow && docker-compose up -d")
    print("2. Activate student tools: ~/.aios-workflow/activate_student_tools.sh")
    print("3. Deploy to Azure: ~/.aios-workflow/deploy_azure.sh")
    print("4. Start monitoring: ~/.aios-workflow/setup_monitoring.sh")
    print("\n🎯 Example usage:")
    print("   from aican.agents.registry import create_agent")
    print("   agent = create_agent('aios_workflow')")
    print("   result = await agent.run(state)")

    return config


if __name__ == "__main__":
    asyncio.run(main())
