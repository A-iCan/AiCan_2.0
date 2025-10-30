/**
 * H20: Enhanced Monitoring Dashboard for Render Service
 * 
 * Real-time observability for YouTube MVP
 * Tracks render performance, upload success, and bandit decisions
 * 
 * Scientific Method: Iteration 4
 * Correlation: cu1-monitoring-h20-20251029
 */

import { promises as fs } from 'fs';
import * as path from 'path';

export interface RenderMetrics {
  videoId?: string;
  renderTimeS: number;
  slides: number;
  uploadTimeS?: number;
  totalTimeS: number;
  success: boolean;
  timestamp: string;
}

export interface BanditMetrics {
  videoId: string;
  selectedTitle: string;
  candidates: string[];
  strategy: 'explore' | 'exploit';
  epsilon: number;
  timestamp: string;
}

export interface SystemHealth {
  renderService: {
    url: string;
    healthy: boolean;
    lastCheck: string;
    responseTimeMs: number;
  };
  vercel: {
    deployed: boolean;
    environment: string;
  };
  bandit: {
    totalDecisions: number;
    lastDecision: string;
  };
}

export interface DashboardSnapshot {
  timestamp: string;
  health: SystemHealth;
  recent: {
    renders: RenderMetrics[];
    banditDecisions: BanditMetrics[];
  };
  aggregates: {
    totalRenders: number;
    successRate: number;
    avgRenderTimeS: number;
    p95RenderTimeS: number;
    totalUploads: number;
  };
  alerts: Array<{
    severity: 'warning' | 'error';
    message: string;
    timestamp: string;
  }>;
}

/**
 * Monitoring Dashboard
 */
export class MonitoringDashboard {
  private metricsDir: string;
  private alertThresholds: {
    renderTimeP95: number;
    errorRate: number;
    consecutiveFailures: number;
  };

  constructor(metricsDir: string = '/Users/nguythe/DevAge/outcome_locks') {
    this.metricsDir = metricsDir;
    this.alertThresholds = {
      renderTimeP95: 120, // seconds (13-slide target)
      errorRate: 0.10, // 10%
      consecutiveFailures: 3
    };
  }

  /**
   * Check render service health
   */
  async checkRenderServiceHealth(url: string): Promise<SystemHealth['renderService']> {
    const startTime = Date.now();
    
    try {
      const response = await fetch(`${url}/health`, {
        method: 'GET',
        signal: AbortSignal.timeout(5000)
      });
      
      const responseTimeMs = Date.now() - startTime;
      
      return {
        url,
        healthy: response.ok,
        lastCheck: new Date().toISOString(),
        responseTimeMs
      };
    } catch (error) {
      return {
        url,
        healthy: false,
        lastCheck: new Date().toISOString(),
        responseTimeMs: Date.now() - startTime
      };
    }
  }

  /**
   * Load recent render metrics
   */
  async loadRenderMetrics(limit: number = 100): Promise<RenderMetrics[]> {
    const logPath = path.join(this.metricsDir, 'render_logs.jsonl');
    
    try {
      const content = await fs.readFile(logPath, 'utf-8');
      const lines = content.trim().split('\n').filter(Boolean);
      
      return lines
        .slice(-limit)
        .map(line => JSON.parse(line))
        .filter((m): m is RenderMetrics => m && typeof m.renderTimeS === 'number');
    } catch {
      return [];
    }
  }

  /**
   * Load recent bandit decisions
   */
  async loadBanditDecisions(limit: number = 100): Promise<BanditMetrics[]> {
    const logPath = path.join(this.metricsDir, 'bandit_decisions.jsonl');
    
    try {
      const content = await fs.readFile(logPath, 'utf-8');
      const lines = content.trim().split('\n').filter(Boolean);
      
      return lines
        .slice(-limit)
        .map(line => JSON.parse(line))
        .filter((m): m is BanditMetrics => m && m.selectedTitle);
    } catch {
      return [];
    }
  }

  /**
   * Calculate aggregates
   */
  calculateAggregates(metrics: RenderMetrics[]): DashboardSnapshot['aggregates'] {
    if (metrics.length === 0) {
      return {
        totalRenders: 0,
        successRate: 0,
        avgRenderTimeS: 0,
        p95RenderTimeS: 0,
        totalUploads: 0
      };
    }

    const successful = metrics.filter(m => m.success);
    const renderTimes = metrics.map(m => m.renderTimeS).sort((a, b) => a - b);
    const p95Index = Math.floor(renderTimes.length * 0.95);

    return {
      totalRenders: metrics.length,
      successRate: successful.length / metrics.length,
      avgRenderTimeS: renderTimes.reduce((a, b) => a + b, 0) / renderTimes.length,
      p95RenderTimeS: renderTimes[p95Index] || 0,
      totalUploads: metrics.filter(m => m.videoId).length
    };
  }

