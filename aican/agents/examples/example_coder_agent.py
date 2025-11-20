"""
Example Coder Agent implementation.
Shows how to subclass BaseAgent and implement _execute_tasks().
"""
from __future__ import annotations

from typing import Dict, List

from aican.agents.base_agent import BaseAgent
from aican.agents.io.team_bus_schema import BusMessage, MessageState, MessageType


class ExampleCoderAgent(BaseAgent):
    """
    Example agent that executes coding tasks from Team Bus.
    
    This is a template - replace _execute_tasks() with actual implementation.
    """
    
    def __init__(self, agent_id: str = "CU1", github_token: Optional[str] = None):
        """Initialize coder agent."""
        super().__init__(agent_id=agent_id, github_token=github_token)
        self.specialization = "coding"
    
    def _execute_tasks(self, messages: List[BusMessage]) -> Dict[str, any]:
        """
        Execute coding tasks from Team Bus.
        
        This is where you implement actual task execution logic.
        """
        tasks_completed = []
        tasks_failed = []
        errors = []
        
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
                
                # Update state to IN_PROGRESS
                message.transition_state(MessageState.IN_PROGRESS, self.agent_id)
                self.bus.update_message_state(message.message_id, MessageState.IN_PROGRESS, self.agent_id)
                
                # Execute task based on type
                if message.type == MessageType.TASK:
                    result = self._execute_coding_task(message)
                elif message.type == MessageType.DIRECTIVE:
                    result = self._execute_directive(message)
                else:
                    result = {"status": "skipped", "reason": f"Unknown type: {message.type}"}
                
                # Mark as done if successful
                if result.get("status") == "success":
                    message.transition_state(MessageState.DONE, self.agent_id)
                    self.bus.update_message_state(message.message_id, MessageState.DONE, self.agent_id)
                    tasks_completed.append(message.message_id)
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
        }
    
    def _execute_coding_task(self, message: BusMessage) -> Dict[str, any]:
        """
        Execute a coding task.
        
        This is where you'd implement actual code execution:
        - Parse task description
        - Generate/update code
        - Run tests
        - Create PR
        - etc.
        """
        # TODO: Implement actual coding logic
        return {
            "status": "success",
            "note": f"Executed task: {message.title}",
        }
    
    def _execute_directive(self, message: BusMessage) -> Dict[str, any]:
        """
        Execute a directive (higher-level command).
        """
        # TODO: Implement directive handling
        return {
            "status": "success",
            "note": f"Executed directive: {message.title}",
        }


if __name__ == "__main__":
    # Example usage
    import os
    
    github_token = os.getenv("GITHUB_TOKEN")
    agent = ExampleCoderAgent(agent_id="CU1", github_token=github_token)
    
    # Run one cycle
    agent.run_once()
    
    # Or run until idle
    # agent.run_until_idle(max_cycles=5)

