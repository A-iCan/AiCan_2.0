# Google Jules Orchestrator - Dockerfile
# Multi-stage build for production deployment

FROM python:3.11-slim as builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY google-jules-orchestrator/requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Production stage
FROM python:3.11-slim

WORKDIR /app

# Copy Python dependencies from builder
COPY --from=builder /root/.local /root/.local

# Copy application code
COPY google-jules-orchestrator/orchestrator.py .

# Copy financial guardrails module (dependency)
COPY DevAge/orchestrator/financial_guardrails.py ./DevAge/orchestrator/
COPY DevAge/orchestrator/__init__.py ./DevAge/orchestrator/
COPY DevAge/__init__.py ./DevAge/

# Set Python path
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONPATH=/app

# Cloud Run requires PORT environment variable
ENV PORT=8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8080/health')" || exit 1

# Run the application
CMD ["python", "orchestrator.py"]
