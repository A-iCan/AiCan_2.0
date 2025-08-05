#!/usr/bin/env python3
"""
Specialized Workflow Optimization Agents

This module implements specialized AI agents for workflow optimization including:
- Predictive Performance Agent
- Resource Optimization Agent
- Workflow Pattern Recognition Agent
- Self-Healing Orchestrator Agent
- Real-time Analytics Agent

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
"""

import asyncio
import json
import logging
import os
import psutil
import signal
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from collections import defaultdict, deque
import numpy as np

# Import base agent functionality
sys.path.append("/Users/nguythe/AiCan_2.0")
from agent_persistence_system import AgentPersistenceManager

logger = logging.getLogger(__name__)


class WorkflowOptimizationAgentBase(ABC):
    """Base class for workflow optimization agents with persistence"""
    
    def __init__(self, name: str, max_memory_mb: int = 512):
        self.name = name
        self.max_memory_mb = max_memory_mb
        self.health_interval = 30
        self.running = True
        self.last_heartbeat = datetime.now()
        
        # Metrics tracking
        self.metrics = {
            'workflows_analyzed': 0,
            'optimizations_applied': 0,
            'performance_improvements': [],
            'errors_prevented': 0
        }
        
        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._shutdown)
        signal.signal(signal.SIGINT, self._shutdown)
        
        # Create data directories
        self.data_path = Path(f"/Users/nguythe/AiCan_2.0/data/agents/{name}")
        self.data_path.mkdir(parents=True, exist_ok=True)
        
        # Heartbeat file
        self.heartbeat_file = Path(f"/Users/nguythe/AiCan_2.0/data/persistence/heartbeats/{name}.json")
        self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)
        
    def _shutdown(self, signum, frame):
        """Graceful shutdown"""
        self.running = False
        self.log("Agent shutting down gracefully")
        sys.exit(0)
        
    def log(self, message: str, level: str = "info"):
        """Log with timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {self.name}: {message}")
        
    def update_heartbeat(self):
        """Update heartbeat file"""
        try:
            heartbeat_data = {
                "timestamp": datetime.now().isoformat(),
                "pid": os.getpid(),
                "memory_mb": psutil.Process().memory_info().rss / 1024 / 1024,
                "status": "active",
                "metrics": self.metrics
            }
            with open(self.heartbeat_file, 'w') as f:
                json.dump(heartbeat_data, f)
        except Exception as e:
            self.log(f"Failed to update heartbeat: {e}")
            
    def check_resource_limits(self):
        """Check if agent exceeds resource limits"""
        try:
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            
            if memory_mb > self.max_memory_mb:
                self.log(f"Memory limit exceeded: {memory_mb:.1f}MB > {self.max_memory_mb}MB")
                return False
            return True
        except Exception as e:
            self.log(f"Resource check failed: {e}")
            return True
            
    @abstractmethod
    async def perform_work(self):
        """Main agent work - must be implemented by subclasses"""
        pass
        
    async def run(self):
        """Main agent loop"""
        self.log("Agent starting...")
        self.update_heartbeat()
        
        while self.running:
            try:
                # Check resource limits
                if not self.check_resource_limits():
                    self.log("Resource limits exceeded, shutting down")
                    break
                    
                # Perform agent-specific work
                await self.perform_work()
                
                # Update heartbeat periodically
                if (datetime.now() - self.last_heartbeat).seconds >= 30:
                    self.update_heartbeat()
                    self.last_heartbeat = datetime.now()
                    
                # Brief pause
                await asyncio.sleep(1)
                
            except Exception as e:
                self.log(f"Error in main loop: {e}")
                await asyncio.sleep(5)
                
        self.log("Agent stopped")


class PredictivePerformanceAgent(WorkflowOptimizationAgentBase):
    """Agent for predictive performance analysis and optimization"""
    
    def __init__(self):
        super().__init__("predictive_performance_agent", max_memory_mb=768)
        self.prediction_cache = {}
        self.pattern_history = deque(maxlen=1000)
        self.model_update_interval = 300  # 5 minutes
        self.last_model_update = datetime.now()
        
    async def perform_work(self):
        """Analyze workflows and predict performance"""
        try:
            # Check for workflows to analyze
            workflows = await self.get_pending_workflows()
            
            for workflow in workflows:
                # Analyze workflow
                analysis = await self.analyze_workflow(workflow)
                
                # Generate predictions
                predictions = await self.predict_performance(analysis)
                
                # Store results
                await self.store_predictions(workflow['id'], predictions)
                
                self.metrics['workflows_analyzed'] += 1
                
            # Update model periodically
            if (datetime.now() - self.last_model_update).seconds > self.model_update_interval:
                await self.update_prediction_model()
                self.last_model_update = datetime.now()
                
        except Exception as e:
            self.log(f"Error in predictive analysis: {e}")
            
    async def get_pending_workflows(self) -> List[Dict[str, Any]]:
        """Get workflows pending analysis"""
        # In production, this would query a database or message queue
        workflows_file = self.data_path / "pending_workflows.json"
        
        if workflows_file.exists():
            with open(workflows_file, 'r') as f:
                return json.load(f)
        return []
        
    async def analyze_workflow(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze workflow structure and characteristics"""
        analysis = {
            'complexity': self._calculate_complexity(workflow),
            'resource_requirements': self._estimate_resources(workflow),
            'parallelization_potential': self._assess_parallelization(workflow),
            'bottlenecks': self._identify_bottlenecks(workflow),
            'timestamp': datetime.now().isoformat()
        }
        
        # Add to pattern history
        self.pattern_history.append(analysis)
        
        return analysis
        
    async def predict_performance(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Predict workflow performance based on analysis"""
        predictions = {
            'estimated_execution_time': self._predict_execution_time(analysis),
            'resource_usage_peak': self._predict_resource_peak(analysis),
            'failure_probability': self._predict_failure_rate(analysis),
            'optimization_opportunities': self._identify_optimizations(analysis),
            'confidence_score': 0.85
        }
        
        return predictions
        
    async def store_predictions(self, workflow_id: str, predictions: Dict[str, Any]):
        """Store predictions for workflow"""
        predictions_file = self.data_path / f"predictions_{workflow_id}.json"
        
        with open(predictions_file, 'w') as f:
            json.dump({
                'workflow_id': workflow_id,
                'predictions': predictions,
                'timestamp': datetime.now().isoformat()
            }, f, indent=2)
            
    async def update_prediction_model(self):
        """Update the prediction model based on historical data"""
        self.log("Updating prediction model...")
        
        # Simulate model training
        if len(self.pattern_history) > 100:
            # In production, this would train an ML model
            patterns = list(self.pattern_history)
            
            # Update model parameters
            self.prediction_cache.clear()
            
            self.log(f"Model updated with {len(patterns)} historical patterns")
            
    def _calculate_complexity(self, workflow: Dict[str, Any]) -> float:
        """Calculate workflow complexity score"""
        step_count = len(workflow.get('steps', []))
        dependency_count = sum(len(s.get('dependencies', [])) for s in workflow.get('steps', []))
        
        complexity = (step_count * 0.3 + dependency_count * 0.7) / max(step_count, 1)
        return min(1.0, complexity)
        
    def _estimate_resources(self, workflow: Dict[str, Any]) -> Dict[str, float]:
        """Estimate resource requirements"""
        base_cpu = 0.1
        base_memory = 0.05
        
        for step in workflow.get('steps', []):
            if step.get('type') == 'compute_intensive':
                base_cpu += 0.2
            if step.get('type') == 'memory_intensive':
                base_memory += 0.15
                
        return {
            'cpu': min(1.0, base_cpu),
            'memory': min(1.0, base_memory),
            'io': 0.1
        }
        
    def _assess_parallelization(self, workflow: Dict[str, Any]) -> float:
        """Assess potential for parallelization"""
        total_steps = len(workflow.get('steps', []))
        parallelizable = sum(1 for s in workflow.get('steps', []) if not s.get('dependencies'))
        
        return parallelizable / max(total_steps, 1)
        
    def _identify_bottlenecks(self, workflow: Dict[str, Any]) -> List[str]:
        """Identify potential bottlenecks"""
        bottlenecks = []
        
        for step in workflow.get('steps', []):
            if len(step.get('dependencies', [])) > 3:
                bottlenecks.append(f"Step {step['name']}: High dependency count")
                
        return bottlenecks
        
    def _predict_execution_time(self, analysis: Dict[str, Any]) -> float:
        """Predict execution time in seconds"""
        base_time = 10.0
        complexity_factor = analysis['complexity'] * 50
        resource_factor = sum(analysis['resource_requirements'].values()) * 20
        
        return base_time + complexity_factor + resource_factor
        
    def _predict_resource_peak(self, analysis: Dict[str, Any]) -> Dict[str, float]:
        """Predict peak resource usage"""
        return {
            'cpu': min(0.9, analysis['resource_requirements']['cpu'] * 1.5),
            'memory': min(0.85, analysis['resource_requirements']['memory'] * 1.8)
        }
        
    def _predict_failure_rate(self, analysis: Dict[str, Any]) -> float:
        """Predict probability of failure"""
        base_rate = 0.05
        
        if analysis['complexity'] > 0.7:
            base_rate += 0.1
        if len(analysis['bottlenecks']) > 2:
            base_rate += 0.15
            
        return min(0.5, base_rate)
        
    def _identify_optimizations(self, analysis: Dict[str, Any]) -> List[str]:
        """Identify optimization opportunities"""
        optimizations = []
        
        if analysis['parallelization_potential'] > 0.3:
            optimizations.append("Enable parallel execution for independent steps")
            
        if analysis['complexity'] > 0.6:
            optimizations.append("Consider splitting into smaller workflows")
            
        if analysis['resource_requirements']['memory'] > 0.7:
            optimizations.append("Implement memory-efficient data processing")
            
        return optimizations


class ResourceOptimizationAgent(WorkflowOptimizationAgentBase):
    """Agent for dynamic resource optimization"""
    
    def __init__(self):
        super().__init__("resource_optimization_agent", max_memory_mb=512)
        self.resource_pool = {
            'cpu': 1.0,
            'memory': 1.0,
            'io': 1.0,
            'network': 1.0
        }
        self.allocation_history = deque(maxlen=500)
        self.optimization_interval = 60  # seconds
        
    async def perform_work(self):
        """Monitor and optimize resource allocation"""
        try:
            # Monitor current resource usage
            current_usage = await self.monitor_resources()
            
            # Check for optimization opportunities
            if await self.should_optimize(current_usage):
                optimization = await self.optimize_allocation(current_usage)
                
                if optimization['success']:
                    self.metrics['optimizations_applied'] += 1
                    self.metrics['performance_improvements'].append(
                        optimization['improvement']
                    )
                    
            # Store allocation history
            self.allocation_history.append({
                'timestamp': datetime.now().isoformat(),
                'usage': current_usage,
                'pool': self.resource_pool.copy()
            })
            
        except Exception as e:
            self.log(f"Error in resource optimization: {e}")
            
    async def monitor_resources(self) -> Dict[str, float]:
        """Monitor current system resource usage"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return {
            'cpu': cpu_percent / 100.0,
            'memory': memory.percent / 100.0,
            'disk': disk.percent / 100.0,
            'network': await self._estimate_network_usage()
        }
        
    async def should_optimize(self, usage: Dict[str, float]) -> bool:
        """Determine if optimization is needed"""
        # Check if any resource is over 80% utilized
        if any(v > 0.8 for v in usage.values()):
            return True
            
        # Check if resources are underutilized (under 20%)
        if all(v < 0.2 for v in usage.values()):
            return True
            
        return False
        
    async def optimize_allocation(self, usage: Dict[str, float]) -> Dict[str, Any]:
        """Optimize resource allocation based on usage"""
        optimization = {
            'success': False,
            'actions': [],
            'improvement': 0.0
        }
        
        try:
            # Rebalance overutilized resources
            for resource, utilization in usage.items():
                if utilization > 0.8:
                    # Increase allocation
                    old_value = self.resource_pool[resource]
                    self.resource_pool[resource] = min(1.0, old_value * 1.2)
                    
                    optimization['actions'].append(
                        f"Increased {resource} allocation by 20%"
                    )
                    
                elif utilization < 0.2:
                    # Decrease allocation to free resources
                    old_value = self.resource_pool[resource]
                    self.resource_pool[resource] = max(0.1, old_value * 0.8)
                    
                    optimization['actions'].append(
                        f"Decreased {resource} allocation by 20%"
                    )
                    
            if optimization['actions']:
                optimization['success'] = True
                optimization['improvement'] = self._calculate_improvement(usage)
                
                # Save optimization details
                await self._save_optimization(optimization)
                
        except Exception as e:
            self.log(f"Optimization failed: {e}")
            
        return optimization
        
    async def _estimate_network_usage(self) -> float:
        """Estimate network usage"""
        # Simplified estimation
        return 0.3
        
    def _calculate_improvement(self, usage: Dict[str, float]) -> float:
        """Calculate optimization improvement score"""
        # Simple scoring based on resource balance
        variance = np.var(list(usage.values()))
        return max(0, 1 - variance)
        
    async def _save_optimization(self, optimization: Dict[str, Any]):
        """Save optimization details"""
        optimization_file = self.data_path / f"optimization_{int(time.time())}.json"
        
        with open(optimization_file, 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'optimization': optimization,
                'resource_pool': self.resource_pool
            }, f, indent=2)


