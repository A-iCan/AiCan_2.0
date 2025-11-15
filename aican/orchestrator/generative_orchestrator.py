"""
Generative Orchestrator Implementation (Microsoft Copilot Studio Pattern)

AI-driven orchestration where the system autonomously:
- Selects the best agent for each task
- Chooses appropriate tools dynamically
- Routes between specialized agents
- Adapts to context changes

Based on Microsoft Copilot Studio generative orchestration (2025)
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Protocol

logger = logging.getLogger(__name__)


class RoutingStrategy(Enum):
    """Agent routing strategies"""
    LLM_DRIVEN = "llm_driven"  # AI selects best agent
    CAPABILITY_MATCH = "capability_match"  # Match task to agent capabilities
    ROUND_ROBIN = "round_robin"  # Distribute load evenly
    PRIORITY_BASED = "priority_based"  # Route by task priority


@dataclass
class AgentCapability:
    """Agent capability metadata"""
    agent_id: str
    name: str
    description: str
    skills: List[str]
    tools: List[str]
    performance_rating: float  # 0.0-1.0
    current_load: int  # Number of active tasks
    max_concurrency: int


@dataclass
class RoutingDecision:
    """Result of routing decision"""
    task_id: str
    selected_agent_id: str
    confidence: float
    reasoning: str
    alternative_agents: List[str]
    strategy_used: RoutingStrategy
    timestamp: datetime


class AgentProtocol(Protocol):
    """Protocol for agents"""
    agent_id: str
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a task"""
        ...


class LLMRouter(Protocol):
    """Protocol for LLM-based routing"""
    async def select_agent(
        self,
        task_description: str,
        available_agents: List[AgentCapability]
    ) -> str:
        """Select best agent for task using LLM"""
        ...


