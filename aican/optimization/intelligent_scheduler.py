"""
Intelligent Workflow Scheduler for AiCan 2.0

This module provides advanced workflow scheduling with predictive scaling,
resource management, and intelligent load balancing.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for scheduling optimization operations.
"""

import asyncio
import json
import logging
import math
import random
import threading
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

import psutil


class SchedulingStrategy(Enum):
    """Workflow scheduling strategies"""

    FIFO = "first_in_first_out"
    PRIORITY = "priority_based"
    SHORTEST_JOB_FIRST = "shortest_job_first"
    FAIR_SHARE = "fair_share"
    INTELLIGENT = "intelligent"
    PREDICTIVE = "predictive"
    RESOURCE_AWARE = "resource_aware"


class ResourceType(Enum):
    """Resource types for scheduling decisions"""

    CPU = "cpu"
    MEMORY = "memory"
    NETWORK = "network"
    STORAGE = "storage"
    GPU = "gpu"


@dataclass
class WorkflowSchedulingRequest:
    """Workflow scheduling request with resource requirements"""

    workflow_id: str
    name: str
    priority: int = 5  # 1-10 scale
    estimated_duration: float = 60.0  # seconds
    resource_requirements: Dict[ResourceType, float] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    deadline: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 3
    submitted_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ResourceCapacity:
    """System resource capacity information"""

    cpu_cores: int
    memory_gb: float
    network_bandwidth_mbps: float
    storage_gb: float
    gpu_count: int = 0
    custom_resources: Dict[str, float] = field(default_factory=dict)


@dataclass
class ResourceUsage:
    """Current resource usage information"""

    cpu_usage: float  # 0.0 to 1.0
    memory_usage: float  # 0.0 to 1.0
    network_usage: float  # 0.0 to 1.0
    storage_usage: float  # 0.0 to 1.0
    gpu_usage: float = 0.0  # 0.0 to 1.0
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class SchedulingDecision:
    """Scheduling decision with resource allocation"""

    workflow_id: str
    scheduled_at: datetime
    estimated_start_time: datetime
    estimated_end_time: datetime
    allocated_resources: Dict[ResourceType, float]
    scheduling_score: float
    rationale: str
    worker_assignment: Optional[str] = None


