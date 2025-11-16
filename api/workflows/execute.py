#!/usr/bin/env python3
"""
Workflow Execution API Endpoint
Handles incoming workflow jobs from N8n and routes to MasterOrchestratorTu

This is the bridge between external triggers (Gumroad webhooks via N8n)
and internal agent orchestration.
"""

import json
import logging
import os
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AiCan Workflow Executor", version="1.0.0")


class WorkflowType(str, Enum):
    """Supported workflow types"""
    GUMROAD_SALE_FOLLOW_UP = "gumroad_sale_follow_up"
    EMAIL_AUTOMATION = "email_automation"
    PRODUCT_RECOMMENDATION = "product_recommendation"


class WorkflowJob(BaseModel):
    """Schema for workflow execution jobs"""
    job_id: str = Field(..., description="Unique job identifier")
    job_type: WorkflowType = Field(..., description="Type of workflow to execute")
    priority: str = Field(default="normal", description="Job priority: low, normal, high, critical")

    payload: Dict[str, Any] = Field(..., description="Job-specific data")
    workflow_config: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional workflow configuration"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "gumroad_sale_ABC123_1731736800",
                "job_type": "gumroad_sale_follow_up",
                "priority": "high",
                "payload": {
                    "sale_id": "ABC123",
                    "customer_email": "customer@example.com",
                    "product_id": "agent-core-api",
                    "product_name": "AiCan Workflow Agent API",
                    "price": "99.00",
                    "currency": "USD",
                    "sale_timestamp": "2025-11-16T10:00:00Z"
                },
                "workflow_config": {
                    "template_type": "welcome_onboarding",
                    "personalization_level": "high",
                    "include_next_steps": True
                }
            }
        }


class WorkflowResult(BaseModel):
    """Response schema for workflow execution"""
    success: bool
    job_id: str
    execution_id: str
    started_at: str
    message: str
    details: Optional[Dict[str, Any]] = None


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "workflow_executor",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/api/workflows/execute", response_model=WorkflowResult)
async def execute_workflow(
    job: WorkflowJob,
    x_workflow_id: Optional[str] = Header(None),
    x_api_key: Optional[str] = Header(None)
):
    """
    Execute a workflow job via MasterOrchestratorTu

    Args:
        job: Workflow job specification
        x_workflow_id: Optional N8n workflow execution ID for tracking
        x_api_key: Optional API key for authentication (future)

    Returns:
        WorkflowResult with execution details
    """
    execution_id = f"exec_{job.job_id}_{int(datetime.utcnow().timestamp())}"
    started_at = datetime.utcnow().isoformat()

    logger.info(f"Received workflow job: {job.job_type} (ID: {job.job_id})")

    try:
        # Route to appropriate handler based on job type
        if job.job_type == WorkflowType.GUMROAD_SALE_FOLLOW_UP:
            result = await handle_gumroad_sale_follow_up(job, execution_id)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported workflow type: {job.job_type}"
            )

        logger.info(f"Workflow completed: {execution_id}")

        return WorkflowResult(
            success=True,
            job_id=job.job_id,
            execution_id=execution_id,
            started_at=started_at,
            message="Workflow executed successfully",
            details=result
        )

    except Exception as e:
        logger.error(f"Workflow execution failed: {execution_id} - {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Workflow execution failed: {str(e)}"
        )


