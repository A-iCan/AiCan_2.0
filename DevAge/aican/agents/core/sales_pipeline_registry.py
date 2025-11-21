"""
SalesPipelineRegistry: Specialized registry for monetization agents (H59, H60, H64, H65).
Provides optimized, faster lookup for the core revenue-generating agents.
"""
from __future__ import annotations

from typing import Dict, Any, Optional


class SalesPipelineRegistry:
    def __init__(self) -> None:
        # The specialized registry holds optimized mapping data for monetization agents
        self._registry: Dict[str, Dict[str, Any]] = {
            "H59_PRODUCT_AGENT": {"class": "ProductAgent", "path": "agents.product"},
            "H60_SALES_AGENT": {"class": "SalesAgent", "path": "agents.sales"},
            "H64_FB_AGENT": {"class": "FacebookAgent", "path": "agents.social"},
            "H65_IG_AGENT": {"class": "InstagramAgent", "path": "agents.social"},
        }

    def lookup(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """
        Optimized lookup function for monetization agents.
        This is a constant time O(1) lookup, faster than scanning a monolithic registry.
        """
        if not agent_id:
            return None
        return self._registry.get(agent_id.upper())


