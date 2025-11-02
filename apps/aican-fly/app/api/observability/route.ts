import { NextResponse } from 'next/server';
import { TraceManager } from '../../../lib/observability/trace-manager';
import { BusinessIntelligenceManager } from '../../../lib/observability/business-intelligence';

export const runtime = 'nodejs';

// Initialize observability managers
let traceManager: TraceManager;
let biManager: BusinessIntelligenceManager;

try {
  traceManager = TraceManager.getInstance();
  biManager = BusinessIntelligenceManager.getInstance();
} catch (error) {
  console.error('Failed to initialize observability managers:', error);
}

export async function GET(request: Request) {
  try {
    if (!traceManager || !biManager) {
      return NextResponse.json({
        error: 'Observability managers not initialized'
      }, { status: 500 });
    }

    const { searchParams } = new URL(request.url);
    const action = searchParams.get('action');
    const traceId = searchParams.get('trace_id');
    const correlationId = searchParams.get('correlation_id');
    const userId = searchParams.get('user_id');
    const operation = searchParams.get('operation');
    const limit = parseInt(searchParams.get('limit') || '100');

    switch (action) {
      case 'traces':
        if (traceId) {
          // Get specific trace - search in both active and completed traces
          const activeTraces = traceManager.getActiveTraces();
          const trace = activeTraces.find(t => t.trace_id === traceId) || 
                      traceManager.getRecentTraces(1000).find(t => t.trace_id === traceId);
          
          if (!trace) {
            return NextResponse.json({
              error: `Trace ${traceId} not found`
            }, { status: 404 });
          }
          
          return NextResponse.json({
            status: 'success',
            data: trace
          });
        } else if (correlationId) {
          const trace = traceManager.getTraceByCorrelationId(correlationId);
          if (!trace) {
            return NextResponse.json({
              error: `Trace with correlation ID ${correlationId} not found`
            }, { status: 404 });
          }
          
          return NextResponse.json({
            status: 'success',
            data: trace
          });
        } else if (userId) {
          // Filter recent traces by user_id since getTracesByUser method doesn't exist
          const traces = traceManager.getRecentTraces(limit).filter(t => t.user_id === userId);
          
          return NextResponse.json({
            status: 'success',
            data: {
              traces,
              total_count: traces.length,
              user_id: userId
            }
          });
        } else if (operation) {
          const traces = traceManager.getTracesByOperation(operation, limit);
          
          return NextResponse.json({
            status: 'success',
            data: {
              traces,
              total_count: traces.length,
              operation
            }
          });
        } else {
          // Get recent traces
          const recentTraces = traceManager.getRecentTraces(limit);
          const activeTraces = traceManager.getActiveTraces();
          
          return NextResponse.json({
            status: 'success',
            data: {
              recent_traces: recentTraces,
              active_traces: activeTraces,
              total_recent: recentTraces.length,
              total_active: activeTraces.length
            }
          });
        }

      case 'search_traces':
        const filters = {
          user_id: searchParams.get('user_id') || undefined,
          operation: searchParams.get('operation') || undefined,
          service: searchParams.get('service') || undefined,
          status: searchParams.get('status') as any || undefined,
          min_duration_ms: searchParams.get('min_duration_ms') ? 
            parseInt(searchParams.get('min_duration_ms')!) : undefined,
          max_duration_ms: searchParams.get('max_duration_ms') ? 
            parseInt(searchParams.get('max_duration_ms')!) : undefined,
          start_time: searchParams.get('start_time') || undefined,
          end_time: searchParams.get('end_time') || undefined,
          limit: limit
        };

        const searchResults = traceManager.searchTraces(filters);
        
        return NextResponse.json({
          status: 'success',
          data: {
            traces: searchResults,
            total_count: searchResults.length,
            filters
          }
        });

      case 'metrics':
        const traceMetrics = traceManager.getMetrics();
        
        return NextResponse.json({
          status: 'success',
          data: traceMetrics
        });

      case 'dashboard':
        const period = searchParams.get('period') as any || 'day';
        const dashboard = biManager.getDashboard(period);
        
        return NextResponse.json({
          status: 'success',
          data: dashboard
        });

      case 'insights':
        const insightType = searchParams.get('type') as any;
        const insightLimit = parseInt(searchParams.get('limit') || '10');
        const insights = biManager.getInsights(insightType, insightLimit);
        
        return NextResponse.json({
          status: 'success',
          data: {
            insights,
            total_count: insights.length,
            type: insightType || 'all'
          }
        });

      case 'user_journey':
        const journeyUserId = searchParams.get('user_id');
        const journeyAnalysis = biManager.getUserJourneyAnalysis(journeyUserId || undefined);
        
        return NextResponse.json({
          status: 'success',
          data: journeyAnalysis
        });

      case 'export':
        const exportFormat = searchParams.get('format') || 'json';
        const exportType = searchParams.get('type') || 'analytics';
        
        if (exportType === 'traces') {
          const exportData = traceManager.exportTraces(exportFormat as any);
          
          return NextResponse.json({
            status: 'success',
            data: exportData,
            format: exportFormat,
            export_type: 'traces'
          });
        } else {
          const analyticsData = biManager.exportAnalytics();
          
          return NextResponse.json({
            status: 'success',
            data: analyticsData,
            format: exportFormat,
            export_type: 'analytics'
          });
        }

      case 'health':
        const activeTraceCount = traceManager.getActiveTraces().length;
        const recentTraceCount = traceManager.getRecentTraces(100).length;
        const metrics = traceManager.getMetrics();
        
        return NextResponse.json({
          status: 'success',
          data: {
            observability_status: 'healthy',
            active_traces: activeTraceCount,
            recent_traces: recentTraceCount,
            error_rate_percent: metrics.error_rate_percent,
            avg_duration_ms: metrics.avg_duration_ms,
            timestamp: new Date().toISOString()
          }
        });

      default:
        return NextResponse.json({
          error: `Unknown action: ${action}`,
          available_actions: [
            'traces',
            'search_traces', 
            'metrics',
            'dashboard',
            'insights',
            'user_journey',
            'export',
            'health'
          ]
        }, { status: 400 });
    }
  } catch (error: any) {
    return NextResponse.json({
      status: 'error',
      error: error.message,
      timestamp: new Date().toISOString()
    }, { status: 500 });
  }
}

