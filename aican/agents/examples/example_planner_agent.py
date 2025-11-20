"""
Example Planner Agent implementation.
Shows how to subclass BaseAgent for planning/coordination tasks.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from aican.agents.base_agent import BaseAgent
from aican.agents.io.team_bus_schema import BusMessage, MessageState, MessageType, Priority


class ExamplePlannerAgent(BaseAgent):
    """
    Example agent that handles planning and coordination tasks.
    
    This is a template - replace _execute_tasks() with actual implementation.
    """
    
    def __init__(self, agent_id: str = "CC", github_token: Optional[str] = None):
        """Initialize planner agent."""
        super().__init__(agent_id=agent_id, github_token=github_token)
        self.specialization = "planning"
    
    def _filter_actionable(self, messages: List[BusMessage]) -> List[BusMessage]:
        """
        Planner agents prioritize DIRECTIVE and QUESTION types.
        """
        filtered = super()._filter_actionable(messages)
        
        # Prioritize directives and questions
        directives = [m for m in filtered if m.type == MessageType.DIRECTIVE]
        questions = [m for m in filtered if m.type == MessageType.QUESTION]
        others = [m for m in filtered if m.type not in (MessageType.DIRECTIVE, MessageType.QUESTION)]
        
        return directives + questions + others
    
    def _execute_tasks(self, messages: List[BusMessage]) -> Dict[str, any]:
        """
        Execute planning/coordination tasks.
        """
        tasks_completed = []
        tasks_failed = []
        errors = []
        directives_created = []
        
        import time
        start_time = time.time()
        
        for message in messages:
            try:
                # Check policy
                allowed, reason = self._check_policy(message)
                if not allowed:
                    errors.append(f"Message {message.message_id} blocked: {reason}")
                    tasks_failed.append(message.message_id)
                    continue
                
                # Claim message
                if not self._claim_message(message):
                    errors.append(f"Message {message.message_id} already claimed")
                    continue
                
                # Update state
                message.transition_state(MessageState.IN_PROGRESS, self.agent_id)
                self.bus.update_message_state(message.message_id, MessageState.IN_PROGRESS, self.agent_id)
                
                # Execute based on type
                if message.type == MessageType.DIRECTIVE:
                    result = self._execute_directive(message)
                elif message.type == MessageType.QUESTION:
                    result = self._answer_question(message)
                elif message.type == MessageType.TASK:
                    result = self._plan_task(message)
                else:
                    result = {"status": "skipped", "reason": f"Unknown type: {message.type}"}
                
                # Mark as done if successful
                if result.get("status") == "success":
                    message.transition_state(MessageState.DONE, self.agent_id)
                    self.bus.update_message_state(message.message_id, MessageState.DONE, self.agent_id)
                    tasks_completed.append(message.message_id)
                    
                    # If result includes new directives, create them
                    if "directives" in result:
                        directives_created.extend(result["directives"])
                else:
                    tasks_failed.append(message.message_id)
                    errors.append(f"Task {message.message_id} failed: {result.get('error', 'unknown')}")
            
            except Exception as e:
                errors.append(f"Exception processing {message.message_id}: {str(e)}")
                tasks_failed.append(message.message_id)
        
        execution_time = time.time() - start_time
        
        return {
            "tasks_completed": tasks_completed,
            "tasks_failed": tasks_failed,
            "errors": errors,
            "execution_time_seconds": execution_time,
            "messages_processed": len(messages),
            "directives_created": directives_created,
        }
    
    def _execute_directive(self, message: BusMessage) -> Dict[str, any]:
        """Execute a directive (high-level command)."""
        # TODO: Implement directive execution
        return {
            "status": "success",
            "note": f"Executed directive: {message.title}",
        }
    
    def _answer_question(self, message: BusMessage) -> Dict[str, any]:
        """Answer a question from the team."""
        # TODO: Implement question answering
        return {
            "status": "success",
            "note": f"Answered question: {message.title}",
        }
    
    def _plan_task(self, message: BusMessage) -> Dict[str, any]:
        """Plan a task and create sub-tasks."""
        # TODO: Implement task planning
        return {
            "status": "success",
            "note": f"Planned task: {message.title}",
            "directives": [],  # Could create sub-tasks here
        }

