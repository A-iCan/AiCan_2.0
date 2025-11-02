import os, json, subprocess
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END

class TuState(BaseModel):
    goal: str
    plan: List[str] = Field(default_factory=list)
    step_idx: int = 0
    logs: List[str] = Field(default_factory=list)
    artifacts: Dict[str, Any] = Field(default_factory=dict)
    require_human_approval: bool = True
    status: Literal["planning","building","testing","securing","deploy_ready","deployed","failed"] = "planning"
    error: Optional[str] = None

def _append(s: TuState, msg: str) -> TuState:
    s.logs.append(msg); return s

def _sh(cmd: str) -> subprocess.CompletedProcess:
    return subprocess.run(["bash","-lc",cmd], capture_output=True, text=True, check=True)

def plan_node(state: TuState) -> TuState:
    # Simple planning without LLM for testing
    state.plan = ["Build", "Test", "Security scan", "Deploy"]
    state.status = "building"
    return _append(state, f"[plan] {json.dumps(state.plan)}")

def build_node(state: TuState) -> TuState:
    try:
        # Simplified build for testing
        state.artifacts["build_log"] = "Build simulation successful"
        state.status = "testing"
        return _append(state, "[build] ok")
    except Exception as e:
        state.status="failed"; state.error=str(e)
        return _append(state, f"[build] failed: {state.error}")

def test_node(state: TuState) -> TuState:
    try:
        state.artifacts["test_log"] = "Test simulation successful"
        state.status = "securing"
        return _append(state, "[test] ok")
    except Exception as e:
        state.status="failed"; state.error=str(e)
        return _append(state, f"[test] failed: {state.error}")

def security_node(state: TuState) -> TuState:
    state.status = "deploy_ready"
    return _append(state, "[security] baseline ok")

def deploy_node(state: TuState) -> TuState:
    try:
        state.artifacts["deploy_output"] = "Deploy simulation successful"
        state.status = "deployed"
        return _append(state, "[deploy] success")
    except Exception as e:
        state.status="failed"; state.error=str(e)
        return _append(state, f"[deploy] failed: {state.error}")

graph = StateGraph(TuState)
graph.add_node("plan", plan_node)
graph.add_node("build", build_node)
graph.add_node("test", test_node)
graph.add_node("security", security_node)
graph.add_node("deploy", deploy_node)
graph.set_entry_point("plan")
graph.add_edge("plan","build")
graph.add_edge("build","test")
graph.add_edge("test","security")
graph.add_edge("security","deploy")
graph.add_edge("deploy", END)

# Compile without checkpointer for simplicity
app = graph.compile()