export async function POST(request: Request) {
  try {
    if (!traceManager || !biManager) {
      return NextResponse.json({
        error: 'Observability managers not initialized'
      }, { status: 500 });
    }

    const body = await request.json();
    const { action, ...params } = body;

    switch (action) {
      case 'start_trace':
        const { operation, service, context } = params;
        
        if (!operation) {
          return NextResponse.json({
            error: 'operation parameter is required for starting traces'
          }, { status: 400 });
        }

        // Extract correlation ID from headers if available
        const correlationId = request.headers.get('x-correlation-id');
        const traceContext = correlationId ? { ...context, correlation_id: correlationId } : context;

        const trace = traceManager.startTrace(operation, service, traceContext);
        
        return NextResponse.json({
          status: 'success',
          message: 'Trace started successfully',
          data: {
            trace_id: trace.trace_id,
            span_id: trace.span_id,
            correlation_id: trace.correlation_id,
            operation: trace.operation,
            headers: traceManager.generateTraceHeaders(trace)
          }
        });

      case 'end_trace':
        const { trace_id, status = 'success', error } = params;
        
        if (!trace_id) {
          return NextResponse.json({
            error: 'trace_id is required for ending traces'
          }, { status: 400 });
        }

        // Find the trace in active traces
        const activeTraces = traceManager.getActiveTraces();
        const activeTrace = activeTraces.find(t => t.trace_id === trace_id);
        
        if (!activeTrace) {
          return NextResponse.json({
            error: `Active trace ${trace_id} not found`
          }, { status: 404 });
        }

        const errorObj = error ? new Error(error.message || error) : undefined;
        const completedTrace = traceManager.endTrace(activeTrace, status, errorObj);
        
        return NextResponse.json({
          status: 'success',
          message: 'Trace ended successfully',
          data: {
            trace_id: completedTrace.trace_id,
            duration_ms: completedTrace.duration_ms,
            status: completedTrace.status,
            operation: completedTrace.operation
          }
        });

      case 'log_trace_event':
        const { trace_id: logTraceId, level = 'info', message, data } = params;
        
        if (!logTraceId || !message) {
          return NextResponse.json({
            error: 'trace_id and message are required for logging trace events'
          }, { status: 400 });
        }

        // Find trace in active traces
        const logTrace = traceManager.getActiveTraces().find(t => t.trace_id === logTraceId);
        
        if (!logTrace) {
          return NextResponse.json({
            error: `Active trace ${logTraceId} not found`
          }, { status: 404 });
        }

        traceManager.logTraceEvent(logTrace, level, message, data);
        
        return NextResponse.json({
          status: 'success',
          message: 'Trace event logged successfully'
        });

      case 'track_event':
        const { event_type, properties, options } = params;
        
        if (!event_type || !properties) {
          return NextResponse.json({
            error: 'event_type and properties are required for tracking events'
          }, { status: 400 });
        }

        // Extract correlation ID from headers if not provided
        const eventCorrelationId = options?.correlation_id || request.headers.get('x-correlation-id');
        const eventOptions = { ...options, correlation_id: eventCorrelationId };

        const event = biManager.trackEvent(event_type, properties, eventOptions);
        
        return NextResponse.json({
          status: 'success',
          message: 'Event tracked successfully',
          data: {
            event_id: event.id,
            event_type: event.event_type,
            correlation_id: event.correlation_id,
            timestamp: event.timestamp
          }
        });

      case 'update_kpi':
        const { name, value, dimensions } = params;
        
        if (!name || value === undefined) {
          return NextResponse.json({
            error: 'name and value are required for updating KPIs'
          }, { status: 400 });
        }

        biManager.updateKPI(name, value, dimensions);
        
        return NextResponse.json({
          status: 'success',
          message: `KPI '${name}' updated successfully`,
          data: {
            name,
            value,
            dimensions,
            timestamp: new Date().toISOString()
          }
        });

      case 'create_span':
        const { parent_trace_id, span_operation, tags } = params;
        
        if (!parent_trace_id || !span_operation) {
          return NextResponse.json({
            error: 'parent_trace_id and span_operation are required for creating spans'
          }, { status: 400 });
        }

        const parentTrace = traceManager.getActiveTraces().find(t => t.trace_id === parent_trace_id);
        
        if (!parentTrace) {
          return NextResponse.json({
            error: `Parent trace ${parent_trace_id} not found`
          }, { status: 404 });
        }

        const childSpan = traceManager.createSpan(parentTrace, span_operation, tags);
        
        return NextResponse.json({
          status: 'success',
          message: 'Child span created successfully',
          data: {
            span_id: childSpan.span_id,
            parent_span_id: childSpan.parent_span_id,
            operation: childSpan.operation,
            trace_id: childSpan.trace_id
          }
        });

      default:
        return NextResponse.json({
          error: `Unknown action: ${action}`,
          available_actions: [
            'start_trace',
            'end_trace',
            'log_trace_event',
            'track_event',
            'update_kpi',
            'create_span'
          ]
        }, { status: 400 });
    }
  } catch (error: any) {
    return NextResponse.json({
      status: 'error',
      error: error.message,
      timestamp: new Date().toISOString()
    }, { status: 500 });
  }
}