from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Dict, Set

import yaml
from dotenv import load_dotenv


CONFIG_PATH = (
    Path(__file__).resolve().parents[1] / "configs" / "aios_workflow_config.yaml"
)


def find_placeholders(text: str) -> Set[str]:
    return set(re.findall(r"\$\{([A-Z0-9_]+)\}", text))


def collect_env_placeholders(cfg: Dict) -> Set[str]:
    raw = yaml.safe_dump(cfg)
    return find_placeholders(raw)


def main(strict: bool = False) -> int:
    load_dotenv(
        dotenv_path=Path(__file__).resolve().parents[2] / ".env", override=False
    )

    if not CONFIG_PATH.exists():
        print(f"Config not found: {CONFIG_PATH}")
        return 1 if strict else 0

    cfg = yaml.safe_load(CONFIG_PATH.read_text()) or {}
    placeholders = collect_env_placeholders(cfg)

    missing: Set[str] = set()
    for var in sorted(placeholders):
        if os.environ.get(var) in (None, ""):
            missing.add(var)

    # Context-aware hints based on enabled integrations
    hints = []
    integrations = cfg.get("integrations") or {}
    if integrations.get("slack", {}).get("enabled"):
        if not os.environ.get("SLACK_WEBHOOK_URL"):
            hints.append(
                "SLACK_WEBHOOK_URL is required for Slack alerts (integrations.slack.enabled=true)"
            )

    if integrations.get("email", {}).get("enabled"):
        required_email = [
            "ALERT_EMAIL_HOST",
            "ALERT_EMAIL_PORT",
            "ALERT_EMAIL_USERNAME",
            "ALERT_EMAIL_PASSWORD",
            "ALERT_EMAIL_FROM",
            "ALERT_EMAIL_TO",
        ]
        for var in required_email:
            if not os.environ.get(var):
                hints.append(
                    f"{var} is required for Email alerts (integrations.email.enabled=true)"
                )

    # Print summary
    print("Preflight: Env placeholder scan for aios_workflow_config.yaml")
    print(f"Config: {CONFIG_PATH}")
    print(f"Total placeholders found: {len(placeholders)}")
    if missing:
        print(f"Missing env vars ({len(missing)}): {', '.join(sorted(missing))}")
    else:
        print("All placeholders resolved in current environment.")
    for hint in hints:
        print(f"Hint: {hint}")

    if strict and (missing or hints):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(strict="--strict" in sys.argv))
