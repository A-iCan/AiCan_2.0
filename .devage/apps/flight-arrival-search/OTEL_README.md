# OpenTelemetry Instrumentation

This application is instrumented with OpenTelemetry for comprehensive observability.

## Features

- **Automatic Instrumentation**: HTTP, Express, and Node.js core modules
- **Distributed Tracing**: Full request lifecycle tracking
- **Metrics Collection**: Prometheus-compatible metrics
- **Environment-aware Configuration**: Development, staging, and production configs
- **Golden Signals**: Latency, traffic, errors, and saturation metrics

## Quick Start

### Development
```bash
npm run dev:otel
```

### Production  
```bash
NODE_ENV=production npm run start:otel
```

### Health Check
```bash
npm run otel:check
```

## Configuration

OpenTelemetry is configured via environment variables:

- `OTEL_SERVICE_NAME`: Service identifier
- `OTEL_SERVICE_VERSION`: Service version
- `OTEL_EXPORTER_OTLP_ENDPOINT`: OTLP collector endpoint
- `OTEL_PROMETHEUS_PORT`: Metrics port (default: 9090)

## Endpoints

- `/metrics`: Prometheus metrics (port 9090)
- `/api/sre/live`: Liveness probe
- `/api/sre/ready`: Readiness probe  
- `/api/sre/metrics`: Custom application metrics

## Observability Backends

Compatible with:
- **Jaeger**: Distributed tracing
- **Grafana**: Metrics visualization
- **Prometheus**: Metrics collection
- **OpenTelemetry Collector**: Vendor-agnostic telemetry pipeline

## Enterprise Integration

For production deployments, configure:
1. OTLP collector endpoint
2. Authentication headers
3. Sampling rates for performance
4. Resource detection for containers

See `.env.otel.production` for example configuration.
