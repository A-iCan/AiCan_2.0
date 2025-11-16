#!/usr/bin/env python3
import sys
from aican.api import app

REQUIRED = [
    "/api/tu/delegate",
]

existing = set()
try:
    from fastapi.routing import APIRoute
    existing = {r.path for r in app.routes if isinstance(r, APIRoute)}
except Exception:
    existing = {getattr(r, 'path', str(r)) for r in app.routes}

missing = [p for p in REQUIRED if p not in existing]
if missing:
    print(f"Missing required routes: {missing}", file=sys.stderr)
    sys.exit(1)
print("All required routes present.")
