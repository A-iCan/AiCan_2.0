FROM python:3.11-slim

WORKDIR /app

# Copy requirements
COPY saas/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY saas/app/ ./app/

# Copy scripts from repo root (build context is repo root)
COPY scripts/ ./scripts/
COPY DevAge/ ./DevAge/

# Expose port
EXPOSE 8000

# Run application
# HOST env var controls bind address (0.0.0.0 for dev, 127.0.0.1 or behind proxy for prod)
CMD ["sh", "-c", "uvicorn app.main:app --host ${HOST:-0.0.0.0} --port ${PORT:-8000}"]

