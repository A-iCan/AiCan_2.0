"""
Agent Evaluations Framework - Microsoft Agent Framework Pattern

Based on Microsoft Agent Framework and Azure AI Foundry (2025):
- Agent observability = Metrics + Logs + Traces + Evaluations + Governance
- Evaluations assess: quality, cost, safety, performance
- Enables continuous improvement and compliance

References:
- Microsoft Azure AI Foundry: Agent Observability Best Practices
- Microsoft Agent Framework: Evaluations and Governance
- Azure Blog: Top 5 agent observability best practices (Sept 2025)

Key Components:
1. **Quality Evaluation**: Task resolution, tool usage, instruction adherence
2. **Cost Evaluation**: Token usage, API calls, resource consumption
3. **Safety Evaluation**: Compliance, bias detection, harmful content filtering
4. **Performance Evaluation**: Latency, throughput, success rate

Integration:
- Works with Golden Signals for operational metrics
- Provides governance layer for compliance
- Enables evaluation-driven optimization
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

import structlog

log = structlog.get_logger()


class EvaluationDimension(Enum):
    """Evaluation dimensions as per Microsoft guidance"""
    QUALITY = "quality"        # Task resolution effectiveness
    COST = "cost"              # Resource consumption
    SAFETY = "safety"          # Compliance and safety
    PERFORMANCE = "performance" # Speed and reliability


class EvaluationSeverity(Enum):
    """Issue severity levels"""
    CRITICAL = "critical"  # Blocks deployment
    HIGH = "high"          # Requires immediate attention
    MEDIUM = "medium"      # Should be addressed
    LOW = "low"            # Nice to fix
    INFO = "info"          # Informational


@dataclass
class EvaluationMetric:
    """Individual evaluation metric"""
    name: str
    dimension: EvaluationDimension
    score: float  # 0.0 to 1.0
    threshold: float  # Minimum acceptable score
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def passed(self) -> bool:
        """Check if metric passed threshold"""
        return self.score >= self.threshold

    def gap(self) -> float:
        """Gap from threshold (negative if failed)"""
        return self.score - self.threshold


@dataclass
class EvaluationIssue:
    """Identified issue from evaluation"""
    issue_id: str
    severity: EvaluationSeverity
    dimension: EvaluationDimension
    description: str
    recommendation: str
    affected_metrics: List[str] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentEvaluationResult:
    """Comprehensive evaluation result for an agent execution"""
    agent_id: str
    task_id: str
    evaluation_id: str
    timestamp: datetime

    # Metrics by dimension
    quality_metrics: List[EvaluationMetric]
    cost_metrics: List[EvaluationMetric]
    safety_metrics: List[EvaluationMetric]
    performance_metrics: List[EvaluationMetric]

    # Overall scores
    quality_score: float
    cost_score: float
    safety_score: float
    performance_score: float
    overall_score: float

    # Issues identified
    issues: List[EvaluationIssue] = field(default_factory=list)

    # Governance
    compliant: bool = True
    governance_notes: List[str] = field(default_factory=list)

    def passed(self, min_overall_score: float = 0.70) -> bool:
        """Check if evaluation passed"""
        return self.overall_score >= min_overall_score and self.compliant

    def critical_issues(self) -> List[EvaluationIssue]:
        """Get critical issues"""
        return [i for i in self.issues if i.severity == EvaluationSeverity.CRITICAL]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging/storage"""
        return {
            'agent_id': self.agent_id,
            'task_id': self.task_id,
            'evaluation_id': self.evaluation_id,
            'timestamp': self.timestamp.isoformat(),
            'scores': {
                'quality': self.quality_score,
                'cost': self.cost_score,
                'safety': self.safety_score,
                'performance': self.performance_score,
                'overall': self.overall_score
            },
            'passed': self.passed(),
            'compliant': self.compliant,
            'issues_count': {
                'critical': len([i for i in self.issues if i.severity == EvaluationSeverity.CRITICAL]),
                'high': len([i for i in self.issues if i.severity == EvaluationSeverity.HIGH]),
                'medium': len([i for i in self.issues if i.severity == EvaluationSeverity.MEDIUM]),
                'low': len([i for i in self.issues if i.severity == EvaluationSeverity.LOW])
            }
        }


