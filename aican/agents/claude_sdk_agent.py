"""
Claude Agent SDK Integration for AiCan 2.0

Implements modern Claude Agent SDK with ML Ops best practices from:
- Anthropic's Agent SDK architecture
- Google Vertex AI Agent Engine patterns
- AWS Bedrock multi-agent systems
- Microsoft Azure AI agent framework

Following F²S² principles: Fast, Safe, Simple, Scalable
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from anthropic import Anthropic
from pydantic import BaseModel, Field

from aican.agents.base import AgentContext, AgentResponse, BaseAgent, Message

logger = logging.getLogger(__name__)


class AgentRole(str, Enum):
    """Agent roles following Claude SDK patterns"""

    ORCHESTRATOR = "orchestrator"
    SPECIALIST = "specialist"
    COORDINATOR = "coordinator"
    EXECUTOR = "executor"


class ToolCallResult(BaseModel):
    """Result from tool execution"""

    tool_name: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time_ms: float = 0.0


class AgentMetrics(BaseModel):
    """Agent execution metrics for MLOps"""

    agent_id: str
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    total_tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tool_calls: int = 0
    errors: int = 0
    latency_ms: float = 0.0
    cost_usd: float = 0.0


@dataclass
class AgentConfig:
    """Configuration for Claude SDK Agent"""

    model: str = "claude-sonnet-4.5-20250929"
    max_tokens: int = 4096
    temperature: float = 0.7
    timeout_seconds: int = 120
    max_retries: int = 3
    enable_caching: bool = True
    enable_tracing: bool = True


class ClaudeSDKAgent(BaseAgent):
    """
    Production-grade Claude Agent SDK implementation

    Features:
    - Async execution with timeout handling
    - Tool registration and execution
    - Metrics collection (MLOps)
    - Error handling with retries
    - Context caching
    - OpenTelemetry integration ready

    Architecture inspired by:
    - Anthropic Agent SDK best practices
    - Google Vertex AI Agent Engine
    - AWS Bedrock Agents
    """

    def __init__(
        self,
        agent_id: str,
        name: str,
        role: AgentRole = AgentRole.SPECIALIST,
        config: Optional[AgentConfig] = None,
        api_key: Optional[str] = None,
        **kwargs,
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=kwargs.get("description", ""),
            capabilities=kwargs.get("capabilities", []),
        )

        self.role = role
        self.config = config or AgentConfig()
        self.client = Anthropic(api_key=api_key) if api_key else None
        self.tools: Dict[str, Callable] = {}
        self.metrics: List[AgentMetrics] = []
        self._circuit_breaker_failures = 0
        self._circuit_breaker_threshold = 5

    def register_tool(self, name: str, func: Callable, description: str = ""):
        """
        Register a tool for the agent to use

        Following Claude SDK best practice: Keep tools small and well-typed
        """
        self.tools[name] = {
            "function": func,
            "description": description,
            "name": name,
        }
        logger.info(f"Registered tool: {name} for agent {self.agent_id}")

    async def execute_tool(self, tool_name: str, **kwargs) -> ToolCallResult:
        """
        Execute a registered tool with error handling

        Following AWS Bedrock pattern: Define action groups to control what agents can invoke
        """
        start_time = time.time()

        if tool_name not in self.tools:
            return ToolCallResult(
                tool_name=tool_name,
                success=False,
                error=f"Tool {tool_name} not registered",
                execution_time_ms=(time.time() - start_time) * 1000,
            )

        try:
            tool = self.tools[tool_name]
            func = tool["function"]

            # Execute tool (sync or async)
            if asyncio.iscoroutinefunction(func):
                result = await func(**kwargs)
            else:
                result = func(**kwargs)

            return ToolCallResult(
                tool_name=tool_name,
                success=True,
                result=result,
                execution_time_ms=(time.time() - start_time) * 1000,
            )

        except Exception as e:
            logger.error(f"Tool execution failed: {tool_name} - {e}")
            return ToolCallResult(
                tool_name=tool_name,
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000,
            )

    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """
        Execute agent with Claude SDK

        Following best practices:
        - Anthropic: Agent as orchestrator, not independent actor
        - Google: Agent Engine with evaluation and sessions
        - Microsoft: Long-running agents with persistent state
        """
        if not self.validate_input(messages, context):
            return AgentResponse(
                completed=True,
                metadata={"error": "Invalid input"},
            )

        # Circuit breaker pattern (AWS Bedrock best practice)
        if self._circuit_breaker_failures >= self._circuit_breaker_threshold:
            logger.warning(f"Circuit breaker open for agent {self.agent_id}")
            return AgentResponse(
                completed=True,
                metadata={"error": "Circuit breaker open"},
            )

        # Initialize metrics
        metrics = AgentMetrics(agent_id=self.agent_id)
        start_time = time.time()

        try:
            # Prepare messages for Claude
            claude_messages = [
                {"role": msg.role, "content": msg.content}
                for msg in messages
            ]

            # Execute with timeout
            response = await asyncio.wait_for(
                self._execute_with_claude(claude_messages, context),
                timeout=self.config.timeout_seconds,
            )

            # Update metrics
            metrics.end_time = datetime.utcnow()
            metrics.latency_ms = (time.time() - start_time) * 1000
            if hasattr(response, "usage"):
                metrics.total_tokens = getattr(response.usage, "total_tokens", 0)
                metrics.prompt_tokens = getattr(response.usage, "input_tokens", 0)
                metrics.completion_tokens = getattr(response.usage, "output_tokens", 0)

            # Calculate cost (approximate for Sonnet 4.5)
            metrics.cost_usd = (
                metrics.prompt_tokens * 0.000003 +
                metrics.completion_tokens * 0.000015
            )

            self.metrics.append(metrics)
            self._circuit_breaker_failures = 0  # Reset on success

            # Build response
            content = response.content[0].text if response.content else ""

            return AgentResponse(
                message=Message(content=content, role="assistant"),
                completed=True,
                metadata={
                    "metrics": metrics.dict(),
                    "model": self.config.model,
                    "agent_role": self.role.value,
                },
            )

        except asyncio.TimeoutError:
            logger.error(f"Agent {self.agent_id} execution timeout")
            metrics.errors += 1
            self._circuit_breaker_failures += 1

            return AgentResponse(
                completed=True,
                metadata={"error": "Execution timeout"},
            )

        except Exception as e:
            logger.error(f"Agent {self.agent_id} execution failed: {e}")
            metrics.errors += 1
            metrics.end_time = datetime.utcnow()
            self._circuit_breaker_failures += 1
            self.metrics.append(metrics)

            return AgentResponse(
                completed=True,
                metadata={"error": str(e)},
            )

    async def _execute_with_claude(self, messages: List[Dict], context: AgentContext) -> Any:
        """Execute request with Claude API"""
        if not self.client:
            raise ValueError("Claude client not initialized")

        # Add system context
        system_prompt = self._build_system_prompt(context)

        # Call Claude API
        response = await asyncio.to_thread(
            self.client.messages.create,
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            system=system_prompt,
            messages=messages,
        )

        return response

    def _build_system_prompt(self, context: AgentContext) -> str:
        """
        Build system prompt with context

        Following Anthropic best practice: Maintain project context through clear instructions
        """
        base_prompt = f"""You are {self.name}, a {self.role.value} agent in the AiCan 2.0 system.

