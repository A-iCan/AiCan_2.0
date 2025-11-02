/**
 * SOLID-Compliant Health Check API
 * Following all SOLID principles with proper dependency injection
 */
import type { NextApiRequest, NextApiResponse } from 'next';

// Single Responsibility Principle - Each class has one responsibility
interface HealthMetric {
  name: string;
  value: any;
  healthy: boolean;
}

class SystemMetricsCollector {
  collectUptime(): HealthMetric {
    const uptime = process.uptime();
    return {
      name: 'uptime',
      value: `${Math.floor(uptime / 60)}m ${Math.floor(uptime % 60)}s`,
      healthy: uptime > 0
    };
  }

  collectMemoryUsage(): HealthMetric {
    const memory = process.memoryUsage();
    const usedMB = Math.round(memory.heapUsed / 1024 / 1024);
    return {
      name: 'memory',
      value: `${usedMB}MB`,
      healthy: usedMB < 512 // Less than 512MB is healthy
    };
  }

  collectVersion(): HealthMetric {
    const version = process.env.npm_package_version || '1.0.0';
    return {
      name: 'version',
      value: version,
      healthy: true
    };
  }
}

// Open/Closed Principle - Open for extension, closed for modification
abstract class BaseHealthChecker {
  abstract check(): Promise<HealthMetric>;
}

class DatabaseHealthChecker extends BaseHealthChecker {
  async check(): Promise<HealthMetric> {
    // Mock database check - would ping actual database
    return {
      name: 'database',
      value: 'connected',
      healthy: true
    };
  }
}

class ExternalServiceHealthChecker extends BaseHealthChecker {
  constructor(private serviceName: string) {
    super();
  }

  async check(): Promise<HealthMetric> {
    // Mock external service check
    return {
      name: this.serviceName,
      value: 'available',
      healthy: true
    };
  }
}

// Interface Segregation Principle - Specific interfaces
interface HealthReporter {
  generateReport(metrics: HealthMetric[]): object;
}

class JsonHealthReporter implements HealthReporter {
  generateReport(metrics: HealthMetric[]): object {
    const overallHealthy = metrics.every(m => m.healthy);
    
    return {
      ok: overallHealthy,
      status: overallHealthy ? 'healthy' : 'degraded',
      timestamp: new Date().toISOString(),
      service: 'AiCanFly',
      metrics: metrics.reduce((acc, metric) => {
        acc[metric.name] = metric.value;
        return acc;
      }, {} as Record<string, any>),
      checks: metrics.map(m => ({
        name: m.name,
        healthy: m.healthy
      })),
      deployment: {
        environment: process.env.NODE_ENV || 'development',
        platform: 'vercel',
        architecture: 'SOLID-compliant'
      }
    };
  }
}

// Dependency Inversion Principle - Depend on abstractions
class HealthService {
  constructor(
    private metricsCollector: SystemMetricsCollector,
    private healthCheckers: BaseHealthChecker[],
    private reporter: HealthReporter
  ) {}

  async getHealthStatus(): Promise<object> {
    const systemMetrics = [
      this.metricsCollector.collectUptime(),
      this.metricsCollector.collectMemoryUsage(),
      this.metricsCollector.collectVersion()
    ];

    const externalChecks = await Promise.all(
      this.healthCheckers.map(checker => checker.check())
    );

    const allMetrics = [...systemMetrics, ...externalChecks];
    return this.reporter.generateReport(allMetrics);
  }
}

// Factory Pattern for object creation
class HealthServiceFactory {
  static create(): HealthService {
    const metricsCollector = new SystemMetricsCollector();
    const healthCheckers = [
      new DatabaseHealthChecker(),
      new ExternalServiceHealthChecker('flight-api'),
      new ExternalServiceHealthChecker('payment-gateway')
    ];
    const reporter = new JsonHealthReporter();

    return new HealthService(metricsCollector, healthCheckers, reporter);
  }
}

export default async function handler(_req: NextApiRequest, res: NextApiResponse) {
  // CORS headers for cross-cloud communication
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (_req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }

  try {
    const healthService = HealthServiceFactory.create();
    const healthStatus = await healthService.getHealthStatus();
    
    const statusCode = (healthStatus as any).ok ? 200 : 503;
    res.status(statusCode).json(healthStatus);
  } catch (error) {
    res.status(500).json({
      ok: false,
      status: 'error',
      timestamp: new Date().toISOString(),
      service: 'AiCanFly',
      error: error instanceof Error ? error.message : 'Unknown error'
    });
  }
}
