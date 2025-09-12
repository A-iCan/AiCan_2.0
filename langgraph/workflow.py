#!/usr/bin/env python3
"""
Autonomous DevAge LangGraph Workflow
Integrates with Claude Code CLI for headless multi-agent orchestration
Standards: Google SRE reliability patterns, AWS Well-Architected, enterprise autonomy
"""

import json
import subprocess
import logging
import argparse
import asyncio
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum

# LangGraph imports
try:
    from langgraph.graph import Graph, StateGraph
    from langgraph.checkpoint.sqlite import SqliteSaver
    from langchain.schema import BaseMessage, HumanMessage, AIMessage
except ImportError:
    print("[ERROR] LangGraph not installed. Run: pip install langgraph langchain")
    exit(1)

class AgentRole(Enum):
    RESEARCH = "research"
    CREATIVE = "creative" 
    DEV = "dev"
    QA = "qa"
    DEPLOY = "deploy"
    ORCHESTRATOR = "orchestrator"

@dataclass
class TaskState:
    """Workflow state following LangGraph patterns"""
    task_id: str
    description: str
    current_step: str
    completed_steps: List[str]
    failed_steps: List[str]
    artifacts: Dict[str, Any]
    messages: List[Dict[str, str]]
    status: str  # pending, running, completed, failed
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class ClaudeCodeClient:
    """Interface for headless Claude Code CLI operations"""
    
    def __init__(self, cli_path: str = "claude", flags: List[str] = None):
        self.cli_path = cli_path
        self.flags = flags or ["-p"]  # -p for programmatic/headless mode
        self.logger = logging.getLogger(__name__)
    
    async def execute_task(self, prompt: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute task via Claude Code CLI"""
        try:
            # Prepare context-aware prompt
            full_prompt = self._prepare_prompt(prompt, context)
            
            # Execute Claude Code CLI with headless flags
            cmd = [self.cli_path] + self.flags + [full_prompt]
            
            self.logger.info(f"Executing: {' '.join(cmd[:3])}...")
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=Path.home() / "AiCan_2.0"
            )
            
            stdout, stderr = await process.communicate()
            
            result = {
                "success": process.returncode == 0,
                "stdout": stdout.decode() if stdout else "",
                "stderr": stderr.decode() if stderr else "",
                "returncode": process.returncode,
                "timestamp": time.time()
            }
            
            if not result["success"]:
                self.logger.error(f"Claude Code execution failed: {result['stderr']}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Claude Code execution error: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": time.time()
            }
    
    def _prepare_prompt(self, prompt: str, context: Dict[str, Any] = None) -> str:
        """Prepare context-aware prompt for Claude Code"""
        if not context:
            return prompt
        
        context_str = "\n".join([
            f"Context: {k} = {v}" for k, v in context.items()
            if isinstance(v, (str, int, float, bool))
        ])
        
        return f"{context_str}\n\nTask: {prompt}"

class DevAgeWorkflow:
    """LangGraph-based autonomous workflow orchestrator"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.claude_client = ClaudeCodeClient(
            cli_path=config.get("claude_cli", "claude"),
            flags=config.get("claude_flags", ["-p"])
        )
        
        # Initialize SQLite checkpointer for persistence
        self.checkpointer = SqliteSaver.from_conn_string(
            config.get("db_path", ":memory:")
        )
        
        self.logger = logging.getLogger(__name__)
        self.graph = self._build_workflow_graph()
    
    def _build_workflow_graph(self) -> StateGraph:
        """Build LangGraph workflow with specialized agent nodes"""
        
        # Define workflow state schema
        workflow = StateGraph(TaskState)
        
        # Add agent nodes
        workflow.add_node("research_agent", self._research_node)
        workflow.add_node("dev_agent", self._dev_node) 
        workflow.add_node("qa_agent", self._qa_node)
        workflow.add_node("deploy_agent", self._deploy_node)
        workflow.add_node("orchestrator", self._orchestrator_node)
        
        # Define workflow edges and routing logic
        workflow.add_edge("research_agent", "dev_agent")
        workflow.add_edge("dev_agent", "qa_agent") 
        workflow.add_edge("qa_agent", "deploy_agent")
        workflow.add_conditional_edges(
            "orchestrator",
            self._route_next_agent,
            {
                "research": "research_agent",
                "dev": "dev_agent", 
                "qa": "qa_agent",
                "deploy": "deploy_agent",
                "end": "__end__"
            }
        )
        
        # Set entry and checkpointing
        workflow.set_entry_point("orchestrator")
        
        return workflow.compile(checkpointer=self.checkpointer)
    
    async def _research_node(self, state: TaskState) -> TaskState:
        """Research agent node - gather information and context"""
        self.logger.info(f"Research agent processing task: {state.task_id}")
        
        research_prompt = f"""
        Research and analyze the following task: {state.description}
        
        Provide:
        1. Technical requirements analysis
        2. Best practices research
        3. Implementation recommendations
        4. Risk assessment
        
        Output structured research findings.
        """
        
        result = await self.claude_client.execute_task(research_prompt, {
            "task_id": state.task_id,
            "context": "research_phase"
        })
        
        state.artifacts["research_findings"] = result
        state.messages.append({
            "agent": "research",
            "content": result.get("stdout", ""),
            "timestamp": time.time()
        })
        
        if result["success"]:
            state.completed_steps.append("research")
            state.current_step = "development"
        else:
            state.failed_steps.append("research")
            state.status = "failed"
        
        return state
    
    async def _dev_node(self, state: TaskState) -> TaskState:
        """Development agent node - implement solutions"""
        self.logger.info(f"Development agent processing task: {state.task_id}")
        
        research_context = state.artifacts.get("research_findings", {})
        
        dev_prompt = f"""
        Based on the research findings, implement the following task: {state.description}
        
        Research Context: {research_context.get('stdout', 'No research context')}
        
        Requirements:
        1. Follow SOLID principles
        2. Implement proper error handling
        3. Add comprehensive tests
        4. Include documentation
        5. Follow enterprise best practices
        
        Generate complete, production-ready implementation.
        """
        
        result = await self.claude_client.execute_task(dev_prompt, {
            "task_id": state.task_id,
            "context": "development_phase",
            "research_findings": research_context
        })
        
        state.artifacts["implementation"] = result
        state.messages.append({
            "agent": "dev",
            "content": result.get("stdout", ""),
            "timestamp": time.time()
        })
        
        if result["success"]:
            state.completed_steps.append("development")
            state.current_step = "qa"
        else:
            state.failed_steps.append("development")
            state.status = "failed"
        
        return state
    
    async def _qa_node(self, state: TaskState) -> TaskState:
        """QA agent node - validate and test implementation"""
        self.logger.info(f"QA agent processing task: {state.task_id}")
        
        implementation_context = state.artifacts.get("implementation", {})
        
        qa_prompt = f"""
        Perform comprehensive quality assurance on the implementation for: {state.description}
        
        Implementation Context: {implementation_context.get('stdout', 'No implementation context')}
        
        QA Requirements:
        1. Run all tests and verify 100% pass rate
        2. Validate SOLID principles compliance
        3. Check code quality and security
        4. Verify documentation completeness
        5. Validate enterprise standards adherence
        6. Perform integration testing
        
        Output QA report with pass/fail status and recommendations.
        """
        
        result = await self.claude_client.execute_task(qa_prompt, {
            "task_id": state.task_id,
            "context": "qa_phase",
            "implementation": implementation_context
        })
        
        state.artifacts["qa_report"] = result
        state.messages.append({
            "agent": "qa",
            "content": result.get("stdout", ""),
            "timestamp": time.time()
        })
        
        if result["success"]:
            state.completed_steps.append("qa")
            state.current_step = "deploy"
        else:
            state.failed_steps.append("qa") 
            state.status = "failed"
        
        return state
    
    async def _deploy_node(self, state: TaskState) -> TaskState:
        """Deployment agent node - deploy to production"""
        self.logger.info(f"Deploy agent processing task: {state.task_id}")
        
        qa_context = state.artifacts.get("qa_report", {})
        
        deploy_prompt = f"""
        Deploy the validated implementation for: {state.description}
        
        QA Report: {qa_context.get('stdout', 'No QA context')}
        
        Deployment Requirements:
        1. Verify all QA gates passed
        2. Deploy to staging environment
        3. Run smoke tests
        4. Deploy to production with monitoring
        5. Verify health checks
        6. Update documentation and notifications
        
        Output deployment report with status and monitoring links.
        """
        
        result = await self.claude_client.execute_task(deploy_prompt, {
            "task_id": state.task_id,
            "context": "deployment_phase",
            "qa_report": qa_context
        })
        
        state.artifacts["deployment_report"] = result
        state.messages.append({
            "agent": "deploy", 
            "content": result.get("stdout", ""),
            "timestamp": time.time()
        })
        
        if result["success"]:
            state.completed_steps.append("deployment")
            state.current_step = "completed"
            state.status = "completed"
        else:
            state.failed_steps.append("deployment")
            state.status = "failed"
        
        return state
    
    async def _orchestrator_node(self, state: TaskState) -> TaskState:
        """Orchestrator node - manage workflow routing and recovery"""
        self.logger.info(f"Orchestrator managing task: {state.task_id}")
        
        # Initialize or update orchestrator state
        if not state.completed_steps:
            state.current_step = "research"
            state.status = "running"
        
        state.messages.append({
            "agent": "orchestrator",
            "content": f"Managing workflow for {state.description}. Current step: {state.current_step}",
            "timestamp": time.time()
        })
        
        return state
    
    def _route_next_agent(self, state: TaskState) -> str:
        """Route to next agent based on current state"""
        if state.status == "failed":
            return "end"
        
        if state.current_step == "research" and "research" not in state.completed_steps:
            return "research"
        elif state.current_step == "development" and "development" not in state.completed_steps:
            return "dev"
        elif state.current_step == "qa" and "qa" not in state.completed_steps:
            return "qa" 
        elif state.current_step == "deploy" and "deployment" not in state.completed_steps:
            return "deploy"
        else:
            return "end"
    
    async def execute_workflow(self, task_input: Dict[str, Any]) -> Dict[str, Any]:
        """Execute complete autonomous workflow"""
        task_state = TaskState(
            task_id=task_input.get("task_id", f"task_{int(time.time())}"),
            description=task_input.get("description", ""),
            current_step="orchestrator",
            completed_steps=[],
            failed_steps=[],
            artifacts={},
            messages=[],
            status="pending",
            metadata=task_input.get("metadata", {})
        )
        
        self.logger.info(f"Starting workflow execution for task: {task_state.task_id}")
        
        try:
            # Execute workflow through LangGraph
            result = await self.graph.ainvoke(task_state)
            
            self.logger.info(f"Workflow completed for task: {task_state.task_id}")
            return result.to_dict() if hasattr(result, 'to_dict') else result
            
        except Exception as e:
            self.logger.error(f"Workflow execution failed: {e}")
            task_state.status = "failed"
            task_state.metadata["error"] = str(e)
            return task_state.to_dict()