  /**
   * Generate alerts based on metrics
   */
  generateAlerts(
    metrics: RenderMetrics[],
    aggregates: DashboardSnapshot['aggregates']
  ): DashboardSnapshot['alerts'] {
    const alerts: DashboardSnapshot['alerts'] = [];
    const now = new Date().toISOString();

    // P2 Gate: Render time P95
    if (aggregates.p95RenderTimeS > this.alertThresholds.renderTimeP95) {
      alerts.push({
        severity: 'warning',
        message: `P95 render time (${aggregates.p95RenderTimeS.toFixed(1)}s) exceeds target (${this.alertThresholds.renderTimeP95}s)`,
        timestamp: now
      });
    }

    // P0 Gate: Error rate
    if (aggregates.successRate < (1 - this.alertThresholds.errorRate)) {
      alerts.push({
        severity: 'error',
        message: `Error rate (${((1 - aggregates.successRate) * 100).toFixed(1)}%) exceeds threshold (${this.alertThresholds.errorRate * 100}%)`,
        timestamp: now
      });
    }

    // P1 Gate: Consecutive failures
    const recent = metrics.slice(-this.alertThresholds.consecutiveFailures);
    if (recent.length >= this.alertThresholds.consecutiveFailures &&
        recent.every(m => !m.success)) {
      alerts.push({
        severity: 'error',
        message: `${this.alertThresholds.consecutiveFailures} consecutive render failures detected`,
        timestamp: now
      });
    }

    return alerts;
  }

  /**
   * Generate dashboard snapshot
   */
  async generateSnapshot(renderServiceUrl?: string): Promise<DashboardSnapshot> {
    const renders = await this.loadRenderMetrics(100);
    const banditDecisions = await this.loadBanditDecisions(100);
    const aggregates = this.calculateAggregates(renders);
    const alerts = this.generateAlerts(renders, aggregates);

    let renderHealth: SystemHealth['renderService'] | undefined;
    if (renderServiceUrl) {
      renderHealth = await this.checkRenderServiceHealth(renderServiceUrl);
    }

    const health: SystemHealth = {
      renderService: renderHealth || {
        url: 'not_configured',
        healthy: false,
        lastCheck: new Date().toISOString(),
        responseTimeMs: 0
      },
      vercel: {
        deployed: !!process.env.VERCEL,
        environment: process.env.VERCEL_ENV || process.env.NODE_ENV || 'development'
      },
      bandit: {
        totalDecisions: banditDecisions.length,
        lastDecision: banditDecisions[banditDecisions.length - 1]?.timestamp || 'none'
      }
    };

    return {
      timestamp: new Date().toISOString(),
      health,
      recent: {
        renders: renders.slice(-10),
        banditDecisions: banditDecisions.slice(-10)
      },
      aggregates,
      alerts
    };
  }

  /**
   * Save snapshot to disk
   */
  async saveSnapshot(snapshot: DashboardSnapshot): Promise<void> {
    const snapshotPath = path.join(this.metricsDir, 'dashboard_snapshot.json');
    await fs.writeFile(snapshotPath, JSON.stringify(snapshot, null, 2));
  }

  /**
   * Generate human-readable report
   */
  formatReport(snapshot: DashboardSnapshot): string {
    const { health, aggregates, alerts } = snapshot;

    let report = `
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 YouTube MVP Monitoring Dashboard
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🏥 System Health
  Render Service: ${health.renderService.healthy ? '✅' : '❌'} (${health.renderService.responseTimeMs}ms)
  Vercel: ${health.vercel.deployed ? '✅' : '⚠️'} (${health.vercel.environment})
  Bandit: ${health.bandit.totalDecisions} decisions

📈 Performance Metrics (Last 100 renders)
  Total Renders:    ${aggregates.totalRenders}
  Success Rate:     ${(aggregates.successRate * 100).toFixed(1)}%
  Avg Render Time:  ${aggregates.avgRenderTimeS.toFixed(1)}s
  P95 Render Time:  ${aggregates.p95RenderTimeS.toFixed(1)}s
  Total Uploads:    ${aggregates.totalUploads}

`;

    if (alerts.length > 0) {
      report += `⚠️ Alerts (${alerts.length})\n`;
      alerts.forEach(alert => {
        const icon = alert.severity === 'error' ? '❌' : '⚠️';
        report += `  ${icon} ${alert.message}\n`;
      });
    } else {
      report += `✅ No alerts\n`;
    }

    report += `\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n`;
    report += `Generated: ${snapshot.timestamp}\n`;

    return report;
  }
}

/**
 * CLI entry point
 */
if (import.meta.url === `file://${process.argv[1]}`) {
  const dashboard = new MonitoringDashboard();
  const renderServiceUrl = process.env.RENDER_SERVICE_URL;

  dashboard.generateSnapshot(renderServiceUrl).then(snapshot => {
    console.log(dashboard.formatReport(snapshot));
    return dashboard.saveSnapshot(snapshot);
  }).catch(err => {
    console.error('Dashboard error:', err);
    process.exit(1);
  });
}

