import { NodeSDK } from '@opentelemetry/sdk-node';
import { Resource } from '@opentelemetry/resources';
import { SemanticResourceAttributes } from '@opentelemetry/semantic-conventions';
import { trace, metrics, SpanStatusCode } from '@opentelemetry/api';

// Initialize OpenTelemetry SDK
const sdk = new NodeSDK({
  resource: new Resource({
    [SemanticResourceAttributes.SERVICE_NAME]: 'taskflow-web',
    [SemanticResourceAttributes.SERVICE_VERSION]: process.env.npm_package_version || '1.0.0',
    [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: process.env.NODE_ENV || 'development',
  }),
});

// Start the SDK
if (process.env.NODE_ENV === 'production') {
  sdk.start();
}

// Get tracer and meter instances
const tracer = trace.getTracer('taskflow-web');
const meter = metrics.getMeter('taskflow-web');

// Metrics
const requestCounter = meter.createCounter('http_requests_total', {
  description: 'Total number of HTTP requests',
});

const requestDuration = meter.createHistogram('http_request_duration_ms', {
  description: 'HTTP request duration in milliseconds',
});

const taskOperationsCounter = meter.createCounter('task_operations_total', {
  description: 'Total number of task operations',
});

const projectOperationsCounter = meter.createCounter('project_operations_total', {
  description: 'Total number of project operations',
});

// Helper functions for tracing
export const withTracing = async <T>(
  operationName: string,
  operation: () => Promise<T>,
  attributes?: Record<string, string | number | boolean>
): Promise<T> => {
  const span = tracer.startSpan(operationName, {
    attributes,
  });

  try {
    const result = await operation();
    span.setStatus({ code: SpanStatusCode.OK });
    return result;
  } catch (error) {
    span.setStatus({
      code: SpanStatusCode.ERROR,
      message: error instanceof Error ? error.message : 'Unknown error',
    });
    span.recordException(error instanceof Error ? error : new Error(String(error)));
    throw error;
  } finally {
    span.end();
  }
};

// HTTP request tracking
export const trackHttpRequest = (method: string, path: string, statusCode: number, duration: number) => {
  requestCounter.add(1, {
    method,
    path,
    status_code: statusCode.toString(),
  });

  requestDuration.record(duration, {
    method,
    path,
    status_code: statusCode.toString(),
  });
};

// Business metrics tracking
export const trackTaskOperation = (operation: 'create' | 'update' | 'delete' | 'read', status: 'success' | 'error') => {
  taskOperationsCounter.add(1, {
    operation,
    status,
  });
};

export const trackProjectOperation = (operation: 'create' | 'update' | 'delete' | 'read', status: 'success' | 'error') => {
  projectOperationsCounter.add(1, {
    operation,
    status,
  });
};

// Health check metrics
const healthCheckGauge = meter.createUpDownCounter('health_check_status', {
  description: 'Health check status (1 = healthy, 0 = unhealthy)',
});

export const recordHealthCheck = (component: string, isHealthy: boolean) => {
  healthCheckGauge.add(isHealthy ? 1 : 0, {
    component,
  });
};

// Export tracer and meter for direct usage
export { tracer, meter };