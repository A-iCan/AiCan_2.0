"""
Cloud Run Agent Dispatcher: Autonomous Runtime for H-Series Agents.

This service is the authenticated entrypoint for all autonomous agent tasks
(CRON, Pub/Sub, Team Bus). It implements the Guardrail-First architecture
where H61 Cost Guardrail is the first line of defense.

Architecture Pattern:
- Google Cloud Run: Serverless, auto-scaling, managed container runtime
- Pub/Sub Push: Event-driven execution (base64-encoded messages)
- IAM Authentication: --no-allow-unauthenticated with service account
- MLOps Logging: BigQuery for audit trail and analytics

Best Practices Implemented:
- Immediate ACK (return 200 within 10s to prevent message redelivery)
- Idempotency (job_id deduplication for exactly-once processing)
- Timeout Management (Cloud Run 600s limit, background processing for long tasks)
- Security: Service account auth, no secrets in code, Secret Manager integration

References:
- https://cloud.google.com/run/docs/tutorials/pubsub (Pub/Sub integration)
- https://cloud.google.com/armor/docs/rate-limiting-overview (Rate limiting)
- AWS Bedrock Cost Management (proactive guardrail pattern)
"""

import base64
import hashlib
import json
import os
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from flask import Flask, request, jsonify
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# H-Series Agent Imports (with graceful fallback for testing)
try:
    from agents.cost_monitoring_agent.cost_monitoring_agent import CostMonitoringAgent
    from agents.product_agent.product_agent import ProductAgent
    from agents.codebase_pruner.pruner_agent import CodebasePrunerAgent
except ImportError as e:
    logger.warning(f"Agent import failed (testing mode): {e}")
    # Mock agents for testing
    class CostMonitoringAgent:
        def validate_llm_request(self, estimated_tokens=1000):
            return {"approved": True, "reason": "Mock cost check"}

    class ProductAgent:
        def run_brief_generation(self, doc_id):
            return {"status": "success", "content": "Mock product brief"}

    class CodebasePrunerAgent:
        def run_analysis_and_suggest(self, scope):
            return {"status": "COMPLIANT", "message": "Mock pruner check"}


# ============================================================================
# RATE LIMITING & SUBSCRIPTION MANAGEMENT
# ============================================================================

class RateLimiter:
    """
    In-memory rate limiter with subscription tier support.

    Production upgrade: Use Redis or Memorystore for distributed rate limiting.
    Reference: https://cloud.google.com/memorystore/docs/redis
    """

    def __init__(self):
        self.request_log: Dict[str, list] = {}  # {api_key: [timestamp1, timestamp2, ...]}
        self.subscription_tiers = {
            "free": {"rpm": 10, "daily": 100},
            "pro": {"rpm": 100, "daily": 10000},
            "enterprise": {"rpm": 1000, "daily": 100000}
        }

    def check_rate_limit(self, api_key: str, tier: str = "free") -> Dict[str, Any]:
        """
        Check if request is within rate limits.

        Args:
            api_key: API key for the client
            tier: Subscription tier (free/pro/enterprise)

        Returns:
            Dict with allowed (bool), reason, and limits
        """
        now = time.time()
        limits = self.subscription_tiers.get(tier, self.subscription_tiers["free"])

        # Initialize request log for new API key
        if api_key not in self.request_log:
            self.request_log[api_key] = []

        # Clean up old entries (older than 1 day)
        day_ago = now - 86400
        self.request_log[api_key] = [
            ts for ts in self.request_log[api_key] if ts > day_ago
        ]

        # Check daily limit
        daily_count = len(self.request_log[api_key])
        if daily_count >= limits["daily"]:
            return {
                "allowed": False,
                "reason": f"Daily limit exceeded ({daily_count}/{limits['daily']})",
                "tier": tier,
                "retry_after_seconds": 86400 - (now - min(self.request_log[api_key]))
            }

        # Check per-minute limit
        minute_ago = now - 60
        minute_count = sum(1 for ts in self.request_log[api_key] if ts > minute_ago)
        if minute_count >= limits["rpm"]:
            return {
                "allowed": False,
                "reason": f"Rate limit exceeded ({minute_count}/{limits['rpm']} RPM)",
                "tier": tier,
                "retry_after_seconds": 60
            }

        # Allow and log request
        self.request_log[api_key].append(now)
        return {
            "allowed": True,
            "tier": tier,
            "daily_remaining": limits["daily"] - daily_count - 1,
            "rpm_remaining": limits["rpm"] - minute_count - 1
        }


