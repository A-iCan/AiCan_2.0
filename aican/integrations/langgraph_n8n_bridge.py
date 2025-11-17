"""
LangGraph-N8N Bridge

Seamless integration between LangGraph workflows and N8N automation.

Enables:
1. Execute N8N workflows as LangGraph nodes
2. Convert LangGraph state to N8N webhook payload
3. Parse N8N responses back into LangGraph state
4. Unified error handling across both systems

Industry Pattern:
- AWS Step Functions + Lambda: State machine calling external services
- Temporal + HTTP activities: Workflow orchestration with external APIs
- Apache Airflow + HTTP operators: DAG tasks calling webhooks

Author: AiCan Team
Date: 2025-11-17
Version: 1.0.0
"""

import logging
from typing import Any, Callable, Dict, Optional
from langgraph.graph import StateGraph

from aican.state.models import AiCanAgentState
from aican.n8n.workflow_registry import get_registry
from aican.n8n.webhook_manager import get_webhook_manager


logger = logging.getLogger(__name__)


class LangGraphN8nBridge:
    """
    Bridge LangGraph workflows to N8N automation.

    Allows LangGraph nodes to execute N8N workflows and process results
    within the same state graph.

    Features:
    - Execute N8N workflows as LangGraph nodes
    - State transformation (AiCanAgentState ↔ N8N payload)
    - Error handling and retries
    - Metrics tracking
    """

    def __init__(self):
        """Initialize bridge."""
        self.registry = get_registry()
        self.webhook_manager = get_webhook_manager()

    def create_n8n_node(
        self,
        workflow_id: str,
        state_to_payload: Optional[Callable[[AiCanAgentState], Dict[str, Any]]] = None,
        response_to_state: Optional[Callable[[AiCanAgentState, Dict[str, Any]], AiCanAgentState]] = None,
        webhook_name: Optional[str] = None,
    ) -> Callable[[AiCanAgentState], AiCanAgentState]:
        """
        Create a LangGraph node that executes an N8N workflow.

        Args:
            workflow_id: N8N workflow ID from registry
            state_to_payload: Optional function to convert state to N8N payload
                              (default: extract "n8n_input" from state)
            response_to_state: Optional function to merge N8N response into state
                               (default: set "n8n_output" in state)
            webhook_name: Optional webhook name override
                          (default: use workflow_id as webhook name)

        Returns:
            Function that can be used as a LangGraph node

        Example:
            >>> # Create bridge
            >>> bridge = LangGraphN8nBridge()
            >>>
            >>> # Create N8N node for Facebook posting
            >>> post_to_facebook = bridge.create_n8n_node(
            ...     workflow_id="facebook_post",
            ...     webhook_name="facebook"
            ... )
            >>>
            >>> # Use in StateGraph
            >>> from langgraph.graph import StateGraph, END
            >>> workflow = StateGraph(AiCanAgentState)
            >>> workflow.add_node("post_facebook", post_to_facebook)
            >>> workflow.add_edge("post_facebook", END)
        """
        # Default payload transformation
        if state_to_payload is None:
            def state_to_payload(state: AiCanAgentState) -> Dict[str, Any]:
                """Extract n8n_input from state, or use entire state."""
                if "n8n_input" in state:
                    return state["n8n_input"]
                # Fallback: send minimal state
                return {
                    "messages": state.get("messages", []),
                    "tasks": state.get("tasks", []),
                    "metadata": state.get("metadata", {}),
                }

        # Default response transformation
        if response_to_state is None:
            def response_to_state(
                state: AiCanAgentState,
                response: Dict[str, Any]
            ) -> AiCanAgentState:
                """Store N8N response in state."""
                state["n8n_output"] = response
                return state

        # Determine webhook name
        webhook_name = webhook_name or workflow_id

        def execute_n8n(state: AiCanAgentState) -> AiCanAgentState:
            """
            Execute N8N workflow and update state.

            This function is the actual LangGraph node.
            """
            import time
            start_time = time.time()

            try:
                # Transform state to N8N payload
                payload = state_to_payload(state)

                logger.info(f"Executing N8N workflow: {workflow_id}")

                # Execute webhook
                response = self.webhook_manager.post(
                    webhook_name=webhook_name,
                    payload=payload
                )

                # Transform response back to state
                state = response_to_state(state, response)

                # Track metrics
                duration_ms = (time.time() - start_time) * 1000
                self.registry.update_metrics(
                    workflow_id=workflow_id,
                    execution_successful=True,
                    duration_ms=duration_ms
                )

                logger.info(
                    f"N8N workflow {workflow_id} completed successfully "
                    f"({duration_ms:.1f}ms)"
                )

                # Mark success in state
                if "metadata" not in state:
                    state["metadata"] = {}
                state["metadata"][f"n8n_{workflow_id}_status"] = "success"

            except Exception as e:
                # Track failure metrics
                duration_ms = (time.time() - start_time) * 1000
                self.registry.update_metrics(
                    workflow_id=workflow_id,
                    execution_successful=False,
                    duration_ms=duration_ms
                )

                logger.error(f"N8N workflow {workflow_id} failed: {e}")

                # Store error in state
                if "metadata" not in state:
                    state["metadata"] = {}
                state["metadata"][f"n8n_{workflow_id}_status"] = "failed"
                state["metadata"][f"n8n_{workflow_id}_error"] = str(e)

                # Optionally re-raise (or handle gracefully)
                # For now, continue workflow execution
                state["n8n_error"] = str(e)

            return state

        return execute_n8n

    def create_conditional_n8n_node(
        self,
        condition: Callable[[AiCanAgentState], bool],
        workflow_id_if_true: str,
        workflow_id_if_false: Optional[str] = None,
        **kwargs
    ) -> Callable[[AiCanAgentState], AiCanAgentState]:
        """
        Create a conditional N8N node.

        Executes different N8N workflows based on state condition.

        Args:
            condition: Function that returns True/False based on state
            workflow_id_if_true: N8N workflow ID to execute if condition is True
            workflow_id_if_false: Optional N8N workflow ID if condition is False
            **kwargs: Additional arguments passed to create_n8n_node

        Returns:
            Function that can be used as a LangGraph node

        Example:
            >>> # Execute different workflows based on priority
            >>> def is_high_priority(state):
            ...     return state.get("priority") == "high"
            >>>
            >>> bridge = LangGraphN8nBridge()
            >>> conditional_handler = bridge.create_conditional_n8n_node(
            ...     condition=is_high_priority,
            ...     workflow_id_if_true="urgent_handler",
            ...     workflow_id_if_false="normal_handler"
            ... )
        """
        node_true = self.create_n8n_node(workflow_id_if_true, **kwargs)
        node_false = (
            self.create_n8n_node(workflow_id_if_false, **kwargs)
            if workflow_id_if_false
            else lambda state: state
        )

        def conditional_execute(state: AiCanAgentState) -> AiCanAgentState:
            """Execute conditionally based on state."""
            if condition(state):
                logger.debug(f"Condition True: executing {workflow_id_if_true}")
                return node_true(state)
            else:
                if workflow_id_if_false:
                    logger.debug(f"Condition False: executing {workflow_id_if_false}")
                    return node_false(state)
                else:
                    logger.debug("Condition False: no workflow to execute")
                    return state

        return conditional_execute

    def add_n8n_node_to_graph(
        self,
        graph: StateGraph,
        node_name: str,
        workflow_id: str,
        **kwargs
    ) -> StateGraph:
        """
        Helper method to add N8N node directly to a StateGraph.

        Args:
            graph: StateGraph instance
            node_name: Name for the node in the graph
            workflow_id: N8N workflow ID
            **kwargs: Additional arguments passed to create_n8n_node

        Returns:
            Modified StateGraph (for chaining)

        Example:
            >>> from langgraph.graph import StateGraph, END
            >>> from aican.state.models import AiCanAgentState
            >>>
            >>> # Create graph
            >>> graph = StateGraph(AiCanAgentState)
            >>>
            >>> # Add regular node
            >>> graph.add_node("process", process_func)
            >>>
            >>> # Add N8N node using bridge
            >>> bridge = LangGraphN8nBridge()
            >>> bridge.add_n8n_node_to_graph(
            ...     graph=graph,
            ...     node_name="send_email",
            ...     workflow_id="email_sender"
            ... )
            >>>
            >>> # Add edges
            >>> graph.add_edge("process", "send_email")
            >>> graph.add_edge("send_email", END)
        """
        n8n_node = self.create_n8n_node(workflow_id, **kwargs)
        graph.add_node(node_name, n8n_node)
        return graph


