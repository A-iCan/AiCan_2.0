from typing import TypedDict
from langgraph.graph import StateGraph

class AgentState(TypedDict):
    goal: str
    plan: str
    observation: str
    done: bool

def plan_node(state: AgentState) -> AgentState:
    state["plan"] = f"Plan for: {state['goal']}"
    return state

def act_node(state: AgentState) -> AgentState:
    state["observation"] = "Acted via tool (placeholder)"
    return state

def reflect_node(state: AgentState) -> AgentState:
    state["done"] = True
    return state

def build_graph():
    g = StateGraph(AgentState)
    g.add_node("plan", plan_node)
    g.add_node("act", act_node)
    g.add_node("reflect", reflect_node)
    g.set_entry_point("plan")
    g.add_edge("plan", "act")
    g.add_edge("act", "reflect")
    return g.compile()

