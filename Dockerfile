FROM node:18-alpine

WORKDIR /app

# Copy service files
COPY services/ ./services/
COPY ecosystem.config.js ./
COPY package.json ./

# Cloud Run requires PORT environment variable
EXPOSE 8080
ENV PORT=8080

# Health check endpoint
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8080/health || exit 1

# Start S² Dashboard service (Cloud Run optimized)
CMD ["node", "services/s2-dashboard/server.js"]