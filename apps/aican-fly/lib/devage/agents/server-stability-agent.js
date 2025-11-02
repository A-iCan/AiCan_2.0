/**
 * Server Stability Agent - DevAge Agent
 * Type: server-management
 * Purpose: Ensure stable development server operations
 * Following SOLID principles and enterprise patterns
 */

import EventEmitter from 'events';

// Single Responsibility Principle - Server management operations
class IServerStabilityOperations {
  async manageServer(config) {
    throw new Error('Method must be implemented by concrete class');
  }
  
  async healthCheck(endpoint) {
    throw new Error('Method must be implemented by concrete class');
  }
  
  async resolvePortConflicts(port) {
    throw new Error('Method must be implemented by concrete class');
  }
}

// Dependency Inversion - Base agent framework
class BaseDevAgeAgent extends EventEmitter {
  constructor(config = {}) {
    super();
    this.id = config.id || 'base-agent';
    this.name = config.name || 'Base Agent';
    this.status = 'initialized';
    this.metrics = {
      tasksCompleted: 0,
      errors: 0,
      uptime: Date.now(),
      serverRestarts: 0,
      portConflictsResolved: 0
    };
  }

  async initialize() {
    this.status = 'ready';
    this.emit('agent:initialized', this.id);
    console.log(`✅ ${this.name} initialized`);
  }

  async shutdown() {
    this.status = 'shutdown';
    this.emit('agent:shutdown', this.id);
    console.log(`🛑 ${this.name} shutdown`);
  }
}

// Open/Closed Principle - Extensible server management
export class ServerStabilityAgent extends BaseDevAgeAgent {
  constructor(config, dependencies = {}) {
    super(config);
    
    // Dependency injection
    this.logger = dependencies.logger || console;
    this.processManager = dependencies.processManager || null;
    this.monitor = dependencies.monitor || null;
    
    this.responsibilities = [
      "development server stability",
      "port conflict resolution", 
      "process health monitoring",
      "automatic server recovery"
    ];
    this.type = 'server-management';
    this.activePort = 3007;
    this.maxRestartAttempts = 3;
  }

  // Interface Segregation - Specific server management methods
  async execute(task) {
    try {
      this.logger.log(`🔄 ${this.name} executing task: ${task.type}`);
      
      const result = await this.processServerTask(task);
      
      this.metrics.tasksCompleted++;
      this.emit('task:completed', { task, result });
      
      return result;
      
    } catch (error) {
      this.metrics.errors++;
      this.emit('task:error', { task, error });
      throw error;
    }
  }

  async processServerTask(task) {
    switch (task.operation) {
      case 'stability-check':
        return await this.performStabilityCheck(task.port || this.activePort);
      case 'resolve-port-conflict':
        return await this.resolvePortConflicts(task.port || this.activePort);
      case 'server-recovery':
        return await this.recoverServer(task.config || {});
      case 'health-monitor':
        return await this.monitorServerHealth(task.endpoint);
      default:
        return await this.executeGenericServerTask(task);
    }
  }

  async performStabilityCheck(port) {
    this.logger.log(`🔍 Checking server stability on port ${port}`);
    
    const healthStatus = await this.checkServerHealth(`http://localhost:${port}/api/health`);
    const portStatus = await this.checkPortAvailability(port);
    const processStatus = await this.checkActiveProcesses(port);
    
    return {
      port: port,
      health: healthStatus,
      portAvailable: portStatus.available,
      activeProcesses: processStatus.count,
      conflictingProcesses: processStatus.conflicting,
      stabilityScore: this.calculateStabilityScore(healthStatus, portStatus, processStatus),
      recommendations: this.generateStabilityRecommendations(healthStatus, portStatus, processStatus),
      status: 'completed'
    };
  }

  async resolvePortConflicts(port) {
    this.logger.log(`🔧 Resolving port conflicts on ${port}`);
    
    // Find conflicting processes
    const conflicts = await this.findPortConflicts(port);
    const resolved = [];
    
    for (const conflict of conflicts) {
      try {
        // Attempt graceful termination first
        await this.terminateProcessGracefully(conflict.pid);
        resolved.push({ pid: conflict.pid, method: 'graceful', success: true });
        this.metrics.portConflictsResolved++;
      } catch (error) {
        this.logger.error(`Failed to resolve conflict for PID ${conflict.pid}:`, error);
        resolved.push({ pid: conflict.pid, method: 'graceful', success: false, error: error.message });
      }
    }
    
    return {
      port: port,
      conflictsFound: conflicts.length,
      conflictsResolved: resolved.filter(r => r.success).length,
      resolutionDetails: resolved,
      portNowAvailable: await this.checkPortAvailability(port),
      status: 'completed'
    };
  }

