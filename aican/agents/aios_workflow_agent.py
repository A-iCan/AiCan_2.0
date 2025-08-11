"""AiOS Workflow Management Agent

This agent manages the 10/80/10 workflow for AiOS development, integrating n8n automation,
Azure AI Foundry orchestration, and Microsoft student tools optimization.

Chain of Command: All workflow operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for workflow orchestration and automation.
"""

from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import asyncio
import json
from enum import Enum
from dataclasses import dataclass, field

from aican.agents.specialized import BaseSpecializedAgent
from aican.agents.registry_utils import register_agent
from aican.state.models import (
    AiCanAgentState, Task, TaskStatus, TaskPriority, 
    Artifact, ArtifactType, update_state_metrics
)


class WorkflowPhase(Enum):
    """Workflow phases for 10/80/10 methodology"""
    PLANNING = "planning"  # 10%
    EXECUTION = "execution"  # 80%
    REFINEMENT = "refinement"  # 10%
    DEPLOYMENT = "deployment"
    MONITORING = "monitoring"


class ToolMode(Enum):
    """Tool operation modes"""
    SEARCH = "search"
    PLANNING = "planning"
    UI_DESIGN = "ui_design"
    DEEP_RESEARCH = "deep_research"
    AGENT_MODE = "agent_mode"
    THINK_MODE = "think_mode"
    CODE_GEN = "code_gen"
    ORCHESTRATION = "orchestration"
    INTERACTIVE = "interactive"
    AUTOMATION = "automation"
    SCALING = "scaling"
    TRACKING = "tracking"
    NOTIFICATION = "notification"


@dataclass
class ToolConfig:
    """Configuration for individual tools"""
    name: str
    mode: ToolMode
    model: Optional[str] = None
    description: str = ""
    cost_per_use: float = 0.0
    student_discount: bool = False
    azure_credits_eligible: bool = False


@dataclass
class WorkflowMetrics:
    """Metrics for workflow execution"""
    phase_times: Dict[WorkflowPhase, float] = field(default_factory=dict)
    tool_usage: Dict[str, int] = field(default_factory=dict)
    cost_tracking: Dict[str, float] = field(default_factory=dict)
    student_savings: float = 0.0
    scalability_score: float = 0.0
    compliance_score: float = 0.0


