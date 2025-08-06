"""
Improved Workflow Executor following SOLID principles

This module provides a workflow executor that:
- Follows Single Responsibility Principle (only workflow execution)
- Uses Dependency Injection (DIP)
- Is extensible through strategies (OCP)
- Has clear contracts (LSP)
"""

import asyncio
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime
from uuid import uuid4

from aican.core.interfaces import (
    IWorkflowExecutor,
    IExecutionStrategy,
    IStrategySelector,
    IMetricsCollector,
    IEventBus,
    IValidator
)
from aican.core.base_components import BaseComponent


class WorkflowExecutor(BaseComponent, IWorkflowExecutor):
    """
    Workflow executor following SRP - only responsible for workflow execution orchestration
    
    Uses dependency injection for strategies, selectors, and other dependencies
    """

    def __init__(
        self,
        strategy_selector: IStrategySelector,
        metrics_collector: IMetricsCollector = None,
        event_bus: IEventBus = None,
        validator: IValidator = None
    ):
        super().__init__("workflow_executor")
        self.strategy_selector = strategy_selector
        self.metrics_collector = metrics_collector
        self.event_bus = event_bus
        self.validator = validator
        
        self._strategies: Dict[str, IExecutionStrategy] = {}
        self._execution_history: List[Dict[str, Any]] = []
        self._max_history_size = 1000

    async def _do_initialize(self) -> None:
        """Initialize workflow executor"""
        if self.event_bus:
            await self.event_bus.initialize()
        self.logger.info("Workflow executor initialized")

    async def execute_workflow(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a workflow using the best available strategy
        
        Args:
            workflow_config: Configuration containing steps and execution parameters
            
        Returns:
            Execution result with status and details
        """
        workflow_id = workflow_config.get("workflow_id", str(uuid4()))
        start_time = datetime.now()
        
        try:
            # Validate workflow config if validator is available
            if self.validator:
                validation_result = self.validator.validate(workflow_config)
                if not validation_result.get("valid", True):
                    return {
                        "workflow_id": workflow_id,
                        "status": "validation_failed",
                        "errors": validation_result.get("errors", []),
                        "execution_time": 0
                    }

            # Publish workflow start event
            if self.event_bus:
                await self.event_bus.publish("workflow_started", {
                    "workflow_id": workflow_id,
                    "config": workflow_config
                })

            # Record metrics
            if self.metrics_collector:
                self.metrics_collector.increment_counter("workflows_started")

            # Select execution strategy
            available_strategies = list(self._strategies.values())
            if not available_strategies:
                raise ValueError("No execution strategies available")

            strategy = self.strategy_selector.select_strategy(workflow_config, available_strategies)
            
            self.logger.info(f"Executing workflow {workflow_id} with strategy: {strategy.strategy_name}")

            # Execute workflow
            steps = workflow_config.get("steps", [])
            context = {
                "workflow_id": workflow_id,
                "start_time": start_time,
                **workflow_config.get("context", {})
            }

            result = await strategy.execute(steps, context)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Enhance result with execution metadata
            final_result = {
                "workflow_id": workflow_id,
                "execution_time": execution_time,
                **result
            }

            # Record execution in history
            self._add_to_history({
                "workflow_id": workflow_id,
                "strategy": strategy.strategy_name,
                "start_time": start_time,
                "execution_time": execution_time,
                "status": result.get("status", "unknown"),
                "steps_total": len(steps),
                "steps_completed": result.get("completed_steps", 0)
            })

            # Record metrics
            if self.metrics_collector:
                self.metrics_collector.increment_counter(
                    "workflows_completed",
                    {"status": result.get("status", "unknown")}
                )
                self.metrics_collector.record_duration(
                    "workflow_execution_time",
                    execution_time,
                    {"strategy": strategy.strategy_name}
                )

            # Publish workflow completion event
            if self.event_bus:
                await self.event_bus.publish("workflow_completed", {
                    "workflow_id": workflow_id,
                    "result": final_result
                })

            return final_result

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            
            self.logger.error(f"Workflow {workflow_id} execution failed: {e}")
            
            error_result = {
                "workflow_id": workflow_id,
                "status": "failed",
                "error": str(e),
                "execution_time": execution_time
            }

            # Record error metrics
            if self.metrics_collector:
                self.metrics_collector.increment_counter("workflows_failed")

            # Publish workflow error event
            if self.event_bus:
                await self.event_bus.publish("workflow_failed", {
                    "workflow_id": workflow_id,
                    "error": str(e),
                    "execution_time": execution_time
                })

            return error_result

    def add_strategy(self, strategy: IExecutionStrategy) -> None:
        """Add an execution strategy"""
        self._strategies[strategy.strategy_name] = strategy
        self.logger.info(f"Added execution strategy: {strategy.strategy_name}")

    def remove_strategy(self, strategy_name: str) -> None:
        """Remove an execution strategy"""
        if strategy_name in self._strategies:
            del self._strategies[strategy_name]
            self.logger.info(f"Removed execution strategy: {strategy_name}")

    def get_available_strategies(self) -> List[str]:
        """Get list of available strategy names"""
        return list(self._strategies.keys())

    def get_execution_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent execution history"""
        return self._execution_history[-limit:] if self._execution_history else []

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get workflow execution performance metrics"""
        if not self._execution_history:
            return {
                "total_executions": 0,
                "success_rate": 0.0,
                "average_execution_time": 0.0,
                "strategy_usage": {}
            }

        total_executions = len(self._execution_history)
        successful_executions = len([h for h in self._execution_history if h["status"] == "completed"])
        success_rate = successful_executions / total_executions if total_executions > 0 else 0.0
        
        total_time = sum(h["execution_time"] for h in self._execution_history)
        average_execution_time = total_time / total_executions if total_executions > 0 else 0.0

        # Strategy usage statistics
        strategy_usage = {}
        for history_item in self._execution_history:
            strategy = history_item["strategy"]
            if strategy not in strategy_usage:
                strategy_usage[strategy] = {"count": 0, "success_count": 0, "avg_time": 0.0}
            
            strategy_usage[strategy]["count"] += 1
            if history_item["status"] == "completed":
                strategy_usage[strategy]["success_count"] += 1

        # Calculate average times per strategy
        for strategy, stats in strategy_usage.items():
            strategy_items = [h for h in self._execution_history if h["strategy"] == strategy]
            if strategy_items:
                stats["avg_time"] = sum(h["execution_time"] for h in strategy_items) / len(strategy_items)

        return {
            "total_executions": total_executions,
            "success_rate": success_rate,
            "average_execution_time": average_execution_time,
            "strategy_usage": strategy_usage
        }

    def _add_to_history(self, execution_record: Dict[str, Any]) -> None:
        """Add execution record to history with size limit"""
        self._execution_history.append(execution_record)
        
        # Maintain history size limit
        if len(self._execution_history) > self._max_history_size:
            self._execution_history = self._execution_history[-self._max_history_size:]


class WorkflowValidator(IValidator):
    """Validator for workflow configurations following SRP"""

    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)

    def validate(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Validate workflow configuration"""
        errors = []
        warnings = []

        # Required fields validation
        if "steps" not in workflow_config:
            errors.append("Workflow must contain 'steps'")
        elif not isinstance(workflow_config["steps"], list):
            errors.append("'steps' must be a list")
        elif len(workflow_config["steps"]) == 0:
            errors.append("Workflow must contain at least one step")

        # Validate individual steps
        steps = workflow_config.get("steps", [])
        step_ids = set()
        
        for i, step in enumerate(steps):
            step_errors = self._validate_step(step, i, step_ids)
            errors.extend(step_errors)

        # Validate dependencies
        dependency_errors = self._validate_dependencies(steps)
        errors.extend(dependency_errors)

        # Performance warnings
        if len(steps) > 50:
            warnings.append("Large number of steps may impact performance")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }

    def is_valid(self, workflow_config: Dict[str, Any]) -> bool:
        """Check if workflow configuration is valid"""
        return self.validate(workflow_config)["valid"]

    def _validate_step(self, step: Dict[str, Any], index: int, step_ids: set) -> List[str]:
        """Validate individual step"""
        errors = []

        # Step ID validation
        step_id = step.get("id")
        if not step_id:
            errors.append(f"Step {index} missing required 'id' field")
        elif step_id in step_ids:
            errors.append(f"Duplicate step ID: {step_id}")
        else:
            step_ids.add(step_id)

        # Step type validation
        if "type" not in step:
            errors.append(f"Step {step_id or index} missing required 'type' field")

        # Timeout validation
        timeout = step.get("timeout")
        if timeout is not None and (not isinstance(timeout, (int, float)) or timeout <= 0):
            errors.append(f"Step {step_id or index} timeout must be a positive number")

        return errors

    def _validate_dependencies(self, steps: List[Dict[str, Any]]) -> List[str]:
        """Validate step dependencies"""
        errors = []
        step_ids = {step.get("id") for step in steps if step.get("id")}

        for step in steps:
            dependencies = step.get("dependencies", [])
            step_id = step.get("id", "unknown")
            
            for dep in dependencies:
                if dep not in step_ids:
                    errors.append(f"Step {step_id} has unknown dependency: {dep}")
                elif dep == step_id:
                    errors.append(f"Step {step_id} cannot depend on itself")

        # Check for circular dependencies (simplified check)
        if self._has_circular_dependencies(steps):
            errors.append("Circular dependencies detected in workflow")

        return errors

    def _has_circular_dependencies(self, steps: List[Dict[str, Any]]) -> bool:
        """Check for circular dependencies using DFS"""
        # Build dependency graph
        graph = {}
        for step in steps:
            step_id = step.get("id")
            if step_id:
                graph[step_id] = step.get("dependencies", [])

        # DFS to detect cycles
        def has_cycle(node: str, visited: set, rec_stack: set) -> bool:
            visited.add(node)
            rec_stack.add(node)

            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    if has_cycle(neighbor, visited, rec_stack):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.remove(node)
            return False

        visited = set()
        for node in graph:
            if node not in visited:
                if has_cycle(node, visited, set()):
                    return True

        return False


# Factory for creating workflow executors
class WorkflowExecutorFactory:
    """Factory for creating workflow executors with dependency injection"""

    @staticmethod
    def create_executor(
        strategy_selector: IStrategySelector,
        metrics_collector: IMetricsCollector = None,
        event_bus: IEventBus = None,
        validator: IValidator = None
    ) -> WorkflowExecutor:
        """Create a workflow executor with dependencies"""
        
        # Use default validator if none provided
        if validator is None:
            validator = WorkflowValidator()

        return WorkflowExecutor(
            strategy_selector=strategy_selector,
            metrics_collector=metrics_collector,
            event_bus=event_bus,
            validator=validator
        )

    @staticmethod
    def create_executor_with_strategies(
        strategy_selector: IStrategySelector,
        strategies: List[IExecutionStrategy],
        **kwargs
    ) -> WorkflowExecutor:
        """Create executor and add strategies"""
        executor = WorkflowExecutorFactory.create_executor(strategy_selector, **kwargs)
        
        for strategy in strategies:
            executor.add_strategy(strategy)
            
        return executor