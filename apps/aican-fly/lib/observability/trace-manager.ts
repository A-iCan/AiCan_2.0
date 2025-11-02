/**
 * Salesforce-Style Distributed Tracing Manager
 * Following Salesforce Einstein Analytics and App Cloud observability patterns
 */

// // import luxon temporarily disabled
import { randomUUID } from 'crypto';

export interface TraceContext {
  trace_id: string;
  span_id: string;
  parent_span_id?: string;
  correlation_id: string;
  user_id?: string;
  session_id?: string;
  request_id: string;
  operation: string;
  service: string;
  environment: string;
  started_at: string;
  ended_at?: string;
  duration_ms?: number;
  status: 'started' | 'success' | 'error' | 'timeout';
  tags: Record<string, any>;
  logs: TraceLog[];
  metrics: Record<string, number>;
  baggage?: Record<string, string>;
}

export interface TraceLog {
  timestamp: string;
  level: 'debug' | 'info' | 'warn' | 'error';
  message: string;
  data?: any;
  span_id: string;
  correlation_id: string;
}

export interface SpanEvent {
  timestamp: string;
  name: string;
  attributes: Record<string, any>;
  span_id: string;
}

export interface TraceMetrics {
  total_traces: number;
  active_traces: number;
  successful_traces: number;
  error_traces: number;
  avg_duration_ms: number;
  p95_duration_ms: number;
  p99_duration_ms: number;
  traces_per_minute: number;
  error_rate_percent: number;
  top_operations: Array<{
    operation: string;
    count: number;
    avg_duration_ms: number;
  }>;
}

export class TraceManager {
  private static instance: TraceManager;
  private activeTraces: Map<string, TraceContext> = new Map();
  private completedTraces: TraceContext[] = [];
  private traceMetrics: TraceMetrics = this.initializeMetrics();
  private maxTraceHistory: number = 10000;
  private correlationIdHeader: string = 'x-correlation-id';
  private traceIdHeader: string = 'x-trace-id';

  private constructor() {
    this.startMetricsCollection();
  }

  public static getInstance(): TraceManager {
    if (!TraceManager.instance) {
      TraceManager.instance = new TraceManager();
    }
    return TraceManager.instance;
  }

  private initializeMetrics(): TraceMetrics {
    return {
      total_traces: 0,
      active_traces: 0,
      successful_traces: 0,
      error_traces: 0,
      avg_duration_ms: 0,
      p95_duration_ms: 0,
      p99_duration_ms: 0,
      traces_per_minute: 0,
      error_rate_percent: 0,
      top_operations: []
    };
  }

  /**
   * Start a new trace (Salesforce Einstein Analytics pattern)
   */
  public startTrace(
    operation: string,
    service: string = 'aican-fly',
    context?: Partial<TraceContext>
  ): TraceContext {
    const traceId = randomUUID();
    const spanId = randomUUID();
    const correlationId = context?.correlation_id || randomUUID();
    const requestId = randomUUID();

    const trace: TraceContext = {
      trace_id: traceId,
      span_id: spanId,
      correlation_id: correlationId,
      request_id: requestId,
      operation,
      service,
      environment: process.env.NODE_ENV || 'development',
      started_at: DateTime.now().toISO(),
      status: 'started',
      tags: context?.tags || {},
      logs: [],
      metrics: {},
      user_id: context?.user_id,
      session_id: context?.session_id,
      baggage: context?.baggage || {}
    };

    this.activeTraces.set(traceId, trace);
    this.traceMetrics.total_traces++;
    this.traceMetrics.active_traces = this.activeTraces.size;

    this.logTraceEvent(trace, 'info', `Started ${operation} trace`, {
      trace_id: traceId,
      span_id: spanId,
      correlation_id: correlationId
    });

    return trace;
  }

