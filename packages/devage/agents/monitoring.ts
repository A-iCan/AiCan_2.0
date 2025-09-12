import { AgentResult, Task } from '../core/types.js';

export type HealthCheck = {
  name: string;
  endpoint?: string;
  command?: string;
  expectedStatus?: number;
  timeoutMs?: number;
};

export type HealthStatus = {
  name: string;
  status: 'healthy' | 'degraded' | 'unhealthy';
  responseTime: number;
  message: string;
  timestamp: string;
};

export type MonitoringReport = {
  services: HealthStatus[];
  overall: 'healthy' | 'degraded' | 'unhealthy';
  uptime: number;
  alerts: string[];
};

const healthChecks: HealthCheck[] = [
  {
    name: 'DevAge Core Service',
    command: 'ps aux | grep -E "devage|node.*orchestrator" | grep -v grep | wc -l',
    timeoutMs: 5000
  },
  {
    name: 'File System Health',
    command: 'df -h . | tail -1 | awk \'{print $5}\' | sed \'s/%//\'',
    timeoutMs: 5000
  },
  {
    name: 'Memory Usage',
    command: 'free -m 2>/dev/null | grep Mem | awk \'{printf "%.0f", $3/$2 * 100}\' || echo "0"',
    timeoutMs: 5000
  },
  {
    name: 'Network Connectivity',
    command: 'curl -s -o /dev/null -w "%{http_code}" --max-time 5 https://httpbin.org/status/200 2>/dev/null || echo "000"',
    timeoutMs: 10000
  },
  {
    name: 'DevAge Agents Status',
    command: 'find /Users/nguythe/AiCan_2.0/packages/devage/agents -name "*.ts" | wc -l',
    timeoutMs: 3000
  }
];

async function runHealthCheck(check: HealthCheck): Promise<HealthStatus> {
  const startTime = Date.now();
  const { execa } = await import('execa');
  
  try {
    if (check.endpoint) {
      // HTTP endpoint check
      const response = await fetch(check.endpoint, {
        method: 'GET',
        signal: AbortSignal.timeout(check.timeoutMs ?? 10000)
      });
      
      const responseTime = Date.now() - startTime;
      const isHealthy = response.status === (check.expectedStatus ?? 200);
      
      return {
        name: check.name,
        status: isHealthy ? 'healthy' : 'degraded',
        responseTime,
        message: `HTTP ${response.status}`,
        timestamp: new Date().toISOString()
      };
      
    } else if (check.command) {
      // Command-based check
      const cp = execa({ shell: true })`${check.command}`;
      const timeout = setTimeout(() => cp.kill('SIGTERM', { forceKillAfterTimeout: 2000 }), check.timeoutMs ?? 10000);
      const { stdout } = await cp;
      clearTimeout(timeout);
      
      const responseTime = Date.now() - startTime;
      
      // Analyze command output for health status
      let status: 'healthy' | 'degraded' | 'unhealthy' = 'healthy';
      let message = 'OK';
      
      if (check.name.includes('DevAge Core Service')) {
        const processCount = parseInt(stdout.trim()) || 0;
        status = processCount > 0 ? 'healthy' : 'unhealthy';
        message = `${processCount} processes running`;
      } else if (check.name.includes('File System')) {
        const usage = parseInt(stdout.trim()) || 0;
        status = usage > 90 ? 'unhealthy' : usage > 80 ? 'degraded' : 'healthy';
        message = `${usage}% disk usage`;
      } else if (check.name.includes('Memory Usage')) {
        const usage = parseInt(stdout.trim()) || 0;
        status = usage > 90 ? 'unhealthy' : usage > 80 ? 'degraded' : 'healthy';
        message = `${usage}% memory usage`;
      } else if (check.name.includes('Network')) {
        const httpCode = stdout.trim();
        status = httpCode === '200' ? 'healthy' : 'degraded';
        message = httpCode === '200' ? 'Connected' : `HTTP ${httpCode}`;
      } else if (check.name.includes('Agents Status')) {
        const agentCount = parseInt(stdout.trim()) || 0;
        status = agentCount >= 3 ? 'healthy' : agentCount >= 1 ? 'degraded' : 'unhealthy';
        message = `${agentCount} agents available`;
      }
      
      return {
        name: check.name,
        status,
        responseTime,
        message,
        timestamp: new Date().toISOString()
      };
    }
    
    throw new Error('No endpoint or command specified');
    
  } catch (error: any) {
    const responseTime = Date.now() - startTime;
    
    return {
      name: check.name,
      status: 'unhealthy',
      responseTime,
      message: error.message || 'Check failed',
      timestamp: new Date().toISOString()
    };
  }
}

export async function MonitoringAgent(task: Task): Promise<AgentResult> {
  const services: HealthStatus[] = [];
  
  // Run all health checks
  for (const check of healthChecks) {
    const status = await runHealthCheck(check);
    services.push(status);
  }
  
  // Determine overall system health
  const unhealthyCount = services.filter(s => s.status === 'unhealthy').length;
  const degradedCount = services.filter(s => s.status === 'degraded').length;
  
  let overall: 'healthy' | 'degraded' | 'unhealthy' = 'healthy';
  if (unhealthyCount > 0) {
    overall = 'unhealthy';
  } else if (degradedCount > 0) {
    overall = 'degraded';
  }
  
  // Calculate uptime (simplified - in production would track actual uptime)
  const healthyServices = services.filter(s => s.status === 'healthy').length;
  const uptime = (healthyServices / services.length) * 100;
  
  // Generate alerts
  const alerts: string[] = [];
  services.forEach(service => {
    if (service.status === 'unhealthy') {
      alerts.push(`CRITICAL: ${service.name} is unhealthy - ${service.message}`);
    } else if (service.status === 'degraded') {
      alerts.push(`WARNING: ${service.name} is degraded - ${service.message}`);
    }
  });
  
  const report: MonitoringReport = {
    services,
    overall,
    uptime: Math.round(uptime * 100) / 100,
    alerts
  };
  
  // Generate monitoring report files
  const fs = await import('node:fs');
  fs.writeFileSync('monitoring-report.json', JSON.stringify(report, null, 2));
  
  // Generate monitoring summary
  const summary = {
    timestamp: new Date().toISOString(),
    overall_status: overall,
    uptime: `${uptime}%`,
    healthy_services: services.filter(s => s.status === 'healthy').length,
    total_services: services.length,
    alerts: alerts.length,
    avg_response_time: Math.round(services.reduce((sum, s) => sum + s.responseTime, 0) / services.length)
  };
  
  fs.writeFileSync('monitoring-summary.json', JSON.stringify(summary, null, 2));
  
  // Generate basic metrics for observability
  const metrics = {
    timestamp: Date.now(),
    devage_services_up: services.filter(s => s.status === 'healthy').length,
    devage_services_degraded: degradedCount,
    devage_services_down: unhealthyCount,
    devage_avg_response_time_ms: summary.avg_response_time,
    devage_uptime_percent: uptime
  };
  
  fs.writeFileSync('devage-metrics.json', JSON.stringify(metrics, null, 2));
  
  return {
    ok: overall !== 'unhealthy',
    data: report
  };
}