"""
AiCan Cloud Run Agent Dispatcher - Production-Grade Serverless Orchestrator

Architecture Pattern: Google Cloud Run + Pub/Sub Event-Driven (2025 Best Practices)
References:
- Google Cloud Run: https://cloud.google.com/run/docs/triggering/pubsub-push
- AWS Lambda Event-Driven: https://aws.amazon.com/blogs/compute/operating-lambda-design-principles-in-event-driven-architectures-part-2/
- LangGraph Multi-Agent Orchestration: https://github.com/langchain-ai/langgraph

Key Design Principles (F²S² Framework):
- FAST: P95 latency ≤ 5s (async task dispatch)
- SAFE: H61 Cost Guardrail pre-check, zero secrets in code
- SIMPLE: Single Responsibility (dispatch only), stateless
- SCALABLE: Horizontal scaling via Cloud Run autoscaling

Scientific Rigor (H0M + KIO):
- HYPOTHESIS: Pre-execution cost guardrails reduce budget overruns by >90%
- OUTCOME: Track cost_blocked_count vs total_requests in BigQuery
- MEASUREMENT: Monitor weekly cost trends, alert on anomalies
- KIO: KEEP cost pre-check (NNP ≥ 0.70), INTEGRATE rate limiting (test phase)
"""

import base64
import json
import os
import time
import traceback
from datetime import datetime
from typing import Dict, Any, Optional
from flask import Flask, request, jsonify

# Import AiCan agents (async-compatible design)
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from agents.cost_monitoring_agent.cost_monitoring_agent import CostMonitoringAgent
from agents.product_agent.product_agent import ProductAgent
from agents.codebase_pruner.pruner_agent import PrunerAgent

# Initialize Flask app
app = Flask(__name__)

# Initialize Cost Guardrail (H61) - CRITICAL P0 Gate
try:
    COST_GUARDRAIL = CostMonitoringAgent()
    print("[Dispatcher] ✅ H61 Cost Guardrail initialized")
except Exception as e:
    print(f"[Dispatcher] ⚠️ Cost Guardrail initialization failed: {e}")
    COST_GUARDRAIL = None


