#!/usr/bin/env python3
"""
Advanced LangGraph Orchestrator Implementation
Production-ready multi-agent workflow orchestration system based on 2024 best practices
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Union, TypeVar, Generic
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import hashlib
import time
import uuid
from collections import defaultdict, deque
import concurrent.futures
from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ========== Type Definitions ==========

T = TypeVar('T')

class NodeType(Enum):
    """Types of nodes in the workflow graph"""
    AGENT = "agent"
    ORCHESTRATOR = "orchestrator" 
    WORKER = "worker"
    GATEWAY = "gateway"
    SYNTHESIZER = "synthesizer"
    VALIDATOR = "validator"
    TRANSFORMER = "transformer"

class ExecutionStatus(Enum):
    """Execution status states"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    PAUSED = "paused"

class MessageType(Enum):
    """Message types for inter-agent communication"""
    TASK = "task"
    RESULT = "result"
    STATUS = "status"
    ERROR = "error"
    COORDINATION = "coordination"
    FEEDBACK = "feedback"

# ========== Core Data Structures ==========

@dataclass
class AgentMessage:
    """Message between agents in the workflow"""
    id: str
    type: MessageType
    sender: str
    recipient: str
    content: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class WorkflowState:
    """State of the entire workflow execution"""
    execution_id: str
    graph_id: str
    status: ExecutionStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    current_node: Optional[str] = None
    shared_memory: Dict[str, Any] = field(default_factory=dict)
    message_history: List[AgentMessage] = field(default_factory=list)
    node_states: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    metrics: Dict[str, Any] = field(default_factory=dict)
    error_log: List[str] = field(default_factory=list)

@dataclass
class NodeDefinition:
    """Definition of a node in the workflow graph"""
    id: str
    name: str
    type: NodeType
    config: Dict[str, Any]
    capabilities: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    timeout: int = 300  # 5 minutes default
    retry_count: int = 3
    parallel_execution: bool = False
    priority: int = 0  # Higher number = higher priority

@dataclass
class EdgeDefinition:
    """Definition of an edge connecting workflow nodes"""
    id: str
    source: str
    target: str
    condition: Optional[str] = None  # Python expression for conditional routing
    weight: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class GraphDefinition:
    """Complete workflow graph definition"""
    id: str
    name: str
    version: str
    nodes: List[NodeDefinition]
    edges: List[EdgeDefinition]
    config: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

# ========== Agent Framework ==========

class BaseAgent(ABC):
    """Abstract base class for all agents"""
    
    def __init__(self, agent_id: str, config: Dict[str, Any]):
        self.agent_id = agent_id
        self.config = config
        self.state = {}
        self.capabilities = config.get('capabilities', [])
        self.logger = logging.getLogger(f"agent.{agent_id}")
        
    @abstractmethod
    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the agent's task"""
        pass
        
    async def initialize(self) -> None:
        """Initialize the agent"""
        self.logger.info(f"Initializing agent {self.agent_id}")
        
    async def cleanup(self) -> None:
        """Cleanup agent resources"""
        self.logger.info(f"Cleaning up agent {self.agent_id}")
        
    def get_capabilities(self) -> List[str]:
        """Get agent capabilities"""
        return self.capabilities
        
    def update_state(self, updates: Dict[str, Any]) -> None:
        """Update agent state"""
        self.state.update(updates)

