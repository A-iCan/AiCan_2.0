#!/usr/bin/env python3
"""
AiCan Workflow API - Main Application
======================================

FastAPI application for autonomous workflow orchestration.

Deployment Targets:
-------------------
- Google Cloud Run: Containerized serverless deployment
- Docker: Local development and testing
- Uvicorn: Development server

Endpoints:
----------
- /api/trigger/master-taa-loop: Trigger Master TAA Orchestration
- /api/trigger/pubsub/master-taa-loop: Pub/Sub push endpoint
- /health: Health check for load balancers
- /docs: Interactive API documentation (Swagger UI)
- /redoc: Alternative API documentation

Security:
---------
- CORS: Configured for production domains
- Rate Limiting: Prevent abuse (TODO: implement)
- Authentication: Service account JWT validation (TODO: implement)

Observability:
--------------
- Structured logging with correlation IDs
- OpenTelemetry tracing (TODO: integrate)
- Prometheus metrics (TODO: implement)

SOP Compliance: v25.1
Industry Best Practices: Google Cloud Run, FastAPI async patterns
"""

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import scheduler triggers router
from aican.api.scheduler_triggers import router as scheduler_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="AiCan Workflow Orchestration API",
    description="""
    Autonomous workflow orchestration API for the AiCan 2.0 system.

    ## Features

    - **Master TAA Orchestration**: Autonomous improvement loop for monetization agents
    - **Cloud Scheduler Integration**: Cron-based scheduled execution
    - **Pub/Sub Push**: Event-driven workflow triggering
    - **Idempotency**: Safe retry handling for distributed systems

    ## Architecture

    ```
    Cloud Scheduler → Pub/Sub → HTTP Push → This API → Master TAA Workflow
                                                         ├─ H63: Continuous Evaluation
                                                         ├─ H61/H62: Quality Gates
                                                         └─ TAA1st: Autonomous PR
    ```

    ## Workflow Sequence

    1. **H63 Continuous Evaluation**: Monitor H59 (Product Agent) and H60 (Sales Agent) metrics
    2. **Quality Gates**: Validate regression and code quality (H61/H62)
    3. **TAA1st Statistical Analysis**: Trigger autonomous PR if NNP >= 0.70

    ## SOP Compliance

    This API follows AiCan SOP v25.1 for:
    - IFF Protocol: Execution authority hierarchy
    - H0M Framework: Hypothesis-Outcome-Measurement
    - KIO Framework: Keep/Integrate/Omit decision making
    - F²S² Principles: Fast, Safe, Simple, Scalable
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "https://*.run.app",  # Cloud Run domains
        # Add production domains here
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Configure GZip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Include routers
app.include_router(scheduler_router)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for unhandled errors

    Logs the error and returns a generic 500 response to avoid
    leaking implementation details.
    """
    logger.error(
        f"Unhandled exception in {request.method} {request.url.path}: {str(exc)}",
        exc_info=True,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred. Please contact support.",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )


# Root endpoint
@app.get("/", summary="Root", description="API root with service information")
async def root():
    """Root endpoint with service information"""
    return {
        "service": "AiCan Workflow Orchestration API",
        "version": "1.0.0",
        "status": "operational",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health",
            "trigger_master_taa": "/api/trigger/master-taa-loop",
        },
    }


# Health check endpoint
@app.get("/health", summary="Health Check", description="Check if the API is healthy")
async def health_check():
    """
    Health check endpoint for load balancers and monitoring

    Returns:
        200 OK if service is healthy
    """
    return {
        "status": "healthy",
        "service": "aican-workflow-api",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime": "calculated_from_startup_time",  # TODO: implement
    }


# Startup event
@app.on_event("startup")
async def startup_event():
    """
    Startup event handler

    Initialize connections, load configurations, etc.
    """
    logger.info("🚀 AiCan Workflow API starting up...")
    logger.info(f"   Version: 1.0.0")
    logger.info(f"   Environment: {os.getenv('ENVIRONMENT', 'development')}")
    logger.info(f"   Port: {os.getenv('PORT', '8080')}")
    logger.info("✅ AiCan Workflow API ready")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """
    Shutdown event handler

    Clean up connections, flush logs, etc.
    """
    logger.info("🛑 AiCan Workflow API shutting down...")
    # TODO: Clean up resources
    logger.info("✅ AiCan Workflow API shutdown complete")


# Import os for environment variables
import os


# For local development
if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8080"))
    host = os.getenv("HOST", "0.0.0.0")

    logger.info(f"🔧 Starting development server on {host}:{port}")

    uvicorn.run(
        "aican.api.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info",
    )
