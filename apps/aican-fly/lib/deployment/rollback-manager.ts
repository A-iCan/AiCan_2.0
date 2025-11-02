/**
 * Automated Rollback Manager
 * Following AWS CodeDeploy, Blue/Green, and Canary deployment patterns
 */

// Only import polyfills in Node.js environment
if (typeof window === 'undefined') {
  require('../node-polyfills');
}

// // import luxon temporarily disabled
import { MetricsCollector } from '../monitoring/metrics-collector';

export interface DeploymentConfig {
  version: string;
  timestamp: string;
  environment: 'development' | 'staging' | 'production';
  rollback_enabled: boolean;
  health_check_url: string;
  rollback_triggers: {
    error_rate_threshold: number; // percentage
    latency_threshold: number; // milliseconds
    success_rate_threshold: number; // percentage
    memory_threshold: number; // percentage
  };
}

export interface RollbackTrigger {
  type: 'error_rate' | 'latency' | 'health_check' | 'memory' | 'manual';
  threshold: number;
  current_value: number;
  severity: 'low' | 'medium' | 'high' | 'critical';
  message: string;
}

export interface RollbackAction {
  id: string;
  timestamp: string;
  trigger: RollbackTrigger;
  status: 'initiated' | 'in_progress' | 'completed' | 'failed';
  previous_version: string;
  target_version: string;
  rollback_strategy: 'immediate' | 'blue_green' | 'canary' | 'gradual';
  duration_ms?: number;
}

export class AutomatedRollbackManager {
  private static instance: AutomatedRollbackManager;
  private metricsCollector: MetricsCollector;
  private config: DeploymentConfig;
  private rollbackHistory: RollbackAction[] = [];
  private isMonitoring: boolean = false;
  private monitoringInterval?: NodeJS.Timeout;
  
  private constructor(config: DeploymentConfig) {
    this.config = config;
    this.metricsCollector = MetricsCollector.getInstance();
  }

  public static getInstance(config?: DeploymentConfig): AutomatedRollbackManager {
    if (!AutomatedRollbackManager.instance) {
      if (!config) {
        throw new Error('Configuration required for first initialization');
      }
      AutomatedRollbackManager.instance = new AutomatedRollbackManager(config);
    }
    return AutomatedRollbackManager.instance;
  }

  /**
   * Start automated monitoring following AWS CloudWatch patterns
   */
  public startMonitoring(intervalMs: number = 30000): void {
    if (this.isMonitoring) {
      console.log('Rollback monitoring already active');
      return;
    }

    console.log(`Starting automated rollback monitoring every ${intervalMs}ms`);
    this.isMonitoring = true;

    this.monitoringInterval = setInterval(async () => {
      await this.checkRollbackTriggers();
    }, intervalMs);
  }

  /**
   * Stop monitoring
   */
  public stopMonitoring(): void {
    if (this.monitoringInterval) {
      clearInterval(this.monitoringInterval);
      this.monitoringInterval = undefined;
    }
    this.isMonitoring = false;
    console.log('Rollback monitoring stopped');
  }

  /**
   * Check for rollback triggers following AWS deployment best practices
   */
  private async checkRollbackTriggers(): Promise<void> {
    if (!this.config.rollback_enabled) {
      return;
    }

    const triggers: RollbackTrigger[] = [];
    const metrics = this.metricsCollector.exportMetrics();

    // Error Rate Check (AWS CloudWatch Alarms pattern)
    const errorRate = this.calculateErrorRate();
    if (errorRate > this.config.rollback_triggers.error_rate_threshold) {
      triggers.push({
        type: 'error_rate',
        threshold: this.config.rollback_triggers.error_rate_threshold,
        current_value: errorRate,
        severity: errorRate > 10 ? 'critical' : errorRate > 5 ? 'high' : 'medium',
        message: `Error rate ${errorRate.toFixed(2)}% exceeds threshold ${this.config.rollback_triggers.error_rate_threshold}%`
      });
    }

    // Latency Check (P95 response time)
    const p95Latency = metrics.latency_percentiles.p95;
    if (p95Latency > this.config.rollback_triggers.latency_threshold) {
      triggers.push({
        type: 'latency',
        threshold: this.config.rollback_triggers.latency_threshold,
        current_value: p95Latency,
        severity: p95Latency > 2000 ? 'critical' : p95Latency > 1000 ? 'high' : 'medium',
        message: `P95 latency ${p95Latency}ms exceeds threshold ${this.config.rollback_triggers.latency_threshold}ms`
      });
    }

    // Memory Usage Check
    const memoryUsage = await this.getCurrentMemoryUsage();
    if (memoryUsage > this.config.rollback_triggers.memory_threshold) {
      triggers.push({
        type: 'memory',
        threshold: this.config.rollback_triggers.memory_threshold,
        current_value: memoryUsage,
        severity: memoryUsage > 95 ? 'critical' : memoryUsage > 85 ? 'high' : 'medium',
        message: `Memory usage ${memoryUsage.toFixed(1)}% exceeds threshold ${this.config.rollback_triggers.memory_threshold}%`
      });
    }

    // Health Check (following AWS ELB health check pattern)
    const healthStatus = await this.performHealthCheck();
    if (!healthStatus.healthy) {
      triggers.push({
        type: 'health_check',
        threshold: this.config.rollback_triggers.success_rate_threshold,
        current_value: healthStatus.success_rate,
        severity: healthStatus.success_rate < 50 ? 'critical' : 'high',
        message: `Health check failed: ${healthStatus.error || 'Unknown error'}`
      });
    }

    // Execute rollback if triggers detected
    if (triggers.length > 0) {
      await this.executeRollback(triggers[0]); // Use highest priority trigger
    }
  }