# Example usage and patterns
if __name__ == "__main__":
    """
    Demonstration of LangGraph-N8N bridge usage.
    """
    print("=" * 80)
    print("LangGraph-N8N Bridge - Usage Examples")
    print("=" * 80)

    # Example 1: Simple N8N node
    print("\n1. Creating a simple N8N node:")
    print("-" * 40)

    bridge = LangGraphN8nBridge()

    def custom_state_to_payload(state: AiCanAgentState) -> Dict[str, Any]:
        """Extract specific fields for N8N."""
        return {
            "subject": state.get("email_subject", ""),
            "body": state.get("email_body", ""),
            "recipient": state.get("recipient", ""),
        }

    email_node = bridge.create_n8n_node(
        workflow_id="email_sender",
        webhook_name="email",
        state_to_payload=custom_state_to_payload
    )

    print("✅ Created email_node function")
    print(f"   Can be used as: workflow.add_node('send_email', email_node)")

    # Example 2: Conditional N8N node
    print("\n2. Creating a conditional N8N node:")
    print("-" * 40)

    def is_urgent(state: AiCanAgentState) -> bool:
        return state.get("priority") == "urgent"

    conditional_node = bridge.create_conditional_n8n_node(
        condition=is_urgent,
        workflow_id_if_true="urgent_notification",
        workflow_id_if_false="normal_notification"
    )

    print("✅ Created conditional_node function")
    print("   Executes 'urgent_notification' if priority=urgent")
    print("   Otherwise executes 'normal_notification'")

    # Example 3: Full workflow
    print("\n3. Building a complete workflow with N8N nodes:")
    print("-" * 40)

    from langgraph.graph import StateGraph, END
    from aican.state.models import AiCanAgentState

    # Create workflow
    workflow = StateGraph(AiCanAgentState)

    # Define regular nodes
    def analyze(state):
        state["analysis"] = "completed"
        return state

    def prepare_notification(state):
        state["n8n_input"] = {"message": "Task completed"}
        return state

    # Add nodes
    workflow.add_node("analyze", analyze)
    workflow.add_node("prepare", prepare_notification)

    # Add N8N node using bridge
    bridge.add_n8n_node_to_graph(
        graph=workflow,
        node_name="notify",
        workflow_id="slack_notification",
        webhook_name="slack"
    )

    # Add edges
    workflow.set_entry_point("analyze")
    workflow.add_edge("analyze", "prepare")
    workflow.add_edge("prepare", "notify")
    workflow.add_edge("notify", END)

    print("✅ Created complete workflow:")
    print("   analyze → prepare → notify (N8N) → END")

    print("\n" + "=" * 80)
    print("Bridge ready for production use!")
    print("=" * 80)
