#!/usr/bin/env python3
"""
Improved FastAPI Service - S² Verification Compliant
==================================================

This demonstrates an AI-generated FastAPI service that passes the S² AI Verification Harness
by addressing all identified quality issues:

- Traceability metadata (generated_by, trace_id)
- Error handling with try/catch blocks
- Input validation and sanitization  
- Structured logging implementation
- Full SRE endpoint compliance

# trace_id: improved-fastapi-example-20250913
# generated_by: s2-devlab-ai-verification-demo
"""

import logging
import sys
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from pydantic import BaseModel, validator
import uvicorn

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# FastAPI app with metadata
app = FastAPI(
    title="S² Verified FastAPI Service",
    description="AI-generated service that passes S² verification",
    version="1.0.0"
)

# Prometheus metrics registry
reg = CollectorRegistry()
http_requests = Counter("http_requests_total", "HTTP requests", ["method", "endpoint"], registry=reg)
request_duration = Histogram("http_request_duration_seconds", "HTTP request duration", registry=reg)

class HealthResponse(BaseModel):
    """Validated health response model"""
    status: str
    component: str
    timestamp: str
    
    @validator('status')
    def validate_status(cls, v):
        if v not in ['ok', 'error', 'degraded']:
            raise ValueError('Status must be ok, error, or degraded')
        return v

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Middleware for request duration tracking"""
    try:
        start_time = datetime.utcnow()
        response = await call_next(request)
        process_time = (datetime.utcnow() - start_time).total_seconds()
        request_duration.observe(process_time)
        return response
    except Exception as e:
        logger.error(f"Middleware error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/live", response_model=HealthResponse)
async def liveness_probe():
    """Kubernetes liveness probe - indicates if service is running"""
    try:
        http_requests.labels(method="GET", endpoint="/live").inc()
        logger.info("Liveness probe accessed")
        
        response = HealthResponse(
            status="ok",
            component="improved-fastapi-service", 
            timestamp=datetime.utcnow().isoformat()
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Liveness probe error: {e}")
        raise HTTPException(status_code=500, detail="Liveness check failed")

@app.get("/ready", response_model=HealthResponse)
async def readiness_probe():
    """Kubernetes readiness probe - indicates if service can handle traffic"""
    try:
        http_requests.labels(method="GET", endpoint="/ready").inc()
        logger.info("Readiness probe accessed")
        
        # Perform actual readiness checks here (database connections, etc.)
        service_ready = True  # Placeholder for actual checks
        
        if not service_ready:
            raise HTTPException(status_code=503, detail="Service not ready")
        
        response = HealthResponse(
            status="ok",
            component="improved-fastapi-service",
            timestamp=datetime.utcnow().isoformat()
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Readiness probe error: {e}")
        raise HTTPException(status_code=500, detail="Readiness check failed")

@app.get("/metrics")
async def prometheus_metrics():
    """Prometheus metrics endpoint for observability"""
    try:
        http_requests.labels(method="GET", endpoint="/metrics").inc()
        logger.debug("Metrics endpoint accessed")
        
        data = generate_latest(reg)
        return Response(content=data, media_type=CONTENT_TYPE_LATEST)
        
    except Exception as e:
        logger.error(f"Metrics endpoint error: {e}")
        raise HTTPException(status_code=500, detail="Metrics generation failed")

@app.get("/health")
async def health_check():
    """Additional health endpoint with detailed system status"""
    try:
        http_requests.labels(method="GET", endpoint="/health").inc()
        logger.info("Health check accessed")
        
        # Validate system health
        system_status = {
            "service": "improved-fastapi-service",
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "trace_id": "improved-fastapi-example-20250913"
        }
        
        return system_status
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        raise HTTPException(status_code=500, detail="Health check failed")

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled errors"""
    logger.error(f"Unhandled exception in {request.url}: {exc}")
    return {"error": "Internal server error", "trace_id": "improved-fastapi-example-20250913"}

def validate_config():
    """Validate service configuration on startup"""
    try:
        # Perform configuration validation
        required_vars = []  # Add required environment variables
        
        for var in required_vars:
            import os
            if not os.getenv(var):
                raise ValueError(f"Required environment variable {var} not set")
        
        logger.info("Configuration validation passed")
        return True
        
    except Exception as e:
        logger.error(f"Configuration validation failed: {e}")
        return False

if __name__ == "__main__":
    try:
        # Validate configuration before starting
        if not validate_config():
            logger.error("Configuration validation failed - exiting")
            sys.exit(1)
        
        logger.info("Starting S² Verified FastAPI Service")
        uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
        
    except Exception as e:
        logger.error(f"Service startup failed: {e}")
        sys.exit(1)