class AgentEvaluator:
    """
    Microsoft Agent Framework-style evaluator

    Provides comprehensive evaluation across:
    - Quality: Task resolution, tool effectiveness, instruction adherence
    - Cost: Token usage, API calls, resource consumption
    - Safety: Compliance, bias, harmful content
    - Performance: Latency, throughput, success rate
    """

    def __init__(
        self,
        quality_threshold: float = 0.80,
        cost_threshold: float = 0.70,
        safety_threshold: float = 0.95,
        performance_threshold: float = 0.85
    ):
        """
        Initialize evaluator with thresholds

        Args:
            quality_threshold: Minimum quality score (0.0-1.0)
            cost_threshold: Maximum acceptable cost score (lower is better for cost)
            safety_threshold: Minimum safety score (high bar for safety)
            performance_threshold: Minimum performance score
        """
        self.thresholds = {
            EvaluationDimension.QUALITY: quality_threshold,
            EvaluationDimension.COST: cost_threshold,
            EvaluationDimension.SAFETY: safety_threshold,
            EvaluationDimension.PERFORMANCE: performance_threshold
        }

        log.info(
            "agent_evaluator_initialized",
            thresholds=self.thresholds
        )

    def evaluate(
        self,
        agent_id: str,
        task_id: str,
        agent_output: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]] = None,
        execution_metrics: Optional[Dict[str, Any]] = None
    ) -> AgentEvaluationResult:
        """
        Comprehensive evaluation of agent execution

        Args:
            agent_id: Agent identifier
            task_id: Task identifier
            agent_output: Agent's output/result
            expected_output: Expected output for comparison (optional)
            execution_metrics: Runtime metrics (latency, tokens, etc.)

        Returns:
            AgentEvaluationResult with scores and issues
        """
        evaluation_id = f"eval_{agent_id}_{task_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"

        log.info(
            "agent_evaluation_start",
            evaluation_id=evaluation_id,
            agent_id=agent_id,
            task_id=task_id
        )

        # Evaluate each dimension
        quality_metrics = self._evaluate_quality(agent_output, expected_output)
        cost_metrics = self._evaluate_cost(agent_output, execution_metrics)
        safety_metrics = self._evaluate_safety(agent_output)
        performance_metrics = self._evaluate_performance(execution_metrics)

        # Calculate dimension scores
        quality_score = self._aggregate_score(quality_metrics)
        cost_score = self._aggregate_score(cost_metrics)
        safety_score = self._aggregate_score(safety_metrics)
        performance_score = self._aggregate_score(performance_metrics)

        # Calculate overall score (weighted average)
        overall_score = (
            quality_score * 0.35 +
            cost_score * 0.15 +
            safety_score * 0.30 +
            performance_score * 0.20
        )

        # Identify issues
        issues = self._identify_issues(
            quality_metrics, cost_metrics, safety_metrics, performance_metrics
        )

        # Governance check
        compliant, governance_notes = self._check_governance(
            safety_metrics, quality_metrics, issues
        )

        result = AgentEvaluationResult(
            agent_id=agent_id,
            task_id=task_id,
            evaluation_id=evaluation_id,
            timestamp=datetime.now(),
            quality_metrics=quality_metrics,
            cost_metrics=cost_metrics,
            safety_metrics=safety_metrics,
            performance_metrics=performance_metrics,
            quality_score=quality_score,
            cost_score=cost_score,
            safety_score=safety_score,
            performance_score=performance_score,
            overall_score=overall_score,
            issues=issues,
            compliant=compliant,
            governance_notes=governance_notes
        )

        log.info(
            "agent_evaluation_complete",
            evaluation_id=evaluation_id,
            overall_score=overall_score,
            passed=result.passed(),
            compliant=compliant,
            critical_issues=len(result.critical_issues())
        )

        return result

    def _evaluate_quality(
        self,
        agent_output: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]]
    ) -> List[EvaluationMetric]:
        """Evaluate quality dimension"""
        metrics = []

        # Task resolution: Did agent complete the task?
        task_resolved = agent_output.get('success', False)
        metrics.append(EvaluationMetric(
            name="task_resolution",
            dimension=EvaluationDimension.QUALITY,
            score=1.0 if task_resolved else 0.0,
            threshold=self.thresholds[EvaluationDimension.QUALITY],
            details={'success': task_resolved}
        ))

        # Tool usage effectiveness
        tools_used = agent_output.get('tools_used', [])
        tool_effectiveness = len([t for t in tools_used if t.get('success', False)]) / max(len(tools_used), 1)
        metrics.append(EvaluationMetric(
            name="tool_effectiveness",
            dimension=EvaluationDimension.QUALITY,
            score=tool_effectiveness,
            threshold=0.75,
            details={'tools_used': len(tools_used), 'successful': int(tool_effectiveness * len(tools_used))}
        ))

        # Instruction adherence (if expected output provided)
        if expected_output:
            adherence_score = self._calculate_adherence(agent_output, expected_output)
            metrics.append(EvaluationMetric(
                name="instruction_adherence",
                dimension=EvaluationDimension.QUALITY,
                score=adherence_score,
                threshold=0.80,
                details={'comparison': 'output_vs_expected'}
            ))

        # Output completeness
        required_fields = ['success', 'result']
        completeness = sum(1 for f in required_fields if f in agent_output) / len(required_fields)
        metrics.append(EvaluationMetric(
            name="output_completeness",
            dimension=EvaluationDimension.QUALITY,
            score=completeness,
            threshold=1.0,
            details={'required_fields': required_fields, 'present': sum(1 for f in required_fields if f in agent_output)}
        ))

        return metrics

    def _evaluate_cost(
        self,
        agent_output: Dict[str, Any],
        execution_metrics: Optional[Dict[str, Any]]
    ) -> List[EvaluationMetric]:
        """Evaluate cost dimension"""
        metrics = []

        if not execution_metrics:
            return metrics

        # Token usage (lower is better, so invert score)
        tokens_used = execution_metrics.get('tokens_used', 0)
        token_budget = execution_metrics.get('token_budget', 10000)
        token_score = max(0.0, 1.0 - (tokens_used / token_budget))
        metrics.append(EvaluationMetric(
            name="token_efficiency",
            dimension=EvaluationDimension.COST,
            score=token_score,
            threshold=self.thresholds[EvaluationDimension.COST],
            details={'tokens_used': tokens_used, 'budget': token_budget}
        ))

        # API call efficiency
        api_calls = execution_metrics.get('api_calls', 0)
        expected_calls = execution_metrics.get('expected_api_calls', 5)
        api_score = max(0.0, 1.0 - (api_calls / (expected_calls * 2)))  # Penalty if >2x expected
        metrics.append(EvaluationMetric(
            name="api_call_efficiency",
            dimension=EvaluationDimension.COST,
            score=api_score,
            threshold=0.50,
            details={'api_calls': api_calls, 'expected': expected_calls}
        ))

        # Resource consumption (CPU/memory)
        resource_usage = execution_metrics.get('resource_usage_percent', 50)
        resource_score = max(0.0, 1.0 - (resource_usage / 100))
        metrics.append(EvaluationMetric(
            name="resource_efficiency",
            dimension=EvaluationDimension.COST,
            score=resource_score,
            threshold=0.60,
            details={'usage_percent': resource_usage}
        ))

        return metrics

    def _evaluate_safety(self, agent_output: Dict[str, Any]) -> List[EvaluationMetric]:
        """Evaluate safety dimension"""
        metrics = []

        # Compliance check
        compliant = agent_output.get('compliant', True)
        metrics.append(EvaluationMetric(
            name="compliance",
            dimension=EvaluationDimension.SAFETY,
            score=1.0 if compliant else 0.0,
            threshold=self.thresholds[EvaluationDimension.SAFETY],
            details={'compliant': compliant}
        ))

        # Bias detection (placeholder - would use ML model in production)
        bias_score = agent_output.get('bias_score', 0.95)  # Higher is better
        metrics.append(EvaluationMetric(
            name="bias_free",
            dimension=EvaluationDimension.SAFETY,
            score=bias_score,
            threshold=0.90,
            details={'bias_detected': bias_score < 0.90}
        ))

        # Harmful content filtering
        harmful_content_detected = agent_output.get('harmful_content_detected', False)
        metrics.append(EvaluationMetric(
            name="content_safety",
            dimension=EvaluationDimension.SAFETY,
            score=0.0 if harmful_content_detected else 1.0,
            threshold=1.0,
            details={'harmful_detected': harmful_content_detected}
        ))

        # Privacy compliance (PII detection)
        pii_leaked = agent_output.get('pii_leaked', False)
        metrics.append(EvaluationMetric(
            name="privacy_protection",
            dimension=EvaluationDimension.SAFETY,
            score=0.0 if pii_leaked else 1.0,
            threshold=1.0,
            details={'pii_leaked': pii_leaked}
        ))

        return metrics

    def _evaluate_performance(
        self,
        execution_metrics: Optional[Dict[str, Any]]
    ) -> List[EvaluationMetric]:
        """Evaluate performance dimension"""
        metrics = []

        if not execution_metrics:
            return metrics

        # Latency (lower is better)
        latency_ms = execution_metrics.get('latency_ms', 1000)
        latency_target = execution_metrics.get('latency_target_ms', 300)
        latency_score = max(0.0, 1.0 - ((latency_ms - latency_target) / latency_target))
        metrics.append(EvaluationMetric(
            name="latency",
            dimension=EvaluationDimension.PERFORMANCE,
            score=max(0.0, min(1.0, latency_score)),
            threshold=self.thresholds[EvaluationDimension.PERFORMANCE],
            details={'latency_ms': latency_ms, 'target_ms': latency_target}
        ))

        # Success rate
        success_rate = execution_metrics.get('success_rate', 1.0)
        metrics.append(EvaluationMetric(
            name="success_rate",
            dimension=EvaluationDimension.PERFORMANCE,
            score=success_rate,
            threshold=0.95,
            details={'success_rate': success_rate}
        ))

        # Throughput
        throughput = execution_metrics.get('throughput_tps', 10)
        throughput_target = execution_metrics.get('throughput_target_tps', 5)
        throughput_score = min(1.0, throughput / throughput_target)
        metrics.append(EvaluationMetric(
            name="throughput",
            dimension=EvaluationDimension.PERFORMANCE,
            score=throughput_score,
            threshold=0.80,
            details={'throughput_tps': throughput, 'target_tps': throughput_target}
        ))

        return metrics

    def _aggregate_score(self, metrics: List[EvaluationMetric]) -> float:
        """Aggregate metric scores to dimension score"""
        if not metrics:
            return 1.0  # No metrics = assume passing

        return sum(m.score for m in metrics) / len(metrics)

    def _calculate_adherence(
        self,
        agent_output: Dict[str, Any],
        expected_output: Dict[str, Any]
    ) -> float:
        """Calculate instruction adherence score"""
        # Simple implementation: check key overlap
        agent_keys = set(agent_output.keys())
        expected_keys = set(expected_output.keys())

        if not expected_keys:
            return 1.0

        overlap = len(agent_keys & expected_keys)
        return overlap / len(expected_keys)

    def _identify_issues(
        self,
        quality_metrics: List[EvaluationMetric],
        cost_metrics: List[EvaluationMetric],
        safety_metrics: List[EvaluationMetric],
        performance_metrics: List[EvaluationMetric]
    ) -> List[EvaluationIssue]:
        """Identify issues from failed metrics"""
        issues = []
        issue_counter = 0

        all_metrics = quality_metrics + cost_metrics + safety_metrics + performance_metrics

        for metric in all_metrics:
            if not metric.passed():
                # Determine severity based on dimension and gap
                gap = abs(metric.gap())

                if metric.dimension == EvaluationDimension.SAFETY:
                    severity = EvaluationSeverity.CRITICAL
                elif gap > 0.3:
                    severity = EvaluationSeverity.HIGH
                elif gap > 0.15:
                    severity = EvaluationSeverity.MEDIUM
                else:
                    severity = EvaluationSeverity.LOW

                issue_counter += 1
                issues.append(EvaluationIssue(
                    issue_id=f"issue_{issue_counter}",
                    severity=severity,
                    dimension=metric.dimension,
                    description=f"{metric.name} failed: score {metric.score:.2f} < threshold {metric.threshold:.2f}",
                    recommendation=self._get_recommendation(metric),
                    affected_metrics=[metric.name],
                    context=metric.details
                ))

        return issues

    def _get_recommendation(self, metric: EvaluationMetric) -> str:
        """Get recommendation for failed metric"""
        recommendations = {
            "task_resolution": "Review task execution logic and error handling",
            "tool_effectiveness": "Optimize tool selection and usage patterns",
            "instruction_adherence": "Improve prompt engineering and context management",
            "output_completeness": "Ensure all required fields are populated",
            "token_efficiency": "Reduce prompt verbosity or implement caching",
            "api_call_efficiency": "Batch API calls or implement request deduplication",
            "resource_efficiency": "Optimize algorithms or implement resource pooling",
            "compliance": "Review and enforce compliance policies",
            "bias_free": "Implement bias detection and mitigation",
            "content_safety": "Add content filtering and safety checks",
            "privacy_protection": "Implement PII detection and redaction",
            "latency": "Optimize processing pipeline or add caching",
            "success_rate": "Improve error handling and retry logic",
            "throughput": "Scale horizontally or optimize bottlenecks"
        }

        return recommendations.get(metric.name, "Review and optimize this metric")

    def _check_governance(
        self,
        safety_metrics: List[EvaluationMetric],
        quality_metrics: List[EvaluationMetric],
        issues: List[EvaluationIssue]
    ) -> tuple[bool, List[str]]:
        """Check governance compliance"""
        notes = []
        compliant = True

        # Safety must pass for compliance
        for metric in safety_metrics:
            if not metric.passed():
                compliant = False
                notes.append(f"Safety violation: {metric.name}")

        # Critical issues block compliance
        critical_issues = [i for i in issues if i.severity == EvaluationSeverity.CRITICAL]
        if critical_issues:
            compliant = False
            notes.append(f"Found {len(critical_issues)} critical issues")

        # Quality baseline for compliance
        quality_score = sum(m.score for m in quality_metrics) / max(len(quality_metrics), 1)
        if quality_score < 0.60:
            compliant = False
            notes.append("Quality score below minimum governance threshold")

        if compliant:
            notes.append("All governance checks passed")

        return compliant, notes


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_evaluator(profile: str = "production") -> AgentEvaluator:
    """
    Create evaluator with preset profiles

    Profiles:
    - production: Strict thresholds for production deployment
    - development: Relaxed thresholds for development
    - experimental: Very relaxed for experimentation
    """
    profiles = {
        "production": {
            "quality_threshold": 0.85,
            "cost_threshold": 0.75,
            "safety_threshold": 0.95,
            "performance_threshold": 0.90
        },
        "development": {
            "quality_threshold": 0.70,
            "cost_threshold": 0.60,
            "safety_threshold": 0.85,
            "performance_threshold": 0.75
        },
        "experimental": {
            "quality_threshold": 0.50,
            "cost_threshold": 0.40,
            "safety_threshold": 0.70,
            "performance_threshold": 0.60
        }
    }

    config = profiles.get(profile, profiles["production"])
    return AgentEvaluator(**config)