async def main():
    """Main entry point for autonomous DevAge workflow"""
    parser = argparse.ArgumentParser(description="DevAge Autonomous Workflow")
    parser.add_argument("--input", required=True, help="Input JSON file with task definition")
    parser.add_argument("--log", default="workflow.log", help="Log file path")
    parser.add_argument("--run-mode", default="headless", help="Run mode")
    parser.add_argument("--claude-cli", default="claude", help="Claude CLI path")
    parser.add_argument("--claude-flags", nargs="*", default=["-p"], help="Claude CLI flags")
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(args.log),
            logging.StreamHandler()
        ]
    )
    
    # Load task input
    with open(args.input, 'r') as f:
        task_input = json.load(f)
    
    # Initialize workflow
    config = {
        "claude_cli": args.claude_cli,
        "claude_flags": args.claude_flags,
        "db_path": "workflow_state.db",
        "run_mode": args.run_mode
    }
    
    workflow = DevAgeWorkflow(config)
    
    # Execute workflow
    result = await workflow.execute_workflow(task_input)
    
    # Output results
    output_file = f"workflow_result_{task_input.get('task_id', 'unknown')}.json"
    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(f"[DONE] Workflow executed. Results saved to {output_file}")
    
    if result.get("status") == "completed":
        print("[SUCCESS] Task completed successfully")
        return 0
    else:
        print("[FAILED] Task execution failed")
        return 1

if __name__ == "__main__":
    import asyncio
    exit(asyncio.run(main()))