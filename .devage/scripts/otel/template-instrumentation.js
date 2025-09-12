// OpenTelemetry instrumentation template for generated applications
// Auto-instruments HTTP, Express, Next.js, and other common libraries

import { NodeSDK } from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { Resource } from '@opentelemetry/resources';
import { SemanticResourceAttributes } from '@opentelemetry/semantic-conventions';

// Environment-based configuration
const SERVICE_NAME = process.env.OTEL_SERVICE_NAME || '{{APP_NAME}}';
const SERVICE_VERSION = process.env.OTEL_SERVICE_VERSION || '1.0.0';
const ENVIRONMENT = process.env.NODE_ENV || 'development';

// Configure resource
const resource = Resource.default().merge(
  new Resource({
    [SemanticResourceAttributes.SERVICE_NAME]: SERVICE_NAME,
    [SemanticResourceAttributes.SERVICE_VERSION]: SERVICE_VERSION,
    [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: ENVIRONMENT,
  })
);

// Console-only exporter for development (production should use OTLP)
const ConsoleSpanExporter = (await import('@opentelemetry/sdk-trace-node')).ConsoleSpanExporter;

// Initialize the SDK with minimal configuration
const sdk = new NodeSDK({
  resource: resource,
  traceExporter: new ConsoleSpanExporter(),
  instrumentations: [
    getNodeAutoInstrumentations({
      // Ignore health check endpoints to reduce noise
      '@opentelemetry/instrumentation-http': {
        ignoreIncomingRequestHook: (req) => {
          return req.url?.includes('/api/sre/') || req.url === '/metrics';
        }
      }
    })
  ]
});

// Graceful shutdown
process.on('SIGTERM', async () => {
  await sdk.shutdown();
  process.exit(0);
});

try {
  sdk.start();
  console.log(`[OTEL] OpenTelemetry initialized for ${SERVICE_NAME}`);
} catch (error) {
  console.error('[OTEL] Failed to initialize:', error);
}

export default sdk;