class GenerativeOrchestrator:
    """
    Generative Orchestrator (Microsoft Copilot Studio Pattern)

    Features:
    - AI-driven agent selection
    - Dynamic tool selection
    - Intelligent routing based on context
    - Load balancing across agents
    - Automatic failover and retry
    """

    def __init__(
        self,
        llm_router: Optional[LLMRouter] = None,
        default_strategy: RoutingStrategy = RoutingStrategy.LLM_DRIVEN,
        enable_load_balancing: bool = True,
        max_retries: int = 3,
    ):
        """
        Initialize Generative Orchestrator.

        Args:
            llm_router: LLM-based routing component
            default_strategy: Default routing strategy
            enable_load_balancing: Enable automatic load balancing
            max_retries: Maximum retry attempts for failed tasks
        """
        self.llm_router = llm_router
        self.default_strategy = default_strategy
        self.enable_load_balancing = enable_load_balancing
        self.max_retries = max_retries

        # Agent registry
        self.agents: Dict[str, AgentCapability] = {}
        self.agent_instances: Dict[str, AgentProtocol] = {}

        # Routing history for learning
        self.routing_history: List[RoutingDecision] = []

        logger.info(
            f"Generative Orchestrator initialized: "
            f"strategy={default_strategy.value}, "
            f"load_balancing={enable_load_balancing}"
        )

    def register_agent(
        self,
        agent: AgentProtocol,
        capabilities: AgentCapability
    ):
        """Register an agent with its capabilities"""
        self.agents[capabilities.agent_id] = capabilities
        self.agent_instances[capabilities.agent_id] = agent

        logger.info(
            f"Registered agent: {capabilities.name} "
            f"(skills={', '.join(capabilities.skills[:3])}...)"
        )

    async def orchestrate(
        self,
        task: Dict[str, Any],
        strategy: Optional[RoutingStrategy] = None
    ) -> Dict[str, Any]:
        """
        Orchestrate task execution with dynamic agent selection.

        Args:
            task: Task to orchestrate
            strategy: Optional routing strategy (overrides default)

        Returns:
            Task execution result
        """
        task_id = task.get("task_id", f"task_{datetime.now().timestamp()}")
        task_description = task.get("description", "")

        logger.info(f"Orchestrating task: {task_id} - {task_description}")

        # Select routing strategy
        selected_strategy = strategy or self.default_strategy

        # Route to best agent
        routing_decision = await self._route_task(
            task_id,
            task_description,
            task,
            selected_strategy
        )

        logger.info(
            f"Routed task {task_id} to agent {routing_decision.selected_agent_id} "
            f"(confidence={routing_decision.confidence:.2f})"
        )

        # Execute task with retry logic
        result = await self._execute_with_retry(
            task_id,
            routing_decision.selected_agent_id,
            task
        )

        # Record routing decision for learning
        self.routing_history.append(routing_decision)

        return result

    async def _route_task(
        self,
        task_id: str,
        task_description: str,
        task: Dict[str, Any],
        strategy: RoutingStrategy
    ) -> RoutingDecision:
        """Route task to appropriate agent"""

        if strategy == RoutingStrategy.LLM_DRIVEN:
            return await self._llm_driven_routing(task_id, task_description, task)
        elif strategy == RoutingStrategy.CAPABILITY_MATCH:
            return self._capability_matching(task_id, task_description, task)
        elif strategy == RoutingStrategy.ROUND_ROBIN:
            return self._round_robin_routing(task_id, task)
        elif strategy == RoutingStrategy.PRIORITY_BASED:
            return self._priority_routing(task_id, task)
        else:
            raise ValueError(f"Unknown routing strategy: {strategy}")

    async def _llm_driven_routing(
        self,
        task_id: str,
        task_description: str,
        task: Dict[str, Any]
    ) -> RoutingDecision:
        """Use LLM to intelligently select best agent"""

        if not self.llm_router:
            logger.warning("LLM router not available, falling back to capability matching")
            return self._capability_matching(task_id, task_description, task)

        # Get available agents with capacity
        available_agents = self._get_available_agents()

        if not available_agents:
            raise RuntimeError("No available agents")

        # Ask LLM to select best agent
        selected_agent_id = await self.llm_router.select_agent(
            task_description,
            available_agents
        )

        # Find alternative agents for failover
        alternative_agents = [
            a.agent_id for a in available_agents
            if a.agent_id != selected_agent_id
        ][:2]  # Top 2 alternatives

        return RoutingDecision(
            task_id=task_id,
            selected_agent_id=selected_agent_id,
            confidence=0.85,  # LLM confidence (get from model in production)
            reasoning=f"LLM selected {selected_agent_id} as best match for task",
            alternative_agents=alternative_agents,
            strategy_used=RoutingStrategy.LLM_DRIVEN,
            timestamp=datetime.now()
        )

    def _capability_matching(
        self,
        task_id: str,
        task_description: str,
        task: Dict[str, Any]
    ) -> RoutingDecision:
        """Match task to agent based on capabilities"""

        # Extract keywords from task description
        keywords = self._extract_keywords(task_description)

        # Score each agent based on skill match
        agent_scores = []
        for agent_id, capability in self.agents.items():
            # Skip if agent at max capacity
            if capability.current_load >= capability.max_concurrency:
                continue

            # Calculate skill match score
            skill_matches = sum(
                1 for skill in capability.skills
                if any(keyword in skill.lower() for keyword in keywords)
            )

            # Weighted score: skill match + performance rating
            score = (skill_matches * 0.7) + (capability.performance_rating * 0.3)

            agent_scores.append((agent_id, score))

        # Sort by score (highest first)
        agent_scores.sort(key=lambda x: x[1], reverse=True)

        if not agent_scores:
            raise RuntimeError("No available agents with matching capabilities")

        selected_agent_id = agent_scores[0][0]
        confidence = min(agent_scores[0][1] / 5.0, 1.0)  # Normalize to 0-1

        alternative_agents = [agent_id for agent_id, _ in agent_scores[1:3]]

        return RoutingDecision(
            task_id=task_id,
            selected_agent_id=selected_agent_id,
            confidence=confidence,
            reasoning=f"Capability match score: {agent_scores[0][1]:.2f}",
            alternative_agents=alternative_agents,
            strategy_used=RoutingStrategy.CAPABILITY_MATCH,
            timestamp=datetime.now()
        )

    def _round_robin_routing(
        self,
        task_id: str,
        task: Dict[str, Any]
    ) -> RoutingDecision:
        """Distribute tasks evenly across agents"""

        available_agents = self._get_available_agents()

        if not available_agents:
            raise RuntimeError("No available agents")

        # Simple round-robin: pick agent with lowest current load
        agent = min(available_agents, key=lambda a: a.current_load)

        return RoutingDecision(
            task_id=task_id,
            selected_agent_id=agent.agent_id,
            confidence=0.7,
            reasoning=f"Round-robin: Agent has lowest load ({agent.current_load} tasks)",
            alternative_agents=[a.agent_id for a in available_agents if a.agent_id != agent.agent_id][:2],
            strategy_used=RoutingStrategy.ROUND_ROBIN,
            timestamp=datetime.now()
        )

    def _priority_routing(
        self,
        task_id: str,
        task: Dict[str, Any]
    ) -> RoutingDecision:
        """Route based on task priority to best-performing agents"""

        priority = task.get("priority", "normal")

        # Get available agents sorted by performance
        available_agents = self._get_available_agents()
        available_agents.sort(key=lambda a: a.performance_rating, reverse=True)

        if not available_agents:
            raise RuntimeError("No available agents")

        # High priority → best agent, low priority → any available
        if priority in ["critical", "high"]:
            selected_agent = available_agents[0]  # Best performing
        else:
            selected_agent = available_agents[-1]  # Any available (preserve high-perf agents)

        return RoutingDecision(
            task_id=task_id,
            selected_agent_id=selected_agent.agent_id,
            confidence=0.8,
            reasoning=f"Priority-based routing for {priority} priority task",
            alternative_agents=[a.agent_id for a in available_agents if a.agent_id != selected_agent.agent_id][:2],
            strategy_used=RoutingStrategy.PRIORITY_BASED,
            timestamp=datetime.now()
        )

    async def _execute_with_retry(
        self,
        task_id: str,
        agent_id: str,
        task: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute task with automatic retry and failover"""

        agent = self.agent_instances.get(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")

        # Track agent load
        capability = self.agents[agent_id]
        capability.current_load += 1

        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Executing task {task_id} on agent {agent_id} (attempt {attempt + 1})")

                result = await agent.execute(task)

                # Success - update agent performance
                capability.performance_rating = min(
                    capability.performance_rating + 0.01,
                    1.0
                )

                capability.current_load -= 1
                return result

            except Exception as e:
                logger.warning(
                    f"Task {task_id} failed on agent {agent_id} "
                    f"(attempt {attempt + 1}/{self.max_retries}): {e}"
                )

                # Penalize agent performance
                capability.performance_rating = max(
                    capability.performance_rating - 0.05,
                    0.0
                )

                # Last attempt or no alternatives
                if attempt == self.max_retries - 1:
                    capability.current_load -= 1
                    raise RuntimeError(
                        f"Task {task_id} failed after {self.max_retries} attempts"
                    ) from e

                # Failover to alternative agent
                alternative_agents = [
                    aid for aid in self.agent_instances.keys()
                    if aid != agent_id and self.agents[aid].current_load < self.agents[aid].max_concurrency
                ]

                if alternative_agents:
                    capability.current_load -= 1  # Release failed agent
                    agent_id = alternative_agents[0]
                    agent = self.agent_instances[agent_id]
                    capability = self.agents[agent_id]
                    capability.current_load += 1
                    logger.info(f"Failing over to agent {agent_id}")
                else:
                    await asyncio.sleep(1)  # Wait before retry

        capability.current_load -= 1
        raise RuntimeError(f"Task {task_id} failed after exhausting all retry attempts")

    def _get_available_agents(self) -> List[AgentCapability]:
        """Get list of agents with available capacity"""
        return [
            capability for capability in self.agents.values()
            if capability.current_load < capability.max_concurrency
        ]

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text for capability matching"""
        # Simple keyword extraction (in production, use NLP)
        stopwords = {"the", "a", "an", "and", "or", "but", "is", "are", "was", "were"}

        words = text.lower().split()
        keywords = [w.strip(".,!?") for w in words if w.lower() not in stopwords]

        return keywords[:10]  # Top 10 keywords

    def get_routing_analytics(self) -> Dict[str, Any]:
        """Get routing analytics for monitoring"""
        if not self.routing_history:
            return {"message": "No routing history available"}

        # Calculate statistics
        total_routes = len(self.routing_history)
        avg_confidence = sum(r.confidence for r in self.routing_history) / total_routes

        agent_usage = {}
        for decision in self.routing_history:
            agent_usage[decision.selected_agent_id] = agent_usage.get(decision.selected_agent_id, 0) + 1

        strategy_usage = {}
        for decision in self.routing_history:
            strategy = decision.strategy_used.value
            strategy_usage[strategy] = strategy_usage.get(strategy, 0) + 1

        return {
            "total_routes": total_routes,
            "average_confidence": round(avg_confidence, 3),
            "agent_usage": agent_usage,
            "strategy_usage": strategy_usage,
            "agent_performance": {
                agent_id: round(capability.performance_rating, 3)
                for agent_id, capability in self.agents.items()
            }
        }


# Example: Simple LLM Router (stub for production)
class SimpleLLMRouter:
    """Simple LLM-based router (replace with actual LLM in production)"""

    async def select_agent(
        self,
        task_description: str,
        available_agents: List[AgentCapability]
    ) -> str:
        """Select best agent using LLM"""
        # In production, call actual LLM with prompt like:
        # """
        # Task: {task_description}
        # Available agents:
        # {agent_capabilities}
        # Which agent is best for this task? Respond with agent_id only.
        # """

        # Simple heuristic for demo
        task_lower = task_description.lower()

        for agent in available_agents:
            for skill in agent.skills:
                if skill.lower() in task_lower:
                    return agent.agent_id

        # Fallback: return first available agent
        return available_agents[0].agent_id


# Production-ready factory
def create_generative_orchestrator(
    environment: str = "production",
    llm_model: str = "claude-sonnet-4",
) -> GenerativeOrchestrator:
    """
    Factory function to create Generative Orchestrator.

    Args:
        environment: "production", "staging", "development"
        llm_model: LLM model for routing decisions

    Returns:
        Configured GenerativeOrchestrator instance
    """
    env = environment.lower()

    # Initialize LLM router
    llm_router = SimpleLLMRouter()  # Replace with actual LLM

    if env == "production":
        orchestrator = GenerativeOrchestrator(
            llm_router=llm_router,
            default_strategy=RoutingStrategy.CAPABILITY_MATCH,  # Safe for production
            enable_load_balancing=True,
            max_retries=3,
        )
    elif env == "staging":
        orchestrator = GenerativeOrchestrator(
            llm_router=llm_router,
            default_strategy=RoutingStrategy.LLM_DRIVEN,  # Test LLM routing
            enable_load_balancing=True,
            max_retries=2,
        )
    else:  # development
        orchestrator = GenerativeOrchestrator(
            llm_router=llm_router,
            default_strategy=RoutingStrategy.ROUND_ROBIN,  # Simple for dev
            enable_load_balancing=False,
            max_retries=1,
        )

    return orchestrator
