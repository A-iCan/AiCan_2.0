"""
Improved Orchestrator following SOLID principles

This module provides the main orchestrator that:
- Follows Single Responsibility Principle (only high-level orchestration)
- Uses Dependency Injection for all components
- Is extensible and maintainable
- Has clear separation of concerns
"""

import asyncio
import logging
from typing import Any, Dict, Optional
from datetime import datetime
from uuid import uuid4

from aican.core.interfaces import (
    IOrchestrator,
    IWorkflowExecutor,
    IAgentRegistry,
    ITaskManager,
    IStateManager,
    IMetricsCollector,
    IEventBus,
    IConfigProvider,
    IErrorHandler,
    ILifecycleManager
)
from aican.core.base_components import BaseComponent


class SOLIDOrchestrator(BaseComponent, IOrchestrator):
    """
    Main orchestrator following SOLID principles
    
    - SRP: Only responsible for high-level orchestration coordination
    - OCP: Extensible through dependency injection
    - LSP: Implements IOrchestrator contract properly
    - ISP: Uses focused interfaces
    - DIP: Depends on abstractions, not concretions
    """

    def __init__(
        self,
        workflow_executor: IWorkflowExecutor,
        agent_registry: IAgentRegistry,
        task_manager: ITaskManager,
        state_manager: IStateManager,
        config_provider: IConfigProvider,
        metrics_collector: IMetricsCollector = None,
        event_bus: IEventBus = None,
        error_handler: IErrorHandler = None,
        lifecycle_manager: ILifecycleManager = None
    ):
        super().__init__("solid_orchestrator")
        
        # Core dependencies injected through constructor (DIP)
        self.workflow_executor = workflow_executor
        self.agent_registry = agent_registry
        self.task_manager = task_manager
        self.state_manager = state_manager
        self.config_provider = config_provider
        
        # Optional dependencies
        self.metrics_collector = metrics_collector
        self.event_bus = event_bus
        self.error_handler = error_handler
        self.lifecycle_manager = lifecycle_manager
        
        # Internal state
        self._active_requests: Dict[str, Dict[str, Any]] = {}
        self._request_lock = asyncio.Lock()

    async def _do_initialize(self) -> None:
        """Initialize orchestrator and all dependencies"""
        
        # Initialize dependencies in order
        dependencies = [
            self.state_manager,
            self.agent_registry,
            self.task_manager,
            self.workflow_executor
        ]
        
        # Add optional dependencies
        if self.event_bus:
            dependencies.append(self.event_bus)
        if self.lifecycle_manager:
            dependencies.append(self.lifecycle_manager)
            
        for dependency in dependencies:
            if hasattr(dependency, 'initialize'):
                await dependency.initialize()
        
        self.logger.info("SOLID Orchestrator initialized with all dependencies")

    async def _do_shutdown(self) -> None:
        """Shutdown orchestrator and dependencies gracefully"""
        
        # Wait for active requests to complete or timeout
        await self._wait_for_active_requests(timeout=30.0)
        
        # Shutdown dependencies in reverse order
        dependencies = [self.workflow_executor, self.task_manager, self.agent_registry, self.state_manager]
        
        if self.event_bus:
            dependencies.append(self.event_bus)
        if self.lifecycle_manager:
            dependencies.append(self.lifecycle_manager)
            
        for dependency in reversed(dependencies):
            if hasattr(dependency, 'shutdown'):
                await dependency.shutdown()

    async def orchestrate(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main orchestration method - coordinates between components
        
        Args:
            request: Orchestration request containing type and parameters
            
        Returns:
            Orchestration result
        """
        request_id = request.get("request_id", str(uuid4()))
        request_type = request.get("type", "unknown")
        start_time = datetime.now()
        
        try:
            # Record request start
            await self._track_request_start(request_id, request)
            
            # Publish request start event
            if self.event_bus:
                await self.event_bus.publish("orchestration_started", {
                    "request_id": request_id,
                    "request_type": request_type,
                    "request": request
                })

            # Record metrics
            if self.metrics_collector:
                self.metrics_collector.increment_counter("orchestration_requests", 
                                                       {"type": request_type})

            # Route request based on type
            if request_type == "workflow":
                result = await self._handle_workflow_request(request_id, request)
            elif request_type == "task":
                result = await self._handle_task_request(request_id, request)
            elif request_type == "agent":
                result = await self._handle_agent_request(request_id, request)
            elif request_type == "state":
                result = await self._handle_state_request(request_id, request)
            else:
                result = await self._handle_unknown_request(request_id, request)

            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Enhance result with metadata
            final_result = {
                "request_id": request_id,
                "execution_time": execution_time,
                **result
            }

            # Record success metrics
            if self.metrics_collector:
                self.metrics_collector.increment_counter("orchestration_completed", 
                                                       {"type": request_type, "status": result.get("status", "unknown")})
                self.metrics_collector.record_duration("orchestration_time", execution_time, 
                                                     {"type": request_type})

            # Publish completion event
            if self.event_bus:
                await self.event_bus.publish("orchestration_completed", {
                    "request_id": request_id,
                    "result": final_result
                })

            return final_result

        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            
            self.logger.error(f"Orchestration request {request_id} failed: {e}")
            
            # Handle error through error handler if available
            error_result = {
                "request_id": request_id,
                "status": "error",
                "error": str(e),
                "execution_time": execution_time
            }
            
            if self.error_handler:
                error_context = {
                    "request_id": request_id,
                    "request_type": request_type,
                    "request": request
                }
                try:
                    error_result = await self.error_handler.handle_error(e, error_context)
                except Exception as handler_error:
                    self.logger.error(f"Error handler failed: {handler_error}")

            # Record error metrics
            if self.metrics_collector:
                self.metrics_collector.increment_counter("orchestration_errors", 
                                                       {"type": request_type})

            # Publish error event
            if self.event_bus:
                await self.event_bus.publish("orchestration_failed", {
                    "request_id": request_id,
                    "error": str(e),
                    "execution_time": execution_time
                })

            return error_result

        finally:
            # Clean up request tracking
            await self._track_request_end(request_id)

    async def _handle_workflow_request(self, request_id: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle workflow execution request"""
        workflow_config = request.get("workflow_config", {})
        workflow_config["request_id"] = request_id
        
        # Save request state
        await self.state_manager.save_state(f"request_{request_id}", request)
        
        self.logger.info(f"Executing workflow for request {request_id}")
        result = await self.workflow_executor.execute_workflow(workflow_config)
        
        return {
            "status": "completed",
            "type": "workflow",
            "workflow_result": result
        }

    async def _handle_task_request(self, request_id: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle task management request"""
        action = request.get("action", "create")
        task_data = request.get("task_data", {})
        
        if action == "create":
            task = await self.task_manager.create_task(task_data)
            return {
                "status": "completed",
                "type": "task",
                "action": "create",
                "task_id": task.task_id
            }
        elif action == "get":
            task_id = request.get("task_id")
            task = await self.task_manager.get_task(task_id)
            return {
                "status": "completed" if task else "not_found",
                "type": "task",
                "action": "get",
                "task": task.get_data() if task else None
            }
        elif action == "update":
            task_id = request.get("task_id")
            updates = request.get("updates", {})
            await self.task_manager.update_task(task_id, updates)
            return {
                "status": "completed",
                "type": "task",
                "action": "update",
                "task_id": task_id
            }
        elif action == "delete":
            task_id = request.get("task_id")
            await self.task_manager.delete_task(task_id)
            return {
                "status": "completed",
                "type": "task",
                "action": "delete",
                "task_id": task_id
            }
        else:
            return {
                "status": "error",
                "type": "task",
                "error": f"Unknown task action: {action}"
            }

    async def _handle_agent_request(self, request_id: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle agent-related request"""
        action = request.get("action", "process")
        agent_id = request.get("agent_id")
        
        if action == "process":
            agent = self.agent_registry.get_agent(agent_id)
            if not agent:
                return {
                    "status": "error",
                    "type": "agent",
                    "error": f"Agent {agent_id} not found"
                }
            
            task_data = request.get("task_data", {})
            result = await agent.process_task(task_data)
            
            return {
                "status": "completed",
                "type": "agent",
                "agent_id": agent_id,
                "result": result
            }
        elif action == "list":
            agent_type = request.get("agent_type")
            if agent_type:
                agents = self.agent_registry.get_agents_by_type(agent_type)
                agent_ids = [agent.agent_id for agent in agents]
            else:
                # This would require extending the interface
                agent_ids = []
            
            return {
                "status": "completed",
                "type": "agent",
                "action": "list",
                "agents": agent_ids
            }
        else:
            return {
                "status": "error",
                "type": "agent",
                "error": f"Unknown agent action: {action}"
            }

    async def _handle_state_request(self, request_id: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle state management request"""
        action = request.get("action", "save")
        state_id = request.get("state_id")
        
        if action == "save":
            state_data = request.get("state_data", {})
            await self.state_manager.save_state(state_id, state_data)
            return {
                "status": "completed",
                "type": "state",
                "action": "save",
                "state_id": state_id
            }
        elif action == "load":
            state_data = await self.state_manager.load_state(state_id)
            return {
                "status": "completed" if state_data else "not_found",
                "type": "state",
                "action": "load",
                "state_id": state_id,
                "state_data": state_data
            }
        elif action == "delete":
            await self.state_manager.delete_state(state_id)
            return {
                "status": "completed",
                "type": "state",
                "action": "delete",
                "state_id": state_id
            }
        else:
            return {
                "status": "error",
                "type": "state",
                "error": f"Unknown state action: {action}"
            }

    async def _handle_unknown_request(self, request_id: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle unknown request types"""
        return {
            "status": "error",
            "type": "unknown",
            "error": f"Unknown request type: {request.get('type', 'missing')}"
        }

    def register_workflow_executor(self, executor: IWorkflowExecutor) -> None:
        """Register a workflow executor (for runtime reconfiguration)"""
        self.workflow_executor = executor
        self.logger.info("Workflow executor updated")

    def register_agent_registry(self, registry: IAgentRegistry) -> None:
        """Register an agent registry (for runtime reconfiguration)"""
        self.agent_registry = registry
        self.logger.info("Agent registry updated")

    async def get_status(self) -> Dict[str, Any]:
        """Get comprehensive orchestrator status"""
        base_status = await super().get_health_status()
        
        # Get component statuses
        component_statuses = {}
        
        components = {
            "workflow_executor": self.workflow_executor,
            "agent_registry": self.agent_registry,
            "task_manager": self.task_manager,
            "state_manager": self.state_manager
        }
        
        for name, component in components.items():
            if hasattr(component, 'get_health_status'):
                component_statuses[name] = await component.get_health_status()
            else:
                component_statuses[name] = {"status": "unknown"}

        active_requests_count = len(self._active_requests)
        
        return {
            **base_status,
            "active_requests": active_requests_count,
            "components": component_statuses,
            "config": self.config_provider.get_all_config() if self.config_provider else {}
        }

    async def _track_request_start(self, request_id: str, request: Dict[str, Any]) -> None:
        """Track start of a request"""
        async with self._request_lock:
            self._active_requests[request_id] = {
                "start_time": datetime.now(),
                "request": request
            }

    async def _track_request_end(self, request_id: str) -> None:
        """Track end of a request"""
        async with self._request_lock:
            self._active_requests.pop(request_id, None)

    async def _wait_for_active_requests(self, timeout: float = 30.0) -> None:
        """Wait for active requests to complete with timeout"""
        start_time = datetime.now()
        
        while self._active_requests:
            if (datetime.now() - start_time).total_seconds() > timeout:
                self.logger.warning(f"Timeout waiting for {len(self._active_requests)} active requests")
                break
            
            await asyncio.sleep(0.1)


# Factory for creating orchestrators with all dependencies
class OrchestratorFactory:
    """Factory for creating orchestrators with proper dependency injection"""

    @staticmethod
    def create_orchestrator(
        workflow_executor: IWorkflowExecutor,
        agent_registry: IAgentRegistry,
        task_manager: ITaskManager,
        state_manager: IStateManager,
        config_provider: IConfigProvider,
        **optional_dependencies
    ) -> SOLIDOrchestrator:
        """Create an orchestrator with all required dependencies"""
        
        return SOLIDOrchestrator(
            workflow_executor=workflow_executor,
            agent_registry=agent_registry,
            task_manager=task_manager,
            state_manager=state_manager,
            config_provider=config_provider,
            **optional_dependencies
        )

    @staticmethod
    def create_with_defaults(config: Dict[str, Any] = None) -> SOLIDOrchestrator:
        """Create orchestrator with default implementations"""
        from aican.core.base_components import (
            InMemoryTaskManager,
            InMemoryStateManager,
            SimpleAgentRegistry,
            SimpleConfigProvider,
            SimpleEventBus,
            InMemoryMetricsCollector
        )
        from aican.core.workflow_executor import WorkflowExecutorFactory
        from aican.core.strategies import StrategyFactory
        
        # Create default components
        config_provider = SimpleConfigProvider(config or {})
        metrics_collector = InMemoryMetricsCollector()
        event_bus = SimpleEventBus()
        
        # Create strategy selector and workflow executor
        from aican.core.base_components import AdaptiveStrategySelector
        strategy_selector = AdaptiveStrategySelector(metrics_collector)
        
        # Create strategies
        strategies = [
            StrategyFactory.create_strategy("sequential", metrics_collector=metrics_collector),
            StrategyFactory.create_strategy("parallel", metrics_collector=metrics_collector),
            StrategyFactory.create_strategy("conditional", metrics_collector=metrics_collector),
            StrategyFactory.create_strategy("pipeline", metrics_collector=metrics_collector),
        ]
        
        workflow_executor = WorkflowExecutorFactory.create_executor_with_strategies(
            strategy_selector=strategy_selector,
            strategies=strategies,
            metrics_collector=metrics_collector,
            event_bus=event_bus
        )
        
        return OrchestratorFactory.create_orchestrator(
            workflow_executor=workflow_executor,
            agent_registry=SimpleAgentRegistry(),
            task_manager=InMemoryTaskManager(),
            state_manager=InMemoryStateManager(),
            config_provider=config_provider,
            metrics_collector=metrics_collector,
            event_bus=event_bus
        )