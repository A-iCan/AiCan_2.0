import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
from langgraph.prebuilt import create_react_agent
from langgraph.graph import StateGraph, END
from langsmith import traceable

from aican.state.models import (
    AiCanAgentState, Task, TaskPriority, TaskStatus,
    AgentRole, update_state_metrics, add_task_to_state,
    transition_phase
)


class OrchestrationStrategy:
    """Advanced orchestration patterns based on research insights"""
    
    @staticmethod
    def hierarchical_delegation(task_complexity: float) -> List[str]:
        """OpenAI-inspired hierarchical delegation"""
        if task_complexity > 0.8:
            return ["research", "code", "testing", "deployment"]
        elif task_complexity > 0.5:
            return ["code", "testing"]
        else:
            return ["code"]
    
    @staticmethod
    def dynamic_team_formation(task_requirements: Dict[str, float]) -> List[str]:
        """DyLAN-inspired dynamic team selection"""
        # Score agents based on task requirements
        agent_scores = {
            "research": task_requirements.get("research_needed", 0) * 0.9,
            "code": task_requirements.get("coding_needed", 0) * 0.95,
            "data": task_requirements.get("data_analysis_needed", 0) * 0.85,
            "testing": task_requirements.get("testing_needed", 0) * 0.8,
            "deployment": task_requirements.get("deployment_needed", 0) * 0.75
        }
        
        # Select top agents above threshold
        threshold = 0.3
        selected = [agent for agent, score in agent_scores.items() if score > threshold]
        return sorted(selected, key=lambda x: agent_scores[x], reverse=True)


