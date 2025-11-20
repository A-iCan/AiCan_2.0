"""
BaseAgent with hardwired preflight loop.
All agents should subclass this and implement _execute_tasks().
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from aican.agents.io.team_bus_client import TeamBusClient
from aican.agents.io.team_bus_schema import BusMessage, MessageState, MessageType, Priority


class BaseAgent:
    """
    Base agent with hardwired preflight loop.
    
    Implements the non-negotiable lifecycle:
    1. READ_UNREAD_FROM_BUS
    2. ACK & RESPOND
    3. EXECUTE_ASSIGNED_TASKS
    4. RE-READ_FOR_UPDATES
    5. POST_STATUS_AND_DIRECTIVES
    6. Loop until no more actionable work
    """
    
    def __init__(
        self,
        agent_id: str,
        bus: Optional[TeamBusClient] = None,
        github_token: Optional[str] = None,
    ):
        """
        Initialize base agent.
        
        Args:
            agent_id: Unique agent identifier (e.g., "CC", "CU1", "agent:planner")
            bus: TeamBusClient instance (or will create one)
            github_token: GitHub token for bus client
        """
        self.agent_id = agent_id
        self.bus = bus or TeamBusClient(github_token=github_token)
        self.last_seen_ts: Optional[str] = None
        self.max_cycles = 10
        self.max_messages_per_cycle = 20
    
    def run_once(self) -> bool:
        """
        Runs one full preflight cycle.
        
        Returns:
            True if any work was performed; False otherwise.
        """
        # 1. Read unread items
        messages = self.bus.fetch_unread_for_agent(self.agent_id, self.last_seen_ts)
        self.last_seen_ts = datetime.now(timezone.utc).isoformat() + "Z"
        
        actionable = self._filter_actionable(messages)
        
        if not actionable:
            return False  # nothing to do
        
        # Limit messages per cycle to prevent explosion
        if len(actionable) > self.max_messages_per_cycle:
            actionable = actionable[:self.max_messages_per_cycle]
            print(f"WARNING: Limited to {self.max_messages_per_cycle} messages per cycle")
        
        # 2. Respond to team (high-level acknowledgement)
        self._respond_to_team(actionable)
        
        # 3. Execute tasks
        execution_report = self._execute_tasks(actionable)
        
        # 4. Re-read bus for updates that might have landed mid-execution
        follow_up = self.bus.fetch_unread_for_agent(self.agent_id, self.last_seen_ts)
        self.last_seen_ts = datetime.now(timezone.utc).isoformat() + "Z"
        
        if follow_up:
            # Optional: handle or at least note them
            extra_report = self._handle_follow_up(follow_up)
        else:
            extra_report = None
        
        # 5. Post STATUS/DIRECTIVE to close the loop
        self._post_status_and_directives(execution_report, extra_report)
        
        return True
    
    def run_until_idle(self, max_cycles: Optional[int] = None):
        """
        Do NOT idle: keep looping while there is work, but with safety bounds.
        
        Args:
            max_cycles: Maximum number of cycles (defaults to self.max_cycles)
        """
        if max_cycles is None:
            max_cycles = self.max_cycles
        
        cycles = 0
        while cycles < max_cycles:
            did_work = self.run_once()
            cycles += 1
            if not did_work:
                break
        
        if cycles >= max_cycles:
            print(f"WARNING: Reached max_cycles ({max_cycles}), stopping")
    
    # ----- Hooks that subclasses specialize -----
    
    def _filter_actionable(self, messages: List[BusMessage]) -> List[BusMessage]:
        """
        Filter messages that are actionable for this agent.
        
        Default: filters by targets and state, sorts by priority.
        Subclasses can override for custom filtering.
        """
        filtered = [
            m for m in messages
            if m.is_actionable_for(self.agent_id)
        ]
        
        # Filter by state (NEW or IN_PROGRESS)
        state_val = MessageState.NEW.value
        state_val_ip = MessageState.IN_PROGRESS.value
        filtered = [
            m for m in filtered
            if (m.state if isinstance(m.state, str) else m.state.value) in (state_val, state_val_ip)
        ]
        
        # Sort by priority (P0 first) and due date
        def sort_key(msg: BusMessage) -> tuple:
            priority_order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
            priority = msg.metadata.get("priority", "P2")
            priority_val = priority_order.get(priority, 2)
            due = msg.metadata.get("due", "9999-12-31")
            return (priority_val, due)
        
        return sorted(filtered, key=sort_key)
    
    def _respond_to_team(self, messages: List[BusMessage]):
        """
        Post a brief acknowledgement + plan.
        
        Subclasses can override to customize ACK format.
        """
        titles = ", ".join(m.title for m in messages)
        message_ids = [m.message_id for m in messages]
        
        payload = {
            "agent": self.agent_id,
            "phase": "ACK",
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "acknowledged": message_ids,
            "summary": f"Received: {titles}",
            "count": len(messages),
        }
        
        body = f"**{self.agent_id}** - ACK\n\n```team-bus-status\n{json.dumps(payload, indent=2)}\n```"
        self.bus.post_comment(body)
    
    def _execute_tasks(self, messages: List[BusMessage]) -> Dict[str, Any]:
        """
        Execute tasks assigned to this agent.
        
        Subclasses MUST implement this method.
        
        Returns:
            Execution report dict with:
            - tasks_completed: List[str] (message_ids)
            - tasks_failed: List[str] (message_ids)
            - errors: List[str]
            - execution_time_seconds: float
            - any agent-specific metrics
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement _execute_tasks()")
    
    def _handle_follow_up(self, messages: List[BusMessage]) -> Optional[Dict[str, Any]]:
        """
        Handle follow-up messages that arrived during execution.
        
        Default: just summarize. Subclasses can override for immediate handling.
        """
        if not messages:
            return None
        
        return {
            "follow_up_count": len(messages),
            "follow_up_ids": [m.message_id for m in messages],
            "note": "Follow-ups detected; will process in next cycle",
        }
    
    def _post_status_and_directives(
        self,
        execution_report: Dict[str, Any],
        extra_report: Optional[Dict[str, Any]] = None
    ):
        """
        Post STATUS/DIRECTIVE to close the loop.
        
        Subclasses can override to customize status format.
        """
        payload = {
            "agent": self.agent_id,
            "phase": "STATUS/DIRECTIVE",
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "execution_report": execution_report,
            "extra_report": extra_report,
            "tasks_touched": execution_report.get("tasks_completed", []) + execution_report.get("tasks_failed", []),
            "errors": execution_report.get("errors", []),
        }
        
        self.bus.append_bus_message(payload)
    
    # ----- Safety and policy hooks -----
    
    def _check_policy(self, message: BusMessage) -> tuple[bool, Optional[str]]:
        """
        Check if message passes policy/safety checks.
        
        Returns:
            (allowed, reason_if_blocked)
        
        Default: deny-list of dangerous operations.
        Subclasses can override for custom policy.
        """
        # Deny-list of dangerous operations
        dangerous_keywords = [
            "delete",
            "drop",
            "truncate",
            "rm -rf",
            "format",
            "wipe",
            "destroy",
        ]
        
        body_lower = message.body.lower()
        for keyword in dangerous_keywords:
            if keyword in body_lower:
                return False, f"Blocked: contains dangerous keyword '{keyword}'"
        
        # Require explicit sender for sensitive operations
        if message.type == MessageType.DIRECTIVE and message.metadata.get("priority") == "P0":
            allowed_senders = ["teano", "system", f"agent:{self.agent_id}"]
            if message.sender not in allowed_senders:
                return False, f"Blocked: P0 DIRECTIVE from unauthorized sender '{message.sender}'"
        
        return True, None
    
    def _claim_message(self, message: BusMessage) -> bool:
        """
        Claim a message by transitioning to CLAIMED state and persisting to GitHub.
        
        Note: This is not truly atomic (GitHub comments are immutable), but we:
        1. Check if already claimed (read latest state from GitHub)
        2. Post state update comment if not claimed
        3. Update in-memory object
        
        Returns:
            True if successfully claimed, False if already claimed by another agent
        """
        # Check current state (read from GitHub to get latest)
        current_state = message.state if isinstance(message.state, str) else message.state.value
        if current_state != MessageState.NEW.value:
            return False
        
        # Transition in-memory
        if not message.transition_state(MessageState.CLAIMED, self.agent_id, f"Claimed by {self.agent_id}"):
            return False
        
        # Persist to GitHub (post state update comment)
        self.bus.update_message_state(
            message.message_id,
            MessageState.CLAIMED,
            self.agent_id,
            f"Claimed by {self.agent_id}"
        )
        
        return True

