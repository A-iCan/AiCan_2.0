#!/usr/bin/env python
"""
MergeProof SaaS Main FastAPI Application

Entry point for the MergeProof SaaS API service.
"""

from __future__ import annotations

import os
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import dlq, webhooks
from .middleware import LoggingMiddleware, SecurityHeadersMiddleware, ErrorHandlingMiddleware

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="MergeProof SaaS API",
    description="Production SaaS API for MergeProof CI governance",
    version="1.0.0",
)

# Middleware (order matters: last added is first executed)
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(LoggingMiddleware)

# CORS configuration
# SECURITY: Require explicit CORS_ORIGINS configuration (no default "*")
cors_origins = os.getenv("CORS_ORIGINS")
if not cors_origins:
    logger.warning(
        "CORS_ORIGINS not set. CORS middleware disabled. "
        "Set CORS_ORIGINS environment variable to enable CORS (comma-separated origins)."
    )
    # Don't add CORS middleware if not configured
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins.split(","),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Include routers
app.include_router(webhooks.router)
app.include_router(dlq.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "MergeProof SaaS API",
        "version": "1.0.0",
        "status": "operational",
    }


@app.get("/health/ping")
async def ping():
    """Health check endpoint."""
    return {"status": "ok", "service": "mergeproof-saas-api"}


@app.get("/health/readiness")
async def readiness():
    """Readiness probe endpoint."""
    # Check critical dependencies
    checks = {
        "github_app_configured": bool(os.getenv("GITHUB_APP_ID")),
        "webhook_secret_configured": bool(os.getenv("GITHUB_WEBHOOK_SECRET")),
    }
    
    all_ready = all(checks.values())
    
    return {
        "status": "ready" if all_ready else "not_ready",
        "checks": checks,
    }


@app.on_event("startup")
async def startup():
    """Startup event."""
    logger.info("🚀 MergeProof SaaS API starting...")
    
    # Validate required environment variables
    required_vars = ["GITHUB_APP_ID", "GITHUB_WEBHOOK_SECRET"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {missing_vars}")
        raise ValueError(f"Missing required environment variables: {missing_vars}")
    
    logger.info("✅ All required environment variables present")


@app.on_event("shutdown")
async def shutdown():
    """Shutdown event."""
    logger.info("🛑 MergeProof SaaS API shutting down...")


if __name__ == "__main__":
    import uvicorn

    # Bind host from environment (default to 0.0.0.0 for dev, 127.0.0.1 or behind proxy for prod)
    bind_host = os.getenv("HOST", "0.0.0.0")
    
    uvicorn.run(
        "aican_mergeproof_saas.main:app",
        host=bind_host,
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("ENV") == "development",
    )

