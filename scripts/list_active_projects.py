#!/usr/bin/env python3
"""List active monetizable projects for Scientific Gate matrix runs."""
import json
from pathlib import Path

try:
    import yaml
except ImportError as exc:
    raise SystemExit("pyyaml is required: pip install pyyaml") from exc

PROJECTS_FILE = Path("DevAge/monetization/PROJECTS.yaml")

if not PROJECTS_FILE.exists():
    print("[]")
    raise SystemExit(0)

data = yaml.safe_load(PROJECTS_FILE.read_text()) or {}
projects = data.get("projects", [])
active_ids = [proj["id"] for proj in projects if proj.get("active")]
print(json.dumps(active_ids))
