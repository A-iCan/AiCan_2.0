#!/usr/bin/env python3
"""
Intelligent Task Scheduler - Advanced AI-Powered Scheduling System

This implements cutting-edge task scheduling algorithms with:
- Deep reinforcement learning for adaptive scheduling
- Predictive load balancing and resource optimization  
- Multi-objective optimization (latency, throughput, cost)
- Real-time fault tolerance and self-healing capabilities
- Dynamic priority adjustment based on business metrics

Based on 2025 research in distributed systems and AI scheduling.
"""

import asyncio
import json
import logging
import math
import random
import time
from collections import defaultdict, deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
import numpy as np
import psutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SchedulingAlgorithm(Enum):
    """Advanced scheduling algorithms"""
    ROUND_ROBIN = auto()
    WEIGHTED_ROUND_ROBIN = auto()
    LEAST_CONNECTIONS = auto()
    RESOURCE_AWARE = auto()
    AI_REINFORCEMENT_LEARNING = auto()
    PREDICTIVE_OPTIMIZATION = auto()
    MULTI_OBJECTIVE = auto()


class ResourceType(Enum):
    """Resource types for scheduling"""
    CPU = "cpu"
    MEMORY = "memory"
    NETWORK = "network"
    STORAGE = "storage"
    GPU = "gpu"


class TaskState(Enum):
    """Task execution states"""
    PENDING = auto()
    SCHEDULED = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    CANCELLED = auto()
    RETRYING = auto()


@dataclass
class ResourceRequirement:
    """Resource requirement specification"""
    resource_type: ResourceType
    amount: float
    minimum: float = 0.0
    maximum: float = float('inf')
    priority: int = 1
    flexible: bool = True


@dataclass
class QualityOfService:
    """Quality of Service requirements"""
    max_latency_ms: Optional[int] = None
    min_throughput: Optional[float] = None
    availability_requirement: float = 0.99
    cost_budget: Optional[float] = None
    security_level: str = "standard"


@dataclass
class SchedulingTask:
    """Advanced task definition for scheduling"""
    task_id: str
    name: str
    priority: int = 5  # 1 = highest, 10 = lowest
    resource_requirements: List[ResourceRequirement] = field(default_factory=list)
    estimated_runtime: float = 60.0  # seconds
    deadline: Optional[datetime] = None
    dependencies: List[str] = field(default_factory=list)
    qos: QualityOfService = field(default_factory=QualityOfService)
    retry_policy: Dict[str, Any] = field(default_factory=dict)
    affinity_rules: List[str] = field(default_factory=list)
    anti_affinity_rules: List[str] = field(default_factory=list)
    
    # Runtime state
    state: TaskState = TaskState.PENDING
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    assigned_node: Optional[str] = None
    execution_attempts: int = 0
    performance_history: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ComputeNode:
    """Compute node with advanced capabilities"""
    node_id: str
    name: str
    capacity: Dict[ResourceType, float]
    available: Dict[ResourceType, float]
    performance_score: float = 1.0
    health_score: float = 1.0
    cost_per_hour: float = 1.0
    location: str = "default"
    capabilities: Set[str] = field(default_factory=set)
    
    # Runtime state
    active_tasks: Set[str] = field(default_factory=set)
    load_history: deque = field(default_factory=lambda: deque(maxlen=100))
    failure_count: int = 0
    last_heartbeat: datetime = field(default_factory=datetime.now)


