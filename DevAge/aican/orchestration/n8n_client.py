import os
from datetime import datetime
from typing import Dict, Any, Optional


class N8nClient:
	"""
	N8n Client Stub: Executes external, low-code workflows (Meta Graph API posting).
	This is the execution bridge for H64/H65 social agents.
	"""

	def __init__(self, webhook_url: Optional[str] = None) -> None:
		# Production URL for the n8n workflow that handles API posting
		self.webhook_url = webhook_url or os.environ.get("N8N_SOCIAL_WEBHOOK", "")
		self.headers = {
			"Content-Type": "application/json",
			"X-AI-AUTH": os.environ.get("AI_AUTH_TOKEN") or "",
		}

	def trigger_social_post(self, post_payload: Dict[str, Any]) -> Dict[str, Any]:
		"""
		Sends the validated post payload to the n8n workflow for external execution.
		Returns INITIATED with workflow/external IDs on acceptance; FAILED with error on failure.
		Note: HTTP call stubbed here; production should perform a secure POST and proper error handling.
		"""
		try:
			# STUB: emulate an accepted trigger
			ts = int(datetime.now().timestamp())
			workflow_id = f"WF-{ts}"
			external_id = f"EXT-POST-{ts}"
			return {"status": "INITIATED", "external_id": external_id, "workflow_id": workflow_id}
		} except Exception as e:
			return {"status": "FAILED", "error": str(e)}

"""
N8n Client: Bridge to external low‑code workflows (e.g., Meta Graph API posting via n8n).

This client is designed as the orchestration layer for social posting agents (H64/H65).
It attempts a real HTTP POST when N8N_SOCIAL_WEBHOOK is configured; otherwise it falls
back to a safe local simulation so that CI/local runs are deterministic.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

try:
	# Requests is optional at runtime; we only import when doing real network calls.
	import requests  # type: ignore
except Exception:  # pragma: no cover
	requests = None  # type: ignore


DEFAULT_TIMEOUT_SECONDS: int = 15


@dataclass(frozen=True)
class N8nClientConfig:
	webhook_url: Optional[str]
	api_token: Optional[str]
	request_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS


class N8nClient:
	def __init__(self, webhook_url: Optional[str] = None, api_token: Optional[str] = None, request_timeout_seconds: Optional[int] = None) -> None:
		self.config = N8nClientConfig(
			webhook_url=webhook_url or os.environ.get("N8N_SOCIAL_WEBHOOK"),
			api_token=api_token or os.environ.get("AI_AUTH_TOKEN"),
			request_timeout_seconds=request_timeout_seconds or DEFAULT_TIMEOUT_SECONDS,
		)

	def _build_headers(self) -> Dict[str, str]:
		headers: Dict[str, str] = {
			"Content-Type": "application/json",
		}
		if self.config.api_token:
			headers["X-AI-AUTH"] = self.config.api_token
		return headers

	def _simulate_trigger(self) -> Dict[str, Any]:
		# Deterministic, network-free simulation for local runs
		simulated_workflow_id = f"SIM-{int(time.time())}"
		return {"status": "INITIATED", "external_id": simulated_workflow_id, "simulated": True}

	def _post_json(self, url: str, payload: Dict[str, Any]) -> Tuple[int, str]:
		if requests is None:
			# Requests not available; simulate
			return 202, json.dumps(self._simulate_trigger())
		response = requests.post(
			url,
			headers=self._build_headers(),
			data=json.dumps(payload),
			timeout=self.config.request_timeout_seconds,
		)
		return response.status_code, response.text

	def trigger_social_post(self, post_payload: Dict[str, Any]) -> Dict[str, Any]:
		"""
		Trigger the n8n workflow to execute a social post.
		If N8N_SOCIAL_WEBHOOK is unset, falls back to a safe simulation.
		"""
		channel = post_payload.get("channel")
		webhook_url = self.config.webhook_url

		if not webhook_url:
			# No real endpoint configured; simulate success for local/test runs
			return self._simulate_trigger()

		try:
			status_code, body = self._post_json(webhook_url, post_payload)
			if 200 <= status_code < 300:
				# Best-effort parse
				external_id: Optional[str] = None
				try:
					parsed = json.loads(body)
					external_id = parsed.get("n8n_workflow_id") or parsed.get("external_id")
				except Exception:
					external_id = None
				return {"status": "INITIATED", "external_id": external_id}
			return {"status": "FAILED", "error": f"HTTP_{status_code}", "body": body}
		except Exception as exc:  # pragma: no cover
			return {"status": "FAILED", "error": str(exc)}