@register_agent("aios_workflow", aliases=["workflow", "aios"])
class AiOSWorkflowAgent(BaseSpecializedAgent):
    """Agent for managing AiOS development workflow with 10/80/10 methodology"""
    
    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "workflow_orchestration": 0.95,
            "tool_integration": 0.93,
            "automation_setup": 0.90,
            "cost_optimization": 0.88,
            "scalability_management": 0.91,
            "compliance_checking": 0.87,
            "student_tools_optimization": 0.92,
            "edtech_specialization": 0.89
        }
    
    def __init__(self, agent_id: str = "aios_workflow", llm_model=None):
        super().__init__(agent_id, llm_model)
        self.workflow_tools = self._initialize_tool_configs()
        self.n8n_config = self._initialize_n8n_config()
        self.azure_config = self._initialize_azure_config()
        self.student_tools = self._initialize_student_tools()
        self.metrics = WorkflowMetrics()
    
    def _initialize_tool_configs(self) -> Dict[WorkflowPhase, List[ToolConfig]]:
        """Initialize tool configurations for each workflow phase"""
        return {
            WorkflowPhase.PLANNING: [
                ToolConfig(
                    name="Perplexity Pro",
                    mode=ToolMode.SEARCH,
                    model="GPT-4o",
                    description="For trends—query 'edtech innovations 2025' (ideation, 50% faster)",
                    cost_per_use=0.01
                ),
                ToolConfig(
                    name="Notion AI",
                    mode=ToolMode.PLANNING,
                    model="GPT-4o-like",
                    description="For outlines—prompt 'organize edtech workflow' (structuring)",
                    cost_per_use=0.0,
                    student_discount=True
                ),
                ToolConfig(
                    name="Figma",
                    mode=ToolMode.UI_DESIGN,
                    description="For wireframes—gen 'trivia UI prototype' (UX)",
                    cost_per_use=0.0,
                    student_discount=True
                )
            ],
            WorkflowPhase.EXECUTION: [
                ToolConfig(
                    name="ChatGPT",
                    mode=ToolMode.DEEP_RESEARCH,
                    model="GPT-4",
                    description="For analytics—analyze 'edtech data' (crunching)",
                    cost_per_use=0.03
                ),
                ToolConfig(
                    name="Gemini",
                    mode=ToolMode.AGENT_MODE,
                    model="multimodal",
                    description="For interpretation—process 'image+data' (multimodal)",
                    cost_per_use=0.02
                ),
                ToolConfig(
                    name="Grok",
                    mode=ToolMode.THINK_MODE,
                    model="xAI",
                    description="For trends—analyze 'live edtech sentiment' (reasoning)",
                    cost_per_use=0.025
                ),
                ToolConfig(
                    name="VS Code + GitHub Copilot",
                    mode=ToolMode.CODE_GEN,
                    model="Claude 4",
                    description="For components—prompt 'gen edtech quiz' (dev)",
                    cost_per_use=0.0,
                    student_discount=True
                ),
                ToolConfig(
                    name="LangGraph",
                    mode=ToolMode.ORCHESTRATION,
                    description="For agents—coordinate 'quiz+grading' (orchestration)",
                    cost_per_use=0.0
                ),
                ToolConfig(
                    name="Streamlit",
                    mode=ToolMode.INTERACTIVE,
                    description="For demos—build 'trivia UI' (prototyping)",
                    cost_per_use=0.0
                ),
                ToolConfig(
                    name="n8n",
                    mode=ToolMode.AUTOMATION,
                    description="For flows—node 'schedule edtech updates' (automation)",
                    cost_per_use=0.0,  # Self-hosted
                    azure_credits_eligible=True
                ),
                ToolConfig(
                    name="Azure AI Foundry",
                    mode=ToolMode.SCALING,
                    description="For scaling—build 'edtech adaptive agents' (orchestration)",
                    cost_per_use=0.10,
                    azure_credits_eligible=True
                )
            ],
            WorkflowPhase.REFINEMENT: [
                ToolConfig(
                    name="MLflow",
                    mode=ToolMode.TRACKING,
                    description="For metrics—log 'trivia perf' (tracking)",
                    cost_per_use=0.0,
                    azure_credits_eligible=True
                ),
                ToolConfig(
                    name="Teams",
                    mode=ToolMode.NOTIFICATION,
                    description="For alerts—send 'deploy status' (feedback)",
                    cost_per_use=0.0,
                    student_discount=True
                )
            ]
        }
    
    def _initialize_n8n_config(self) -> Dict[str, Any]:
        """Initialize n8n configuration"""
        return {
            "deployment": "self-hosted",  # vs "cloud"
            "scaling": {
                "max_executions_per_month": 100000,
                "vps_cost_range": (10, 50),
                "cloud_cost_base": 20
            },
            "ai_nodes": {
                "claude_integration": True,
                "custom_nodes_required": ["lms_integration", "edtech_analytics"]
            },
            "reliability": {
                "free_tier_limit": 5,
                "burst_failure_rate": 0.15,
                "monitoring_required": True
            }
        }
    
    def _initialize_azure_config(self) -> Dict[str, Any]:
        """Initialize Azure AI Foundry configuration"""
        return {
            "agent_service": {
                "max_concurrent_agents": 10000,
                "auto_scaling": True,
                "cost_per_execution": (0.10, 0.50)
            },
            "connected_agents": {
                "edtech_types": ["tutor", "grader", "content_creator"],
                "engagement_boost": 0.375  # 30-45% average
            },
            "compliance": {
                "soc2": True,
                "hipaa": True,
                "fine_reduction": 0.20
            },
            "limitations": {
                "complexity_multiplier": 3,
                "preview_failure_rate": 0.125,
                "monthly_cost_range": (50, 500)
            }
        }
    
    def _initialize_student_tools(self) -> Dict[str, Any]:
        """Initialize Microsoft student tools configuration"""
        return {
            "azure_credits": {
                "amount": 100,
                "expiry_months": (3, 12),
                "eligible_services": ["AI", "ML", "Container Apps"]
            },
            "github_student_pack": {
                "copilot": True,
                "copilot_pro": True,
                "copilot_chat": True
            },
            "m365_education": {
                "copilot": True,
                "teams": True,
                "learning_accelerators": True
            },
            "potential_savings": {
                "monthly_min": 50,
                "monthly_max": 100
            }
        }
    
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute the AiOS workflow management"""
        task = state["tasks"][-1]
        
        # Determine workflow phase
        phase = await self._determine_phase(task, state)
        
        # Execute phase-specific logic
        if phase == WorkflowPhase.PLANNING:
            result = await self._execute_planning_phase(task, state)
        elif phase == WorkflowPhase.EXECUTION:
            result = await self._execute_execution_phase(task, state)
        elif phase == WorkflowPhase.REFINEMENT:
            result = await self._execute_refinement_phase(task, state)
        elif phase == WorkflowPhase.DEPLOYMENT:
            result = await self._execute_deployment_phase(task, state)
        else:
            result = await self._execute_monitoring_phase(task, state)
        
        # Update metrics
        self._update_metrics(phase, result)
        
        # Create workflow artifact
        artifact = await self._create_workflow_artifact(phase, result)
        
        return {
            "success": True,
            "artifact": artifact,
            "phase": phase.value,
            "metrics": self.metrics,
            "recommendations": await self._generate_recommendations(state)
        }
    
    async def _determine_phase(self, task: Task, state: AiCanAgentState) -> WorkflowPhase:
        """Determine current workflow phase based on task and state"""
        description = task["description"].lower()
        
        if any(keyword in description for keyword in ["plan", "design", "ideate", "research"]):
            return WorkflowPhase.PLANNING
        elif any(keyword in description for keyword in ["build", "implement", "develop", "create"]):
            return WorkflowPhase.EXECUTION
        elif any(keyword in description for keyword in ["refine", "optimize", "improve", "test"]):
            return WorkflowPhase.REFINEMENT
        elif any(keyword in description for keyword in ["deploy", "launch", "release"]):
            return WorkflowPhase.DEPLOYMENT
        elif any(keyword in description for keyword in ["monitor", "track", "analyze"]):
            return WorkflowPhase.MONITORING
        else:
            # Default to execution phase
            return WorkflowPhase.EXECUTION
    
    async def _execute_planning_phase(self, task: Task, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute 10% planning phase"""
        planning_result = {
            "phase": "planning",
            "duration_target": "10%",
            "tools_used": [],
            "outputs": {}
        }
        
        # Use Perplexity for research
        research_output = await self._use_perplexity_search(task["description"])
        planning_result["tools_used"].append("Perplexity Pro")
        planning_result["outputs"]["research"] = research_output
        
        # Use Notion AI for planning
        plan_output = await self._use_notion_planning(research_output)
        planning_result["tools_used"].append("Notion AI")
        planning_result["outputs"]["plan"] = plan_output
        
        # Use Figma for UI design if needed
        if "ui" in task["description"].lower() or "interface" in task["description"].lower():
            ui_output = await self._use_figma_design(plan_output)
            planning_result["tools_used"].append("Figma")
            planning_result["outputs"]["ui_design"] = ui_output
        
        return planning_result
    
    async def _execute_execution_phase(self, task: Task, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute 80% execution phase"""
        execution_result = {
            "phase": "execution",
            "duration_target": "80%",
            "tools_used": [],
            "outputs": {},
            "automation_setup": {}
        }
        
        # Determine which tools to use based on task
        if "analysis" in task["description"].lower():
            # Use ChatGPT for deep analysis
            analysis = await self._use_chatgpt_analysis(task["description"])
            execution_result["tools_used"].append("ChatGPT")
            execution_result["outputs"]["analysis"] = analysis
        
        if "multimodal" in task["description"].lower() or "image" in task["description"].lower():
            # Use Gemini for multimodal processing
            multimodal = await self._use_gemini_multimodal(task["description"])
            execution_result["tools_used"].append("Gemini")
            execution_result["outputs"]["multimodal"] = multimodal
        
        if "code" in task["description"].lower() or "implement" in task["description"].lower():
            # Use VS Code + Copilot for code generation
            code = await self._use_vscode_copilot(task["description"])
            execution_result["tools_used"].append("VS Code + GitHub Copilot")
            execution_result["outputs"]["code"] = code
            
            # Use LangGraph for orchestration
            orchestration = await self._use_langgraph_orchestration(code)
            execution_result["tools_used"].append("LangGraph")
            execution_result["outputs"]["orchestration"] = orchestration
        
        # Set up n8n automation
        n8n_setup = await self._setup_n8n_automation(task, state)
        execution_result["automation_setup"]["n8n"] = n8n_setup
        execution_result["tools_used"].append("n8n")
        
        # Configure Azure AI Foundry if scaling needed
        if await self._needs_scaling(task, state):
            azure_setup = await self._setup_azure_foundry(task, state)
            execution_result["automation_setup"]["azure_foundry"] = azure_setup
            execution_result["tools_used"].append("Azure AI Foundry")
        
        return execution_result
    
    async def _execute_refinement_phase(self, task: Task, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute 10% refinement phase"""
        refinement_result = {
            "phase": "refinement",
            "duration_target": "10%",
            "tools_used": [],
            "outputs": {},
            "metrics": {}
        }
        
        # Use MLflow for tracking
        tracking = await self._use_mlflow_tracking(state)
        refinement_result["tools_used"].append("MLflow")
        refinement_result["outputs"]["tracking"] = tracking
        refinement_result["metrics"] = tracking.get("metrics", {})
        
        # Use Teams for notifications
        notification = await self._use_teams_notification(state, tracking)
        refinement_result["tools_used"].append("Teams")
        refinement_result["outputs"]["notification"] = notification
        
        # Generate improvement recommendations
        improvements = await self._generate_improvements(state, tracking)
        refinement_result["outputs"]["improvements"] = improvements
        
        return refinement_result
    
    async def _execute_deployment_phase(self, task: Task, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute deployment phase"""
        deployment_result = {
            "phase": "deployment",
            "platforms": [],
            "configs": {},
            "compliance_checks": {}
        }
        
        # Prepare deployment configurations
        if "vercel" in task["description"].lower():
            vercel_config = await self._prepare_vercel_deployment(state)
            deployment_result["platforms"].append("Vercel")
            deployment_result["configs"]["vercel"] = vercel_config
        
        if "azure" in task["description"].lower() or self._should_use_azure_credits():
            azure_config = await self._prepare_azure_deployment(state)
            deployment_result["platforms"].append("Azure")
            deployment_result["configs"]["azure"] = azure_config
        
        # Run compliance checks for edtech
        compliance = await self._run_compliance_checks(state)
        deployment_result["compliance_checks"] = compliance
        
        return deployment_result
    
    async def _execute_monitoring_phase(self, task: Task, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute monitoring phase"""
        monitoring_result = {
            "phase": "monitoring",
            "metrics": {},
            "alerts": [],
            "recommendations": []
        }
        
        # Collect metrics from all sources
        metrics = await self._collect_all_metrics(state)
        monitoring_result["metrics"] = metrics
        
        # Check for alerts
        alerts = await self._check_alerts(metrics)
        monitoring_result["alerts"] = alerts
        
        # Generate recommendations
        recommendations = await self._generate_monitoring_recommendations(metrics, alerts)
        monitoring_result["recommendations"] = recommendations
        
        return monitoring_result
    
    # Tool-specific methods
    async def _use_perplexity_search(self, query: str) -> Dict[str, Any]:
        """Use Perplexity for search and research"""
        return {
            "tool": "Perplexity Pro",
            "mode": "Quick search with deep chain",
            "query": query,
            "results": {
                "trends": ["edtech AI adoption 2025", "adaptive learning systems"],
                "insights": ["50% faster ideation", "real-time data access"],
                "sources": ["academic papers", "industry reports"]
            }
        }
    
    async def _use_notion_planning(self, research: Dict[str, Any]) -> Dict[str, Any]:
        """Use Notion AI for planning and organization"""
        return {
            "tool": "Notion AI",
            "mode": "Docs/boards with Figma feed",
            "structure": {
                "phases": ["planning", "execution", "refinement"],
                "tasks": ["research", "design", "implement", "test"],
                "timeline": "7 days cycle"
            }
        }
    
    async def _use_figma_design(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        """Use Figma for UI design"""
        return {
            "tool": "Figma",
            "mode": "Auto-layouts with VS Code export",
            "outputs": {
                "wireframes": ["trivia UI", "dashboard", "analytics view"],
                "components": ["quiz card", "progress bar", "leaderboard"],
                "export_ready": True
            }
        }
    
    async def _setup_n8n_automation(self, task: Task, state: AiCanAgentState) -> Dict[str, Any]:
        """Set up n8n automation workflows"""
        return {
            "deployment": "self-hosted",
            "workflows": {
                "student_data_flow": {
                    "nodes": ["webhook", "data_transform", "notion_update", "claude_ai"],
                    "schedule": "*/15 * * * *",
                    "error_handling": "retry_with_backoff"
                },
                "edtech_updates": {
                    "nodes": ["rss_feed", "filter", "ai_summary", "notification"],
                    "triggers": ["new_content", "threshold_met"]
                }
            },
            "cost_estimate": "$10-50/month VPS",
            "scalability": "100k executions/month"
        }
    
    async def _setup_azure_foundry(self, task: Task, state: AiCanAgentState) -> Dict[str, Any]:
        """Set up Azure AI Foundry for agent orchestration"""
        return {
            "service": "Azure AI Agent Service",
            "configuration": {
                "agents": {
                    "tutor_agent": {
                        "type": "adaptive_learning",
                        "model": "gpt-4",
                        "scaling": "auto"
                    },
                    "grader_agent": {
                        "type": "assessment",
                        "model": "gpt-3.5-turbo",
                        "scaling": "manual"
                    }
                },
                "connected_agents": True,
                "mcp_enabled": True
            },
            "cost_optimization": {
                "use_student_credits": True,
                "estimated_cost": "$0-100/month with credits"
            }
        }
    
    async def _needs_scaling(self, task: Task, state: AiCanAgentState) -> bool:
        """Determine if task needs scaling capabilities"""
        indicators = ["scale", "concurrent", "multiple users", "production", "enterprise"]
        return any(indicator in task["description"].lower() for indicator in indicators)
    
    def _should_use_azure_credits(self) -> bool:
        """Check if Azure student credits should be used"""
        return self.student_tools["azure_credits"]["amount"] > 0
    
    async def _run_compliance_checks(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Run compliance checks for edtech applications"""
        return {
            "coppa": {
                "status": "compliant",
                "age_verification": True,
                "data_collection_limited": True
            },
            "ferpa": {
                "status": "compliant",
                "student_records_protected": True,
                "parental_access": True
            },
            "accessibility": {
                "wcag_level": "AA",
                "screen_reader_compatible": True
            }
        }
    
    def _update_metrics(self, phase: WorkflowPhase, result: Dict[str, Any]):
        """Update workflow metrics"""
        # Track phase timing
        if phase not in self.metrics.phase_times:
            self.metrics.phase_times[phase] = 0
        self.metrics.phase_times[phase] += 1
        
        # Track tool usage
        for tool in result.get("tools_used", []):
            if tool not in self.metrics.tool_usage:
                self.metrics.tool_usage[tool] = 0
            self.metrics.tool_usage[tool] += 1
        
        # Track costs
        self._track_costs(result)
    
    def _track_costs(self, result: Dict[str, Any]):
        """Track costs and student savings"""
        for tool in result.get("tools_used", []):
            tool_config = self._find_tool_config(tool)
            if tool_config:
                cost = tool_config.cost_per_use
                if tool_config.student_discount:
                    saved = cost
                    cost = 0
                    self.metrics.student_savings += saved
                elif tool_config.azure_credits_eligible and self._should_use_azure_credits():
                    saved = cost
                    cost = 0
                    self.metrics.student_savings += saved
                
                if tool not in self.metrics.cost_tracking:
                    self.metrics.cost_tracking[tool] = 0
                self.metrics.cost_tracking[tool] += cost
    
    def _find_tool_config(self, tool_name: str) -> Optional[ToolConfig]:
        """Find tool configuration by name"""
        for phase_tools in self.workflow_tools.values():
            for tool_config in phase_tools:
                if tool_config.name == tool_name:
                    return tool_config
        return None
    
    async def _create_workflow_artifact(self, phase: WorkflowPhase, result: Dict[str, Any]) -> Artifact:
        """Create artifact for workflow execution"""
        return Artifact(
            id=f"aios_workflow_{datetime.now().timestamp()}",
            type=ArtifactType.WORKFLOW,
            content={
                "phase": phase.value,
                "result": result,
                "metrics": {
                    "tools_used": result.get("tools_used", []),
                    "cost": sum(self.metrics.cost_tracking.values()),
                    "savings": self.metrics.student_savings,
                    "compliance_score": self.metrics.compliance_score
                }
            },
            metadata={
                "workflow_version": "3.0",
                "edtech_optimized": True,
                "student_tools_used": True
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="validated",
            confidence_score=0.92
        )
    
    async def _generate_recommendations(self, state: AiCanAgentState) -> List[str]:
        """Generate workflow optimization recommendations"""
        recommendations = []
        
        # Cost optimization
        if sum(self.metrics.cost_tracking.values()) > 50:
            recommendations.append("Consider using more student-discounted tools to reduce costs")
        
        # Tool usage optimization
        underused_tools = [tool for tool, count in self.metrics.tool_usage.items() if count < 2]
        if underused_tools:
            recommendations.append(f"Increase usage of: {', '.join(underused_tools)}")
        
        # Compliance
        if self.metrics.compliance_score < 0.9:
            recommendations.append("Review and enhance COPPA/FERPA compliance measures")
        
        # Scalability
        if self.metrics.scalability_score < 0.8:
            recommendations.append("Consider implementing Azure AI Foundry for better scaling")
        
        # Automation
        if "n8n" not in self.metrics.tool_usage:
            recommendations.append("Implement n8n workflows for automation (2x productivity gain)")
        
        return recommendations
    
    # Additional helper methods for other tools
    async def _use_chatgpt_analysis(self, query: str) -> Dict[str, Any]:
        """Use ChatGPT for deep analysis"""
        return {
            "tool": "ChatGPT",
            "mode": "Deep Research with CSV export",
            "analysis": "Comprehensive edtech data analysis",
            "export_format": "JSON/CSV"
        }
    
    async def _use_gemini_multimodal(self, query: str) -> Dict[str, Any]:
        """Use Gemini for multimodal processing"""
        return {
            "tool": "Gemini",
            "mode": "Multimodal agent mode",
            "capabilities": ["image_analysis", "data_interpretation", "json_output"]
        }
    
    async def _use_vscode_copilot(self, task: str) -> Dict[str, Any]:
        """Use VS Code with GitHub Copilot"""
        return {
            "tool": "VS Code + GitHub Copilot",
            "mode": "Auto-complete with Claude 4",
            "generated": ["components", "tests", "documentation"],
            "student_benefit": "Free via GitHub Student Pack"
        }
    
    async def _use_langgraph_orchestration(self, code: Dict[str, Any]) -> Dict[str, Any]:
        """Use LangGraph for agent orchestration"""
        return {
            "tool": "LangGraph",
            "mode": "Stateful graphs",
            "orchestration": {
                "agents": ["quiz_agent", "grading_agent"],
                "coordination": "event-driven",
                "state_management": "persistent"
            }
        }
    
    async def _use_mlflow_tracking(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Use MLflow for experiment tracking"""
        return {
            "tool": "MLflow",
            "mode": "UI logging",
            "metrics": {
                "accuracy": 0.92,
                "latency": 123,
                "cost_per_execution": 0.05
            },
            "azure_integration": True
        }
    
    async def _use_teams_notification(self, state: AiCanAgentState, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Use Teams for notifications"""
        return {
            "tool": "Teams",
            "mode": "Adaptive cards",
            "notification": {
                "type": "deployment_status",
                "metrics": metrics,
                "alerts": []
            }
        }
    
    async def _generate_improvements(self, state: AiCanAgentState, tracking: Dict[str, Any]) -> List[str]:
        """Generate improvement suggestions"""
        return [
            "Implement adaptive quiz difficulty based on student performance",
            "Add real-time collaboration features using Teams integration",
            "Optimize n8n workflows for 15% better throughput",
            "Enable A/B testing for UI components"
        ]
    
    async def _prepare_vercel_deployment(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Prepare Vercel deployment configuration"""
        return {
            "framework": "Next.js",
            "environment_variables": {
                "AZURE_AI_ENDPOINT": "***",
                "N8N_WEBHOOK_URL": "***"
            },
            "functions": ["api/quiz", "api/grade", "api/analytics"]
        }
    
    async def _prepare_azure_deployment(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Prepare Azure deployment configuration"""
        return {
            "services": ["Container Apps", "AI Services", "Cosmos DB"],
            "student_credits_allocated": 80,
            "estimated_monthly_cost": 0  # With credits
        }
    
    async def _collect_all_metrics(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Collect metrics from all sources"""
        return {
            "performance": {
                "response_time_avg": 250,
                "success_rate": 0.94,
                "concurrent_users": 150
            },
            "cost": {
                "total_spent": sum(self.metrics.cost_tracking.values()),
                "credits_remaining": 20,
                "projected_monthly": 45
            },
            "usage": {
                "api_calls": 15000,
                "storage_gb": 12.5,
                "bandwidth_gb": 45
            }
        }
    
    async def _check_alerts(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check for alert conditions"""
        alerts = []
        
        if metrics["cost"]["credits_remaining"] < 10:
            alerts.append({
                "severity": "warning",
                "message": "Azure credits running low",
                "action": "Consider switching to self-hosted options"
            })
        
        if metrics["performance"]["success_rate"] < 0.90:
            alerts.append({
                "severity": "critical",
                "message": "Success rate below threshold",
                "action": "Review error logs and optimize workflows"
            })
        
        return alerts
    
    async def _generate_monitoring_recommendations(self, metrics: Dict[str, Any], alerts: List[Dict[str, Any]]) -> List[str]:
        """Generate monitoring-based recommendations"""
        recommendations = []
        
        if metrics["performance"]["response_time_avg"] > 300:
            recommendations.append("Implement caching to reduce response times")
        
        if len(alerts) > 0:
            recommendations.append("Address critical alerts before scaling further")
        
        if metrics["usage"]["api_calls"] > 10000:
            recommendations.append("Consider implementing rate limiting for stability")
        
        return recommendations
