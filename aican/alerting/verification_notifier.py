"""
Lightweight notifier for verification violations.

Reads Slack and Email settings from the main config dict structure under
`integrations.slack` and `integrations.email`.

This module is intentionally defensive: all network operations are optional
and failures are swallowed to avoid breaking orchestrations.
"""

from __future__ import annotations

import json
import socket
from typing import Any, Dict


def _post_slack(webhook_url: str, payload: Dict[str, Any]) -> None:
    try:
        import requests  # type: ignore

        headers = {"Content-Type": "application/json"}
        requests.post(
            webhook_url,
            data=json.dumps(payload),
            headers=headers,
            timeout=5,
        )
    except Exception:
        # Ignore network errors in notifier
        pass


def _send_email(cfg: Dict[str, Any], subject: str, body: str) -> None:
    try:
        import smtplib
        from email.mime.text import MIMEText  # type: ignore

        host = cfg.get("smtp_host") or cfg.get("host") or "localhost"
        port = int(cfg.get("smtp_port") or cfg.get("port") or 587)
        username = cfg.get("username")
        password = cfg.get("password")
        use_tls = bool(cfg.get("use_tls", True))
        from_addr = cfg.get("from") or "alerts@aican.ai"
        to_addr = cfg.get("to")
        if not to_addr:
            return
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = from_addr
        msg["To"] = to_addr
        server = smtplib.SMTP(host, port, timeout=5)
        if use_tls:
            try:
                server.starttls()
            except Exception:
                pass
        if username and password:
            try:
                server.login(username, password)
            except Exception:
                pass
        try:
            server.sendmail(from_addr, [to_addr], msg.as_string())
        finally:
            try:
                server.quit()
            except Exception:
                pass
    except Exception:
        # Ignore email errors in notifier
        pass


def notify_verification_violation(
    config: Dict[str, Any],
    workflow_id: str,
    phase: str,
    report: Dict[str, Any],
) -> None:
    """Notify via Slack and Email when a verification violation occurs.

    This function never raises; it best-effort sends notifications.
    """
    integrations = config.get("integrations") or {}

    # Slack
    try:
        slack = integrations.get("slack") or {}
        if bool(slack.get("enabled", False)):
            webhook = slack.get("webhook_url")
            if webhook:
                txt = (
                    "[AiOS] Verification violation in phase "
                    f"'{phase}' for workflow {workflow_id}\n"
                    f"Schema OK: {bool((report.get('schema') or {}).get('schema_ok'))}\n"
                    f"Citations OK: {bool((report.get('citations') or {}).get('citations_ok'))}\n"
                    f"Fabricated links: {bool(report.get('fabricated_links_detected'))}\n"
                )
                payload = {
                    "text": txt,
                    "username": "aican-orchestrator",
                    "icon_emoji": ":rotating_light:",
                }
                _post_slack(webhook, payload)
    except Exception as e:
        logger.warning(f"Operation failed: {e}")
        # Continue execution

    # Email
    try:
        email = integrations.get("email") or {}
        if bool(email.get("enabled", False)):
            subject_prefix = str(email.get("subject_prefix") or "[AiOS Alert]")
            subject = (
                f"{subject_prefix} Verification violation in {phase} "
                f"({workflow_id})"
            )
            summary = json.dumps(
                {
                    "schema_ok": bool((report.get("schema") or {}).get("schema_ok")),
                    "citations_ok": bool(
                        (report.get("citations") or {}).get("citations_ok")
                    ),
                    "fabricated_links": bool(report.get("fabricated_links_detected")),
                }
            )
            body = (
                f"Workflow: {workflow_id}\n"
                f"Phase: {phase}\n"
                f"Host: {socket.gethostname()}\n\n"
                f"Report summary: {summary}\n"
            )
            _send_email(email, subject, body)
    except Exception as e:
        logger.warning(f"Operation failed: {e}")
        # Continue execution