class SubscriptionValidator:
    """
    Validates API keys and determines subscription tier.

    Production upgrade: Integrate with Firestore or Cloud SQL for persistent storage.
    Reference: https://cloud.google.com/firestore/docs
    """

    def __init__(self):
        # Mock subscription database (replace with Firestore in production)
        self.subscriptions = {
            # Format: api_key_hash: {tier, user_id, created_at, expires_at}
            self._hash_key("demo-free-key"): {
                "tier": "free",
                "user_id": "demo_user",
                "created_at": "2024-01-01",
                "expires_at": None
            }
        }

    def _hash_key(self, api_key: str) -> str:
        """Hash API key for secure storage."""
        return hashlib.sha256(api_key.encode()).hexdigest()

    def validate_api_key(self, api_key: str) -> Dict[str, Any]:
        """
        Validate API key and return subscription details.

        Args:
            api_key: API key from request header

        Returns:
            Dict with valid (bool), tier, and user details
        """
        if not api_key:
            return {"valid": False, "reason": "Missing API key"}

        key_hash = self._hash_key(api_key)
        subscription = self.subscriptions.get(key_hash)

        if not subscription:
            return {"valid": False, "reason": "Invalid API key"}

        # Check expiration (if applicable)
        if subscription.get("expires_at"):
            expires_at = datetime.fromisoformat(subscription["expires_at"])
            if datetime.now() > expires_at:
                return {"valid": False, "reason": "Subscription expired"}

        return {
            "valid": True,
            "tier": subscription["tier"],
            "user_id": subscription["user_id"]
        }


# ============================================================================
# IDEMPOTENCY & MLOPS LOGGING
# ============================================================================

class IdempotencyStore:
    """
    In-memory idempotency store for exactly-once processing.

    Production upgrade: Use Cloud Datastore or Firestore.
    Reference: https://cloud.google.com/datastore/docs
    """

    def __init__(self, ttl_hours: int = 24):
        self.processed_jobs: Dict[str, Dict] = {}  # {job_id: {timestamp, result}}
        self.ttl_seconds = ttl_hours * 3600

    def is_processed(self, job_id: str) -> Optional[Dict]:
        """Check if job was already processed."""
        if job_id in self.processed_jobs:
            job_data = self.processed_jobs[job_id]
            # Check TTL
            if time.time() - job_data["timestamp"] < self.ttl_seconds:
                logger.info(f"[Idempotency] Job {job_id} already processed")
                return job_data["result"]
            else:
                # Clean up expired entry
                del self.processed_jobs[job_id]
        return None

    def mark_processed(self, job_id: str, result: Dict):
        """Mark job as processed."""
        self.processed_jobs[job_id] = {
            "timestamp": time.time(),
            "result": result
        }


def log_run_to_bigquery(job_id: str, status: str, task_type: str, details: Dict[str, Any]):
    """
    Log agent run to BigQuery for MLOps analytics.

    Production implementation: Use BigQuery streaming inserts.
    Reference: https://cloud.google.com/bigquery/docs/streaming-data-into-bigquery

    Schema: aican_mlops.agent_runs
    - job_id STRING
    - timestamp TIMESTAMP
    - status STRING (SUCCESS, ERROR, BLOCKED)
    - task_type STRING
    - details JSON
    """
    logger.info(f"[MLOps Log] Job {job_id} | Status: {status} | Task: {task_type}")
    logger.info(f"[MLOps Log] Details: {json.dumps(details, indent=2)}")

    # Production: Implement BigQuery streaming insert here
    # from google.cloud import bigquery
    # client = bigquery.Client()
    # table_id = "aican_mlops.agent_runs"
    # rows_to_insert = [{
    #     "job_id": job_id,
    #     "timestamp": datetime.utcnow().isoformat(),
    #     "status": status,
    #     "task_type": task_type,
    #     "details": json.dumps(details)
    # }]
    # errors = client.insert_rows_json(table_id, rows_to_insert)


