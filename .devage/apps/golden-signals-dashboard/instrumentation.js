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
