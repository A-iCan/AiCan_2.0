"""
Presence Brain Metrics - Social Media & Marketing Agent Performance

Defines metrics for evaluating the Presence Brain (unified social media and marketing agent).

The Presence Brain combines:
- FacebookAgent
- InstagramAgent
- Content generation & scheduling
- Brand voice consistency
- Engagement optimization

Metrics align with industry standards from:
- Meta Business Suite: Engagement rate, reach, impressions
- HubSpot Marketing: Lead capture rate, conversion tracking
- Salesforce Marketing Cloud: Campaign performance, brand safety

Based on: AiCan Dev Scientific Method
Reference: aican/science/dev_method.py
"""

from aican.science.dev_method import MetricSpec


PRESENCE_BRAIN_METRICS = [
    MetricSpec(
        name="engagement_rate",
        direction="higher_is_better",
        tolerance=0.0,  # No regression allowed
    ),
    MetricSpec(
        name="lead_capture_rate",
        direction="higher_is_better",
        tolerance=0.0,  # No regression allowed
    ),
    MetricSpec(
        name="brand_voice_consistency_score",
        direction="higher_is_better",
        tolerance=0.05,  # Allow 5% deviation
    ),
    MetricSpec(
        name="spam_report_rate",
        direction="lower_is_better",
        tolerance=0.0,  # Zero tolerance
    ),
    MetricSpec(
        name="brand_incident_rate",
        direction="lower_is_better",
        tolerance=0.0,  # Zero tolerance for brand safety violations
    ),
    MetricSpec(
        name="content_generation_latency_ms",
        direction="lower_is_better",
        tolerance=500.0,  # Allow up to 500ms increase
    ),
]


# Metric collection guidance
METRIC_COLLECTION_GUIDE = {
    "engagement_rate": {
        "formula": "(likes + comments + shares) / impressions",
        "data_source": "Meta Business API, Instagram Insights API",
        "sample_period": "7 days minimum",
        "min_sample_size": 30,
    },
    "lead_capture_rate": {
        "formula": "leads_captured / total_interactions",
        "data_source": "CRM integration, UTM tracking",
        "sample_period": "7 days minimum",
        "min_sample_size": 30,
    },
    "brand_voice_consistency_score": {
        "formula": "average_similarity_to_brand_voice_embedding",
        "data_source": "Content analysis pipeline",
        "sample_period": "All generated content",
        "min_sample_size": 20,
    },
    "spam_report_rate": {
        "formula": "spam_reports / total_posts",
        "data_source": "Platform APIs (FB, IG)",
        "sample_period": "30 days minimum",
        "min_sample_size": 50,
    },
    "brand_incident_rate": {
        "formula": "incidents / total_posts",
        "data_source": "Manual review + automated checks",
        "sample_period": "All generated content",
        "min_sample_size": 50,
    },
    "content_generation_latency_ms": {
        "formula": "p95(generation_time_ms)",
        "data_source": "Agent telemetry logs",
        "sample_period": "All requests",
        "min_sample_size": 50,
    },
}
