"""
AiCan API module - Revenue and business endpoints.

This module contains FastAPI routers and endpoints for:
- Revenue generation (lead scoring, offer generation)
- Business operations
- Integration with external services
"""

# Import the main app from the api.py module
# Note: This is needed because aican/api.py exists alongside aican/api/ directory
# We use importlib to explicitly load the api.py module
import importlib.util
import sys

# Load api.py module explicitly (avoid package shadowing)
spec = importlib.util.spec_from_file_location(
    "aican.api_app",
    __file__.replace("__init__.py", "").replace("api/", "") + "api.py"
)

if spec and spec.loader:
    api_module = importlib.util.module_from_spec(spec)
    sys.modules["aican.api_app"] = api_module
    spec.loader.exec_module(api_module)
    app = api_module.app
else:
    # Fallback: try direct import with parent context
    try:
        from .. import api as api_module
        app = api_module.app
    except (ImportError, AttributeError):
        app = None

from .revenue_router import revenue_router

__all__ = ["revenue_router", "app"]
