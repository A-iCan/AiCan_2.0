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

# Export Stripe payment models and endpoints
try:
    from aican.stripe_payment_integration import (
        StripePaymentGateway,
        PaymentRequest,
        PaymentIntent
    )
except ImportError:
    # Fallback if stripe module not directly importable
    try:
        from ..stripe_payment_integration import (
            StripePaymentGateway,
            PaymentRequest,
            PaymentIntent
        )
    except ImportError:
        StripePaymentGateway = None
        PaymentRequest = None
        PaymentIntent = None

# Try to import Stripe models and API models from the api_app module (loaded via importlib above)
if api_module is not None:
    try:
        # Stripe payment models
        StripeCheckoutRequest = getattr(api_module, 'StripeCheckoutRequest', None)
        StripeCheckoutResponse = getattr(api_module, 'StripeCheckoutResponse', None)
        create_mergeproof_checkout = getattr(api_module, 'create_mergeproof_checkout', None)
        handle_stripe_webhook = getattr(api_module, 'handle_stripe_webhook', None)

        # API request/response models
        AgentRequest = getattr(api_module, 'AgentRequest', None)
        WorkflowRequest = getattr(api_module, 'WorkflowRequest', None)
        WorkflowResponse = getattr(api_module, 'WorkflowResponse', None)
        HealthResponse = getattr(api_module, 'HealthResponse', None)
        CodeReviewRequest = getattr(api_module, 'CodeReviewRequest', None)
        CodeReviewResponse = getattr(api_module, 'CodeReviewResponse', None)
        GmailDraftRequest = getattr(api_module, 'GmailDraftRequest', None)
        GmailDraftResponse = getattr(api_module, 'GmailDraftResponse', None)
    except (AttributeError, NameError):
        StripeCheckoutRequest = None
        StripeCheckoutResponse = None
        create_mergeproof_checkout = None
        handle_stripe_webhook = None
        AgentRequest = None
        WorkflowRequest = None
        WorkflowResponse = None
        HealthResponse = None
        CodeReviewRequest = None
        CodeReviewResponse = None
        GmailDraftRequest = None
        GmailDraftResponse = None
else:
    StripeCheckoutRequest = None
    StripeCheckoutResponse = None
    create_mergeproof_checkout = None
    handle_stripe_webhook = None
    AgentRequest = None
    WorkflowRequest = None
    WorkflowResponse = None
    HealthResponse = None
    CodeReviewRequest = None
    CodeReviewResponse = None
    GmailDraftRequest = None
    GmailDraftResponse = None

__all__ = [
    "revenue_router",
    "app",
    # Stripe payment models
    "StripePaymentGateway",
    "PaymentRequest",
    "PaymentIntent",
    "StripeCheckoutRequest",
    "StripeCheckoutResponse",
    "create_mergeproof_checkout",
    "handle_stripe_webhook",
    # API models
    "AgentRequest",
    "WorkflowRequest",
    "WorkflowResponse",
    "HealthResponse",
    "CodeReviewRequest",
    "CodeReviewResponse",
    "GmailDraftRequest",
    "GmailDraftResponse",
]
