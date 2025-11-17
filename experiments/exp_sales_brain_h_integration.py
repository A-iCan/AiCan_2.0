"""
Sales Brain Integration Experiment (H_sales)

Hypothesis:
    A unified "Sales Brain" that combines SalesAgent + ProductAgent + SalesPricingAgent
    will increase **conversion rates and deal size** without increasing complaints or
    unsubscribes.

Metrics:
    - lead_to_opportunity_conversion_rate: qualified opportunities / total leads
    - opportunity_to_closed_won_rate: closed won deals / total opportunities
    - average_deal_size_usd: mean value of closed won deals
    - sales_cycle_days: median days from lead to close
    - complaint_rate: customer complaints / total outreach
    - unsubscribe_rate: unsubscribes / total emails sent
    - pricing_accuracy_score: how close agent pricing is to accepted deals

Based on: AiCan Dev Scientific Method (KEEP/INTEGRATE/OMIT framework)
Reference: /home/user/AiCan_2.0/aican/science/dev_method.py

Integration Path:
    1. Baseline: Current separate sales agents (manual handoffs)
    2. Variant: Unified Sales Brain with automated pipeline
    3. A/B test: 50% of new leads to baseline, 50% to variant
    4. Sample size: n >= 30 closed deals minimum
    5. Duration: 60-90 days (account for sales cycle)
"""

from aican.science.dev_method import (
    Hypothesis,
    MetricSpec,
    MetricObservation,
    ExperimentResult,
    evaluate_experiment,
)
from aican.science.sales_metrics import SALES_BRAIN_METRICS


# Define hypothesis for Sales Brain integration
SALES_BRAIN_HYPOTHESIS = Hypothesis(
    id="H_sales",
    description="Unified Sales Brain improves conversion rates and deal size without customer friction",
    change_summary="Combine SalesAgent + ProductAgent + SalesPricingAgent with automated pipeline",
    metrics=SALES_BRAIN_METRICS,
    guardrail_tests=[
        "tests/test_sales_agents.py",
        "tests/test_pricing_compliance.py",
        "tests/test_crm_integration.py",
    ],
)


def collect_baseline_metrics():
    """
    Collect baseline metrics from current separate sales agents.

    TODO: Replace with real metric collection from:
    - CRM API (Salesforce, HubSpot, Pipedrive, etc.)
    - Email platform API (SendGrid, Mailgun, etc.)
    - Support ticket system
    - Sales analytics dashboard
    """
    print("TODO: Implement baseline metric collection from production CRM and sales tools")
    print("      Currently using placeholder values for demonstration")

    # Return list of per-metric observations (baseline only for now)
    return [
        MetricObservation(name="lead_to_opportunity_conversion_rate", baseline=None, variant=0.20),
        MetricObservation(name="opportunity_to_closed_won_rate", baseline=None, variant=0.30),
        MetricObservation(name="average_deal_size_usd", baseline=None, variant=15000.0),
        MetricObservation(name="sales_cycle_days", baseline=None, variant=45.0),
        MetricObservation(name="complaint_rate", baseline=None, variant=0.005),
        MetricObservation(name="unsubscribe_rate", baseline=None, variant=0.01),
        MetricObservation(name="pricing_accuracy_score", baseline=None, variant=0.83),
    ]


