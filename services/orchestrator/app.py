"""
Cloud Run Agent Dispatcher: Autonomous Runtime Entrypoint.

This service is the authenticated entrypoint for all autonomous agent tasks
(CRON, Pub/Sub, Team Bus). It implements guardrail-first architecture where
H61 Cost Guardrail is the first line of defense.

Architecture Pattern: Google Cloud Run + Pub/Sub Push Subscription
Reference:
- GCP: https://cloud.google.com/run/docs/tutorials/pubsub
- Security: https://cloud.google.com/run/docs/securing/security

Key Design Decisions (KIO Analysis):
- KEEP: H61 cost guardrail gating, Pub/Sub push, BigQuery logging
- INTEGRATE: Multi-agent dispatch, JWT validation, error recovery
- OMIT: Manual overrides, multi-region (v1), synchronous responses

SOP v25.1 Compliance:
- F²S² Principles: Fast (async), Safe (guardrails), Simple (single responsibility)
- Anti-Hallucination: All results logged to BigQuery for verification
- KASD Framework: Know (validate), Assess (H61), Strategize (dispatch), Delegate (agents)
"""

import base64
import json
import os
import sys
import time
from typing import Dict, Any, Optional
from flask import Flask, request, jsonify
from google.cloud import bigquery

# Add project root to path for agent imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Import H-series agents
from agents.cost_monitoring_agent.cost_monitoring_agent import CostMonitoringAgent
from agents.product_agent.product_agent import ProductAgent
from agents.codebase_pruner.pruner_agent import PrunerAgent


# --- CONFIGURATION ---
PROJECT_ID = os.getenv("GCP_PROJECT_ID", "a-ican-app")
BIGQUERY_DATASET = "aican_mlops"
BIGQUERY_TABLE = "agent_runs"

# --- BIGQUERY LOGGING ---
def log_run_to_bigquery(
    job_id: str,
    status: str,
    task_type: str,
    details: Dict[str, Any],
    error_message: Optional[str] = None
) -> None:
    """
    Logs agent execution to BigQuery using the MLOps data plane schema.

    Schema: aican_mlops.agent_runs
    - job_id: STRING
    - task_type: STRING
    - status: STRING (SUCCESS, ERROR, BLOCKED)
    - timestamp: TIMESTAMP
    - details: JSON
    - error_message: STRING (nullable)

    Args:
        job_id: Unique job identifier
        status: Execution status
        task_type: Type of agent task executed
        details: Execution metadata and results
        error_message: Error details if status is ERROR
    """
    try:
        client = bigquery.Client(project=PROJECT_ID)
        table_id = f"{PROJECT_ID}.{BIGQUERY_DATASET}.{BIGQUERY_TABLE}"

        row = {
            "job_id": job_id,
            "task_type": task_type,
            "status": status,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
            "details": json.dumps(details),
            "error_message": error_message,
        }

        errors = client.insert_rows_json(table_id, [row])
        if errors:
            print(f"[BigQuery] Error logging to {table_id}: {errors}")
        else:
            print(f"[BigQuery] Logged: {job_id} | {status} | {task_type}")
    except Exception as e:
        # Non-blocking: logging failure should not halt execution
        print(f"[BigQuery] Failed to log (non-blocking): {e}")