  /**
   * Create a child span within existing trace
   */
  public createSpan(
    parentTrace: TraceContext,
    operation: string,
    tags?: Record<string, any>
  ): TraceContext {
    const spanId = randomUUID();

    const childSpan: TraceContext = {
      ...parentTrace,
      span_id: spanId,
      parent_span_id: parentTrace.span_id,
      operation,
      started_at: DateTime.now().toISO(),
      status: 'started',
      tags: { ...parentTrace.tags, ...tags },
      logs: [],
      metrics: {},
      ended_at: undefined,
      duration_ms: undefined
    };

    // Update parent trace with child span info
    this.logTraceEvent(parentTrace, 'info', `Created child span: ${operation}`, {
      child_span_id: spanId,
      operation
    });

    return childSpan;
  }

  /**
   * End a trace or span (Salesforce completion pattern)
   */
  public endTrace(
    trace: TraceContext,
    status: TraceContext['status'] = 'success',
    error?: Error
  ): TraceContext {
    const endTime = DateTime.now();
    const startTime = DateTime.fromISO(trace.started_at);
    const duration = endTime.diff(startTime).milliseconds;

    const updatedTrace: TraceContext = {
      ...trace,
      ended_at: endTime.toISO(),
      duration_ms: Math.round(duration),
      status
    };

    if (error) {
      this.logTraceEvent(updatedTrace, 'error', `Trace failed: ${error.message}`, {
        error_name: error.name,
        error_message: error.message,
        error_stack: error.stack
      });
    } else {
      this.logTraceEvent(updatedTrace, 'info', `Completed ${trace.operation} trace`, {
        duration_ms: updatedTrace.duration_ms,
        status
      });
    }

    // Move from active to completed
    this.activeTraces.delete(trace.trace_id);
    this.completedTraces.push(updatedTrace);

    // Maintain trace history limit
    if (this.completedTraces.length > this.maxTraceHistory) {
      this.completedTraces = this.completedTraces.slice(-this.maxTraceHistory);
    }

    // Update metrics
    this.updateMetrics(updatedTrace);

    return updatedTrace;
  }

  /**
   * Add structured log to trace (Salesforce logging pattern)
   */
  public logTraceEvent(
    trace: TraceContext,
    level: TraceLog['level'],
    message: string,
    data?: any
  ): void {
    const log: TraceLog = {
      timestamp: DateTime.now().toISO(),
      level,
      message,
      data,
      span_id: trace.span_id,
      correlation_id: trace.correlation_id
    };

    trace.logs.push(log);

    // Also emit to console with structured format
    const logData = {
      trace_id: trace.trace_id,
      span_id: trace.span_id,
      correlation_id: trace.correlation_id,
      operation: trace.operation,
      level,
      message,
      timestamp: log.timestamp,
      ...data
    };

    switch (level) {
      case 'error':
        console.error('[TRACE_ERROR]', JSON.stringify(logData));
        break;
      case 'warn':
        console.warn('[TRACE_WARN]', JSON.stringify(logData));
        break;
      case 'debug':
        console.debug('[TRACE_DEBUG]', JSON.stringify(logData));
        break;
      default:
        console.log('[TRACE_INFO]', JSON.stringify(logData));
    }
  }

  /**
   * Add custom metric to trace
   */
  public addTraceMetric(trace: TraceContext, key: string, value: number): void {
    trace.metrics[key] = value;
    this.logTraceEvent(trace, 'debug', `Metric recorded: ${key} = ${value}`, {
      metric_key: key,
      metric_value: value
    });
  }

  /**
   * Add baggage (context propagation) to trace
   */
  public addBaggage(trace: TraceContext, key: string, value: string): void {
    if (!trace.baggage) {
      trace.baggage = {};
    }
    trace.baggage[key] = value;
    this.logTraceEvent(trace, 'debug', `Baggage added: ${key}`, { baggage_key: key });
  }

  /**
   * Get trace by correlation ID (Salesforce lookup pattern)
   */
  public getTraceByCorrelationId(correlationId: string): TraceContext | null {
    // Check active traces first
    for (const trace of this.activeTraces.values()) {
      if (trace.correlation_id === correlationId) {
        return trace;
      }
    }

    // Check completed traces
    return this.completedTraces.find(t => t.correlation_id === correlationId) || null;
  }

