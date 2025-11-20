# Multi-stage build for AiCan 2.0 Production
FROM python:3.10-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    git \
    curl \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY pyproject.toml ./
COPY requirements.txt* ./
COPY aican ./aican
COPY tests ./tests
COPY scripts ./scripts

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
    pydantic>=2.7 \
    fastapi>=0.115.0 \
    uvicorn>=0.30.0 \
    pytest>=8.2 \
    pytest-json-report \
    pytest-asyncio \
    prometheus-client>=0.20 \
    opentelemetry-sdk>=1.26 \
    opentelemetry-api \
    structlog>=24.1 \
    psutil \
    matplotlib \
    scipy \
    pyjwt>=2.8.0 \
    cryptography>=42.0.0 \
    cffi>=1.16.0 \
    anthropic>=0.25.0 \
    openai>=1.0 \
    langgraph>=0.6 \
    langchain>=0.1.0 \
    httpx \
    aiohttp

# Install package in editable mode
RUN pip install --no-cache-dir -e .

# ------------------------------------------------------------------------------
# Production stage
# ------------------------------------------------------------------------------
FROM python:3.10-slim

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy from builder
COPY --from=builder /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY --from=builder /app /app

# Create non-root user
RUN useradd -m -u 1000 aican && \
    chown -R aican:aican /app

USER aican

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose ports
EXPOSE 8000 8001

# Start API server
CMD ["uvicorn", "aican.api:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]