class WorkflowPatternRecognitionAgent(WorkflowOptimizationAgentBase):
    """Agent for recognizing and learning workflow patterns"""
    
    def __init__(self):
        super().__init__("pattern_recognition_agent", max_memory_mb=640)
        self.patterns = defaultdict(list)
        self.pattern_threshold = 0.7
        self.learning_rate = 0.1
        
    async def perform_work(self):
        """Recognize patterns in workflow execution"""
        try:
            # Get recent workflow executions
            executions = await self.get_recent_executions()
            
            for execution in executions:
                # Extract patterns
                patterns = await self.extract_patterns(execution)
                
                # Learn from patterns
                await self.learn_patterns(patterns)
                
                # Apply pattern-based optimizations
                optimizations = await self.suggest_optimizations(execution, patterns)
                
                if optimizations:
                    await self.save_suggestions(execution['id'], optimizations)
                    
        except Exception as e:
            self.log(f"Error in pattern recognition: {e}")
            
    async def get_recent_executions(self) -> List[Dict[str, Any]]:
        """Get recent workflow executions"""
        executions_file = self.data_path / "recent_executions.json"
        
        if executions_file.exists():
            with open(executions_file, 'r') as f:
                return json.load(f)
        return []
        
    async def extract_patterns(self, execution: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract patterns from workflow execution"""
        patterns = []
        
        # Time-based patterns
        time_pattern = self._analyze_timing_pattern(execution)
        if time_pattern:
            patterns.append(time_pattern)
            
        # Resource usage patterns
        resource_pattern = self._analyze_resource_pattern(execution)
        if resource_pattern:
            patterns.append(resource_pattern)
            
        # Error patterns
        error_pattern = self._analyze_error_pattern(execution)
        if error_pattern:
            patterns.append(error_pattern)
            
        return patterns
        
    async def learn_patterns(self, patterns: List[Dict[str, Any]]):
        """Learn from identified patterns"""
        for pattern in patterns:
            pattern_type = pattern['type']
            
            # Update pattern history
            self.patterns[pattern_type].append(pattern)
            
            # Keep only recent patterns
            if len(self.patterns[pattern_type]) > 100:
                self.patterns[pattern_type] = self.patterns[pattern_type][-100:]
                
    async def suggest_optimizations(self, execution: Dict[str, Any], patterns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Suggest optimizations based on patterns"""
        suggestions = []
        
        for pattern in patterns:
            if pattern['confidence'] > self.pattern_threshold:
                suggestion = self._generate_suggestion(pattern)
                if suggestion:
                    suggestions.append(suggestion)
                    
        return suggestions
        
    async def save_suggestions(self, execution_id: str, suggestions: List[Dict[str, Any]]):
        """Save optimization suggestions"""
        suggestions_file = self.data_path / f"suggestions_{execution_id}.json"
        
        with open(suggestions_file, 'w') as f:
            json.dump({
                'execution_id': execution_id,
                'suggestions': suggestions,
                'timestamp': datetime.now().isoformat()
            }, f, indent=2)
            
    def _analyze_timing_pattern(self, execution: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze timing patterns"""
        steps = execution.get('steps', [])
        
        if not steps:
            return None
            
        # Look for steps that consistently take longer
        slow_steps = [s for s in steps if s.get('duration', 0) > 60]
        
        if slow_steps:
            return {
                'type': 'slow_execution',
                'confidence': 0.8,
                'details': {
                    'slow_steps': [s['name'] for s in slow_steps],
                    'avg_duration': np.mean([s['duration'] for s in slow_steps])
                }
            }
            
        return None
        
    def _analyze_resource_pattern(self, execution: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze resource usage patterns"""
        resource_peaks = execution.get('resource_peaks', {})
        
        if resource_peaks.get('memory', 0) > 0.8:
            return {
                'type': 'high_memory_usage',
                'confidence': 0.9,
                'details': {
                    'peak_memory': resource_peaks['memory'],
                    'affected_steps': execution.get('memory_intensive_steps', [])
                }
            }
            
        return None
        
    def _analyze_error_pattern(self, execution: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze error patterns"""
        errors = execution.get('errors', [])
        
        if len(errors) > 2:
            error_types = [e.get('type') for e in errors]
            most_common = max(set(error_types), key=error_types.count)
            
            return {
                'type': 'recurring_errors',
                'confidence': 0.85,
                'details': {
                    'error_count': len(errors),
                    'most_common_error': most_common,
                    'affected_steps': list(set(e.get('step') for e in errors))
                }
            }
            
        return None
        
    def _generate_suggestion(self, pattern: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Generate optimization suggestion from pattern"""
        pattern_type = pattern['type']
        
        if pattern_type == 'slow_execution':
            return {
                'type': 'performance_optimization',
                'priority': 'high',
                'recommendation': 'Parallelize slow steps or optimize algorithms',
                'expected_improvement': '30-50% execution time reduction',
                'implementation': [
                    'Identify independent steps',
                    'Enable parallel execution',
                    'Consider caching results'
                ]
            }
            
        elif pattern_type == 'high_memory_usage':
            return {
                'type': 'memory_optimization',
                'priority': 'critical',
                'recommendation': 'Implement streaming or chunked processing',
                'expected_improvement': '40-60% memory reduction',
                'implementation': [
                    'Process data in chunks',
                    'Implement garbage collection',
                    'Use memory-efficient data structures'
                ]
            }
            
        elif pattern_type == 'recurring_errors':
            return {
                'type': 'reliability_improvement',
                'priority': 'high',
                'recommendation': 'Implement circuit breaker and retry logic',
                'expected_improvement': '80% error reduction',
                'implementation': [
                    'Add circuit breaker pattern',
                    'Implement exponential backoff',
                    'Add fallback mechanisms'
                ]
            }
            
        return None


class SelfHealingOrchestratorAgent(WorkflowOptimizationAgentBase):
    """Agent for orchestrating self-healing workflows"""
    
    def __init__(self):
        super().__init__("self_healing_orchestrator", max_memory_mb=1024)
        self.healing_strategies = {}
        self.circuit_breakers = {}
        self.recovery_history = deque(maxlen=200)
        
    async def perform_work(self):
        """Monitor and heal failing workflows"""
        try:
            # Check for failing workflows
            failing_workflows = await self.detect_failures()
            
            for workflow in failing_workflows:
                # Attempt healing
                healing_result = await self.heal_workflow(workflow)
                
                if healing_result['success']:
                    self.metrics['errors_prevented'] += 1
                    
                # Record in history
                self.recovery_history.append({
                    'workflow_id': workflow['id'],
                    'timestamp': datetime.now().isoformat(),
                    'result': healing_result
                })
                
            # Update circuit breakers
            await self.update_circuit_breakers()
            
        except Exception as e:
            self.log(f"Error in self-healing: {e}")
            
    async def detect_failures(self) -> List[Dict[str, Any]]:
        """Detect failing workflows"""
        failures_file = self.data_path / "detected_failures.json"
        
        if failures_file.exists():
            with open(failures_file, 'r') as f:
                return json.load(f)
        return []
        
    async def heal_workflow(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Attempt to heal a failing workflow"""
        workflow_id = workflow['id']
        failure_type = workflow.get('failure_type', 'unknown')
        
        # Check circuit breaker
        if self._is_circuit_open(workflow_id):
            return {
                'success': False,
                'reason': 'Circuit breaker open',
                'action': 'none'
            }
            
        # Select healing strategy
        strategy = self._select_healing_strategy(failure_type)
        
        # Apply healing
        try:
            if strategy == 'retry':
                result = await self._retry_workflow(workflow)
            elif strategy == 'rollback':
                result = await self._rollback_workflow(workflow)
            elif strategy == 'reroute':
                result = await self._reroute_workflow(workflow)
            else:
                result = {'success': False, 'reason': 'No suitable strategy'}
                
            # Update circuit breaker
            self._update_circuit_breaker(workflow_id, result['success'])
            
            return result
            
        except Exception as e:
            self.log(f"Healing failed: {e}")
            return {'success': False, 'reason': str(e)}
            
    async def update_circuit_breakers(self):
        """Update circuit breaker states"""
        current_time = datetime.now()
        
        for workflow_id, breaker in list(self.circuit_breakers.items()):
            # Check if breaker should be reset
            if breaker['state'] == 'open':
                time_since_open = (current_time - breaker['opened_at']).seconds
                
                if time_since_open > 300:  # 5 minute timeout
                    breaker['state'] = 'half_open'
                    breaker['failure_count'] = 0
                    self.log(f"Circuit breaker for {workflow_id} moved to half-open")
                    
    def _is_circuit_open(self, workflow_id: str) -> bool:
        """Check if circuit breaker is open"""
        breaker = self.circuit_breakers.get(workflow_id)
        return breaker and breaker['state'] == 'open'
        
    def _select_healing_strategy(self, failure_type: str) -> str:
        """Select appropriate healing strategy"""
        strategies = {
            'timeout': 'retry',
            'resource_exhaustion': 'reroute',
            'data_corruption': 'rollback',
            'network_error': 'retry',
            'unknown': 'retry'
        }
        
        return strategies.get(failure_type, 'retry')
        
    async def _retry_workflow(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Retry failed workflow"""
        self.log(f"Retrying workflow {workflow['id']}")
        
        # Simulate retry
        await asyncio.sleep(2)
        
        # Success rate based on retry count
        retry_count = workflow.get('retry_count', 0)
        success = retry_count < 3
        
        return {
            'success': success,
            'action': 'retry',
            'retry_count': retry_count + 1
        }
        
    async def _rollback_workflow(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Rollback workflow to previous state"""
        self.log(f"Rolling back workflow {workflow['id']}")
        
        # Simulate rollback
        await asyncio.sleep(1)
        
        return {
            'success': True,
            'action': 'rollback',
            'rollback_point': workflow.get('last_checkpoint', 'start')
        }
        
    async def _reroute_workflow(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Reroute workflow to different resources"""
        self.log(f"Rerouting workflow {workflow['id']}")
        
        # Simulate rerouting
        await asyncio.sleep(1)
        
        return {
            'success': True,
            'action': 'reroute',
            'new_route': 'alternative_cluster'
        }
        
    def _update_circuit_breaker(self, workflow_id: str, success: bool):
        """Update circuit breaker state"""
        if workflow_id not in self.circuit_breakers:
            self.circuit_breakers[workflow_id] = {
                'state': 'closed',
                'failure_count': 0,
                'opened_at': None
            }
            
        breaker = self.circuit_breakers[workflow_id]
        
        if success:
            breaker['failure_count'] = 0
            breaker['state'] = 'closed'
        else:
            breaker['failure_count'] += 1
            
            if breaker['failure_count'] >= 5:
                breaker['state'] = 'open'
                breaker['opened_at'] = datetime.now()
                self.log(f"Circuit breaker opened for {workflow_id}")


class RealTimeAnalyticsAgent(WorkflowOptimizationAgentBase):
    """Agent for real-time workflow analytics and monitoring"""
    
    def __init__(self):
        super().__init__("realtime_analytics_agent", max_memory_mb=512)
        self.metrics_buffer = defaultdict(deque)
        self.alert_thresholds = {
            'execution_time': 300,
            'error_rate': 0.1,
            'resource_usage': 0.85
        }
        self.dashboard_data = {}
        
    async def perform_work(self):
        """Collect and analyze real-time metrics"""
        try:
            # Collect metrics
            metrics = await self.collect_metrics()
            
            # Update buffers
            for metric_name, value in metrics.items():
                self.metrics_buffer[metric_name].append({
                    'timestamp': datetime.now().isoformat(),
                    'value': value
                })
                
                # Keep only last 100 entries
                if len(self.metrics_buffer[metric_name]) > 100:
                    self.metrics_buffer[metric_name].popleft()
                    
            # Analyze trends
            trends = await self.analyze_trends()
            
            # Check for alerts
            alerts = await self.check_alerts(metrics)
            
            # Update dashboard
            await self.update_dashboard(metrics, trends, alerts)
            
        except Exception as e:
            self.log(f"Error in analytics: {e}")
            
    async def collect_metrics(self) -> Dict[str, float]:
        """Collect real-time metrics"""
        metrics_file = self.data_path / "current_metrics.json"
        
        if metrics_file.exists():
            with open(metrics_file, 'r') as f:
                return json.load(f)
                
        # Default metrics
        return {
            'active_workflows': 5,
            'avg_execution_time': 120,
            'error_rate': 0.05,
            'cpu_usage': 0.65,
            'memory_usage': 0.72
        }
        
    async def analyze_trends(self) -> Dict[str, Any]:
        """Analyze metric trends"""
        trends = {}
        
        for metric_name, buffer in self.metrics_buffer.items():
            if len(buffer) > 10:
                values = [item['value'] for item in list(buffer)[-10:]]
                
                trends[metric_name] = {
                    'direction': self._calculate_trend_direction(values),
                    'rate_of_change': self._calculate_rate_of_change(values),
                    'prediction': self._predict_next_value(values)
                }
                
        return trends
        
    async def check_alerts(self, metrics: Dict[str, float]) -> List[Dict[str, Any]]:
        """Check for alert conditions"""
        alerts = []
        
        for metric, threshold in self.alert_thresholds.items():
            if metric in metrics and metrics[metric] > threshold:
                alerts.append({
                    'metric': metric,
                    'value': metrics[metric],
                    'threshold': threshold,
                    'severity': 'high' if metrics[metric] > threshold * 1.2 else 'medium',
                    'timestamp': datetime.now().isoformat()
                })
                
        return alerts
        
    async def update_dashboard(self, metrics: Dict[str, float], trends: Dict[str, Any], alerts: List[Dict[str, Any]]):
        """Update dashboard data"""
        self.dashboard_data = {
            'timestamp': datetime.now().isoformat(),
            'metrics': metrics,
            'trends': trends,
            'alerts': alerts,
            'summary': {
                'health_score': self._calculate_health_score(metrics),
                'optimization_potential': self._calculate_optimization_potential(trends),
                'risk_level': 'high' if len(alerts) > 2 else 'medium' if alerts else 'low'
            }
        }
        
        # Save dashboard data
        dashboard_file = self.data_path / "dashboard.json"
        with open(dashboard_file, 'w') as f:
            json.dump(self.dashboard_data, f, indent=2)
            
    def _calculate_trend_direction(self, values: List[float]) -> str:
        """Calculate trend direction"""
        if len(values) < 2:
            return 'stable'
            
        # Simple linear regression
        x = list(range(len(values)))
        slope = np.polyfit(x, values, 1)[0]
        
        if slope > 0.01:
            return 'increasing'
        elif slope < -0.01:
            return 'decreasing'
        else:
            return 'stable'
            
    def _calculate_rate_of_change(self, values: List[float]) -> float:
        """Calculate rate of change"""
        if len(values) < 2:
            return 0.0
            
        return (values[-1] - values[0]) / len(values)
        
    def _predict_next_value(self, values: List[float]) -> float:
        """Predict next value using simple linear extrapolation"""
        if len(values) < 3:
            return values[-1] if values else 0.0
            
        # Fit polynomial and extrapolate
        x = list(range(len(values)))
        coeffs = np.polyfit(x, values, min(2, len(values) - 1))
        poly = np.poly1d(coeffs)
        
        return float(poly(len(values)))
        
    def _calculate_health_score(self, metrics: Dict[str, float]) -> float:
        """Calculate overall system health score"""
        # Simple weighted average
        weights = {
            'error_rate': -2.0,  # Lower is better
            'cpu_usage': -1.0,   # Lower is better
            'memory_usage': -1.0  # Lower is better
        }
        
        score = 1.0
        for metric, weight in weights.items():
            if metric in metrics:
                score += weight * metrics[metric]
                
        return max(0.0, min(1.0, score))
        
    def _calculate_optimization_potential(self, trends: Dict[str, Any]) -> float:
        """Calculate potential for optimization"""
        potential = 0.0
        
        # Check for increasing negative trends
        for metric, trend in trends.items():
            if trend['direction'] == 'increasing' and metric in ['error_rate', 'execution_time']:
                potential += 0.3
            elif trend['direction'] == 'decreasing' and metric in ['throughput']:
                potential += 0.2
                
        return min(1.0, potential)


# Agent factory functions
def create_predictive_performance_agent():
    """Create predictive performance agent"""
    return PredictivePerformanceAgent()


def create_resource_optimization_agent():
    """Create resource optimization agent"""
    return ResourceOptimizationAgent()


def create_pattern_recognition_agent():
    """Create pattern recognition agent"""
    return WorkflowPatternRecognitionAgent()


def create_self_healing_orchestrator():
    """Create self-healing orchestrator agent"""
    return SelfHealingOrchestratorAgent()


def create_realtime_analytics_agent():
    """Create real-time analytics agent"""
    return RealTimeAnalyticsAgent()


# Main entry points for each agent
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        agent_type = sys.argv[1]
        
        if agent_type == "predictive":
            agent = create_predictive_performance_agent()
        elif agent_type == "resource":
            agent = create_resource_optimization_agent()
        elif agent_type == "pattern":
            agent = create_pattern_recognition_agent()
        elif agent_type == "healing":
            agent = create_self_healing_orchestrator()
        elif agent_type == "analytics":
            agent = create_realtime_analytics_agent()
        else:
            print(f"Unknown agent type: {agent_type}")
            sys.exit(1)
            
        asyncio.run(agent.run())
    else:
        print("Usage: python workflow_optimization_agents.py <agent_type>")
        print("Agent types: predictive, resource, pattern, healing, analytics")