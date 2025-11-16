from typing import Optional, Dict, Any

from aican.monetization.social.orchestrator import execute_social_post_orchestration


def orchestrate_facebook(
	*,
	caption: str,
	guardrail_passed: bool,
	dry_run: bool,
	campaign_id: Optional[str],
	correlation_id: Optional[str] = None,
) -> Dict[str, Any]:
	return execute_social_post_orchestration(
		post_payload={"caption": caption},
		guardrail_passed=guardrail_passed,
		dry_run=dry_run,
		campaign_id=campaign_id,
		channel="FACEBOOK",
		correlation_id=correlation_id,
	)


def orchestrate_instagram(
	*,
	caption: str,
	guardrail_passed: bool,
	dry_run: bool,
	campaign_id: Optional[str],
	correlation_id: Optional[str] = None,
) -> Dict[str, Any]:
	return execute_social_post_orchestration(
		post_payload={"caption": caption},
		guardrail_passed=guardrail_passed,
		dry_run=dry_run,
		campaign_id=campaign_id,
		channel="INSTAGRAM",
		correlation_id=correlation_id,
	)


