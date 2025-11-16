"""
Cloud Run Agent Dispatcher: Autonomous Runtime for H-Series Agents.

This service is the authenticated entrypoint for all autonomous agent tasks
(CRON, Pub/Sub, Team Bus). It implements the Guardrail-First architecture
where H61 Cost Guardrail is the first line of defense.

Architecture Pattern: Google Cloud Run + Pub/Sub Event-Driven (2025 Best Practices)
References:
- Google Cloud Run: https://cloud.google.com/run/docs/triggering/pubsub-push
- AWS Lambda Event-Driven: https://aws.amazon.com/blogs/compute/operating-lambda-design-principles-in-event-driven-architectures-part-2/

Key Design Principles (F²S² Framework):
- FAST: P95 latency ≤ 5s (async task dispatch)
- SAFE: H61 Cost Guardrail pre-check, zero secrets in code
- SIMPLE: Single Responsibility (dispatch only), stateless
- SCALABLE: Horizontal scaling via Cloud Run autoscaling
"""

import base64
import json
import os
import sys
import time
import traceback
from datetime import datetime
from typing import Dict, Any, Optional
from flask import Flask, request, jsonify
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add project root to path for agent imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

# H-Series Agent Imports (with graceful fallback for testing)
try:
    from agents.cost_monitoring_agent.cost_monitoring_agent import CostMonitoringAgent
    from agents.product_agent.product_agent import ProductAgent
    from agents.codebase_pruner.pruner_agent import CodebasePrunerAgent as PrunerAgent
    logger.info("✅ H-Series agents imported successfully")
except ImportError as e:
    logger.warning(f"Agent import failed (testing mode): {e}")
    # Mock agents for testing/development
    class CostMonitoringAgent:
        def validate_llm_request(self, estimated_tokens=1000):
            return {"approved": True, "reason": "Mock cost check - no guardrail"}

        def run_weekly_assessment(self):
            return {"status": "success", "message": "Mock cost assessment"}

    class ProductAgent:
        def run_brief_generation(self, doc_id):
            return {"status": "success", "content": "Mock product brief"}

        def run_content_workflow(self, product_id, content_type):
            return {"status": "success", "content": f"Mock {content_type} for {product_id}"}

    class PrunerAgent:
        def run_analysis_and_suggest(self, scope):
            return {"status": "COMPLIANT", "message": "Mock pruner check"}


# Initialize Flask app
app = Flask(__name__)

# Initialize Cost Guardrail (H61) - CRITICAL P0 Gate
try:
    COST_GUARDRAIL = CostMonitoringAgent()
    logger.info("✅ H61 Cost Guardrail initialized")
except Exception as e:
    logger.warning(f"⚠️ Cost Guardrail initialization failed: {e}")
    COST_GUARDRAIL = None


def log_to_mlops(job_id: str, status: str, task_type: str, details: Dict[str, Any]) -> None:
    """
    Logs execution metrics to MLOps BigQuery table (aican_mlops.agent_runs).

    Args:
        job_id: Unique job identifier
        status: Job status (SUCCESS, BREACHED, ERROR)
        task_type: Agent task type identifier
        details: Additional execution metadata
    """
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "job_id": job_id,
        "status": status,
        "task_type": task_type,
        "details": json.dumps(details)  # BigQuery requires JSON string for STRUCT
    }

    logger.info(f"[MLOps Log] {json.dumps(log_entry)}")

    # BigQuery streaming insert (with graceful fallback)
    try:
        from google.cloud import bigquery

        # Only attempt if GCP_PROJECT_ID is set (production environment)
        project_id = os.getenv('GCP_PROJECT_ID')
        if not project_id:
            logger.debug("[MLOps] GCP_PROJECT_ID not set, skipping BigQuery insert (local dev mode)")
            return

        client = bigquery.Client(project=project_id)
        table_id = f"{project_id}.aican_mlops.agent_runs"

        # Insert row with error handling
        errors = client.insert_rows_json(table_id, [log_entry])

        if errors:
            logger.error(f"[MLOps] BigQuery insert failed: {errors}")
        else:
            logger.debug(f"[MLOps] Successfully logged to BigQuery: {job_id}")

    except ImportError:
        logger.warning("[MLOps] google-cloud-bigquery not installed, skipping BigQuery logging")
    except Exception as e:
        logger.error(f"[MLOps] BigQuery logging error: {e}")
        # Fail-open: Don't block agent execution due to logging failures


