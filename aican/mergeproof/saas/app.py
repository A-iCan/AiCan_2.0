"""
FastAPI application factory for MergeProof SaaS.

Usage:
  from aican.mergeproof.saas import create_app
  app = create_app()

  # Run with:
  # uvicorn aican.mergeproof.saas.app:app --host 0.0.0.0 --port 8000 --reload
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect

from .db import init_db, engine
from .routes import router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


# ============================================================================
# LIFECYCLE MANAGEMENT
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup and shutdown logic for the application.

    Startup: Initialize database with Guard 2 (Database Initialization Validator)
    Shutdown: Clean up resources
    """
    logger.info("🚀 Starting MergeProof SaaS API v0")

    try:
        # Initialize database (create tables if needed)
        init_db()
        logger.info("✅ Database initialized")

        # ====================================================================
        # GUARD 2: Database Initialization Validator (CRITICAL)
        # ====================================================================
        # Verify all required tables exist before API starts
        inspector = inspect(engine)
        existing_tables = set(inspector.get_table_names())
        required_tables = {"tenants", "ci_evaluations"}
        missing_tables = required_tables - existing_tables

        if missing_tables:
            error_msg = f"Missing required tables: {missing_tables}. Found: {existing_tables}"
            logger.error(f"❌ {error_msg}")
            raise RuntimeError(error_msg)

        logger.info(
            f"✅ All required tables verified: {required_tables}. "
            f"Total tables: {len(existing_tables)}"
        )

    except Exception as e:
        logger.error(f"❌ Failed to initialize database: {e}")
        raise

    yield  # Application runs here

    logger.info("🛑 Shutting down MergeProof SaaS API")


# ============================================================================
# APPLICATION FACTORY
# ============================================================================

def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        FastAPI app instance
    """

    app = FastAPI(
        title="MergeProof SaaS API",
        description="Hosted CI test-hardening evaluation service",
        version="0.1.0",
        docs_url="/docs",  # Swagger UI
        redoc_url="/redoc",  # ReDoc
        openapi_url="/openapi.json",
    )

    # ========================================================================
    # MIDDLEWARE
    # ========================================================================

    # CORS configuration (restrict to trusted origins in production)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://localhost:8000",
            "https://github.com",  # For GitHub Actions webhooks
        ],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    # ========================================================================
    # ROUTES
    # ========================================================================

    app.include_router(router)

    # ========================================================================
    # LIFESPAN
    # ========================================================================

    app.router.lifespan_context = lifespan

    # ========================================================================
    # ROOT ENDPOINT
    # ========================================================================

    @app.get("/")
    async def root():
        """Root endpoint with API information."""
        return {
            "name": "MergeProof SaaS API",
            "version": "0.1.0",
            "docs_url": "/docs",
            "health_url": "/v1/mergeproof/health",
            "message": "Welcome to MergeProof CI Test-Hardening Service",
        }

    # ========================================================================
    # ERROR HANDLERS
    # ========================================================================

    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        """Global exception handler."""
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "message": "An unexpected error occurred",
                "detail": str(exc),
            },
        )

    return app


# ============================================================================
# MODULE-LEVEL APP (for uvicorn)
# ============================================================================

app = create_app()


if __name__ == "__main__":
    import uvicorn

    # Run locally for development
    uvicorn.run(
        "aican.mergeproof.saas.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
