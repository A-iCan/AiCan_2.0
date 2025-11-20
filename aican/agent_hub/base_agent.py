"""
Base Agent: Standardized lifecycle for interface-based agents.

All agents (CLI, Dockerized, chat-based) should subclass this
to get consistent Preflight → Plan → Act → Report behavior.
"""

from __future__ import annotations
from typing import List, Dict, Any
from .schema import AgentEvent
from .client import AgentHubClient


class BaseAgent:
    """
    Base class for all interface-based agents.
    
    Implements the standard lifecycle:
    1. Preflight: fetch events for this agent
    2. Plan: decide what to do
    3. Act: execute the plan
    4. Report: post STATUS/DIRECTIVE events back to hub
    """

    def __init__(self, agent_id: str, hub_client: AgentHubClient):
        """
        Initialize agent.
        
        Args:
            agent_id: Unique agent identifier (e.g., "agent:cu3", "agent:planner")
            hub_client: Client for interacting with Agent Hub
        """
        self.agent_id = agent_id
        self.hub = hub_client

    def run_cycle(self, max_events: int = 10) -> bool:
        """
        Execute one agent cycle.
        
        Returns:
            True if work was done, False if idle
        """
        # Preflight: fetch events
        events = self.hub.fetch_events_for_agent(self.agent_id, max_events, state="NEW")
        if not events:
            return False

        # Plan: decide what to do
        plan = self.plan(events)

        # Act: execute the plan
        results = self.act(plan)

        # Report: post STATUS/DIRECTIVE
        self.report(events, plan, results)

        return True

    def run_until_idle(self, max_cycles: int = 10) -> None:
        """
        Run agent cycles until idle or max_cycles reached.
        
        This implements "Get in the Flow - do NOT idle" requirement.
        """
        cycles = 0
        while cycles < max_cycles and self.run_cycle():
            cycles += 1

    def plan(self, events: List[AgentEvent]) -> Dict[str, Any]:
        """
        Plan what to do given incoming events.
        
        Args:
            events: List of AgentEvent objects targeted to this agent
        
        Returns:
            Plan dict (structure depends on agent specialization)
        
        Raises:
            NotImplementedError: Must be implemented by subclass
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement plan()")

    def act(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the plan.
        
        Args:
            plan: Plan dict from plan() method
        
        Returns:
            Results dict (structure depends on agent specialization)
        
        Raises:
            NotImplementedError: Must be implemented by subclass
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement act()")

    def report(
        self,
        events: List[AgentEvent],
        plan: Dict[str, Any],
        results: Dict[str, Any],
    ) -> None:
        """
        Report results back to the hub.
        
        Must send:
        - STATUS events (progress updates)
        - DIRECTIVE events (next tasks for other agents)
        
        Args:
            events: Original events that triggered this cycle
            plan: Plan that was executed
            results: Results from act()
        
        Raises:
            NotImplementedError: Must be implemented by subclass
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement report()")