def validate_cost_budget(task_type: str, estimated_tokens: int = 1000) -> Dict[str, Any]:
    """
    Pre-execution cost validation using H61 Cost Monitoring Agent.

    Pattern: AWS Bedrock Proactive Cost Management
    Reference: https://aws.amazon.com/blogs/machine-learning/build-a-proactive-ai-cost-management-system-for-amazon-bedrock-part-1/

    Args:
        task_type: Type of task to execute
        estimated_tokens: Estimated token usage for LLM calls

    Returns:
        Dict with approved (bool) and reason
    """
    if not COST_GUARDRAIL:
        logger.warning("[Cost Validation] ⚠️ Guardrail not initialized, allowing by default")
        return {"approved": True, "reason": "Guardrail unavailable"}

    try:
        validation_result = COST_GUARDRAIL.validate_llm_request(estimated_tokens)

        if not validation_result["approved"]:
            logger.error(f"[Cost Validation] ❌ Request BLOCKED: {validation_result['reason']}")
        else:
            logger.info("[Cost Validation] ✅ Request APPROVED")

        return validation_result

    except Exception as e:
        logger.warning(f"[Cost Validation] ⚠️ Validation error: {e}")
        # Fail-open for non-critical errors (trade-off: availability > cost enforcement)
        return {"approved": True, "reason": f"Validation error: {str(e)}"}


