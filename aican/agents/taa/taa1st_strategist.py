"""
TAA1st - Test Strategist Agent

Purpose: Designs hypotheses, creates test plans, and proposes experiments for
         continuous improvement of agent systems.

Role in TAA System:
- Analyzes agent performance data from Scientific Notebook
- Identifies optimization opportunities
- Formulates H0M hypotheses
- Designs rigorous experiment protocols
- Proposes prioritized improvement roadmap

Created: 2025-11-16 (Phase 1 - TAA Infrastructure)
SOP: v25.3 (ADSM-compliant)
Agent ID: TAA1st
"""

import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from aican.agents.base import AgentContext, AgentResponse, BaseAgent, Message
from aican.agents.taa.h0m_framework import (
    Hypothesis,
    HypothesisStatus,
    HypothesisType,
    create_hypothesis,
)
from aican.agents.taa.scientific_notebook import ScientificNotebook


class TAA1stStrategist(BaseAgent):
    """
    TAA1st - Test Strategist Agent

    Capabilities:
    - Performance analysis and bottleneck identification
    - Hypothesis generation from data patterns
    - Experiment design and protocol creation
    - Priority ranking based on impact/effort
    - Integration with Scientific Notebook
    """

    def __init__(
        self,
        agent_id: str = "TAA1st",
        name: str = "TAA Test Strategist",
        notebook_path: Optional[str] = None,
    ):
        """
        Initialize TAA1st Strategist.

        Args:
            agent_id: Unique agent identifier
            name: Human-readable name
            notebook_path: Path to episodic_memory.db
        """
        super().__init__(
            agent_id=agent_id,
            name=name,
            description="Test Strategist for H0M hypothesis generation and experiment design",
            capabilities=[
                "hypothesis_generation",
                "experiment_design",
                "performance_analysis",
                "opportunity_identification",
                "roadmap_planning",
            ],
            max_retries=2,
            timeout_seconds=30,
        )

        # Initialize Scientific Notebook
        self.notebook = ScientificNotebook(notebook_path)

        # Hypothesis templates for common patterns
        self.hypothesis_templates = {
            "cost_reduction": {
                "statement_template": "If we {intervention}, then {metric} will decrease by ≥{target_percent}%",
                "hypothesis_type": HypothesisType.COST,
                "min_improvement": 10.0,  # Minimum 10% cost reduction
            },
            "latency_improvement": {
                "statement_template": "If we {intervention}, then {metric} will improve by ≥{target_percent}%",
                "hypothesis_type": HypothesisType.PERFORMANCE,
                "min_improvement": 20.0,  # Minimum 20% latency improvement
            },
            "accuracy_improvement": {
                "statement_template": "If we {intervention}, then {metric} will increase by ≥{target_percent}%",
                "hypothesis_type": HypothesisType.ACCURACY,
                "min_improvement": 5.0,  # Minimum 5% accuracy improvement
            },
            "reliability_improvement": {
                "statement_template": "If we {intervention}, then {metric} will decrease by ≥{target_percent}%",
                "hypothesis_type": HypothesisType.RELIABILITY,
                "min_improvement": 25.0,  # Minimum 25% error rate reduction
            },
        }

    def analyze_agent_performance(self, agent_id: str, lookback_days: int = 30) -> Dict[str, Any]:
        """
        Analyze agent performance to identify optimization opportunities.

        Args:
            agent_id: Agent to analyze
            lookback_days: Days of history to analyze

        Returns:
            Performance analysis report with identified opportunities
        """
        # Get performance metrics from Scientific Notebook
        success_rates = self.notebook.get_metric_history(agent_id, "success_rate", lookback_days)
        latencies = self.notebook.get_metric_history(agent_id, "latency_ms", lookback_days)
        costs = self.notebook.get_metric_history(agent_id, "cost_usd", lookback_days)
        error_rates = self.notebook.get_metric_history(agent_id, "error_rate", lookback_days)

        # Calculate current NNP
        nnp_score = self.notebook.calculate_nnp_score(agent_id, lookback_days)

        # Identify opportunities
        opportunities = []

        # Cost optimization opportunity
        if costs and sum(costs) / len(costs) > 0.10:
            opportunities.append({
                "type": "cost_reduction",
                "metric": "api_cost_usd",
                "current_value": sum(costs) / len(costs),
                "potential_improvement": 30.0,
                "priority": "P1",
                "intervention": "Add semantic caching to reduce duplicate LLM calls",
            })

        # Latency optimization opportunity
        if latencies and sum(latencies) / len(latencies) > 5000:
            opportunities.append({
                "type": "latency_improvement",
                "metric": "latency_p95_ms",
                "current_value": sum(latencies) / len(latencies),
                "potential_improvement": 40.0,
                "priority": "P0",
                "intervention": "Implement parallel processing for independent operations",
            })

        # Error rate reduction opportunity
        if error_rates and sum(error_rates) / len(error_rates) > 0.05:
            opportunities.append({
                "type": "reliability_improvement",
                "metric": "error_rate",
                "current_value": sum(error_rates) / len(error_rates),
                "potential_improvement": 50.0,
                "priority": "P0",
                "intervention": "Add retry logic with exponential backoff",
            })

        # Accuracy improvement opportunity (if success rate < 95%)
        if success_rates and sum(success_rates) / len(success_rates) < 0.95:
            opportunities.append({
                "type": "accuracy_improvement",
                "metric": "success_rate",
                "current_value": sum(success_rates) / len(success_rates),
                "potential_improvement": 10.0,
                "priority": "P1",
                "intervention": "Enhance prompt engineering with few-shot examples",
            })

        # Log analysis activity
        self.notebook.log_activity(
            agent_id=self.agent_id,
            event_type="performance_analysis",
            value=nnp_score,
            correlation_id=f"analysis-{agent_id}-{datetime.now().timestamp()}",
            data_json=json.dumps({
                "target_agent": agent_id,
                "opportunities_identified": len(opportunities),
                "lookback_days": lookback_days,
            }),
        )

        return {
            "agent_id": agent_id,
            "analysis_timestamp": datetime.now().isoformat(),
            "nnp_score": nnp_score,
            "metrics_summary": {
                "success_rate_avg": sum(success_rates) / len(success_rates) if success_rates else 0,
                "latency_avg_ms": sum(latencies) / len(latencies) if latencies else 0,
                "cost_avg_usd": sum(costs) / len(costs) if costs else 0,
                "error_rate_avg": sum(error_rates) / len(error_rates) if error_rates else 0,
            },
            "opportunities": sorted(opportunities, key=lambda x: x["priority"]),
            "data_quality": {
                "success_rate_samples": len(success_rates),
                "latency_samples": len(latencies),
                "cost_samples": len(costs),
                "error_rate_samples": len(error_rates),
            },
        }

    def generate_hypothesis(
        self,
        opportunity: Dict[str, Any],
        agent_id: str,
    ) -> Hypothesis:
        """
        Generate H0M hypothesis from identified opportunity.

        Args:
            opportunity: Opportunity dict from analyze_agent_performance
            agent_id: Agent the hypothesis targets

        Returns:
            Hypothesis instance ready for testing
        """
        opportunity_type = opportunity["type"]
        template = self.hypothesis_templates.get(opportunity_type)

        if not template:
            raise ValueError(f"Unknown opportunity type: {opportunity_type}")

        # Generate unique hypothesis ID
        hypothesis_id = f"H{len(self.notebook.get_activities(agent_id=self.agent_id, event_type='hypothesis_created')) + 100}"

        # Calculate target value
        current = opportunity["current_value"]
        improvement_pct = opportunity["potential_improvement"]

        if "reduction" in opportunity_type or "cost" in opportunity_type or "error" in opportunity["metric"]:
            # Lower is better
            target_value = current * (1 - improvement_pct / 100)
            improvement_sign = -improvement_pct
        else:
            # Higher is better
            target_value = current * (1 + improvement_pct / 100)
            improvement_sign = improvement_pct

        # Format statement
        statement = template["statement_template"].format(
            intervention=opportunity["intervention"],
            metric=opportunity["metric"],
            target_percent=abs(improvement_pct),
        )

        # Create hypothesis
        hypothesis = create_hypothesis(
            hypothesis_id=hypothesis_id,
            statement=statement,
            intervention=opportunity["intervention"],
            expected_outcome=f"{abs(improvement_pct)}% improvement in {opportunity['metric']}",
            primary_metric=opportunity["metric"],
            target_value=target_value,
            improvement_percent=improvement_sign,
            baseline_value=current,
            hypothesis_type=template["hypothesis_type"],
            created_by=self.agent_id,
            duration_days=14,  # Default 2-week experiment
            priority=opportunity.get("priority", "P2"),
            status=HypothesisStatus.PENDING,
            tags=[agent_id, opportunity_type, "taa_generated"],
            metadata={
                "target_agent": agent_id,
                "analysis_timestamp": datetime.now().isoformat(),
            },
        )

        # Log hypothesis creation
        self.notebook.log_activity(
            agent_id=self.agent_id,
            event_type="hypothesis_created",
            value=improvement_pct,
            correlation_id=hypothesis_id,
            data_json=json.dumps({
                "hypothesis_id": hypothesis_id,
                "target_agent": agent_id,
                "metric": opportunity["metric"],
                "expected_improvement_pct": improvement_pct,
            }),
        )

        return hypothesis

    def create_experiment_protocol(self, hypothesis: Hypothesis) -> Dict[str, Any]:
        """
        Design rigorous experiment protocol for hypothesis testing.

        Args:
            hypothesis: Hypothesis to design experiment for

        Returns:
            Experiment protocol with methodology, measurements, and success criteria
        """
        protocol = {
            "experiment_id": f"EXP-{hypothesis.hypothesis_id}-{uuid.uuid4().hex[:8]}",
            "hypothesis_id": hypothesis.hypothesis_id,
            "created_at": datetime.now().isoformat(),
            "created_by": self.agent_id,

            # Experimental design
            "design": {
                "type": "A/B test",  # Control vs Treatment
                "duration_days": hypothesis.duration_days,
                "min_sample_size": hypothesis.min_sample_size,
                "significance_level": hypothesis.p_value_threshold,
                "power_target": 0.80,  # 80% statistical power
            },

            # Measurement protocol
            "measurement": {
                "primary_metric": hypothesis.primary_metric,
                "baseline_value": hypothesis.baseline_value,
                "target_value": hypothesis.target_value,
                "sampling_frequency": "continuous",  # Measure every occurrence
                "quality_checks": [
                    "Check for outliers (MAD method)",
                    "Verify normality assumptions",
                    "Monitor for drift/seasonality",
                ],
            },

            # Statistical validation
            "validation": {
                "test_type": "independent t-test (Welch)",
                "null_hypothesis": f"{hypothesis.primary_metric} unchanged by {hypothesis.intervention}",
                "alternative_hypothesis": f"{hypothesis.primary_metric} improved by ≥{abs(hypothesis.improvement_percent)}%",
                "effect_size_method": "Cohen's d",
                "confidence_interval": f"{hypothesis.confidence_level * 100}%",
            },

            # Success criteria
            "success_criteria": [
                f"p-value < {hypothesis.p_value_threshold}",
                f"Sample size ≥ {hypothesis.min_sample_size}",
                f"Effect size ≥ 0.5 (medium)",
                f"Observed value meets or exceeds {hypothesis.target_value}",
            ],

            # Implementation steps
            "steps": [
                {
                    "step": 1,
                    "action": "Implement intervention in isolated environment",
                    "owner": "DevOps Agent",
                    "duration_hours": 4,
                },
                {
                    "step": 2,
                    "action": "Deploy control and treatment groups (50/50 split)",
                    "owner": "Deployment Agent",
                    "duration_hours": 2,
                },
                {
                    "step": 3,
                    "action": "Collect measurements continuously",
                    "owner": "TAA1sc (Scientist)",
                    "duration_days": hypothesis.duration_days,
                },
                {
                    "step": 4,
                    "action": "Perform statistical analysis",
                    "owner": "TAA1sc (Scientist)",
                    "duration_hours": 2,
                },
                {
                    "step": 5,
                    "action": "Generate KIO decision report",
                    "owner": "TAA1co (Coordinator)",
                    "duration_hours": 1,
                },
            ],

            # Risk assessment
            "risks": [
                {
                    "risk": "Insufficient sample size",
                    "mitigation": "Extend experiment duration if needed",
                    "likelihood": "low",
                },
                {
                    "risk": "Confounding variables (external changes)",
                    "mitigation": "Monitor for external changes, pause if detected",
                    "likelihood": "medium",
                },
                {
                    "risk": "Degraded user experience during experiment",
                    "mitigation": "Automated rollback if error rate increases >10%",
                    "likelihood": "low",
                },
            ],

            # Metadata
            "priority": hypothesis.priority,
            "estimated_total_hours": sum(s.get("duration_hours", 0) for s in protocol["steps"]) + hypothesis.duration_days * 0.5,
            "tags": hypothesis.tags,
        }

        # Log protocol creation
        self.notebook.log_activity(
            agent_id=self.agent_id,
            event_type="protocol_created",
            value=protocol["estimated_total_hours"],
            correlation_id=hypothesis.hypothesis_id,
            data_json=json.dumps({
                "experiment_id": protocol["experiment_id"],
                "hypothesis_id": hypothesis.hypothesis_id,
                "duration_days": hypothesis.duration_days,
            }),
        )

        return protocol

    def validate_input(self, messages: List[Message], context: AgentContext) -> bool:
        """Validate input for TAA1st operations"""
        if not messages:
            return False

        last_message = messages[-1]

        # Expect JSON with agent_id or analysis request
        try:
            data = json.loads(last_message.content)
            return "agent_id" in data or "action" in data
        except json.JSONDecodeError:
            return False

    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """
        Execute TAA1st strategist operations.

        Supported actions:
        - analyze: Analyze agent performance and identify opportunities
        - generate_hypothesis: Create hypothesis from opportunity
        - create_protocol: Design experiment protocol
        """
        if not self.validate_input(messages, context):
            return AgentResponse(
                message=Message(
                    content="Invalid input: Expected JSON with 'agent_id' and 'action'",
                    role="assistant",
                ),
                completed=True,
                metadata={"error": "validation_failed"},
            )

        last_message = messages[-1]
        request = json.loads(last_message.content)
        action = request.get("action", "analyze")

        try:
            if action == "analyze":
                # Analyze agent performance
                agent_id = request["agent_id"]
                lookback_days = request.get("lookback_days", 30)

                analysis = self.analyze_agent_performance(agent_id, lookback_days)

                response_content = f"""# Performance Analysis: {agent_id}

**NNP Score**: {analysis['nnp_score']:.3f}
**Analysis Period**: {lookback_days} days

## Metrics Summary
- **Success Rate**: {analysis['metrics_summary']['success_rate_avg']:.1%}
- **Latency (avg)**: {analysis['metrics_summary']['latency_avg_ms']:.0f}ms
- **Cost (avg)**: ${analysis['metrics_summary']['cost_avg_usd']:.4f}
- **Error Rate**: {analysis['metrics_summary']['error_rate_avg']:.1%}

## Identified Opportunities ({len(analysis['opportunities'])})

"""
                for i, opp in enumerate(analysis['opportunities'], 1):
                    response_content += f"""
### {i}. {opp['type'].replace('_', ' ').title()} ({opp['priority']})
- **Metric**: {opp['metric']}
- **Current**: {opp['current_value']:.4f}
- **Potential Improvement**: {opp['potential_improvement']:.0f}%
- **Intervention**: {opp['intervention']}
"""

                return AgentResponse(
                    message=Message(
                        content=response_content,
                        role="assistant",
                        metadata={"analysis": analysis},
                    ),
                    completed=True,
                )

            elif action == "generate_hypothesis":
                # Generate hypothesis from opportunity
                opportunity = request["opportunity"]
                agent_id = request["agent_id"]

                hypothesis = self.generate_hypothesis(opportunity, agent_id)

                return AgentResponse(
                    message=Message(
                        content=f"""# Hypothesis Generated: {hypothesis.hypothesis_id}

**Statement**: {hypothesis.statement}

**Details**:
- **Type**: {hypothesis.hypothesis_type.value}
- **Metric**: {hypothesis.primary_metric}
- **Baseline**: {hypothesis.baseline_value}
- **Target**: {hypothesis.target_value} ({hypothesis.improvement_percent:+.1f}%)
- **Priority**: {hypothesis.priority}
- **Status**: {hypothesis.status.value}

**Next Step**: Create experiment protocol with action='create_protocol'
""",
                        role="assistant",
                        metadata={"hypothesis": hypothesis.dict()},
                    ),
                    completed=True,
                )

            elif action == "create_protocol":
                # Create experiment protocol
                hypothesis_data = request["hypothesis"]
                hypothesis = Hypothesis(**hypothesis_data)

                protocol = self.create_experiment_protocol(hypothesis)

                return AgentResponse(
                    message=Message(
                        content=f"""# Experiment Protocol: {protocol['experiment_id']}

**Hypothesis**: {hypothesis.hypothesis_id}

## Design
- **Type**: {protocol['design']['type']}
- **Duration**: {protocol['design']['duration_days']} days
- **Min Sample Size**: {protocol['design']['min_sample_size']}
- **Significance Level**: {protocol['design']['significance_level']}

## Success Criteria
{chr(10).join('- ' + c for c in protocol['success_criteria'])}

## Implementation Steps ({len(protocol['steps'])} steps)
{chr(10).join(f"{s['step']}. {s['action']} ({s['owner']})" for s in protocol['steps'])}

**Estimated Total Time**: {protocol['estimated_total_hours']:.1f} hours

**Next Step**: Execute experiment with TAA1sc (Scientist)
""",
                        role="assistant",
                        metadata={"protocol": protocol},
                    ),
                    completed=True,
                )

            else:
                return AgentResponse(
                    message=Message(
                        content=f"Unknown action: {action}. Supported: analyze, generate_hypothesis, create_protocol",
                        role="assistant",
                    ),
                    completed=True,
                    metadata={"error": "unknown_action"},
                )

        except Exception as e:
            return AgentResponse(
                message=Message(
                    content=f"TAA1st execution failed: {str(e)}",
                    role="assistant",
                ),
                completed=True,
                metadata={"error": str(e)},
            )


