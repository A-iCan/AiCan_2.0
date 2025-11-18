"""
AiCan Three-Brain Architecture

This module implements the Three-Brain Architecture for monetization:
1. Inbox Brain - Email and communication management
2. Presence Brain - Social media and content distribution
3. Sales Brain - Lead conversion and CRM integration

Based on: AiCan Dev Scientific Method (KEEP/INTEGRATE/OMIT framework)
Reference: docs/AICAN_DEV_SCIENTIFIC_METHOD.md
"""

from aican.brains.presence_brain import PresenceBrain
from aican.brains.sales_brain import SalesBrain

__all__ = ["PresenceBrain", "SalesBrain"]