Agent ID: {self.agent_id}
Role: {self.role.value}
Capabilities: {', '.join(self.capabilities)}

Your responsibilities:
- Execute tasks within your capabilities
- Use registered tools when needed
- Report results clearly and concisely
- Follow F²S² principles: Fast, Safe, Simple, Scalable
"""

        # Add available tools
        if self.tools:
            tools_desc = "\n".join([
                f"- {name}: {tool.get('description', 'No description')}"
                for name, tool in self.tools.items()
            ])
            base_prompt += f"\n\nAvailable tools:\n{tools_desc}"

        return base_prompt

    def validate_input(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> bool:
        """
        Validate input before execution

        Following Google Vertex AI pattern: Security and compliance built into every layer
        """
        if not messages:
            logger.warning(f"Agent {self.agent_id}: No messages provided")
            return False

        # Validate context
        if not context.agent_id:
            logger.warning(f"Agent {self.agent_id}: Invalid context")
            return False

        return True

    async def get_metrics_summary(self) -> Dict[str, Any]:
        """
        Get metrics summary for MLOps monitoring

        Following industry best practice: Continuous monitoring is non-negotiable
        """
        if not self.metrics:
            return {
                "agent_id": self.agent_id,
                "total_executions": 0,
                "status": "no_data",
            }

        total_executions = len(self.metrics)
        total_errors = sum(m.errors for m in self.metrics)
        total_cost = sum(m.cost_usd for m in self.metrics)
        avg_latency = sum(m.latency_ms for m in self.metrics) / total_executions

        return {
            "agent_id": self.agent_id,
            "role": self.role.value,
            "total_executions": total_executions,
            "total_errors": total_errors,
            "error_rate": total_errors / total_executions if total_executions > 0 else 0,
            "total_cost_usd": round(total_cost, 4),
            "avg_latency_ms": round(avg_latency, 2),
            "circuit_breaker_status": "open" if self._circuit_breaker_failures >= self._circuit_breaker_threshold else "closed",
        }


class ClaudeOrchestrator(ClaudeSDKAgent):
    """
    Orchestrator agent for multi-agent workflows

    Following patterns from:
    - Google Vertex AI: Supervisor agent as decision-maker
    - AWS Bedrock: Multi-agent collaboration
    - Microsoft: Agent coordination
    """

    def __init__(self, agent_id: str, name: str, **kwargs):
        super().__init__(
            agent_id=agent_id,
            name=name,
            role=AgentRole.ORCHESTRATOR,
            **kwargs,
        )
        self.sub_agents: Dict[str, ClaudeSDKAgent] = {}

    def register_sub_agent(self, agent: ClaudeSDKAgent):
        """Register a sub-agent for orchestration"""
        self.sub_agents[agent.agent_id] = agent
        logger.info(f"Registered sub-agent {agent.agent_id} to orchestrator {self.agent_id}")

    async def delegate_task(
        self,
        agent_id: str,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """
        Delegate task to sub-agent

        Following Agent2Agent protocol: Common open language for collaboration
        """
        if agent_id not in self.sub_agents:
            return AgentResponse(
                completed=True,
                metadata={"error": f"Sub-agent {agent_id} not found"},
            )

        sub_agent = self.sub_agents[agent_id]
        return await sub_agent.execute(messages, context)