def dispatch_task(task_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Routes task to appropriate agent and executes.

    Args:
        task_type: Agent task identifier
        payload: Task-specific parameters

    Returns:
        Agent execution result

    Raises:
        ValueError: Unknown task type
    """
    start_time = time.time()
    logger.info(f"[Dispatcher] Routing task: {task_type}")

    try:
        # Task routing logic (extensible design for H-series agents)
        if task_type == "H59_PRODUCT_CONTENT" or task_type == "H59_PRODUCT_BRIEF_GEN":
            agent = ProductAgent()
            result = agent.run_content_workflow(
                product_id=payload.get("product_id", "default"),
                content_type=payload.get("content_type", "documentation")
            )

        elif task_type == "H61_COST_ASSESSMENT" or task_type == "H63_COST_MONITORING":
            agent = CostMonitoringAgent()
            result = agent.run_weekly_assessment()

        elif task_type == "H62_CODE_PRUNER" or task_type == "H62_CODE_PRUNER_RUN":
            agent = PrunerAgent()
            result = agent.run_analysis_and_suggest(payload.get("scope", "full"))

        else:
            raise ValueError(f"Unknown task type: {task_type}")

        execution_time = time.time() - start_time

        return {
            "status": "SUCCESS",
            "result": result,
            "execution_time_seconds": round(execution_time, 3),
            "task_type": task_type
        }

    except Exception as e:
        execution_time = time.time() - start_time
        error_msg = f"Task execution failed: {str(e)}"

        logger.error(f"[Dispatcher] ❌ {error_msg}")
        logger.error(traceback.format_exc())

        return {
            "status": "ERROR",
            "error": error_msg,
            "traceback": traceback.format_exc(),
            "execution_time_seconds": round(execution_time, 3),
            "task_type": task_type
        }


@app.route("/", methods=["POST"])
def index():
    """
    Main Pub/Sub push subscription handler.

    Expected Pub/Sub Message Format:
    {
        "message": {
            "data": "<base64-encoded JSON payload>",
            "attributes": {}
        }
    }

    Payload Format (decoded):
    {
        "job_id": "unique-job-identifier",
        "task_type": "H59_PRODUCT_BRIEF_GEN | H62_CODE_PRUNER_RUN | H63_COST_MONITORING",
        "payload": { ... task-specific parameters ... },
        "estimated_tokens": 1000
    }
    """
    request_start = time.time()

    # Step 1: Decode Pub/Sub message
    envelope = request.get_json()
    if not envelope:
        logger.error("[Dispatcher] ❌ No Pub/Sub message received")
        return ("No Pub/Sub message received", 400)

    pubsub_message = envelope.get("message")
    if not pubsub_message:
        logger.error("[Dispatcher] ❌ Invalid Pub/Sub message format")
        return ("Invalid Pub/Sub message format", 400)

    # Step 2: Extract and parse payload
    try:
        data = base64.b64decode(pubsub_message.get("data", "")).decode("utf-8")
        payload = json.loads(data)

        job_id = payload.get("job_id", f"job-{int(time.time() * 1000)}")
        task_type = payload.get("task_type")
        estimated_tokens = payload.get("estimated_tokens", 1000)

        logger.info(f"[Dispatcher] 📨 Received task: {task_type} (Job ID: {job_id})")

        if not task_type:
            error_msg = "Missing 'task_type' in payload"
            log_to_mlops(job_id, "ERROR", "UNKNOWN", {"error": error_msg})
            return (error_msg, 400)

    except Exception as e:
        error_msg = f"Error parsing payload: {str(e)}"
        logger.error(f"[Dispatcher] ❌ {error_msg}")
        return (error_msg, 400)

    # Step 3: H61 Cost Guardrail Pre-Check (CRITICAL P0 GATE)
    cost_validation = validate_cost_budget(task_type, estimated_tokens)

    if not cost_validation["approved"]:
        logger.error("[Dispatcher] 🚨 Task BLOCKED by H61 Cost Guardrail")

        log_to_mlops(
            job_id,
            "BREACHED",
            task_type,
            {
                "reason": cost_validation["reason"],
                "current_cost": cost_validation.get("current_cost"),
                "limit_usd": cost_validation.get("limit_usd")
            }
        )

        return jsonify({
            "status": "BLOCKED",
            "reason": "H61 Cost Guardrail Breach",
            "details": cost_validation
        }), 403

    # Step 4: Dispatch Task to Agent
    logger.info("[Dispatcher] 🚀 Dispatching to agent...")
    dispatch_result = dispatch_task(task_type, payload)

    # Step 5: Log to MLOps
    log_to_mlops(
        job_id,
        dispatch_result["status"],
        task_type,
        {
            "execution_time": dispatch_result.get("execution_time_seconds"),
            "result_summary": str(dispatch_result.get("result", ""))[:200]
        }
    )

    # Calculate total request latency
    total_latency = time.time() - request_start
    logger.info(f"[Dispatcher] ✅ Request complete (Latency: {total_latency:.3f}s)")

    # Step 6: Return Response
    if dispatch_result["status"] == "SUCCESS":
        return jsonify(dispatch_result), 200
    else:
        return jsonify(dispatch_result), 500


@app.route("/health", methods=["GET"])
def health():
    """
    Health check endpoint for Cloud Run readiness/liveness probes.

    Pattern: Kubernetes Health Checks
    Reference: https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
    """
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "aican-orchestrator",
        "version": "1.0.0",
        "cost_guardrail_active": COST_GUARDRAIL is not None
    }), 200


if __name__ == "__main__":
    """
    Local development server.

    Production: Use gunicorn (see Dockerfile CMD)
    """
    port = int(os.environ.get("PORT", 8080))
    logger.info(f"[Dispatcher] 🚀 Starting on port {port}")
    logger.info(f"[Dispatcher] Cost Guardrail: {'✅ Active' if COST_GUARDRAIL else '⚠️ Disabled'}")
    app.run(debug=True, host="0.0.0.0", port=port)
