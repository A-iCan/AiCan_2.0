"""
FastAPI Wrapper for Gmail Product Agent V2
Enables SaaS deployment with multi-tenancy and authentication

Endpoints:
- POST /api/v2/email/process - Process email (async)
- POST /api/v2/email/draft - Generate email draft
- GET /api/v2/email/stats/{tenant_id} - Get usage statistics
- POST /api/v2/tenants - Create new tenant
- GET /api/v2/health - Health check

Based on industry patterns:
- Google Cloud Run: Health checks, graceful shutdown
- AWS API Gateway: JWT authentication, rate limiting
- Salesforce: Multi-tenant API design
"""

import logging
import time
from typing import Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Depends, Header, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import jwt

try:
    from .multi_tenant_config import get_tenant_manager, TenantConfig
    from .gmail_product_agent_v2 import GmailProductAgent, AgentConfig, EmailState
except ImportError:
    from multi_tenant_config import get_tenant_manager, TenantConfig
    from gmail_product_agent_v2 import GmailProductAgent, AgentConfig, EmailState

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="Gmail Product Agent V2 API",
    description="Multi-tenant email automation with AI",
    version="2.0.0",
    docs_url="/api/v2/docs",
    redoc_url="/api/v2/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# JWT secret (TODO: Move to environment variable)
JWT_SECRET = "your-secret-key-change-in-production"
JWT_ALGORITHM = "HS256"


# ==================== REQUEST/RESPONSE MODELS ====================

class ProcessEmailRequest(BaseModel):
    """Request to process an email"""
    tenant_id: str = Field(..., description="Tenant identifier")
    email_data: dict = Field(..., description="Email data (message_id, sender, subject, body, etc.)")
    execute_action: bool = Field(False, description="Whether to execute recommended action")


class ProcessEmailResponse(BaseModel):
    """Response from email processing"""
    email_state: dict
    processing_time_ms: float
    tenant_id: str
    timestamp: str


class GenerateDraftRequest(BaseModel):
    """Request to generate email draft"""
    tenant_id: str
    context: str = Field(..., description="Context for email generation")
    recipient: Optional[str] = None
    tone: str = Field("professional", description="professional | friendly | casual | formal")
    length: str = Field("medium", description="short | medium | long")


class GenerateDraftResponse(BaseModel):
    """Response with generated draft"""
    draft: str
    style_match_score: float
    confidence_score: float
    tokens_used: int
    cost_usd: float
    tenant_id: str


class CreateTenantRequest(BaseModel):
    """Request to create new tenant"""
    user_email: str
    subscription_tier: str = "beta"
    style_learning_enabled: bool = True


class CreateTenantResponse(BaseModel):
    """Response with new tenant info"""
    tenant_id: str
    user_email: str
    subscription_tier: str
    setup_instructions: str


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    timestamp: str
    tenants_active: int


class ConnectivityTestResponse(BaseModel):
    """Response from connectivity test"""
    success: bool
    latency_ms: float
    auth_latency_ms: Optional[float] = None
    api_latency_ms: Optional[float] = None
    can_list_messages: bool
    error: Optional[str] = None
    emails_found: int = 0
    timestamp: str


# ==================== AUTHENTICATION ====================

def verify_jwt_token(credentials: HTTPAuthorizationCredentials = Security(security)) -> dict:
    """Verify JWT token and extract claims"""
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def get_tenant_from_token(token_data: dict = Depends(verify_jwt_token)) -> str:
    """Extract tenant_id from JWT token"""
    tenant_id = token_data.get("tenant_id")
    if not tenant_id:
        raise HTTPException(status_code=401, detail="Invalid token: missing tenant_id")
    return tenant_id


# ==================== ENDPOINTS ====================