# Factory function
def create_taa1st_strategist(notebook_path: Optional[str] = None) -> TAA1stStrategist:
    """Factory function to create TAA1st Strategist"""
    return TAA1stStrategist(notebook_path=notebook_path)


if __name__ == "__main__":
    """Demo TAA1st functionality"""
    print("\n" + "=" * 70)
    print("TAA1ST STRATEGIST - DEMO")
    print("=" * 70)

    try:
        strategist = create_taa1st_strategist()

        # Demo: Analyze agent performance
        print("\n1. ANALYZE AGENT PERFORMANCE")
        print("-" * 70)

        analysis = strategist.analyze_agent_performance("H59", lookback_days=30)
        print(f"Agent: H59")
        print(f"NNP Score: {analysis['nnp_score']:.3f}")
        print(f"Opportunities Identified: {len(analysis['opportunities'])}")

        if analysis['opportunities']:
            print("\nTop Opportunity:")
            opp = analysis['opportunities'][0]
            print(f"  Type: {opp['type']}")
            print(f"  Metric: {opp['metric']}")
            print(f"  Potential Improvement: {opp['potential_improvement']}%")
            print(f"  Priority: {opp['priority']}")

            # Demo: Generate hypothesis
            print("\n2. GENERATE HYPOTHESIS")
            print("-" * 70)
            hypothesis = strategist.generate_hypothesis(opp, "H59")
            print(f"Hypothesis ID: {hypothesis.hypothesis_id}")
            print(f"Statement: {hypothesis.statement}")
            print(f"Target: {hypothesis.target_value} ({hypothesis.improvement_percent:+.1f}%)")

            # Demo: Create experiment protocol
            print("\n3. CREATE EXPERIMENT PROTOCOL")
            print("-" * 70)
            protocol = strategist.create_experiment_protocol(hypothesis)
            print(f"Experiment ID: {protocol['experiment_id']}")
            print(f"Duration: {protocol['design']['duration_days']} days")
            print(f"Steps: {len(protocol['steps'])}")
            print(f"Estimated Time: {protocol['estimated_total_hours']:.1f} hours")

        print("\n" + "=" * 70)
        print("TAA1ST STRATEGIST READY")
        print("=" * 70)

    except FileNotFoundError as e:
        print(f"\n❌ ERROR: {e}")
        print("\nRun this first:")
        print("  python3 aican/scripts/init_phase0_infrastructure.py")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
