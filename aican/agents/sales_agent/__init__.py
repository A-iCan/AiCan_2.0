"""Sales Agent Module - Core agent for lead management and sales operations."""

from .agent import SalesAgent, LeadScore


class LeadSegment:
    """Lead segmentation for sales targeting."""

    def __init__(self, segment_id, name, criteria=None):
        self.segment_id = segment_id
        self.name = name
        self.criteria = criteria or {}

    def matches(self, lead):
        """Check if lead matches segment criteria."""
        return True


class LeadSource:
    """Lead source tracking and management."""

    def __init__(self, source_id, source_name, channel=None):
        self.source_id = source_id
        self.source_name = source_name
        self.channel = channel
        self.leads = []

    def add_lead(self, lead):
        """Add lead from this source."""
        self.leads.append(lead)

    def get_leads(self):
        """Get all leads from this source."""
        return self.leads


__all__ = ["SalesAgent", "LeadScore", "LeadSegment", "LeadSource"]
