# Multi-stage build for Cloud Run (source-based deployment)
FROM node:20-slim AS builder

WORKDIR /app

# Copy package files
COPY package.json tsconfig.json ./

# Install dependencies
RUN npm install --legacy-peer-deps

# Copy source
COPY src ./src

# Build TypeScript
RUN npm run build

# Production stage
FROM node:20-slim

WORKDIR /app

# Copy package files
COPY package.json ./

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
CMD ["node", "dist/src/simulate.js"]
