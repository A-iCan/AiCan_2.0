# Multi-stage Dockerfile for BXS (Binh Xap Sam) API
# AiCan 2.0 - Production-ready Node.js/TypeScript deployment
# Optimized for Google Cloud Run
#
# Build context: /home/user/AiCan_2.0 (repo root)
# Build command: docker build -t bxs-api -f DevAge/packages/api/Dockerfile .

# ============================================================================
# Stage 1: Build Stage (TypeScript compilation)
# ============================================================================
FROM node:18-slim AS builder

# Install build dependencies
RUN apt-get update && apt-get install -y \
    python3 \
    make \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /build

# Copy package files for dependency installation
# (leveraging Docker layer caching - only reinstall if package.json changes)
COPY DevAge/packages/engine/package*.json ./DevAge/packages/engine/
COPY DevAge/packages/api/package*.json ./DevAge/packages/api/

# Install dependencies (engine first, then API)
WORKDIR /build/DevAge/packages/engine
RUN npm ci --only=production

WORKDIR /build/DevAge/packages/api
RUN npm ci --only=production

# Copy source code
WORKDIR /build
COPY DevAge/packages/engine ./DevAge/packages/engine
COPY DevAge/packages/api ./DevAge/packages/api

# Build BXS Engine
WORKDIR /build/DevAge/packages/engine
RUN npm run build

# Build BXS API
WORKDIR /build/DevAge/packages/api
RUN npm run build

# ============================================================================
# Stage 2: Production Runtime (minimal image)
# ============================================================================
FROM node:18-slim AS production

# Set NODE_ENV to production
ENV NODE_ENV=production
ENV PORT=8080

# Install runtime dependencies only
RUN apt-get update && apt-get install -y \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r bxs && useradd -r -g bxs bxs

# Set working directory
WORKDIR /app

# Copy built artifacts from builder stage
COPY --from=builder --chown=bxs:bxs /build/DevAge/packages/engine/dist ./DevAge/packages/engine/dist
COPY --from=builder --chown=bxs:bxs /build/DevAge/packages/engine/package.json ./DevAge/packages/engine/
COPY --from=builder --chown=bxs:bxs /build/DevAge/packages/engine/node_modules ./DevAge/packages/engine/node_modules

COPY --from=builder --chown=bxs:bxs /build/DevAge/packages/api/dist ./DevAge/packages/api/dist
COPY --from=builder --chown=bxs:bxs /build/DevAge/packages/api/package.json ./DevAge/packages/api/
COPY --from=builder --chown=bxs:bxs /build/DevAge/packages/api/node_modules ./DevAge/packages/api/node_modules

# Switch to non-root user
USER bxs

# Set working directory to API
WORKDIR /app/DevAge/packages/api

# Expose port (Cloud Run uses PORT env var, defaults to 8080)
EXPOSE 8080

# Health check (optional, for local Docker usage)
# Cloud Run manages health checks via HTTP endpoint
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD node -e "require('http').get('http://localhost:8080/health', (res) => { process.exit(res.statusCode === 200 ? 0 : 1); });"

# Start BXS API server
CMD ["node", "dist/server.js"]
