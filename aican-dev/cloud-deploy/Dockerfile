# Tu Orchestrator Framework - Cloud Deployment
# Production-ready container with all dependencies

FROM node:18-alpine

# Install system dependencies
RUN apk add --no-cache \
    bash \
    curl \
    jq \
    git \
    python3 \
    py3-pip \
    procps \
    lsof \
    && rm -rf /var/cache/apk/*

# Set working directory
WORKDIR /app

# Copy Tu orchestrator framework
COPY bin/ ./bin/
COPY lib/ ./lib/
COPY modules/ ./modules/
COPY platform/ ./platform/

# Make Tu orchestrator executable
RUN chmod +x ./bin/tu

# Install Python dependencies for agents
RUN pip3 install --no-cache-dir \
    aiohttp \
    asyncio \
    logging

# Create necessary directories
RUN mkdir -p /tmp /var/log/tu-orchestrator

# Set resource limits
RUN echo "* soft memlock 2097152" >> /etc/security/limits.conf && \
    echo "* hard memlock 2097152" >> /etc/security/limits.conf

# Environment variables
ENV TU_ROOT_DIR=/app
ENV TU_LIB_DIR=/app/lib
ENV TU_MODULES_DIR=/app/modules
ENV TU_LOG_LEVEL=INFO
ENV NODE_ENV=production

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD ./bin/tu health || exit 1

# Expose agent ports
EXPOSE 8101 8103 8104 8105 8110

# Start Tu orchestrator
CMD ["./bin/tu", "run", "agents", "start", "all"]