class AiCanOrchestrator:
    """Master orchestrator implementing research-backed coordination patterns"""
    
    def __init__(self, llm_model=None):
        self.llm = llm_model or self._get_default_llm()
        self.strategy = OrchestrationStrategy()
        self.workflow_graph = self._build_workflow_graph()
    
    def _get_default_llm(self):
        """Initialize default LLM with fallback"""
        try:
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(temperature=0.7, model="gpt-4")
        except:
            # Fallback to mock for testing
            return None
    
    def _build_workflow_graph(self) -> StateGraph:
        """Build the multi-agent workflow graph"""
        workflow = StateGraph(AiCanAgentState)
        
        # Add nodes for each phase
        workflow.add_node("analyze", self.analyze_task)
        workflow.add_node("plan", self.plan_execution)
        workflow.add_node("delegate", self.delegate_to_agents)
        workflow.add_node("synthesize", self.synthesize_results)
        workflow.add_node("validate", self.validate_outputs)
        
        # Define edges
        workflow.set_entry_point("analyze")
        workflow.add_edge("analyze", "plan")
        workflow.add_edge("plan", "delegate")
        workflow.add_edge("delegate", "synthesize")
        workflow.add_edge("synthesize", "validate")
        
        # Conditional edges
        workflow.add_conditional_edges(
            "validate",
            self.should_continue,
            {
                "continue": "plan",
                "complete": END
            }
        )
        
        return workflow.compile()
    
    @traceable(name="analyze_task")
    async def analyze_task(self, state: AiCanAgentState) -> AiCanAgentState:
        """Analyze incoming task and determine complexity"""
        latest_message = state["messages"][-1]["content"]
        
        # Task complexity analysis
        complexity_factors = {
            "research_needed": 0.7 if "research" in latest_message.lower() else 0.2,
            "coding_needed": 0.9 if any(kw in latest_message.lower() for kw in ["code", "implement", "build"]) else 0.3,
            "data_analysis_needed": 0.8 if any(kw in latest_message.lower() for kw in ["data", "analyze", "predict"]) else 0.1,
            "testing_needed": 0.6 if "test" in latest_message.lower() else 0.4,
            "deployment_needed": 0.5 if "deploy" in latest_message.lower() else 0.1
        }
        
        # Create initial task
        task = Task(
            id=f"task_{state['workflow_id']}_{state['iteration']}",
            description=latest_message,
            priority=TaskPriority.HIGH,
            status=TaskStatus.PENDING,
            assigned_to=None,
            dependencies=[],
            artifacts=[],
            metrics=complexity_factors,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            error_log=[]
        )
        
        state = add_task_to_state(state, task)
        state = update_state_metrics(state, complexity_score=sum(complexity_factors.values()) / len(complexity_factors))
        state = transition_phase(state, "planning")
        
        return state
    
    @traceable(name="plan_execution")
    async def plan_execution(self, state: AiCanAgentState) -> AiCanAgentState:
        """Create execution plan based on task analysis"""
        current_task = state["tasks"][-1]
        complexity_factors = current_task["metrics"]
        
        # Select agents using dynamic team formation
        selected_agents = self.strategy.dynamic_team_formation(complexity_factors)
        
        # Create coordination plan
        coordination_plan = []
        for i, agent in enumerate(selected_agents):
            coordination_plan.append({
                "step": i + 1,
                "agent": agent,
                "dependencies": [j for j in range(i)],
                "estimated_duration": 30 + (i * 10),  # seconds
                "retry_policy": {"max_attempts": 3, "backoff": "exponential"}
            })
        
        state["coordination_plan"] = coordination_plan
        state["active_agents"] = selected_agents
        state = transition_phase(state, "execution")
        
        return state
    
    @traceable(name="delegate_to_agents")
    async def delegate_to_agents(self, state: AiCanAgentState) -> AiCanAgentState:
        """Delegate tasks to selected agents"""
        coordination_plan = state["coordination_plan"]
        
        # Execute each step in the plan
        for step in coordination_plan:
            agent_name = step["agent"]
            
            # Update current execution context
            state["next_agent"] = agent_name
            state["last_handoff"] = datetime.now().isoformat()
            
            # Simulate agent execution (in production, this would call actual agents)
            result = await self._execute_agent(agent_name, state)
            
            # Update state with results
            if result["success"]:
                state["artifacts"][f"{agent_name}_output"] = result["artifact"]
                state["overall_confidence"] = (state["overall_confidence"] + result["confidence"]) / 2
            else:
                state["error_count"] += 1
                current_task = state["tasks"][-1]
                current_task["error_log"].append(f"{agent_name}: {result['error']}")
        
        state = transition_phase(state, "synthesis")
        return state
    
    async def _execute_agent(self, agent_name: str, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute individual agent (with Tu agent integration)"""
        # Check if this is a Tu agent request
        if agent_name == "tu" or "tu_" in agent_name:
            return await self._execute_tu_agent(state)
        
        # In production, this would call actual agent implementations
        await asyncio.sleep(0.1)  # Simulate execution time
        
        return {
            "success": True,
            "artifact": {
                "id": f"artifact_{agent_name}_{datetime.now().timestamp()}",
                "type": "code" if agent_name == "code" else "report",
                "content": f"Output from {agent_name} agent",
                "metadata": {"agent": agent_name, "iteration": state["iteration"]},
                "created_by": agent_name,
                "created_at": datetime.now(),
                "version": "1.0",
                "validation_status": "pending",
                "confidence_score": 0.85
            },
            "confidence": 0.85
        }
    
    async def _execute_tu_agent(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute Tu agent for advanced orchestration"""
        try:
            # Import Tu agent (lazy import to avoid circular dependencies)
            from aican.agents.tu_notion_agent import create_tu_agent
            
            tu_agent = create_tu_agent()
            result = await tu_agent.execute(state)
            
            return {
                "success": result["success"],
                "artifact": result.get("artifact", {}),
                "confidence": result.get("confidence", 0.85),
                "tu_orchestration": True,
                "workflow_id": result.get("workflow_id"),
                "notion_integration": result.get("notion_documentation")
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Tu agent execution failed: {str(e)}",
                "confidence": 0.0
            }
    
    @traceable(name="synthesize_results")
    async def synthesize_results(self, state: AiCanAgentState) -> AiCanAgentState:
        """Synthesize outputs from all agents"""
        artifacts = state["artifacts"]
        
        # Combine all outputs
        synthesis = {
            "summary": "Task completed successfully",
            "artifacts_produced": len(artifacts),
            "confidence_score": state["overall_confidence"],
            "key_findings": [
                f"{agent}_output" for agent in state["active_agents"]
                if f"{agent}_output" in artifacts
            ]
        }
        
        state["messages"].append({
            "role": "assistant",
            "content": synthesis,
            "timestamp": datetime.now().isoformat()
        })
        
        state = transition_phase(state, "validation")
        return state
    
    @traceable(name="validate_outputs")
    async def validate_outputs(self, state: AiCanAgentState) -> AiCanAgentState:
        """Validate outputs using AgentEval framework principles"""
        # Validation criteria based on research
        validation_criteria = {
            "correctness": self._validate_correctness(state),
            "efficiency": self._validate_efficiency(state),
            "robustness": self._validate_robustness(state),
            "safety": self._validate_safety(state)
        }
        
        state["validation_results"] = validation_criteria
        
        # Determine if we need another iteration
        average_score = sum(validation_criteria.values()) / len(validation_criteria)
        state["should_continue"] = average_score < 0.8 and state["iteration"] < state["max_iterations"]
        
        if not state["should_continue"]:
            state = transition_phase(state, "completed")
        
        return state
    
    def _validate_correctness(self, state: AiCanAgentState) -> float:
        """Validate correctness of outputs"""
        # Check if all expected artifacts were produced
        expected_agents = state["active_agents"]
        produced_artifacts = [k for k in state["artifacts"].keys()]
        
        coverage = len([a for a in expected_agents if f"{a}_output" in produced_artifacts]) / len(expected_agents)
        return coverage
    
    def _validate_efficiency(self, state: AiCanAgentState) -> float:
        """Validate efficiency metrics"""
        # Check execution time and resource usage
        start_time = state["metrics"]["start_time"]
        current_time = datetime.now().timestamp()
        execution_time = current_time - start_time
        
        # Baseline: 300 seconds for complex tasks
        efficiency = min(1.0, 300 / execution_time) if execution_time > 0 else 0.5
        return efficiency
    
    def _validate_robustness(self, state: AiCanAgentState) -> float:
        """Validate robustness and error handling"""
        total_steps = len(state["coordination_plan"])
        errors = state["error_count"]
        
        robustness = (total_steps - errors) / total_steps if total_steps > 0 else 0
        return robustness
    
    def _validate_safety(self, state: AiCanAgentState) -> float:
        """Validate safety and security compliance"""
        # Check for unsafe patterns or security issues
        # In production, this would include comprehensive security checks
        return 0.9  # Mock high safety score
    
    def should_continue(self, state: AiCanAgentState) -> str:
        """Determine if workflow should continue or complete"""
        if state["emergency_stop"]:
            return "complete"
        
        if state["should_continue"] and state["iteration"] < state["max_iterations"]:
            state["iteration"] += 1
            return "continue"
        
        return "complete"
    
    async def run(self, initial_task: str, workflow_id: Optional[str] = None) -> Dict[str, Any]:
        """Run the orchestrator with given task"""
        workflow_id = workflow_id or f"wf_{datetime.now().timestamp()}"
        
        # Create initial state
        from aican.state.models import create_initial_state
        initial_state = create_initial_state(workflow_id, initial_task)
        
        # Execute workflow
        try:
            final_state = await self.workflow_graph.ainvoke(initial_state)
            
            return {
                "success": True,
                "workflow_id": workflow_id,
                "iterations": final_state["iteration"],
                "artifacts": final_state["artifacts"],
                "confidence": final_state["overall_confidence"],
                "validation": final_state["validation_results"]
            }
        except Exception as e:
            return {
                "success": False,
                "workflow_id": workflow_id,
                "error": str(e),
                "partial_state": initial_state
            }