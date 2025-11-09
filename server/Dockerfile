# Multi-stage build for Cloud Run
FROM node:20-slim AS builder

WORKDIR /app

# Copy package files
COPY server/package.json server/tsconfig.json ./
COPY packages/bsx-engine/package.json ../packages/bsx-engine/

# Install dependencies
RUN npm install --legacy-peer-deps

# Copy source
COPY server/src ./src
COPY packages/bsx-engine/src ../packages/bsx-engine/src

# Build TypeScript
RUN npm run build

# Production stage
FROM node:20-slim

WORKDIR /app

# Copy package files
COPY server/package.json ./

# Install production dependencies only
RUN npm install --production --legacy-peer-deps

# Copy built files
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/node_modules/@google ./node_modules/@google

# Set environment
ENV NODE_ENV=production
ENV PORT=8080

# Expose port
EXPOSE 8080

# Start server
CMD ["node", "dist/server/src/simulate.js"]