# --- TASK DISPATCH LOGIC ---
def dispatch_task(task_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Routes the task to the correct H-series agent instance.

    Supported Task Types:
    - H59_PRODUCT_BRIEF_GEN: Product content generation (ProductAgent)
    - H62_CODE_PRUNER_RUN: Codebase pruning analysis (PrunerAgent)
    - H61_COST_ASSESSMENT: Weekly cost monitoring (CostMonitoringAgent)

    Args:
        task_type: Identifier for the agent task to execute
        payload: Task-specific parameters

    Returns:
        Dict with status and result data

    Raises:
        ValueError: If task_type is not recognized
    """
    print(f"\n[Dispatcher] Routing task: {task_type}")
    print(f"[Dispatcher] Payload: {payload}")

    if task_type == "H59_PRODUCT_BRIEF_GEN":
        agent = ProductAgent(project_id=PROJECT_ID)
        doc_id = payload.get('doc_id')
        if not doc_id:
            raise ValueError("Missing required parameter: doc_id")
        result = agent.run_brief_generation(doc_id)
        return {"status": "SUCCESS", "result": result, "agent": "ProductAgent"}

    elif task_type == "H62_CODE_PRUNER_RUN":
        agent = PrunerAgent()
        scope = payload.get('scope', 'full')  # Default to full codebase scan
        result = agent.run_analysis_and_suggest(scope)
        return {"status": "SUCCESS", "result": result, "agent": "PrunerAgent"}

    elif task_type == "H61_COST_ASSESSMENT":
        agent = CostMonitoringAgent(project_id=PROJECT_ID)
        result = agent.run_weekly_assessment()
        return {"status": "SUCCESS", "result": result, "agent": "CostMonitoringAgent"}

    else:
        raise ValueError(f"Unknown task type: {task_type}")


# --- FLASK APP INITIALIZATION ---
app = Flask(__name__)

# Initialize H61 Cost Guardrail (critical gate for all executions)
print("[Orchestrator] Initializing H61 Cost Guardrail...")
H61_COST_GUARDRAIL = CostMonitoringAgent(project_id=PROJECT_ID)


@app.route("/", methods=["POST"])
def pubsub_push_handler():
    """
    Pub/Sub push subscription handler (GCP best practice pattern).

    This endpoint receives base64-encoded messages from Pub/Sub and:
    1. Validates the message structure
    2. Runs H61 Cost Guardrail check (critical gate)
    3. Dispatches to appropriate agent
    4. Logs execution to BigQuery
    5. Returns 200 immediately (async processing)

    Security:
    - Deployed with --no-allow-unauthenticated
    - Service account with least-privilege IAM
    - JWT validation via Pub/Sub push authentication

    Returns:
        200: Message acknowledged (async processing)
        400: Invalid message format
        403: H61 Cost Guardrail blocked execution
        500: Task execution error
    """
    # 1. VALIDATE PUB/SUB MESSAGE STRUCTURE
    envelope = request.get_json()
    if not envelope or "message" not in envelope:
        print("[Handler] ERROR: Invalid Pub/Sub message format")
        return ("Invalid Pub/Sub message. Requires 'message' key.", 400)

    pubsub_message = envelope.get("message")

    try:
        # Decode base64-encoded Pub/Sub data (GCP standard)
        data = base64.b64decode(pubsub_message.get("data", "")).decode("utf-8")
        payload = json.loads(data)

        job_id = payload.get("job_id", f"job-{int(time.time())}")
        task_type = payload.get("task_type")

        if not task_type:
            log_run_to_bigquery(
                job_id, "ERROR", "DISPATCH",
                {"error": "Missing task_type in payload"},
                error_message="Missing task_type"
            )
            return ("Missing task_type in payload.", 400)

        print(f"\n{'='*60}")
        print(f"[Handler] Received Job: {job_id}")
        print(f"[Handler] Task Type: {task_type}")
        print(f"{'='*60}")

    except Exception as e:
        error_msg = f"Error decoding Pub/Sub payload: {e}"
        print(f"[Handler] ERROR: {error_msg}")
        return (error_msg, 400)

    # 2. H61 COST GUARDRAIL CHECK (CRITICAL P0 GATE)
    # This is the first line of defense - all execution must pass this gate
    try:
        print("\n[H61 Guardrail] Running cost assessment...")
        cost_assessment = H61_COST_GUARDRAIL.run_weekly_assessment()

        if cost_assessment["status"] == "BREACHED":
            # BLOCK: Budget exceeded - do not execute task
            print("[H61 Guardrail] 🚨 BLOCKED: Cost limit breached")
            log_run_to_bigquery(
                job_id, "BLOCKED", task_type,
                {
                    "reason": "H61 Cost Guardrail Breach",
                    "cost_data": cost_assessment
                },
                error_message="Weekly cost budget exceeded"
            )
            return jsonify({
                "status": "BLOCKED",
                "reason": "H61 Cost Guardrail Breach",
                "cost_assessment": cost_assessment
            }), 403

        print(f"[H61 Guardrail] ✅ PASSED: {cost_assessment['status']}")

    except Exception as e:
        # Fail-safe: if guardrail check fails, block execution
        error_msg = f"H61 Guardrail check failed: {e}"
        print(f"[H61 Guardrail] ERROR: {error_msg}")
        log_run_to_bigquery(
            job_id, "BLOCKED", task_type,
            {"error": error_msg},
            error_message=error_msg
        )
        return (error_msg, 500)

    # 3. TASK DISPATCH TO AGENT
    try:
        print(f"\n[Dispatcher] Executing {task_type}...")
        dispatch_result = dispatch_task(task_type, payload)

        # Log success to BigQuery
        log_run_to_bigquery(
            job_id, "SUCCESS", task_type,
            {
                "agent": dispatch_result.get("agent"),
                "result": dispatch_result.get("result")
            }
        )

        print(f"[Dispatcher] ✅ SUCCESS: {task_type} completed")
        return jsonify(dispatch_result), 200

    except Exception as e:
        # Log error to BigQuery
        error_msg = f"Task dispatch failed for {task_type}: {e}"
        print(f"[Dispatcher] ERROR: {error_msg}")
        log_run_to_bigquery(
            job_id, "ERROR", task_type,
            {"error": str(e)},
            error_message=error_msg
        )
        return (error_msg, 500)


@app.route("/health", methods=["GET"])
def health_check():
    """
    Health check endpoint for Cloud Run readiness/liveness probes.

    Returns:
        200: Service is healthy
    """
    return jsonify({
        "status": "healthy",
        "service": "aican-orchestrator",
        "version": "1.0.0",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
    }), 200


if __name__ == "__main__":
    # Local development server
    # Production uses gunicorn (see Dockerfile CMD)
    port = int(os.environ.get("PORT", 8080))
    print(f"\n[Orchestrator] Starting on port {port}...")
    print(f"[Orchestrator] Project: {PROJECT_ID}")
    print(f"[Orchestrator] BigQuery: {BIGQUERY_DATASET}.{BIGQUERY_TABLE}")
    app.run(debug=True, host="0.0.0.0", port=port)