@app.get("/api/v2/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for load balancers"""
    tenant_manager = get_tenant_manager()
    return HealthResponse(
        status="healthy",
        version="2.0.0",
        timestamp=datetime.now().isoformat(),
        tenants_active=len(tenant_manager.list_tenants())
    )


@app.get("/api/v2/connectivity/{tenant_id}", response_model=ConnectivityTestResponse)
async def test_connectivity(
    tenant_id: str,
    auth_tenant_id: str = Depends(get_tenant_from_token)
):
    """
    H1 Experiment: Test Gmail API connectivity for a tenant
    
    Requires: JWT authentication
    Zero-Regression: Does not affect health endpoint
    """
    # Verify tenant_id matches token
    if tenant_id != auth_tenant_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    start_time = time.time()

    try:
        # Get tenant config
        tenant_manager = get_tenant_manager()
        tenant_config = tenant_manager.get_tenant(tenant_id)

        if not tenant_config:
            raise HTTPException(status_code=404, detail="Tenant not found")

        # Initialize agent
        agent_config = AgentConfig(
            user_email=tenant_config.user_email,
            credentials_path=tenant_config.credentials_path,
            token_path=tenant_config.token_path,
            vector_store_path=tenant_config.vector_store_path,
            style_learning_enabled=tenant_config.style_learning_enabled
        )

        agent = GmailProductAgent(agent_config)

        # Test authentication
        auth_start = time.time()
        if not await agent.initialize():
            raise HTTPException(
                status_code=500,
                detail="Agent initialization failed - check OAuth credentials"
            )
        auth_latency = (time.time() - auth_start) * 1000

        # Test API connectivity (list messages)
        api_start = time.time()
        try:
            emails = agent.gmail_client.get_recent_emails(max_results=1)
            api_latency = (time.time() - api_start) * 1000
            can_list = True
            emails_found = len(emails)
        except Exception as e:
            api_latency = (time.time() - api_start) * 1000
            can_list = False
            emails_found = 0
            logger.warning(f"API call failed: {e}")

        total_latency = (time.time() - start_time) * 1000

        logger.info(
            f"Connectivity test for tenant {tenant_id}: "
            f"success=True, latency={total_latency:.1f}ms, can_list={can_list}"
        )

        return ConnectivityTestResponse(
            success=True,
            latency_ms=total_latency,
            auth_latency_ms=auth_latency,
            api_latency_ms=api_latency,
            can_list_messages=can_list,
            error=None,
            emails_found=emails_found,
            timestamp=datetime.now().isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        error_msg = str(e)
        logger.error(f"Connectivity test failed for tenant {tenant_id}: {error_msg}")

        return ConnectivityTestResponse(
            success=False,
            latency_ms=latency,
            can_list_messages=False,
            error=error_msg,
            timestamp=datetime.now().isoformat()
        )


@app.post("/api/v2/tenants", response_model=CreateTenantResponse)
async def create_tenant(request: CreateTenantRequest):
    """
    Create a new tenant (no auth required for signup)

    In production, this should:
    1. Verify email ownership
    2. Process payment
    3. Send verification email
    """
    tenant_manager = get_tenant_manager()

    # Create tenant
    config = tenant_manager.create_tenant(
        user_email=request.user_email,
        subscription_tier=request.subscription_tier,
        style_learning_enabled=request.style_learning_enabled
    )

    # Generate JWT token for this tenant
    token = jwt.encode(
        {
            "tenant_id": config.tenant_id,
            "user_email": config.user_email,
            "exp": datetime.utcnow().timestamp() + (86400 * 30)  # 30 days
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )

    logger.info(f"Created new tenant: {config.tenant_id} ({request.user_email})")

    return CreateTenantResponse(
        tenant_id=config.tenant_id,
        user_email=config.user_email,
        subscription_tier=config.subscription_tier,
        setup_instructions=f"Your JWT token: {token}\n\n"
                           f"Store this token securely and include it in Authorization header:\n"
                           f"Authorization: Bearer {token}\n\n"
                           f"Next step: Configure Gmail OAuth at /api/v2/tenants/{config.tenant_id}/oauth"
    )


@app.post("/api/v2/email/process", response_model=ProcessEmailResponse)
async def process_email(
    request: ProcessEmailRequest,
    tenant_id: str = Depends(get_tenant_from_token)
):
    """
    Process an email through the AI agent

    Requires: JWT authentication
    """
    # Verify tenant_id matches token
    if request.tenant_id != tenant_id:
        raise HTTPException(status_code=403, detail="Tenant ID mismatch")

    # Get tenant config
    tenant_manager = get_tenant_manager()
    tenant_config = tenant_manager.get_tenant(tenant_id)

    if not tenant_config:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # TODO: Check subscription limits
    # TODO: Rate limiting

    # Initialize agent for this tenant
    agent_config = AgentConfig(
        user_email=tenant_config.user_email,
        credentials_path=tenant_config.credentials_path,
        token_path=tenant_config.token_path,
        vector_store_path=tenant_config.vector_store_path,
        style_learning_enabled=tenant_config.style_learning_enabled
    )

    agent = GmailProductAgent(agent_config)

    # Process email
    try:
        # Initialize if needed
        if not await agent.initialize():
            raise HTTPException(status_code=500, detail="Agent initialization failed")

        # Process email
        result = await agent.process_email(request.email_data)

        # Execute action if requested
        if request.execute_action and result.recommended_action:
            await agent.execute_actions(result)

        logger.info(f"Processed email for tenant {tenant_id}: {result.message_id}")

        return ProcessEmailResponse(
            email_state=result.dict(),
            processing_time_ms=result.processing_time_ms or 0,
            tenant_id=tenant_id,
            timestamp=datetime.now().isoformat()
        )

    except Exception as e:
        logger.error(f"Error processing email for tenant {tenant_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v2/email/draft", response_model=GenerateDraftResponse)
async def generate_draft(
    request: GenerateDraftRequest,
    tenant_id: str = Depends(get_tenant_from_token)
):
    """
    Generate email draft (manual delivery mode from GmailMVPAgent)

    Requires: JWT authentication
    """
    # Verify tenant_id matches token
    if request.tenant_id != tenant_id:
        raise HTTPException(status_code=403, detail="Tenant ID mismatch")

    # Get tenant config
    tenant_manager = get_tenant_manager()
    tenant_config = tenant_manager.get_tenant(tenant_id)

    if not tenant_config:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # Use GmailMVPAgent pattern for draft generation
    # TODO: Implement draft generation
    # For now, return placeholder

    logger.info(f"Generated draft for tenant {tenant_id}")

    return GenerateDraftResponse(
        draft="[Draft generation not yet implemented]",
        style_match_score=0.0,
        confidence_score=0.0,
        tokens_used=0,
        cost_usd=0.0,
        tenant_id=tenant_id
    )


@app.get("/api/v2/email/stats/{tenant_id}")
async def get_stats(
    tenant_id: str,
    auth_tenant_id: str = Depends(get_tenant_from_token)
):
    """
    Get usage statistics for a tenant

    Requires: JWT authentication
    """
    # Verify tenant_id matches token
    if tenant_id != auth_tenant_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    # TODO: Implement stats retrieval from usage logs

    return {
        "tenant_id": tenant_id,
        "stats": {
            "emails_processed": 0,
            "drafts_created": 0,
            "auto_replies_sent": 0,
            "total_cost_usd": 0.0,
            "period": "2025-11"
        }
    }


# ==================== STARTUP/SHUTDOWN ====================

@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    logger.info("Gmail Product Agent V2 API starting...")
    logger.info("Multi-tenant manager initialized")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Gmail Product Agent V2 API shutting down...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