  /**
   * Get all traces for a user (Salesforce user-centric view)
   */
  public getTracesByUser(userId: string, limit: number = 50): TraceContext[] {
    const userTraces = this.completedTraces
      .filter(t => t.user_id === userId)
      .sort((a, b) => new Date(b.started_at).getTime() - new Date(a.started_at).getTime())
      .slice(0, limit);

    return userTraces;
  }

  /**
   * Get traces by operation type
   */
  public getTracesByOperation(operation: string, limit: number = 100): TraceContext[] {
    return this.completedTraces
      .filter(t => t.operation === operation)
      .sort((a, b) => new Date(b.started_at).getTime() - new Date(a.started_at).getTime())
      .slice(0, limit);
  }

  /**
   * Search traces with filters (Salesforce Einstein Analytics pattern)
   */
  public searchTraces(filters: {
    user_id?: string;
    operation?: string;
    service?: string;
    status?: TraceContext['status'];
    min_duration_ms?: number;
    max_duration_ms?: number;
    start_time?: string;
    end_time?: string;
    tags?: Record<string, any>;
    limit?: number;
  }): TraceContext[] {
    let results = [...this.completedTraces];

    if (filters.user_id) {
      results = results.filter(t => t.user_id === filters.user_id);
    }

    if (filters.operation) {
      results = results.filter(t => t.operation.includes(filters.operation!));
    }

    if (filters.service) {
      results = results.filter(t => t.service === filters.service);
    }

    if (filters.status) {
      results = results.filter(t => t.status === filters.status);
    }

    if (filters.min_duration_ms) {
      results = results.filter(t => (t.duration_ms || 0) >= filters.min_duration_ms!);
    }

    if (filters.max_duration_ms) {
      results = results.filter(t => (t.duration_ms || 0) <= filters.max_duration_ms!);
    }

    if (filters.start_time) {
      const startTime = DateTime.fromISO(filters.start_time);
      results = results.filter(t => DateTime.fromISO(t.started_at) >= startTime);
    }

    if (filters.end_time) {
      const endTime = DateTime.fromISO(filters.end_time);
      results = results.filter(t => DateTime.fromISO(t.started_at) <= endTime);
    }

    if (filters.tags) {
      results = results.filter(trace => {
        return Object.entries(filters.tags!).every(([key, value]) => 
          trace.tags[key] === value
        );
      });
    }

    // Sort by most recent first
    results.sort((a, b) => new Date(b.started_at).getTime() - new Date(a.started_at).getTime());

    return results.slice(0, filters.limit || 100);
  }

  /**
   * Update aggregated metrics
   */
  private updateMetrics(completedTrace: TraceContext): void {
    this.traceMetrics.active_traces = this.activeTraces.size;

    if (completedTrace.status === 'success') {
      this.traceMetrics.successful_traces++;
    } else if (completedTrace.status === 'error') {
      this.traceMetrics.error_traces++;
    }

    // Calculate error rate
    const totalCompleted = this.traceMetrics.successful_traces + this.traceMetrics.error_traces;
    this.traceMetrics.error_rate_percent = totalCompleted > 0 
      ? (this.traceMetrics.error_traces / totalCompleted) * 100 
      : 0;

    // Calculate duration percentiles
    const durations = this.completedTraces
      .map(t => t.duration_ms || 0)
      .filter(d => d > 0)
      .sort((a, b) => a - b);

    if (durations.length > 0) {
      this.traceMetrics.avg_duration_ms = durations.reduce((a, b) => a + b, 0) / durations.length;
      this.traceMetrics.p95_duration_ms = durations[Math.floor(durations.length * 0.95)] || 0;
      this.traceMetrics.p99_duration_ms = durations[Math.floor(durations.length * 0.99)] || 0;
    }

    // Update top operations
    this.updateTopOperations();
  }

