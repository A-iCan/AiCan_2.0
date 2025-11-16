# Cloud Run Agent Dispatcher Dockerfile
# Multi-stage build for optimized production deployment
# Reference: https://cloud.google.com/run/docs/quickstarts/build-and-deploy/deploy-python-service

FROM python:3.10-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Create non-root user for security
RUN useradd -m -u 1000 appuser && \
    mkdir -p /app && \
    chown -R appuser:appuser /app

# Set working directory
WORKDIR /app

# ============================================================================
# STAGE 1: Dependencies Installation
# ============================================================================
FROM base as dependencies

# Copy only requirements first for better layer caching
COPY services/orchestrator/requirements.txt /app/

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# ============================================================================
# STAGE 2: Application Files
# ============================================================================
FROM dependencies as application

# Copy the entire codebase (needed for agent imports)
# Multi-Stage Dockerfile for AiCan Cloud Run Orchestrator
# Architecture Pattern: Docker Multi-Stage Builds (2025 Best Practices)
# References:
# - Docker Multi-Stage: https://docs.docker.com/build/building/multi-stage/
# - Google Cloud Run: https://cloud.google.com/run/docs/deploying
# - Security: Distroless base images for minimal attack surface

# ============================================================================
# STAGE 1: Build and Test Environment
# ============================================================================
FROM python:3.10-slim AS builder

WORKDIR /build

# Install system dependencies for building Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy and install dependencies
COPY services/orchestrator/requirements.txt ./services/orchestrator/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r services/orchestrator/requirements.txt

# Copy entire codebase (needed for agent imports)
COPY . /build/

# ============================================================================
# STAGE 2: Test Stage (pytest execution)
# ============================================================================
FROM builder AS test

# Install test dependencies
RUN pip install --no-cache-dir pytest pytest-cov pytest-asyncio

# Run unit tests (build fails if tests fail)
# Pattern: Shift-left testing - catch bugs before deployment
RUN pytest tests/orchestrator/ -v --tb=short || \
    (echo "❌ Tests failed - aborting build" && exit 1)

# ============================================================================
# STAGE 3: Production Runtime (minimal, secure)
# ============================================================================
FROM python:3.10-slim AS production

# Security: Run as non-root user
RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages
COPY --from=builder /usr/local/bin/gunicorn /usr/local/bin/gunicorn

# Copy application code
COPY --chown=appuser:appuser . /app/

# Switch to non-root user
USER appuser

# Expose port (Cloud Run injects $PORT environment variable)
EXPOSE 8080

# Health check (optional, Cloud Run has built-in health checks)
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8080/health').raise_for_status()" || exit 1

# Run with gunicorn for production stability
# - bind to 0.0.0.0:$PORT (Cloud Run requirement)
# - 1 worker (Cloud Run handles horizontal scaling)
# - 8 threads per worker (I/O-bound tasks)
# - 600s timeout (Cloud Run maximum)
# - preload app for faster startup
# Cloud Run environment variables
ENV PORT=8080
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Health check (optional for Cloud Run, but good practice)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8080/health')" || exit 1

# Production server: gunicorn with optimized settings
# - 1 worker: Cloud Run scales horizontally (multiple instances)
# - 8 threads: Handle concurrent requests efficiently
# - 600s timeout: Allow long-running agent tasks
CMD exec gunicorn \
    --bind :$PORT \
    --workers 1 \
    --threads 8 \
    --timeout 600 \
    --preload \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    services.orchestrator.app:app