class ResourceManager:
    """Advanced resource management with predictive allocation"""

    def __init__(self, capacity: ResourceCapacity):
        self.capacity = capacity
        self.current_usage = ResourceUsage(0.0, 0.0, 0.0, 0.0)
        self.usage_history = deque(maxlen=1000)
        self.allocation_map = defaultdict(dict)  # workflow_id -> resource allocations
        self._lock = threading.Lock()

        # Predictive parameters
        self.usage_prediction_window = 300  # 5 minutes
        self.resource_buffer = 0.1  # 10% safety buffer

    def update_usage(self, usage: ResourceUsage):
        """Update current resource usage"""
        with self._lock:
            self.current_usage = usage
            self.usage_history.append(usage)

    def allocate_resources(
        self, workflow_id: str, requirements: Dict[ResourceType, float]
    ) -> bool:
        """Allocate resources for a workflow"""
        with self._lock:
            # Check if resources are available
            if self._can_allocate(requirements):
                self.allocation_map[workflow_id] = requirements.copy()
                return True
            return False

    def deallocate_resources(self, workflow_id: str):
        """Deallocate resources for a completed workflow"""
        with self._lock:
            if workflow_id in self.allocation_map:
                del self.allocation_map[workflow_id]

    def _can_allocate(self, requirements: Dict[ResourceType, float]) -> bool:
        """Check if requested resources can be allocated"""
        # Calculate current allocated resources
        total_allocated = defaultdict(float)
        for allocations in self.allocation_map.values():
            for resource_type, amount in allocations.items():
                total_allocated[resource_type] += amount

        # Check each resource type
        for resource_type, requested in requirements.items():
            available = self._get_available_capacity(resource_type)
            if total_allocated[resource_type] + requested > available * (
                1 - self.resource_buffer
            ):
                return False

        return True

    def _get_available_capacity(self, resource_type: ResourceType) -> float:
        """Get available capacity for a resource type"""
        if resource_type == ResourceType.CPU:
            return self.capacity.cpu_cores
        elif resource_type == ResourceType.MEMORY:
            return self.capacity.memory_gb
        elif resource_type == ResourceType.NETWORK:
            return self.capacity.network_bandwidth_mbps
        elif resource_type == ResourceType.STORAGE:
            return self.capacity.storage_gb
        elif resource_type == ResourceType.GPU:
            return self.capacity.gpu_count
        else:
            return self.capacity.custom_resources.get(resource_type.value, 0.0)

    def get_utilization_metrics(self) -> Dict[str, Any]:
        """Get comprehensive utilization metrics"""
        with self._lock:
            total_allocated = defaultdict(float)
            for allocations in self.allocation_map.values():
                for resource_type, amount in allocations.items():
                    total_allocated[resource_type] += amount

            utilization = {}
            for resource_type in ResourceType:
                capacity = self._get_available_capacity(resource_type)
                if capacity > 0:
                    utilization[resource_type.value] = (
                        total_allocated[resource_type] / capacity
                    )
                else:
                    utilization[resource_type.value] = 0.0

            return {
                "utilization": utilization,
                "total_allocated": dict(total_allocated),
                "capacity": asdict(self.capacity),
                "active_workflows": len(self.allocation_map),
            }

    def predict_resource_availability(
        self, time_horizon: int = 300
    ) -> Dict[ResourceType, float]:
        """Predict resource availability in the near future"""
        if len(self.usage_history) < 10:
            # Not enough history for prediction
            return {rt: 0.5 for rt in ResourceType}

        # Simple linear trend prediction
        recent_history = list(self.usage_history)[-20:]
        predictions = {}

        for resource_type in ResourceType:
            if resource_type == ResourceType.CPU:
                values = [h.cpu_usage for h in recent_history]
            elif resource_type == ResourceType.MEMORY:
                values = [h.memory_usage for h in recent_history]
            elif resource_type == ResourceType.NETWORK:
                values = [h.network_usage for h in recent_history]
            elif resource_type == ResourceType.STORAGE:
                values = [h.storage_usage for h in recent_history]
            elif resource_type == ResourceType.GPU:
                values = [h.gpu_usage for h in recent_history]
            else:
                values = [0.5] * len(recent_history)  # Default for unknown resources

            # Calculate trend
            if len(values) >= 2:
                trend = (values[-1] - values[0]) / len(values)
                predicted_usage = values[-1] + trend * (
                    time_horizon / 60
                )  # Project forward
                predicted_availability = max(0.0, min(1.0, 1.0 - predicted_usage))
            else:
                predicted_availability = 0.5

            predictions[resource_type] = predicted_availability

        return predictions


