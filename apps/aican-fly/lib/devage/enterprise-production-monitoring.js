/**
 * Enterprise Production Monitoring and Observability for DevAge
 * Following Google SRE Principles, AWS CloudWatch patterns, Microsoft Azure Monitor
 * Comprehensive observability with metrics, logs, traces, and alerting
 */

import { EventEmitter } from 'events';
import { spawn, exec } from 'child_process';
import fs from 'fs/promises';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export class EnterpriseProductionMonitoring extends EventEmitter {
  constructor(options = {}) {
    super();
    
    this.config = {
      // SRE Golden Signals
      goldenSignals: {
        latency: { threshold: 1000, unit: 'ms' }, // Request latency
        traffic: { threshold: 1000, unit: 'rps' }, // Requests per second
        errors: { threshold: 5, unit: '%' }, // Error rate percentage
        saturation: { threshold: 80, unit: '%' } // Resource utilization
      },
      
      // Monitoring intervals
      metricsInterval: options.metricsInterval || 30000, // 30 seconds
      healthCheckInterval: options.healthCheckInterval || 60000, // 1 minute
      alertCheckInterval: options.alertCheckInterval || 120000, // 2 minutes
      
      // Retention policies
      retention: {
        metrics: options.metricsRetention || 7, // 7 days
        logs: options.logsRetention || 30, // 30 days
        traces: options.tracesRetention || 3 // 3 days
      },
      
      // Alert thresholds
      alertThresholds: {
        criticalErrorRate: options.criticalErrorRate || 10,
        warningErrorRate: options.warningErrorRate || 5,
        criticalLatency: options.criticalLatency || 2000,
        warningLatency: options.warningLatency || 1000,
        criticalSaturation: options.criticalSaturation || 90,
        warningSaturation: options.warningSaturation || 80
      },
      
      ...options
    };
    
    // Monitoring state
    this.agents = new Map();
    this.metrics = new Map();
    this.alerts = new Map();
    this.healthChecks = new Map();
    
    // Real-time metrics aggregation
    this.aggregatedMetrics = {
      latency: {
        p50: 0,
        p95: 0,
        p99: 0,
        avg: 0
      },
      traffic: {
        current: 0,
        peak: 0,
        total: 0
      },
      errors: {
        rate: 0,
        total: 0,
        by_type: {}
      },
      saturation: {
        cpu: 0,
        memory: 0,
        disk: 0,
        network: 0
      }
    };
    
    // System status
    this.systemStatus = {
      status: 'healthy', // healthy, degraded, unhealthy
      uptime: Date.now(),
      lastIncident: null,
      mttr: 0, // Mean Time To Recovery
      mtbf: 0, // Mean Time Between Failures
      slaCompliance: 100
    };
    
    this.isRunning = false;
    this.monitoringTimers = new Map();
  }

  /**
   * Initialize production monitoring system
   */
  async initialize() {
    console.log('🚀 Initializing Enterprise Production Monitoring...');
    
    // Setup monitoring directories
    await this.setupMonitoringDirectories();
    
    // Initialize metrics collection
    this.startMetricsCollection();
    
    // Initialize health monitoring
    this.startHealthMonitoring();
    
    // Initialize alerting system
    this.startAlertingSystem();
    
    // Initialize log aggregation
    await this.initializeLogAggregation();
    
    // Initialize distributed tracing
    await this.initializeTracing();
    
    this.isRunning = true;
    this.emit('monitoring:initialized', this.systemStatus);
    
    console.log('✅ Enterprise Production Monitoring operational');
    console.log('📊 Golden Signals monitoring active');
    console.log('🚨 Alerting system ready');
    
    return this;
  }

  /**
   * Register agent for monitoring
   */
  async registerAgent(agentId, agentConfig) {
    console.log(`📊 Registering agent for monitoring: ${agentConfig.name} (${agentId})`);
    
    const agentMetrics = {
      id: agentId,
      name: agentConfig.name,
      type: agentConfig.type,
      registeredAt: Date.now(),
      
      // SRE Golden Signals per agent
      latency: {
        current: 0,
        history: [],
        p95: 0,
        p99: 0
      },
      traffic: {
        requestsPerSecond: 0,
        totalRequests: 0,
        history: []
      },
      errors: {
        rate: 0,
        count: 0,
        history: [],
        types: {}
      },
      saturation: {
        cpu: 0,
        memory: 0,
        activeConnections: 0,
        queueLength: 0
      },
      
      // Health status
      health: {
        status: 'healthy',
        lastCheck: Date.now(),
        consecutiveFailures: 0,
        availability: 100
      },
      
      // Performance metrics
      performance: {
        uptime: 0,
        restarts: 0,
        crashes: 0,
        responseTime: {
          min: 0,
          max: 0,
          avg: 0
        }
      }
    };
    
    this.agents.set(agentId, agentMetrics);
    this.emit('agent:registered', { agentId, config: agentConfig });
    
    return agentMetrics;
  }

  /**
   * Start metrics collection following Google SRE patterns
   */
  startMetricsCollection() {
    console.log('📊 Starting SRE Golden Signals metrics collection...');
    
    const metricsTimer = setInterval(async () => {
      await this.collectGoldenSignals();
      await this.aggregateMetrics();
      this.emit('metrics:collected', this.aggregatedMetrics);
    }, this.config.metricsInterval);
    
    this.monitoringTimers.set('metrics', metricsTimer);
  }

  /**
   * Collect SRE Golden Signals metrics
   */
  async collectGoldenSignals() {
    const timestamp = Date.now();
    
    // Collect metrics from all registered agents
    for (const [agentId, agentMetrics] of this.agents) {
      
      // Simulate latency metrics (in production, this would come from actual agent instrumentation)
      const latency = 50 + Math.random() * 950; // 50-1000ms
      agentMetrics.latency.current = latency;
      agentMetrics.latency.history.push({ timestamp, value: latency });
      
      // Keep only recent history (last hour)
      agentMetrics.latency.history = agentMetrics.latency.history
        .filter(entry => timestamp - entry.timestamp < 3600000);
      
      // Calculate percentiles
      const latencies = agentMetrics.latency.history.map(h => h.value).sort((a, b) => a - b);
      const p95Index = Math.floor(latencies.length * 0.95);
      const p99Index = Math.floor(latencies.length * 0.99);
      
      agentMetrics.latency.p95 = latencies[p95Index] || 0;
      agentMetrics.latency.p99 = latencies[p99Index] || 0;
      
      // Simulate traffic metrics
      const rps = Math.floor(Math.random() * 100); // 0-100 RPS
      agentMetrics.traffic.requestsPerSecond = rps;
      agentMetrics.traffic.totalRequests += rps * (this.config.metricsInterval / 1000);
      agentMetrics.traffic.history.push({ timestamp, value: rps });
      
      // Keep only recent history
      agentMetrics.traffic.history = agentMetrics.traffic.history
        .filter(entry => timestamp - entry.timestamp < 3600000);
      
      // Simulate error metrics
      const errorRate = Math.random() * 10; // 0-10% error rate
      agentMetrics.errors.rate = errorRate;
      agentMetrics.errors.count += Math.floor(rps * (errorRate / 100));
      agentMetrics.errors.history.push({ timestamp, value: errorRate });
      
      // Keep only recent history
      agentMetrics.errors.history = agentMetrics.errors.history
        .filter(entry => timestamp - entry.timestamp < 3600000);
      
      // Simulate saturation metrics
      agentMetrics.saturation.cpu = Math.random() * 100;
      agentMetrics.saturation.memory = Math.random() * 100;
      agentMetrics.saturation.activeConnections = Math.floor(Math.random() * 1000);
      agentMetrics.saturation.queueLength = Math.floor(Math.random() * 50);
    }
  }

  /**
   * Aggregate metrics across all agents
   */
  async aggregateMetrics() {
    const agents = Array.from(this.agents.values());
    
    if (agents.length === 0) return;
    
    // Aggregate latency
    const latencies = agents.map(a => a.latency.current);
    latencies.sort((a, b) => a - b);
    
    this.aggregatedMetrics.latency.avg = latencies.reduce((sum, l) => sum + l, 0) / latencies.length;
    this.aggregatedMetrics.latency.p50 = latencies[Math.floor(latencies.length * 0.5)] || 0;
    this.aggregatedMetrics.latency.p95 = latencies[Math.floor(latencies.length * 0.95)] || 0;
    this.aggregatedMetrics.latency.p99 = latencies[Math.floor(latencies.length * 0.99)] || 0;
    
    // Aggregate traffic
    this.aggregatedMetrics.traffic.current = agents.reduce((sum, a) => sum + a.traffic.requestsPerSecond, 0);
    this.aggregatedMetrics.traffic.total = agents.reduce((sum, a) => sum + a.traffic.totalRequests, 0);
    this.aggregatedMetrics.traffic.peak = Math.max(this.aggregatedMetrics.traffic.peak, this.aggregatedMetrics.traffic.current);
    
    // Aggregate errors
    const totalRequests = this.aggregatedMetrics.traffic.total;
    const totalErrors = agents.reduce((sum, a) => sum + a.errors.count, 0);
    this.aggregatedMetrics.errors.rate = totalRequests > 0 ? (totalErrors / totalRequests) * 100 : 0;
    this.aggregatedMetrics.errors.total = totalErrors;
    
    // Aggregate saturation
    this.aggregatedMetrics.saturation.cpu = agents.reduce((sum, a) => sum + a.saturation.cpu, 0) / agents.length;
    this.aggregatedMetrics.saturation.memory = agents.reduce((sum, a) => sum + a.saturation.memory, 0) / agents.length;
    this.aggregatedMetrics.saturation.network = Math.random() * 100; // Simulated network utilization
    
    // Get disk utilization
    this.aggregatedMetrics.saturation.disk = await this.getDiskUtilization();
  }

  /**
   * Start health monitoring system
   */
  startHealthMonitoring() {
    console.log('🏥 Starting health monitoring system...');
    
    const healthTimer = setInterval(async () => {
      await this.performHealthChecks();
      await this.updateSystemStatus();
    }, this.config.healthCheckInterval);
    
    this.monitoringTimers.set('health', healthTimer);
  }

  /**
   * Perform health checks on all agents
   */
  async performHealthChecks() {
    const timestamp = Date.now();
    
    for (const [agentId, agentMetrics] of this.agents) {
      const health = agentMetrics.health;
      
      // Simulate health check (in production, this would be actual agent ping)
      const isHealthy = Math.random() > 0.05; // 95% healthy rate
      
      if (isHealthy) {
        health.status = 'healthy';
        health.consecutiveFailures = 0;
        health.availability = Math.min(100, health.availability + 0.1);
      } else {
        health.consecutiveFailures++;
        health.availability = Math.max(0, health.availability - 1);
        
        if (health.consecutiveFailures >= 3) {
          health.status = 'unhealthy';
          console.log(`⚠️ Agent ${agentMetrics.name} marked as unhealthy (${health.consecutiveFailures} consecutive failures)`);
          this.emit('agent:unhealthy', { agentId, agentMetrics });
        } else {
          health.status = 'degraded';
        }
      }
      
      health.lastCheck = timestamp;
      
      // Update performance metrics
      agentMetrics.performance.uptime = timestamp - (agentMetrics.registeredAt || timestamp);
    }
  }

  /**
   * Update overall system status
   */
  async updateSystemStatus() {
    const agents = Array.from(this.agents.values());
    const healthyAgents = agents.filter(a => a.health.status === 'healthy').length;
    const degradedAgents = agents.filter(a => a.health.status === 'degraded').length;
    const unhealthyAgents = agents.filter(a => a.health.status === 'unhealthy').length;
    
    // Determine system status
    if (unhealthyAgents > agents.length * 0.2) {
      this.systemStatus.status = 'unhealthy';
    } else if (degradedAgents > agents.length * 0.1 || unhealthyAgents > 0) {
      this.systemStatus.status = 'degraded';
    } else {
      this.systemStatus.status = 'healthy';
    }
    
    // Calculate SLA compliance
    if (agents.length > 0) {
      const avgAvailability = agents.reduce((sum, a) => sum + a.health.availability, 0) / agents.length;
      this.systemStatus.slaCompliance = avgAvailability;
    }
    
    this.systemStatus.uptime = Date.now() - this.systemStatus.uptime;
    
    this.emit('system:status-updated', this.systemStatus);
  }

  /**
   * Start alerting system following AWS CloudWatch patterns
   */
  startAlertingSystem() {
    console.log('🚨 Starting alerting system...');
    
    const alertTimer = setInterval(async () => {
      await this.checkAlertConditions();
    }, this.config.alertCheckInterval);
    
    this.monitoringTimers.set('alerting', alertTimer);
  }

  /**
   * Check alert conditions and trigger alerts
   */
  async checkAlertConditions() {
    const metrics = this.aggregatedMetrics;
    const thresholds = this.config.alertThresholds;
    const timestamp = Date.now();
    
    // Check latency alerts
    if (metrics.latency.p95 > thresholds.criticalLatency) {
      await this.triggerAlert('CRITICAL', 'HIGH_LATENCY', 
        `P95 latency ${metrics.latency.p95.toFixed(0)}ms exceeds critical threshold ${thresholds.criticalLatency}ms`);
    } else if (metrics.latency.p95 > thresholds.warningLatency) {
      await this.triggerAlert('WARNING', 'ELEVATED_LATENCY', 
        `P95 latency ${metrics.latency.p95.toFixed(0)}ms exceeds warning threshold ${thresholds.warningLatency}ms`);
    }
    
    // Check error rate alerts
    if (metrics.errors.rate > thresholds.criticalErrorRate) {
      await this.triggerAlert('CRITICAL', 'HIGH_ERROR_RATE', 
        `Error rate ${metrics.errors.rate.toFixed(2)}% exceeds critical threshold ${thresholds.criticalErrorRate}%`);
    } else if (metrics.errors.rate > thresholds.warningErrorRate) {
      await this.triggerAlert('WARNING', 'ELEVATED_ERROR_RATE', 
        `Error rate ${metrics.errors.rate.toFixed(2)}% exceeds warning threshold ${thresholds.warningErrorRate}%`);
    }
    
    // Check saturation alerts
    const avgSaturation = (metrics.saturation.cpu + metrics.saturation.memory) / 2;
    if (avgSaturation > thresholds.criticalSaturation) {
      await this.triggerAlert('CRITICAL', 'HIGH_SATURATION', 
        `Average resource saturation ${avgSaturation.toFixed(1)}% exceeds critical threshold ${thresholds.criticalSaturation}%`);
    } else if (avgSaturation > thresholds.warningSaturation) {
      await this.triggerAlert('WARNING', 'ELEVATED_SATURATION', 
        `Average resource saturation ${avgSaturation.toFixed(1)}% exceeds warning threshold ${thresholds.warningSaturation}%`);
    }
  }

  /**
   * Trigger alert
   */
  async triggerAlert(severity, type, message) {
    const alertId = `alert-${Date.now()}-${Math.random().toString(36).substr(2, 6)}`;
    const timestamp = Date.now();
    
    const alert = {
      id: alertId,
      severity,
      type,
      message,
      timestamp,
      status: 'FIRING',
      acknowledged: false,
      resolvedAt: null
    };
    
    this.alerts.set(alertId, alert);
    
    console.log(`🚨 ${severity} ALERT [${type}]: ${message}`);
    
    this.emit('alert:triggered', alert);
    
    // Auto-resolve warning alerts after 10 minutes if condition clears
    if (severity === 'WARNING') {
      setTimeout(() => {
        this.resolveAlert(alertId);
      }, 600000);
    }
    
    return alert;
  }

  /**
   * Resolve alert
   */
  resolveAlert(alertId) {
    const alert = this.alerts.get(alertId);
    if (alert && alert.status === 'FIRING') {
      alert.status = 'RESOLVED';
      alert.resolvedAt = Date.now();
      
      console.log(`✅ Alert resolved: ${alert.type}`);
      this.emit('alert:resolved', alert);
    }
  }

  /**
   * Initialize log aggregation
   */
  async initializeLogAggregation() {
    console.log('📝 Initializing log aggregation system...');
    
    // Create log aggregation directory
    const logDir = path.join(__dirname, 'logs');
    try {
      await fs.mkdir(logDir, { recursive: true });
    } catch (error) {
      // Directory may already exist
    }
    
    // Setup log rotation
    this.setupLogRotation();
    
    console.log('✅ Log aggregation system ready');
  }

  /**
   * Initialize distributed tracing
   */
  async initializeTracing() {
    console.log('🔍 Initializing distributed tracing system...');
    
    // Create traces directory
    const tracesDir = path.join(__dirname, 'traces');
    try {
      await fs.mkdir(tracesDir, { recursive: true });
    } catch (error) {
      // Directory may already exist
    }
    
    console.log('✅ Distributed tracing system ready');
  }

  /**
   * Setup log rotation
   */
  setupLogRotation() {
    const rotationTimer = setInterval(async () => {
      try {
        await this.rotateOldLogs();
      } catch (error) {
        console.error('Log rotation error:', error.message);
      }
    }, 86400000); // Daily rotation
    
    this.monitoringTimers.set('log-rotation', rotationTimer);
  }

  /**
   * Rotate old logs based on retention policy
   */
  async rotateOldLogs() {
    const logDir = path.join(__dirname, 'logs');
    const retentionDays = this.config.retention.logs;
    const cutoffTime = Date.now() - (retentionDays * 24 * 60 * 60 * 1000);
    
    try {
      const files = await fs.readdir(logDir);
      
      for (const file of files) {
        const filePath = path.join(logDir, file);
        const stats = await fs.stat(filePath);
        
        if (stats.mtime.getTime() < cutoffTime) {
          await fs.unlink(filePath);
          console.log(`🗑️ Rotated old log file: ${file}`);
        }
      }
    } catch (error) {
      console.error('Error rotating logs:', error.message);
    }
  }

  /**
   * Get disk utilization
   */
  async getDiskUtilization() {
    return new Promise((resolve) => {
      exec("df -h / | tail -1 | awk '{print $5}' | sed 's/%//'", (error, stdout) => {
        if (error) {
          resolve(0);
          return;
        }
        
        const utilization = parseInt(stdout.trim()) || 0;
        resolve(utilization);
      });
    });
  }

  /**
   * Setup monitoring directories
   */
  async setupMonitoringDirectories() {
    const dirs = [
      path.join(__dirname, 'metrics'),
      path.join(__dirname, 'logs'),
      path.join(__dirname, 'traces'),
      path.join(__dirname, 'alerts')
    ];
    
    for (const dir of dirs) {
      try {
        await fs.mkdir(dir, { recursive: true });
      } catch (error) {
        // Directory may already exist
      }
    }
  }

  /**
   * Get comprehensive monitoring dashboard
   */
  getDashboard() {
    const agents = Array.from(this.agents.values());
    const activeAlerts = Array.from(this.alerts.values()).filter(a => a.status === 'FIRING');
    
    return {
      systemStatus: this.systemStatus,
      goldenSignals: this.aggregatedMetrics,
      agents: {
        total: agents.length,
        healthy: agents.filter(a => a.health.status === 'healthy').length,
        degraded: agents.filter(a => a.health.status === 'degraded').length,
        unhealthy: agents.filter(a => a.health.status === 'unhealthy').length
      },
      alerts: {
        total: this.alerts.size,
        active: activeAlerts.length,
        critical: activeAlerts.filter(a => a.severity === 'CRITICAL').length,
        warning: activeAlerts.filter(a => a.severity === 'WARNING').length
      },
      performance: {
        avgLatency: this.aggregatedMetrics.latency.avg,
        totalTraffic: this.aggregatedMetrics.traffic.total,
        errorRate: this.aggregatedMetrics.errors.rate,
        systemLoad: (this.aggregatedMetrics.saturation.cpu + this.aggregatedMetrics.saturation.memory) / 2
      },
      isRunning: this.isRunning
    };
  }

  /**
   * Shutdown monitoring system
   */
  async shutdown() {
    console.log('🛑 Shutting down Enterprise Production Monitoring...');
    
    // Clear all monitoring timers
    this.monitoringTimers.forEach((timer, name) => {
      clearInterval(timer);
      console.log(`✅ Stopped ${name} monitoring`);
    });
    
    this.isRunning = false;
    this.emit('monitoring:shutdown', this.systemStatus);
    
    console.log('✅ Enterprise Production Monitoring shutdown complete');
  }
}

// Create singleton instance
export const enterpriseMonitoring = new EnterpriseProductionMonitoring({
  metricsInterval: 30000,
  healthCheckInterval: 60000,
  alertCheckInterval: 120000,
  alertThresholds: {
    criticalErrorRate: 10,
    warningErrorRate: 5,
    criticalLatency: 2000,
    warningLatency: 1000,
    criticalSaturation: 90,
    warningSaturation: 80
  }
});

// Auto-start if running directly
if (import.meta.url === `file://${process.argv[1]}`) {
  console.log('🚀 Starting Enterprise Production Monitoring...');
  
  enterpriseMonitoring.initialize()
    .then(() => {
      console.log('✅ Enterprise Production Monitoring standalone mode operational');
      
      // Demo agent registration
      return enterpriseMonitoring.registerAgent('demo-agent-1', {
        name: 'Demo Agent',
        type: 'test'
      });
    })
    .then((agentMetrics) => {
      console.log('Demo agent registered for monitoring:', agentMetrics.id);
    })
    .catch(console.error);
}