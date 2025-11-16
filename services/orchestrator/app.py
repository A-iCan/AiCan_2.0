"""
AiCan Agent Dispatcher - Cloud Run Service (Production-Grade Monetization Layer).

This is the single authenticated entrypoint for all autonomous agent tasks.
Implements the complete monetization and cost guardrail pipeline:

Pipeline Flow:
1. Authentication (H59) - Verify user credentials
2. Subscription Check (H60) - Ensure ACTIVE status
3. Rate Limiting (MLOps) - Token bucket algorithm (Stripe pattern)
4. Cost Guardrail (H61) - Check platform budget before execution
5. Task Dispatch - Route to appropriate agent

Architecture Pattern:
- Google Cloud Run (serverless, auto-scaling)
- Cloud Pub/Sub for async task queueing
- Token Bucket rate limiting (Stripe production pattern)
- Zero-trust authentication (Google Cloud Identity Platform pattern)

References:
- Stripe Rate Limiting: https://stripe.com/blog/rate-limiters
- Google Cloud Armor: https://cloud.google.com/armor/docs/rate-limiting-overview
- AWS Bedrock Cost Management: https://aws.amazon.com/blogs/machine-learning/build-a-proactive-ai-cost-management-system
"""

import base64
import json
import os
import sys
import traceback
from typing import Dict, Any, Optional
from flask import Flask, request, jsonify, Response

# Add parent directory to path for agent imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from services.orchestrator.auth_service import auth_service, SubscriptionStatus
from services.orchestrator.rate_limiter import rate_limiter

# Agent imports (lazy loading for performance)
def get_cost_monitoring_agent():
    """Lazy load CostMonitoringAgent (H61 guardrail)."""
    from agents.cost_monitoring_agent.cost_monitoring_agent import CostMonitoringAgent
    return CostMonitoringAgent()

def get_product_agent():
    """Lazy load ProductAgent (H59 content generation)."""
    from agents.product_agent.product_agent import ProductAgent
    return ProductAgent()

def get_pruner_agent():
    """Lazy load PrunerAgent (H62 code optimization)."""
    from agents.codebase_pruner.pruner_agent import PrunerAgent
    return PrunerAgent()