class LoadBalancer:
    """Intelligent load balancer for distributing workflows across workers"""

    def __init__(self):
        self.workers = {}  # worker_id -> worker info
        self.worker_loads = defaultdict(float)
        self.assignment_history = deque(maxlen=1000)
        self._lock = threading.Lock()

    def register_worker(self, worker_id: str, capacity: ResourceCapacity):
        """Register a new worker"""
        with self._lock:
            self.workers[worker_id] = {
                "capacity": capacity,
                "active_workflows": set(),
                "total_load": 0.0,
                "last_assignment": None,
            }

    def unregister_worker(self, worker_id: str):
        """Unregister a worker"""
        with self._lock:
            if worker_id in self.workers:
                del self.workers[worker_id]
                if worker_id in self.worker_loads:
                    del self.worker_loads[worker_id]

    def assign_workflow(
        self, workflow_id: str, requirements: Dict[ResourceType, float]
    ) -> Optional[str]:
        """Assign workflow to the best available worker"""
        with self._lock:
            best_worker = None
            best_score = float("-inf")

            for worker_id, worker_info in self.workers.items():
                # Check if worker can handle the requirements
                if self._worker_can_handle(worker_id, requirements):
                    score = self._calculate_assignment_score(worker_id, requirements)
                    if score > best_score:
                        best_score = score
                        best_worker = worker_id

            if best_worker:
                # Update worker state
                self.workers[best_worker]["active_workflows"].add(workflow_id)
                self.workers[best_worker]["last_assignment"] = datetime.now()

                # Update load
                load_increase = sum(requirements.values()) / len(requirements)
                self.worker_loads[best_worker] += load_increase

                # Record assignment
                self.assignment_history.append(
                    {
                        "workflow_id": workflow_id,
                        "worker_id": best_worker,
                        "timestamp": datetime.now(),
                        "requirements": requirements.copy(),
                    }
                )

            return best_worker

    def release_workflow(self, workflow_id: str, worker_id: str):
        """Release workflow from worker"""
        with self._lock:
            if (
                worker_id in self.workers
                and workflow_id in self.workers[worker_id]["active_workflows"]
            ):
                self.workers[worker_id]["active_workflows"].remove(workflow_id)

                # Find and subtract load
                for assignment in reversed(self.assignment_history):
                    if (
                        assignment["workflow_id"] == workflow_id
                        and assignment["worker_id"] == worker_id
                    ):
                        load_decrease = sum(assignment["requirements"].values()) / len(
                            assignment["requirements"]
                        )
                        self.worker_loads[worker_id] = max(
                            0.0, self.worker_loads[worker_id] - load_decrease
                        )
                        break

    def _worker_can_handle(
        self, worker_id: str, requirements: Dict[ResourceType, float]
    ) -> bool:
        """Check if worker can handle the resource requirements"""
        worker_info = self.workers[worker_id]
        capacity = worker_info["capacity"]

        # Simple capacity check - could be made more sophisticated
        total_requirement = sum(requirements.values())
        return total_requirement <= 10.0  # Arbitrary threshold

    def _calculate_assignment_score(
        self, worker_id: str, requirements: Dict[ResourceType, float]
    ) -> float:
        """Calculate assignment score for a worker"""
        worker_info = self.workers[worker_id]

        # Factors for scoring
        load_factor = 1.0 - (
            self.worker_loads[worker_id] / 10.0
        )  # Prefer less loaded workers
        capacity_factor = 1.0  # Could factor in remaining capacity
        locality_factor = 1.0  # Could factor in data locality

        # Time since last assignment (load balancing)
        if worker_info["last_assignment"]:
            time_since_last = (
                datetime.now() - worker_info["last_assignment"]
            ).total_seconds()
            recency_factor = min(1.0, time_since_last / 60.0)  # Normalize to 1 minute
        else:
            recency_factor = 1.0

        return load_factor * capacity_factor * locality_factor * recency_factor

    def get_load_distribution(self) -> Dict[str, Any]:
        """Get current load distribution across workers"""
        with self._lock:
            return {
                "worker_loads": dict(self.worker_loads),
                "worker_workflows": {
                    worker_id: len(info["active_workflows"])
                    for worker_id, info in self.workers.items()
                },
                "total_workers": len(self.workers),
                "average_load": (
                    sum(self.worker_loads.values()) / len(self.workers)
                    if self.workers
                    else 0.0
                ),
            }


