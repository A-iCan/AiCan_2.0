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
