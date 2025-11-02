export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server'
import { monitoring } from '@/lib/monitoring'

/**
 * Enhanced health check endpoint with comprehensive system monitoring
 * Provides detailed health status for production monitoring systems
 */
export async function GET(request: NextRequest) {
  const startTime = Date.now();
  
  try {
    // Get basic health status from monitoring system
    const healthStatus = monitoring.getHealthStatus();
    
    // Additional system checks
    const systemChecks = {
      // Environment validation
      environment_variables: {
        stripe_configured: !!process.env.STRIPE_SECRET_KEY,
        gemini_configured: !!process.env.GOOGLE_AI_API_KEY,
        node_env: process.env.NODE_ENV,
        vercel_env: process.env.VERCEL_ENV || 'development'
      },
      
      // System resources
      system: {
        nodejs_version: process.version,
        platform: process.platform,
        arch: process.arch,
        uptime_seconds: process.uptime(),
        memory_usage_mb: Math.round(process.memoryUsage().heapUsed / 1024 / 1024),
        memory_limit_mb: Math.round(process.memoryUsage().heapTotal / 1024 / 1024)
      },
      
      // Request context
      request_info: {
        user_agent: request.headers.get('user-agent'),
        ip: request.headers.get('x-forwarded-for')?.split(',')[0] || 'unknown',
        host: request.headers.get('host'),
        timestamp: new Date().toISOString()
      }
    };
    
    // Determine overall health
    const isHealthy = healthStatus.status === 'healthy' && 
                     systemChecks.environment_variables.stripe_configured &&
                     systemChecks.system.memory_usage_mb < 500;
    
    const response = {
      status: isHealthy ? 'healthy' : 'degraded',
      timestamp: new Date().toISOString(),
      service: 'aican-fly',
      version: process.env.APP_VERSION || '1.0.0',
      checks: {
        ...healthStatus,
        ...systemChecks
      },
      response_time_ms: Date.now() - startTime
    };
    
    // Log health check
    monitoring.info('Health check performed', {
      status: response.status,
      response_time: response.response_time_ms,
      ip: systemChecks.request_info.ip
    });
    
    // Record metrics
    monitoring.recordMetric('health_check_requests', 1, 'count', {
      status: response.status
    });
    
    monitoring.recordResponseTime('/api/monitoring/health', response.response_time_ms, 200);
    
    return NextResponse.json(response, { 
      status: isHealthy ? 200 : 503,
      headers: {
        'Cache-Control': 'no-cache, no-store, must-revalidate',
        'Content-Type': 'application/json'
      }
    });
    
  } catch (error) {
    const responseTime = Date.now() - startTime;
    
    monitoring.error('Health check failed', error as Error, {
      response_time: responseTime
    });
    
    monitoring.recordResponseTime('/api/monitoring/health', responseTime, 500);
    
    return NextResponse.json({
      status: 'unhealthy',
      timestamp: new Date().toISOString(),
      error: error instanceof Error ? error.message : 'Unknown error',
      response_time_ms: responseTime
    }, { 
      status: 500,
      headers: {
        'Cache-Control': 'no-cache, no-store, must-revalidate',
        'Content-Type': 'application/json'
      }
    });
  }
}