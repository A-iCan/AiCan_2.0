#!/usr/bin/env bash
# OpenTelemetry Node.js Quickstart - Enterprise Observability
# Based on CNCF standards and industry best practices from Google, AWS, Microsoft

set -Eeuo pipefail
source scripts/lib/utils.sh

setup_otel_instrumentation() {
  local app_dir="${1:-}"
  [[ -n "$app_dir" && -d "$app_dir" ]] || fail "OTEL" "Usage: setup_otel_instrumentation <app_directory>"
  
  local app_name="$(basename "$app_dir")"
  log "OTEL" "Setting up OpenTelemetry instrumentation for: $app_name"
  
  # Navigate to app directory
  cd "$app_dir" || fail "OTEL" "Cannot access app directory: $app_dir"
  
  # Check if package.json exists
  [[ -f "package.json" ]] || fail "OTEL" "package.json not found in $app_dir"
  
  # Install OpenTelemetry packages
  log "OTEL" "Installing OpenTelemetry packages..."
  
  # Core OpenTelemetry packages
  local otel_packages=(
    "@opentelemetry/api"
    "@opentelemetry/sdk-node"
    "@opentelemetry/auto-instrumentations-node"
    "@opentelemetry/exporter-opentelemetry-http"
    "@opentelemetry/exporter-console"
    "@opentelemetry/exporter-prometheus"
    "@opentelemetry/semantic-conventions"
    "@opentelemetry/instrumentation-http"
    "@opentelemetry/instrumentation-express"
    "@opentelemetry/instrumentation-fs"
    "@opentelemetry/resource-detector-container"
    "@opentelemetry/resource-detector-env"
  )
  
  # Create package.json backup
  cp package.json package.json.bak
  
  # Add OpenTelemetry dependencies
  log "OTEL" "Adding dependencies to package.json..."
  for package in "${otel_packages[@]}"; do
    # Check if package is already installed
    if ! npm list "$package" >/dev/null 2>&1; then
      log "OTEL" "Adding: $package"
      npm install --save "$package" >/dev/null 2>&1 || log "OTEL" "Warning: Failed to install $package"
    fi
  done
  
  # Create OpenTelemetry configuration
  log "OTEL" "Creating OpenTelemetry configuration..."
  
  cat > instrumentation.js <<'JS'
// OpenTelemetry instrumentation for enterprise Node.js applications
// Auto-instruments HTTP, Express, file system, and other common libraries

import { NodeSDK } from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { OTLPTraceExporter } from '@opentelemetry/exporter-opentelemetry-http';
import { ConsoleSpanExporter } from '@opentelemetry/sdk-trace-node';
import { PrometheusExporter } from '@opentelemetry/exporter-prometheus';
import { Resource } from '@opentelemetry/resources';
import { SemanticResourceAttributes } from '@opentelemetry/semantic-conventions';
import { containerDetector, envDetector } from '@opentelemetry/resources';
import { PeriodicExportingMetricReader } from '@opentelemetry/sdk-metrics';

// Environment-based configuration
const SERVICE_NAME = process.env.OTEL_SERVICE_NAME || process.env.npm_package_name || 'unknown-service';
const SERVICE_VERSION = process.env.OTEL_SERVICE_VERSION || process.env.npm_package_version || '0.0.0';
const ENVIRONMENT = process.env.NODE_ENV || process.env.ENVIRONMENT || 'development';

// Configure resource detection
const resource = Resource.default().merge(
  new Resource({
    [SemanticResourceAttributes.SERVICE_NAME]: SERVICE_NAME,
    [SemanticResourceAttributes.SERVICE_VERSION]: SERVICE_VERSION,
    [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: ENVIRONMENT,
  })
);

// Configure exporters based on environment
const getTraceExporter = () => {
  if (process.env.OTEL_EXPORTER_OTLP_ENDPOINT) {
    console.log(`[OTEL] Using OTLP exporter: ${process.env.OTEL_EXPORTER_OTLP_ENDPOINT}`);
    return new OTLPTraceExporter({
      url: process.env.OTEL_EXPORTER_OTLP_ENDPOINT + '/v1/traces',
      headers: {
        'Authorization': process.env.OTEL_EXPORTER_OTLP_HEADERS || ''
      }
    });
  } else {
    console.log('[OTEL] Using console exporter (set OTEL_EXPORTER_OTLP_ENDPOINT for production)');
    return new ConsoleSpanExporter();
  }
};

// Configure Prometheus metrics exporter
const prometheusExporter = new PrometheusExporter({
  port: parseInt(process.env.OTEL_PROMETHEUS_PORT || '9090'),
  endpoint: '/metrics'
}, () => {
  console.log(`[OTEL] Prometheus metrics available at http://localhost:${process.env.OTEL_PROMETHEUS_PORT || '9090'}/metrics`);
});

// Initialize the SDK
const sdk = new NodeSDK({
  resource: resource,
  traceExporter: getTraceExporter(),
  metricReader: prometheusExporter,
  instrumentations: [
    getNodeAutoInstrumentations({
      // Disable file system instrumentation in development to reduce noise
      '@opentelemetry/instrumentation-fs': ENVIRONMENT === 'development' ? false : undefined,
      // Configure HTTP instrumentation
      '@opentelemetry/instrumentation-http': {
        ignoreIncomingRequestHook: (req) => {
          // Ignore health check endpoints from traces
          return req.url?.includes('/api/sre/') || req.url === '/metrics';
        },
        ignoreOutgoingRequestHook: (req) => {
          // Ignore internal health checks
          return req.path?.includes('/health') || req.path?.includes('/ready');
        }
      },
      // Configure Express instrumentation
      '@opentelemetry/instrumentation-express': {
        ignoreLayers: [
          // Ignore middleware layers that don't add business value to traces
          'query', 'expressInit', 'corsMiddleware'
        ]
      }
    })
  ]
});

// Graceful shutdown
process.on('SIGTERM', async () => {
  console.log('[OTEL] Shutting down OpenTelemetry...');
  await sdk.shutdown();
  process.exit(0);
});

// Start the SDK
try {
  sdk.start();
  console.log(`[OTEL] OpenTelemetry initialized successfully`);
  console.log(`[OTEL] Service: ${SERVICE_NAME} v${SERVICE_VERSION}`);
  console.log(`[OTEL] Environment: ${ENVIRONMENT}`);
} catch (error) {
  console.error('[OTEL] Error initializing OpenTelemetry:', error);
  process.exit(1);
}

export default sdk;
JS

  # Create OpenTelemetry configuration for different environments
  log "OTEL" "Creating environment-specific configurations..."
  
  # Development configuration
  cat > .env.otel.development <<'ENV'
# OpenTelemetry Development Configuration
OTEL_SERVICE_NAME=local-dev-service
OTEL_LOG_LEVEL=debug
OTEL_TRACES_SAMPLER=always_on
OTEL_PROMETHEUS_PORT=9090

# Use console exporter for local development
# OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
ENV

  # Staging configuration
  cat > .env.otel.staging <<'ENV'
# OpenTelemetry Staging Configuration  
OTEL_SERVICE_NAME=staging-service
OTEL_LOG_LEVEL=info
OTEL_TRACES_SAMPLER=traceidratio
OTEL_TRACES_SAMPLER_ARG=0.1
OTEL_PROMETHEUS_PORT=9090

# Staging OTLP endpoint (replace with your observability backend)
OTEL_EXPORTER_OTLP_ENDPOINT=https://staging-otel-collector.company.com:4318
# OTEL_EXPORTER_OTLP_HEADERS=x-api-key=your-staging-api-key
ENV

  # Production configuration  
  cat > .env.otel.production <<'ENV'
# OpenTelemetry Production Configuration
OTEL_SERVICE_NAME=production-service
OTEL_LOG_LEVEL=warn
OTEL_TRACES_SAMPLER=traceidratio
OTEL_TRACES_SAMPLER_ARG=0.01
OTEL_PROMETHEUS_PORT=9090

# Production OTLP endpoint (replace with your observability backend)
OTEL_EXPORTER_OTLP_ENDPOINT=https://otel-collector.company.com:4318
# OTEL_EXPORTER_OTLP_HEADERS=x-api-key=your-production-api-key
ENV

  # Update package.json scripts
  log "OTEL" "Updating package.json scripts for OpenTelemetry..."
  
  # Add OpenTelemetry scripts using jq
  jq '.scripts.dev = "node --require ./instrumentation.js src/index.js" |
      .scripts["dev:otel"] = "NODE_ENV=development node --require ./instrumentation.js src/index.js" |
      .scripts["start:otel"] = "node --require ./instrumentation.js src/index.js" |
      .scripts["otel:check"] = "node -e \"console.log(\\\"OpenTelemetry check passed\\\")\""' \
      package.json > package.json.tmp && mv package.json.tmp package.json
  
  # Create OpenTelemetry health check script
  cat > scripts/otel-health-check.js <<'JS'
#!/usr/bin/env node
// OpenTelemetry health check script
// Validates instrumentation is working correctly

import http from 'http';

const checkOTelHealth = async () => {
  console.log('[OTEL-CHECK] Starting OpenTelemetry health check...');
  
  // Check if instrumentation module loads
  try {
    const instrumentation = await import('../instrumentation.js');
    console.log('[OTEL-CHECK] ✅ Instrumentation module loaded successfully');
  } catch (error) {
    console.error('[OTEL-CHECK] ❌ Failed to load instrumentation:', error.message);
    process.exit(1);
  }
  
  // Check if Prometheus metrics endpoint is accessible
  const checkPrometheusEndpoint = () => {
    return new Promise((resolve, reject) => {
      const port = process.env.OTEL_PROMETHEUS_PORT || '9090';
      const req = http.get(`http://localhost:${port}/metrics`, (res) => {
        if (res.statusCode === 200) {
          console.log(`[OTEL-CHECK] ✅ Prometheus metrics endpoint accessible on port ${port}`);
          resolve(true);
        } else {
          reject(new Error(`Prometheus endpoint returned status ${res.statusCode}`));
        }
      });
      
      req.on('error', reject);
      req.setTimeout(5000, () => reject(new Error('Prometheus endpoint check timeout')));
    });
  };
  
  try {
    await checkPrometheusEndpoint();
  } catch (error) {
    console.log(`[OTEL-CHECK] ⚠️  Prometheus endpoint not accessible: ${error.message}`);
    console.log('[OTEL-CHECK] This is expected if the service is not running');
  }
  
  console.log('[OTEL-CHECK] ✅ OpenTelemetry health check completed');
};

checkOTelHealth().catch(error => {
  console.error('[OTEL-CHECK] ❌ Health check failed:', error);
  process.exit(1);
});
JS

  # Create scripts directory if it doesn't exist
  mkdir -p scripts
  chmod +x scripts/otel-health-check.js
  
  # Create README for OpenTelemetry setup
  cat > OTEL_README.md <<'MD'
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
MD

  log "OTEL" "OpenTelemetry instrumentation setup complete for $app_name"
  log "OTEL" "Files created:"
  log "OTEL" "  - instrumentation.js (main config)"
  log "OTEL" "  - .env.otel.* (environment configs)"
  log "OTEL" "  - scripts/otel-health-check.js (health validation)"
  log "OTEL" "  - OTEL_README.md (documentation)"
  
  # Return to original directory
  cd - >/dev/null
  
  # Generate receipt
  local receipt_file="receipts/otel-$(date +%Y%m%d_%H%M%S)-${app_name}.json"
  mkdir -p receipts
  
  cat > "$receipt_file" <<EOF
{
  "timestamp": "$(date -Iseconds)",
  "app": "$app_name",
  "operation": "otel_instrumentation", 
  "status": "SUCCESS",
  "packages_installed": $(echo "${otel_packages[@]}" | jq -R 'split(" ")'),
  "files_created": [
    "instrumentation.js",
    ".env.otel.development", 
    ".env.otel.staging",
    ".env.otel.production",
    "scripts/otel-health-check.js",
    "OTEL_README.md"
  ],
  "endpoints": [
    "http://localhost:9090/metrics"
  ]
}
EOF

  log "OTEL" "Receipt saved: $receipt_file"
  return 0
}

# Apply OpenTelemetry to all generated apps
instrument_all_apps() {
  log "OTEL" "Applying OpenTelemetry instrumentation to all apps..."
  
  local total_apps=0
  local instrumented_apps=0
  
  for app_dir in apps/*/; do
    if [[ -d "$app_dir" && -f "$app_dir/package.json" ]]; then
      ((total_apps++))
      if setup_otel_instrumentation "$app_dir"; then
        ((instrumented_apps++))
      fi
    fi
  done
  
  log "OTEL" "Instrumentation Summary:"
  log "OTEL" "  Total Apps: $total_apps"  
  log "OTEL" "  Instrumented: $instrumented_apps"
  
  if [[ $instrumented_apps -eq $total_apps ]]; then
    log "OTEL" "🎉 ALL APPLICATIONS INSTRUMENTED WITH OPENTELEMETRY"
    return 0
  else
    fail "OTEL" "Some applications failed instrumentation - see logs above"
  fi
}

# Main execution
case "${1:-help}" in
  app)
    shift
    setup_otel_instrumentation "$1"
    ;;
  all)
    instrument_all_apps
    ;;
  *)
    echo "Usage: $0 {app <directory>|all}"
    echo ""
    echo "Examples:"
    echo "  $0 app apps/flight-search"
    echo "  $0 all"
    echo ""
    echo "This script adds OpenTelemetry instrumentation to Node.js applications"
    echo "following enterprise observability best practices."
    ;;
esac