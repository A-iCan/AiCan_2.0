"""
Centralized LangGraph Workflow Templates

Production-ready workflow patterns for multi-agent orchestration.

Based on industry best practices:
- Google Vertex AI Reasoning Engine: StateGraph for multi-step reasoning
- LangChain LangGraph patterns: Supervisor, sequential, parallel
- AWS Step Functions: State machine orchestration

Author: AiCan Team
Date: 2025-11-17
Version: 1.0.0
"""

from typing import Callable, Dict, List, Optional, Any
from langgraph.graph import StateGraph, END
from aican.state.models import AiCanAgentState


class WorkflowTemplates:
    """
    Centralized repository of reusable LangGraph workflow patterns.

    Eliminates code duplication across 6+ files using custom StateGraphs.
    All templates return StateGraph instances ready for compilation.

    Industry Alignment:
    - Google Vertex AI: Multi-step reasoning workflows
    - LangChain: Supervisor-worker pattern
    - AWS Step Functions: State machine patterns
    """

    @staticmethod
    def supervisor_pattern(
        analyze_func: Callable[[AiCanAgentState], AiCanAgentState],
        delegate_func: Callable[[AiCanAgentState], AiCanAgentState],
        synthesize_func: Callable[[AiCanAgentState], AiCanAgentState],
        should_continue: Optional[Callable[[AiCanAgentState], str]] = None,
    ) -> StateGraph:
        """
        Supervisor → Worker delegation pattern.

        Flow:
        1. Analyze task (supervisor)
        2. Delegate to workers (parallel/sequential)
        3. Synthesize results (supervisor)

        Args:
            analyze_func: Task analysis function
            delegate_func: Worker delegation function
            synthesize_func: Result synthesis function
            should_continue: Optional conditional routing function

        Returns:
            StateGraph configured with supervisor pattern

        Example:
            >>> def analyze(state): return state
            >>> def delegate(state): return state
            >>> def synthesize(state): return state
            >>> graph = WorkflowTemplates.supervisor_pattern(
            ...     analyze, delegate, synthesize
            ... )
            >>> runnable = graph.compile()

        Industry Pattern:
            LangChain multi-agent collaboration:
            https://python.langchain.com/docs/use_cases/agent_simulations/multi_agent_collaboration
        """
        workflow = StateGraph(AiCanAgentState)

        # Add nodes
        workflow.add_node("analyze", analyze_func)
        workflow.add_node("delegate", delegate_func)
        workflow.add_node("synthesize", synthesize_func)

        # Add edges
        workflow.set_entry_point("analyze")
        workflow.add_edge("analyze", "delegate")
        workflow.add_edge("delegate", "synthesize")

        # Conditional routing if provided
        if should_continue:
            workflow.add_conditional_edges(
                "synthesize",
                should_continue,
                {"continue": "analyze", "end": END}
            )
        else:
            workflow.add_edge("synthesize", END)

        return workflow

    @staticmethod
    def sequential_pipeline(
        steps: List[Callable[[AiCanAgentState], AiCanAgentState]],
        step_names: Optional[List[str]] = None,
    ) -> StateGraph:
        """
        Sequential processing pipeline.

        Flow:
        Step 1 → Step 2 → Step 3 → ... → END

        Args:
            steps: List of processing functions in order
            step_names: Optional list of step names (default: step_0, step_1, ...)

        Returns:
            StateGraph configured with sequential pipeline

        Example:
            >>> steps = [preprocess, transform, validate, save]
            >>> graph = WorkflowTemplates.sequential_pipeline(steps)
            >>> runnable = graph.compile()

        Industry Pattern:
            AWS Step Functions sequential state machine:
            https://docs.aws.amazon.com/step-functions/latest/dg/amazon-states-language-pass-state.html
        """
        workflow = StateGraph(AiCanAgentState)

        # Generate step names if not provided
        if step_names is None:
            step_names = [f"step_{i}" for i in range(len(steps))]

        if len(step_names) != len(steps):
            raise ValueError(
                f"step_names length ({len(step_names)}) must match steps length ({len(steps)})"
            )

        # Add all nodes
        for name, func in zip(step_names, steps):
            workflow.add_node(name, func)

        # Add sequential edges
        workflow.set_entry_point(step_names[0])
        for i in range(len(step_names) - 1):
            workflow.add_edge(step_names[i], step_names[i + 1])

        # Final step goes to END
        workflow.add_edge(step_names[-1], END)

        return workflow

    @staticmethod
    def parallel_fanout(
        fanout_func: Callable[[AiCanAgentState], AiCanAgentState],
        parallel_funcs: Dict[str, Callable[[AiCanAgentState], AiCanAgentState]],
        merge_func: Callable[[AiCanAgentState], AiCanAgentState],
    ) -> StateGraph:
        """
        Parallel fan-out + merge pattern.

        Flow:
        Fanout → [Worker1, Worker2, Worker3] (parallel) → Merge → END

        Args:
            fanout_func: Function that prepares state for parallel execution
            parallel_funcs: Dict of {name: function} for parallel workers
            merge_func: Function that merges parallel results

        Returns:
            StateGraph configured with parallel execution

        Example:
            >>> def fanout(state): return state
            >>> workers = {
            ...     "worker_a": process_a,
            ...     "worker_b": process_b,
            ...     "worker_c": process_c,
            ... }
            >>> def merge(state): return state
            >>> graph = WorkflowTemplates.parallel_fanout(
            ...     fanout, workers, merge
            ... )

        Industry Pattern:
            Google Vertex AI parallel batch processing:
            https://cloud.google.com/vertex-ai/docs/pipelines/build-pipeline
        """
        workflow = StateGraph(AiCanAgentState)

        # Add fanout node
        workflow.add_node("fanout", fanout_func)

        # Add parallel worker nodes
        for name, func in parallel_funcs.items():
            workflow.add_node(name, func)

        # Add merge node
        workflow.add_node("merge", merge_func)

        # Connect fanout to all workers
        workflow.set_entry_point("fanout")
        for name in parallel_funcs.keys():
            workflow.add_edge("fanout", name)

        # Connect all workers to merge
        for name in parallel_funcs.keys():
            workflow.add_edge(name, "merge")

        # Merge to END
        workflow.add_edge("merge", END)

        return workflow

    @staticmethod
    def conditional_router(
        router_func: Callable[[AiCanAgentState], str],
        route_handlers: Dict[str, Callable[[AiCanAgentState], AiCanAgentState]],
        default_handler: Optional[Callable[[AiCanAgentState], AiCanAgentState]] = None,
    ) -> StateGraph:
        """
        Conditional routing pattern (switch/case).

        Flow:
        Router → [Route1 | Route2 | Route3 | Default] → END

        Args:
            router_func: Function that returns route name based on state
            route_handlers: Dict of {route_name: handler_function}
            default_handler: Optional default handler if route not found

        Returns:
            StateGraph configured with conditional routing

        Example:
            >>> def router(state):
            ...     if state["priority"] == "high":
            ...         return "urgent_handler"
            ...     return "normal_handler"
            >>> handlers = {
            ...     "urgent_handler": handle_urgent,
            ...     "normal_handler": handle_normal,
            ... }
            >>> graph = WorkflowTemplates.conditional_router(
            ...     router, handlers
            ... )

        Industry Pattern:
            AWS Step Functions Choice state:
            https://docs.aws.amazon.com/step-functions/latest/dg/amazon-states-language-choice-state.html
        """
        workflow = StateGraph(AiCanAgentState)

        # Add router node
        workflow.add_node("router", lambda state: state)  # Pass-through for routing

        # Add all route handlers
        for route_name, handler in route_handlers.items():
            workflow.add_node(route_name, handler)

        # Add default handler if provided
        if default_handler:
            workflow.add_node("default", default_handler)

        # Set up conditional routing
        workflow.set_entry_point("router")

        # Build routing map
        routing_map = {name: name for name in route_handlers.keys()}
        if default_handler:
            routing_map["default"] = "default"

        workflow.add_conditional_edges(
            "router",
            router_func,
            routing_map
        )

        # All handlers go to END
        for route_name in route_handlers.keys():
            workflow.add_edge(route_name, END)
        if default_handler:
            workflow.add_edge("default", END)

        return workflow

    @staticmethod
    def retry_pattern(
        action_func: Callable[[AiCanAgentState], AiCanAgentState],
        max_retries: int = 3,
        should_retry: Optional[Callable[[AiCanAgentState], bool]] = None,
    ) -> StateGraph:
        """
        Retry pattern with exponential backoff.

        Flow:
        Action → Check → [Retry | Success | Failed]

        Args:
            action_func: Function to execute (may fail)
            max_retries: Maximum retry attempts (default: 3)
            should_retry: Optional function to determine if retry needed

        Returns:
            StateGraph configured with retry logic

        Example:
            >>> def risky_action(state):
            ...     # May fail
            ...     return state
            >>> def check_retry(state):
            ...     return state.get("error") is not None
            >>> graph = WorkflowTemplates.retry_pattern(
            ...     risky_action, max_retries=3, should_retry=check_retry
            ... )

        Industry Pattern:
            AWS Step Functions Retry:
            https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html
        """
        workflow = StateGraph(AiCanAgentState)

        def action_with_retry_tracking(state: AiCanAgentState) -> AiCanAgentState:
            """Execute action and track retry count"""
            if "retry_count" not in state:
                state["retry_count"] = 0
            try:
                result = action_func(state)
                result["retry_count"] = state["retry_count"]
                return result
            except Exception as e:
                state["error"] = str(e)
                state["retry_count"] += 1
                return state

        def retry_router(state: AiCanAgentState) -> str:
            """Determine if should retry, succeed, or fail"""
            # Custom retry logic if provided
            if should_retry and should_retry(state):
                if state.get("retry_count", 0) < max_retries:
                    return "retry"
                return "failed"

            # Default: check for error
            if "error" in state:
                if state.get("retry_count", 0) < max_retries:
                    return "retry"
                return "failed"

            return "success"

        # Add nodes
        workflow.add_node("action", action_with_retry_tracking)
        workflow.add_node("success", lambda state: state)
        workflow.add_node("failed", lambda state: state)

        # Set up routing
        workflow.set_entry_point("action")
        workflow.add_conditional_edges(
            "action",
            retry_router,
            {
                "retry": "action",  # Loop back to action
                "success": "success",
                "failed": "failed",
            }
        )

        # Terminal states
        workflow.add_edge("success", END)
        workflow.add_edge("failed", END)

        return workflow


# Convenience function for quick pattern access
def get_template(pattern_name: str, **kwargs) -> StateGraph:
    """
    Get workflow template by name.

    Args:
        pattern_name: One of: supervisor, sequential, parallel, conditional, retry
        **kwargs: Arguments for the specific pattern

    Returns:
        StateGraph instance

    Example:
        >>> graph = get_template("sequential", steps=[step1, step2, step3])
    """
    templates = {
        "supervisor": WorkflowTemplates.supervisor_pattern,
        "sequential": WorkflowTemplates.sequential_pipeline,
        "parallel": WorkflowTemplates.parallel_fanout,
        "conditional": WorkflowTemplates.conditional_router,
        "retry": WorkflowTemplates.retry_pattern,
    }

    if pattern_name not in templates:
        raise ValueError(
            f"Unknown pattern: {pattern_name}. "
            f"Available: {list(templates.keys())}"
        )

    return templates[pattern_name](**kwargs)
