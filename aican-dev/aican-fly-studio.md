# AiCan Fly – Google AI Studio Ultra Prototype

## Executive Summary

AiCan Fly is an enterprise-grade flight search platform implementing dual-mode search (departure/arrival time), virtual interlining, and AI-powered booking optimization. Built with microservices architecture following Google/AWS/Microsoft best practices.

## Project Architecture Overview

### Microservices Components
- **UI Service**: Jamstack frontend (Next.js + React + Tailwind)
- **AI Gateway**: LLM orchestration, prompt handling, and intelligent routing
- **Flight Search**: API aggregation with arrival-time logic and virtual interlining
- **Booking Service**: Transaction handling, validation, and payment processing
- **API Gateway**: Unified entry point with routing, security, and load balancing

### Enterprise Observability Stack
- **Netdata**: Real-time system health with ML anomaly detection
- **Prometheus**: Metrics collection from all services
- **Grafana**: SRE dashboards with custom visualizations
- **Loki + Promtail**: Centralized log aggregation

## Prompt Templates for AI Studio

### UI Generation Prompts
```
"Convert this AiCan Fly project outline into a React + Tailwind UI prototype with:
- Header navigation with logo and search toggle
- Hero section with dual-mode flight search (departure/arrival)
- Results grid showing flight cards with pricing
- Booking flow with payment integration"
```

### API Documentation Generation
```
"Generate comprehensive API documentation for AiCan Fly Flight Search service including:
- RESTful endpoints for search, booking, and payment
- Request/response payloads with TypeScript interfaces
- Error handling patterns and status codes
- Rate limiting and authentication requirements"
```

### Architecture Diagram Generation
```
"Create a system architecture diagram for AiCan Fly showing:
- Microservices (UI, AI Gateway, Search, Booking)
- API Gateway routing
- Data flow between services
- External integrations (Stripe, flight APIs)
- Observability stack (Prometheus, Grafana, Loki)"
```

## Code Snippets for Studio Import

### Homepage Component (React)
```jsx
import React, { useState } from 'react';

export default function FlyHome() {
  const [searchMode, setSearchMode] = useState('departure');

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-6">
          <h1 className="text-2xl font-bold text-gray-900">AiCan Fly</h1>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 py-12">
        <div className="text-center mb-12">
          <h2 className="text-4xl font-bold text-gray-900 mb-4">
            Arrival-Time Flight Search
          </h2>
          <p className="text-xl text-gray-600">
            Find flights that arrive when you need them
          </p>
        </div>

        <div className="bg-white rounded-xl shadow-lg p-8">
          <div className="flex justify-center mb-6">
            <div className="inline-flex rounded-lg border border-gray-200">
              <button
                className={`px-6 py-2 rounded-l-lg ${searchMode === 'departure'
                  ? 'bg-blue-600 text-white'
                  : 'bg-white text-gray-700'}`}
                onClick={() => setSearchMode('departure')}
              >
                Depart At
              </button>
              <button
                className={`px-6 py-2 rounded-r-lg ${searchMode === 'arrival'
                  ? 'bg-blue-600 text-white'
                  : 'bg-white text-gray-700'}`}
                onClick={() => setSearchMode('arrival')}
              >
                Arrive By
              </button>
            </div>
          </div>

          <form className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <input
              type="text"
              placeholder="From"
              className="p-3 border border-gray-300 rounded-lg"
            />
            <input
              type="text"
              placeholder="To"
              className="p-3 border border-gray-300 rounded-lg"
            />
            <input
              type="date"
              className="p-3 border border-gray-300 rounded-lg"
            />
            <button
              type="submit"
              className="bg-blue-600 text-white p-3 rounded-lg font-semibold hover:bg-blue-700"
            >
              Search Flights
            </button>
          </form>
        </div>
      </main>
    </div>
  );
}
```

### API Gateway Configuration
```javascript
// services/api-gateway/routes.js
const express = require('express');
const { createProxyMiddleware } = require('http-proxy-middleware');
const router = express.Router();

// Service routing with health checks
router.use('/ui', createProxyMiddleware({
  target: 'http://ui:3000',
  changeOrigin: true,
  pathRewrite: { '^/ui': '' }
}));

router.use('/search', createProxyMiddleware({
  target: 'http://search:3000',
  changeOrigin: true,
  pathRewrite: { '^/search': '' }
}));

router.use('/booking', createProxyMiddleware({
  target: 'http://booking:3000',
  changeOrigin: true,
  pathRewrite: { '^/booking': '' }
}));

router.use('/ai', createProxyMiddleware({
  target: 'http://ai-gateway:3000',
  changeOrigin: true,
  pathRewrite: { '^/ai': '' }
}));

module.exports = router;
```

