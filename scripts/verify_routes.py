#!/usr/bin/env python3
import sys
from aican.api import app
try:
    from fastapi.routing import APIRoute
    paths = {r.path for r in app.routes if isinstance(r, APIRoute)}
except Exception:
    paths = {getattr(r, 'path', str(r)) for r in app.routes}

required = ["/api/tu/delegate"]
missing = [p for p in required if p not in paths]
if missing:
    print(f"Missing required routes: {missing}", file=sys.stderr)
    sys.exit(1)
print("All required routes present.")
