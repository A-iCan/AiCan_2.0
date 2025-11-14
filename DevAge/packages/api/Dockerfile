FROM node:22-alpine AS builder

WORKDIR /app

# Copy workspace root
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./

# Copy packages
COPY packages/engine ./packages/engine
COPY packages/api ./packages/api

# Install pnpm
RUN npm install -g pnpm@10

# Install dependencies
RUN pnpm install --frozen-lockfile

# Build engine first (dependency)
WORKDIR /app/packages/engine
RUN pnpm run test

# Build API
WORKDIR /app/packages/api
RUN pnpm run build

# Production stage
FROM node:22-alpine

WORKDIR /app

# Copy built artifacts
COPY --from=builder /app/packages/api/dist ./dist
COPY --from=builder /app/packages/api/package.json ./
COPY --from=builder /app/packages/engine/src ./node_modules/@bxz/engine/src

# Install production dependencies only
RUN npm install -g pnpm@10 && \
    pnpm install --prod --frozen-lockfile

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD node -e "require('http').get('http://localhost:8080/healthz', (r) => { process.exit(r.statusCode === 200 ? 0 : 1); });"

# Run
CMD ["node", "dist/server.js"]