  /**
   * Update top operations metrics
   */
  private updateTopOperations(): void {
    const operationStats = new Map<string, { count: number; totalDuration: number }>();

    this.completedTraces.forEach(trace => {
      const stats = operationStats.get(trace.operation) || { count: 0, totalDuration: 0 };
      stats.count++;
      stats.totalDuration += trace.duration_ms || 0;
      operationStats.set(trace.operation, stats);
    });

    this.traceMetrics.top_operations = Array.from(operationStats.entries())
      .map(([operation, stats]) => ({
        operation,
        count: stats.count,
        avg_duration_ms: stats.count > 0 ? stats.totalDuration / stats.count : 0
      }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 10);
  }

  /**
   * Start metrics collection interval
   */
  private startMetricsCollection(): void {
    setInterval(() => {
      // Calculate traces per minute
      const oneMinuteAgo = DateTime.now().minus({ minutes: 1 });
      const recentTraces = this.completedTraces.filter(t => 
        DateTime.fromISO(t.started_at) > oneMinuteAgo
      );
      this.traceMetrics.traces_per_minute = recentTraces.length;
    }, 60000); // Update every minute
  }

  /**
   * Get current metrics (Salesforce dashboards pattern)
   */
  public getMetrics(): TraceMetrics {
    return { ...this.traceMetrics };
  }

  /**
   * Get active traces
   */
  public getActiveTraces(): TraceContext[] {
    return Array.from(this.activeTraces.values());
  }

  /**
   * Get recent completed traces
   */
  public getRecentTraces(limit: number = 100): TraceContext[] {
    return this.completedTraces
      .sort((a, b) => new Date(b.started_at).getTime() - new Date(a.started_at).getTime())
      .slice(0, limit);
  }

  /**
   * Generate trace headers for HTTP requests (OpenTelemetry compatible)
   */
  public generateTraceHeaders(trace: TraceContext): Record<string, string> {
    return {
      [this.correlationIdHeader]: trace.correlation_id,
      [this.traceIdHeader]: trace.trace_id,
      'x-span-id': trace.span_id,
      'x-request-id': trace.request_id,
      'x-operation': trace.operation,
      'x-service': trace.service
    };
  }

  /**
   * Extract trace context from headers
   */
  public extractTraceContext(headers: Record<string, string | undefined>): Partial<TraceContext> | null {
    const correlationId = headers[this.correlationIdHeader];
    const traceId = headers[this.traceIdHeader];
    
    if (!correlationId || !traceId) {
      return null;
    }

    return {
      correlation_id: correlationId,
      trace_id: traceId,
      span_id: headers['x-span-id'],
      request_id: headers['x-request-id'],
      operation: headers['x-operation'],
      service: headers['x-service']
    };
  }

  /**
   * Clear old traces (maintenance)
   */
  public clearOldTraces(olderThanHours: number = 24): number {
    const cutoffTime = DateTime.now().minus({ hours: olderThanHours });
    const initialCount = this.completedTraces.length;
    
    this.completedTraces = this.completedTraces.filter(t => 
      DateTime.fromISO(t.started_at) > cutoffTime
    );

    const removed = initialCount - this.completedTraces.length;
    console.log(`[TRACE_MANAGER] Cleared ${removed} traces older than ${olderThanHours} hours`);
    
    return removed;
  }

  /**
   * Export traces for external analytics (Salesforce Einstein Analytics format)
   */
  public exportTraces(format: 'json' | 'csv' = 'json'): string {
    if (format === 'json') {
      return JSON.stringify({
        export_timestamp: DateTime.now().toISO(),
        total_traces: this.completedTraces.length,
        traces: this.completedTraces,
        metrics: this.traceMetrics
      }, null, 2);
    } else {
      // CSV format
      const headers = [
        'trace_id', 'correlation_id', 'operation', 'service', 'status',
        'started_at', 'ended_at', 'duration_ms', 'user_id', 'error_count'
      ];
      
      const rows = this.completedTraces.map(trace => [
        trace.trace_id,
        trace.correlation_id,
        trace.operation,
        trace.service,
        trace.status,
        trace.started_at,
        trace.ended_at || '',
        trace.duration_ms || 0,
        trace.user_id || '',
        trace.logs.filter(log => log.level === 'error').length
      ]);

      return [headers, ...rows].map(row => row.join(',')).join('\n');
    }
  }
}