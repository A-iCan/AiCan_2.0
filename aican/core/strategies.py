"""
Execution Strategies following SOLID principles

This module implements the Strategy pattern properly with:
- Open/Closed Principle: Strategies can be extended without modifying existing code
- Single Responsibility Principle: Each strategy handles one execution approach
- Liskov Substitution Principle: All strategies are interchangeable
"""

import asyncio
import logging
from abc import ABC
from typing import Any, Dict, List
from datetime import datetime

from aican.core.interfaces import IExecutionStrategy, IMetricsCollector
from aican.core.base_components import BaseComponent


class BaseExecutionStrategy(BaseComponent, IExecutionStrategy):
    """Base class for execution strategies following SRP"""

    def __init__(self, strategy_name: str, metrics_collector: IMetricsCollector = None):
        super().__init__(f"strategy_{strategy_name}")
        self._strategy_name = strategy_name
        self.metrics_collector = metrics_collector

    @property
    def strategy_name(self) -> str:
        return self._strategy_name

    async def execute(self, steps: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute steps using this strategy"""
        start_time = datetime.now()
        
        try:
            if self.metrics_collector:
                self.metrics_collector.increment_counter("strategy_executions", 
                                                       {"strategy": self.strategy_name})
            
            result = await self._execute_strategy(steps, context)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            if self.metrics_collector:
                self.metrics_collector.record_duration("strategy_execution_time", 
                                                     execution_time, 
                                                     {"strategy": self.strategy_name})
            
            return {
                **result,
                "strategy": self.strategy_name,
                "execution_time": execution_time
            }
            
        except Exception as e:
            if self.metrics_collector:
                self.metrics_collector.increment_counter("strategy_errors", 
                                                       {"strategy": self.strategy_name})
            raise

    async def _execute_strategy(self, steps: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Override this method to implement specific strategy logic"""
        raise NotImplementedError("Subclasses must implement _execute_strategy")

    def can_handle(self, workflow_config: Dict[str, Any]) -> bool:
        """Default implementation - can handle any workflow"""
        return True

    async def _execute_step(self, step: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single step with error handling and metrics"""
        step_id = step.get("id", f"step_{datetime.now().timestamp()}")
        step_type = step.get("type", "unknown")
        timeout = step.get("timeout", 30)
        
        self.logger.debug(f"Executing step {step_id}: {step_type}")
        
        try:
            # Check dependencies
            dependencies = step.get("dependencies", [])
            if dependencies:
                completed_steps = context.get("completed_steps", [])
                for dep in dependencies:
                    if dep not in completed_steps:
                        return {
                            "status": "blocked",
                            "step_id": step_id,
                            "step_type": step_type,
                            "reason": f"Dependency {dep} not completed"
                        }
            
            # Execute step with timeout
            result = await asyncio.wait_for(
                self._execute_step_logic(step, context), 
                timeout=timeout
            )
            
            return {
                "status": "completed",
                "step_id": step_id,
                "step_type": step_type,
                "result": result
            }
            
        except asyncio.TimeoutError:
            return {
                "status": "timeout",
                "step_id": step_id,
                "step_type": step_type,
                "timeout": timeout
            }
        except Exception as e:
            self.logger.error(f"Step {step_id} failed: {e}")
            return {
                "status": "failed",
                "step_id": step_id,
                "step_type": step_type,
                "error": str(e)
            }

    async def _execute_step_logic(self, step: Dict[str, Any], context: Dict[str, Any]) -> Any:
        """Core step execution logic - can be overridden for custom step handling"""
        step_type = step.get("type", "unknown")
        
        # Simulate different step types with realistic processing
        if step_type == "data_processing":
            await asyncio.sleep(0.1)
            return {"processed_items": 100, "output_file": "processed_data.json"}
        elif step_type == "analysis":
            await asyncio.sleep(0.05)
            return {"insights": ["insight1", "insight2"], "confidence": 0.85}
        elif step_type == "code_generation":
            await asyncio.sleep(0.2)
            return {"generated_files": ["main.py", "utils.py"], "lines_of_code": 250}
        elif step_type == "deployment":
            await asyncio.sleep(0.3)
            return {"deployment_url": "https://app.example.com", "status": "live"}
        else:
            await asyncio.sleep(0.01)
            return {"message": f"Executed {step_type} step"}


class SequentialStrategy(BaseExecutionStrategy):
    """Sequential execution strategy - executes steps one after another"""

    def __init__(self, metrics_collector: IMetricsCollector = None):
        super().__init__("sequential", metrics_collector)

    async def _execute_strategy(self, steps: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute steps sequentially"""
        results = []
        execution_context = {
            **context,
            "completed_steps": [],
            "results": {}
        }

        for i, step in enumerate(steps):
            step_result = await self._execute_step(step, execution_context)
            results.append(step_result)

            if step_result["status"] == "completed":
                execution_context["completed_steps"].append(step_result["step_id"])
                execution_context["results"][step_result["step_id"]] = step_result["result"]
            elif step_result["status"] in ["failed", "timeout"]:
                return {
                    "status": "failed",
                    "failed_step": i,
                    "step_results": results,
                    "total_steps": len(steps)
                }

        return {
            "status": "completed",
            "step_results": results,
            "total_steps": len(steps),
            "completed_steps": len([r for r in results if r["status"] == "completed"])
        }

    def can_handle(self, workflow_config: Dict[str, Any]) -> bool:
        """Sequential strategy can handle any workflow"""
        return True


class ParallelStrategy(BaseExecutionStrategy):
    """Parallel execution strategy - executes independent steps in parallel"""

    def __init__(self, max_concurrent: int = 5, metrics_collector: IMetricsCollector = None):
        super().__init__("parallel", metrics_collector)
        self.max_concurrent = max_concurrent

    async def _execute_strategy(self, steps: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute steps in parallel where possible"""
        # Separate independent and dependent steps
        independent_steps = []
        dependent_steps = []

        for step in steps:
            if step.get("dependencies"):
                dependent_steps.append(step)
            else:
                independent_steps.append(step)

        results = []
        execution_context = {
            **context,
            "completed_steps": [],
            "results": {}
        }

        # Execute independent steps in parallel
        if independent_steps:
            semaphore = asyncio.Semaphore(self.max_concurrent)

            async def execute_with_semaphore(step):
                async with semaphore:
                    return await self._execute_step(step, execution_context)

            parallel_results = await asyncio.gather(
                *[execute_with_semaphore(step) for step in independent_steps],
                return_exceptions=True
            )

            for result in parallel_results:
                if isinstance(result, Exception):
                    results.append({"status": "failed", "error": str(result)})
                else:
                    results.append(result)
                    if result["status"] == "completed":
                        execution_context["completed_steps"].append(result["step_id"])
                        execution_context["results"][result["step_id"]] = result["result"]

        # Execute dependent steps sequentially
        for step in dependent_steps:
            step_result = await self._execute_step(step, execution_context)
            results.append(step_result)

            if step_result["status"] == "completed":
                execution_context["completed_steps"].append(step_result["step_id"])
                execution_context["results"][step_result["step_id"]] = step_result["result"]

        successful_steps = len([r for r in results if r["status"] == "completed"])

        return {
            "status": "completed" if successful_steps == len(steps) else "partial",
            "step_results": results,
            "total_steps": len(steps),
            "completed_steps": successful_steps,
            "parallel_execution": True
        }

    def can_handle(self, workflow_config: Dict[str, Any]) -> bool:
        """Parallel strategy works best with multiple independent steps"""
        steps = workflow_config.get("steps", [])
        if len(steps) <= 1:
            return False
        
        # Check if there are independent steps that can run in parallel
        independent_count = len([s for s in steps if not s.get("dependencies")])
        return independent_count > 1


class ConditionalStrategy(BaseExecutionStrategy):
    """Conditional execution strategy - executes steps based on conditions"""

    def __init__(self, metrics_collector: IMetricsCollector = None):
        super().__init__("conditional", metrics_collector)

    async def _execute_strategy(self, steps: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute steps with conditional logic"""
        results = []
        execution_context = {
            **context,
            "completed_steps": [],
            "results": {}
        }

        for i, step in enumerate(steps):
            # Check conditions
            conditions = step.get("conditions", [])
            should_execute = True

            for condition in conditions:
                if not self._evaluate_condition(condition, execution_context):
                    should_execute = False
                    break

            if should_execute:
                step_result = await self._execute_step(step, execution_context)
                results.append(step_result)

                if step_result["status"] == "completed":
                    execution_context["completed_steps"].append(step_result["step_id"])
                    execution_context["results"][step_result["step_id"]] = step_result["result"]
            else:
                results.append({
                    "status": "skipped",
                    "step_id": step.get("id", f"step_{i}"),
                    "reason": "Conditions not met"
                })

        return {
            "status": "completed",
            "step_results": results,
            "total_steps": len(steps),
            "completed_steps": len([r for r in results if r["status"] == "completed"]),
            "executed_steps": len([r for r in results if r["status"] != "skipped"])
        }

    def _evaluate_condition(self, condition: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Evaluate a condition"""
        condition_type = condition.get("type", "step_completed")

        if condition_type == "step_completed":
            step_id = condition.get("step_id")
            return step_id in context.get("completed_steps", [])
        elif condition_type == "result_contains":
            step_id = condition.get("step_id")
            key = condition.get("key")
            value = condition.get("value")
            result = context.get("results", {}).get(step_id, {})
            return result.get(key) == value
        elif condition_type == "context_value":
            key = condition.get("key")
            expected_value = condition.get("value")
            return context.get(key) == expected_value
        else:
            return True  # Unknown condition types default to true

    def can_handle(self, workflow_config: Dict[str, Any]) -> bool:
        """Conditional strategy works with workflows that have conditional steps"""
        steps = workflow_config.get("steps", [])
        return any(step.get("conditions") for step in steps)


class PipelineStrategy(BaseExecutionStrategy):
    """Pipeline execution strategy - executes steps as a data pipeline"""

    def __init__(self, metrics_collector: IMetricsCollector = None):
        super().__init__("pipeline", metrics_collector)

    async def _execute_strategy(self, steps: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute steps as a pipeline with data flow"""
        results = []
        pipeline_data = context.get("initial_data", {})
        execution_context = {
            **context,
            "completed_steps": [],
            "results": {},
            "pipeline_data": pipeline_data
        }

        for i, step in enumerate(steps):
            # Pass pipeline data to step
            step_with_data = step.copy()
            step_with_data["input_data"] = execution_context["pipeline_data"]

            step_result = await self._execute_step(step_with_data, execution_context)
            results.append(step_result)

            if step_result["status"] == "completed":
                execution_context["completed_steps"].append(step_result["step_id"])
                execution_context["results"][step_result["step_id"]] = step_result["result"]

                # Update pipeline data for next step
                if "output_data" in step_result:
                    execution_context["pipeline_data"].update(step_result["output_data"])
                elif isinstance(step_result["result"], dict):
                    execution_context["pipeline_data"].update(step_result["result"])
            else:
                # Pipeline broken - stop execution
                break

        return {
            "status": "completed",
            "step_results": results,
            "total_steps": len(steps),
            "completed_steps": len([r for r in results if r["status"] == "completed"]),
            "final_pipeline_data": execution_context["pipeline_data"]
        }

    def can_handle(self, workflow_config: Dict[str, Any]) -> bool:
        """Pipeline strategy works with workflows that have data flow"""
        return workflow_config.get("execution_mode") == "pipeline" or \
               workflow_config.get("initial_data") is not None


class AdaptiveStrategy(BaseExecutionStrategy):
    """Adaptive execution strategy - selects best sub-strategy based on workflow characteristics"""

    def __init__(self, strategies: List[IExecutionStrategy], metrics_collector: IMetricsCollector = None):
        super().__init__("adaptive", metrics_collector)
        self.strategies = {s.strategy_name: s for s in strategies}

    async def _execute_strategy(self, steps: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute with adaptive strategy selection"""
        workflow_config = {"steps": steps, **context}
        selected_strategy = self._select_best_strategy(workflow_config)
        
        self.logger.info(f"Adaptive strategy selected: {selected_strategy.strategy_name}")
        
        # Execute with selected strategy
        result = await selected_strategy._execute_strategy(steps, context)
        result["adaptive_selection"] = selected_strategy.strategy_name
        
        return result

    def _select_best_strategy(self, workflow_config: Dict[str, Any]) -> IExecutionStrategy:
        """Select best strategy based on workflow characteristics"""
        steps = workflow_config.get("steps", [])
        total_steps = len(steps)
        has_dependencies = any(step.get("dependencies") for step in steps)
        has_conditions = any(step.get("conditions") for step in steps)
        is_pipeline = workflow_config.get("execution_mode") == "pipeline"
        
        # Strategy selection heuristics
        if is_pipeline and "pipeline" in self.strategies:
            return self.strategies["pipeline"]
        elif has_conditions and "conditional" in self.strategies:
            return self.strategies["conditional"]
        elif not has_dependencies and total_steps > 3 and "parallel" in self.strategies:
            return self.strategies["parallel"]
        elif "sequential" in self.strategies:
            return self.strategies["sequential"]
        else:
            # Fallback to first available strategy
            return list(self.strategies.values())[0]

    def can_handle(self, workflow_config: Dict[str, Any]) -> bool:
        """Adaptive strategy can handle any workflow if it has sub-strategies"""
        return len(self.strategies) > 0


# Factory for creating strategies
class StrategyFactory:
    """Factory for creating execution strategies following DIP"""

    @staticmethod
    def create_strategy(strategy_type: str, **kwargs) -> IExecutionStrategy:
        """Create a strategy of the specified type"""
        strategies = {
            "sequential": SequentialStrategy,
            "parallel": ParallelStrategy,
            "conditional": ConditionalStrategy,
            "pipeline": PipelineStrategy,
        }
        
        if strategy_type not in strategies:
            raise ValueError(f"Unknown strategy type: {strategy_type}")
        
        return strategies[strategy_type](**kwargs)

    @staticmethod
    def create_adaptive_strategy(**kwargs) -> AdaptiveStrategy:
        """Create an adaptive strategy with all available strategies"""
        base_strategies = [
            StrategyFactory.create_strategy("sequential", **kwargs),
            StrategyFactory.create_strategy("parallel", **kwargs),
            StrategyFactory.create_strategy("conditional", **kwargs),
            StrategyFactory.create_strategy("pipeline", **kwargs),
        ]
        
        return AdaptiveStrategy(base_strategies, **kwargs)

    @staticmethod
    def get_available_strategies() -> List[str]:
        """Get list of available strategy types"""
        return ["sequential", "parallel", "conditional", "pipeline", "adaptive"]