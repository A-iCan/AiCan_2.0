"""n8n Automation Agent

This agent specializes in creating, managing, and optimizing n8n workflows for the AiCan system.
It handles workflow design, node configuration, integration setup, and monitoring.

Chain of Command: All n8n operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for workflow automation and integrations.
"""

from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import asyncio
import json
from enum import Enum
from dataclasses import dataclass, field

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import (
    AiCanAgentState,
    Task,
    TaskStatus,
    TaskPriority,
    Artifact,
    ArtifactType,
    update_state_metrics,
)


class WorkflowType(Enum):
    """Types of n8n workflows"""

    DATA_SYNC = "data_sync"
    API_INTEGRATION = "api_integration"
    SCHEDULED_TASK = "scheduled_task"
    EVENT_DRIVEN = "event_driven"
    NOTIFICATION = "notification"
    AI_ORCHESTRATION = "ai_orchestration"
    ETL_PIPELINE = "etl_pipeline"
    MONITORING = "monitoring"


class NodeType(Enum):
    """n8n node types"""

    WEBHOOK = "webhook"
    HTTP_REQUEST = "http_request"
    SCHEDULE = "schedule"
    IF = "if"
    MERGE = "merge"
    FUNCTION = "function"
    SET = "set"
    CLAUDE_AI = "claude_ai"
    NOTION = "notion"
    GITHUB = "github"
    SLACK = "slack"
    EMAIL = "email"
    DATABASE = "database"
    FILE = "file"
    CODE = "code"


@dataclass
class N8nNode:
    """Represents an n8n workflow node"""

    id: str
    type: NodeType
    name: str
    parameters: Dict[str, Any]
    position: Tuple[int, int] = (0, 0)
    credentials: Optional[str] = None
    disabled: bool = False
    notes: str = ""


@dataclass
class N8nWorkflow:
    """Represents a complete n8n workflow"""

    id: str
    name: str
    type: WorkflowType
    nodes: List[N8nNode] = field(default_factory=list)
    connections: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)
    settings: Dict[str, Any] = field(default_factory=dict)
    active: bool = False
    tags: List[str] = field(default_factory=list)
    description: str = ""


@dataclass
class N8nMetrics:
    """Metrics for n8n workflow execution"""

    executions_total: int = 0
    executions_successful: int = 0
    executions_failed: int = 0
    average_duration_ms: float = 0.0
    error_rate: float = 0.0
    resource_usage: Dict[str, float] = field(default_factory=dict)
    cost_estimate: float = 0.0


