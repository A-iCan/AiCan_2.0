import json
import os
import time
import hmac
import hashlib
from datetime import datetime
from typing import Dict, Any, Optional, Tuple


class N8nClient:
	"""
	Execution bridge for H64/H65 social agents that trigger external n8n workflows.
	P0 HARDENING: Includes automated retry logic with exponential backoff + HMAC signatures.
	"""

	MAX_RETRIES = 3
	BACKOFF_BASE_SECONDS = 2  # 2, 4, 8 ...

	def __init__(self, webhook_url: Optional[str] = None) -> None:
		# Production URL for the n8n workflow that handles API posting
		self.webhook_url = webhook_url or os.environ.get("N8N_SOCIAL_WEBHOOK", "")
		self.headers = {
			"Content-Type": "application/json",
			"X-AI-AUTH": os.environ.get("AI_AUTH_TOKEN") or "",
		}
		self.hmac_secret = os.environ.get("N8N_HMAC_SECRET", "")

	def validate_environment(self) -> Tuple[bool, Optional[str]]:
		"""
		Validates required environment configuration for safe execution.
		Returns (ok, error_message). Error message None on success.
		"""
		if not self.webhook_url:
			return False, "missing_webhook_url"
		return True, None

	@staticmethod
	def build_idempotency_key(payload: Dict[str, Any], *, keys: Tuple[str, ...] = ("campaign_id", "channel")) -> str:
		"""
		Builds a deterministic idempotency key from the payload using selected keys.
		Default keys ensure one trigger per campaign+channel.
		"""
		values = "|".join(str(payload.get(k, "")) for k in keys)
		return hashlib.sha256(values.encode("utf-8")).hexdigest()

	def build_signature(self, payload: Dict[str, Any]) -> Optional[str]:
		"""Computes an HMAC-SHA256 signature over canonical JSON when secret is configured."""
		if not self.hmac_secret:
			return None
		body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
		return hmac.new(self.hmac_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()

	def _simulate_http_trigger(self, attempt_index: int) -> Dict[str, Any]:
		"""
		Stubbed transport until real HTTP wiring is enabled.
		Optionally simulate transient failures via N8N_STUB_FAIL=True on first N attempts.
		"""
		should_fail = os.environ.get("N8N_STUB_FAIL", "False") == "True"
		if should_fail and attempt_index < self.MAX_RETRIES - 1:
			raise TimeoutError("stubbed transient timeout")
		ts = int(datetime.now().timestamp())
		return {"status": "HTTP_200_ACCEPTED", "n8n_workflow_id": f"WF-{ts}", "external_id": f"EXT-POST-{ts}"}

	def trigger_social_post(self, post_payload: Dict[str, Any]) -> Dict[str, Any]:
		"""
		Sends the validated post payload to n8n with retries.
		Returns INITIATED with workflow/external IDs on acceptance; FAILED with error on failure.
		"""
		ok, err = self.validate_environment()
		if not ok:
			return {"status": "FAILED", "error": err}

		idem = self.build_idempotency_key(post_payload)
		signature = self.build_signature(post_payload)

		last_error: Optional[str] = None
		for attempt in range(self.MAX_RETRIES):
			try:
				print(f"N8N TRIGGER attempt {attempt + 1}/{self.MAX_RETRIES}")
				resp = self._simulate_http_trigger(attempt)
				if resp.get("status") == "HTTP_200_ACCEPTED":
					result = {
						"status": "INITIATED",
						"external_id": resp.get("external_id"),
						"workflow_id": resp.get("n8n_workflow_id"),
						"idempotency_key": idem,
					}
					if signature:
						result["signature"] = signature
					return result
				last_error = f"unexpected_status:{resp.get('status')}"
				raise RuntimeError(last_error)
			except Exception as e:
				last_error = str(e)
				if attempt < self.MAX_RETRIES - 1:
					sleep_s = self.BACKOFF_BASE_SECONDS ** (attempt + 1)
					print(f"N8N retrying in {sleep_s}s due to: {last_error}")
					time.sleep(sleep_s)
				else:
					break

		return {"status": "FAILED", "error": f"N8N Execution Failed after {self.MAX_RETRIES} attempts: {last_error or 'unknown'}"}

