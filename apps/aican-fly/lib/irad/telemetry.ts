/**
 * OpenTelemetry Configuration for iRAD Commerce Evolution
 * Provides distributed tracing with correlation IDs
 */

import { trace, context, propagation, SpanStatusCode, SpanKind } from '@opentelemetry/api';
import { NodeSDK } from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { JaegerExporter } from '@opentelemetry/exporter-jaeger';
import { v4 as uuidv4 } from 'uuid';

// Initialize OpenTelemetry SDK
const sdk = new NodeSDK({
  traceExporter: new JaegerExporter({
    endpoint: process.env.JAEGER_ENDPOINT || 'http://localhost:14268/api/traces',
  }),
  instrumentations: [getNodeAutoInstrumentations()],
});

// Initialize telemetry (call this once at app startup)
export const initializeTelemetry = () => {
  if (process.env.NODE_ENV !== 'test') {
    sdk.start();
    console.log('OpenTelemetry initialized successfully');
  }
};

// Get tracer instance
const tracer = trace.getTracer('aican-fly', '1.0.0');

/**
 * Creates a new span with correlation ID
 */
export const createSpan = (
  name: string,
  correlationId?: string,
  spanKind: SpanKind = SpanKind.INTERNAL
) => {
  const cId = correlationId || uuidv4();
  
  return tracer.startSpan(name, {
    kind: spanKind,
    attributes: {
      'correlation.id': cId,
      'service.name': 'aican-fly',
      'service.version': '1.0.0',
    },
  });
};

/**
 * Creates a child span within a context
 */
export const createChildSpan = (
  name: string,
  parentSpan: any,
  attributes: Record<string, string | number> = {}
) => {
  return tracer.startSpan(name, {
    kind: SpanKind.INTERNAL,
    attributes: {
      'correlation.id': parentSpan.getAttributes()['correlation.id'],
      ...attributes,
    },
  }, trace.setSpan(context.active(), parentSpan));
};

/**
 * Wraps an async function with telemetry
 */
export const withTelemetry = <T extends any[], R>(
  name: string,
  fn: (...args: T) => Promise<R>,
  spanKind: SpanKind = SpanKind.INTERNAL
) => {
  return async (...args: T): Promise<R> => {
    const span = createSpan(name, undefined, spanKind);
    
    try {
      const result = await fn(...args);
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
};

/**
 * Correlation ID utilities
 */
export const correlationUtils = {
  generate: () => uuidv4(),
  fromHeaders: (headers: Record<string, string | string[] | undefined>) => {
    const correlationId = headers['x-correlation-id'];
    return Array.isArray(correlationId) ? correlationId[0] : correlationId;
  },
  toHeaders: (correlationId: string) => ({
    'x-correlation-id': correlationId,
  }),
};

/**
 * Trace context helpers
 */
export const traceContext = {
  getCurrentSpan: () => trace.getActiveSpan(),
  getCorrelationId: () => {
    const span = trace.getActiveSpan();
    return span?.getAttributes()['correlation.id'] as string;
  },
  withSpan: <T>(span: any, fn: () => T): T => {
    return context.with(trace.setSpan(context.active(), span), fn);
  },
};

export { SpanKind, SpanStatusCode };