class IntelligentWorkflowScheduler:
    """Advanced workflow scheduler with predictive capabilities"""

    def __init__(
        self,
        capacity: ResourceCapacity,
        strategy: SchedulingStrategy = SchedulingStrategy.INTELLIGENT,
    ):
        self.capacity = capacity
        self.strategy = strategy
        self.resource_manager = ResourceManager(capacity)
        self.load_balancer = LoadBalancer()

        # Scheduling queues
        self.pending_queue = deque()
        self.running_workflows = {}
        self.completed_workflows = {}

        # Performance tracking
        self.scheduling_history = deque(maxlen=1000)
        self.performance_metrics = {
            "average_wait_time": 0.0,
            "average_execution_time": 0.0,
            "resource_utilization": 0.0,
            "scheduling_efficiency": 0.0,
        }

        # Predictive parameters
        self.learning_enabled = True
        self.prediction_accuracy = 0.8

        self._lock = threading.Lock()
        self._scheduler_active = False
        self._scheduler_thread = None

    def start(self):
        """Start the scheduler"""
        self._scheduler_active = True
        self._scheduler_thread = threading.Thread(
            target=self._scheduler_loop, daemon=True
        )
        self._scheduler_thread.start()
        logging.info("Intelligent Workflow Scheduler started")

    def stop(self):
        """Stop the scheduler"""
        self._scheduler_active = False
        if self._scheduler_thread:
            self._scheduler_thread.join(timeout=5.0)
        logging.info("Intelligent Workflow Scheduler stopped")

    def submit_workflow(self, request: WorkflowSchedulingRequest) -> bool:
        """Submit a workflow for scheduling"""
        with self._lock:
            self.pending_queue.append(request)
            logging.info(f"Workflow {request.workflow_id} submitted for scheduling")
            return True

    def _scheduler_loop(self):
        """Main scheduler loop"""
        while self._scheduler_active:
            try:
                self._process_scheduling_round()
                time.sleep(1.0)  # Schedule every second
            except Exception as e:
                logging.error(f"Scheduler loop error: {e}")
                time.sleep(5.0)

    def _process_scheduling_round(self):
        """Process one round of scheduling"""
        with self._lock:
            if not self.pending_queue:
                return

            # Get next workflow to schedule
            if self.strategy == SchedulingStrategy.PRIORITY:
                next_workflow = max(self.pending_queue, key=lambda w: w.priority)
                self.pending_queue.remove(next_workflow)
            elif self.strategy == SchedulingStrategy.SHORTEST_JOB_FIRST:
                next_workflow = min(
                    self.pending_queue, key=lambda w: w.estimated_duration
                )
                self.pending_queue.remove(next_workflow)
            elif self.strategy == SchedulingStrategy.INTELLIGENT:
                next_workflow = self._select_next_workflow_intelligent()
                if next_workflow:
                    self.pending_queue.remove(next_workflow)
            else:  # FIFO
                next_workflow = self.pending_queue.popleft()

            if not next_workflow:
                return

            # Make scheduling decision
            decision = self._make_scheduling_decision(next_workflow)

            if decision:
                # Execute scheduling decision
                self._execute_scheduling_decision(next_workflow, decision)
            else:
                # Put back in queue if can't schedule now
                self.pending_queue.appendleft(next_workflow)

    def _select_next_workflow_intelligent(self) -> Optional[WorkflowSchedulingRequest]:
        """Intelligently select next workflow to schedule"""
        if not self.pending_queue:
            return None

        best_workflow = None
        best_score = float("-inf")

        for workflow in self.pending_queue:
            score = self._calculate_scheduling_score(workflow)
            if score > best_score:
                best_score = score
                best_workflow = workflow

        return best_workflow

    def _calculate_scheduling_score(self, workflow: WorkflowSchedulingRequest) -> float:
        """Calculate scheduling score for a workflow"""
        # Scoring factors
        priority_score = workflow.priority / 10.0  # Normalize to 0-1

        # Urgency based on deadline
        if workflow.deadline:
            time_to_deadline = (workflow.deadline - datetime.now()).total_seconds()
            urgency_score = max(
                0.0, 1.0 - (time_to_deadline / 3600.0)
            )  # Normalize to 1 hour
        else:
            urgency_score = 0.0

        # Wait time factor
        wait_time = (datetime.now() - workflow.submitted_at).total_seconds()
        wait_score = min(1.0, wait_time / 300.0)  # Normalize to 5 minutes

        # Resource availability score
        predicted_availability = self.resource_manager.predict_resource_availability()
        resource_score = 1.0
        for resource_type, requirement in workflow.resource_requirements.items():
            if resource_type in predicted_availability:
                availability = predicted_availability[resource_type]
                if requirement > availability:
                    resource_score *= (
                        0.5  # Penalize if resources might not be available
                    )

        # Combine scores with weights
        total_score = (
            priority_score * 0.3
            + urgency_score * 0.3
            + wait_score * 0.2
            + resource_score * 0.2
        )

        return total_score

    def _make_scheduling_decision(
        self, workflow: WorkflowSchedulingRequest
    ) -> Optional[SchedulingDecision]:
        """Make scheduling decision for a workflow"""
        # Check resource availability
        if not self.resource_manager.allocate_resources(
            workflow.workflow_id, workflow.resource_requirements
        ):
            return None

        # Find best worker
        worker_id = self.load_balancer.assign_workflow(
            workflow.workflow_id, workflow.resource_requirements
        )
        if not worker_id:
            # Release allocated resources if no worker available
            self.resource_manager.deallocate_resources(workflow.workflow_id)
            return None

        # Create scheduling decision
        now = datetime.now()
        estimated_start = now + timedelta(
            seconds=random.uniform(0, 30)
        )  # Add some realistic delay
        estimated_end = estimated_start + timedelta(seconds=workflow.estimated_duration)

        return SchedulingDecision(
            workflow_id=workflow.workflow_id,
            scheduled_at=now,
            estimated_start_time=estimated_start,
            estimated_end_time=estimated_end,
            allocated_resources=workflow.resource_requirements.copy(),
            scheduling_score=self._calculate_scheduling_score(workflow),
            rationale=f"Scheduled using {self.strategy.value} strategy",
            worker_assignment=worker_id,
        )

    def _execute_scheduling_decision(
        self, workflow: WorkflowSchedulingRequest, decision: SchedulingDecision
    ):
        """Execute a scheduling decision"""
        # Move workflow to running state
        self.running_workflows[workflow.workflow_id] = {
            "request": workflow,
            "decision": decision,
            "started_at": datetime.now(),
        }

        # Record scheduling decision
        self.scheduling_history.append(
            {
                "workflow_id": workflow.workflow_id,
                "decision": decision,
                "queue_length": len(self.pending_queue),
                "timestamp": datetime.now(),
            }
        )

        logging.info(
            f"Workflow {workflow.workflow_id} scheduled on worker {decision.worker_assignment}"
        )

    def complete_workflow(
        self,
        workflow_id: str,
        success: bool = True,
        actual_duration: Optional[float] = None,
    ):
        """Mark a workflow as completed"""
        with self._lock:
            if workflow_id not in self.running_workflows:
                return

            workflow_info = self.running_workflows[workflow_id]
            workflow_request = workflow_info["request"]
            decision = workflow_info["decision"]

            # Calculate actual execution time
            if actual_duration is None:
                actual_duration = (
                    datetime.now() - workflow_info["started_at"]
                ).total_seconds()

            # Release resources
            self.resource_manager.deallocate_resources(workflow_id)
            if decision.worker_assignment:
                self.load_balancer.release_workflow(
                    workflow_id, decision.worker_assignment
                )

            # Move to completed
            self.completed_workflows[workflow_id] = {
                "request": workflow_request,
                "decision": decision,
                "started_at": workflow_info["started_at"],
                "completed_at": datetime.now(),
                "success": success,
                "actual_duration": actual_duration,
                "estimated_duration": workflow_request.estimated_duration,
                "accuracy_ratio": (
                    actual_duration / workflow_request.estimated_duration
                    if workflow_request.estimated_duration > 0
                    else 1.0
                ),
            }

            # Remove from running
            del self.running_workflows[workflow_id]

            # Update performance metrics
            self._update_performance_metrics()

            logging.info(
                f"Workflow {workflow_id} completed (success: {success}, duration: {actual_duration:.2f}s)"
            )

    def _update_performance_metrics(self):
        """Update performance metrics based on completed workflows"""
        if not self.completed_workflows:
            return

        completed = list(self.completed_workflows.values())

        # Calculate average wait time
        wait_times = []
        for workflow in completed:
            wait_time = (
                workflow["started_at"] - workflow["request"].submitted_at
            ).total_seconds()
            wait_times.append(wait_time)

        self.performance_metrics["average_wait_time"] = sum(wait_times) / len(
            wait_times
        )

        # Calculate average execution time
        execution_times = [w["actual_duration"] for w in completed]
        self.performance_metrics["average_execution_time"] = sum(execution_times) / len(
            execution_times
        )

        # Calculate scheduling efficiency (accuracy of estimates)
        accuracy_ratios = [w["accuracy_ratio"] for w in completed]
        efficiency = 1.0 - sum(abs(1.0 - ratio) for ratio in accuracy_ratios) / len(
            accuracy_ratios
        )
        self.performance_metrics["scheduling_efficiency"] = max(0.0, efficiency)

        # Update resource utilization
        utilization_metrics = self.resource_manager.get_utilization_metrics()
        avg_utilization = sum(utilization_metrics["utilization"].values()) / len(
            utilization_metrics["utilization"]
        )
        self.performance_metrics["resource_utilization"] = avg_utilization

    def get_scheduler_status(self) -> Dict[str, Any]:
        """Get comprehensive scheduler status"""
        with self._lock:
            return {
                "strategy": self.strategy.value,
                "queue_length": len(self.pending_queue),
                "running_workflows": len(self.running_workflows),
                "completed_workflows": len(self.completed_workflows),
                "performance_metrics": self.performance_metrics.copy(),
                "resource_utilization": self.resource_manager.get_utilization_metrics(),
                "load_distribution": self.load_balancer.get_load_distribution(),
                "scheduler_active": self._scheduler_active,
            }

    async def create_scheduling_config(self, templates: List[Any]) -> Dict[str, Any]:
        """Create scheduling configuration for workflow templates"""
        return {
            "scheduling_strategy": self.strategy.value,
            "resource_management": {
                "capacity": asdict(self.capacity),
                "allocation_strategy": "intelligent",
                "resource_buffer": self.resource_manager.resource_buffer,
                "prediction_enabled": True,
            },
            "load_balancing": {
                "enabled": True,
                "strategy": "least_loaded",
                "worker_selection": "score_based",
            },
            "performance_optimization": {
                "queue_optimization": True,
                "predictive_scheduling": True,
                "adaptive_parameters": True,
            },
            "monitoring": {
                "metrics_collection": True,
                "performance_tracking": True,
                "real_time_dashboards": True,
            },
        }


