FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements_karaoke.txt .
RUN pip install --no-cache-dir -r requirements_karaoke.txt

# Copy application files
COPY vietnamese_karaoke_*.py ./
COPY stable_karaoke_server.py ./
COPY ultra_stable_karaoke_server.py ./

# Create data directories
RUN mkdir -p /app/data /app/logs

# Expose ports
EXPOSE 3000 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:3000/health || exit 1

# Run the server
CMD ["python", "stable_karaoke_server.py"]
