import os
import hashlib
from datetime import datetime
from typing import Dict, Any, Optional, Tuple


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

	def trigger_social_post(self, post_payload: Dict[str, Any]) -> Dict[str, Any]:
		"""
		Sends the validated post payload to the n8n workflow for external execution.
		Returns INITIATED with workflow/external IDs on acceptance; FAILED with error on failure.
		Note: HTTP call is stubbed here; production should perform a secure POST and robust error handling.
		"""
		try:
			ok, err = self.validate_environment()
			if not ok:
				return {"status": "FAILED", "error": err}
			# STUB: emulate an accepted trigger; attach idempotency key for observability
			idem = self.build_idempotency_key(post_payload)
			ts = int(datetime.now().timestamp())
			workflow_id = f"WF-{ts}"
			external_id = f"EXT-POST-{ts}"
			return {"status": "INITIATED", "external_id": external_id, "workflow_id": workflow_id, "idempotency_key": idem}
		except Exception as e:
			return {"status": "FAILED", "error": str(e)}

import os
import hashlib
from datetime import datetime
from typing import Dict, Any, Optional, Tuple


class N8nClient:
	"""
	N8n Client Stub: Executes external, low-code workflows (Meta Graph API posting).
	Execution bridge for H64/H65 social agents.
	"""

	def __init__(self, webhook_url: Optional[str] = None) -> None:
		self.webhook_url = webhook_url or os.environ.get("N8N_SOCIAL_WEBHOOK", "")
		self.headers = {
			"Content-Type": "application/json",
			"X-AI-AUTH": os.environ.get("AI_AUTH_TOKEN") or "",
		}

	def validate_environment(self) -> Tuple[bool, Optional[str]]:
		if not self.webhook_url:
			return False, "missing_webhook_url"
		return True, None

	@staticmethod
	def build_idempotency_key(payload: Dict[str, Any], *, keys: Tuple[str, ...] = ("campaign_id", "channel")) -> str:
		values = "|".join(str(payload.get(k, "")) for k in keys)
		return hashlib.sha256(values.encode("utf-8")).hexdigest()

	def trigger_social_post(self, post_payload: Dict[str, Any]) -> Dict[str, Any]:
		try:
			ok, err = self.validate_environment()
			if not ok:
				return {"status": "FAILED", "error": err}
			idem = self.build_idempotency_key(post_payload)
			ts = int(datetime.now().timestamp())
			return {
				"status": "INITIATED",
				"external_id": f"EXT-POST-{ts}",
				"workflow_id": f"WF-{ts}",
				"idempotency_key": idem,
			}
		except Exception as e:
			return {"status": "FAILED", "error": str(e)}


