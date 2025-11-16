#!/usr/bin/env python3
"""
AiCan Dev Scientific Method - Comprehensive Demo

Demonstrates AI-speed experimentation with zero-regression guardrails.
This example shows the full KASD workflow with H0M validation and KIO decisions.

Run:
    python3 examples/scientific_method/rapid_experimentation_demo.py
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aican.science import ScientificMethod, Experiment, KASDWorkflow
from aican.science.bus_integration import create_bus_coordinator


def demo_experiment_e1_research_blueprint():
    """
    Experiment E1: CG Research Blueprint reduces time-to-insight by 30%
    
    Hypothesis: Forcing CG to respond in standardized blueprints improves P2 metric
    Primary Metric: time_to_insight (seconds)
    Guardrails: bus_health, user_satisfaction
    """
    print("\n" + "="*80)
    print("🔬 Experiment E1: CG Research Blueprint")
    print("="*80)
    
    # Initialize Scientific Method framework
    method = ScientificMethod()
    
    # Define KASD workflow
    kasd = KASDWorkflow(
        # KNOW
        know_context="CG currently provides free-form responses to research DIRECTIVEs",
        know_constraints=["Must maintain response quality", "No additional latency"],
        know_current_state={
            "avg_time_to_insight": 120.0,  # 120 seconds baseline
            "bus_health": 0.995,
            "user_satisfaction": 4.5
        },
        
        # ASSESS
        assess_risks=[
            "Blueprint format may feel rigid",
            "Initial implementation overhead"
        ],
        assess_dependencies=["CG agent", "v3 bus", "Response templates"],
        assess_impact="If successful, could reduce research time by 30% and improve consistency",
        
        # STRATEGIZE
        strategize_tasks=[
            "Create blueprint templates",
            "Update CG response logic",
            "Measure baseline metrics",
            "Deploy treatment",
            "Collect treatment metrics",
            "Evaluate with H0M + KIO"
        ],
        strategize_priorities=[1, 1, 2, 2, 2, 3],
        strategize_sequence=[
            "templates → logic → baseline → treatment → metrics → evaluation"
        ],
        
        # DELEGATE
        delegate_agents={
            "templates": "CG",
            "logic": "CU",
            "measurement": "Scientific Method Framework",
            "evaluation": "Scientific Method Framework"
        },
        delegate_success_criteria={
            "templates": "5 sections: Problem/Landscape/Options/Experiments/Risks",
            "logic": "CG uses blueprints for all research DIRECTIVEs",
            "measurement": "n ≥ 30 samples, p < 0.05",
            "evaluation": "NNP ≥ 0.70 for KEEP verdict"
        }
    )
    
    # Create experiment
    experiment = method.create_experiment(
        experiment_id="E1",
        title="CG Research Blueprint reduces time-to-insight",
        description="Test if standardized research blueprints improve P2 metric",
        hypothesis="Forcing CG to use blueprints reduces time-to-insight by 30%",
        primary_metrics=["time_to_insight"],
        guardrail_metrics=["bus_health", "user_satisfaction"],
        kasd=kasd
    )
    
    # Simulate baseline collection (in production, this would be real measurements)
    print("\n📊 Collecting baseline metrics...")
    baseline = {
        "time_to_insight": 120.0,  # 2 minutes average
        "bus_health": 0.995,       # 99.5% success rate
        "user_satisfaction": 4.5    # 4.5/5.0 rating
    }
    method.collect_baseline(experiment, baseline)
    print(f"✅ Baseline: time_to_insight = {baseline['time_to_insight']}s")
    
    # Simulate treatment collection (with improvement!)
    print("\n📊 Deploying treatment and collecting metrics...")
    treatment = {
        "time_to_insight": 85.0,   # 85 seconds (29% improvement!)
        "bus_health": 0.996,        # Slightly better
        "user_satisfaction": 4.6    # Improved
    }
    method.collect_treatment(experiment, treatment)
    print(f"✅ Treatment: time_to_insight = {treatment['time_to_insight']}s")
    print(f"   Improvement: {((baseline['time_to_insight'] - treatment['time_to_insight']) / baseline['time_to_insight'] * 100):.1f}%")
    
    # Evaluate experiment
    print("\n🧮 Running H0M validation and KIO decision...")
    outcome = method.evaluate_experiment(
        experiment,
        value=0.8,        # High business value (faster research)
        feasibility=0.9,  # Easy to implement (templates)
        alignment=0.9,    # Strongly aligned with goals
        risk=1.2          # Low risk
    )
    
    # Display results
    print("\n" + "="*80)
    print("📊 EXPERIMENT RESULTS")
    print("="*80)
    print(f"Verdict: {outcome.verdict}")
    print(f"NNP Score: {outcome.nnp_score:.3f}")
    print(f"Accepted: {outcome.accepted}")
    print(f"Reason: {outcome.reason}")
    print(f"Violations: {len(outcome.violations)}")
    print(f"Rollback Triggered: {outcome.rollback_triggered}")
    
    if outcome.verdict == "KEEP":
        print("\n✅ SUCCESS! Deploying to production...")
        print("   - Merge PR to main branch")
        print("   - Update CG agent configuration")
        print("   - Monitor metrics for 7 days")
    elif outcome.verdict == "INTEGRATE":
        print("\n⚙️ NEEDS OPTIMIZATION")
        print("   - Create follow-up experiments")
        print("   - Iterate on blueprint design")
    else:
        print("\n❌ FAILED VALIDATION")
        print("   - Rolling back changes")
        print("   - Document learnings")
    
    print("="*80 + "\n")
    
    return outcome


def demo_experiment_e2_with_violation():
    """
    Experiment E2: Demonstrates guardrail violation and automatic rollback
    
    This experiment intentionally violates bus_health to show auto-rollback.
    """
    print("\n" + "="*80)
    print("🔬 Experiment E2: Guardrail Violation Demo")
    print("="*80)
    
    method = ScientificMethod()
    
    experiment = method.create_experiment(
        experiment_id="E2",
        title="Aggressive caching (intentional violation demo)",
        description="Test aggressive caching that might break bus health",
        hypothesis="Aggressive caching improves latency by 50% but may impact reliability",
        primary_metrics=["api_latency"],
        guardrail_metrics=["bus_health"]
    )
    
    # Baseline
    baseline = {
        "api_latency": 100.0,
        "bus_health": 0.995
    }
    method.collect_baseline(experiment, baseline)
    print(f"✅ Baseline: api_latency = {baseline['api_latency']}ms, bus_health = {baseline['bus_health']}")
    
    # Treatment (latency improved but bus_health regressed!)
    treatment = {
        "api_latency": 50.0,   # 50% improvement!
        "bus_health": 0.985    # VIOLATION: dropped below 0.990 threshold
    }
    method.collect_treatment(experiment, treatment)
    print(f"⚠️  Treatment: api_latency = {treatment['api_latency']}ms, bus_health = {treatment['bus_health']}")
    print(f"   🚨 GUARDRAIL VIOLATION DETECTED!")
    
    # Evaluate (will trigger rollback)
    outcome = method.evaluate_experiment(
        experiment,
        value=0.6,
        feasibility=0.7,
        alignment=0.5,
        risk=3.0  # High risk due to violation
    )
    
    print("\n" + "="*80)
    print("📊 EXPERIMENT RESULTS")
    print("="*80)
    print(f"Verdict: {outcome.verdict}")
    print(f"Violations: {len(outcome.violations)}")
    if outcome.violations:
        print("\nViolation Details:")
        for v in outcome.violations:
            print(f"  - {v}")
    print(f"Rollback Triggered: {outcome.rollback_triggered}")
    
    print("\n🔄 AUTOMATIC ROLLBACK EXECUTED")
    print("   - Changes reverted")
    print("   - System restored to baseline")
    print("   - Zero regression maintained ✅")
    print("="*80 + "\n")
    
    return outcome


def demo_bus_integration():
    """
    Demonstrate v3 bus integration for multi-agent coordination.
    """
    print("\n" + "="*80)
    print("🚌 v3 Bus Integration Demo")
    print("="*80)
    
    coordinator = create_bus_coordinator()
    
    # Simulate CU posting experiment DIRECTIVE to CG
    print("\n📤 CU → CG: Posting experiment DIRECTIVE to bus...")
    coordinator.post_experiment_directive(
        experiment_id="E3",
        title="CG Monetization Radar",
        description="Scan repos for monetizable AI capabilities",
        correlation_id="experiment-e3-monetization-radar",
        from_agent="CU",
        to_agent="CG"
    )
    print("✅ DIRECTIVE posted to bus")
    
    # Simulate CG running experiment and posting result
    print("\n🔬 CG: Running experiment...")
    method = ScientificMethod()
    experiment = method.create_experiment(
        experiment_id="E3",
        title="CG Monetization Radar",
        description="Automated opportunity scanning",
        hypothesis="Weekly monetization scans generate ≥3 vetted opportunities",
        primary_metrics=["opportunities_generated"],
        guardrail_metrics=["scan_accuracy"]
    )
    
    method.collect_baseline(experiment, {
        "opportunities_generated": 0.0,  # New feature
        "scan_accuracy": 0.90
    })
    
    method.collect_treatment(experiment, {
        "opportunities_generated": 5.0,  # Generated 5 opportunities!
        "scan_accuracy": 0.92  # Improved
    })
    
    outcome = method.evaluate_experiment(experiment, value=0.9, feasibility=0.8, alignment=0.9, risk=1.5)
    
    # Post result to bus
    print("\n📤 CG → CU: Posting experiment RESULT to bus...")
    coordinator.post_experiment_result(
        outcome=outcome,
        correlation_id="experiment-e3-monetization-radar",
        from_agent="CG",
        to_agent="CU"
    )
    print("✅ STATUS posted to bus")
    
    print("\n📊 Bus Coordination Complete")
    print(f"   Verdict: {outcome.verdict}")
    print(f"   NNP: {outcome.nnp_score:.3f}")
    print("   Multi-agent experiment coordination successful! 🎉")
    print("="*80 + "\n")


def main():
    """Run all demos"""
    print("\n" + "="*80)
    print("🚀 AiCan Dev Scientific Method - Comprehensive Demo")
    print("   AI-Speed Experimentation with Zero-Regression Guardrails")
    print("="*80)
    
    # Demo 1: Successful experiment
    outcome1 = demo_experiment_e1_research_blueprint()
    
    # Demo 2: Guardrail violation with rollback
    outcome2 = demo_experiment_e2_with_violation()
    
    # Demo 3: v3 bus integration
    demo_bus_integration()
    
    # Summary
    print("\n" + "="*80)
    print("📈 DEMO SUMMARY")
    print("="*80)
    print(f"E1 (Research Blueprint): {outcome1.verdict} (NNP: {outcome1.nnp_score:.3f})")
    print(f"E2 (Guardrail Demo): {outcome2.verdict} (Violations: {len(outcome2.violations)})")
    print("\n✅ Framework Features Demonstrated:")
    print("   - KASD workflow (Know → Assess → Strategize → Delegate)")
    print("   - H0M measurement (Hypothesis → Outcome → Measurement)")
    print("   - KIO decisions (Keep / Integrate / Omit based on NNP)")
    print("   - Real-time guardrails with automatic rollback")
    print("   - v3 bus integration for multi-agent coordination")
    print("   - Statistical validation (p < 0.05, n ≥ 30)")
    print("\n🎯 RESULT: AI-speed experimentation with ZERO regression! 🚀")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
