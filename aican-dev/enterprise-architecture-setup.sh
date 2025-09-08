#!/usr/bin/env bash
set -euo pipefail

echo "🚀 Initializing AiCan Fly Enterprise Architecture..."

# 1. Create microservices directory structure
mkdir -p services/{api-gateway,ui,search,booking,ai-gateway}
mkdir -p apps/aican-fly-ui

# 2. API Gateway Configuration (NGINX)
cat << 'NGINX' > services/api-gateway/nginx.conf
upstream ui_service {
    server ui:3000;
}

upstream search_service {
    server search:3000;
}

upstream booking_service {
    server booking:3000;
}

upstream ai_gateway_service {
    server ai-gateway:3000;
}

server {
    listen 3000;
    server_name localhost;

    # Health check endpoint
    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }

    # UI Service routing
    location /ui/ {
        proxy_pass http://ui_service/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Search Service routing
    location /api/search/ {
        proxy_pass http://search_service/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeout settings for external API calls
        proxy_connect_timeout 30s;
        proxy_send_timeout 30s;
        proxy_read_timeout 30s;
    }

    # Booking Service routing
    location /api/booking/ {
        proxy_pass http://booking_service/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # AI Gateway routing
    location /api/ai/ {
        proxy_pass http://ai_gateway_service/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_Set_header X-Forwarded-Proto $scheme;

        # Extended timeout for AI processing
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=100r/m;
    limit_req zone=api burst=20 nodelay;
}
NGINX

# 3. API Gateway Dockerfile
cat << 'DOCKERFILE' > services/api-gateway/Dockerfile
FROM nginx:alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf

RUN apk add --no-cache curl

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:3000/health || exit 1

EXPOSE 3000

CMD ["nginx", "-g", "daemon off;"]
DOCKERFILE

# 4. Resilient AI Client for AI Gateway
mkdir -p services/ai-gateway/utils
cat << 'JS' > services/ai-gateway/utils/resilientClient.js
const circuitBreaker = require('opossum');

class ResilientAIClient {
  constructor(options = {}) {
    this.options = {
      timeout: 30000,
      errorThresholdPercentage: 50,
      resetTimeout: 60000,
      retries: 3,
      ...options
    };

    this.breaker = circuitBreaker(this.makeRequest.bind(this), {
      timeout: this.options.timeout,
      errorThresholdPercentage: this.options.errorThresholdPercentage,
      resetTimeout: this.options.resetTimeout
    });
  }

  async makeRequest(url, data) {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });

    if (!response.ok) {
      throw new Error(\`API request failed: \${response.status}\`);
    }

    return response.json();
  }

  async callWithRetry(url, data) {
    let attempt = 0;

    while (attempt <= this.options.retries) {
      try {
        return await this.breaker.fire(url, data);
      } catch (error) {
        if (attempt === this.options.retries) throw error;

        const delay = Math.pow(2, attempt) * 1000;
        await new Promise(resolve => setTimeout(resolve, delay));
        attempt++;
      }
    }
  }
}

module.exports = ResilientAIClient;
JS

# 5. Flight Search Service Controller
mkdir -p services/search/controllers
cat << 'JS' > services/search/controllers/flightController.js
class FlightController {
  constructor() {
    this.searchService = require('../services/FlightSearchService');
  }

  async searchFlights(req, res) {
    try {
      const { from, to, date, mode, arriveBy, departAfter } = req.body;

      const searchParams = {
        from,
        to,
        date,
        mode,
        ...(mode === 'arrival' && { arriveBy }),
        ...(mode === 'departure' && { departAfter })
      };

      const flights = await this.searchService.search(searchParams);

      res.json({
        success: true,
        flights,
        searchParams,
        timestamp: new Date().toISOString()
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: error.message,
        timestamp: new Date().toISOString()
      });
    }
  }
}

module.exports = FlightController;
JS

# 6. Docker Compose for local orchestration
cat << 'YAML' > docker-compose.yml
version: '3.8'

networks:
  aican-network:
    driver: bridge

volumes:
  postgres_data:
  redis_data:

services:
  api-gateway:
    build: ./services/api-gateway
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=development
    networks:
      - aican-network
    depends_on:
      - ui
      - search
      - booking
      - ai-gateway
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  ui:
    build: ./services/ui
    ports:
      - "3001:3000"
    environment:
      - NODE_ENV=development
      - API_URL=http://api-gateway:3000
    networks:
      - aican-network
    volumes:
      - ./services/ui:/app
      - /app/node_modules

  search:
    build: ./services/search
    ports:
      - "3002:3000"
    environment:
      - NODE_ENV=development
      - REDIS_URL=redis://redis:6379
    networks:
      - aican-network
    depends_on:
      - redis

  booking:
    build: ./services/booking
    ports:
      - "3003:3000"
    environment:
      - NODE_ENV=development
      - STRIPE_SECRET_KEY=${STRIPE_SECRET_KEY:-sk_test_123}
      - DATABASE_URL=postgresql://postgres:password@postgres:5432/aicanfly
    networks:
      - aican-network
    depends_on:
      - postgres

  ai-gateway:
    build: ./services/ai-gateway
    ports:
      - "3004:3000"
    environment:
      - NODE_ENV=development
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
    networks:
      - aican-network

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    networks:
      - aican-network
    command: redis-server --appendonly yes

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=aicanfly
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - aican-network
YAML

# 7. Multi-stage Dockerfile template for Node.js services
for service in ui search booking ai-gateway; do
  cat << 'DOCKERFILE' > services/$service/Dockerfile
# Build Stage
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .

# Production Stage
FROM node:18-alpine
WORKDIR /app
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app .

RUN addgroup -g 1001 -S nodejs && \
    adduser -S nextjs -u 1001

USER nextjs

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:3000/health || exit 1

EXPOSE 3000

CMD ["npm", "start"]
DOCKERFILE
done

echo "✅ Enterprise architecture scaffolded successfully!"
echo
echo "📦 Components Created:"
echo "  • API Gateway with NGINX routing and rate limiting"
echo "  • Microservices structure (UI, Search, Booking, AI Gateway)"
echo "  • Docker Compose orchestration with health checks"
echo "  • Resilient AI client with circuit breaker patterns"
echo "  • Multi-stage Dockerfiles for all services"
echo "  • PostgreSQL and Redis data stores"
echo
echo "🚀 Next Steps:"
echo "  1. Add environment variables: cp .env.example .env"
echo "  2. Start services: docker-compose up -d"
echo "  3. Run health checks: curl http://localhost:3000/health"
echo "  4. Begin Jamstack UI development"
echo