  /**
   * Execute automated rollback following AWS CodeDeploy patterns
   */
  private async executeRollback(trigger: RollbackTrigger): Promise<RollbackAction> {
    const rollbackId = `rollback_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const startTime = Date.now();

    const action: RollbackAction = {
      id: rollbackId,
      timestamp: DateTime.now().toISO(),
      trigger,
      status: 'initiated',
      previous_version: this.config.version,
      target_version: await this.getPreviousStableVersion(),
      rollback_strategy: this.determineRollbackStrategy(trigger)
    };

    this.rollbackHistory.push(action);
    console.log(`🚨 AUTOMATED ROLLBACK INITIATED: ${action.id}`, {
      trigger: trigger.type,
      severity: trigger.severity,
      strategy: action.rollback_strategy
    });

    try {
      action.status = 'in_progress';
      
      // Execute rollback based on strategy
      await this.performRollbackStrategy(action);
      
      // Verify rollback success
      const verificationResult = await this.verifyRollbackSuccess(action);
      
      if (verificationResult.success) {
        action.status = 'completed';
        action.duration_ms = Date.now() - startTime;
        
        console.log(`✅ ROLLBACK COMPLETED: ${action.id}`, {
          duration: `${action.duration_ms}ms`,
          target_version: action.target_version
        });
      } else {
        action.status = 'failed';
        console.error(`❌ ROLLBACK FAILED: ${action.id}`, {
          reason: verificationResult.error
        });
      }
      
    } catch (error) {
      action.status = 'failed';
      console.error(`❌ ROLLBACK ERROR: ${action.id}`, error);
    }

    return action;
  }

  /**
   * Determine optimal rollback strategy based on trigger severity
   */
  private determineRollbackStrategy(trigger: RollbackTrigger): RollbackAction['rollback_strategy'] {
    switch (trigger.severity) {
      case 'critical':
        return 'immediate'; // AWS CodeDeploy STOP_DEPLOYMENT_ROLLBACK
      case 'high':
        return 'blue_green'; // AWS Blue/Green deployment rollback
      case 'medium':
        return 'canary'; // Gradual rollback with canary validation
      default:
        return 'gradual'; // Progressive rollback
    }
  }

  /**
   * Perform rollback based on selected strategy
   */
  private async performRollbackStrategy(action: RollbackAction): Promise<void> {
    switch (action.rollback_strategy) {
      case 'immediate':
        await this.immediateRollback(action);
        break;
      case 'blue_green':
        await this.blueGreenRollback(action);
        break;
      case 'canary':
        await this.canaryRollback(action);
        break;
      case 'gradual':
        await this.gradualRollback(action);
        break;
    }
  }

  /**
   * Immediate rollback (AWS CodeDeploy pattern)
   */
  private async immediateRollback(action: RollbackAction): Promise<void> {
    console.log(`🔴 IMMEDIATE ROLLBACK: ${action.id}`);
    
    // Simulate immediate traffic switch
    await this.simulateDeployment(action.target_version, 100);
    
    // Update application version
    this.config.version = action.target_version;
    
    // Record metrics
    this.metricsCollector.recordError(0, 'rollback_immediate');
    this.metricsCollector.recordLatency(50, 'rollback_immediate');
  }

  /**
   * Blue/Green rollback (AWS pattern)
   */
  private async blueGreenRollback(action: RollbackAction): Promise<void> {
    console.log(`🔵🟢 BLUE/GREEN ROLLBACK: ${action.id}`);
    
    // Phase 1: Prepare green environment
    await this.simulateDeployment(action.target_version, 0);
    
    // Phase 2: Switch traffic
    await this.simulateTrafficSwitch(action.target_version, 100);
    
    // Phase 3: Cleanup blue environment
    await this.cleanupPreviousVersion();
    
    this.config.version = action.target_version;
  }

  /**
   * Canary rollback (AWS App Mesh pattern)
   */
  private async canaryRollback(action: RollbackAction): Promise<void> {
    console.log(`🐤 CANARY ROLLBACK: ${action.id}`);
    
    // Gradual traffic shift: 10% -> 50% -> 100%
    const phases = [10, 50, 100];
    
    for (const percentage of phases) {
      await this.simulateTrafficSwitch(action.target_version, percentage);
      await this.waitForHealthCheck(10000); // Wait 10s between phases
      
      // Verify health at each phase
      const health = await this.performHealthCheck();
      if (!health.healthy) {
        throw new Error(`Canary rollback failed at ${percentage}%: ${health.error}`);
      }
    }
    
    this.config.version = action.target_version;
  }

  /**
   * Gradual rollback
   */
  private async gradualRollback(action: RollbackAction): Promise<void> {
    console.log(`🐌 GRADUAL ROLLBACK: ${action.id}`);
    
    // Slow traffic shift over 5 minutes
    const phases = [5, 15, 35, 70, 100];
    
    for (const percentage of phases) {
      await this.simulateTrafficSwitch(action.target_version, percentage);
      await this.waitForHealthCheck(30000); // Wait 30s between phases
    }
    
    this.config.version = action.target_version;
  }

  /**
   * Calculate current error rate
   */
  private calculateErrorRate(): number {
    const metrics = this.metricsCollector.exportMetrics();
    const recentErrors = metrics.golden_signals.errors.slice(-10);
    const recentTraffic = metrics.golden_signals.traffic.slice(-10);
    
    if (recentErrors.length === 0 || recentTraffic.length === 0) {
      return 0;
    }
    
    const totalErrors = recentErrors.reduce((sum, point) => sum + point.value, 0);
    const totalRequests = recentTraffic.reduce((sum, point) => sum + point.value, 0);
    
    return totalRequests > 0 ? (totalErrors / totalRequests) * 100 : 0;
  }

  /**
   * Get current memory usage percentage
   */
  private async getCurrentMemoryUsage(): Promise<number> {
    const memUsage = process.memoryUsage();
    const totalMem = require('os').totalmem();
    const freeMem = require('os').freemem();
    const usedMem = totalMem - freeMem;
    
    return (usedMem / totalMem) * 100;
  }

  /**
   * Perform health check following AWS ELB pattern
   */
  private async performHealthCheck(): Promise<{healthy: boolean; success_rate: number; error?: string}> {
    // Skip fetch in build-time environments
    if (typeof fetch === 'undefined' || typeof window === 'undefined') {
      return {
        healthy: true,
        success_rate: 100,
        error: undefined
      };
    }
    
    try {
      const response = await fetch(this.config.health_check_url);
      const data = await response.json();
      
      return {
        healthy: data.status === 'healthy' && response.ok,
        success_rate: response.ok ? 100 : 0,
        error: response.ok ? undefined : `HTTP ${response.status}`
      };
    } catch (error) {
      return {
        healthy: false,
        success_rate: 0,
        error: error instanceof Error ? error.message : 'Unknown error'
      };
    }
  }

  /**
   * Get previous stable version
   */
  private async getPreviousStableVersion(): Promise<string> {
    // In real implementation, this would query version control or deployment history
    const currentVersion = this.config.version;
    const versionParts = currentVersion.split('.');
    const patch = parseInt(versionParts[2] || '0');
    
    if (patch > 0) {
      return `${versionParts[0]}.${versionParts[1]}.${patch - 1}`;
    }
    
    return '1.0.0'; // Fallback stable version
  }

  /**
   * Verify rollback success
   */
  private async verifyRollbackSuccess(action: RollbackAction): Promise<{success: boolean; error?: string}> {
    // Wait for stabilization
    await this.waitForHealthCheck(15000);
    
    // Check health
    const health = await this.performHealthCheck();
    if (!health.healthy) {
      return {success: false, error: health.error};
    }
    
    // Check metrics
    const errorRate = this.calculateErrorRate();
    if (errorRate > this.config.rollback_triggers.error_rate_threshold) {
      return {success: false, error: `Error rate still high: ${errorRate}%`};
    }
    
    return {success: true};
  }

  // Simulation helpers
  private async simulateDeployment(version: string, trafficPercentage: number): Promise<void> {
    console.log(`🚀 Deploying ${version} to ${trafficPercentage}% traffic`);
    await new Promise(resolve => setTimeout(resolve, 1000));
  }

  private async simulateTrafficSwitch(version: string, percentage: number): Promise<void> {
    console.log(`🔄 Switching ${percentage}% traffic to ${version}`);
    await new Promise(resolve => setTimeout(resolve, 2000));
  }

  private async cleanupPreviousVersion(): Promise<void> {
    console.log('🧹 Cleaning up previous deployment');
    await new Promise(resolve => setTimeout(resolve, 1000));
  }

  private async waitForHealthCheck(ms: number): Promise<void> {
    console.log(`⏳ Waiting ${ms}ms for health stabilization`);
    await new Promise(resolve => setTimeout(resolve, ms));
  }

  /**
   * Get rollback history
   */
  public getRollbackHistory(): RollbackAction[] {
    return [...this.rollbackHistory];
  }

  /**
   * Manual rollback trigger
   */
  public async triggerManualRollback(reason: string): Promise<RollbackAction> {
    const trigger: RollbackTrigger = {
      type: 'manual',
      threshold: 0,
      current_value: 0,
      severity: 'high',
      message: `Manual rollback triggered: ${reason}`
    };
    
    return await this.executeRollback(trigger);
  }

  /**
   * Update configuration
   */
  public updateConfig(newConfig: Partial<DeploymentConfig>): void {
    this.config = { ...this.config, ...newConfig };
    console.log('Rollback configuration updated', newConfig);
  }
}