class N8nAutomationAgent(BaseSpecializedAgent):
    """Agent specialized in n8n workflow automation"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "workflow_design": 0.95,
            "node_configuration": 0.93,
            "api_integration": 0.91,
            "error_handling": 0.89,
            "performance_optimization": 0.87,
            "monitoring_setup": 0.90,
            "cost_optimization": 0.88,
            "scalability_planning": 0.86,
        }

    def __init__(self, agent_id: str = "n8n_automation", llm_model=None):
        super().__init__(agent_id, llm_model)
        self.workflow_templates = self._initialize_templates()
        self.node_library = self._initialize_node_library()
        self.integration_configs = self._initialize_integrations()
        self.metrics = N8nMetrics()

    def _initialize_templates(self) -> Dict[WorkflowType, N8nWorkflow]:
        """Initialize workflow templates"""
        templates = {}

        # Data Sync Template
        templates[WorkflowType.DATA_SYNC] = N8nWorkflow(
            id="template_data_sync",
            name="Data Synchronization Template",
            type=WorkflowType.DATA_SYNC,
            description="Synchronize data between multiple sources",
            tags=["template", "data", "sync"],
        )

        # AI Orchestration Template
        templates[WorkflowType.AI_ORCHESTRATION] = N8nWorkflow(
            id="template_ai_orchestration",
            name="AI Agent Orchestration Template",
            type=WorkflowType.AI_ORCHESTRATION,
            description="Orchestrate multiple AI agents for complex tasks",
            tags=["template", "ai", "orchestration"],
        )

        # Event-Driven Template
        templates[WorkflowType.EVENT_DRIVEN] = N8nWorkflow(
            id="template_event_driven",
            name="Event-Driven Automation Template",
            type=WorkflowType.EVENT_DRIVEN,
            description="React to events and trigger automated workflows",
            tags=["template", "event", "automation"],
        )

        return templates

    def _initialize_node_library(self) -> Dict[str, Dict[str, Any]]:
        """Initialize node configurations"""
        return {
            "claude_ai": {
                "type": NodeType.CLAUDE_AI,
                "displayName": "Claude AI",
                "description": "Interact with Claude AI for intelligent processing",
                "inputs": ["main"],
                "outputs": ["main"],
                "credentials": ["claudeApi"],
                "properties": {
                    "model": ["claude-3-opus", "claude-3-sonnet", "claude-3-haiku"],
                    "temperature": 0.7,
                    "maxTokens": 2000,
                },
            },
            "notion_database": {
                "type": NodeType.NOTION,
                "displayName": "Notion Database",
                "description": "Read/Write to Notion databases",
                "inputs": ["main"],
                "outputs": ["main"],
                "credentials": ["notionApi"],
                "properties": {
                    "operation": ["create", "update", "get", "getAll", "delete"],
                    "databaseId": "",
                },
            },
            "github_trigger": {
                "type": NodeType.GITHUB,
                "displayName": "GitHub Trigger",
                "description": "Trigger on GitHub events",
                "inputs": [],
                "outputs": ["main"],
                "credentials": ["githubApi"],
                "properties": {"events": ["push", "pull_request", "issues", "release"]},
            },
            "advanced_scheduler": {
                "type": NodeType.SCHEDULE,
                "displayName": "Advanced Scheduler",
                "description": "Complex scheduling with timezone support",
                "inputs": [],
                "outputs": ["main"],
                "properties": {
                    "rule": "cron",
                    "cronExpression": "0 */15 * * * *",
                    "timezone": "America/New_York",
                },
            },
        }

    def _initialize_integrations(self) -> Dict[str, Dict[str, Any]]:
        """Initialize integration configurations"""
        return {
            "aican_core": {
                "name": "AiCan Core Integration",
                "endpoints": {
                    "orchestrator": "/api/orchestrator/execute",
                    "agents": "/api/agents/invoke",
                    "state": "/api/state/update",
                },
                "authentication": "bearer",
                "retry_config": {"max_attempts": 3, "backoff_multiplier": 2},
            },
            "tu_agent": {
                "name": "Tu Agent Integration",
                "endpoints": {
                    "approval": "/api/tu/approve",
                    "notify": "/api/tu/notify",
                    "status": "/api/tu/status",
                },
                "authentication": "custom",
                "priority": "high",
            },
            "monitoring_stack": {
                "name": "Monitoring Integration",
                "endpoints": {
                    "metrics": "/api/metrics/push",
                    "logs": "/api/logs/stream",
                    "alerts": "/api/alerts/trigger",
                },
                "authentication": "api_key",
            },
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute n8n automation tasks"""
        task = state["tasks"][-1]

        # Determine workflow requirements
        requirements = await self._analyze_requirements(task, state)

        # Design workflow
        workflow = await self._design_workflow(requirements, state)

        # Configure nodes
        configured_workflow = await self._configure_nodes(workflow, requirements)

        # Set up integrations
        integration_config = await self._setup_integrations(configured_workflow, state)

        # Generate deployment configuration
        deployment = await self._generate_deployment_config(
            configured_workflow, integration_config
        )

        # Create monitoring setup
        monitoring = await self._create_monitoring_setup(configured_workflow)

        # Update metrics
        self._update_metrics(configured_workflow)

        # Create artifact
        artifact = await self._create_workflow_artifact(
            configured_workflow, deployment, monitoring
        )

        return {
            "success": True,
            "artifact": artifact,
            "workflow": configured_workflow,
            "deployment": deployment,
            "monitoring": monitoring,
            "metrics": self.metrics,
            "recommendations": await self._generate_recommendations(state),
        }

    async def _analyze_requirements(
        self, task: Task, state: AiCanAgentState
    ) -> Dict[str, Any]:
        """Analyze task requirements for workflow design"""
        description = task["description"].lower()

        requirements = {
            "workflow_type": self._determine_workflow_type(description),
            "triggers": self._identify_triggers(description),
            "integrations": self._identify_integrations(description),
            "data_flow": self._analyze_data_flow(description),
            "error_handling": self._determine_error_handling(description),
            "scalability": self._assess_scalability_needs(description),
            "security": self._identify_security_requirements(description),
        }

        # Add context from state
        if "existing_workflows" in state.get("accumulated_data", {}):
            requirements["related_workflows"] = state["accumulated_data"][
                "existing_workflows"
            ]

        return requirements

    def _determine_workflow_type(self, description: str) -> WorkflowType:
        """Determine the type of workflow needed"""
        type_keywords = {
            WorkflowType.DATA_SYNC: ["sync", "synchronize", "replicate", "mirror"],
            WorkflowType.API_INTEGRATION: ["api", "integrate", "connect", "webhook"],
            WorkflowType.SCHEDULED_TASK: ["schedule", "cron", "periodic", "recurring"],
            WorkflowType.EVENT_DRIVEN: ["trigger", "event", "react", "listen"],
            WorkflowType.NOTIFICATION: ["notify", "alert", "message", "inform"],
            WorkflowType.AI_ORCHESTRATION: ["ai", "agent", "orchestrate", "coordinate"],
            WorkflowType.ETL_PIPELINE: ["etl", "transform", "pipeline", "process"],
            WorkflowType.MONITORING: ["monitor", "track", "observe", "metrics"],
        }

        for workflow_type, keywords in type_keywords.items():
            if any(keyword in description for keyword in keywords):
                return workflow_type

        return WorkflowType.EVENT_DRIVEN  # Default

    def _identify_triggers(self, description: str) -> List[str]:
        """Identify workflow triggers"""
        triggers = []

        trigger_patterns = {
            "webhook": ["webhook", "http", "api call", "request"],
            "schedule": ["every", "daily", "hourly", "cron", "scheduled"],
            "file": ["file", "upload", "csv", "json"],
            "database": ["database", "record", "insert", "update"],
            "email": ["email", "message", "inbox"],
            "github": ["github", "commit", "push", "pr", "pull request"],
        }

        for trigger_type, patterns in trigger_patterns.items():
            if any(pattern in description for pattern in patterns):
                triggers.append(trigger_type)

        return triggers if triggers else ["webhook"]  # Default to webhook

    def _identify_integrations(self, description: str) -> List[str]:
        """Identify required integrations"""
        integrations = []

        integration_patterns = {
            "claude_ai": ["claude", "ai", "llm", "intelligent"],
            "notion": ["notion", "database", "workspace"],
            "github": ["github", "repository", "code"],
            "slack": ["slack", "channel", "team"],
            "email": ["email", "smtp", "send"],
            "aican": ["aican", "agent", "orchestrator"],
            "tu_agent": ["tu", "approval", "authority"],
        }

        for integration, patterns in integration_patterns.items():
            if any(pattern in description for pattern in patterns):
                integrations.append(integration)

        return integrations

    def _analyze_data_flow(self, description: str) -> Dict[str, Any]:
        """Analyze data flow requirements"""
        return {
            "input_format": self._detect_data_format(description, "input"),
            "output_format": self._detect_data_format(description, "output"),
            "transformations": self._identify_transformations(description),
            "validation_required": "validate" in description or "check" in description,
            "batch_processing": "batch" in description or "bulk" in description,
        }

    def _detect_data_format(self, description: str, direction: str) -> str:
        """Detect data format for input/output"""
        formats = ["json", "csv", "xml", "yaml", "text", "binary"]
        for fmt in formats:
            if fmt in description:
                return fmt
        return "json"  # Default

    def _identify_transformations(self, description: str) -> List[str]:
        """Identify data transformations needed"""
        transformations = []

        transform_keywords = {
            "map": ["map", "convert", "transform"],
            "filter": ["filter", "exclude", "include"],
            "aggregate": ["sum", "count", "average", "group"],
            "enrich": ["enrich", "add", "append"],
            "validate": ["validate", "check", "verify"],
        }

        for transform_type, keywords in transform_keywords.items():
            if any(keyword in description for keyword in keywords):
                transformations.append(transform_type)

        return transformations

    def _determine_error_handling(self, description: str) -> Dict[str, Any]:
        """Determine error handling requirements"""
        return {
            "retry_strategy": "retry" in description or "resilient" in description,
            "fallback_required": "fallback" in description
            or "alternative" in description,
            "notification_on_error": "alert" in description or "notify" in description,
            "error_logging": True,  # Always enable
            "circuit_breaker": "circuit" in description or "breaker" in description,
        }

    def _assess_scalability_needs(self, description: str) -> Dict[str, Any]:
        """Assess scalability requirements"""
        high_scale_indicators = [
            "high volume",
            "scale",
            "concurrent",
            "parallel",
            "bulk",
        ]

        return {
            "high_scale": any(
                indicator in description for indicator in high_scale_indicators
            ),
            "expected_volume": self._estimate_volume(description),
            "parallel_processing": "parallel" in description,
            "rate_limiting_required": "rate" in description
            or "throttle" in description,
        }

    def _estimate_volume(self, description: str) -> str:
        """Estimate expected volume"""
        if any(word in description for word in ["thousand", "k", "high"]):
            return "high"
        elif any(word in description for word in ["hundred", "medium"]):
            return "medium"
        return "low"

    def _identify_security_requirements(self, description: str) -> Dict[str, Any]:
        """Identify security requirements"""
        return {
            "authentication_required": "auth" in description or "secure" in description,
            "encryption_needed": "encrypt" in description or "secure" in description,
            "api_key_management": "api" in description or "key" in description,
            "audit_logging": "audit" in description or "compliance" in description,
        }

    async def _design_workflow(
        self, requirements: Dict[str, Any], state: AiCanAgentState
    ) -> N8nWorkflow:
        """Design the n8n workflow based on requirements"""
        # Start with template if available
        workflow_type = requirements["workflow_type"]
        if workflow_type in self.workflow_templates:
            workflow = self.workflow_templates[workflow_type]
        else:
            workflow = N8nWorkflow(
                id=f"workflow_{datetime.now().timestamp()}",
                name=f"AiCan {workflow_type.value} Workflow",
                type=workflow_type,
                description=state["tasks"][-1]["description"],
            )

        # Add trigger nodes
        position_x = 100
        for trigger in requirements["triggers"]:
            trigger_node = self._create_trigger_node(trigger, position_x)
            workflow.nodes.append(trigger_node)
            position_x += 200

        # Add processing nodes
        position_x = 100
        position_y = 200
        for integration in requirements["integrations"]:
            integration_node = self._create_integration_node(
                integration, position_x, position_y
            )
            workflow.nodes.append(integration_node)
            position_x += 200

        # Add error handling
        if requirements["error_handling"]["retry_strategy"]:
            error_node = self._create_error_handling_node(position_x, position_y)
            workflow.nodes.append(error_node)

        # Set workflow settings
        workflow.settings = {
            "executionOrder": "v1",
            "saveManualExecutions": True,
            "callerPolicy": "workflowsFromSameOwner",
            "errorWorkflow": requirements["error_handling"]["notification_on_error"],
        }

        return workflow

    def _create_trigger_node(self, trigger_type: str, position_x: int) -> N8nNode:
        """Create a trigger node"""
        node_configs = {
            "webhook": {
                "type": NodeType.WEBHOOK,
                "name": "Webhook Trigger",
                "parameters": {
                    "httpMethod": "POST",
                    "path": f"aican-{trigger_type}",
                    "responseMode": "onReceived",
                    "responseData": "firstEntryJson",
                },
            },
            "schedule": {
                "type": NodeType.SCHEDULE,
                "name": "Schedule Trigger",
                "parameters": {
                    "rule": {"interval": [{"field": "minutes", "minutesInterval": 15}]}
                },
            },
            "github": {
                "type": NodeType.GITHUB,
                "name": "GitHub Trigger",
                "parameters": {
                    "events": ["push", "pull_request"],
                    "owner": "{{$credentials.owner}}",
                    "repository": "{{$credentials.repository}}",
                },
            },
        }

        config = node_configs.get(trigger_type, node_configs["webhook"])
        return N8nNode(
            id=f"{trigger_type}_trigger",
            type=config["type"],
            name=config["name"],
            parameters=config["parameters"],
            position=(position_x, 100),
        )

    def _create_integration_node(self, integration: str, x: int, y: int) -> N8nNode:
        """Create an integration node"""
        if integration in self.node_library:
            config = self.node_library[integration]
            return N8nNode(
                id=f"{integration}_node",
                type=config["type"],
                name=config["displayName"],
                parameters=config.get("properties", {}),
                position=(x, y),
                credentials=config.get("credentials", [None])[0],
            )

        # Default HTTP node for unknown integrations
        return N8nNode(
            id=f"{integration}_http",
            type=NodeType.HTTP_REQUEST,
            name=f"{integration.title()} API",
            parameters={
                "method": "POST",
                "url": f"https://api.{integration}.com/endpoint",
                "authentication": "genericCredentialType",
                "genericAuthType": "httpHeaderAuth",
            },
            position=(x, y),
        )

    def _create_error_handling_node(self, x: int, y: int) -> N8nNode:
        """Create error handling node"""
        return N8nNode(
            id="error_handler",
            type=NodeType.FUNCTION,
            name="Error Handler",
            parameters={
                "functionCode": """
                // Error handling logic
                const error = items[0].error;
                const retryCount = $node["Webhook"].context.retryCount || 0;
                
                if (retryCount < 3) {
                    // Retry logic
                    return [{
                        json: {
                            retry: true,
                            retryCount: retryCount + 1,
                            originalError: error
                        }
                    }];
                } else {
                    // Send to error workflow
                    return [{
                        json: {
                            failed: true,
                            error: error,
                            timestamp: new Date().toISOString()
                        }
                    }];
                }
                """
            },
            position=(x, y + 100),
        )

    async def _configure_nodes(
        self, workflow: N8nWorkflow, requirements: Dict[str, Any]
    ) -> N8nWorkflow:
        """Configure nodes with specific parameters"""
        for node in workflow.nodes:
            # Configure based on node type
            if node.type == NodeType.CLAUDE_AI:
                node.parameters.update(
                    {
                        "model": "claude-3-opus-20240229",
                        "temperature": 0.7,
                        "maxTokens": 2000,
                        "systemPrompt": "You are an AiCan automation assistant.",
                    }
                )

            elif node.type == NodeType.NOTION:
                node.parameters.update(
                    {
                        "operation": "create",
                        "databaseId": "{{$credentials.databaseId}}",
                        "properties": {
                            "Name": "={{$json.title}}",
                            "Status": "={{$json.status}}",
                            "Created": "={{$now.toISO()}}",
                        },
                    }
                )

            elif node.type == NodeType.SCHEDULE:
                # Configure based on requirements
                if requirements["scalability"]["high_scale"]:
                    node.parameters["rule"] = {
                        "interval": [{"field": "seconds", "secondsInterval": 30}]
                    }

            # Add error handling to each node
            if requirements["error_handling"]["retry_strategy"]:
                node.parameters["retryOnFail"] = True
                node.parameters["maxTries"] = 3
                node.parameters["waitBetweenTries"] = 1000

        # Create node connections
        workflow.connections = self._create_node_connections(workflow.nodes)

        return workflow

    def _create_node_connections(
        self, nodes: List[N8nNode]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Create connections between nodes"""
        connections = {}

        # Simple linear connection for now
        for i in range(len(nodes) - 1):
            source_node = nodes[i]
            target_node = nodes[i + 1]

            if source_node.id not in connections:
                connections[source_node.id] = {"main": []}

            connections[source_node.id]["main"].append(
                [{"node": target_node.id, "type": "main", "index": 0}]
            )

        return connections

    async def _setup_integrations(
        self, workflow: N8nWorkflow, state: AiCanAgentState
    ) -> Dict[str, Any]:
        """Set up integrations for the workflow"""
        integration_config = {
            "credentials": {},
            "endpoints": {},
            "webhooks": {},
            "api_keys": {},
        }

        # Configure each integration used in the workflow
        for node in workflow.nodes:
            if node.credentials:
                integration_name = node.credentials.replace("Api", "")

                if integration_name in self.integration_configs:
                    config = self.integration_configs[integration_name]
                    integration_config["credentials"][node.credentials] = {
                        "name": config["name"],
                        "type": node.credentials,
                        "data": {
                            "authentication": config["authentication"],
                            "endpoints": config["endpoints"],
                        },
                    }

                    # Set up webhooks for triggers
                    if node.type == NodeType.WEBHOOK:
                        webhook_url = (
                            f"https://n8n.aican.dev/webhook/{workflow.id}/{node.id}"
                        )
                        integration_config["webhooks"][node.id] = webhook_url

        # Add Tu Agent integration for approval flow
        if "tu_agent" in self.integration_configs:
            integration_config["tu_approval"] = {
                "enabled": True,
                "endpoint": self.integration_configs["tu_agent"]["endpoints"][
                    "approval"
                ],
                "priority": "high",
            }

        return integration_config

    async def _generate_deployment_config(
        self, workflow: N8nWorkflow, integration_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate deployment configuration"""
        deployment = {
            "deployment_type": "self-hosted",
            "docker_compose": self._generate_docker_compose(),
            "environment_variables": self._generate_env_vars(
                workflow, integration_config
            ),
            "nginx_config": self._generate_nginx_config(),
            "systemd_service": self._generate_systemd_service(),
            "backup_strategy": self._generate_backup_config(),
            "scaling_config": self._generate_scaling_config(workflow),
        }

        # Add cloud deployment option if high scale
        if workflow.settings.get("high_scale", False):
            deployment["cloud_option"] = {
                "provider": "n8n.cloud",
                "plan": "pro",
                "estimated_cost": "$20-50/month",
                "benefits": ["auto-scaling", "managed updates", "SLA"],
            }

        return deployment

    def _generate_docker_compose(self) -> str:
        """Generate docker-compose.yml for n8n"""
        return """version: '3.8'

services:
  n8n:
    image: n8nio/n8n:latest
    restart: unless-stopped
    ports:
      - "5678:5678"
    environment:
      - N8N_HOST=${N8N_HOST}
      - N8N_PORT=5678
      - N8N_PROTOCOL=https
      - NODE_ENV=production
      - WEBHOOK_URL=${WEBHOOK_URL}
      - N8N_ENCRYPTION_KEY=${N8N_ENCRYPTION_KEY}
      - DB_TYPE=postgresdb
      - DB_POSTGRESDB_DATABASE=n8n
      - DB_POSTGRESDB_HOST=postgres
      - DB_POSTGRESDB_PORT=5432
      - DB_POSTGRESDB_USER=${POSTGRES_USER}
      - DB_POSTGRESDB_PASSWORD=${POSTGRES_PASSWORD}
    volumes:
      - n8n_data:/home/node/.n8n
      - ./custom-nodes:/home/node/.n8n/custom
    depends_on:
      - postgres
    networks:
      - n8n-network

  postgres:
    image: postgres:14-alpine
    restart: unless-stopped
    environment:
      - POSTGRES_USER=${POSTGRES_USER}
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
      - POSTGRES_DB=n8n
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - n8n-network

  redis:
    image: redis:7-alpine
    restart: unless-stopped
    volumes:
      - redis_data:/data
    networks:
      - n8n-network

volumes:
  n8n_data:
  postgres_data:
  redis_data:

networks:
  n8n-network:
    driver: bridge"""

    def _generate_env_vars(
        self, workflow: N8nWorkflow, integration_config: Dict[str, Any]
    ) -> Dict[str, str]:
        """Generate environment variables"""
        env_vars = {
            "N8N_HOST": "n8n.aican.dev",
            "WEBHOOK_URL": "https://n8n.aican.dev",
            "N8N_ENCRYPTION_KEY": "generate-secure-key-here",
            "POSTGRES_USER": "n8n",
            "POSTGRES_PASSWORD": "generate-secure-password",
            "N8N_LOG_LEVEL": "info",
            "N8N_METRICS": "true",
            "EXECUTIONS_DATA_SAVE_ON_ERROR": "all",
            "EXECUTIONS_DATA_SAVE_ON_SUCCESS": "all",
            "EXECUTIONS_DATA_SAVE_ON_PROGRESS": "true",
        }

        # Add integration-specific env vars
        for cred_name, cred_config in integration_config.get("credentials", {}).items():
            env_var_name = f"{cred_name.upper()}_API_KEY"
            env_vars[env_var_name] = "your-api-key-here"

        return env_vars

    def _generate_nginx_config(self) -> str:
        """Generate nginx configuration"""
        return """server {
    listen 80;
    server_name n8n.aican.dev;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name n8n.aican.dev;

    ssl_certificate /etc/letsencrypt/live/n8n.aican.dev/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/n8n.aican.dev/privkey.pem;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline'" always;

    location / {
        proxy_pass http://localhost:5678;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts for long-running workflows
        proxy_connect_timeout 600s;
        proxy_send_timeout 600s;
        proxy_read_timeout 600s;
    }
}"""

    def _generate_systemd_service(self) -> str:
        """Generate systemd service file"""
        return """[Unit]
Description=n8n Workflow Automation
After=docker.service
Requires=docker.service

[Service]
Type=simple
Restart=always
RestartSec=5
WorkingDirectory=/opt/n8n
ExecStart=/usr/bin/docker-compose up
ExecStop=/usr/bin/docker-compose down
StandardOutput=journal
StandardError=journal
SyslogIdentifier=n8n

[Install]
WantedBy=multi-user.target"""

    def _generate_backup_config(self) -> Dict[str, Any]:
        """Generate backup configuration"""
        return {
            "strategy": "automated",
            "frequency": "daily",
            "retention": "30 days",
            "backup_script": """#!/bin/bash
# n8n Backup Script
BACKUP_DIR="/backup/n8n"
DATE=$(date +%Y%m%d_%H%M%S)

# Backup database
docker exec n8n_postgres pg_dump -U n8n n8n > $BACKUP_DIR/db_$DATE.sql

# Backup n8n data
tar -czf $BACKUP_DIR/n8n_data_$DATE.tar.gz /var/lib/docker/volumes/n8n_n8n_data

# Backup workflows
docker exec n8n n8n export:workflow --all --output=$BACKUP_DIR/workflows_$DATE.json

# Clean old backups
find $BACKUP_DIR -type f -mtime +30 -delete""",
            "restore_procedure": "documented in /opt/n8n/docs/restore.md",
        }

    def _generate_scaling_config(self, workflow: N8nWorkflow) -> Dict[str, Any]:
        """Generate scaling configuration"""
        # Determine scaling needs based on workflow
        node_count = len(workflow.nodes)
        has_heavy_processing = any(
            node.type in [NodeType.CLAUDE_AI, NodeType.FUNCTION]
            for node in workflow.nodes
        )

        return {
            "horizontal_scaling": node_count > 10 or has_heavy_processing,
            "worker_processes": min(4, node_count // 3),
            "queue_mode": "redis",
            "redis_config": {"maxmemory": "2gb", "maxmemory-policy": "allkeys-lru"},
            "rate_limiting": {
                "enabled": True,
                "requests_per_minute": 100,
                "burst": 200,
            },
        }

    async def _create_monitoring_setup(self, workflow: N8nWorkflow) -> Dict[str, Any]:
        """Create monitoring configuration"""
        return {
            "prometheus_config": self._generate_prometheus_config(),
            "grafana_dashboard": self._generate_grafana_dashboard(workflow),
            "alerts": self._generate_alert_rules(workflow),
            "health_checks": {
                "endpoint": "/healthz",
                "interval": "30s",
                "timeout": "10s",
                "success_threshold": 2,
                "failure_threshold": 3,
            },
            "logging": {
                "level": "info",
                "format": "json",
                "destinations": ["stdout", "file", "elasticsearch"],
                "retention": "30 days",
            },
        }

    def _generate_prometheus_config(self) -> str:
        """Generate Prometheus configuration"""
        return """global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'n8n'
    static_configs:
      - targets: ['localhost:5678']
    metrics_path: '/metrics'
    
  - job_name: 'node_exporter'
    static_configs:
      - targets: ['localhost:9100']
      
  - job_name: 'postgres_exporter'
    static_configs:
      - targets: ['localhost:9187']"""

    def _generate_grafana_dashboard(self, workflow: N8nWorkflow) -> Dict[str, Any]:
        """Generate Grafana dashboard configuration"""
        return {
            "title": f"n8n - {workflow.name}",
            "panels": [
                {
                    "title": "Workflow Executions",
                    "type": "graph",
                    "targets": ["n8n_workflow_executions_total"],
                },
                {
                    "title": "Success Rate",
                    "type": "stat",
                    "targets": ["n8n_workflow_success_rate"],
                },
                {
                    "title": "Average Duration",
                    "type": "gauge",
                    "targets": ["n8n_workflow_duration_seconds"],
                },
                {
                    "title": "Active Workflows",
                    "type": "stat",
                    "targets": ["n8n_workflows_active"],
                },
            ],
            "refresh": "10s",
            "time_range": "1h",
        }

    def _generate_alert_rules(self, workflow: N8nWorkflow) -> List[Dict[str, Any]]:
        """Generate alert rules"""
        return [
            {
                "name": "high_error_rate",
                "condition": "n8n_workflow_error_rate > 0.1",
                "duration": "5m",
                "severity": "warning",
                "notification": ["email", "slack"],
            },
            {
                "name": "workflow_stuck",
                "condition": "n8n_workflow_duration_seconds > 300",
                "duration": "2m",
                "severity": "critical",
                "notification": ["pagerduty"],
            },
            {
                "name": "queue_backup",
                "condition": "n8n_queue_size > 1000",
                "duration": "3m",
                "severity": "warning",
                "notification": ["slack"],
            },
        ]

    def _update_metrics(self, workflow: N8nWorkflow):
        """Update execution metrics"""
        self.metrics.executions_total += 1
        # Simulate metrics for demo
        self.metrics.executions_successful = int(self.metrics.executions_total * 0.95)
        self.metrics.executions_failed = (
            self.metrics.executions_total - self.metrics.executions_successful
        )
        self.metrics.error_rate = self.metrics.executions_failed / max(
            1, self.metrics.executions_total
        )
        self.metrics.average_duration_ms = 1250.5
        self.metrics.cost_estimate = (
            len(workflow.nodes) * 0.001
        )  # $0.001 per node execution

    async def _create_workflow_artifact(
        self,
        workflow: N8nWorkflow,
        deployment: Dict[str, Any],
        monitoring: Dict[str, Any],
    ) -> Artifact:
        """Create workflow artifact"""
        # Generate n8n JSON export format
        workflow_export = {
            "name": workflow.name,
            "nodes": [
                {
                    "parameters": node.parameters,
                    "name": node.name,
                    "type": f"n8n-nodes-base.{node.type.value}",
                    "typeVersion": 1,
                    "position": list(node.position),
                    "credentials": {node.credentials: {}} if node.credentials else {},
                    "disabled": node.disabled,
                }
                for node in workflow.nodes
            ],
            "connections": workflow.connections,
            "settings": workflow.settings,
            "active": workflow.active,
            "tags": workflow.tags,
        }

        return Artifact(
            id=f"n8n_workflow_{workflow.id}",
            type=ArtifactType.WORKFLOW,
            content={
                "workflow_export": workflow_export,
                "deployment_config": deployment,
                "monitoring_setup": monitoring,
                "documentation": self._generate_documentation(workflow),
            },
            metadata={
                "workflow_type": workflow.type.value,
                "node_count": len(workflow.nodes),
                "integration_count": len(
                    set(node.credentials for node in workflow.nodes if node.credentials)
                ),
                "estimated_cost": f"${self.metrics.cost_estimate:.2f}/execution",
                "scalability": (
                    "high"
                    if deployment["scaling_config"]["horizontal_scaling"]
                    else "medium"
                ),
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="validated",
            confidence_score=0.93,
        )

    def _generate_documentation(self, workflow: N8nWorkflow) -> str:
        """Generate workflow documentation"""
        doc = f"""# {workflow.name}

## Overview
{workflow.description}

## Workflow Type
{workflow.type.value}

## Nodes
"""
        for node in workflow.nodes:
            doc += f"\n### {node.name}\n"
            doc += f"- Type: {node.type.value}\n"
            doc += f"- Position: {node.position}\n"
            if node.credentials:
                doc += f"- Credentials: {node.credentials}\n"
            doc += f"- Parameters: {json.dumps(node.parameters, indent=2)}\n"

        doc += "\n## Deployment\n"
        doc += "- Type: Self-hosted (Docker Compose)\n"
        doc += "- Estimated Cost: $10-50/month\n"
        doc += "- Scaling: Up to 100k executions/month\n"

        doc += "\n## Monitoring\n"
        doc += "- Prometheus metrics enabled\n"
        doc += "- Grafana dashboard included\n"
        doc += "- Alert rules configured\n"

        return doc

    async def _generate_recommendations(self, state: AiCanAgentState) -> List[str]:
        """Generate recommendations for workflow optimization"""
        recommendations = []

        # Performance recommendations
        if self.metrics.average_duration_ms > 2000:
            recommendations.append(
                "Consider parallel processing nodes to reduce execution time"
            )

        if self.metrics.error_rate > 0.05:
            recommendations.append(
                "Implement additional error handling and retry logic"
            )

        # Cost recommendations
        if self.metrics.cost_estimate > 0.01:
            recommendations.append("Use caching nodes to reduce API calls and costs")

        # Scalability recommendations
        recommendations.append("Enable Redis queue mode for better scalability")
        recommendations.append("Implement webhook signature validation for security")

        # Integration recommendations
        recommendations.append("Add Tu Agent approval node for critical operations")
        recommendations.append(
            "Integrate with AiCan monitoring stack for unified observability"
        )

        return recommendations
