# Trusted Bridge Service - Dockerfile
# 
# Build and deploy the Trusted Bridge Flask service
# Optimized for Google Cloud Run or similar container platforms
#
# Build:
#   docker build -t trusted-bridge:latest -f bridge/Dockerfile .
#
# Run locally:
#   docker run -p 8080:8080 \
#     -e ORCHESTRATOR_APP_ID=2182121 \
#     -e ORCHESTRATOR_PRIVATE_KEY="$(cat path/to/key.pem)" \
#     -e BRIDGE_HMAC_SECRET="your-secret" \
#     -e BRIDGE_OWNER_REPO="owner/repo" \
#     trusted-bridge:latest

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY bridge/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY bridge/app.py /app/app.py
COPY bridge/schema /app/schema

# Create non-root user for security
RUN useradd -m -u 1000 bridgeuser && \
    chown -R bridgeuser:bridgeuser /app

USER bridgeuser

# Expose port
EXPOSE 8080

# Environment variables (override at runtime)
ENV PORT=8080
ENV PYTHONUNBUFFERED=1

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8080/health').raise_for_status()"

# Run with gunicorn for production
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--threads", "4", "--timeout", "60", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