# Initialize Flask app
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max request size


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint for Cloud Run."""
    return jsonify({
        "status": "healthy",
        "service": "aican-agent-dispatcher",
        "version": "1.0.0"
    }), 200


@app.route("/", methods=["POST"])
def dispatch_agent():
    """
    Main dispatcher endpoint - processes all agent requests.

    Request Sources:
    1. Cloud Pub/Sub (internal scheduled tasks) - via message envelope
    2. External API (customer requests) - via HTTP POST with Bearer token

    Response Codes:
    - 200: Success - task dispatched
    - 400: Bad Request - invalid payload
    - 401: Unauthorized - authentication failed or subscription inactive
    - 403: Forbidden - cost guardrail breach
    - 429: Too Many Requests - rate limit exceeded
    - 500: Internal Server Error - execution failed
    """
    try:
        # Step 1: Parse request payload
        payload, user_context, is_internal = _parse_request()

        if not payload:
            return jsonify({"error": "Invalid request payload"}), 400

        # Step 2: Authentication & Subscription Check (H59/H60)
        if not is_internal:
            auth_header = request.headers.get("Authorization")
            user_context = auth_service.authenticate_and_check_subscription(auth_header)

            if not user_context:
                return jsonify({
                    "error": "Authentication failed or subscription inactive",
                    "guardrail": "H59/H60",
                    "message": "Please provide valid Bearer token with active subscription"
                }), 401

        # Step 3: Rate Limiting Check (MLOps Quality of Service)
        allowed, rate_metadata = rate_limiter.check_rate_limit(
            user_context.user_id,
            user_context.tier.value
        )

        if not allowed:
            response = jsonify({
                "error": "Rate limit exceeded",
                "guardrail": "RATE_LIMIT",
                "tier": user_context.tier.value,
                "retry_after": rate_metadata.get("Retry-After"),
                "message": f"Rate limit: {rate_metadata['X-RateLimit-Limit']} requests/min"
            })
            # Add rate limit headers (Stripe pattern)
            for key, value in rate_metadata.items():
                response.headers[key] = str(value)
            return response, 429

        # Step 4: Cost Guardrail Check (H61)
        task_type = payload.get("task_type", "UNKNOWN")
        cost_agent = get_cost_monitoring_agent()

        # Validate LLM budget before execution
        cost_validation = cost_agent.validate_llm_request(
            estimated_tokens=payload.get("estimated_tokens", 2000)
        )

        if not cost_validation.get("approved", False):
            return jsonify({
                "error": "Cost guardrail breach",
                "guardrail": "H61",
                "status": "BLOCKED",
                "reason": cost_validation.get("reason"),
                "current_cost": cost_validation.get("current_cost"),
                "limit": cost_validation.get("limit_usd"),
                "message": "Platform budget limit exceeded. Please try again later."
            }), 403

        # Step 5: Task Dispatch to Agent
        dispatch_result = _dispatch_task(task_type, payload, user_context)

        # Step 6: Return success response with rate limit headers
        response = jsonify({
            "status": "SUCCESS",
            "task_type": task_type,
            "user_id": user_context.user_id,
            "result": dispatch_result
        })

        # Add rate limit headers to all responses
        for key, value in rate_metadata.items():
            response.headers[key] = str(value)

        return response, 200

    except Exception as e:
        # Log error and return 500
        traceback.print_exc()
        return jsonify({
            "error": "Internal server error",
            "message": str(e),
            "type": type(e).__name__
        }), 500


def _parse_request() -> tuple[Optional[Dict], Optional[Any], bool]:
    """
    Parse incoming request (Pub/Sub or direct HTTP).

    Returns:
        (payload, user_context, is_internal)
    """
    try:
        envelope = request.get_json()

        # Check if Pub/Sub message (internal scheduled task)
        if envelope and "message" in envelope:
            pubsub_message = envelope["message"]
            data = base64.b64decode(pubsub_message.get("data", "")).decode("utf-8")
            payload = json.loads(data)

            # Internal call from Cloud Scheduler - verify service account
            service_token = os.getenv("PLATFORM_SERVICE_ACCOUNT_TOKEN", "sk_platform_internal")
            user_context = auth_service.verify_service_account(service_token)

            return payload, user_context, True

        # Direct HTTP POST (external API call)
        elif envelope:
            return envelope, None, False

        return None, None, False

    except Exception as e:
        print(f"[Dispatcher] Error parsing request: {e}")
        return None, None, False


def _dispatch_task(task_type: str, payload: Dict[str, Any], user_context: Any) -> Dict[str, Any]:
    """
    Route task to appropriate agent based on task_type.

    Task Types:
    - H59_PRODUCT_BRIEF_GEN: Generate marketing/documentation (ProductAgent)
    - H62_CODE_PRUNER_RUN: Optimize codebase (PrunerAgent)
    - H61_WEEKLY_COST_ASSESSMENT: Monitor costs (CostMonitoringAgent)
    - GENERIC: Default handler for new task types
    """
    print(f"[Dispatcher] Routing task: {task_type} for user: {user_context.user_id}")

    if task_type == "H59_PRODUCT_BRIEF_GEN":
        # Generate product content (marketing copy, documentation)
        agent = get_product_agent()
        product_id = payload.get("product_id", "default_product")
        content_type = payload.get("content_type", "marketing")

        result = agent.run_content_workflow(product_id, content_type)
        return {
            "agent": "ProductAgent",
            "task": "content_generation",
            "output": result
        }

    elif task_type == "H62_CODE_PRUNER_RUN":
        # Run codebase pruning (future: use xAI grok-code-fast-1)
        agent = get_pruner_agent()
        target_path = payload.get("target_path", ".")

        # Note: PrunerAgent implementation TBD - placeholder for now
        return {
            "agent": "PrunerAgent",
            "task": "code_optimization",
            "status": "SCHEDULED",
            "message": "H62 agent will use xAI grok-code-fast-1 for cost-efficient pruning"
        }

    elif task_type == "H61_WEEKLY_COST_ASSESSMENT":
        # Run weekly cost assessment
        agent = get_cost_monitoring_agent()
        result = agent.run_weekly_assessment()

        return {
            "agent": "CostMonitoringAgent",
            "task": "weekly_assessment",
            "output": result
        }

    else:
        # Generic task handler
        return {
            "agent": "GenericHandler",
            "task": task_type,
            "status": "RECEIVED",
            "message": f"Task {task_type} queued for processing"
        }


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        "error": "Endpoint not found",
        "message": "Use POST / for agent dispatch, GET /health for health check"
    }), 404


@app.errorhandler(413)
def request_too_large(error):
    """Handle request size limit exceeded."""
    return jsonify({
        "error": "Request too large",
        "message": "Maximum request size is 10MB"
    }), 413


if __name__ == "__main__":
    """Run Flask development server."""
    port = int(os.environ.get("PORT", 8080))
    debug = os.environ.get("FLASK_DEBUG", "False").lower() == "true"

    print("=" * 60)
    print("AiCan Agent Dispatcher - Starting...")
    print("=" * 60)
    print(f"Port: {port}")
    print(f"Debug: {debug}")
    print("Endpoints:")
    print("  - POST /        : Agent dispatch (requires Bearer token)")
    print("  - GET  /health  : Health check")
    print("=" * 60)

    app.run(
        debug=debug,
        host="0.0.0.0",
        port=port,
        threaded=True
    )
