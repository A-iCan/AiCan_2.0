#!/bin/bash
# ADSM Week 1: Serverless Observability Setup for Vercel
# Deploys OpenTelemetry instrumentation + Golden Signals monitoring
# Author: CC (Claude Code)
# SOP: v22 - ADSM Implementation

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}  ADSM Week 1: Serverless Observability (Vercel Native)   ${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo ""

# Determine target projects
PROJECTS=(
    "/Users/nguythe/DevAge/projects/AiCan_2.0"
    "/Users/nguythe/DevAge/projects/AiCan_Read"
    "/Users/nguythe/DevAge/serverless"
)

# Phase 1: Install OpenTelemetry packages
echo -e "${YELLOW}Phase 1: Install OpenTelemetry instrumentation${NC}"
echo ""

for PROJECT in "${PROJECTS[@]}"; do
    if [ ! -d "$PROJECT" ]; then
        echo -e "${YELLOW}⚠️  Skipping $PROJECT (not found)${NC}"
        continue
    fi

    echo "Installing OTEL packages in $PROJECT..."
    cd "$PROJECT"

    # Check if package.json exists
    if [ ! -f "package.json" ]; then
        echo -e "${YELLOW}  ⚠️  No package.json found${NC}"
        continue
    fi

    # Install OpenTelemetry core + instrumentations
    npm install --save \
        @opentelemetry/api \
        @opentelemetry/sdk-node \
        @opentelemetry/auto-instrumentations-node \
        @opentelemetry/sdk-trace-node \
        @opentelemetry/sdk-metrics-node \
        @opentelemetry/exporter-trace-otlp-http \
        @opentelemetry/exporter-metrics-otlp-http \
        @opentelemetry/resources \
        @opentelemetry/semantic-conventions \
        2>&1 | tail -5

    echo -e "${GREEN}  ✅ OTEL packages installed${NC}"
done

echo ""

# Phase 2: Create instrumentation files
echo -e "${YELLOW}Phase 2: Create OTEL instrumentation entry point${NC}"
echo ""

cat > /tmp/vercel-otel-init.js << 'OTEL_INIT'
/**
 * OpenTelemetry Initialization (auto-instrumentation)
 * Attach to require.cache BEFORE importing application code
 */

const { NodeSDK } = require('@opentelemetry/sdk-node');
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-http');
const { OTLPMetricExporter } = require('@opentelemetry/exporter-metrics-otlp-http');
const { PeriodicExportingMetricReader } = require('@opentelemetry/sdk-metrics-node');
const { Resource } = require('@opentelemetry/resources');
const { SemanticResourceAttributes } = require('@opentelemetry/semantic-conventions');

// Environment setup (from Vercel env vars)
const OTEL_EXPORTER_OTLP_ENDPOINT = process.env.OTEL_EXPORTER_OTLP_ENDPOINT || 'http://localhost:4318';
const SERVICE_NAME = process.env.OTEL_SERVICE_NAME || 'aican-service';
const ENVIRONMENT = process.env.VERCEL_ENV || process.env.NODE_ENV || 'development';

// Resource attributes (Vercel metadata)
const resource = Resource.default().merge(
  new Resource({
    [SemanticResourceAttributes.SERVICE_NAME]: SERVICE_NAME,
    [SemanticResourceAttributes.SERVICE_VERSION]: process.env.VERCEL_GIT_COMMIT_SHA || 'unknown',
    [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: ENVIRONMENT,
    'service.namespace': 'aican-dev',
    'vercel.deployment': process.env.VERCEL_DEPLOYMENT_ID || 'local',
  })
);

const sdk = new NodeSDK({
  resource: resource,
  traceExporter: new OTLPTraceExporter({
    url: `${OTEL_EXPORTER_OTLP_ENDPOINT}/v1/traces`,
    headers: {
      'Authorization': process.env.OTEL_EXPORTER_AUTH_HEADER || '',
    },
  }),
  metricReader: new PeriodicExportingMetricReader({
    exporter: new OTLPMetricExporter({
      url: `${OTEL_EXPORTER_OTLP_ENDPOINT}/v1/metrics`,
      headers: {
        'Authorization': process.env.OTEL_EXPORTER_AUTH_HEADER || '',
      },
    }),
  }),
  instrumentations: [getNodeAutoInstrumentations()],
});

sdk.start();

process.on('SIGTERM', () => {
  sdk
    .shutdown()
    .then(() => console.log('OTEL SDK shut down successfully'))
    .catch((err) => console.error('Error shutting down OTEL SDK', err))
    .finally(() => process.exit(0));
});

module.exports = sdk;
OTEL_INIT

echo -e "${GREEN}  ✅ Created /tmp/vercel-otel-init.js${NC}"

echo ""

# Phase 3: Create Golden Signals collector
echo -e "${YELLOW}Phase 3: Create Golden Signals metrics collector${NC}"
echo ""

cat > /tmp/golden-signals.js << 'GOLDEN_SIGNALS'
/**
 * Golden Signals Metrics Collector
 * Implements SLI/SLO monitoring: latency, error_rate, throughput, saturation
 */

const { metrics } = require('@opentelemetry/api');
const { MeterProvider, PeriodicExportingMetricReader } = require('@opentelemetry/sdk-metrics-node');

class GoldenSignalsCollector {
  constructor() {
    this.meter = metrics.getMeter('aican-golden-signals');
    this.counters = {};
    this.gauges = {};
    this.histograms = {};
    this.init();
  }

  init() {
    // Latency histogram (in milliseconds)
    this.histograms.latency = this.meter.createHistogram('aican.request.latency_ms', {
      description: 'Request latency in milliseconds (p50, p95, p99)',
      unit: 'ms',
    });

    // Error rate counter (incremental)
    this.counters.errors = this.meter.createCounter('aican.errors.total', {
      description: 'Total errors',
    });

    // Throughput counter (requests per minute)
    this.counters.requests = this.meter.createCounter('aican.requests.total', {
      description: 'Total requests processed',
    });

    // Saturation gauge (CPU, memory, connections)
    this.gauges.cpuUsage = this.meter.createObservableGauge('aican.cpu.percent', {
      description: 'CPU usage percentage',
    });

    this.gauges.memoryUsage = this.meter.createObservableGauge('aican.memory.percent', {
      description: 'Memory usage percentage',
    });

    // Register observable callbacks
    this.meter.addBatchObservableCallback((batchObservableCallback) => {
      const usage = process.memoryUsage();
      const cpuUsage = process.cpuUsage();

      batchObservableCallback.observe(
        this.gauges.cpuUsage,
        Math.min(100, (cpuUsage.user / 1000000) * 100)
      );

      batchObservableCallback.observe(
        this.gauges.memoryUsage,
        Math.min(100, (usage.heapUsed / usage.heapTotal) * 100)
      );
    });
  }

  // Record request metrics
  recordRequest(method, path, statusCode, latencyMs) {
    const attributes = {
      'http.method': method,
      'http.route': path,
      'http.status_code': statusCode,
    };

    // Record latency
    this.histograms.latency.record(latencyMs, attributes);

    // Record request count
    this.counters.requests.add(1, attributes);

    // Record error if applicable
    if (statusCode >= 400) {
      this.counters.errors.add(1, { ...attributes, error_type: statusCode >= 500 ? '5xx' : '4xx' });
    }
  }

  // Get current golden signals snapshot
  getSnapshot() {
    const usage = process.memoryUsage();
    const cpuUsage = process.cpuUsage();

    return {
      timestamp: new Date().toISOString(),
      cpu_percent: Math.min(100, (cpuUsage.user / 1000000) * 100),
      memory_percent: Math.min(100, (usage.heapUsed / usage.heapTotal) * 100),
      memory_mb: {
        heap_used: Math.round(usage.heapUsed / 1024 / 1024),
        heap_total: Math.round(usage.heapTotal / 1024 / 1024),
        external: Math.round(usage.external / 1024 / 1024),
      },
    };
  }
}

module.exports = GoldenSignalsCollector;
GOLDEN_SIGNALS

echo -e "${GREEN}  ✅ Created /tmp/golden-signals.js${NC}"

echo ""

# Phase 4: Create Vercel Environment Variables template
echo -e "${YELLOW}Phase 4: Create Vercel environment variables template${NC}"
echo ""

cat > /tmp/.env.vercel.example << 'ENV_EXAMPLE'
# OpenTelemetry Configuration (Week 1: Discovery & Setup)
OTEL_EXPORTER_OTLP_ENDPOINT=https://api.honeycomb.io  # or Cloud Trace, Datadog, etc.
OTEL_EXPORTER_AUTH_HEADER=Bearer YOUR_API_KEY
OTEL_SERVICE_NAME=aican-dev
OTEL_ENABLED=true

# Golden Signals SLO Budgets (from ADSM framework)
LATENCY_P95_MS_BUDGET=500
ERROR_RATE_PCT_BUDGET=0.5
THROUGHPUT_MIN_PER_HOUR=100
SATURATION_CPU_PCT_MAX=70

# Vercel auto-set
VERCEL=1
VERCEL_ENV=production
VERCEL_DEPLOYMENT_ID=prod1
VERCEL_GIT_COMMIT_SHA=abc123
ENV_EXAMPLE

echo -e "${GREEN}  ✅ Created /tmp/.env.vercel.example${NC}"

echo ""

# Phase 5: Summary and next steps
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}  Week 1 Observability Setup COMPLETE                    ${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo ""

echo -e "${GREEN}✅ Created:${NC}"
echo "   • /tmp/vercel-otel-init.js - OpenTelemetry initialization"
echo "   • /tmp/golden-signals.js - Golden Signals metrics collector"
echo "   • /tmp/.env.vercel.example - Environment variables template"
echo ""

echo -e "${YELLOW}Next Steps (Hour 4 - Rapid Hypothesis Testing):${NC}"
echo "1. Choose OTEL backend (Honeycomb, Cloud Trace, Datadog, or local)"
echo "2. Configure OTEL_EXPORTER_OTLP_ENDPOINT in Vercel Settings"
echo "3. Integrate vercel-otel-init.js into app entry points"
echo "4. Deploy 5 initial hypotheses with metrics collection"
echo "5. Monitor Golden Signals (latency, error_rate, throughput, saturation)"
echo ""

echo -e "${YELLOW}ADSM Success Criteria:${NC}"
echo "   Hour 4:  First 5 hypotheses + tested (50% win target)"
echo "   Hour 24: Canary automation + 2nd round of tests"
echo "   Hour 72: DRS model + assisted automation"
echo "   Hour 96: Revenue signal from rapid iteration"
echo ""

echo -e "${GREEN}💪 Infrastructure ready. Ready to generate + test hypotheses.${NC}"
echo ""