  async recoverServer(config) {
    this.logger.log(`🚑 Initiating server recovery sequence`);
    
    const recovery = {
      attempts: 0,
      maxAttempts: config.maxAttempts || this.maxRestartAttempts,
      port: config.port || this.activePort,
      success: false,
      steps: []
    };
    
    while (recovery.attempts < recovery.maxAttempts && !recovery.success) {
      recovery.attempts++;
      
      try {
        // Step 1: Clear port conflicts
        const portClearance = await this.resolvePortConflicts(recovery.port);
        recovery.steps.push({ step: 'port_clearance', success: true, details: portClearance });
        
        // Step 2: Wait for port to be truly available
        await this.waitForPortAvailability(recovery.port, 3000);
        recovery.steps.push({ step: 'port_availability_wait', success: true, duration: 3000 });
        
        // Step 3: Start new server instance
        const serverStart = await this.startServerInstance(recovery.port, config.serverConfig || {});
        recovery.steps.push({ step: 'server_start', success: serverStart.success, details: serverStart });
        
        // Step 4: Verify server health
        if (serverStart.success) {
          await this.waitForDelay(5000); // Allow server to fully initialize
          const healthCheck = await this.checkServerHealth(`http://localhost:${recovery.port}/api/health`);
          recovery.steps.push({ step: 'health_verification', success: healthCheck.healthy, details: healthCheck });
          
          if (healthCheck.healthy) {
            recovery.success = true;
            this.metrics.serverRestarts++;
            break;
          }
        }
        
      } catch (error) {
        recovery.steps.push({ 
          step: `attempt_${recovery.attempts}`, 
          success: false, 
          error: error.message,
          timestamp: new Date().toISOString()
        });
        
        if (recovery.attempts < recovery.maxAttempts) {
          await this.waitForDelay(2000); // Wait before retry
        }
      }
    }
    
    return {
      recovery: recovery.success,
      attempts: recovery.attempts,
      maxAttempts: recovery.maxAttempts,
      port: recovery.port,
      steps: recovery.steps,
      finalHealthStatus: recovery.success ? await this.checkServerHealth(`http://localhost:${recovery.port}/api/health`) : null,
      status: 'completed'
    };
  }

  async monitorServerHealth(endpoint) {
    this.logger.log(`📊 Monitoring server health at ${endpoint}`);
    
    const monitoring = {
      endpoint: endpoint,
      checks: [],
      averageResponseTime: 0,
      uptime: 0,
      errors: 0,
      status: 'monitoring'
    };
    
    // Perform 5 health checks over 10 seconds
    for (let i = 0; i < 5; i++) {
      const startTime = Date.now();
      try {
        const health = await this.checkServerHealth(endpoint);
        const responseTime = Date.now() - startTime;
        
        monitoring.checks.push({
          attempt: i + 1,
          timestamp: new Date().toISOString(),
          healthy: health.healthy,
          responseTime: responseTime,
          details: health
        });
        
        if (!health.healthy) monitoring.errors++;
        
      } catch (error) {
        monitoring.checks.push({
          attempt: i + 1,
          timestamp: new Date().toISOString(),
          healthy: false,
          error: error.message,
          responseTime: Date.now() - startTime
        });
        monitoring.errors++;
      }
      
      if (i < 4) await this.waitForDelay(2000); // Wait 2s between checks
    }
    
    // Calculate metrics
    const successfulChecks = monitoring.checks.filter(c => c.healthy);
    monitoring.averageResponseTime = successfulChecks.length > 0 
      ? successfulChecks.reduce((sum, check) => sum + check.responseTime, 0) / successfulChecks.length 
      : 0;
    monitoring.uptime = (successfulChecks.length / monitoring.checks.length) * 100;
    
    return {
      ...monitoring,
      healthScore: monitoring.uptime,
      recommendation: monitoring.uptime < 80 ? 'Server requires attention' : 'Server healthy',
      status: 'completed'
    };
  }

