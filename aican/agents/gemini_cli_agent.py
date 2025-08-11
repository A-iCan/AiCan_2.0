#!/usr/bin/env python3
"""
Gemmie Agent - Gemini CLI Expert Orchestrator

A specialized agent designed to be launched with Gemini CLI and serve as an expert
orchestrator for agents and tasks within the Gemini CLI environment.
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional

from aican.agents.base import BaseAgent, AgentContext, AgentResponse, Message
from aican.agents.specialized import BaseSpecializedAgent
from aican.agents.tu_agent.core import TuAgent
from aican.agents.consolidated_code_agent import ConsolidatedCodeAgent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType


class GemmieAgent(BaseSpecializedAgent):
    """
    Gemmie - Gemini CLI Expert Orchestrator Agent
    
    Specialized agent that serves as an expert orchestrator for the Gemini CLI environment,
    coordinating with Tu Agent (master orchestrator) and Code Agent for comprehensive
    task execution within the Gemini CLI context.
    """
    
    def __init__(
        self,
        agent_id: str = "gemmie_cli_orchestrator",
        llm_model=None,
        gemini_cli_context: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize Gemmie Agent with Gemini CLI specialization.
        
        Args:
            agent_id: Unique identifier for the agent
            llm_model: LLM model for agent operations
            gemini_cli_context: Context about the Gemini CLI environment
        """
        super().__init__(agent_id, llm_model)
        
        # Add name attribute for compatibility
        self.name = "Gemmie CLI Expert"
        
        # Gemini CLI specific context
        self.gemini_cli_context = gemini_cli_context or {}
        
        # Initialize sub-agents for delegation
        self.tu_agent = None
        self.code_agent = None
        
        # Tracking for CLI session
        self.cli_session_id = self.gemini_cli_context.get('session_id', f"gemini_session_{int(datetime.now().timestamp())}")
        self.active_tasks: Dict[str, Dict[str, Any]] = {}
        self.task_history: List[Dict[str, Any]] = []
        
        # Gemini CLI specific capabilities
        self.gemini_tools = self._initialize_gemini_tools()
        
    def _define_capabilities(self) -> Dict[str, float]:
        """Define Gemmie's comprehensive capabilities with confidence scores."""
        return {
            # Core Gemini CLI capabilities
            "gemini_cli_orchestration": 0.95,
            "agent_coordination": 0.92,
            "task_decomposition": 0.90,
            "cli_context_awareness": 0.93,
            "multi_agent_delegation": 0.88,
            "gemini_tool_integration": 0.91,
            "workflow_optimization": 0.87,
            "real_time_assistance": 0.94,
            # Integration capabilities
            "tu_agent_integration": 0.89,
            "code_agent_integration": 0.87,
            "session_management": 0.92,
            "performance_monitoring": 0.85
        }
        
    def _initialize_gemini_tools(self) -> Dict[str, Any]:
        """Initialize available Gemini CLI tools and capabilities."""
        return {
            "code_generation": {
                "available": True,
                "models": ["gemini-pro", "gemini-pro-vision"],
                "capabilities": ["text", "code", "multimodal"]
            },
            "conversation": {
                "available": True,
                "context_window": "1M tokens",
                "streaming": True
            },
            "file_analysis": {
                "available": True,
                "supported_formats": [".py", ".js", ".ts", ".json", ".md", ".txt"]
            },
            "project_understanding": {
                "available": True,
                "repository_analysis": True,
                "dependency_tracking": True
            }
        }
    
    async def initialize_sub_agents(self):
        """Initialize Tu Agent and Code Agent for delegation."""
        try:
            # Initialize Tu Agent for orchestration
            self.tu_agent = TuAgent(agent_id="tu_for_gemmie", llm_model=self.llm)
            await self.tu_agent.initialize()
            
            # Initialize Code Agent for development tasks
            self.code_agent = ConsolidatedCodeAgent()
            
            print(f"✅ Gemmie Agent: Sub-agents initialized successfully")
            
        except Exception as e:
            print(f"⚠️  Gemmie Agent: Warning - Failed to initialize sub-agents: {e}")
            # Continue without sub-agents if initialization fails
    
    def validate_input(self, messages: List[Message], context: AgentContext) -> bool:
        """
        Validate input for Gemmie Agent execution.
        
        Args:
            messages: List of messages to validate
            context: Agent execution context
            
        Returns:
            True if input is valid, False otherwise
        """
        if not messages:
            return False
            
        # Check if we have a valid message content
        last_message = messages[-1]
        if not last_message.content or not last_message.content.strip():
            return False
            
        return True
    
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """
        Execute Gemmie Agent with Gemini CLI context awareness.
        
        Args:
            state: Agent state with task information
            
        Returns:
            Execution results with orchestration details
        """
        try:
            # Extract task information from state
            task_description = self._extract_task_description(state)
            
            # Create context for execution
            context = AgentContext(
                agent_id=self.agent_id,
                session_id=state.get("session_id", self.cli_session_id),
                metadata={
                    **state.get("metadata", {}),
                    "gemini_cli_context": self.gemini_cli_context
                }
            )
            
            # Create messages from state
            messages = self._convert_state_to_messages(state)
            
            # Execute using the BaseAgent interface
            agent_response = await self._execute_with_base_agent(messages, context, task_description)
            
            # Convert response to specialized agent format
            result = {
                "success": agent_response.completed,
                "response": agent_response.message.content,
                "metadata": agent_response.metadata,
                "agent_id": self.agent_id,
                "cli_session": self.cli_session_id,
                "gemini_tools": self.gemini_tools
            }
            
            # Track task completion
            await self._track_task_completion(task_description, agent_response)
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "agent_id": self.agent_id,
                "cli_session": self.cli_session_id
            }
    
    def _extract_task_description(self, state: AiCanAgentState) -> str:
        """Extract task description from agent state."""
        if state.get("tasks"):
            return state["tasks"][-1]["description"]
        elif state.get("messages"):
            return state["messages"][-1]["content"]
        else:
            return "general gemini cli assistance"
    
    def _convert_state_to_messages(self, state: AiCanAgentState) -> List[Message]:
        """Convert agent state to message format."""
        messages = []
        
        if state.get("messages"):
            for msg in state["messages"]:
                messages.append(Message(
                    content=msg.get("content", ""),
                    role=msg.get("role", "user")
                ))
        
        if state.get("tasks"):
            latest_task = state["tasks"][-1]
            messages.append(Message(
                content=latest_task.get("description", ""),
                role="user"
            ))
        
        if not messages:
            messages.append(Message(
                content="Help me with Gemini CLI tasks",
                role="user"
            ))
        
        return messages
    
    async def _execute_with_base_agent(self, messages: List[Message], context: AgentContext, task_description: str) -> AgentResponse:
        """Execute using BaseAgent interface pattern."""
        # Analyze task and determine approach
        task_analysis = await self._analyze_task(task_description, context)
        
        # Execute based on task type
        if task_analysis["task_type"] == "code_related":
            response = await self._handle_code_task(task_description, context, messages)
        elif task_analysis["task_type"] == "orchestration":
            response = await self._handle_orchestration_task(task_description, context, messages)
        elif task_analysis["task_type"] == "gemini_specific":
            response = await self._handle_gemini_specific_task(task_description, context, messages)
        else:
            response = await self._handle_general_task(task_description, context, messages)
        
        return response
    
    async def _analyze_task(self, task_description: str, context: AgentContext) -> Dict[str, Any]:
        """Analyze the task to determine the best approach."""
        task_lower = task_description.lower()
        
        # Determine task type based on keywords and context
        if any(keyword in task_lower for keyword in ["code", "program", "function", "class", "script", "develop"]):
            task_type = "code_related"
            recommended_agent = "code_agent"
        elif any(keyword in task_lower for keyword in ["orchestrate", "coordinate", "workflow", "agents", "deploy"]):
            task_type = "orchestration"
            recommended_agent = "tu_agent"
        elif any(keyword in task_lower for keyword in ["gemini", "cli", "terminal", "command"]):
            task_type = "gemini_specific"
            recommended_agent = "gemmie_direct"
        else:
            task_type = "general"
            recommended_agent = "gemmie_direct"
        
        return {
            "task_type": task_type,
            "recommended_agent": recommended_agent,
            "complexity": "medium",  # Could be enhanced with more sophisticated analysis
            "estimated_time": "5-10 minutes",
            "requires_delegation": recommended_agent in ["tu_agent", "code_agent"]
        }
    
    async def _handle_code_task(self, task_description: str, context: AgentContext, messages: List[Message]) -> AgentResponse:
        """Handle code-related tasks by delegating to Code Agent."""
        try:
            if self.code_agent is None:
                # Fall back to direct handling if code agent not available
                return await self._handle_direct_code_task(task_description, context)
            
            # Prepare context for code agent
            code_context = AgentContext(
                agent_id=self.code_agent.agent_id,
                session_id=context.session_id,
                workflow_id=context.workflow_id,
                metadata={
                    **context.metadata,
                    "delegated_by": "gemmie",
                    "gemini_cli_context": self.gemini_cli_context
                }
            )
            
            # Execute code agent
            code_response = await self.code_agent.execute(messages, code_context)
            
            # Enhance response with Gemmie context
            enhanced_message = Message(
                content=f"🤖 **Gemmie Agent (Code Specialist)**\n\n{code_response.message.content}\n\n*Powered by AiCan Code Agent integration*",
                role="assistant",
                metadata={
                    "agent": "gemmie",
                    "delegated_to": "code_agent",
                    "task_type": "code_related"
                }
            )
            
            return AgentResponse(
                message=enhanced_message,
                completed=code_response.completed,
                metadata={
                    **code_response.metadata,
                    "gemmie_delegation": True,
                    "cli_context": self.cli_session_id
                }
            )
            
        except Exception as e:
            return await self._handle_direct_code_task(task_description, context)
    
    async def _handle_orchestration_task(self, task_description: str, context: AgentContext, messages: List[Message]) -> AgentResponse:
        """Handle orchestration tasks by delegating to Tu Agent."""
        try:
            if self.tu_agent is None:
                return await self._handle_direct_orchestration_task(task_description, context)
            
            # Convert messages to AiCanAgentState for Tu Agent
            agent_state = AiCanAgentState({
                "messages": [{"content": msg.content, "role": msg.role} for msg in messages],
                "tasks": [{"description": task_description, "status": "pending"}],
                "session_id": context.session_id,
                "workflow_id": context.workflow_id,
                "metadata": {
                    **context.metadata,
                    "delegated_by": "gemmie",
                    "gemini_cli_context": self.gemini_cli_context
                }
            })
            
            # Execute Tu Agent
            tu_result = await self.tu_agent.execute(agent_state)
            
            # Convert Tu Agent result to AgentResponse
            response_content = f"🚀 **Gemmie Agent (Orchestration Specialist)**\n\n"
            
            if tu_result.get("success", False):
                response_content += f"✅ **Orchestration Completed Successfully**\n\n"
                if "workflow_status" in tu_result:
                    workflow = tu_result["workflow_status"]
                    response_content += f"**Workflow:** {workflow.get('name', 'Unknown')}\n"
                    response_content += f"**Duration:** {workflow.get('duration_seconds', 0):.2f}s\n"
                    response_content += f"**Success Rate:** {workflow.get('success_rate', 0):.1%}\n\n"
                
                response_content += "*Powered by AiCan Tu Agent orchestration*"
            else:
                response_content += f"❌ **Orchestration encountered issues**\n\n"
                response_content += f"**Error:** {tu_result.get('error', 'Unknown error')}\n\n"
                response_content += "*Attempting alternative approach...*"
            
            return AgentResponse(
                message=Message(
                    content=response_content,
                    role="assistant",
                    metadata={
                        "agent": "gemmie",
                        "delegated_to": "tu_agent",
                        "task_type": "orchestration"
                    }
                ),
                completed=tu_result.get("success", False),
                metadata={
                    "gemmie_delegation": True,
                    "tu_agent_result": tu_result,
                    "cli_context": self.cli_session_id
                }
            )
            
        except Exception as e:
            return await self._handle_direct_orchestration_task(task_description, context)
    
    async def _handle_gemini_specific_task(self, task_description: str, context: AgentContext, messages: List[Message]) -> AgentResponse:
        """Handle Gemini CLI specific tasks directly."""
        response_content = f"🔮 **Gemmie Agent (Gemini CLI Expert)**\n\n"
        
        # Analyze Gemini CLI context
        cli_analysis = await self._analyze_gemini_cli_context()
        
        response_content += f"**Current CLI Session:** {self.cli_session_id}\n"
        response_content += f"**Available Tools:** {', '.join(self.gemini_tools.keys())}\n\n"
        
        # Provide task-specific guidance
        if "help" in task_description.lower():
            response_content += self._generate_help_content()
        elif "status" in task_description.lower():
            response_content += await self._generate_status_content()
        elif "optimize" in task_description.lower():
            response_content += await self._generate_optimization_suggestions()
        else:
            response_content += await self._generate_task_guidance(task_description)
        
        response_content += f"\n\n*Ready to assist with your Gemini CLI workflow! 🚀*"
        
        return AgentResponse(
            message=Message(
                content=response_content,
                role="assistant",
                metadata={
                    "agent": "gemmie",
                    "task_type": "gemini_specific",
                    "cli_session": self.cli_session_id
                }
            ),
            completed=True,
            metadata={
                "gemini_tools": self.gemini_tools,
                "cli_context": cli_analysis
            }
        )
    
    async def _handle_general_task(self, task_description: str, context: AgentContext, messages: List[Message]) -> AgentResponse:
        """Handle general tasks with Gemmie's expertise."""
        response_content = f"🤖 **Gemmie Agent (General Assistant)**\n\n"
        
        # Provide intelligent assistance based on task content
        if len(task_description) > 100:
            response_content += "I notice you have a detailed request. Let me break this down:\n\n"
            response_content += await self._analyze_complex_task(task_description)
        else:
            response_content += "I'm here to help! "
            response_content += await self._provide_general_assistance(task_description)
        
        response_content += f"\n\n**Available Capabilities:**\n"
        for capability in self.capabilities:
            response_content += f"• {capability.replace('_', ' ').title()}\n"
        
        response_content += f"\n*How else can I assist you in your Gemini CLI workflow?*"
        
        return AgentResponse(
            message=Message(
                content=response_content,
                role="assistant",
                metadata={
                    "agent": "gemmie",
                    "task_type": "general"
                }
            ),
            completed=True,
            metadata={
                "capabilities": self.capabilities,
                "cli_session": self.cli_session_id
            }
        )
    
    async def _handle_direct_code_task(self, task_description: str, context: AgentContext) -> AgentResponse:
        """Handle code tasks directly when Code Agent is not available."""
        response_content = f"💻 **Gemmie Agent (Code Assistant)**\n\n"
        response_content += f"I can help you with code-related tasks! While I don't have the full Code Agent available right now, I can provide guidance:\n\n"
        
        # Analyze the code request
        if "python" in task_description.lower():
            response_content += "🐍 **Python Development Detected**\n"
            response_content += "• Consider using Python's built-in libraries\n"
            response_content += "• Follow PEP 8 style guidelines\n"
            response_content += "• Don't forget error handling and documentation\n\n"
        
        response_content += f"**Your Request:** {task_description}\n\n"
        response_content += "For complex code generation, I recommend integrating with the full AiCan Code Agent system."
        
        return AgentResponse(
            message=Message(content=response_content, role="assistant"),
            completed=True,
            metadata={"fallback_mode": True}
        )
    
    async def _handle_direct_orchestration_task(self, task_description: str, context: AgentContext) -> AgentResponse:
        """Handle orchestration tasks directly when Tu Agent is not available."""
        response_content = f"🎯 **Gemmie Agent (Orchestration Assistant)**\n\n"
        response_content += f"I can help plan your orchestration workflow:\n\n"
        response_content += f"**Task Analysis:** {task_description}\n\n"
        response_content += "**Suggested Approach:**\n"
        response_content += "1. Break down the task into smaller components\n"
        response_content += "2. Identify required agents and tools\n"
        response_content += "3. Plan execution sequence\n"
        response_content += "4. Monitor and adjust as needed\n\n"
        response_content += "For advanced orchestration, I recommend connecting with the full AiCan Tu Agent system."
        
        return AgentResponse(
            message=Message(content=response_content, role="assistant"),
            completed=True,
            metadata={"fallback_mode": True}
        )
    
    async def _analyze_gemini_cli_context(self) -> Dict[str, Any]:
        """Analyze the current Gemini CLI context."""
        return {
            "session_active": True,
            "session_id": self.cli_session_id,
            "active_tasks": len(self.active_tasks),
            "task_history_count": len(self.task_history),
            "available_tools": list(self.gemini_tools.keys()),
            "agent_status": "ready"
        }
    
    def _generate_help_content(self) -> str:
        """Generate help content for Gemini CLI users."""
        help_content = "**Gemmie Agent Help**\n\n"
        help_content += "I'm your expert assistant for the Gemini CLI environment. I can help you with:\n\n"
        help_content += "🔧 **Development Tasks**\n"
        help_content += "• Code generation and review\n"
        help_content += "• Project analysis and optimization\n"
        help_content += "• Testing and debugging assistance\n\n"
        help_content += "🚀 **Orchestration & Workflows**\n"
        help_content += "• Multi-agent coordination\n"
        help_content += "• Task decomposition and planning\n"
        help_content += "• Workflow optimization\n\n"
        help_content += "💡 **Gemini CLI Integration**\n"
        help_content += "• Context-aware assistance\n"
        help_content += "• Tool integration guidance\n"
        help_content += "• Performance optimization tips\n"
        
        return help_content
    
    async def _generate_status_content(self) -> str:
        """Generate current status information."""
        status_content = "**Current Status**\n\n"
        status_content += f"• **Session ID:** {self.cli_session_id}\n"
        status_content += f"• **Active Tasks:** {len(self.active_tasks)}\n"
        status_content += f"• **Completed Tasks:** {len(self.task_history)}\n"
        status_content += f"• **Sub-agents Status:**\n"
        status_content += f"  - Tu Agent: {'✅ Available' if self.tu_agent else '⚠️ Not connected'}\n"
        status_content += f"  - Code Agent: {'✅ Available' if self.code_agent else '⚠️ Not connected'}\n"
        
        return status_content
    
    async def _generate_optimization_suggestions(self) -> str:
        """Generate optimization suggestions for the current session."""
        suggestions = "**Performance Optimization Suggestions**\n\n"
        suggestions += "🔍 **Session Optimization:**\n"
        suggestions += "• Consider batching similar tasks for efficiency\n"
        suggestions += "• Use context-aware commands to reduce redundancy\n"
        suggestions += "• Leverage Gemini's multimodal capabilities for complex tasks\n\n"
        suggestions += "⚡ **Agent Utilization:**\n"
        suggestions += "• Use Tu Agent for complex orchestration workflows\n"
        suggestions += "• Delegate code tasks to specialized Code Agent\n"
        suggestions += "• Maintain conversation context for better results\n"
        
        return suggestions
    
    async def _generate_task_guidance(self, task_description: str) -> str:
        """Generate specific guidance for the given task."""
        guidance = f"**Task Guidance for:** {task_description}\n\n"
        
        # Simple task classification and guidance
        task_lower = task_description.lower()
        
        if "analyze" in task_lower:
            guidance += "📊 **Analysis Task Detected**\n"
            guidance += "• I can help break down complex information\n"
            guidance += "• Consider using structured approaches\n"
            guidance += "• Let me know what specific aspects to focus on\n"
        elif "create" in task_lower or "build" in task_lower:
            guidance += "🛠️ **Creation Task Detected**\n"
            guidance += "• I can assist with planning and execution\n"
            guidance += "• Consider delegating to specialized agents\n"
            guidance += "• Break down into manageable components\n"
        else:
            guidance += "🎯 **General Task**\n"
            guidance += "• I'm ready to assist with your request\n"
            guidance += "• Feel free to provide more details\n"
            guidance += "• I can coordinate with other agents as needed\n"
        
        return guidance
    
    async def _analyze_complex_task(self, task_description: str) -> str:
        """Analyze and break down complex tasks."""
        analysis = "**Task Breakdown:**\n\n"
        
        # Simple sentence count and keyword analysis
        sentences = task_description.split('.')
        word_count = len(task_description.split())
        
        analysis += f"• **Complexity:** {word_count} words, {len(sentences)} sentences\n"
        analysis += f"• **Estimated scope:** {'Large' if word_count > 50 else 'Medium' if word_count > 20 else 'Small'}\n\n"
        
        analysis += "**Recommended approach:**\n"
        analysis += "1. Define clear objectives\n"
        analysis += "2. Identify required resources\n"
        analysis += "3. Plan execution steps\n"
        analysis += "4. Execute with monitoring\n"
        
        return analysis
    
    async def _provide_general_assistance(self, task_description: str) -> str:
        """Provide general assistance for simple tasks."""
        assistance = f"Based on your request, I can:\n\n"
        assistance += "• Provide expert guidance and recommendations\n"
        assistance += "• Coordinate with other AiCan agents if needed\n"
        assistance += "• Help optimize your Gemini CLI workflow\n"
        assistance += "• Offer context-aware suggestions\n"
        
        return assistance
    
    async def _track_task_completion(self, task_description: str, response: AgentResponse):
        """Track completed tasks for session management."""
        task_record = {
            "description": task_description,
            "completed_at": datetime.now().isoformat(),
            "success": response.completed,
            "agent_used": response.metadata.get("delegated_to", "gemmie_direct"),
            "session_id": self.cli_session_id
        }
        
        self.task_history.append(task_record)
        
        # Clean up old history (keep last 50 tasks)
        if len(self.task_history) > 50:
            self.task_history = self.task_history[-50:]
    
    async def get_session_summary(self) -> Dict[str, Any]:
        """Get a summary of the current Gemini CLI session."""
        return {
            "session_id": self.cli_session_id,
            "agent_info": {
                "name": self.name,
                "capabilities": self.capabilities,
                "sub_agents": {
                    "tu_agent": self.tu_agent is not None,
                    "code_agent": self.code_agent is not None
                }
            },
            "session_stats": {
                "active_tasks": len(self.active_tasks),
                "completed_tasks": len(self.task_history),
                "success_rate": self._calculate_success_rate()
            },
            "gemini_tools": self.gemini_tools,
            "timestamp": datetime.now().isoformat()
        }
    
    def _calculate_success_rate(self) -> float:
        """Calculate success rate for completed tasks."""
        if not self.task_history:
            return 0.0
        
        successful_tasks = sum(1 for task in self.task_history if task.get("success", False))
        return successful_tasks / len(self.task_history)


