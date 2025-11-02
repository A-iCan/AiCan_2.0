import { NextResponse } from 'next/server';
import { MetricsCollector } from '../../../lib/monitoring/metrics-collector';

export const runtime = 'nodejs';

export async function GET() {
  try {
    const startTime = process.hrtime.bigint();
    const collector = MetricsCollector.getInstance();
    
    // Record this API call for metrics
    collector.recordTraffic(1, '/api/metrics');
    
    // Get comprehensive metrics export
    const metrics = collector.exportMetrics();
    
    const endTime = process.hrtime.bigint();
    const duration = Number(endTime - startTime) / 1000000;
    
    // Record the response time
    collector.recordLatency(duration, '/api/metrics');
    collector.recordResponseTime(duration, '/api/metrics');
    
    return NextResponse.json({
      status: 'success',
      timestamp: new Date().toISOString(),
      response_time_ms: Math.round(duration),
      metrics: {
        ...metrics,
        // Add real-time system metrics
        current_system: {
          memory_usage: Math.round(process.memoryUsage().heapUsed / 1024 / 1024),
          uptime: process.uptime(),
          node_version: process.version,
          platform: process.platform,
          arch: process.arch
        }
      }
    }, {
      headers: {
        'Cache-Control': 'no-cache, no-store, must-revalidate',
        'Pragma': 'no-cache',
        'Expires': '0'
      }
    });
  } catch (error: any) {
    const collector = MetricsCollector.getInstance();
    collector.recordError(1, 'metrics_api_error');
    
    return NextResponse.json({
      status: 'error',
      timestamp: new Date().toISOString(),
      error: error.message
    }, { status: 500 });
  }
}

export async function POST(request: Request) {
  try {
    const startTime = process.hrtime.bigint();
    const collector = MetricsCollector.getInstance();
    
    const body = await request.json();
    const { metric_type, value, tags } = body;
    
    // Record custom metrics based on type
    switch (metric_type) {
      case 'latency':
        collector.recordLatency(value, tags?.endpoint);
        break;
      case 'traffic':
        collector.recordTraffic(value, tags?.endpoint);
        break;
      case 'errors':
        collector.recordError(value, tags?.error_type);
        break;
      case 'saturation':
        collector.recordSaturation(value, tags?.resource);
        break;
      case 'memory':
        collector.recordMemoryUsage(value);
        break;
      case 'cpu':
        collector.recordCPUUsage(value);
        break;
      default:
        throw new Error(`Unknown metric type: ${metric_type}`);
    }
    
    const endTime = process.hrtime.bigint();
    const duration = Number(endTime - startTime) / 1000000;
    
    collector.recordLatency(duration, '/api/metrics');
    collector.recordTraffic(1, '/api/metrics');
    
    return NextResponse.json({
      status: 'success',
      timestamp: new Date().toISOString(),
      message: `Metric ${metric_type} recorded successfully`,
      response_time_ms: Math.round(duration)
    });
    
  } catch (error: any) {
    const collector = MetricsCollector.getInstance();
    collector.recordError(1, 'metrics_post_error');
    
    return NextResponse.json({
      status: 'error',
      timestamp: new Date().toISOString(),
      error: error.message
    }, { status: 400 });
  }
}