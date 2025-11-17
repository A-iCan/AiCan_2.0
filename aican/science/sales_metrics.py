"""
Sales Brain Metrics - CRM & Lead Management Agent Performance

Defines metrics for evaluating the Sales Brain (unified CRM and lead management agent).

The Sales Brain combines:
- SalesAgent (lead scoring, qualification)
- ProductAgent (offer generation)
- SalesPricingAgent (pricing optimization)
- CRM integration
- Email outreach automation

Metrics align with industry standards from:
- Salesforce CRM: Lead-to-opportunity conversion, win rates
- HubSpot Sales: Deal velocity, pipeline health
- Gong.io: Conversation intelligence, compliance
- Outreach.io: Outbound metrics, unsubscribe rates

Based on: AiCan Dev Scientific Method
Reference: aican/science/dev_method.py
"""

from aican.science.dev_method import MetricSpec


SALES_BRAIN_METRICS = [
    MetricSpec(
        name="lead_to_opportunity_conversion_rate",
        direction="higher_is_better",
        tolerance=0.0,  # No regression allowed
    ),
    MetricSpec(
        name="opportunity_to_closed_won_rate",
        direction="higher_is_better",
        tolerance=0.0,  # No regression allowed
    ),
    MetricSpec(
        name="average_deal_size_usd",
        direction="higher_is_better",
        tolerance=1000.0,  # Allow $1k decrease
    ),
    MetricSpec(
        name="sales_cycle_days",
        direction="lower_is_better",
        tolerance=3.0,  # Allow 3 days increase
    ),
    MetricSpec(
        name="complaint_rate",
        direction="lower_is_better",
        tolerance=0.0,  # Zero tolerance for complaints
    ),
    MetricSpec(
        name="unsubscribe_rate",
        direction="lower_is_better",
        tolerance=0.0,  # Zero tolerance for increased unsubscribes
    ),
    MetricSpec(
        name="pricing_accuracy_score",
        direction="higher_is_better",
        tolerance=0.05,  # Allow 5% decrease
    ),
]


# Metric collection guidance
METRIC_COLLECTION_GUIDE = {
    "lead_to_opportunity_conversion_rate": {
        "formula": "qualified_opportunities / total_leads",
        "data_source": "CRM pipeline data",
        "sample_period": "30 days minimum",
        "min_sample_size": 50,
    },
    "opportunity_to_closed_won_rate": {
        "formula": "closed_won_deals / total_opportunities",
        "data_source": "CRM closed deals",
        "sample_period": "60 days minimum (account for sales cycle)",
        "min_sample_size": 30,
    },
    "average_deal_size_usd": {
        "formula": "sum(deal_values) / count(closed_won)",
        "data_source": "CRM deal values",
        "sample_period": "60 days minimum",
        "min_sample_size": 30,
    },
    "sales_cycle_days": {
        "formula": "median(days_from_lead_to_close)",
        "data_source": "CRM timestamps",
        "sample_period": "90 days minimum",
        "min_sample_size": 30,
    },
    "complaint_rate": {
        "formula": "customer_complaints / total_outreach",
        "data_source": "Support tickets, email replies",
        "sample_period": "30 days minimum",
        "min_sample_size": 100,
    },
    "unsubscribe_rate": {
        "formula": "unsubscribes / total_emails_sent",
        "data_source": "Email platform (SendGrid, etc.)",
        "sample_period": "30 days minimum",
        "min_sample_size": 100,
    },
    "pricing_accuracy_score": {
        "formula": "1 - abs(agent_price - accepted_price) / accepted_price",
        "data_source": "CRM deal pricing + agent recommendations",
        "sample_period": "60 days minimum",
        "min_sample_size": 30,
    },
}