# Factory function for easy creation
def create_gemmie_agent(gemini_cli_context: Optional[Dict[str, Any]] = None) -> GemmieAgent:
    """
    Create and initialize a Gemmie Agent for Gemini CLI integration.
    
    Args:
        gemini_cli_context: Optional context about the Gemini CLI environment
        
    Returns:
        Configured GemmieAgent instance
    """
    agent = GemmieAgent(gemini_cli_context=gemini_cli_context)
    return agent


# CLI integration function
async def launch_gemmie_for_cli() -> GemmieAgent:
    """
    Launch Gemmie Agent specifically for CLI integration.
    This function is called when Gemini CLI starts.
    
    Returns:
        Initialized GemmieAgent ready for CLI interaction
    """
    # Detect CLI environment
    cli_context = {
        "session_id": f"gemini_cli_{int(datetime.now().timestamp())}",
        "launch_time": datetime.now().isoformat(),
        "environment": "gemini_cli",
        "working_directory": os.getcwd(),
        "python_version": sys.version,
        "user": os.getenv("USER", "unknown")
    }
    
    # Create and initialize agent
    gemmie = create_gemmie_agent(cli_context)
    await gemmie.initialize_sub_agents()
    
    # Print launch message
    print(f"""
🔮 **Gemmie Agent Launched for Gemini CLI**
   
   Session ID: {cli_context['session_id']}
   Ready to assist with your Gemini CLI workflows!
   
   Available capabilities:
   • Agent orchestration and coordination
   • Code generation and analysis  
   • Task decomposition and planning
   • Gemini CLI optimization
   
   Type 'help' for guidance or start describing your task.
""")
    
    return gemmie


if __name__ == "__main__":
    # Direct CLI launch
    async def main():
        gemmie = await launch_gemmie_for_cli()
        
        # Simple interactive mode for testing
        print("Gemmie Agent ready! (Type 'exit' to quit)")
        
        while True:
            try:
                user_input = input("\n👤 You: ")
                if user_input.lower() in ['exit', 'quit', 'bye']:
                    print("👋 Goodbye!")
                    break
                
                # Create mock context and messages
                context = AgentContext(
                    agent_id="test_user",
                    session_id="interactive_test"
                )
                
                messages = [Message(content=user_input, role="user")]
                
                # Execute Gemmie
                response = await gemmie.execute(messages, context)
                print(f"\n🔮 Gemmie: {response.message.content}")
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")
    
    # Run interactive mode
    asyncio.run(main())