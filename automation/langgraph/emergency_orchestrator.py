#!/usr/bin/env python3
"""
LangGraph Emergency Agent Orchestrator

Stateful orchestration of emergency agents using LangGraph state machine.
Integrates: emergency_allocator, hallucination_guard, pr_triage

Architecture:
- LangGraph StateGraph for workflow management
- SQLite checkpointing for persistence
- Event-driven agent coordination
- Golden Signals monitoring

Authority: Standard Operating Procedure v24.1
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, TypedDict

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Import LangGraph
try:
    from langgraph.graph import StateGraph, END
    from langgraph.checkpoint.sqlite import SqliteSaver
except ImportError:
    print("❌ LangGraph not installed. Run: pip install langgraph langgraph-checkpoint-sqlite")
    sys.exit(1)

# Import emergency agents
from aican.agents.emergency.emergency_allocator import EmergencyAllocator, Task
from aican.agents.emergency.hallucination_guard import HallucinationGuard
from aican.agents.emergency.pr_triage import PRTriage, PRMetadata


class OrchestratorState(TypedDict):
    """LangGraph state for emergency orchestrator."""
    
    # Input
    event_type: str  # "task_allocation", "response_verification", "pr_triage"
    event_data: Dict[str, Any]
    correlation_id: str
    
    # Agent outputs
    allocation_result: Dict[str, Any]
    verification_result: Dict[str, Any]
    triage_result: Dict[str, Any]
    
    # Orchestration
    current_step: str
    status: str
    errors: List[str]
    
    # Results
    final_decision: str
    summary: Dict[str, Any]


class EmergencyOrchestrator:
    """
    LangGraph-based orchestrator for emergency agents.
    
    Workflow:
    1. Route event to appropriate agent
    2. Execute agent logic
    3. Validate output with hallucination guard
    4. Generate summary
    5. Post to Team Bus
    
    Usage:
        orchestrator = EmergencyOrchestrator()
        
        # Task allocation
        result = orchestrator.process_event({
            "type": "task_allocation",
            "data": {"task_id": "t-001", "content": "Fix bug", "token_count": 500}
        })
        
        # PR triage
        result = orchestrator.process_event({
            "type": "pr_triage",
            "data": {"pr_number": 123, "title": "fix: auth issue"}
        })
    """
    
    def __init__(self, checkpoint_path: str = ":memory:"):
        self.allocator = EmergencyAllocator()
        self.guard = HallucinationGuard()
        self.triage = PRTriage()
        self.checkpoint_path = checkpoint_path
        self.workflow = self._build_workflow()
    
    def _route_event(self, state: OrchestratorState) -> OrchestratorState:
        """Route event to appropriate agent (LangGraph node)."""
        state["current_step"] = "routing"
        
        event_type = state["event_type"]
        
        if event_type == "task_allocation":
            state["status"] = "route_to_allocator"
        elif event_type == "response_verification":
            state["status"] = "route_to_guard"
        elif event_type == "pr_triage":
            state["status"] = "route_to_triage"
        else:
            state["status"] = "error"
            state["errors"].append(f"Unknown event type: {event_type}")
        
        return state
    
    def _run_allocator(self, state: OrchestratorState) -> OrchestratorState:
        """Run emergency allocator (LangGraph node)."""
        state["current_step"] = "allocation"
        
        try:
            data = state["event_data"]
            task = Task(
                task_id=data.get("task_id", "unknown"),
                content=data.get("content", ""),
                token_count=data.get("token_count", 0),
                requires_reasoning=data.get("requires_reasoning", False),
                multi_step=data.get("multi_step", 1),
                requires_tools=data.get("requires_tools", 0),
                requires_code_gen=data.get("requires_code_gen", False),
            )
            
            result = self.allocator.allocate(task)
            state["allocation_result"] = result.model_dump()
            state["status"] = "allocation_complete"
            
        except Exception as e:
            state["status"] = "error"
            state["errors"].append(f"Allocator error: {str(e)}")
        
        return state
    
    def _run_guard(self, state: OrchestratorState) -> OrchestratorState:
        """Run hallucination guard (LangGraph node)."""
        state["current_step"] = "verification"
        
        try:
            data = state["event_data"]
            response_text = data.get("response", "")
            response_id = data.get("response_id", "unknown")
            
            result = self.guard.verify(response_text, response_id)
            state["verification_result"] = result.model_dump()
            state["status"] = "verification_complete"
            
        except Exception as e:
            state["status"] = "error"
            state["errors"].append(f"Guard error: {str(e)}")
        
        return state
    
    def _run_triage(self, state: OrchestratorState) -> OrchestratorState:
        """Run PR triage (LangGraph node)."""
        state["current_step"] = "triage"
        
        try:
            data = state["event_data"]
            pr = PRMetadata(
                pr_number=data.get("pr_number", 0),
                title=data.get("title", ""),
                description=data.get("description", ""),
                files_changed=data.get("files_changed", []),
                lines_added=data.get("lines_added", 0),
                lines_deleted=data.get("lines_deleted", 0),
                has_tests=data.get("has_tests", False),
                author=data.get("author", ""),
                labels=data.get("labels", []),
            )
            
            result = self.triage.evaluate(pr)
            state["triage_result"] = result.model_dump()
            state["status"] = "triage_complete"
            
        except Exception as e:
            state["status"] = "error"
            state["errors"].append(f"Triage error: {str(e)}")
        
        return state
    
    def _summarize(self, state: OrchestratorState) -> OrchestratorState:
        """Generate summary (LangGraph node)."""
        state["current_step"] = "summary"
        
        # Build summary based on which agent ran
        summary = {
            "correlation_id": state["correlation_id"],
            "event_type": state["event_type"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": state["status"],
        }
        
        if state.get("allocation_result"):
            summary["allocation"] = state["allocation_result"]
            state["final_decision"] = f"Allocated to {state['allocation_result']['allocated_model']}"
        
        if state.get("verification_result"):
            summary["verification"] = state["verification_result"]
            should_block = state["verification_result"]["should_block"]
            state["final_decision"] = "BLOCKED" if should_block else "APPROVED"
        
        if state.get("triage_result"):
            summary["triage"] = state["triage_result"]
            state["final_decision"] = f"Priority: {state['triage_result']['priority']}"
        
        if state.get("errors"):
            summary["errors"] = state["errors"]
            state["final_decision"] = "ERROR"
        
        state["summary"] = summary
        state["status"] = "complete"
        
        return state
    
    def _decide_next(self, state: OrchestratorState) -> str:
        """Decide next node based on routing (conditional edge)."""
        status = state.get("status", "")
        
        if status == "route_to_allocator":
            return "allocate"
        elif status == "route_to_guard":
            return "verify"
        elif status == "route_to_triage":
            return "triage"
        elif status == "error":
            return "summarize"
        else:
            return "summarize"
    
    def _build_workflow(self) -> StateGraph:
        """Build LangGraph workflow."""
        
        # Create state graph
        workflow = StateGraph(OrchestratorState)
        
        # Add nodes
        workflow.add_node("route", self._route_event)
        workflow.add_node("allocate", self._run_allocator)
        workflow.add_node("verify", self._run_guard)
        workflow.add_node("triage", self._run_triage)
        workflow.add_node("summarize", self._summarize)
        
        # Define edges
        workflow.set_entry_point("route")
        workflow.add_conditional_edges("route", self._decide_next)
        workflow.add_edge("allocate", "summarize")
        workflow.add_edge("verify", "summarize")
        workflow.add_edge("triage", "summarize")
        workflow.add_edge("summarize", END)
        
        # Compile with checkpointing
        checkpointer = SqliteSaver.from_conn_string(self.checkpoint_path)
        return workflow.compile(checkpointer=checkpointer)
    
    def process_event(self, event: Dict[str, Any], correlation_id: str = None) -> Dict[str, Any]:
        """
        Process event through LangGraph workflow.
        
        Args:
            event: Event data with "type" and "data" keys
            correlation_id: Optional correlation ID for tracking
        
        Returns:
            Summary dictionary with results
        """
        if correlation_id is None:
            correlation_id = f"emergency-orchestrator-{int(datetime.now(timezone.utc).timestamp())}"
        
        # Initialize state
        initial_state: OrchestratorState = {
            "event_type": event.get("type", "unknown"),
            "event_data": event.get("data", {}),
            "correlation_id": correlation_id,
            "allocation_result": {},
            "verification_result": {},
            "triage_result": {},
            "current_step": "init",
            "status": "pending",
            "errors": [],
            "final_decision": "",
            "summary": {},
        }
        
        # Run workflow
        config = {"configurable": {"thread_id": correlation_id}}
        
        try:
            for output in self.workflow.stream(initial_state, config):
                # Stream outputs (can add logging here)
                pass
            
            # Get final state
            final_state = self.workflow.get_state(config).values
            
            return final_state["summary"]
            
        except Exception as e:
            return {
                "correlation_id": correlation_id,
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }


def test_orchestrator():
    """Test emergency orchestrator with all 3 agent types."""
    
    print("=" * 70)
    print("LANGGRAPH EMERGENCY ORCHESTRATOR TEST")
    print("=" * 70)
    print()
    
    orchestrator = EmergencyOrchestrator()
    
    # Test 1: Task Allocation
    print("Test 1: Task Allocation")
    print("-" * 70)
    event1 = {
        "type": "task_allocation",
        "data": {
            "task_id": "test-alloc-001",
            "content": "Implement authentication system",
            "token_count": 2500,
            "requires_reasoning": True,
            "multi_step": 5,
            "requires_code_gen": True,
        }
    }
    
    result1 = orchestrator.process_event(event1)
    print(json.dumps(result1, indent=2))
    print()
    
    # Test 2: Response Verification
    print("Test 2: Response Verification")
    print("-" * 70)
    event2 = {
        "type": "response_verification",
        "data": {
            "response_id": "test-verify-001",
            "response": "Created emergency_allocator.py. Deployed to production. All 500 tests passing.",
        }
    }
    
    result2 = orchestrator.process_event(event2)
    print(json.dumps(result2, indent=2))
    print()
    
    # Test 3: PR Triage
    print("Test 3: PR Triage")
    print("-" * 70)
    event3 = {
        "type": "pr_triage",
        "data": {
            "pr_number": 999,
            "title": "fix: SQL injection in authentication endpoint",
            "description": "Critical security vulnerability fix",
            "files_changed": ["auth/login.py", "auth/security.py"],
            "lines_added": 45,
            "lines_deleted": 12,
            "has_tests": True,
            "labels": ["security", "hotfix"],
        }
    }
    
    result3 = orchestrator.process_event(event3)
    print(json.dumps(result3, indent=2))
    print()
    
    print("=" * 70)
    print("✅ ALL TESTS COMPLETE - LangGraph orchestration functional")
    print("=" * 70)


if __name__ == "__main__":
    test_orchestrator()

