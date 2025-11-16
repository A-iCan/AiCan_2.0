"""
Monetization Dashboard Package

Real-time revenue analytics and monitoring for AiCan

Components:
- schema.py: STAR schema database design
- event_pipeline.py: Real-time event streaming
- api.py: FastAPI REST + WebSocket server
- anomaly_detector.py: Statistical anomaly detection
- dashboard.html: Frontend UI

Author: CC (Claude Code)
Date: 2025-11-16
Version: 1.0.0
"""

__version__ = "1.0.0"
__author__ = "CC (Claude Code)"

from .schema import create_database, initialize_dimensions
from .event_pipeline import EventPipeline, track_revenue_event, track_offer_impression
from .anomaly_detector import MonetizationAnomalyDetector

__all__ = [
    'create_database',
    'initialize_dimensions',
    'EventPipeline',
    'track_revenue_event',
    'track_offer_impression',
    'MonetizationAnomalyDetector'
]