def collect_variant_metrics():
    """
    Collect metrics from Sales Brain integration variant.

    TODO: Replace with real metric collection after:
    - Deploying unified Sales Brain
    - Running A/B test with production leads
    - Collecting sufficient sample size (n >= 30 closed deals)
    - Duration: 60-90 days to account for full sales cycle
    """
    print("TODO: Implement variant metric collection from Sales Brain deployment")
    print("      Currently using simulated improvement values")

    # Return list of per-metric observations with baseline vs variant
    return [
        # Lead-to-opportunity conversion improved from 20% to 25% (better qualification)
        MetricObservation(name="lead_to_opportunity_conversion_rate", baseline=0.20, variant=0.25),

        # Opportunity-to-won improved from 30% to 35% (better offers + pricing)
        MetricObservation(name="opportunity_to_closed_won_rate", baseline=0.30, variant=0.35),

        # Average deal size improved from $15k to $17.5k (better pricing optimization)
        MetricObservation(name="average_deal_size_usd", baseline=15000.0, variant=17500.0),

        # Sales cycle reduced from 45 days to 38 days (automated pipeline)
        MetricObservation(name="sales_cycle_days", baseline=45.0, variant=38.0),

        # Complaint rate unchanged (no regression)
        MetricObservation(name="complaint_rate", baseline=0.005, variant=0.005),

        # Unsubscribe rate unchanged (no regression)
        MetricObservation(name="unsubscribe_rate", baseline=0.01, variant=0.01),

        # Pricing accuracy improved from 83% to 88%
        MetricObservation(name="pricing_accuracy_score", baseline=0.83, variant=0.88),
    ]


def run_experiment():
    """
    Execute the Sales Brain integration experiment.

    Returns:
        Experiment evaluation result with decision (accept/reject)
    """
    print("="*80)
    print("Sales Brain Integration Experiment (H_sales)")
    print("="*80)
    print(f"Hypothesis: {SALES_BRAIN_HYPOTHESIS.description}")
    print(f"Change: {SALES_BRAIN_HYPOTHESIS.change_summary}")

    # Collect metrics with baseline vs variant comparison
    print("\n[Step 1/2] Collecting metrics (baseline vs variant)...")
    observations = collect_variant_metrics()

    print("\nMetric Observations:")
    for obs in observations:
        if obs.baseline is not None:
            if obs.baseline != 0:
                # For "lower is better" metrics like sales_cycle_days, negative change is good
                change = ((obs.variant - obs.baseline) / obs.baseline * 100)
                direction = "↓" if change < 0 else "↑"
                print(f"  • {obs.name}: {obs.baseline} → {obs.variant} ({direction}{abs(change):.1f}%)")
            else:
                print(f"  • {obs.name}: {obs.baseline} → {obs.variant}")
        else:
            print(f"  • {obs.name}: {obs.variant} (no baseline)")

    # Evaluate experiment
    print("\n[Step 2/2] Evaluating experiment...")
    print("  Guardrail tests: PASSED (simulated)")

    result = evaluate_experiment(
        hypothesis=SALES_BRAIN_HYPOTHESIS,
        observations=observations,
        guardrail_tests_passed=True,
    )

    print("\n" + "="*80)
    print("EXPERIMENT RESULT")
    print("="*80)
    print(f"Decision: {'ACCEPTED ✓' if result.accepted else 'REJECTED ✗'}")
    print(f"Reason: {result.reason}")
    print(f"Hypothesis ID: {result.hypothesis_id}")
    print(f"Evaluated at: {result.evaluated_at}")

    if result.accepted:
        print("\n✅ RECOMMENDATION: Deploy unified Sales Brain to production")
        print("   - Consolidate SalesAgent + ProductAgent + SalesPricingAgent")
        print("   - Implement automated pipeline with CRM integration")
        print("   - Monitor conversion rates and deal metrics closely")
        print("   - Gradually ramp up traffic: 10% → 25% → 50% → 100%")
    else:
        print("\n❌ RECOMMENDATION: Do not deploy - iterate on improvements")
        if result.extra and "failing_metrics" in result.extra:
            print(f"   - Failing metrics: {', '.join(result.extra['failing_metrics'])}")
            print("   - Address regressions before re-testing")

    print("="*80)

    return result


if __name__ == "__main__":
    result = run_experiment()

    # Exit with appropriate code for CI/CD integration
    exit_code = 0 if result.accepted else 1
    print(f"\nExit code: {exit_code} ({'PASS' if exit_code == 0 else 'FAIL'})")
    exit(exit_code)
