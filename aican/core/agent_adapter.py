"""
AgentAdapter - Wraps existing agents to implement BaseAgent abstract methods
Resolves: TypeError - Can't instantiate abstract class without execute() implementation

Authority: Standard Operating Procedure v24.1
Pattern: Adapter Pattern (Gang of Four)
"""

from typing import List
from aican.agents.base import BaseAgent, Message, AgentContext, AgentResponse


class AgentAdapter(BaseAgent):
    """
    Adapter that wraps existing agents and implements required abstract methods.
    
    Maps:
    - execute() → process() (the method agents actually implement)
    - validate_input() → agent's validate_input() (if exists)
    
    Usage:
        original_agent = ClaudeCodeSubagent()
        adapted_agent = AgentAdapter(original_agent)
        # Can now instantiate without abstract method error
    """
    
    def __init__(self, wrapped_agent):
        """
        Initialize adapter with an existing agent.
        
        Args:
            wrapped_agent: Any agent with process() method
        """
        # Initialize BaseAgent with wrapped agent's properties
        super().__init__(
            agent_id=getattr(wrapped_agent, 'agent_id', 'unknown'),
            name=getattr(wrapped_agent, 'name', wrapped_agent.__class__.__name__),
            description=getattr(wrapped_agent, 'description', ''),
            capabilities=getattr(wrapped_agent, 'capabilities', []),
            max_retries=getattr(wrapped_agent, 'max_retries', 3),
            timeout_seconds=getattr(wrapped_agent, 'timeout_seconds', 120),
        )
        
        self.wrapped_agent = wrapped_agent
    
    def validate_input(self, messages: List[Message], context: AgentContext) -> bool:
        """
        Validate input - delegates to wrapped agent if available.
        
        Args:
            messages: Input messages
            context: Agent context
            
        Returns:
            True if valid, False otherwise
        """
        # Try wrapped agent's validate_input first
        if hasattr(self.wrapped_agent, 'validate_input'):
            return self.wrapped_agent.validate_input(messages, context)
        
        # Default validation
        if not messages:
            return False
        
        last_message = messages[-1]
        return bool(last_message.content and last_message.content.strip())
    
    async def execute(
        self,
        messages: List[Message],
        context: AgentContext
    ) -> AgentResponse:
        """
        Execute request - maps to wrapped agent's process() method.
        
        This is the key adapter method that resolves the abstract method error.
        
        Args:
            messages: Input messages
            context: Agent context
            
        Returns:
            Agent response
        """
        # Call wrapped agent's execute() method (BaseAgent interface)
        if hasattr(self.wrapped_agent, 'execute'):
            result = self.wrapped_agent.execute(messages, context)
            
            # Handle both sync and async execute methods
            if hasattr(result, '__await__'):
                result = await result
            
            return result
        
        # Fallback if execute() doesn't exist
        return AgentResponse(
            agent_id=self.agent_id,
            status="error",
            result={"error": "Wrapped agent has no execute() method"},
            metadata={"timestamp": context.metadata.get("timestamp", "unknown")}
        )

