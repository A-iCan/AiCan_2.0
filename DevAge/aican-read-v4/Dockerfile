# Production Dockerfile for AiCan Read (Next.js 14)
# Multi-stage build following Vercel, Google, and Meta best practices
# References:
# - https://nextjs.org/docs/app/building-your-application/deploying
# - https://cloud.google.com/blog/products/containers-kubernetes/7-best-practices-for-building-containers
# - Meta's Buck2 build philosophy: hermetic, reproducible builds

# --- Stage 1: Dependencies ---
# Install dependencies in a separate stage to leverage Docker layer caching
FROM node:20-alpine AS deps

# Install libc6-compat for Alpine compatibility with Next.js
RUN apk add --no-cache libc6-compat

WORKDIR /app

# Copy dependency files only (maximizes cache hit rate)
COPY package.json package-lock.json* ./

# Use npm ci for reproducible builds (Meta's hermeticity principle)
RUN npm ci

# --- Stage 2: Builder ---
# Build the Next.js application with all dependencies
FROM node:20-alpine AS builder

WORKDIR /app

# Copy installed dependencies from deps stage
COPY --from=deps /app/node_modules ./node_modules

# Copy application source code
COPY . .

# Set production environment for optimal build
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# Build Next.js with standalone output (Vercel best practice)
# This creates a minimal .next/standalone folder
RUN npm run build

# --- Stage 3: Runner (Production) ---
# Minimal production image following Google's distroless philosophy
FROM node:20-alpine AS runner

WORKDIR /app

# Set production environment variables
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV PORT=3000

# Create non-root user for security (Google Cloud Run best practice)
RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

# Copy Next.js standalone output (minimal runtime)
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

# Switch to non-root user
USER nextjs

# Expose port (Cloud Run uses PORT env var)
EXPOSE 3000

# Health check endpoint for Cloud Run
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD node -e "require('http').get('http://localhost:3000/api/health', (r) => {process.exit(r.statusCode === 200 ? 0 : 1)})" || exit 1

# Run standalone Next.js server
CMD ["node", "server.js"]
