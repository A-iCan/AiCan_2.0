from __future__ import annotations

"""
N8nAutomationAgent: simple wrapper around orchestration client to trigger flows.
"""
from typing import Dict, Any

from aican.orchestration.n8n_client import N8nClient  # type: ignore


class N8nAutomationAgent:
	def __init__(self) -> None:
		self.client = N8nClient()

	def trigger(self, payload: Dict[str, Any]) -> Dict[str, Any]:
		return self.client.trigger_social_post(payload)