async def handle_gumroad_sale_follow_up(job: WorkflowJob, execution_id: str) -> Dict[str, Any]:
    """
    Handle Gumroad sale follow-up workflow

    Flow:
    1. Validate payload
    2. Select experiment variant (A/B testing)
    3. Call ProductAgent for product context
    4. Call GmailProductAgent to draft email (with variant)
    5. Call EmailAgent to send email
    6. Log results + experiment outcome

    Args:
        job: Workflow job with Gumroad sale data
        execution_id: Unique execution identifier

    Returns:
        Execution results
    """
    payload = job.payload

    # Validate required fields
    required = ['customer_email', 'product_id', 'product_name', 'price']
    missing = [f for f in required if f not in payload]
    if missing:
        raise ValueError(f"Missing required fields: {missing}")

    logger.info(f"Processing Gumroad sale: {payload.get('sale_id')}")

    # Scientific Method: Determine experiment variant
    # For now, use simple round-robin (later: smart allocation)
    experiment_variant = "baseline"  # or "subject_emoji", "personalized", etc.
    experiment_id = None  # Will be set if A/B testing active

    # TODO: Replace with actual agent calls
    # For now, simulate the workflow

    # Step 1: Get product context (ProductAgent)
    product_context = {
        'product_id': payload['product_id'],
        'product_name': payload['product_name'],
        'price': payload['price'],
        'features': [
            'AI-powered workflow automation',
            'Multi-agent orchestration',
            'Email automation capabilities'
        ],
        'onboarding_url': f"https://app.example.com/onboard?product={payload['product_id']}"
    }

    # Step 2: Draft email (GmailProductAgent) with experiment variant
    # Apply A/B test variant if active
    if experiment_variant == "subject_emoji":
        subject = f"Welcome to {payload['product_name']}! 🚀"
    elif experiment_variant == "subject_plain":
        subject = f"Welcome to {payload['product_name']}"
    else:
        subject = f"Welcome to {payload['product_name']}! 🚀"  # baseline

    email_draft = {
        'to': payload['customer_email'],
        'subject': subject,
        'body': f"""
Hi there!

Thank you for purchasing {payload['product_name']}!

Your purchase of ${payload['price']} has been confirmed. Here's what happens next:

1. Access your account: {product_context['onboarding_url']}
2. Complete the onboarding wizard
3. Start automating your workflows!

Key features you now have access to:
{chr(10).join(f'  • {f}' for f in product_context['features'])}

Need help? Reply to this email or visit our support page.

Best regards,
The AiCan Team
""",
        'experiment_variant': experiment_variant
    }

    # Step 3: Send email (EmailAgent)
    # In production, this would actually send via Gmail API
    email_sent = {
        'status': 'simulated',
        'to': email_draft['to'],
        'subject': email_draft['subject'],
        'sent_at': datetime.utcnow().isoformat(),
        'note': 'SIMULATION MODE - Email not actually sent. Configure Gmail API credentials to enable.'
    }

    # Step 4: Record experiment outcome (if A/B testing)
    if experiment_id:
        try:
            from aican.experimentation.scientific_method_lite import WorkflowExperiment
            exp = WorkflowExperiment()
            exp.record_outcome(
                experiment_id=experiment_id,
                execution_id=execution_id,
                outcome="success" if email_sent['status'] in ['sent', 'simulated'] else "failure",
                metric_value=0.0,  # Will be updated when we track opens/clicks
                customer_email=payload['customer_email']
            )
            logger.info(f"Recorded experiment outcome: {experiment_id}")
        except Exception as e:
            logger.warning(f"Failed to record experiment outcome: {e}")
            # Don't fail the workflow if experiment tracking fails

    # Log execution
    log_file = Path(f"/home/user/AiCan_2.0/logs/workflows/{execution_id}.json")
    log_file.parent.mkdir(parents=True, exist_ok=True)

    log_data = {
        'execution_id': execution_id,
        'job': job.dict(),
        'steps': {
            'product_context': product_context,
            'email_draft': email_draft,
            'email_sent': email_sent
        },
        'completed_at': datetime.utcnow().isoformat()
    }

    with open(log_file, 'w') as f:
        json.dump(log_data, f, indent=2)

    logger.info(f"Workflow logged to: {log_file}")

    return {
        'product_context': product_context,
        'email_status': email_sent['status'],
        'email_to': email_sent['to'],
        'log_file': str(log_file)
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("WORKFLOW_API_PORT", "8000"))

    print(f"""
    ╔══════════════════════════════════════════════════════════════╗
    ║  AiCan Workflow Execution API                                ║
    ║  Gumroad → Email Automation Bridge                          ║
    ╚══════════════════════════════════════════════════════════════╝

    🚀 Starting server on http://localhost:{port}

    📍 Endpoints:
       • GET  /health                  - Health check
       • POST /api/workflows/execute   - Execute workflow job

    📝 Test with:
       curl -X POST http://localhost:{port}/api/workflows/execute \\
         -H "Content-Type: application/json" \\
         -d @test_gumroad_sale.json
    """)

    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