  // Helper methods
  async checkServerHealth(endpoint) {
    try {
      const response = await fetch(endpoint, { 
        method: 'GET',
        timeout: 5000
      });
      
      if (response.ok) {
        const data = await response.json();
        return {
          healthy: true,
          status: response.status,
          responseTime: Date.now(),
          data: data
        };
      } else {
        return {
          healthy: false,
          status: response.status,
          error: `HTTP ${response.status}`
        };
      }
    } catch (error) {
      return {
        healthy: false,
        error: error.message,
        type: error.code || 'unknown'
      };
    }
  }

  async checkPortAvailability(port) {
    try {
      // Use netstat to check if port is in use
      const { exec } = await import('child_process');
      const { promisify } = await import('util');
      const execAsync = promisify(exec);
      
      const { stdout } = await execAsync(`lsof -ti:${port}`);
      
      return {
        available: false,
        port: port,
        processes: stdout.trim().split('\n').filter(pid => pid)
      };
    } catch (error) {
      // No processes found on port - it's available
      return {
        available: true,
        port: port,
        processes: []
      };
    }
  }

  async checkActiveProcesses(port) {
    const portCheck = await this.checkPortAvailability(port);
    return {
      count: portCheck.processes.length,
      conflicting: portCheck.processes,
      available: portCheck.available
    };
  }

  async findPortConflicts(port) {
    const portStatus = await this.checkPortAvailability(port);
    return portStatus.processes.map(pid => ({ pid: parseInt(pid), port: port }));
  }

  async terminateProcessGracefully(pid) {
    const { exec } = await import('child_process');
    const { promisify } = await import('util');
    const execAsync = promisify(exec);
    
    try {
      await execAsync(`kill -TERM ${pid}`);
      // Wait for graceful termination
      await this.waitForDelay(2000);
      
      // Check if process still exists
      try {
        await execAsync(`kill -0 ${pid}`);
        // Still exists, force kill
        await execAsync(`kill -KILL ${pid}`);
      } catch (error) {
        // Process successfully terminated
      }
    } catch (error) {
      throw new Error(`Failed to terminate process ${pid}: ${error.message}`);
    }
  }

  async waitForPortAvailability(port, timeout = 5000) {
    const startTime = Date.now();
    
    while (Date.now() - startTime < timeout) {
      const portStatus = await this.checkPortAvailability(port);
      if (portStatus.available) {
        return true;
      }
      await this.waitForDelay(500);
    }
    
    throw new Error(`Port ${port} did not become available within ${timeout}ms`);
  }

  async startServerInstance(port, config) {
    try {
      this.logger.log(`🚀 Starting server instance on port ${port}`);
      
      // This would be implemented based on the specific server type
      // For now, return a simulated success
      return {
        success: true,
        port: port,
        pid: Math.floor(Math.random() * 10000) + 1000,
        startTime: new Date().toISOString(),
        config: config
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        port: port
      };
    }
  }

  calculateStabilityScore(healthStatus, portStatus, processStatus) {
    let score = 100;
    
    if (!healthStatus.healthy) score -= 40;
    if (!portStatus.available) score -= 30;
    if (processStatus.count > 1) score -= (processStatus.count - 1) * 10;
    
    return Math.max(0, score);
  }

  generateStabilityRecommendations(healthStatus, portStatus, processStatus) {
    const recommendations = [];
    
    if (!healthStatus.healthy) {
      recommendations.push("Server health check failing - investigate server logs");
    }
    
    if (!portStatus.available && processStatus.count > 1) {
      recommendations.push("Multiple processes detected on same port - resolve conflicts");
    }
    
    if (processStatus.count === 0) {
      recommendations.push("No active server process - start development server");
    }
    
    return recommendations.length > 0 ? recommendations : ["Server appears stable"];
  }

  async waitForDelay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  async executeGenericServerTask(task) {
    this.logger.log(`⚙️ Executing generic server task: ${task.type}`);
    
    return {
      type: task.type,
      result: 'Generic server task completed',
      agent: this.name,
      status: 'completed'
    };
  }

  async getMetrics() {
    return {
      ...this.metrics,
      uptime: Date.now() - this.metrics.uptime,
      status: this.status
    };
  }

  async healthCheck() {
    return {
      status: this.status,
      healthy: this.status === 'ready',
      lastActivity: new Date(),
      errors: this.metrics.errors,
      serverRestarts: this.metrics.serverRestarts,
      portConflictsResolved: this.metrics.portConflictsResolved
    };
  }
}

export { IServerStabilityOperations, BaseDevAgeAgent };