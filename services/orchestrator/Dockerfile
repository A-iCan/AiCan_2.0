# Cloud Run Agent Dispatcher - Production Container
# Multi-stage build for optimized image size and security
#
# Build Strategy:
# - Use official Python slim image (minimal attack surface)
# - Copy only necessary files (no dev dependencies)
# - Run as non-root user (security best practice)
# - Use gunicorn for production stability (vs Flask dev server)
#
# Reference:
# - https://cloud.google.com/run/docs/building/containers
# - https://docs.docker.com/develop/develop-images/dockerfile_best-practices/

FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies (minimal)
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY services/orchestrator/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy entire codebase (needed for agent imports)
COPY . /app

# Create non-root user for security
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port (Cloud Run injects PORT env var)
ENV PORT=8080
EXPOSE 8080

# Production server with optimized settings
# - workers=1: Cloud Run auto-scales containers (no need for multi-worker)
# - threads=8: Handle concurrent requests within single container
# - timeout=600: Allow long-running agent tasks (10 min max)
# - preload: Load app before forking (faster startup)
CMD exec gunicorn \
    --bind :$PORT \
    --workers 1 \
    --threads 8 \
    --timeout 600 \
    --preload \
    --access-logfile - \
    --error-logfile - \
    services.orchestrator.app:app
