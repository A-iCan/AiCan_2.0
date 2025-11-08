#!/usr/bin/env python3
"""
LangGraph Conductor for BSX (Chinese Poker) flows
Stateful orchestration with subscription-first routing and graceful degradation

Architecture:
- LangGraph StateGraph for workflow management
- Subscription router integration (Gemini Deep Think, Jules, Claude Sonnet)
- Graceful degradation to heuristic-only when quota exhausted
- SQLite checkpointing for persistence

Authority: Standard Operating Procedure v24.1
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, TypedDict, Optional

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Import LangGraph
try:
    from langgraph.graph import StateGraph, END
    from langgraph.checkpoint.sqlite import SqliteSaver
except ImportError:
    print("❌ LangGraph not installed. Run: pip install langgraph langgraph-checkpoint-sqlite")
    sys.exit(1)

# Import subscription router
try:
    from aican.orchestration.central_router import CentralRouter
    from aican.services.quota_manager import Quota
except ImportError:
    print("⚠️ Subscription router not available, using fallback")
    CentralRouter = None
    Quota = None


class BSXState(TypedDict):
    """LangGraph state for BSX conductor."""
    
    # Input
    cards: List[str]  # 13 cards
    variant: str
    constraints: Dict[str, Any]
    opponent_prior_id: Optional[str]
    k: int
    
    # Node outputs
    plan_result: Dict[str, Any]
    candidates: List[Dict[str, Any]]
    evaluations: List[Dict[str, Any]]
    ranked_results: List[Dict[str, Any]]
    
    # Orchestration
    current_step: str
    status: str
    errors: List[str]
    degraded_mode: bool  # True if using heuristic-only fallback
    
    # Results
    final_response: Dict[str, Any]
    correlation_id: str


class BSXConductor:
    """
    LangGraph-based conductor for BSX arrangement flows.
    
    Workflow:
    1. Plan: Strategy via Gemini Deep Think (subscription)
    2. GenerateCandidates: Heuristic enumerator via Jules (subscription)
    3. EvaluateCandidates: Monte Carlo via Jules (subscription)
    4. RankAndExplain: Top-k with explanations via Claude Sonnet (fallback)
    
    Graceful degradation: Falls back to heuristic-only if quota exhausted.
    """
    
    def __init__(self, checkpoint_path: str = ":memory:"):
        self.router = CentralRouter() if CentralRouter else None
        self.quota = Quota() if Quota else None
        self.checkpoint_path = checkpoint_path
        self.workflow = self._build_workflow()
    
    def _plan(self, state: BSXState) -> BSXState:
        """Plan node: Strategy via Gemini Deep Think."""
        state["current_step"] = "plan"
        
        try:
            # Check quota before routing
            if self.quota and not self.quota.check("gemini_2_5_pro"):
                state["degraded_mode"] = True
                state["plan_result"] = {
                    "strategy": "heuristic_only",
                    "reason": "Quota exhausted, using heuristic fallback"
                }
                return state
            
            # Route to Gemini Deep Think (subscription)
            if self.router:
                route = self.router.route_task({
                    "type": "strategy_and_research",
                    "correlation_id": state["correlation_id"]
                })
                
                if route and route.get("service") == "gemini_api":
                    # Call Gemini Deep Think (simplified - would use actual API)
                    state["plan_result"] = {
                        "strategy": "monte_carlo_with_heuristics",
                        "heuristics_pack": ["two_pair_split", "flush_straight", "balanced"],
                        "rollout_samples": 10000,
                        "opponents": 2
                    }
                else:
                    state["degraded_mode"] = True
                    state["plan_result"] = {"strategy": "heuristic_only"}
            else:
                state["plan_result"] = {"strategy": "heuristic_only"}
                
        except Exception as e:
            state["errors"].append(f"Plan error: {str(e)}")
            state["degraded_mode"] = True
            state["plan_result"] = {"strategy": "heuristic_only"}
        
        return state
    
    def _generate_candidates(self, state: BSXState) -> BSXState:
        """GenerateCandidates node: Heuristic enumerator via Jules."""
        state["current_step"] = "generate"
        
        try:
            if state.get("degraded_mode"):
                # Use local heuristic generator (no Jules call)
                state["candidates"] = self._generate_heuristic_candidates(state)
            else:
                # Check Jules quota
                if self.quota and not self.quota.check("jules_tasks"):
                    state["degraded_mode"] = True
                    state["candidates"] = self._generate_heuristic_candidates(state)
                else:
                    # Call Jules (simplified - would use actual Jules API)
                    # For now, use heuristic generator
                    state["candidates"] = self._generate_heuristic_candidates(state)
            
        except Exception as e:
            state["errors"].append(f"Generate error: {str(e)}")
            state["candidates"] = []
        
        return state
    
    def _evaluate_candidates(self, state: BSXState) -> BSXState:
        """EvaluateCandidates node: Monte Carlo via Jules."""
        state["current_step"] = "evaluate"
        
        try:
            if state.get("degraded_mode"):
                # Skip Monte Carlo, use heuristic evaluation
                state["evaluations"] = self._evaluate_heuristic(state)
            else:
                # Check Jules quota
                if self.quota and not self.quota.check("jules_tasks"):
                    state["degraded_mode"] = True
                    state["evaluations"] = self._evaluate_heuristic(state)
                else:
                    # Call Jules for Monte Carlo (simplified)
                    state["evaluations"] = self._evaluate_monte_carlo(state)
            
        except Exception as e:
            state["errors"].append(f"Evaluate error: {str(e)}")
            state["evaluations"] = []
        
        return state
    
    def _rank_and_explain(self, state: BSXState) -> BSXState:
        """RankAndExplain node: Top-k with explanations via Claude Sonnet."""
        state["current_step"] = "rank"
        
        try:
            # Sort by EV descending
            sorted_evals = sorted(
                state["evaluations"],
                key=lambda x: x.get("ev_units", 0),
                reverse=True
            )
            
            # Take top-k
            top_k = sorted_evals[:state["k"]]
            
            # Add explanations (simplified - would use Claude Sonnet)
            state["ranked_results"] = [
                {
                    **eval_data,
                    "rationale": f"EV: {eval_data.get('ev_units', 0):.2f} units. "
                                f"Foul risk: {eval_data.get('foul_risk_pct', 0):.1f}%"
                }
                for eval_data in top_k
            ]
            
        except Exception as e:
            state["errors"].append(f"Rank error: {str(e)}")
            state["ranked_results"] = []
        
        return state
    
    def _build_response(self, state: BSXState) -> BSXState:
        """Build final response."""
        state["current_step"] = "response"
        
        degraded_banner = ""
        if state.get("degraded_mode"):
            degraded_banner = "⚠️ Running fast mode; confidence lower."
        
        state["final_response"] = {
            "candidates": state["ranked_results"],
            "telemetry": {
                "rollout_used": 10000 if not state.get("degraded_mode") else 0,
                "ms": 0,  # Would calculate actual latency
                "model": "heuristic_only" if state.get("degraded_mode") else "monte_carlo",
                "prior": state.get("opponent_prior_id"),
                "degraded_mode": state.get("degraded_mode", False),
                "banner": degraded_banner
            }
        }
        
        state["status"] = "complete"
        return state
    
    def _generate_heuristic_candidates(self, state: BSXState) -> List[Dict[str, Any]]:
        """Local heuristic candidate generator (fallback)."""
        # Simplified - would implement full heuristic logic
        return [
            {
                "hand": {
                    "front": state["cards"][:3],
                    "middle": state["cards"][3:8],
                    "back": state["cards"][8:13],
                    "is_foul": False,
                    "royalties": {"front": 0, "middle": 0, "back": 0, "total": 0},
                    "heuristics_used": ["balanced"]
                }
            }
        ]
    
    def _evaluate_heuristic(self, state: BSXState) -> List[Dict[str, Any]]:
        """Heuristic evaluation (fallback)."""
        return [
            {
                "hand": candidate["hand"],
                "ev_units": 0.0,
                "variance_units2": 0.0,
                "foul_risk_pct": 0.0,
                "ci90": [0.0, 0.0]
            }
            for candidate in state["candidates"]
        ]
    
    def _evaluate_monte_carlo(self, state: BSXState) -> List[Dict[str, Any]]:
        """Monte Carlo evaluation (full mode)."""
        # Simplified - would implement full Monte Carlo
        return [
            {
                "hand": candidate["hand"],
                "ev_units": 0.5,
                "variance_units2": 1.0,
                "foul_risk_pct": 0.0,
                "ci90": [0.0, 1.0]
            }
            for candidate in state["candidates"]
        ]
    
    def _build_workflow(self) -> StateGraph:
        """Build LangGraph workflow."""
        
        workflow = StateGraph(BSXState)
        
        # Add nodes
        workflow.add_node("plan", self._plan)
        workflow.add_node("generate", self._generate_candidates)
        workflow.add_node("evaluate", self._evaluate_candidates)
        workflow.add_node("rank", self._rank_and_explain)
        workflow.add_node("response", self._build_response)
        
        # Define edges
        workflow.set_entry_point("plan")
        workflow.add_edge("plan", "generate")
        workflow.add_edge("generate", "evaluate")
        workflow.add_edge("evaluate", "rank")
        workflow.add_edge("rank", "response")
        workflow.add_edge("response", END)
        
        # Compile with checkpointing
        checkpointer = SqliteSaver.from_conn_string(self.checkpoint_path)
        return workflow.compile(checkpointer=checkpointer)
    
    def process_request(
        self,
        cards: List[str],
        variant: str = "standard",
        constraints: Optional[Dict[str, Any]] = None,
        opponent_prior_id: Optional[str] = None,
        k: int = 5,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process BSX arrangement request through LangGraph workflow.
        
        Args:
            cards: List of 13 card strings
            variant: "standard" or "house"
            constraints: Optional constraints dict
            opponent_prior_id: Optional opponent profile ID
            k: Number of candidates to return
            correlation_id: Optional correlation ID for tracking
        
        Returns:
            Final response dictionary
        """
        if correlation_id is None:
            correlation_id = f"bsx-conductor-{int(datetime.now(timezone.utc).timestamp())}"
        
        # Initialize state
        initial_state: BSXState = {
            "cards": cards,
            "variant": variant,
            "constraints": constraints or {},
            "opponent_prior_id": opponent_prior_id,
            "k": k,
            "plan_result": {},
            "candidates": [],
            "evaluations": [],
            "ranked_results": [],
            "current_step": "init",
            "status": "pending",
            "errors": [],
            "degraded_mode": False,
            "final_response": {},
            "correlation_id": correlation_id
        }
        
        # Run workflow
        config = {"configurable": {"thread_id": correlation_id}}
        
        try:
            for output in self.workflow.stream(initial_state, config):
                # Stream outputs (can add logging here)
                pass
            
            # Get final state
            final_state = self.workflow.get_state(config).values
            
            return final_state["final_response"]
            
        except Exception as e:
            return {
                "error": str(e),
                "correlation_id": correlation_id,
                "status": "error",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }


def test_conductor():
    """Test BSX conductor with sample cards."""
    conductor = BSXConductor()
    
    cards = ["AS", "KD", "3H", "4C", "5S", "6D", "7H", "8C", "9S", "TD", "JH", "QC", "KS"]
    
    result = conductor.process_request(
        cards=cards,
        variant="standard",
        k=5
    )
    
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    test_conductor()