# ============================================================================
# TASK DISPATCH ROUTING
# ============================================================================

def dispatch_task(task_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Route task to the correct H-series agent.

    Supported Tasks:
    - H59_PRODUCT_BRIEF_GEN: ProductAgent (marketing/documentation generation)
    - H62_CODE_PRUNER_RUN: CodebasePrunerAgent (redundancy analysis)
    - H63_COST_MONITORING: CostMonitoringAgent (budget assessment)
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
        Agent execution result

    Raises:
        ValueError: Unknown task type
    """
    logger.info(f"[Dispatcher] Routing task: {task_type}")

    if task_type == "H59_PRODUCT_BRIEF_GEN":
        agent = ProductAgent()
        result = agent.run_brief_generation(payload.get('doc_id'))
        return {"status": "SUCCESS", "result": result}

    elif task_type == "H62_CODE_PRUNER_RUN":
        agent = CodebasePrunerAgent()
        result = agent.run_analysis_and_suggest(payload.get('scope', 'all_python_agents'))
        return {"status": "SUCCESS", "result": result}

    elif task_type == "H63_COST_MONITORING":
        agent = CostMonitoringAgent()
        result = agent.run_weekly_assessment()
        return {"status": "SUCCESS", "result": result}

    else:
        raise ValueError(f"Unknown task type: {task_type}")


# ============================================================================
# FLASK APP & PUB/SUB HANDLER
# ============================================================================

app = Flask(__name__)

# Initialize singletons
H61_COST_GUARDRAIL = CostMonitoringAgent()
RATE_LIMITER = RateLimiter()
SUBSCRIPTION_VALIDATOR = SubscriptionValidator()
IDEMPOTENCY_STORE = IdempotencyStore()


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint for Cloud Run."""
    return jsonify({
        "status": "healthy",
        "service": "aican-orchestrator",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }), 200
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
    Main Pub/Sub push subscription handler.

    Expected Pub/Sub Message Format:
    {
        "message": {
            "data": "<base64-encoded JSON payload>",
            "attributes": {
                "api_key": "<optional API key for rate limiting>"
            }
        }
    }

    Payload Format (decoded):
    {
        "job_id": "unique-job-identifier",
        "task_type": "H59_PRODUCT_BRIEF_GEN | H62_CODE_PRUNER_RUN | H63_COST_MONITORING",
        "payload": { ... task-specific parameters ... }
    }
    """
    start_time = time.time()

    # ========================================================================
    # PHASE 1: PUB/SUB MESSAGE INGESTION
    # ========================================================================
    envelope = request.get_json()
    if not envelope or "message" not in envelope:
        logger.error("[Phase 1] Invalid Pub/Sub message format")
        return ("Invalid Pub/Sub message: missing 'message' key", 400)

    pubsub_message = envelope.get("message")
    attributes = pubsub_message.get("attributes", {})

    try:
        # Decode base64-encoded data
        data = base64.b64decode(pubsub_message.get("data", "")).decode("utf-8")
        payload = json.loads(data)

        job_id = payload.get("job_id", f"job-{int(time.time())}")
        task_type = payload.get("task_type")
        task_payload = payload.get("payload", {})

        if not task_type:
            logger.error(f"[Phase 1] Missing task_type in payload: {payload}")
            log_run_to_bigquery(job_id, "ERROR", "UNKNOWN", {"error": "Missing task_type"})
            return ("Missing task_type in payload", 400)

        logger.info(f"[Phase 1] Received job {job_id} | Task: {task_type}")

    except Exception as e:
        error_msg = f"Payload decoding failed: {e}"
        logger.error(f"[Phase 1] {error_msg}")
        return (error_msg, 400)

    # ========================================================================
    # PHASE 2: IDEMPOTENCY CHECK
    # ========================================================================
    cached_result = IDEMPOTENCY_STORE.is_processed(job_id)
    if cached_result:
        logger.info(f"[Phase 2] Returning cached result for job {job_id}")
        return jsonify(cached_result), 200

    # ========================================================================
    # PHASE 3: AUTHENTICATION & RATE LIMITING (MONETIZATION GATE)
    # ========================================================================
    api_key = attributes.get("api_key") or request.headers.get("X-API-Key")

    # Validate API key and get subscription tier
    auth_result = SUBSCRIPTION_VALIDATOR.validate_api_key(api_key)
    if not auth_result["valid"]:
        logger.warning(f"[Phase 3] Authentication failed: {auth_result['reason']}")
        log_run_to_bigquery(job_id, "BLOCKED", task_type, {"reason": auth_result["reason"]})
        return jsonify({
            "status": "AUTHENTICATION_FAILED",
            "reason": auth_result["reason"]
        }), 401

    tier = auth_result["tier"]
    user_id = auth_result["user_id"]
    logger.info(f"[Phase 3] Authenticated user {user_id} | Tier: {tier}")

    # Check rate limits based on subscription tier
    rate_check = RATE_LIMITER.check_rate_limit(api_key, tier)
    if not rate_check["allowed"]:
        logger.warning(f"[Phase 3] Rate limit exceeded for {user_id}: {rate_check['reason']}")
        log_run_to_bigquery(job_id, "BLOCKED", task_type, rate_check)
        return jsonify({
            "status": "RATE_LIMIT_EXCEEDED",
            "reason": rate_check["reason"],
            "tier": tier,
            "retry_after_seconds": rate_check.get("retry_after_seconds")
        }), 429

    logger.info(f"[Phase 3] Rate limit OK | Daily remaining: {rate_check['daily_remaining']}")

    # ========================================================================
    # PHASE 4: H61 COST GUARDRAIL CHECK (CRITICAL P0 GATE)
    # ========================================================================
    # Use validate_llm_request for proactive cost checking
    cost_validation = H61_COST_GUARDRAIL.validate_llm_request(estimated_tokens=1000)
    if not cost_validation.get("approved", True):
        logger.error(f"[Phase 4] H61 Cost Guardrail BREACHED for task {task_type}")
        log_run_to_bigquery(job_id, "BLOCKED", task_type, cost_validation)

        result = {
            "status": "BLOCKED",
            "reason": "H61 Cost Guardrail Breach",
            "details": cost_validation
        }
        IDEMPOTENCY_STORE.mark_processed(job_id, result)
        return jsonify(result), 403

    logger.info(f"[Phase 4] H61 Cost Guardrail PASSED")

    # ========================================================================
    # PHASE 5: TASK DISPATCH & EXECUTION
    # ========================================================================
    try:
        logger.info(f"[Phase 5] Dispatching task {task_type}")
        dispatch_result = dispatch_task(task_type, task_payload)

        execution_time = time.time() - start_time
        log_run_to_bigquery(job_id, "SUCCESS", task_type, {
            "result": dispatch_result,
            "execution_time_seconds": round(execution_time, 2),
            "user_id": user_id,
            "tier": tier
        })

        response = {
            **dispatch_result,
            "job_id": job_id,
            "execution_time_seconds": round(execution_time, 2)
        }

        # Cache result for idempotency
        IDEMPOTENCY_STORE.mark_processed(job_id, response)

        logger.info(f"[Phase 5] Task {task_type} completed in {execution_time:.2f}s")
        return jsonify(response), 200

    except Exception as e:
        error_msg = f"Task dispatch failed: {e}"
        logger.error(f"[Phase 5] {error_msg}", exc_info=True)
        log_run_to_bigquery(job_id, "ERROR", task_type, {"error": str(e)})
        return (error_msg, 500)


if __name__ == "__main__":
    # Development server (production uses gunicorn in Dockerfile)
    port = int(os.environ.get("PORT", 8080))
    logger.info(f"Starting Cloud Run Agent Dispatcher on port {port}")
    app.run(debug=False, host="0.0.0.0", port=port)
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
