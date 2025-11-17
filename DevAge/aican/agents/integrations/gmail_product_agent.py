from __future__ import annotations

"""
GmailProductAgent (stub): prepares product offer emails and (optionally) sends via Gmail API.
- Dry-run by default to keep tests safe.
- When GOOGLE_AI_API_KEY and Gmail credentials are present (future), wire actual API.
"""
import os
from dataclasses import dataclass
from typing import Dict, Any, Optional


@dataclass
class GmailSendResult:
	status: str
	external_id: Optional[str]
	error: Optional[str]
	raw: Dict[str, Any]


class GmailProductAgent:
	def __init__(self, dry_run: bool = True) -> None:
		self.dry_run = dry_run
		self.api_key = os.environ.get("GOOGLE_AI_API_KEY")

	def prepare_email(self, lead_email: str, subject: str, body: str) -> Dict[str, Any]:
		return {
			"to": lead_email,
			"subject": subject,
			"body": body,
			"from": "no-reply@aican.dev",
		}

	def send(self, message: Dict[str, Any]) -> GmailSendResult:
		if self.dry_run or not self.api_key:
			return GmailSendResult(status="SUCCESS", external_id=None, error=None, raw={"dry_run": True, **message})
		# Placeholder for future Gmail API wiring
		return GmailSendResult(status="FAILED", external_id=None, error="Gmail API not wired", raw={})