def log_to_mlops(job_id: str, status: str, task_type: str, details: Dict[str, Any]) -> None:
    """
    Logs execution metrics to MLOps BigQuery table (aican_mlops.agent_runs).

    Pattern: AWS CloudWatch Logs structured logging
    Reference: https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_AnalyzeLogData.html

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
        "details": details
    }

    # Production: Stream to BigQuery using google-cloud-bigquery client
    # Dev/Test: Print structured JSON log
    print(f"[MLOps Log] {json.dumps(log_entry)}")

    # TODO: Implement BigQuery streaming insert
    # from google.cloud import bigquery
    # client = bigquery.Client()
    # table_id = f"{os.getenv('GCP_PROJECT_ID')}.aican_mlops.agent_runs"
    # errors = client.insert_rows_json(table_id, [log_entry])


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
        print("[Cost Validation] ⚠️ Guardrail not initialized, allowing by default")
        return {"approved": True, "reason": "Guardrail unavailable"}

    try:
        # Run H61 validation
        validation_result = COST_GUARDRAIL.validate_llm_request(estimated_tokens)

        if not validation_result["approved"]:
            print(f"[Cost Validation] ❌ Request BLOCKED: {validation_result['reason']}")
        else:
            print(f"[Cost Validation] ✅ Request APPROVED")

        return validation_result

    except Exception as e:
        print(f"[Cost Validation] ⚠️ Validation error: {e}")
        # Fail-open for non-critical errors (trade-off: availability > cost enforcement)
        return {"approved": True, "reason": f"Validation error: {str(e)}"}


def dispatch_task(task_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Routes task to appropriate agent and executes.

    Pattern: AWS Step Functions State Machine
    Reference: https://docs.aws.amazon.com/step-functions/latest/dg/concepts-service-integrations.html

    Args:
        task_type: Agent task identifier
        payload: Task-specific parameters

    Returns:
        Execution result dictionary

    Raises:
        ValueError: Unknown task type
        Exception: Agent execution failure
    """
    start_time = time.time()

    try:
        # Task routing logic (extensible design for H-series agents)
        if task_type == "H59_PRODUCT_CONTENT":
            agent = ProductAgent()
            result = agent.run_content_workflow(
                product_id=payload.get("product_id", "default"),
                content_type=payload.get("content_type", "documentation")
            )

        elif task_type == "H61_COST_ASSESSMENT":
            agent = CostMonitoringAgent()
            result = agent.run_weekly_assessment()

        elif task_type == "H62_CODE_PRUNER":
            agent = PrunerAgent()
            result = agent.run_analysis_and_suggest(payload.get("scope", "full"))

        else:
            raise ValueError(f"Unknown task type: {task_type}")

        # Calculate execution time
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

        print(f"[Dispatcher] ❌ {error_msg}")
        print(traceback.format_exc())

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
    Main entrypoint for Pub/Sub-triggered Cloud Run service.

    Architecture: Event-Driven Serverless (Google Cloud Pattern)
    Reference: https://cloud.google.com/run/docs/tutorials/pubsub

    Request Flow:
    1. Decode Pub/Sub message
    2. Extract task payload
    3. Run H61 cost validation
    4. Dispatch to agent
    5. Log to MLOps BigQuery
    6. Return response

    Returns:
        HTTP response (200 for success, 403 for cost breach, 400/500 for errors)
    """
    request_start = time.time()

    # Step 1: Decode Pub/Sub message
    envelope = request.get_json()
    if not envelope:
        print("[Dispatcher] ❌ No Pub/Sub message received")
        return ("No Pub/Sub message received", 400)

    pubsub_message = envelope.get("message")
    if not pubsub_message:
        print("[Dispatcher] ❌ Invalid Pub/Sub message format")
        return ("Invalid Pub/Sub message format", 400)

    # Step 2: Extract and parse payload
    try:
        data = base64.b64decode(pubsub_message.get("data", "")).decode("utf-8")
        payload = json.loads(data)

        job_id = payload.get("job_id", f"job-{int(time.time() * 1000)}")
        task_type = payload.get("task_type")
        estimated_tokens = payload.get("estimated_tokens", 1000)

        print(f"\n[Dispatcher] 📨 Received task: {task_type} (Job ID: {job_id})")

        if not task_type:
            error_msg = "Missing 'task_type' in payload"
            log_to_mlops(job_id, "ERROR", "UNKNOWN", {"error": error_msg})
            return (error_msg, 400)

    except Exception as e:
        error_msg = f"Error parsing payload: {str(e)}"
        print(f"[Dispatcher] ❌ {error_msg}")
        return (error_msg, 400)

    # Step 3: H61 Cost Guardrail Pre-Check (CRITICAL P0 GATE)
    cost_validation = validate_cost_budget(task_type, estimated_tokens)

    if not cost_validation["approved"]:
        print(f"[Dispatcher] 🚨 Task BLOCKED by H61 Cost Guardrail")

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
    print(f"[Dispatcher] 🚀 Dispatching to agent...")
    dispatch_result = dispatch_task(task_type, payload)

    # Step 5: Log to MLOps
    log_to_mlops(
        job_id,
        dispatch_result["status"],
        task_type,
        {
            "execution_time": dispatch_result.get("execution_time_seconds"),
            "result_summary": str(dispatch_result.get("result", ""))[:200]  # Truncate for BigQuery
        }
    )

    # Calculate total request latency
    total_latency = time.time() - request_start
    print(f"[Dispatcher] ✅ Request complete (Latency: {total_latency:.3f}s)")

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
    print(f"\n[Dispatcher] 🚀 Starting on port {port}")
    print(f"[Dispatcher] Cost Guardrail: {'✅ Active' if COST_GUARDRAIL else '⚠️ Disabled'}")
    app.run(debug=True, host="0.0.0.0", port=port)