# Example usage and testing
async def demonstration():
    """Demonstrate intelligent scheduler capabilities"""
    # Create capacity definition
    capacity = ResourceCapacity(
        cpu_cores=8,
        memory_gb=32.0,
        network_bandwidth_mbps=1000.0,
        storage_gb=500.0,
        gpu_count=1,
    )

    # Create scheduler
    scheduler = IntelligentWorkflowScheduler(capacity, SchedulingStrategy.INTELLIGENT)

    # Register some workers
    scheduler.load_balancer.register_worker("worker_1", capacity)
    scheduler.load_balancer.register_worker("worker_2", capacity)

    # Start scheduler
    scheduler.start()

    try:
        # Submit some test workflows
        workflows = [
            WorkflowSchedulingRequest(
                workflow_id="test_1",
                name="High Priority Task",
                priority=9,
                estimated_duration=30.0,
                resource_requirements={ResourceType.CPU: 2.0, ResourceType.MEMORY: 4.0},
            ),
            WorkflowSchedulingRequest(
                workflow_id="test_2",
                name="Normal Task",
                priority=5,
                estimated_duration=60.0,
                resource_requirements={ResourceType.CPU: 1.0, ResourceType.MEMORY: 2.0},
            ),
            WorkflowSchedulingRequest(
                workflow_id="test_3",
                name="Quick Task",
                priority=7,
                estimated_duration=10.0,
                resource_requirements={ResourceType.CPU: 0.5, ResourceType.MEMORY: 1.0},
            ),
        ]

        print("🚀 Submitting workflows to intelligent scheduler...")
        for workflow in workflows:
            scheduler.submit_workflow(workflow)

        # Wait for scheduling
        await asyncio.sleep(5)

        # Get status
        status = scheduler.get_scheduler_status()
        print(f"📊 Scheduler Status:")
        print(f"  Queue Length: {status['queue_length']}")
        print(f"  Running Workflows: {status['running_workflows']}")
        print(
            f"  Average Wait Time: {status['performance_metrics']['average_wait_time']:.2f}s"
        )
        print(
            f"  Resource Utilization: {status['performance_metrics']['resource_utilization']:.1%}"
        )

        # Simulate workflow completions
        for workflow_id in ["test_1", "test_2", "test_3"]:
            if workflow_id in scheduler.running_workflows:
                scheduler.complete_workflow(workflow_id, success=True)

        # Final status
        final_status = scheduler.get_scheduler_status()
        print(f"✅ Final Status:")
        print(f"  Completed Workflows: {final_status['completed_workflows']}")
        print(
            f"  Scheduling Efficiency: {final_status['performance_metrics']['scheduling_efficiency']:.1%}"
        )

    finally:
        scheduler.stop()


if __name__ == "__main__":
    asyncio.run(demonstration())