class TaskAnalyzerAgent(BaseAgent):
    """Agent specialized in analyzing and decomposing tasks"""
    
    def __init__(self, agent_id: str, config: Dict[str, Any]):
        super().__init__(agent_id, config)
        self.capabilities = ['task_analysis', 'complexity_assessment', 'decomposition']
        
    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze task complexity and requirements"""
        
        task_description = task.get('description', '')
        
        # Analyze task complexity
        complexity_score = self._calculate_complexity(task_description)
        
        # Extract required capabilities
        required_capabilities = self._extract_capabilities(task_description)
        
        # Estimate resources
        resource_estimation = self._estimate_resources(task_description, complexity_score)
        
        # Generate subtasks
        subtasks = self._decompose_task(task_description, complexity_score)
        
        result = {
            'analysis_id': str(uuid.uuid4()),
            'complexity_score': complexity_score,
            'required_capabilities': required_capabilities,
            'resource_estimation': resource_estimation,
            'subtasks': subtasks,
            'priority': task.get('priority', 'medium'),
            'estimated_duration': resource_estimation.get('duration_minutes', 60),
            'confidence': 0.85
        }
        
        self.logger.info(f"Analyzed task with complexity {complexity_score:.2f}")
        return result
        
    def _calculate_complexity(self, task_description: str) -> float:
        """Calculate task complexity score (0.0 - 1.0)"""
        complexity_indicators = [
            ('integration', 0.3), ('architecture', 0.4), ('machine learning', 0.5),
            ('distributed', 0.4), ('real-time', 0.3), ('security', 0.3),
            ('scalability', 0.4), ('optimization', 0.3), ('complex', 0.2),
            ('advanced', 0.2), ('enterprise', 0.3), ('production', 0.2)
        ]
        
        base_complexity = 0.1
        task_lower = task_description.lower()
        
        for indicator, weight in complexity_indicators:
            if indicator in task_lower:
                base_complexity += weight
                
        # Factor in length and sentence complexity
        length_factor = min(len(task_description) / 1000, 0.2)
        sentence_count = task_description.count('.') + task_description.count('!') + task_description.count('?')
        sentence_factor = min(sentence_count / 10, 0.1)
        
        total_complexity = base_complexity + length_factor + sentence_factor
        return min(total_complexity, 1.0)
        
    def _extract_capabilities(self, task_description: str) -> List[str]:
        """Extract required capabilities from task description"""
        capability_keywords = {
            'research': ['research', 'analyze', 'investigate', 'study', 'examine'],
            'coding': ['code', 'develop', 'implement', 'program', 'build', 'create'],
            'data_processing': ['data', 'process', 'etl', 'transform', 'analyze', 'database'],
            'testing': ['test', 'validate', 'verify', 'qa', 'quality', 'check'],
            'deployment': ['deploy', 'release', 'publish', 'launch', 'production'],
            'design': ['design', 'ui', 'ux', 'interface', 'user', 'experience'],
            'documentation': ['document', 'write', 'manual', 'guide', 'readme'],
            'monitoring': ['monitor', 'track', 'observe', 'metrics', 'logging'],
            'security': ['security', 'auth', 'encryption', 'secure', 'protect']
        }
        
        required = []
        task_lower = task_description.lower()
        
        for capability, keywords in capability_keywords.items():
            if any(keyword in task_lower for keyword in keywords):
                required.append(capability)
                
        return required or ['general']
        
    def _estimate_resources(self, task_description: str, complexity: float) -> Dict[str, Any]:
        """Estimate required resources"""
        base_duration = 30  # minutes
        complexity_multiplier = 1 + (complexity * 3)  # 1x to 4x multiplier
        
        word_count = len(task_description.split())
        duration_minutes = int(base_duration * complexity_multiplier * (1 + word_count / 100))
        
        return {
            'duration_minutes': duration_minutes,
            'estimated_agents': max(1, int(complexity * 5)),
            'memory_mb': max(512, int(complexity * 2048)),
            'cpu_cores': max(1, int(complexity * 4))
        }
        
    def _decompose_task(self, task_description: str, complexity: float) -> List[Dict[str, Any]]:
        """Decompose task into subtasks"""
        if complexity < 0.3:
            return [{'description': task_description, 'priority': 'high'}]
            
        # Simple decomposition based on common patterns
        subtasks = []
        
        if 'research' in task_description.lower():
            subtasks.append({
                'description': 'Conduct research and gather requirements',
                'capability': 'research',
                'priority': 'high',
                'estimated_duration': 20
            })
            
        if any(word in task_description.lower() for word in ['design', 'architecture']):
            subtasks.append({
                'description': 'Design system architecture',
                'capability': 'design',
                'priority': 'high',
                'estimated_duration': 30
            })
            
        if any(word in task_description.lower() for word in ['code', 'implement', 'develop']):
            subtasks.append({
                'description': 'Implement core functionality',
                'capability': 'coding',
                'priority': 'medium',
                'estimated_duration': 60
            })
            
        if 'test' in task_description.lower():
            subtasks.append({
                'description': 'Test and validate implementation',
                'capability': 'testing',
                'priority': 'medium',
                'estimated_duration': 30
            })
            
        if 'deploy' in task_description.lower():
            subtasks.append({
                'description': 'Deploy to production environment',
                'capability': 'deployment',
                'priority': 'low',
                'estimated_duration': 20
            })
            
        return subtasks or [{'description': task_description, 'priority': 'medium'}]

class AgentSelectorAgent(BaseAgent):
    """Agent specialized in selecting and allocating other agents"""
    
    def __init__(self, agent_id: str, config: Dict[str, Any]):
        super().__init__(agent_id, config)
        self.capabilities = ['agent_selection', 'resource_allocation', 'load_balancing']
        self.available_agents = config.get('available_agents', {})
        
    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Select optimal agents for task execution"""
        
        required_capabilities = task.get('required_capabilities', [])
        subtasks = task.get('subtasks', [])
        resource_estimation = task.get('resource_estimation', {})
        
        # Select agents based on capabilities
        selected_agents = self._select_agents_by_capability(required_capabilities)
        
        # Allocate agents to subtasks
        agent_allocation = self._allocate_agents_to_subtasks(selected_agents, subtasks)
        
        # Calculate load balancing
        load_distribution = self._calculate_load_distribution(agent_allocation, resource_estimation)
        
        result = {
            'selection_id': str(uuid.uuid4()),
            'selected_agents': selected_agents,
            'agent_allocation': agent_allocation,
            'load_distribution': load_distribution,
            'total_agents': len(selected_agents),
            'parallel_execution_plan': self._create_execution_plan(agent_allocation),
            'confidence': 0.92
        }
        
        self.logger.info(f"Selected {len(selected_agents)} agents for execution")
        return result
        
    def _select_agents_by_capability(self, required_capabilities: List[str]) -> List[Dict[str, Any]]:
        """Select agents based on required capabilities"""
        agent_mapping = {
            'research': {'type': 'research_agent', 'specialization': 'information_gathering'},
            'coding': {'type': 'code_agent', 'specialization': 'software_development'},
            'data_processing': {'type': 'data_agent', 'specialization': 'data_analysis'},
            'testing': {'type': 'test_agent', 'specialization': 'quality_assurance'},
            'deployment': {'type': 'deployment_agent', 'specialization': 'system_deployment'},
            'design': {'type': 'design_agent', 'specialization': 'system_design'},
            'documentation': {'type': 'doc_agent', 'specialization': 'documentation'},
            'monitoring': {'type': 'monitor_agent', 'specialization': 'system_monitoring'},
            'security': {'type': 'security_agent', 'specialization': 'security_analysis'}
        }
        
        selected = []
        for capability in required_capabilities:
            if capability in agent_mapping:
                agent_info = agent_mapping[capability].copy()
                agent_info.update({
                    'id': f"{capability}_agent_{int(time.time())}",
                    'capability': capability,
                    'status': 'available',
                    'load': 0.0
                })
                selected.append(agent_info)
                
        # Always include a coordinator agent for complex tasks
        if len(selected) > 1:
            selected.append({
                'id': f"coordinator_{int(time.time())}",
                'type': 'coordinator_agent',
                'capability': 'coordination',
                'specialization': 'task_coordination',
                'status': 'available',
                'load': 0.0
            })
            
        return selected
        
    def _allocate_agents_to_subtasks(
        self,
        agents: List[Dict[str, Any]],
        subtasks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Allocate agents to specific subtasks"""
        allocation = {
            'assignments': [],
            'parallel_groups': [],
            'sequential_steps': []
        }
        
        # Create capability lookup
        agent_capabilities = {
            agent['capability']: agent for agent in agents if agent['type'] != 'coordinator_agent'
        }
        
        current_parallel_group = []
        
        for i, subtask in enumerate(subtasks):
            required_capability = subtask.get('capability', 'general')
            
            # Find suitable agent
            assigned_agent = agent_capabilities.get(required_capability)
            if not assigned_agent:
                # Fallback to general agent
                assigned_agent = {
                    'id': f"general_agent_{i}",
                    'type': 'general_agent',
                    'capability': 'general'
                }
                
            assignment = {
                'subtask_id': i,
                'subtask': subtask,
                'agent': assigned_agent,
                'execution_order': i,
                'dependencies': []
            }
            
            allocation['assignments'].append(assignment)
            
            # Group parallel tasks
            if subtask.get('priority') in ['high', 'medium']:
                current_parallel_group.append(assignment)
            else:
                if current_parallel_group:
                    allocation['parallel_groups'].append(current_parallel_group)
                    current_parallel_group = []
                allocation['sequential_steps'].append(assignment)
                
        # Add any remaining parallel group
        if current_parallel_group:
            allocation['parallel_groups'].append(current_parallel_group)
            
        return allocation
        
    def _calculate_load_distribution(
        self,
        allocation: Dict[str, Any],
        resource_estimation: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate load distribution across agents"""
        total_duration = resource_estimation.get('duration_minutes', 60)
        assignments = allocation.get('assignments', [])
        
        agent_loads = defaultdict(list)
        
        for assignment in assignments:
            agent_id = assignment['agent']['id']
            subtask_duration = assignment['subtask'].get('estimated_duration', total_duration / len(assignments))
            agent_loads[agent_id].append(subtask_duration)
            
        distribution = {}
        for agent_id, durations in agent_loads.items():
            distribution[agent_id] = {
                'total_duration': sum(durations),
                'task_count': len(durations),
                'average_task_duration': sum(durations) / len(durations),
                'load_percentage': sum(durations) / total_duration * 100
            }
            
        return distribution
        
    def _create_execution_plan(self, allocation: Dict[str, Any]) -> Dict[str, Any]:
        """Create detailed execution plan"""
        plan = {
            'phases': [],
            'estimated_total_time': 0,
            'parallel_efficiency': 0.0
        }
        
        # Process parallel groups
        for i, group in enumerate(allocation.get('parallel_groups', [])):
            phase = {
                'phase_id': f"parallel_phase_{i}",
                'type': 'parallel',
                'tasks': [assignment['subtask'] for assignment in group],
                'agents': [assignment['agent'] for assignment in group],
                'estimated_duration': max(
                    assignment['subtask'].get('estimated_duration', 30)
                    for assignment in group
                )
            }
            plan['phases'].append(phase)
            plan['estimated_total_time'] += phase['estimated_duration']
            
        # Process sequential steps
        for i, assignment in enumerate(allocation.get('sequential_steps', [])):
            phase = {
                'phase_id': f"sequential_phase_{i}",
                'type': 'sequential',
                'tasks': [assignment['subtask']],
                'agents': [assignment['agent']],
                'estimated_duration': assignment['subtask'].get('estimated_duration', 30)
            }
            plan['phases'].append(phase)
            plan['estimated_total_time'] += phase['estimated_duration']
            
        # Calculate efficiency
        total_individual_time = sum(
            assignment['subtask'].get('estimated_duration', 30)
            for assignment in allocation.get('assignments', [])
        )
        
        if plan['estimated_total_time'] > 0:
            plan['parallel_efficiency'] = (
                total_individual_time / plan['estimated_total_time']
            ) * 100
            
        return plan

class ResultSynthesizerAgent(BaseAgent):
    """Agent specialized in synthesizing results from multiple sources"""
    
    def __init__(self, agent_id: str, config: Dict[str, Any]):
        super().__init__(agent_id, config)
        self.capabilities = ['result_synthesis', 'conflict_resolution', 'quality_assessment']
        
    async def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize results from multiple agents"""
        
        agent_results = task.get('agent_results', [])
        synthesis_method = task.get('synthesis_method', 'weighted_average')
        
        # Collect and validate results
        validated_results = self._validate_results(agent_results)
        
        # Resolve conflicts if any
        resolved_results = self._resolve_conflicts(validated_results)
        
        # Synthesize final result
        synthesized = self._synthesize_results(resolved_results, synthesis_method)
        
        # Calculate confidence and quality metrics
        quality_metrics = self._calculate_quality_metrics(resolved_results, synthesized)
        
        result = {
            'synthesis_id': str(uuid.uuid4()),
            'synthesized_result': synthesized,
            'quality_metrics': quality_metrics,
            'input_sources': len(agent_results),
            'validation_passed': all(r.get('valid', True) for r in validated_results),
            'conflicts_resolved': len(validated_results) - len(resolved_results),
            'synthesis_method': synthesis_method,
            'confidence': quality_metrics.get('overall_confidence', 0.8),
            'timestamp': datetime.now().isoformat()
        }
        
        self.logger.info(f"Synthesized results from {len(agent_results)} sources")
        return result
        
    def _validate_results(self, agent_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate individual agent results"""
        validated = []
        
        for result in agent_results:
            validation_score = 0.0
            validation_details = {}
            
            # Check for required fields
            required_fields = ['agent_id', 'result', 'confidence']
            field_score = sum(1 for field in required_fields if field in result)
            validation_details['field_completeness'] = field_score / len(required_fields)
            
            # Check confidence bounds
            confidence = result.get('confidence', 0.5)
            if 0 <= confidence <= 1:
                validation_details['confidence_valid'] = True
                validation_score += 0.3
            else:
                validation_details['confidence_valid'] = False
                
            # Check result content
            result_content = result.get('result', {})
            if isinstance(result_content, dict) and result_content:
                validation_details['content_present'] = True
                validation_score += 0.4
            else:
                validation_details['content_present'] = False
                
            # Check for errors
            if not result.get('error'):
                validation_details['error_free'] = True
                validation_score += 0.3
            else:
                validation_details['error_free'] = False
                
            result_copy = result.copy()
            result_copy.update({
                'valid': validation_score >= 0.6,
                'validation_score': validation_score,
                'validation_details': validation_details
            })
            
            validated.append(result_copy)
            
        return validated
        
    def _resolve_conflicts(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Resolve conflicts between agent results"""
        # Group results by similarity
        result_groups = self._group_similar_results(results)
        
        resolved = []
        for group in result_groups:
            if len(group) == 1:
                resolved.extend(group)
            else:
                # Resolve conflict by selecting highest confidence result
                # or averaging if appropriate
                best_result = max(group, key=lambda x: x.get('confidence', 0))
                
                # Mark as conflict-resolved
                best_result['conflict_resolved'] = True
                best_result['conflicting_results'] = len(group) - 1
                
                resolved.append(best_result)
                
        return resolved
        
    def _group_similar_results(self, results: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """Group similar results together"""
        # Simple similarity grouping based on result keys and values
        groups = []
        
        for result in results:
            assigned_to_group = False
            
            for group in groups:
                # Check if result is similar to any in the group
                if self._results_similar(result, group[0]):
                    group.append(result)
                    assigned_to_group = True
                    break
                    
            if not assigned_to_group:
                groups.append([result])
                
        return groups
        
    def _results_similar(self, result1: Dict[str, Any], result2: Dict[str, Any]) -> bool:
        """Check if two results are similar"""
        # Simple similarity check based on common keys
        r1_keys = set(result1.get('result', {}).keys())
        r2_keys = set(result2.get('result', {}).keys())
        
        if not r1_keys or not r2_keys:
            return False
            
        intersection = r1_keys & r2_keys
        union = r1_keys | r2_keys
        
        similarity = len(intersection) / len(union) if union else 0
        return similarity > 0.5
        
    def _synthesize_results(
        self,
        results: List[Dict[str, Any]],
        method: str
    ) -> Dict[str, Any]:
        """Synthesize final result from validated and resolved results"""
        
        if not results:
            return {'error': 'No valid results to synthesize'}
            
        if len(results) == 1:
            return results[0].get('result', {})
            
        if method == 'weighted_average':
            return self._weighted_average_synthesis(results)
        elif method == 'highest_confidence':
            return self._highest_confidence_synthesis(results)
        elif method == 'consensus':
            return self._consensus_synthesis(results)
        else:
            return self._default_synthesis(results)
            
    def _weighted_average_synthesis(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Synthesize using weighted average based on confidence"""
        synthesized = {
            'synthesis_method': 'weighted_average',
            'components': []
        }
        
        total_weight = sum(result.get('confidence', 0.5) for result in results)
        
        for result in results:
            confidence = result.get('confidence', 0.5)
            weight = confidence / total_weight if total_weight > 0 else 1.0 / len(results)
            
            component = {
                'agent_id': result.get('agent_id', 'unknown'),
                'confidence': confidence,
                'weight': weight,
                'content': result.get('result', {})
            }
            
            synthesized['components'].append(component)
            
        # Create summary
        synthesized['summary'] = f"Synthesized from {len(results)} agent results"
        synthesized['total_confidence'] = sum(r.get('confidence', 0.5) for r in results) / len(results)
        
        return synthesized
        
    def _highest_confidence_synthesis(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Synthesize by selecting highest confidence result"""
        best_result = max(results, key=lambda x: x.get('confidence', 0))
        
        synthesized = best_result.get('result', {}).copy()
        synthesized.update({
            'synthesis_method': 'highest_confidence',
            'selected_agent': best_result.get('agent_id', 'unknown'),
            'selected_confidence': best_result.get('confidence', 0.5),
            'alternatives_count': len(results) - 1
        })
        
        return synthesized
        
    def _consensus_synthesis(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Synthesize based on consensus among results"""
        # Find common elements across results
        common_keys = set()
        if results:
            common_keys = set(results[0].get('result', {}).keys())
            for result in results[1:]:
                common_keys &= set(result.get('result', {}).keys())
                
        consensus_result = {
            'synthesis_method': 'consensus',
            'consensus_fields': list(common_keys),
            'total_sources': len(results)
        }
        
        # Include common field values
        for key in common_keys:
            values = [result.get('result', {}).get(key) for result in results]
            # Simple majority or average for numeric values
            if all(isinstance(v, (int, float)) for v in values if v is not None):
                consensus_result[key] = sum(v for v in values if v is not None) / len([v for v in values if v is not None])
            else:
                # For non-numeric, take most common
                from collections import Counter
                counter = Counter(v for v in values if v is not None)
                if counter:
                    consensus_result[key] = counter.most_common(1)[0][0]
                    
        return consensus_result
        
    def _default_synthesis(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Default synthesis method - combine all results"""
        synthesized = {
            'synthesis_method': 'combined',
            'results': [],
            'summary': f"Combined {len(results)} agent results"
        }
        
        for i, result in enumerate(results):
            synthesized['results'].append({
                'source_index': i,
                'agent_id': result.get('agent_id', f'agent_{i}'),
                'confidence': result.get('confidence', 0.5),
                'content': result.get('result', {})
            })
            
        return synthesized
        
    def _calculate_quality_metrics(
        self,
        input_results: List[Dict[str, Any]],
        synthesized: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate quality metrics for the synthesis"""
        
        metrics = {
            'source_count': len(input_results),
            'average_input_confidence': 0.0,
            'synthesis_completeness': 0.0,
            'consistency_score': 0.0,
            'overall_confidence': 0.0
        }
        
        if input_results:
            # Average input confidence
            confidences = [r.get('confidence', 0.5) for r in input_results]
            metrics['average_input_confidence'] = sum(confidences) / len(confidences)
            
            # Synthesis completeness (ratio of synthesized fields to total possible)
            total_possible_fields = set()
            for result in input_results:
                if isinstance(result.get('result'), dict):
                    total_possible_fields.update(result['result'].keys())
                    
            synthesized_fields = set()
            if isinstance(synthesized, dict):
                synthesized_fields = set(synthesized.keys())
                
            if total_possible_fields:
                metrics['synthesis_completeness'] = len(synthesized_fields & total_possible_fields) / len(total_possible_fields)
                
            # Consistency score (how much input results agree)
            if len(input_results) > 1:
                valid_results = [r for r in input_results if r.get('valid', True)]
                metrics['consistency_score'] = len(valid_results) / len(input_results)
            else:
                metrics['consistency_score'] = 1.0
                
            # Overall confidence
            metrics['overall_confidence'] = (
                metrics['average_input_confidence'] * 0.4 +
                metrics['synthesis_completeness'] * 0.3 +
                metrics['consistency_score'] * 0.3
            )
            
        return metrics

# ========== Advanced Orchestrator ==========

class AdvancedLangGraphOrchestrator:
    """Advanced LangGraph orchestrator with production-ready features"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.graphs: Dict[str, GraphDefinition] = {}
        self.executions: Dict[str, WorkflowState] = {}
        self.agents: Dict[str, BaseAgent] = {}
        self.execution_history: List[WorkflowState] = []
        self.metrics = {
            'total_executions': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'average_duration': 0.0,
            'throughput_per_hour': 0.0
        }
        
        # Initialize default agents
        self._initialize_default_agents()
        
    def _initialize_default_agents(self):
        """Initialize default agent instances"""
        self.agents['task_analyzer'] = TaskAnalyzerAgent('task_analyzer', {})
        self.agents['agent_selector'] = AgentSelectorAgent('agent_selector', {})
        self.agents['result_synthesizer'] = ResultSynthesizerAgent('result_synthesizer', {})
        
    async def create_graph(self, definition: Dict[str, Any]) -> str:
        """Create a new workflow graph"""
        
        # Validate and create graph definition
        graph_def = GraphDefinition(
            id=definition.get('id', str(uuid.uuid4())),
            name=definition['name'],
            version=definition.get('version', '1.0'),
            nodes=[NodeDefinition(**node) for node in definition['nodes']],
            edges=[EdgeDefinition(**edge) for edge in definition['edges']],
            config=definition.get('config', {}),
            metadata=definition.get('metadata', {})
        )
        
        # Validate graph structure
        validation_result = self._validate_graph(graph_def)
        if not validation_result['valid']:
            raise ValueError(f"Invalid graph: {validation_result['errors']}")
            
        self.graphs[graph_def.id] = graph_def
        logger.info(f"Created graph {graph_def.id} with {len(graph_def.nodes)} nodes")
        
        return graph_def.id
        
    def _validate_graph(self, graph: GraphDefinition) -> Dict[str, Any]:
        """Validate graph structure and connectivity"""
        errors = []
        warnings = []
        
        # Check for duplicate node IDs
        node_ids = [node.id for node in graph.nodes]
        if len(node_ids) != len(set(node_ids)):
            errors.append("Duplicate node IDs found")
            
        # Check edge references
        for edge in graph.edges:
            if edge.source not in node_ids:
                errors.append(f"Edge source '{edge.source}' not found in nodes")
            if edge.target not in node_ids:
                errors.append(f"Edge target '{edge.target}' not found in nodes")
                
        # Check for disconnected nodes
        connected_nodes = set()
        for edge in graph.edges:
            connected_nodes.add(edge.source)
            connected_nodes.add(edge.target)
            
        disconnected = set(node_ids) - connected_nodes
        if disconnected:
            warnings.append(f"Disconnected nodes: {disconnected}")
            
        # Check for cycles (basic check)
        if self._has_cycles(graph):
            warnings.append("Graph contains cycles - ensure proper handling")
            
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
        
    def _has_cycles(self, graph: GraphDefinition) -> bool:
        """Check if graph has cycles using DFS"""
        # Build adjacency list
        adj_list = defaultdict(list)
        for edge in graph.edges:
            adj_list[edge.source].append(edge.target)
            
        # DFS cycle detection
        visited = set()
        rec_stack = set()
        
        def dfs(node):
            if node in rec_stack:
                return True
            if node in visited:
                return False
                
            visited.add(node)
            rec_stack.add(node)
            
            for neighbor in adj_list[node]:
                if dfs(neighbor):
                    return True
                    
            rec_stack.remove(node)
            return False
            
        for node in [n.id for n in graph.nodes]:
            if node not in visited:
                if dfs(node):
                    return True
                    
        return False
        
    async def execute_graph(
        self,
        graph_id: str,
        initial_input: Dict[str, Any],
        execution_config: Dict[str, Any] = None
    ) -> WorkflowState:
        """Execute a workflow graph"""
        
        if graph_id not in self.graphs:
            raise ValueError(f"Graph {graph_id} not found")
            
        graph = self.graphs[graph_id]
        execution_id = str(uuid.uuid4())
        
        # Create workflow state
        state = WorkflowState(
            execution_id=execution_id,
            graph_id=graph_id,
            status=ExecutionStatus.RUNNING,
            started_at=datetime.now()
        )
        
        # Initialize shared memory with input
        state.shared_memory.update(initial_input)
        
        self.executions[execution_id] = state
        self.metrics['total_executions'] += 1
        
        try:
            # Execute graph
            await self._execute_graph_internal(graph, state, execution_config or {})
            
            state.status = ExecutionStatus.COMPLETED
            state.completed_at = datetime.now()
            self.metrics['successful_executions'] += 1
            
        except Exception as e:
            state.status = ExecutionStatus.FAILED
            state.completed_at = datetime.now()
            state.error_log.append(str(e))
            self.metrics['failed_executions'] += 1
            logger.error(f"Graph execution failed: {e}")
            
        # Update metrics
        if state.completed_at:
            duration = (state.completed_at - state.started_at).total_seconds()
            durations = [
                (s.completed_at - s.started_at).total_seconds()
                for s in self.execution_history
                if s.completed_at
            ]
            durations.append(duration)
            self.metrics['average_duration'] = sum(durations) / len(durations)
            
        self.execution_history.append(state)
        
        # Cleanup old executions (keep last 1000)
        if len(self.execution_history) > 1000:
            self.execution_history = self.execution_history[-1000:]
            
        return state
        
    async def _execute_graph_internal(
        self,
        graph: GraphDefinition,
        state: WorkflowState,
        config: Dict[str, Any]
    ):
        """Internal graph execution logic"""
        
        # Determine execution order
        execution_order = self._determine_execution_order(graph)
        
        # Execute nodes in order
        for phase in execution_order:
            if phase['type'] == 'parallel':
                await self._execute_parallel_nodes(phase['nodes'], graph, state, config)
            else:  # sequential
                await self._execute_sequential_nodes(phase['nodes'], graph, state, config)
                
    def _determine_execution_order(self, graph: GraphDefinition) -> List[Dict[str, Any]]:
        """Determine optimal execution order for nodes"""
        
        # Build dependency graph
        dependencies = defaultdict(set)
        dependents = defaultdict(set)
        
        for edge in graph.edges:
            dependencies[edge.target].add(edge.source)
            dependents[edge.source].add(edge.target)
            
        # Find nodes with no dependencies (entry points)
        entry_nodes = [
            node for node in graph.nodes
            if node.id not in dependencies or not dependencies[node.id]
        ]
        
        # Topological sort with parallel grouping
        phases = []
        completed = set()
        remaining_nodes = {node.id: node for node in graph.nodes}
        
        while remaining_nodes:
            # Find nodes ready for execution
            ready_nodes = []
            for node_id, node in remaining_nodes.items():
                if not dependencies[node_id] or dependencies[node_id].issubset(completed):
                    ready_nodes.append(node)
                    
            if not ready_nodes:
                # This shouldn't happen with a valid DAG
                raise ValueError("Circular dependency detected or invalid graph structure")
                
            # Group by priority and parallel execution capability
            parallel_ready = [n for n in ready_nodes if n.parallel_execution]
            sequential_ready = [n for n in ready_nodes if not n.parallel_execution]
            
            if parallel_ready:
                phases.append({'type': 'parallel', 'nodes': parallel_ready})
                
            if sequential_ready:
                # Sort by priority
                sequential_ready.sort(key=lambda x: x.priority, reverse=True)
                phases.append({'type': 'sequential', 'nodes': sequential_ready})
                
            # Mark as completed and remove from remaining
            for node in ready_nodes:
                completed.add(node.id)
                del remaining_nodes[node.id]
                
        return phases
        
    async def _execute_parallel_nodes(
        self,
        nodes: List[NodeDefinition],
        graph: GraphDefinition,
        state: WorkflowState,
        config: Dict[str, Any]
    ):
        """Execute nodes in parallel"""
        
        max_concurrent = config.get('max_concurrent_nodes', 10)
        
        # Use semaphore to limit concurrency
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def execute_with_semaphore(node):
            async with semaphore:
                return await self._execute_single_node(node, graph, state, config)
                
        # Execute all nodes concurrently
        tasks = [execute_with_semaphore(node) for node in nodes]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for node, result in zip(nodes, results):
            if isinstance(result, Exception):
                state.error_log.append(f"Node {node.id} failed: {result}")
                logger.error(f"Parallel node {node.id} failed: {result}")
            else:
                state.node_states[node.id] = result
                logger.info(f"Parallel node {node.id} completed successfully")
                
    async def _execute_sequential_nodes(
        self,
        nodes: List[NodeDefinition],
        graph: GraphDefinition,
        state: WorkflowState,
        config: Dict[str, Any]
    ):
        """Execute nodes sequentially"""
        
        for node in nodes:
            try:
                result = await self._execute_single_node(node, graph, state, config)
                state.node_states[node.id] = result
                state.current_node = node.id
                logger.info(f"Sequential node {node.id} completed successfully")
                
            except Exception as e:
                state.error_log.append(f"Node {node.id} failed: {e}")
                logger.error(f"Sequential node {node.id} failed: {e}")
                
                # Decide whether to continue or fail entire execution
                if config.get('fail_fast', True):
                    raise
                    
    async def _execute_single_node(
        self,
        node: NodeDefinition,
        graph: GraphDefinition,
        state: WorkflowState,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a single node"""
        
        start_time = datetime.now()
        
        try:
            # Prepare input for node
            node_input = self._prepare_node_input(node, state)
            
            # Get appropriate agent
            agent = self._get_agent_for_node(node)
            
            # Execute with timeout
            timeout = node.timeout or config.get('default_timeout', 300)
            
            result = await asyncio.wait_for(
                agent.execute(node_input, state.shared_memory),
                timeout=timeout
            )
            
            # Update shared memory with result
            if isinstance(result, dict):
                state.shared_memory.update(result)
                
            # Create execution record
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'node_id': node.id,
                'status': 'success',
                'result': result,
                'execution_time': execution_time,
                'timestamp': datetime.now().isoformat()
            }
            
        except asyncio.TimeoutError:
            raise Exception(f"Node {node.id} timed out after {node.timeout}s")
        except Exception as e:
            # Retry logic
            if node.retry_count > 0:
                for attempt in range(node.retry_count):
                    try:
                        await asyncio.sleep(1 * (attempt + 1))  # Exponential backoff
                        
                        agent = self._get_agent_for_node(node)
                        result = await asyncio.wait_for(
                            agent.execute(node_input, state.shared_memory),
                            timeout=timeout
                        )
                        
                        if isinstance(result, dict):
                            state.shared_memory.update(result)
                            
                        execution_time = (datetime.now() - start_time).total_seconds()
                        
                        return {
                            'node_id': node.id,
                            'status': 'success',
                            'result': result,
                            'execution_time': execution_time,
                            'retry_attempt': attempt + 1,
                            'timestamp': datetime.now().isoformat()
                        }
                        
                    except Exception as retry_error:
                        if attempt == node.retry_count - 1:
                            raise retry_error
                        continue
                        
            raise e
            
    def _prepare_node_input(self, node: NodeDefinition, state: WorkflowState) -> Dict[str, Any]:
        """Prepare input for node execution"""
        
        node_input = node.config.copy()
        
        # Add shared memory context
        node_input['shared_memory'] = state.shared_memory.copy()
        
        # Add node-specific context
        node_input['node_id'] = node.id
        node_input['execution_id'] = state.execution_id
        
        # Add results from dependent nodes
        for dep_node_id in node.dependencies:
            if dep_node_id in state.node_states:
                node_input[f'dep_{dep_node_id}'] = state.node_states[dep_node_id]
                
        return node_input
        
    def _get_agent_for_node(self, node: NodeDefinition) -> BaseAgent:
        """Get appropriate agent for node type"""
        
        # Map node types to agents
        agent_mapping = {
            NodeType.AGENT: 'task_analyzer',
            NodeType.ORCHESTRATOR: 'agent_selector', 
            NodeType.SYNTHESIZER: 'result_synthesizer'
        }
        
        # Try to get specific agent
        if node.type in agent_mapping:
            agent_id = agent_mapping[node.type]
            if agent_id in self.agents:
                return self.agents[agent_id]
                
        # Fallback to task analyzer
        return self.agents['task_analyzer']
        
    async def get_execution_status(self, execution_id: str) -> Optional[WorkflowState]:
        """Get status of a workflow execution"""
        return self.executions.get(execution_id)
        
    async def cancel_execution(self, execution_id: str) -> bool:
        """Cancel a running workflow execution"""
        if execution_id in self.executions:
            state = self.executions[execution_id]
            if state.status == ExecutionStatus.RUNNING:
                state.status = ExecutionStatus.CANCELLED
                state.completed_at = datetime.now()
                return True
        return False
        
    async def pause_execution(self, execution_id: str) -> bool:
        """Pause a running workflow execution"""
        if execution_id in self.executions:
            state = self.executions[execution_id]
            if state.status == ExecutionStatus.RUNNING:
                state.status = ExecutionStatus.PAUSED
                return True
        return False
        
    async def resume_execution(self, execution_id: str) -> bool:
        """Resume a paused workflow execution"""
        if execution_id in self.executions:
            state = self.executions[execution_id]
            if state.status == ExecutionStatus.PAUSED:
                state.status = ExecutionStatus.RUNNING
                
                try:
                    # Get the graph for this execution
                    graph = self.graphs.get(state.graph_id)
                    if not graph:
                        logger.error(f"Graph {state.graph_id} not found for execution {execution_id}")
                        return False
                    
                    # Resume execution from where it left off
                    logger.info(f"Resuming execution {execution_id}")
                    
                    # Continue internal execution
                    await self._execute_graph_internal(graph, state, {})
                    
                    # Update status and metrics if successful
                    if state.status == ExecutionStatus.RUNNING:
                        state.status = ExecutionStatus.COMPLETED
                        state.completed_at = datetime.now()
                        self.metrics['successful_executions'] += 1
                        
                    return True
                    
                except Exception as e:
                    logger.error(f"Failed to resume execution {execution_id}: {e}")
                    state.status = ExecutionStatus.FAILED
                    state.completed_at = datetime.now()
                    state.error_log.append(f"Resume failed: {str(e)}")
                    self.metrics['failed_executions'] += 1
                    return False
                    
        return False
        
    def get_metrics(self) -> Dict[str, Any]:
        """Get comprehensive system metrics"""
        
        # Calculate throughput
        if self.execution_history:
            recent_executions = [
                e for e in self.execution_history
                if e.started_at > datetime.now() - timedelta(hours=1)
            ]
            self.metrics['throughput_per_hour'] = len(recent_executions)
            
        # Node type distribution
        node_types = defaultdict(int)
        for graph in self.graphs.values():
            for node in graph.nodes:
                node_types[node.type.value] += 1
                
        return {
            'execution_metrics': self.metrics,
            'active_graphs': len(self.graphs),
            'active_executions': len([e for e in self.executions.values() if e.status == ExecutionStatus.RUNNING]),
            'total_nodes': sum(len(g.nodes) for g in self.graphs.values()),
            'node_type_distribution': dict(node_types),
            'available_agents': list(self.agents.keys()),
            'memory_usage': len(self.execution_history)
        }

# ========== Main Demonstration ==========

async def main():
    """Demonstrate advanced LangGraph orchestrator"""
    
    print("🚀 Advanced LangGraph Orchestrator Demonstration")
    print("=" * 60)
    
    # Initialize orchestrator
    orchestrator = AdvancedLangGraphOrchestrator()
    
    # Create sample workflow graph
    graph_definition = {
        'name': 'Advanced Multi-Agent Workflow',
        'version': '2.0',
        'nodes': [
            {
                'id': 'task_analysis',
                'name': 'Task Analyzer',
                'type': 'agent',
                'config': {'analysis_depth': 'deep'},
                'capabilities': ['task_analysis'],
                'parallel_execution': False,
                'priority': 10,
                'timeout': 60
            },
            {
                'id': 'agent_selection',
                'name': 'Agent Selector',
                'type': 'orchestrator',
                'config': {'selection_strategy': 'capability_based'},
                'capabilities': ['agent_selection'],
                'dependencies': ['task_analysis'],
                'parallel_execution': False,
                'priority': 9,
                'timeout': 30
            },
            {
                'id': 'parallel_execution',
                'name': 'Parallel Worker Execution',
                'type': 'worker',
                'config': {'max_workers': 5},
                'capabilities': ['parallel_processing'],
                'dependencies': ['agent_selection'],
                'parallel_execution': True,
                'priority': 8,
                'timeout': 180
            },
            {
                'id': 'result_synthesis',
                'name': 'Result Synthesizer',
                'type': 'synthesizer',
                'config': {'synthesis_method': 'weighted_average'},
                'capabilities': ['result_synthesis'],
                'dependencies': ['parallel_execution'],
                'parallel_execution': False,
                'priority': 7,
                'timeout': 60
            }
        ],
        'edges': [
            {'id': 'e1', 'source': 'task_analysis', 'target': 'agent_selection'},
            {'id': 'e2', 'source': 'agent_selection', 'target': 'parallel_execution'},
            {'id': 'e3', 'source': 'parallel_execution', 'target': 'result_synthesis'}
        ],
        'config': {
            'max_concurrent_nodes': 5,
            'fail_fast': False,
            'default_timeout': 300
        }
    }
    
    try:
        # Create graph
        print("📊 Creating workflow graph...")
        graph_id = await orchestrator.create_graph(graph_definition)
        print(f"✅ Created graph: {graph_id}")
        
        # Test different workflow scenarios
        test_scenarios = [
            {
                'name': 'Enterprise Application Development',
                'input': {
                    'task': {
                        'description': 'Build a scalable microservices architecture with real-time data processing, machine learning integration, and comprehensive monitoring for an enterprise e-commerce platform',
                        'priority': 'high',
                        'complexity': 'enterprise',
                        'requirements': [
                            'High availability',
                            'Real-time processing', 
                            'ML integration',
                            'Monitoring and alerting',
                            'Security compliance'
                        ]
                    },
                    'constraints': {
                        'timeline': '8 weeks',
                        'budget': 500000,
                        'team_size': 12
                    }
                }
            },
            {
                'name': 'Data Analytics Pipeline',
                'input': {
                    'task': {
                        'description': 'Create an automated data analytics pipeline that processes customer behavior data, generates insights through machine learning models, and delivers actionable reports',
                        'priority': 'medium',
                        'complexity': 'advanced',
                        'requirements': [
                            'ETL processing',
                            'ML model training',
                            'Automated reporting',
                            'Data visualization'
                        ]
                    },
                    'constraints': {
                        'timeline': '4 weeks', 
                        'budget': 150000,
                        'data_volume': '100TB'
                    }
                }
            }
        ]
        
        # Execute test scenarios
        for i, scenario in enumerate(test_scenarios, 1):
            print(f"\n🧪 Test Scenario {i}: {scenario['name']}")
            print("-" * 50)
            
            # Execute workflow
            execution_state = await orchestrator.execute_graph(
                graph_id,
                scenario['input'],
                {'fail_fast': False, 'max_concurrent_nodes': 3}
            )
            
            # Display results
            print(f"   Status: {execution_state.status.value}")
            print(f"   Execution ID: {execution_state.execution_id}")
            
            if execution_state.completed_at:
                duration = (execution_state.completed_at - execution_state.started_at).total_seconds()
                print(f"   Duration: {duration:.2f} seconds")
                
            print(f"   Nodes Executed: {len(execution_state.node_states)}")
            
            # Show node results summary
            for node_id, result in execution_state.node_states.items():
                if result.get('status') == 'success':
                    print(f"     ✅ {node_id}: {result.get('execution_time', 0):.2f}s")
                else:
                    print(f"     ❌ {node_id}: Failed")
                    
            # Show key insights from results
            if execution_state.shared_memory:
                print(f"   Key Insights:")
                
                # Task analysis results
                if 'complexity_score' in execution_state.shared_memory:
                    complexity = execution_state.shared_memory['complexity_score']
                    print(f"     • Task Complexity: {complexity:.2f}")
                    
                # Agent selection results  
                if 'selected_agents' in execution_state.shared_memory:
                    agents = execution_state.shared_memory['selected_agents']
                    print(f"     • Selected Agents: {len(agents)}")
                    
                # Synthesis results
                if 'confidence' in execution_state.shared_memory:
                    confidence = execution_state.shared_memory['confidence']
                    print(f"     • Overall Confidence: {confidence:.1%}")
                    
            if execution_state.error_log:
                print(f"   Errors: {len(execution_state.error_log)}")
                for error in execution_state.error_log[:3]:  # Show first 3 errors
                    print(f"     • {error}")
                    
        # Display system metrics
        print(f"\n📈 System Metrics")
        print("-" * 50)
        
        metrics = orchestrator.get_metrics()
        exec_metrics = metrics['execution_metrics']
        
        print(f"   Total Executions: {exec_metrics['total_executions']}")
        print(f"   Success Rate: {exec_metrics['successful_executions'] / max(exec_metrics['total_executions'], 1):.1%}")
        print(f"   Average Duration: {exec_metrics['average_duration']:.2f}s")
        print(f"   Active Graphs: {metrics['active_graphs']}")
        print(f"   Total Nodes: {metrics['total_nodes']}")
        print(f"   Available Agents: {len(metrics['available_agents'])}")
        
        # Node type distribution
        print(f"   Node Types:")
        for node_type, count in metrics['node_type_distribution'].items():
            print(f"     • {node_type}: {count}")
            
    except Exception as e:
        logger.error(f"Demonstration failed: {e}")
        
    print(f"\n✅ Advanced LangGraph Orchestrator demonstration completed")

if __name__ == "__main__":
    asyncio.run(main())