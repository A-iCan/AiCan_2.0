#!/usr/bin/env python3
"""
Intelligent Load Balancer Agent
Dynamically distributes tasks across agents for optimal performance and resource utilization
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set, Tuple, Callable
import numpy as np
from collections import defaultdict, deque
import heapq

logger = logging.getLogger(__name__)

@dataclass
class AgentWorkload:
    """Represents current workload of an agent"""
    agent_id: str
    current_tasks: int
    max_capacity: int
    cpu_usage: float
    memory_usage: float
    average_response_time: float
    success_rate: float
    last_updated: datetime
    performance_score: float = 0.0

@dataclass
class TaskRequest:
    """Represents a task request"""
    task_id: str
    task_type: str
    priority: int  # 1-10, 10 being highest
    estimated_duration: float
    resource_requirements: Dict[str, float]
    deadline: Optional[datetime] = None
    assigned_agent: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)

@dataclass
class LoadBalancingDecision:
    """Represents a load balancing decision"""
    task_id: str
    selected_agent: str
    decision_score: float
    reasoning: str
    alternative_agents: List[Tuple[str, float]]
    decision_time: float

class IntelligentLoadBalancerAgent:
    """
    Advanced load balancer that intelligently distributes tasks across agents
    based on real-time performance metrics, capacity, and optimization algorithms
    """
    
    def __init__(self):
        self.agent_name = "IntelligentLoadBalancerAgent"
        self.logger = logging.getLogger(self.agent_name)
        
        # Agent tracking
        self.agents: Dict[str, AgentWorkload] = {}
        self.task_queue: List[TaskRequest] = []
        self.completed_tasks: deque = deque(maxlen=1000)
        self.load_balancing_history: deque = deque(maxlen=1000)
        
        # Load balancing strategies
        self.strategies = {
            'round_robin': self._round_robin_strategy,
            'least_connections': self._least_connections_strategy,
            'weighted_response_time': self._weighted_response_time_strategy,
            'resource_aware': self._resource_aware_strategy,
            'intelligent': self._intelligent_strategy
        }
        
        self.current_strategy = 'intelligent'
        self.strategy_performance: Dict[str, float] = defaultdict(float)
        
        # Performance tracking
        self.performance_metrics = {
            'total_tasks_processed': 0,
            'average_response_time': 0.0,
            'load_distribution_efficiency': 0.0,
            'agent_utilization_balance': 0.0
        }
        
        # Configuration
        self.rebalance_interval = 30  # seconds
        self.performance_window = timedelta(minutes=10)
        self.load_threshold = 0.8  # 80% capacity threshold
        
    async def initialize(self) -> bool:
        """Initialize the load balancer agent"""
        self.logger.info(f"🚀 Initializing {self.agent_name}")
        
        try:
            # Start monitoring and rebalancing
            asyncio.create_task(self._continuous_monitoring_loop())
            asyncio.create_task(self._load_rebalancing_loop())
            
            self.logger.info("✅ Intelligent Load Balancer Agent initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize: {e}")
            return False
    
    async def register_agent(self, agent_id: str, max_capacity: int = 10) -> bool:
        """Register a new agent for load balancing"""
        self.agents[agent_id] = AgentWorkload(
            agent_id=agent_id,
            current_tasks=0,
            max_capacity=max_capacity,
            cpu_usage=0.0,
            memory_usage=0.0,
            average_response_time=0.0,
            success_rate=100.0,
            last_updated=datetime.now()
        )
        
        self.logger.info(f"✅ Registered agent: {agent_id} (capacity: {max_capacity})")
        return True
    
    async def submit_task(self, task: TaskRequest) -> str:
        """Submit a task for load balancing"""
        self.logger.info(f"📋 Received task: {task.task_id} (type: {task.task_type}, priority: {task.priority})")
        
        # Select optimal agent
        decision = await self._select_optimal_agent(task)
        
        if decision.selected_agent:
            task.assigned_agent = decision.selected_agent
            
            # Update agent workload
            if decision.selected_agent in self.agents:
                self.agents[decision.selected_agent].current_tasks += 1
            
            # Record decision
            self.load_balancing_history.append(decision)
            
            self.logger.info(f"🎯 Assigned task {task.task_id} to {decision.selected_agent} (score: {decision.decision_score:.2f})")
            return decision.selected_agent
        else:
            self.logger.warning(f"⚠️ No suitable agent found for task {task.task_id}")
            return ""
    
    async def update_agent_metrics(self, agent_id: str, metrics: Dict[str, float]) -> bool:
        """Update agent performance metrics"""
        if agent_id not in self.agents:
            return False
        
        agent = self.agents[agent_id]
        
        # Update metrics
        agent.cpu_usage = metrics.get('cpu_usage', agent.cpu_usage)
        agent.memory_usage = metrics.get('memory_usage', agent.memory_usage)
        agent.average_response_time = metrics.get('response_time', agent.average_response_time)
        agent.success_rate = metrics.get('success_rate', agent.success_rate)
        agent.last_updated = datetime.now()
        
        # Calculate performance score
        agent.performance_score = await self._calculate_agent_performance_score(agent)
        
        return True
    
    async def complete_task(self, task_id: str, agent_id: str, success: bool, 
                          execution_time: float) -> bool:
        """Mark a task as completed"""
        
        # Update agent workload
        if agent_id in self.agents:
            self.agents[agent_id].current_tasks = max(0, self.agents[agent_id].current_tasks - 1)
        
        # Record completion
        completion_record = {
            'task_id': task_id,
            'agent_id': agent_id,
            'success': success,
            'execution_time': execution_time,
            'completed_at': datetime.now()
        }
        self.completed_tasks.append(completion_record)
        
        # Update performance metrics
        await self._update_performance_metrics()
        
        self.logger.info(f"✅ Task {task_id} completed by {agent_id} ({'success' if success else 'failed'})")
        return True
    
    async def get_load_balancing_status(self) -> Dict[str, Any]:
        """Get comprehensive load balancing status"""
        
        # Calculate utilization stats
        total_capacity = sum(agent.max_capacity for agent in self.agents.values())
        total_current_load = sum(agent.current_tasks for agent in self.agents.values())
        overall_utilization = (total_current_load / max(total_capacity, 1)) * 100
        
        # Agent utilization distribution
        agent_utilizations = {}
        for agent_id, agent in self.agents.items():
            utilization = (agent.current_tasks / max(agent.max_capacity, 1)) * 100
            agent_utilizations[agent_id] = {
                'utilization': utilization,
                'current_tasks': agent.current_tasks,
                'max_capacity': agent.max_capacity,
                'performance_score': agent.performance_score,
                'cpu_usage': agent.cpu_usage,
                'memory_usage': agent.memory_usage
            }
        
        # Load distribution balance
        utilizations = [u['utilization'] for u in agent_utilizations.values()]
        load_balance_score = 100 - (np.std(utilizations) if utilizations else 0)
        
        return {
            'timestamp': datetime.now().isoformat(),
            'overall_utilization': overall_utilization,
            'load_balance_score': load_balance_score,
            'total_agents': len(self.agents),
            'active_agents': len([a for a in self.agents.values() if a.current_tasks > 0]),
            'total_capacity': total_capacity,
            'current_load': total_current_load,
            'agent_utilizations': agent_utilizations,
            'current_strategy': self.current_strategy,
            'strategy_performance': dict(self.strategy_performance),
            'performance_metrics': self.performance_metrics,
            'recent_decisions': len(self.load_balancing_history),
            'completed_tasks': len(self.completed_tasks)
        }
    
    async def optimize_load_distribution(self) -> Dict[str, Any]:
        """Optimize load distribution across agents"""
        self.logger.info("🎯 Optimizing load distribution...")
        
        optimization_results = {
            'timestamp': datetime.now().isoformat(),
            'optimizations_performed': []
        }
        
        # Identify overloaded and underloaded agents
        overloaded_agents = []
        underloaded_agents = []
        
        for agent_id, agent in self.agents.items():
            utilization = agent.current_tasks / max(agent.max_capacity, 1)
            
            if utilization > self.load_threshold:
                overloaded_agents.append((agent_id, utilization))
            elif utilization < 0.3:  # Less than 30% utilized
                underloaded_agents.append((agent_id, utilization))
        
        # Suggest task redistribution
        if overloaded_agents and underloaded_agents:
            for overloaded_id, overload_util in overloaded_agents:
                for underloaded_id, underload_util in underloaded_agents:
                    if overload_util - underload_util > 0.3:  # Significant difference
                        optimization_results['optimizations_performed'].append({
                            'type': 'task_redistribution',
                            'from_agent': overloaded_id,
                            'to_agent': underloaded_id,
                            'from_utilization': overload_util * 100,
                            'to_utilization': underload_util * 100,
                            'estimated_improvement': min((overload_util - underload_util) * 50, 20)
                        })
        
        # Strategy optimization
        best_strategy = await self._evaluate_strategies()
        if best_strategy != self.current_strategy:
            self.current_strategy = best_strategy
            optimization_results['optimizations_performed'].append({
                'type': 'strategy_change',
                'old_strategy': self.current_strategy,
                'new_strategy': best_strategy,
                'expected_improvement': self.strategy_performance[best_strategy]
            })
        
        return optimization_results
    
    # Load balancing strategies
    
    async def _select_optimal_agent(self, task: TaskRequest) -> LoadBalancingDecision:
        """Select the optimal agent for a task using the current strategy"""
        
        start_time = time.time()
        
        strategy_func = self.strategies.get(self.current_strategy, self._intelligent_strategy)
        selected_agent, decision_score, alternatives = await strategy_func(task)
        
        decision_time = time.time() - start_time
        
        reasoning = f"Selected using {self.current_strategy} strategy"
        if not selected_agent:
            reasoning = "No suitable agent available"
        
        return LoadBalancingDecision(
            task_id=task.task_id,
            selected_agent=selected_agent or "",
            decision_score=decision_score,
            reasoning=reasoning,
            alternative_agents=alternatives,
            decision_time=decision_time
        )
    
    async def _intelligent_strategy(self, task: TaskRequest) -> Tuple[str, float, List[Tuple[str, float]]]:
        """Intelligent strategy combining multiple factors"""
        
        candidates = []
        
        for agent_id, agent in self.agents.items():
            if agent.current_tasks >= agent.max_capacity:
                continue  # Agent at capacity
            
            # Calculate composite score
            utilization_score = (1 - (agent.current_tasks / agent.max_capacity)) * 100
            performance_score = agent.performance_score
            resource_score = await self._calculate_resource_compatibility(agent, task)
            priority_bonus = task.priority * 2
            
            # Weighted combination
            composite_score = (
                utilization_score * 0.3 +
                performance_score * 0.4 +
                resource_score * 0.2 +
                priority_bonus * 0.1
            )
            
            candidates.append((agent_id, composite_score))
        
        # Sort by score
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        if candidates:
            return candidates[0][0], candidates[0][1], candidates[1:6]  # Return top 5 alternatives
        else:
            return "", 0.0, []
    
    async def _round_robin_strategy(self, task: TaskRequest) -> Tuple[str, float, List[Tuple[str, float]]]:
        """Simple round-robin strategy"""
        available_agents = [
            (agent_id, agent) for agent_id, agent in self.agents.items()
            if agent.current_tasks < agent.max_capacity
        ]
        
        if not available_agents:
            return "", 0.0, []
        
        # Find agent with lowest recent assignment count
        min_assignments = min(agent.current_tasks for _, agent in available_agents)
        candidates = [
            (agent_id, 50.0) for agent_id, agent in available_agents
            if agent.current_tasks == min_assignments
        ]
        
        return candidates[0][0], candidates[0][1], candidates[1:]
    
    async def _least_connections_strategy(self, task: TaskRequest) -> Tuple[str, float, List[Tuple[str, float]]]:
        """Least connections strategy"""
        available_agents = [
            (agent_id, agent) for agent_id, agent in self.agents.items()
            if agent.current_tasks < agent.max_capacity
        ]
        
        if not available_agents:
            return "", 0.0, []
        
        # Sort by current task count
        candidates = sorted(available_agents, key=lambda x: x[1].current_tasks)
        
        selected_agent = candidates[0][0]
        score = (1 - (candidates[0][1].current_tasks / candidates[0][1].max_capacity)) * 100
        
        alternatives = [(agent_id, (1 - (agent.current_tasks / agent.max_capacity)) * 100) 
                       for agent_id, agent in candidates[1:6]]
        
        return selected_agent, score, alternatives
    
    async def _weighted_response_time_strategy(self, task: TaskRequest) -> Tuple[str, float, List[Tuple[str, float]]]:
        """Strategy based on weighted response times"""
        candidates = []
        
        for agent_id, agent in self.agents.items():
            if agent.current_tasks >= agent.max_capacity:
                continue
            
            # Score based on inverse of response time
            response_time_score = 1000 / max(agent.average_response_time, 1)
            utilization_penalty = agent.current_tasks / agent.max_capacity * 50
            
            score = response_time_score - utilization_penalty
            candidates.append((agent_id, score))
        
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        if candidates:
            return candidates[0][0], candidates[0][1], candidates[1:6]
        else:
            return "", 0.0, []
    
    async def _resource_aware_strategy(self, task: TaskRequest) -> Tuple[str, float, List[Tuple[str, float]]]:
        """Strategy that considers resource requirements"""
        candidates = []
        
        for agent_id, agent in self.agents.items():
            if agent.current_tasks >= agent.max_capacity:
                continue
            
            resource_score = await self._calculate_resource_compatibility(agent, task)
            utilization_score = (1 - (agent.current_tasks / agent.max_capacity)) * 100
            
            composite_score = (resource_score * 0.6) + (utilization_score * 0.4)
            candidates.append((agent_id, composite_score))
        
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        if candidates:
            return candidates[0][0], candidates[0][1], candidates[1:6]
        else:
            return "", 0.0, []
    
    # Helper methods
    
    async def _calculate_agent_performance_score(self, agent: AgentWorkload) -> float:
        """Calculate comprehensive performance score for an agent"""
        
        # Base score from success rate
        success_score = agent.success_rate
        
        # Response time score (lower is better)
        response_time_score = max(0, 100 - (agent.average_response_time / 10))
        
        # Resource efficiency score
        resource_score = max(0, 100 - (agent.cpu_usage + agent.memory_usage) / 2)
        
        # Utilization balance score
        utilization = agent.current_tasks / max(agent.max_capacity, 1)
        utilization_score = 100 - abs(utilization - 0.7) * 100  # Optimal around 70%
        
        # Weighted combination
        performance_score = (
            success_score * 0.4 +
            response_time_score * 0.3 +
            resource_score * 0.2 +
            utilization_score * 0.1
        )
        
        return min(max(performance_score, 0), 100)
    
    async def _calculate_resource_compatibility(self, agent: AgentWorkload, task: TaskRequest) -> float:
        """Calculate how well an agent's resources match task requirements"""
        
        # For now, return a score based on current resource usage
        # In production, would compare actual resource availability
        
        cpu_available = 100 - agent.cpu_usage
        memory_available = 100 - agent.memory_usage
        
        cpu_req = task.resource_requirements.get('cpu', 10)
        memory_req = task.resource_requirements.get('memory', 100)
        
        cpu_score = 100 if cpu_available >= cpu_req else (cpu_available / cpu_req) * 100
        memory_score = 100 if memory_available >= memory_req else (memory_available / memory_req) * 100
        
        return (cpu_score + memory_score) / 2
    
    async def _evaluate_strategies(self) -> str:
        """Evaluate and select the best load balancing strategy"""
        
        # In production, would analyze historical performance of each strategy
        # For now, return intelligent strategy as optimal
        
        return 'intelligent'
    
    async def _update_performance_metrics(self):
        """Update overall performance metrics"""
        
        if self.completed_tasks:
            recent_tasks = list(self.completed_tasks)[-100:]  # Last 100 tasks
            
            # Calculate average response time
            response_times = [task['execution_time'] for task in recent_tasks]
            self.performance_metrics['average_response_time'] = np.mean(response_times)
            
            # Calculate success rate
            success_count = sum(1 for task in recent_tasks if task['success'])
            self.performance_metrics['success_rate'] = (success_count / len(recent_tasks)) * 100
        
        # Calculate load distribution efficiency
        if self.agents:
            utilizations = [
                agent.current_tasks / max(agent.max_capacity, 1) 
                for agent in self.agents.values()
            ]
            self.performance_metrics['load_distribution_efficiency'] = 100 - (np.std(utilizations) * 100)
        
        self.performance_metrics['total_tasks_processed'] = len(self.completed_tasks)
    
    async def _continuous_monitoring_loop(self):
        """Continuous monitoring of agents and load"""
        while True:
            try:
                await asyncio.sleep(10)  # Monitor every 10 seconds
                
                # Check for stale agent data
                current_time = datetime.now()
                for agent_id, agent in self.agents.items():
                    if (current_time - agent.last_updated).total_seconds() > 300:  # 5 minutes
                        self.logger.warning(f"⚠️ Agent {agent_id} has stale data")
                
                # Update performance metrics
                await self._update_performance_metrics()
                
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(30)
    
    async def _load_rebalancing_loop(self):
        """Periodic load rebalancing"""
        while True:
            try:
                await asyncio.sleep(self.rebalance_interval)
                
                # Check if rebalancing is needed
                status = await self.get_load_balancing_status()
                
                if status['load_balance_score'] < 70:  # Poor load balance
                    self.logger.info("🔄 Triggering load rebalancing...")
                    await self.optimize_load_distribution()
                
            except Exception as e:
                self.logger.error(f"Rebalancing loop error: {e}")
                await asyncio.sleep(60)


# Example usage
async def main():
    """Example usage of the Intelligent Load Balancer Agent"""
    load_balancer = IntelligentLoadBalancerAgent()
    
    # Initialize
    await load_balancer.initialize()
    
    # Register some agents
    await load_balancer.register_agent("agent_1", max_capacity=5)
    await load_balancer.register_agent("agent_2", max_capacity=8)
    await load_balancer.register_agent("agent_3", max_capacity=3)
    
    # Submit some tasks
    for i in range(10):
        task = TaskRequest(
            task_id=f"task_{i}",
            task_type="data_processing",
            priority=np.random.randint(1, 11),
            estimated_duration=np.random.uniform(1.0, 10.0),
            resource_requirements={'cpu': 10, 'memory': 50}
        )
        
        assigned_agent = await load_balancer.submit_task(task)
        print(f"Task {task.task_id} assigned to {assigned_agent}")
    
    # Get status
    status = await load_balancer.get_load_balancing_status()
    print(f"\n📊 Load balancing status:")
    print(f"   Overall utilization: {status['overall_utilization']:.1f}%")
    print(f"   Load balance score: {status['load_balance_score']:.1f}")

if __name__ == "__main__":
    asyncio.run(main())