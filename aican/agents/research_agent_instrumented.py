"""
Instrumented Research Agent - Example Implementation
CU1 Phase 2 Task: R1.1 - Agent Instrumentation

This is a reference implementation showing how to add Prometheus metrics
to any existing agent using the PrometheusMetricsMixin.

Key Features:
- Non-breaking: Inherits from existing ResearchAgent
- Minimal code: Just add mixin + init_metrics call
- Zero API changes: Existing code continues to work
- Automatic tracking: Uses @track_method decorator

Usage:
    # Replace:
    from aican.agents.specialized import ResearchAgent
    # With:
    from aican.agents.research_agent_instrumented import InstrumentedResearchAgent as ResearchAgent
"""

from typing import Any, Dict

from aican.agents.prometheus_mixin import PrometheusMetricsMixin, track_method
from aican.agents.specialized import ResearchAgent
from aican.state.models import AiCanAgentState

# Import integration bridge to use exporter's registry
try:
    from aican.agents.prometheus_integration import use_exporter_metrics
    INTEGRATION_AVAILABLE = True
except ImportError:
    INTEGRATION_AVAILABLE = False


class InstrumentedResearchAgent(PrometheusMetricsMixin, ResearchAgent):
    """
    Research Agent with Prometheus metrics.
    
    Emits:
    - research_agent_execution_seconds: Task execution time
    - research_agent_tasks_total{status}: Task completion count
    - research_agent_errors_total{error_type}: Error count
    - research_agent_active_tasks: Currently executing tasks
    - research_agent_tokens_total{token_type}: Token usage
    
    Metrics are exported via the shared exporter at http://localhost:9104/metrics
    """
    
    def __init__(self, agent_id: str = "research_agent", llm_model=None, use_shared_registry: bool = True):
        # Initialize parent classes
        ResearchAgent.__init__(self, agent_id=agent_id, llm_model=llm_model)
        
        # Initialize Prometheus metrics
        self.init_metrics(agent_name="research_agent")
        
        # Integrate with exporter's shared registry if requested
        if use_shared_registry and INTEGRATION_AVAILABLE:
            success = use_exporter_metrics(self)
            if not success:
                print(f"⚠️  Could not integrate with exporter, using own registry")
    
    @track_method
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """
        Execute research task with automatic metrics tracking.
        
        The @track_method decorator automatically:
        - Records execution time
        - Counts successful completions
        - Tracks errors
        - Updates active task gauge
        """
        # Call parent implementation (all existing logic)
        result = await super().execute(state)
        
        # Optionally track tokens if LLM was used
        if "token_usage" in result:
            self.track_tokens(
                input_tokens=result["token_usage"].get("input", 0),
                output_tokens=result["token_usage"].get("output", 0)
            )
        
        return result


# Example: Create factory function for easy switching
def create_research_agent(agent_id: str = "research_agent", llm_model=None, instrumented: bool = True):
    """
    Factory function to create research agent (instrumented or vanilla).
    
    Args:
        agent_id: Unique agent identifier
        llm_model: LLM model to use
        instrumented: If True, returns instrumented version with metrics
    
    Returns:
        ResearchAgent or InstrumentedResearchAgent
    """
    if instrumented:
        return InstrumentedResearchAgent(agent_id=agent_id, llm_model=llm_model)
    else:
        return ResearchAgent(agent_id=agent_id, llm_model=llm_model)