### Resilient AI Client
```javascript
// services/ai-gateway/utils/resilientClient.js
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
      throw new Error(`API request failed: ${response.status}`);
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
```

### Flight Search Service
```javascript
// services/search/controllers/flightController.js
const FlightSearchService = require('../services/FlightSearchService');

class FlightController {
  constructor() {
    this.searchService = new FlightSearchService();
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
```

## System Architecture Diagram (Mermaid)

```mermaid
graph TB
    Client[Client/Browser] --> Gateway[API Gateway :3000]

    Gateway --> UI[UI Service<br/>Next.js + React]
    Gateway --> Search[Flight Search Service<br/>API Aggregation]
    Gateway --> Booking[Booking Service<br/>Payment Processing]
    Gateway --> AI[AI Gateway<br/>LLM Orchestration]

    Search --> FlightAPIs[External Flight APIs<br/>Amadeus, Duffel, Skyscanner]
    Booking --> Stripe[Stripe Payment API]
    AI --> LLMs[LLM Providers<br/>OpenAI, Anthropic, Google]

    subgraph Observability
        Prometheus[Prometheus<br/>Metrics Collection]
        Grafana[Grafana<br/>Dashboards]
        Loki[Loki<br/>Log Aggregation]
        Netdata[Netdata<br/>System Health]
    end

    Gateway -.-> Prometheus
    UI -.-> Prometheus
    Search -.-> Prometheus
    Booking -.-> Prometheus
    AI -.-> Prometheus
```

## Enterprise Features

### Microservices Best Practices
- Domain-Driven Design (DDD) service boundaries
- Independent data stores per service
- Circuit breaker patterns for resilience
- Exponential backoff for external API calls
- Health checks and observability

### Security & Compliance
- API Gateway authentication and authorization
- Rate limiting and request validation
- Encryption in transit and at rest
- PCI DSS compliance for payment processing
- GDPR compliance for user data

### Performance & Scalability
- CDN-first Jamstack frontend deployment
- Horizontal scaling with container orchestration
- Caching strategies at multiple layers
- Database optimization and indexing
- Asynchronous processing for heavy operations

## Deployment Configuration

### Docker Compose (Local Development)
```yaml
version: '3.8'

networks:
  aican-network:
    driver: bridge

services:
  api-gateway:
    build: ./services/api-gateway
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=development
    networks:
      - aican-network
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
    depends_on:
      - api-gateway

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
      - STRIPE_SECRET_KEY=${STRIPE_SECRET_KEY}
      - DATABASE_URL=${DATABASE_URL}
    networks:
      - aican-network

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
    networks:
      - aican-network

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=aicanfly
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - aican-network

volumes:
  postgres_data:
```

## Testing Strategy

### Unit Testing
- Jest for JavaScript/TypeScript components
- React Testing Library for UI components
- Service-level unit tests with mocks
- Coverage targets: >80% for critical paths

### Integration Testing
- API endpoint testing with supertest
- Database integration tests
- External API mocking and contract testing
- End-to-end service communication tests

### Performance Testing
- Load testing with Artillery or k6
- Database query performance profiling
- API response time monitoring
- Frontend Core Web Vitals tracking

## Deployment Notes

### Development Setup
```bash
# Clone and setup
git clone <repo-url>
cd aican-fly
npm run setup

# Start services
docker-compose up -d

# Run tests
npm run test:all
```

### Production Deployment
- Kubernetes manifests for container orchestration
- CI/CD pipeline with GitHub Actions
- Blue-green deployment strategy
- Monitoring and alerting with Prometheus/Grafana
- Log aggregation with Loki and centralized error tracking

### Performance Benchmarks
- Frontend: <2s First Contentful Paint
- API Response: <500ms for flight search
- Database Queries: <100ms for booking operations
- Uptime Target: 99.9% availability

## AI Studio Integration Points

### Canvas Import Ready
- All code snippets formatted for direct import
- Architecture diagrams in Mermaid format
- Comprehensive documentation structure
- Modular components for easy customization

### Prompt Optimization
- Clear section headers for AI context
- Code examples with explanatory comments
- Structured data for easy parsing
- Enterprise patterns clearly documented

This consolidated document serves as the complete blueprint for AiCan Fly, ready for import into Google AI Studio for rapid prototyping and iterative development.
