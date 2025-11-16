#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from typing import Dict

REQUIRED_KEYS = [
	"GOOGLE_AI_API_KEY",
	"NOTION_TOKEN",
	"N8N_API_KEY",
	"N8N_SOCIAL_WEBHOOK",
]


def main() -> None:
	report: Dict[str, str] = {}
	for key in REQUIRED_KEYS:
		val = os.environ.get(key)
		report[key] = "SET" if val else "MISSING"
	print(json.dumps(report, indent=2))


if __name__ == "__main__":
	main()


