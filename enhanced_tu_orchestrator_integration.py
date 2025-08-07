#!/usr/bin/env python3
"""
Enhanced Tu Orchestrator Integration

This module integrates research-based optimizations with the existing Tu orchestrator,
providing enhanced functionality while maintaining backward compatibility.

Key Enhancements:
1. OODA Loop decision-making framework
2. Hungarian algorithm for optimal task assignment
3. Predictive analytics for proactive management
4. Adaptive learning from decision outcomes
5. Performance monitoring and continuous improvement
"""

import asyncio
import logging
import json
import time
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent))

# Import optimization components
from tu_orchestrator_optimization_research import (
    TuOrchestratorOptimizationEngine,
    OODALoopDecisionFramework,
    IntelligentResourceOptimizer,
    PredictiveAnalyticsEngine,
    AdaptiveLearningSystem,
    OptimizationMetrics
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class EnhancedTuConfig:
    """Configuration for Enhanced Tu Orchestrator"""
    enable_ooda_framework: bool = True
    enable_resource_optimization: bool = True
    enable_predictive_analytics: bool = True
    enable_adaptive_learning: bool = True
    decision_timeout_seconds: int = 30
    optimization_interval_minutes: int = 15
    metrics_retention_days: int = 30
    minimum_confidence_threshold: float = 0.7
    max_concurrent_optimizations: int = 3


class EnhancedTuOrchestrator:
    """Enhanced Tu Orchestrator with research-based optimizations"""
    
    def __init__(self, config: Optional[EnhancedTuConfig] = None):
        self.config = config or EnhancedTuConfig()
        self.optimization_engine = TuOrchestratorOptimizationEngine()
        self.ooda_framework = OODALoopDecisionFramework()
        self.resource_optimizer = IntelligentResourceOptimizer()
        self.predictive_engine = PredictiveAnalyticsEngine()
        self.adaptive_learning = AdaptiveLearningSystem()
        
        # State management
        self.current_state = {}
        self.optimization_history = []
        self.performance_metrics = OptimizationMetrics()
        self.active_tasks = {}
        self.agent_pool = {}
        self.decision_cache = {}
        
        # Performance tracking
        self.metrics_history = []
        self.optimization_count = 0
        self.last_optimization_time = None
        
        logger.info("🚀 Enhanced Tu Orchestrator initialized with research-based optimizations")
    
    async def initialize(self) -> bool:
        """Initialize the Enhanced Tu Orchestrator"""
        try:
            logger.info("🔧 Initializing Enhanced Tu Orchestrator components...")
            
            # Initialize state
            self.current_state = {
                'pending_tasks': [],
                'available_agents': [],
                'historical_tasks': [],
                'historical_decisions': [],
                'situation_type': 'initialization',
                'urgency_level': 'medium',
                'available_resources': ['cpu', 'memory', 'network', 'storage'],
                'constraints': [],
                'stakeholders': ['system', 'users', 'administrators']
            }
            
            # Load historical data if available
            await self._load_historical_data()
            
            # Initialize agent pool
            await self._initialize_agent_pool()
            
            # Run initial optimization
            if self.config.enable_resource_optimization:
                await self._run_optimization_cycle()
            
            logger.info("✅ Enhanced Tu Orchestrator initialization complete")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Enhanced Tu Orchestrator: {e}")
            return False
    
    async def handle_task_request(self, task_request: Dict) -> Dict:
        """Handle incoming task request with enhanced decision-making"""
        logger.info(f"📥 Handling task request: {task_request.get('id', 'unknown')}")
        
        start_time = time.time()
        
        try:
            # Step 1: Apply OODA framework for decision-making
            if self.config.enable_ooda_framework:
                ooda_decision = await self._apply_ooda_framework(task_request)
                decision_quality = ooda_decision.get('confidence_level', 0.8)
            else:
                ooda_decision = None
                decision_quality = 0.7
            
            # Step 2: Optimize resource allocation
            if self.config.enable_resource_optimization:
                resource_allocation = await self._optimize_resource_allocation(task_request)
            else:
                resource_allocation = await self._simple_resource_allocation(task_request)
            
            # Step 3: Apply predictive insights
            if self.config.enable_predictive_analytics:
                predictive_adjustments = await self._apply_predictive_insights(task_request)
            else:
                predictive_adjustments = {}
            
            # Step 4: Create execution plan
            execution_plan = await self._create_execution_plan(
                task_request, ooda_decision, resource_allocation, predictive_adjustments
            )
            
            # Step 5: Monitor and adapt
            monitoring_plan = await self._create_monitoring_plan(execution_plan)
            
            # Step 6: Record decision for learning
            decision_record = {
                'task_id': task_request.get('id'),
                'timestamp': time.time(),
                'ooda_decision': ooda_decision,
                'resource_allocation': resource_allocation,
                'execution_plan': execution_plan,
                'decision_quality': decision_quality,
                'factors': self._extract_decision_factors(task_request, ooda_decision)
            }
            
            if self.config.enable_adaptive_learning:
                await self._record_decision(decision_record)
            
            response_time = time.time() - start_time
            
            result = {
                'task_id': task_request.get('id'),
                'status': 'accepted',
                'execution_plan': execution_plan,
                'monitoring_plan': monitoring_plan,
                'estimated_completion': execution_plan.get('estimated_completion'),
                'assigned_agents': execution_plan.get('assigned_agents', []),
                'confidence_score': decision_quality,
                'response_time_ms': response_time * 1000,
                'optimization_applied': True,
                'timestamp': datetime.now().isoformat()
            }
            
            # Add task to active tasks
            self.active_tasks[task_request.get('id')] = {
                'request': task_request,
                'result': result,
                'start_time': time.time(),
                'status': 'active'
            }
            
            logger.info(f"✅ Task request handled successfully in {response_time:.3f}s")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error handling task request: {e}")
            return {
                'task_id': task_request.get('id'),
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def _apply_ooda_framework(self, task_request: Dict) -> Dict:
        """Apply OODA Loop framework for decision-making"""
        situation = {
            'type': task_request.get('type', 'task_execution'),
            'urgency': task_request.get('priority', 'medium'),
            'resources': task_request.get('required_resources', []),
            'constraints': task_request.get('constraints', []),
            'stakeholders': task_request.get('stakeholders', [])
        }
        
        return await self.ooda_framework.execute_ooda_cycle(situation)
    
    async def _optimize_resource_allocation(self, task_request: Dict) -> Dict:
        """Optimize resource allocation using Hungarian algorithm"""
        # Prepare task list
        tasks = [task_request]
        
        # Get available agents
        available_agents = list(self.agent_pool.values())
        
        # Apply optimization
        optimization_result = self.resource_optimizer.optimize_task_assignment(tasks, available_agents)
        
        return {
            'algorithm': 'hungarian',
            'assignments': optimization_result.get('assignments', []),
            'efficiency_score': optimization_result.get('expected_efficiency_gain', 0.25),
            'optimization_applied': True
        }
    
    async def _simple_resource_allocation(self, task_request: Dict) -> Dict:
        """Simple resource allocation fallback"""
        required_capabilities = task_request.get('required_capabilities', [])
        
        # Find best matching agent
        best_agent = None
        best_score = 0
        
        for agent_id, agent_info in self.agent_pool.items():
            agent_capabilities = set(agent_info.get('capabilities', []))
            required_set = set(required_capabilities)
            
            if required_set:
                match_score = len(required_set.intersection(agent_capabilities)) / len(required_set)
            else:
                match_score = 1.0
            
            current_load = agent_info.get('current_load', 0)
            final_score = match_score * (1.0 - current_load * 0.5)
            
            if final_score > best_score:
                best_score = final_score
                best_agent = agent_id
        
        return {
            'algorithm': 'simple_matching',
            'assigned_agent': best_agent,
            'match_score': best_score,
            'optimization_applied': False
        }
    
    async def _apply_predictive_insights(self, task_request: Dict) -> Dict:
        """Apply predictive analytics insights"""
        # Get historical data for prediction
        historical_tasks = self.current_state.get('historical_tasks', [])
        
        if len(historical_tasks) < 3:
            return {'predictions_available': False, 'reason': 'insufficient_data'}
        
        # Analyze patterns
        predictions = self.predictive_engine.analyze_patterns(historical_tasks)
        
        # Extract actionable insights
        adjustments = {}
        
        # Time-based adjustments
        peak_hour = predictions.get('time_patterns', {}).get('peak_hour')
        current_hour = datetime.now().hour
        
        if peak_hour and abs(current_hour - peak_hour) <= 1:
            adjustments['peak_time_detected'] = True
            adjustments['recommended_resources'] = 'scale_up'
        
        # Resource-based adjustments
        resource_trend = predictions.get('resource_patterns', {}).get('resource_efficiency_trend')
        if resource_trend == 'needs_optimization':
            adjustments['resource_optimization_needed'] = True
            adjustments['recommended_action'] = 'optimize_resource_allocation'
        
        # Failure prevention
        failure_rate = predictions.get('failure_patterns', {}).get('failure_rate', 0)
        if failure_rate > 0.1:
            adjustments['failure_risk_high'] = True
            adjustments['recommended_action'] = 'add_redundancy'
        
        return {
            'predictions_available': True,
            'adjustments': adjustments,
            'recommendations': predictions.get('recommendations', [])
        }
    
    async def _create_execution_plan(self, task_request: Dict, ooda_decision: Optional[Dict], 
                                   resource_allocation: Dict, predictive_adjustments: Dict) -> Dict:
        """Create comprehensive execution plan"""
        
        # Base execution plan
        plan = {
            'task_id': task_request.get('id'),
            'execution_strategy': 'optimized',
            'phases': [],
            'estimated_duration': task_request.get('estimated_duration', 3600),
            'priority': task_request.get('priority', 'medium')
        }
        
        # Add resource allocation
        if resource_allocation.get('optimization_applied'):
            assignments = resource_allocation.get('assignments', [])
            if assignments:
                plan['assigned_agents'] = [a.get('agent_id') for a in assignments]
                plan['efficiency_score'] = resource_allocation.get('efficiency_score', 0.8)
        else:
            assigned_agent = resource_allocation.get('assigned_agent')
            if assigned_agent:
                plan['assigned_agents'] = [assigned_agent]
                plan['efficiency_score'] = resource_allocation.get('match_score', 0.7)
        
        # Apply OODA decision framework
        if ooda_decision:
            ooda_plan = ooda_decision.get('action_plan', {})
            plan['immediate_actions'] = ooda_plan.get('immediate_actions', [])
            plan['monitoring_frequency'] = ooda_plan.get('monitoring_plan', {}).get('monitoring_frequency', 'every_10_minutes')
            plan['adaptation_triggers'] = ooda_plan.get('adaptation_triggers', [])
        
        # Apply predictive adjustments
        if predictive_adjustments.get('predictions_available'):
            adjustments = predictive_adjustments.get('adjustments', {})
            
            if adjustments.get('peak_time_detected'):
                plan['resource_scaling'] = 'increased'
                plan['estimated_duration'] = plan['estimated_duration'] * 0.8  # Faster with more resources
            
            if adjustments.get('failure_risk_high'):
                plan['redundancy_enabled'] = True
                plan['backup_agents'] = self._get_backup_agents(plan.get('assigned_agents', []))
        
        # Calculate estimated completion
        start_time = datetime.now()
        completion_time = start_time + timedelta(seconds=plan['estimated_duration'])
        plan['estimated_completion'] = completion_time.isoformat()
        
        # Add execution phases
        plan['phases'] = [
            {'name': 'initialization', 'duration': plan['estimated_duration'] * 0.1, 'status': 'pending'},
            {'name': 'execution', 'duration': plan['estimated_duration'] * 0.7, 'status': 'pending'},
            {'name': 'validation', 'duration': plan['estimated_duration'] * 0.15, 'status': 'pending'},
            {'name': 'completion', 'duration': plan['estimated_duration'] * 0.05, 'status': 'pending'}
        ]
        
        return plan
    
    async def _create_monitoring_plan(self, execution_plan: Dict) -> Dict:
        """Create monitoring plan for execution"""
        return {
            'monitoring_enabled': True,
            'check_interval': '30s',
            'metrics_to_track': [
                'progress_percentage',
                'resource_utilization',
                'error_count',
                'performance_metrics'
            ],
            'alert_thresholds': {
                'progress_delay': 0.2,  # 20% behind schedule
                'resource_utilization': 0.9,  # 90% resource usage
                'error_rate': 0.05  # 5% error rate
            },
            'escalation_rules': [
                {'condition': 'progress_delay > 0.3', 'action': 'add_resources'},
                {'condition': 'error_rate > 0.1', 'action': 'investigate_immediately'},
                {'condition': 'resource_utilization > 0.95', 'action': 'scale_resources'}
            ],
            'reporting_frequency': execution_plan.get('monitoring_frequency', 'every_10_minutes')
        }
    
    def _extract_decision_factors(self, task_request: Dict, ooda_decision: Optional[Dict]) -> List[str]:
        """Extract factors that influenced the decision"""
        factors = []
        
        # Task-based factors
        if task_request.get('priority') == 'high':
            factors.append('high_priority')
        
        if task_request.get('urgency') == 'critical':
            factors.append('critical_urgency')
        
        if len(task_request.get('required_capabilities', [])) > 3:
            factors.append('complex_requirements')
        
        # OODA-based factors
        if ooda_decision:
            decision_confidence = ooda_decision.get('confidence_level', 0)
            if decision_confidence > 0.9:
                factors.append('high_confidence_decision')
            elif decision_confidence < 0.6:
                factors.append('uncertain_decision')
            
            approach = ooda_decision.get('decision', {}).get('chosen_approach', '')
            if 'fast' in approach or 'immediate' in approach:
                factors.append('rapid_response')
        
        return factors
    
    async def _record_decision(self, decision_record: Dict) -> None:
        """Record decision for adaptive learning"""
        self.current_state['historical_decisions'].append(decision_record)
        
        # Limit history size
        max_history = 100
        if len(self.current_state['historical_decisions']) > max_history:
            self.current_state['historical_decisions'] = self.current_state['historical_decisions'][-max_history:]
    
    def _get_backup_agents(self, primary_agents: List[str]) -> List[str]:
        """Get backup agents for redundancy"""
        backup_agents = []
        
        for agent_id in primary_agents:
            # Find agents with similar capabilities
            primary_capabilities = set(self.agent_pool.get(agent_id, {}).get('capabilities', []))
            
            for backup_id, backup_info in self.agent_pool.items():
                if backup_id not in primary_agents and backup_id not in backup_agents:
                    backup_capabilities = set(backup_info.get('capabilities', []))
                    overlap = len(primary_capabilities.intersection(backup_capabilities))
                    
                    if overlap >= len(primary_capabilities) * 0.7:  # 70% capability overlap
                        backup_agents.append(backup_id)
                        break
        
        return backup_agents
    
    async def _initialize_agent_pool(self) -> None:
        """Initialize the agent pool with available agents"""
        self.agent_pool = {
            'code_agent': {
                'id': 'code_agent',
                'capabilities': ['code_generation', 'code_review', 'debugging', 'testing'],
                'current_load': 0.2,
                'status': 'available',
                'performance_score': 0.92
            },
            'deployment_agent': {
                'id': 'deployment_agent', 
                'capabilities': ['deployment', 'infrastructure', 'monitoring', 'scaling'],
                'current_load': 0.3,
                'status': 'available',
                'performance_score': 0.88
            },
            'research_agent': {
                'id': 'research_agent',
                'capabilities': ['research', 'analysis', 'documentation', 'reporting'],
                'current_load': 0.1,
                'status': 'available',
                'performance_score': 0.90
            },
            'workflow_agent': {
                'id': 'workflow_agent',
                'capabilities': ['workflow_design', 'automation', 'integration', 'optimization'],
                'current_load': 0.4,
                'status': 'available',
                'performance_score': 0.87
            },
            'monitoring_agent': {
                'id': 'monitoring_agent',
                'capabilities': ['monitoring', 'alerting', 'metrics', 'performance_analysis'],
                'current_load': 0.15,
                'status': 'available',
                'performance_score': 0.91
            }
        }
        
        self.current_state['available_agents'] = list(self.agent_pool.values())
        logger.info(f"✅ Initialized agent pool with {len(self.agent_pool)} agents")
    
    async def _load_historical_data(self) -> None:
        """Load historical data for learning and prediction"""
        # Simulate historical task data
        historical_tasks = [
            {
                'timestamp': time.time() - 3600 * i,
                'duration': 1800 + (i * 300),
                'cpu_usage': 0.5 + (i * 0.1),
                'memory_usage': 0.4 + (i * 0.05),
                'status': 'success' if i % 4 != 0 else 'failed',
                'failure_reason': 'timeout' if i % 4 == 0 else None,
                'agent_used': f"agent_{i % 3}",
                'task_type': ['code', 'deployment', 'research'][i % 3]
            }
            for i in range(10)
        ]
        
        # Simulate historical decisions
        historical_decisions = [
            {
                'timestamp': time.time() - 3600 * i,
                'outcome': 'success' if i % 3 != 0 else 'failure',
                'factors': ['quick_response', 'optimal_resources'] if i % 3 != 0 else ['insufficient_resources'],
                'decision_time': 5 + (i * 2),
                'confidence': 0.8 + (i * 0.02)
            }
            for i in range(8)
        ]
        
        self.current_state['historical_tasks'] = historical_tasks
        self.current_state['historical_decisions'] = historical_decisions
        
        logger.info(f"✅ Loaded {len(historical_tasks)} historical tasks and {len(historical_decisions)} decisions")
    
    async def _run_optimization_cycle(self) -> Dict:
        """Run a complete optimization cycle"""
        if self.last_optimization_time:
            time_since_last = time.time() - self.last_optimization_time
            if time_since_last < (self.config.optimization_interval_minutes * 60):
                return {'status': 'skipped', 'reason': 'too_soon'}
        
        logger.info("🔄 Running optimization cycle...")
        
        try:
            optimization_result = await self.optimization_engine.optimize_tu_orchestrator(self.current_state)
            
            self.optimization_history.append(optimization_result)
            self.optimization_count += 1
            self.last_optimization_time = time.time()
            
            # Apply optimization insights
            await self._apply_optimization_insights(optimization_result)
            
            logger.info("✅ Optimization cycle completed successfully")
            return optimization_result
            
        except Exception as e:
            logger.error(f"❌ Optimization cycle failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def _apply_optimization_insights(self, optimization_result: Dict) -> None:
        """Apply insights from optimization results"""
        recommendations = optimization_result.get('recommendations', [])
        
        for recommendation in recommendations:
            if 'scale up resources' in recommendation.lower():
                # Adjust agent availability or add capacity
                for agent_id, agent_info in self.agent_pool.items():
                    if agent_info['current_load'] > 0.8:
                        agent_info['current_load'] = max(0.5, agent_info['current_load'] - 0.2)
            
            elif 'error handling' in recommendation.lower():
                # Increase monitoring frequency
                self.config.decision_timeout_seconds = min(60, self.config.decision_timeout_seconds + 5)
    
    async def get_performance_metrics(self) -> Dict:
        """Get comprehensive performance metrics"""
        # Calculate current metrics
        total_tasks = len([t for t in self.active_tasks.values() if t['status'] in ['completed', 'active']])
        successful_tasks = len([t for t in self.active_tasks.values() if t.get('status') == 'completed'])
        
        success_rate = successful_tasks / max(total_tasks, 1)
        
        # Average response time
        response_times = [
            t['result'].get('response_time_ms', 0) 
            for t in self.active_tasks.values() 
            if 'result' in t
        ]
        avg_response_time = sum(response_times) / max(len(response_times), 1)
        
        # Agent utilization
        total_agents = len(self.agent_pool)
        active_agents = len([a for a in self.agent_pool.values() if a['current_load'] > 0.1])
        agent_utilization = active_agents / max(total_agents, 1)
        
        return {
            'system_performance': {
                'total_tasks_processed': total_tasks,
                'success_rate': success_rate,
                'average_response_time_ms': avg_response_time,
                'agent_utilization': agent_utilization,
                'optimization_cycles_run': self.optimization_count
            },
            'optimization_metrics': self.performance_metrics.__dict__ if hasattr(self.performance_metrics, '__dict__') else {},
            'agent_pool_status': {
                agent_id: {
                    'current_load': info['current_load'],
                    'performance_score': info['performance_score'],
                    'status': info['status']
                }
                for agent_id, info in self.agent_pool.items()
            },
            'recent_optimizations': self.optimization_history[-5:] if self.optimization_history else [],
            'timestamp': datetime.now().isoformat()
        }
    
    async def force_optimization(self) -> Dict:
        """Force an optimization cycle regardless of timing"""
        logger.info("🔧 Forcing optimization cycle...")
        self.last_optimization_time = None  # Reset timing constraint
        return await self._run_optimization_cycle()
    
    async def update_task_status(self, task_id: str, status: str, outcome_data: Optional[Dict] = None) -> bool:
        """Update task status and learn from outcome"""
        if task_id not in self.active_tasks:
            logger.warning(f"⚠️ Task {task_id} not found in active tasks")
            return False
        
        task_info = self.active_tasks[task_id]
        task_info['status'] = status
        task_info['completion_time'] = time.time()
        
        if outcome_data:
            task_info['outcome'] = outcome_data
        
        # Record for learning if task is completed
        if status in ['completed', 'failed'] and self.config.enable_adaptive_learning:
            await self._record_task_outcome(task_id, task_info)
        
        logger.info(f"✅ Updated task {task_id} status to {status}")
        return True
    
    async def _record_task_outcome(self, task_id: str, task_info: Dict) -> None:
        """Record task outcome for adaptive learning"""
        outcome_record = {
            'task_id': task_id,
            'timestamp': task_info.get('completion_time', time.time()),
            'duration': task_info.get('completion_time', time.time()) - task_info.get('start_time', time.time()),
            'status': task_info['status'],
            'assigned_agents': task_info.get('result', {}).get('assigned_agents', []),
            'confidence_score': task_info.get('result', {}).get('confidence_score', 0.7),
            'outcome_data': task_info.get('outcome', {})
        }
        
        self.current_state['historical_tasks'].append(outcome_record)
        
        # Update decision records with outcomes
        for decision in self.current_state['historical_decisions']:
            if decision.get('task_id') == task_id:
                decision['outcome'] = task_info['status']
                decision['actual_duration'] = outcome_record['duration']
                break


async def demonstrate_enhanced_tu_orchestrator():
    """Demonstrate the enhanced Tu orchestrator"""
    
    print("🎯 ENHANCED TU ORCHESTRATOR DEMONSTRATION")
    print("=" * 55)
    print("Research-based optimization integration with Tu")
    print()
    
    # Initialize enhanced orchestrator
    config = EnhancedTuConfig(
        enable_ooda_framework=True,
        enable_resource_optimization=True,
        enable_predictive_analytics=True,
        enable_adaptive_learning=True,
        optimization_interval_minutes=5
    )
    
    enhanced_tu = EnhancedTuOrchestrator(config)
    
    # Initialize
    init_success = await enhanced_tu.initialize()
    print(f"✅ Enhanced Tu Orchestrator initialized: {init_success}")
    
    # Demonstrate task handling
    print("\n📋 TASK HANDLING DEMONSTRATION:")
    
    # Test task 1: Code generation
    task1 = {
        'id': 'task_code_gen_001',
        'type': 'code_generation',
        'priority': 'high',
        'required_capabilities': ['code_generation', 'testing'],
        'estimated_duration': 1800,
        'description': 'Generate API endpoint with unit tests',
        'stakeholders': ['development_team', 'product_manager']
    }
    
    result1 = await enhanced_tu.handle_task_request(task1)
    print(f"Task 1 Result: {result1['status']}")
    print(f"  Assigned Agents: {result1.get('assigned_agents', [])}")
    print(f"  Confidence: {result1.get('confidence_score', 0):.1%}")
    print(f"  Response Time: {result1.get('response_time_ms', 0):.1f}ms")
    
    # Test task 2: Deployment
    task2 = {
        'id': 'task_deploy_002',
        'type': 'deployment',
        'priority': 'critical',
        'required_capabilities': ['deployment', 'monitoring'],
        'estimated_duration': 900,
        'description': 'Deploy production hotfix',
        'constraints': ['minimal_downtime', 'rollback_ready']
    }
    
    result2 = await enhanced_tu.handle_task_request(task2)
    print(f"Task 2 Result: {result2['status']}")
    print(f"  Optimization Applied: {result2.get('optimization_applied', False)}")
    print(f"  Estimated Completion: {result2.get('estimated_completion', 'Unknown')}")
    
    # Force optimization cycle
    print("\n🔄 OPTIMIZATION CYCLE:")
    optimization_result = await enhanced_tu.force_optimization()
    print(f"Optimization Status: {optimization_result.get('status', 'completed')}")
    
    if 'optimization_metrics' in optimization_result:
        metrics = optimization_result['optimization_metrics']
        print("Optimization Metrics:")
        for metric, value in metrics.items():
            if isinstance(value, (int, float)):
                print(f"  {metric}: {value:.1%}" if value <= 1 else f"  {metric}: {value:.1f}")
    
    # Get performance metrics
    print("\n📊 PERFORMANCE METRICS:")
    performance = await enhanced_tu.get_performance_metrics()
    
    system_perf = performance['system_performance']
    print(f"Total Tasks Processed: {system_perf['total_tasks_processed']}")
    print(f"Success Rate: {system_perf['success_rate']:.1%}")
    print(f"Average Response Time: {system_perf['average_response_time_ms']:.1f}ms")
    print(f"Agent Utilization: {system_perf['agent_utilization']:.1%}")
    print(f"Optimization Cycles: {system_perf['optimization_cycles_run']}")
    
    # Update task statuses
    print("\n📝 TASK STATUS UPDATES:")
    await enhanced_tu.update_task_status('task_code_gen_001', 'completed', {'quality_score': 0.92})
    await enhanced_tu.update_task_status('task_deploy_002', 'completed', {'deployment_success': True})
    
    print("✅ Task statuses updated for learning")
    
    # Final performance check
    final_performance = await enhanced_tu.get_performance_metrics()
    final_success_rate = final_performance['system_performance']['success_rate']
    print(f"Final Success Rate: {final_success_rate:.1%}")
    
    print("\n🎉 ENHANCED TU ORCHESTRATOR DEMONSTRATION COMPLETE!")
    print("=" * 55)
    print("🎯 KEY ENHANCEMENTS DEMONSTRATED:")
    print("✅ OODA Loop decision-making framework")
    print("✅ Hungarian algorithm resource optimization")
    print("✅ Predictive analytics integration")
    print("✅ Adaptive learning from outcomes")
    print("✅ Comprehensive performance monitoring")
    print("✅ Research-based continuous improvement")
    
    return enhanced_tu


if __name__ == "__main__":
    asyncio.run(demonstrate_enhanced_tu_orchestrator())