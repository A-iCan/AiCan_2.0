"""
Alert dispatcher that reuses production alerting channels to emit
verification violation alerts without starting the full evaluator loop.

It maps the repository's `integrations` config to the channel configs
expected by production alerting classes and sends notifications best-effort.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from .production_alerting import (
    Alert,
    AlertSeverity,
    AlertStatus,
    EmailNotificationChannel,
    SlackNotificationChannel,
)


def _build_alert(workflow_id: str, phase: str, report: Dict[str, Any]) -> Alert:
    title = f"Verification violation: {phase} ({workflow_id})"
    desc = (
        "Verification policy violation detected. "
        f"schema_ok={bool((report.get('schema') or {}).get('schema_ok'))}, "
        f"citations_ok={bool((report.get('citations') or {}).get('citations_ok'))}, "
        f"fabricated_links={bool(report.get('fabricated_links_detected'))}"
    )
    severity = AlertSeverity.ERROR
    return Alert(
        alert_id=f"verify_{workflow_id}_{phase}_{int(datetime.now().timestamp())}",
        rule_id="workflow.verification_violation",
        title=title,
        description=desc,
        severity=severity,
        status=AlertStatus.ACTIVE,
        triggered_at=datetime.now(),
        tags=["workflow", "verification", phase],
        context={"workflow_id": workflow_id, "phase": phase, "report": report},
    )


def dispatch_verification_alert(
    config: Dict[str, Any], workflow_id: str, phase: str, report: Dict[str, Any]
) -> None:
    integrations = (
        (config.get("integrations") or {}) if isinstance(config, dict) else {}
    )
    alert = _build_alert(workflow_id, phase, report)

    # Slack
    try:
        slack_cfg = integrations.get("slack") or {}
        if bool(slack_cfg.get("enabled", False)) and slack_cfg.get("webhook_url"):
            slack = SlackNotificationChannel()
            # Minimal config mapping
            channels = slack_cfg.get("channels") or ["#alerts"]
            channel = (
                channels[0] if isinstance(channels, list) and channels else "#alerts"
            )
            scfg = {
                "webhook_url": slack_cfg.get("webhook_url"),
                "channel": channel,
                "username": "AiCan Orchestrator",
            }
            # Fire and forget
            import asyncio

            asyncio.get_event_loop().run_until_complete(
                slack.send_notification(alert, scfg)
            )
    except Exception as e:
        logger.warning(f"Operation failed: {e}")
        # Continue execution

    # Email
    try:
        email_cfg = integrations.get("email") or {}
        if bool(email_cfg.get("enabled", False)) and email_cfg.get("to"):
            email = EmailNotificationChannel()
            e_cfg = {
                "smtp_server": email_cfg.get("smtp_host", "localhost"),
                "smtp_port": int(email_cfg.get("smtp_port", 587) or 587),
                "username": email_cfg.get("username"),
                "password": email_cfg.get("password"),
                "from_email": email_cfg.get("from", "alerts@aican.ai"),
                "to_emails": [email_cfg.get("to")],
            }
            import asyncio

            asyncio.get_event_loop().run_until_complete(
                email.send_notification(alert, e_cfg)
            )
    except Exception as e:
        logger.warning(f"Operation failed: {e}")
        # Continue execution