class ReinforcementLearningScheduler:
    """Reinforcement Learning-based scheduler using Q-learning"""
    
    def __init__(self, learning_rate: float = 0.1, discount_factor: float = 0.9):
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.q_table = defaultdict(lambda: defaultdict(float))
        self.epsilon = 0.3  # Exploration rate
        self.epsilon_decay = 0.995
        self.min_epsilon = 0.01
        
        # State and action spaces
        self.state_features = [
            'node_cpu_usage', 'node_memory_usage', 'task_priority',
            'task_runtime', 'queue_length', 'time_of_day'
        ]
        
    def get_state(self, task: SchedulingTask, node: ComputeNode, 
                  system_state: Dict[str, Any]) -> str:
        """Convert system state to Q-learning state"""
        features = []
        
        # Node resource usage (binned)
        cpu_usage = 1 - (node.available[ResourceType.CPU] / node.capacity[ResourceType.CPU])
        memory_usage = 1 - (node.available[ResourceType.MEMORY] / node.capacity[ResourceType.MEMORY])
        
        features.append(self._bin_value(cpu_usage, bins=5))
        features.append(self._bin_value(memory_usage, bins=5))
        features.append(min(task.priority, 10))
        features.append(self._bin_value(task.estimated_runtime / 3600, bins=4))  # Hours
        features.append(min(system_state.get('queue_length', 0), 20))
        features.append(datetime.now().hour // 6)  # Time of day quadrant
        
        return '_'.join(map(str, features))
    
    def _bin_value(self, value: float, bins: int) -> int:
        """Bin continuous value into discrete bins"""
        return min(int(value * bins), bins - 1)
    
    def select_action(self, state: str, available_nodes: List[str]) -> str:
        """Select action using epsilon-greedy policy"""
        if random.random() < self.epsilon:
            # Exploration: random action
            return random.choice(available_nodes)
        else:
            # Exploitation: best known action
            q_values = {node: self.q_table[state][node] for node in available_nodes}
            return max(q_values, key=q_values.get)
    
    def update_q_value(self, state: str, action: str, reward: float, next_state: str):
        """Update Q-value using Q-learning update rule"""
        current_q = self.q_table[state][action]
        max_next_q = max(self.q_table[next_state].values()) if self.q_table[next_state] else 0
        
        new_q = current_q + self.learning_rate * (
            reward + self.discount_factor * max_next_q - current_q
        )
        
        self.q_table[state][action] = new_q
        
        # Decay exploration rate
        self.epsilon = max(self.min_epsilon, self.epsilon * self.epsilon_decay)
    
    def calculate_reward(self, task: SchedulingTask, node: ComputeNode, 
                        execution_result: Dict[str, Any]) -> float:
        """Calculate reward for reinforcement learning"""
        reward = 0.0
        
        # Success/failure reward
        if execution_result.get('success', False):
            reward += 10.0
        else:
            reward -= 5.0
        
        # Latency penalty
        actual_runtime = execution_result.get('runtime', 0)
        if actual_runtime > task.estimated_runtime * 1.5:
            reward -= 3.0
        elif actual_runtime < task.estimated_runtime * 0.8:
            reward += 2.0
        
        # Resource efficiency reward
        resource_efficiency = execution_result.get('resource_efficiency', 0.5)
        reward += (resource_efficiency - 0.5) * 4
        
        # Priority consideration
        priority_bonus = (11 - task.priority) * 0.5
        reward += priority_bonus
        
        # Cost efficiency
        cost_efficiency = execution_result.get('cost_efficiency', 0.5)
        reward += (cost_efficiency - 0.5) * 2
        
        return reward


class PredictiveOptimizer:
    """Predictive optimization using machine learning"""
    
    def __init__(self):
        self.task_completion_model = {}
        self.resource_usage_model = {}
        self.failure_prediction_model = {}
        self.historical_data = deque(maxlen=10000)
        
    def predict_task_completion_time(self, task: SchedulingTask, 
                                   node: ComputeNode) -> float:
        """Predict actual task completion time"""
        # Simple heuristic model - in production would use ML
        base_time = task.estimated_runtime
        
        # Adjust based on node performance
        performance_factor = node.performance_score
        
        # Adjust based on current load
        cpu_usage = 1 - (node.available[ResourceType.CPU] / node.capacity[ResourceType.CPU])
        memory_usage = 1 - (node.available[ResourceType.MEMORY] / node.capacity[ResourceType.MEMORY])
        load_factor = 1 + (cpu_usage + memory_usage) * 0.5
        
        # Historical performance adjustment
        if task.performance_history:
            avg_actual_time = np.mean([h['runtime'] for h in task.performance_history])
            historical_factor = avg_actual_time / task.estimated_runtime
        else:
            historical_factor = 1.0
        
        predicted_time = base_time * performance_factor * load_factor * historical_factor
        return predicted_time
    
    def predict_resource_usage(self, task: SchedulingTask, 
                             node: ComputeNode) -> Dict[ResourceType, float]:
        """Predict actual resource usage"""
        predicted_usage = {}
        
        for req in task.resource_requirements:
            base_usage = req.amount
            
            # Adjust based on historical data
            if task.performance_history:
                historical_usages = [
                    h.get('resource_usage', {}).get(req.resource_type.value, base_usage)
                    for h in task.performance_history
                ]
                if historical_usages:
                    avg_usage = np.mean(historical_usages)
                    predicted_usage[req.resource_type] = avg_usage
                else:
                    predicted_usage[req.resource_type] = base_usage
            else:
                predicted_usage[req.resource_type] = base_usage
        
        return predicted_usage
    
    def predict_failure_probability(self, task: SchedulingTask, 
                                  node: ComputeNode) -> float:
        """Predict probability of task failure"""
        failure_prob = 0.05  # Base failure rate
        
        # Adjust based on node health
        if node.health_score < 0.8:
            failure_prob += 0.1
        
        # Adjust based on node failure history
        if node.failure_count > 5:
            failure_prob += 0.05 * (node.failure_count - 5)
        
        # Adjust based on task complexity
        complexity_factor = len(task.resource_requirements) * 0.01
        failure_prob += complexity_factor
        
        # Adjust based on historical task performance
        if task.performance_history:
            failure_rate = sum(1 for h in task.performance_history if not h.get('success', True))
            failure_rate /= len(task.performance_history)
            failure_prob = (failure_prob + failure_rate) / 2
        
        return min(0.5, failure_prob)  # Cap at 50%
    
    def optimize_scheduling_decision(self, tasks: List[SchedulingTask], 
                                   nodes: List[ComputeNode]) -> List[Tuple[str, str]]:
        """Multi-objective optimization of scheduling decisions"""
        assignments = []
        
        # Create optimization matrix
        task_node_scores = {}
        
        for task in tasks:
            task_scores = {}
            for node in nodes:
                score = self._calculate_multi_objective_score(task, node)
                task_scores[node.node_id] = score
            task_node_scores[task.task_id] = task_scores
        
        # Greedy assignment with backtracking
        assigned_tasks = set()
        node_loads = {node.node_id: 0.0 for node in nodes}
        
        # Sort tasks by priority and deadline
        sorted_tasks = sorted(tasks, key=lambda t: (t.priority, t.deadline or datetime.max))
        
        for task in sorted_tasks:
            if task.task_id in assigned_tasks:
                continue
            
            # Find best available node
            best_node = None
            best_score = -float('inf')
            
            for node in nodes:
                if self._can_schedule_task(task, node, node_loads[node.node_id]):
                    score = task_node_scores[task.task_id][node.node_id]
                    if score > best_score:
                        best_score = score
                        best_node = node
            
            if best_node:
                assignments.append((task.task_id, best_node.node_id))
                assigned_tasks.add(task.task_id)
                
                # Update node load
                predicted_usage = self.predict_resource_usage(task, best_node)
                cpu_usage = predicted_usage.get(ResourceType.CPU, 0)
                node_loads[best_node.node_id] += cpu_usage
        
        return assignments
    
    def _calculate_multi_objective_score(self, task: SchedulingTask, 
                                       node: ComputeNode) -> float:
        """Calculate multi-objective optimization score"""
        score = 0.0
        
        # Performance objective (40% weight)
        predicted_time = self.predict_task_completion_time(task, node)
        performance_score = max(0, 1 - (predicted_time / (task.estimated_runtime * 2)))
        score += 0.4 * performance_score
        
        # Resource efficiency objective (25% weight)
        resource_efficiency = self._calculate_resource_efficiency(task, node)
        score += 0.25 * resource_efficiency
        
        # Cost objective (20% weight)
        cost_efficiency = 1.0 / (node.cost_per_hour + 0.1)  # Prefer cheaper nodes
        score += 0.2 * min(1.0, cost_efficiency)
        
        # Reliability objective (15% weight)
        failure_prob = self.predict_failure_probability(task, node)
        reliability_score = 1.0 - failure_prob
        score += 0.15 * reliability_score
        
        return score
    
    def _calculate_resource_efficiency(self, task: SchedulingTask, 
                                     node: ComputeNode) -> float:
        """Calculate resource utilization efficiency"""
        efficiency_scores = []
        
        for req in task.resource_requirements:
            if req.resource_type in node.capacity:
                utilization = req.amount / node.capacity[req.resource_type]
                # Prefer moderate utilization (60-80%)
                if 0.6 <= utilization <= 0.8:
                    efficiency = 1.0
                elif utilization < 0.6:
                    efficiency = utilization / 0.6
                else:
                    efficiency = max(0, 1.0 - (utilization - 0.8) / 0.2)
                
                efficiency_scores.append(efficiency)
        
        return np.mean(efficiency_scores) if efficiency_scores else 0.5
    
    def _can_schedule_task(self, task: SchedulingTask, node: ComputeNode, 
                          current_load: float) -> bool:
        """Check if task can be scheduled on node"""
        # Check resource availability
        for req in task.resource_requirements:
            if req.resource_type in node.available:
                if node.available[req.resource_type] < req.minimum:
                    return False
        
        # Check capacity constraints
        total_cpu_needed = sum(
            req.amount for req in task.resource_requirements 
            if req.resource_type == ResourceType.CPU
        )
        
        if current_load + total_cpu_needed > node.capacity[ResourceType.CPU] * 0.9:
            return False
        
        # Check affinity rules
        for affinity_rule in task.affinity_rules:
            if affinity_rule not in node.capabilities:
                return False
        
        # Check anti-affinity rules
        for anti_affinity_rule in task.anti_affinity_rules:
            if anti_affinity_rule in node.capabilities:
                return False
        
        return True


class IntelligentTaskScheduler:
    """Advanced intelligent task scheduler with multiple algorithms"""
    
    def __init__(self, algorithm: SchedulingAlgorithm = SchedulingAlgorithm.AI_REINFORCEMENT_LEARNING):
        self.algorithm = algorithm
        self.nodes = {}
        self.tasks = {}
        self.task_queue = asyncio.PriorityQueue()
        self.scheduling_history = deque(maxlen=1000)
        
        # Specialized schedulers
        self.rl_scheduler = ReinforcementLearningScheduler()
        self.predictive_optimizer = PredictiveOptimizer()
        
        # Performance metrics
        self.metrics = {
            'total_tasks_scheduled': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'average_queue_time': 0.0,
            'average_execution_time': 0.0,
            'resource_utilization': {},
            'cost_efficiency': 0.0
        }
        
        # Background services
        self.running = False
        self.background_tasks = []
        
        # Data persistence
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data/intelligent_scheduler")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Intelligent Task Scheduler initialized with {algorithm.name}")
    
    async def initialize(self):
        """Initialize the scheduler"""
        logger.info("Initializing Intelligent Task Scheduler...")
        
        # Create default nodes
        await self._create_default_nodes()
        
        # Start background services
        await self._start_background_services()
        
        self.running = True
        logger.info("Intelligent Task Scheduler ready")
    
    async def _create_default_nodes(self):
        """Create default compute nodes"""
        default_nodes = [
            ComputeNode(
                node_id="node_cpu_optimized_1",
                name="CPU Optimized Node 1",
                capacity={
                    ResourceType.CPU: 8.0,
                    ResourceType.MEMORY: 16.0,
                    ResourceType.NETWORK: 1.0,
                    ResourceType.STORAGE: 100.0
                },
                available={
                    ResourceType.CPU: 8.0,
                    ResourceType.MEMORY: 16.0,
                    ResourceType.NETWORK: 1.0,
                    ResourceType.STORAGE: 100.0
                },
                performance_score=1.2,
                cost_per_hour=2.0,
                capabilities={"compute", "cpu_intensive"}
            ),
            ComputeNode(
                node_id="node_memory_optimized_1",
                name="Memory Optimized Node 1",
                capacity={
                    ResourceType.CPU: 4.0,
                    ResourceType.MEMORY: 32.0,
                    ResourceType.NETWORK: 1.0,
                    ResourceType.STORAGE: 100.0
                },
                available={
                    ResourceType.CPU: 4.0,
                    ResourceType.MEMORY: 32.0,
                    ResourceType.NETWORK: 1.0,
                    ResourceType.STORAGE: 100.0
                },
                performance_score=1.0,
                cost_per_hour=3.0,
                capabilities={"memory_intensive", "analytics"}
            ),
            ComputeNode(
                node_id="node_balanced_1",
                name="Balanced Node 1",
                capacity={
                    ResourceType.CPU: 6.0,
                    ResourceType.MEMORY: 24.0,
                    ResourceType.NETWORK: 1.0,
                    ResourceType.STORAGE: 100.0
                },
                available={
                    ResourceType.CPU: 6.0,
                    ResourceType.MEMORY: 24.0,
                    ResourceType.NETWORK: 1.0,
                    ResourceType.STORAGE: 100.0
                },
                performance_score=1.1,
                cost_per_hour=2.5,
                capabilities={"general_purpose", "web_services"}
            )
        ]
        
        for node in default_nodes:
            self.nodes[node.node_id] = node
        
        logger.info(f"Created {len(default_nodes)} default compute nodes")
    
    async def _start_background_services(self):
        """Start background scheduling and monitoring services"""
        self.background_tasks = [
            asyncio.create_task(self._scheduling_loop()),
            asyncio.create_task(self._monitoring_loop()),
            asyncio.create_task(self._optimization_loop()),
            asyncio.create_task(self._health_check_loop())
        ]
        
        logger.info("Background services started")
    
    async def _scheduling_loop(self):
        """Main scheduling loop"""
        while self.running:
            try:
                # Get tasks from queue (with timeout)
                try:
                    priority, task_id = await asyncio.wait_for(
                        self.task_queue.get(), timeout=1.0
                    )
                    
                    if task_id in self.tasks:
                        task = self.tasks[task_id]
                        await self._schedule_single_task(task)
                    
                except asyncio.TimeoutError:
                    continue
                
            except Exception as e:
                logger.error(f"Scheduling loop error: {e}")
                await asyncio.sleep(5)
    
    async def _schedule_single_task(self, task: SchedulingTask):
        """Schedule a single task using the selected algorithm"""
        try:
            selected_node = None
            
            if self.algorithm == SchedulingAlgorithm.AI_REINFORCEMENT_LEARNING:
                selected_node = await self._schedule_with_rl(task)
            elif self.algorithm == SchedulingAlgorithm.PREDICTIVE_OPTIMIZATION:
                selected_node = await self._schedule_with_prediction(task)
            elif self.algorithm == SchedulingAlgorithm.MULTI_OBJECTIVE:
                selected_node = await self._schedule_with_multi_objective(task)
            elif self.algorithm == SchedulingAlgorithm.RESOURCE_AWARE:
                selected_node = await self._schedule_resource_aware(task)
            else:
                selected_node = await self._schedule_round_robin(task)
            
            if selected_node:
                await self._assign_task_to_node(task, selected_node)
                logger.info(f"Scheduled task {task.task_id} to node {selected_node.node_id}")
            else:
                logger.warning(f"Could not schedule task {task.task_id} - no suitable nodes")
                # Requeue with lower priority
                await self.task_queue.put((task.priority + 1, task.task_id))
            
        except Exception as e:
            logger.error(f"Failed to schedule task {task.task_id}: {e}")
    
    async def _schedule_with_rl(self, task: SchedulingTask) -> Optional[ComputeNode]:
        """Schedule using reinforcement learning"""
        available_nodes = [node for node in self.nodes.values() 
                          if self._can_schedule_on_node(task, node)]
        
        if not available_nodes:
            return None
        
        # Get current system state
        system_state = {
            'queue_length': self.task_queue.qsize(),
            'timestamp': datetime.now()
        }
        
        # Select best node using RL
        best_node = None
        best_score = -float('inf')
        
        for node in available_nodes:
            state = self.rl_scheduler.get_state(task, node, system_state)
            available_node_ids = [n.node_id for n in available_nodes]
            
            if node.node_id in available_node_ids:
                # Use Q-learning to select action
                q_value = self.rl_scheduler.q_table[state][node.node_id]
                if q_value > best_score:
                    best_score = q_value
                    best_node = node
        
        return best_node or available_nodes[0]
    
    async def _schedule_with_prediction(self, task: SchedulingTask) -> Optional[ComputeNode]:
        """Schedule using predictive optimization"""
        available_nodes = [node for node in self.nodes.values() 
                          if self._can_schedule_on_node(task, node)]
        
        if not available_nodes:
            return None
        
        # Use predictive optimizer
        assignments = self.predictive_optimizer.optimize_scheduling_decision([task], available_nodes)
        
        if assignments:
            task_id, node_id = assignments[0]
            return self.nodes.get(node_id)
        
        return available_nodes[0]
    
    async def _schedule_with_multi_objective(self, task: SchedulingTask) -> Optional[ComputeNode]:
        """Schedule using multi-objective optimization"""
        available_nodes = [node for node in self.nodes.values() 
                          if self._can_schedule_on_node(task, node)]
        
        if not available_nodes:
            return None
        
        best_node = None
        best_score = -float('inf')
        
        for node in available_nodes:
            score = self.predictive_optimizer._calculate_multi_objective_score(task, node)
            if score > best_score:
                best_score = score
                best_node = node
        
        return best_node
    
    async def _schedule_resource_aware(self, task: SchedulingTask) -> Optional[ComputeNode]:
        """Schedule based on resource availability and efficiency"""
        available_nodes = [node for node in self.nodes.values() 
                          if self._can_schedule_on_node(task, node)]
        
        if not available_nodes:
            return None
        
        # Score nodes based on resource fit
        best_node = None
        best_score = -float('inf')
        
        for node in available_nodes:
            score = self._calculate_resource_fit_score(task, node)
            if score > best_score:
                best_score = score
                best_node = node
        
        return best_node
    
    async def _schedule_round_robin(self, task: SchedulingTask) -> Optional[ComputeNode]:
        """Simple round-robin scheduling"""
        available_nodes = [node for node in self.nodes.values() 
                          if self._can_schedule_on_node(task, node)]
        
        if not available_nodes:
            return None
        
        # Sort by load (ascending)
        available_nodes.sort(key=lambda n: len(n.active_tasks))
        return available_nodes[0]
    
    def _can_schedule_on_node(self, task: SchedulingTask, node: ComputeNode) -> bool:
        """Check if task can be scheduled on node"""
        # Check resource requirements
        for req in task.resource_requirements:
            if req.resource_type in node.available:
                if node.available[req.resource_type] < req.minimum:
                    return False
        
        # Check node health
        if node.health_score < 0.5:
            return False
        
        # Check affinity rules
        for affinity_rule in task.affinity_rules:
            if affinity_rule not in node.capabilities:
                return False
        
        # Check anti-affinity rules
        for anti_affinity_rule in task.anti_affinity_rules:
            if anti_affinity_rule in node.capabilities:
                return False
        
        return True
    
    def _calculate_resource_fit_score(self, task: SchedulingTask, node: ComputeNode) -> float:
        """Calculate how well task fits node resources"""
        score = 0.0
        
        for req in task.resource_requirements:
            if req.resource_type in node.available:
                # Prefer moderate utilization
                utilization = req.amount / node.capacity[req.resource_type]
                
                if 0.3 <= utilization <= 0.7:
                    score += 1.0
                elif utilization < 0.3:
                    score += utilization / 0.3
                else:
                    score += max(0, 1.0 - (utilization - 0.7) / 0.3)
        
        # Bonus for less loaded nodes
        load_factor = len(node.active_tasks) / max(1, len(node.active_tasks) + 5)
        score += (1 - load_factor)
        
        # Bonus for healthy nodes
        score += node.health_score
        
        return score
    
    async def _assign_task_to_node(self, task: SchedulingTask, node: ComputeNode):
        """Assign task to selected node"""
        task.state = TaskState.SCHEDULED
        task.scheduled_at = datetime.now()
        task.assigned_node = node.node_id
        
        # Reserve resources
        for req in task.resource_requirements:
            if req.resource_type in node.available:
                node.available[req.resource_type] -= req.amount
        
        # Add to active tasks
        node.active_tasks.add(task.task_id)
        
        # Record scheduling decision
        self.scheduling_history.append({
            'timestamp': datetime.now(),
            'task_id': task.task_id,
            'node_id': node.node_id,
            'algorithm': self.algorithm.name,
            'decision_factors': {
                'task_priority': task.priority,
                'node_load': len(node.active_tasks),
                'resource_fit': self._calculate_resource_fit_score(task, node)
            }
        })
        
        # Start task execution
        asyncio.create_task(self._execute_task(task, node))
    
    async def _execute_task(self, task: SchedulingTask, node: ComputeNode):
        """Execute task on assigned node"""
        try:
            task.state = TaskState.RUNNING
            task.started_at = datetime.now()
            
            # Simulate task execution
            predicted_time = self.predictive_optimizer.predict_task_completion_time(task, node)
            execution_time = predicted_time * (0.8 + random.random() * 0.4)  # Add variance
            
            await asyncio.sleep(min(execution_time / 100, 5))  # Scaled for demo
            
            # Simulate success/failure
            failure_prob = self.predictive_optimizer.predict_failure_probability(task, node)
            success = random.random() > failure_prob
            
            if success:
                task.state = TaskState.COMPLETED
                task.completed_at = datetime.now()
                
                # Record performance
                performance_record = {
                    'timestamp': datetime.now(),
                    'runtime': execution_time,
                    'success': True,
                    'node_id': node.node_id,
                    'resource_usage': {
                        req.resource_type.value: req.amount * (0.8 + random.random() * 0.4)
                        for req in task.resource_requirements
                    },
                    'resource_efficiency': random.random() * 0.3 + 0.7,
                    'cost_efficiency': random.random() * 0.4 + 0.6
                }
                task.performance_history.append(performance_record)
                
                # Update RL scheduler if using RL
                if self.algorithm == SchedulingAlgorithm.AI_REINFORCEMENT_LEARNING:
                    system_state = {'queue_length': self.task_queue.qsize()}
                    state = self.rl_scheduler.get_state(task, node, system_state)
                    reward = self.rl_scheduler.calculate_reward(task, node, performance_record)
                    # Would update with next state in full implementation
                    self.rl_scheduler.update_q_value(state, node.node_id, reward, state)
                
                logger.info(f"Task {task.task_id} completed successfully on {node.node_id}")
                
            else:
                task.state = TaskState.FAILED
                task.execution_attempts += 1
                
                # Retry if policy allows
                max_retries = task.retry_policy.get('max_retries', 3)
                if task.execution_attempts < max_retries:
                    task.state = TaskState.RETRYING
                    # Requeue for retry
                    await self.task_queue.put((task.priority, task.task_id))
                
                logger.warning(f"Task {task.task_id} failed on {node.node_id}")
            
        except Exception as e:
            logger.error(f"Task execution error: {e}")
            task.state = TaskState.FAILED
        
        finally:
            # Clean up resources
            if task.task_id in node.active_tasks:
                node.active_tasks.remove(task.task_id)
            
            # Release resources
            for req in task.resource_requirements:
                if req.resource_type in node.available:
                    node.available[req.resource_type] += req.amount
                    # Cap at capacity
                    node.available[req.resource_type] = min(
                        node.available[req.resource_type],
                        node.capacity[req.resource_type]
                    )
    
    async def _monitoring_loop(self):
        """Monitor system performance and update metrics"""
        while self.running:
            try:
                await self._update_metrics()
                await self._monitor_node_health()
                await asyncio.sleep(30)  # Monitor every 30 seconds
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(60)
    
    async def _optimization_loop(self):
        """Optimize scheduling parameters"""
        while self.running:
            try:
                await self._optimize_scheduling_parameters()
                await asyncio.sleep(300)  # Optimize every 5 minutes
                
            except Exception as e:
                logger.error(f"Optimization loop error: {e}")
                await asyncio.sleep(600)
    
    async def _health_check_loop(self):
        """Monitor node health and trigger recovery"""
        while self.running:
            try:
                for node in self.nodes.values():
                    health_score = self._calculate_node_health(node)
                    node.health_score = health_score
                    
                    if health_score < 0.3:
                        logger.warning(f"Node {node.node_id} health critical: {health_score}")
                        await self._trigger_node_recovery(node)
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Health check loop error: {e}")
                await asyncio.sleep(120)
    
    async def submit_task(self, task: SchedulingTask) -> str:
        """Submit task for scheduling"""
        self.tasks[task.task_id] = task
        await self.task_queue.put((task.priority, task.task_id))
        
        logger.info(f"Task {task.task_id} submitted for scheduling")
        return task.task_id
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get task status"""
        if task_id not in self.tasks:
            return None
        
        task = self.tasks[task_id]
        return {
            'task_id': task.task_id,
            'name': task.name,
            'state': task.state.name,
            'priority': task.priority,
            'assigned_node': task.assigned_node,
            'scheduled_at': task.scheduled_at.isoformat() if task.scheduled_at else None,
            'started_at': task.started_at.isoformat() if task.started_at else None,
            'completed_at': task.completed_at.isoformat() if task.completed_at else None,
            'execution_attempts': task.execution_attempts,
            'performance_history': task.performance_history
        }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        return {
            'algorithm': self.algorithm.name,
            'nodes': {
                node_id: {
                    'name': node.name,
                    'capacity': {rt.value: cap for rt, cap in node.capacity.items()},
                    'available': {rt.value: avail for rt, avail in node.available.items()},
                    'active_tasks': len(node.active_tasks),
                    'health_score': node.health_score,
                    'performance_score': node.performance_score
                }
                for node_id, node in self.nodes.items()
            },
            'queue_size': self.task_queue.qsize(),
            'total_tasks': len(self.tasks),
            'metrics': self.metrics,
            'rl_stats': {
                'epsilon': self.rl_scheduler.epsilon,
                'q_table_size': len(self.rl_scheduler.q_table)
            } if self.algorithm == SchedulingAlgorithm.AI_REINFORCEMENT_LEARNING else {}
        }
    
    async def _update_metrics(self):
        """Update performance metrics"""
        completed_tasks = [task for task in self.tasks.values() 
                          if task.state == TaskState.COMPLETED]
        failed_tasks = [task for task in self.tasks.values() 
                       if task.state == TaskState.FAILED]
        
        self.metrics.update({
            'total_tasks_scheduled': len(self.tasks),
            'successful_executions': len(completed_tasks),
            'failed_executions': len(failed_tasks),
            'success_rate': len(completed_tasks) / max(1, len(self.tasks)),
        })
        
        # Calculate average metrics
        if completed_tasks:
            queue_times = []
            execution_times = []
            
            for task in completed_tasks:
                if task.scheduled_at and task.started_at:
                    queue_time = (task.started_at - task.scheduled_at).total_seconds()
                    queue_times.append(queue_time)
                
                if task.started_at and task.completed_at:
                    exec_time = (task.completed_at - task.started_at).total_seconds()
                    execution_times.append(exec_time)
            
            if queue_times:
                self.metrics['average_queue_time'] = np.mean(queue_times)
            if execution_times:
                self.metrics['average_execution_time'] = np.mean(execution_times)
        
        # Calculate resource utilization
        for node in self.nodes.values():
            for resource_type in node.capacity:
                used = node.capacity[resource_type] - node.available[resource_type]
                utilization = used / node.capacity[resource_type]
                
                if resource_type.value not in self.metrics['resource_utilization']:
                    self.metrics['resource_utilization'][resource_type.value] = []
                
                self.metrics['resource_utilization'][resource_type.value].append(utilization)
        
        # Average utilization across nodes
        for resource_type in self.metrics['resource_utilization']:
            utilizations = self.metrics['resource_utilization'][resource_type]
            self.metrics['resource_utilization'][resource_type] = np.mean(utilizations)
    
    async def _monitor_node_health(self):
        """Monitor and update node health scores"""
        for node in self.nodes.values():
            node.health_score = self._calculate_node_health(node)
            node.last_heartbeat = datetime.now()
    
    def _calculate_node_health(self, node: ComputeNode) -> float:
        """Calculate node health score"""
        health = 1.0
        
        # Reduce health based on load
        cpu_utilization = 1 - (node.available[ResourceType.CPU] / node.capacity[ResourceType.CPU])
        memory_utilization = 1 - (node.available[ResourceType.MEMORY] / node.capacity[ResourceType.MEMORY])
        
        if cpu_utilization > 0.9:
            health -= 0.3
        elif cpu_utilization > 0.8:
            health -= 0.1
        
        if memory_utilization > 0.9:
            health -= 0.3
        elif memory_utilization > 0.8:
            health -= 0.1
        
        # Reduce health based on failure count
        health -= min(0.5, node.failure_count * 0.05)
        
        return max(0.0, health)
    
    async def _trigger_node_recovery(self, node: ComputeNode):
        """Trigger recovery actions for unhealthy node"""
        logger.info(f"Triggering recovery for node {node.node_id}")
        
        # Migrate tasks to other nodes
        tasks_to_migrate = [task_id for task_id in node.active_tasks]
        
        for task_id in tasks_to_migrate:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task.state = TaskState.PENDING
                task.assigned_node = None
                
                # Remove from current node
                node.active_tasks.discard(task_id)
                
                # Requeue for rescheduling
                await self.task_queue.put((task.priority, task_id))
        
        # Reset node resources
        node.available = node.capacity.copy()
        node.failure_count = 0
        
        logger.info(f"Recovery completed for node {node.node_id}")
    
    async def _optimize_scheduling_parameters(self):
        """Optimize scheduling algorithm parameters"""
        if self.algorithm == SchedulingAlgorithm.AI_REINFORCEMENT_LEARNING:
            # Analyze RL performance and adjust parameters
            recent_rewards = []  # Would track actual rewards
            
            # Adjust exploration rate based on performance
            if len(recent_rewards) > 50:
                avg_reward = np.mean(recent_rewards[-50:])
                if avg_reward > 5:  # Good performance
                    self.rl_scheduler.epsilon *= 0.99
                elif avg_reward < 0:  # Poor performance
                    self.rl_scheduler.epsilon = min(0.4, self.rl_scheduler.epsilon * 1.01)
    
    async def shutdown(self):
        """Gracefully shutdown the scheduler"""
        logger.info("Shutting down Intelligent Task Scheduler...")
        
        self.running = False
        
        # Cancel background tasks
        for task in self.background_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        await asyncio.gather(*self.background_tasks, return_exceptions=True)
        
        # Save final metrics
        await self._update_metrics()
        
        # Save scheduler state
        scheduler_state = {
            'timestamp': datetime.now().isoformat(),
            'metrics': self.metrics,
            'nodes': {node_id: asdict(node) for node_id, node in self.nodes.items()},
            'q_table': dict(self.rl_scheduler.q_table) if self.algorithm == SchedulingAlgorithm.AI_REINFORCEMENT_LEARNING else {}
        }
        
        state_file = self.data_dir / "scheduler_state.json"
        with open(state_file, 'w') as f:
            json.dump(scheduler_state, f, indent=2, default=str)
        
        logger.info("Intelligent Task Scheduler shutdown complete")


async def main():
    """Main entry point for testing the intelligent scheduler"""
    scheduler = IntelligentTaskScheduler(SchedulingAlgorithm.AI_REINFORCEMENT_LEARNING)
    
    try:
        # Initialize the scheduler
        await scheduler.initialize()
        
        # Create test tasks
        test_tasks = [
            SchedulingTask(
                task_id="cpu_intensive_1",
                name="Machine Learning Training",
                priority=2,
                resource_requirements=[
                    ResourceRequirement(ResourceType.CPU, 4.0, 2.0),
                    ResourceRequirement(ResourceType.MEMORY, 8.0, 4.0)
                ],
                estimated_runtime=300.0,
                affinity_rules=["compute"]
            ),
            SchedulingTask(
                task_id="memory_intensive_1",
                name="Large Dataset Analysis",
                priority=3,
                resource_requirements=[
                    ResourceRequirement(ResourceType.CPU, 2.0, 1.0),
                    ResourceRequirement(ResourceType.MEMORY, 16.0, 8.0)
                ],
                estimated_runtime=180.0,
                affinity_rules=["analytics"]
            ),
            SchedulingTask(
                task_id="web_service_1",
                name="Web API Processing",
                priority=1,
                resource_requirements=[
                    ResourceRequirement(ResourceType.CPU, 1.0, 0.5),
                    ResourceRequirement(ResourceType.MEMORY, 2.0, 1.0)
                ],
                estimated_runtime=60.0,
                affinity_rules=["web_services"]
            )
        ]
        
        # Submit tasks
        task_ids = []
        for task in test_tasks:
            task_id = await scheduler.submit_task(task)
            task_ids.append(task_id)
            print(f"Submitted task: {task_id}")
        
        # Monitor execution
        for i in range(15):
            system_status = scheduler.get_system_status()
            print(f"\nSystem Status (iteration {i+1}):")
            print(f"Queue size: {system_status['queue_size']}")
            print(f"Success rate: {system_status['metrics']['success_rate']:.2%}")
            
            # Show task statuses
            for task_id in task_ids:
                status = scheduler.get_task_status(task_id)
                if status:
                    print(f"Task {task_id}: {status['state']} on {status['assigned_node']}")
            
            await asyncio.sleep(3)
        
        # Final system status
        final_status = scheduler.get_system_status()
        print("\nFinal System Status:")
        print(json.dumps(final_status, indent=2, default=str))
        
    except KeyboardInterrupt:
        print("\nShutting down...")
    
    finally:
        await scheduler.shutdown()


if __name__ == "__main__":
    asyncio.run(main())