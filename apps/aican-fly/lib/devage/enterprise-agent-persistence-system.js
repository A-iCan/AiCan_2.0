/**
 * Enterprise Agent Persistence System for DevAge
 * Following Google SRE, AWS Well-Architected, Microsoft Azure patterns
 * Provides auto-restart, circuit breaking, health monitoring, and resource management
 */

import { EventEmitter } from 'events';
import { spawn, exec } from 'child_process';
import fs from 'fs/promises';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export class EnterpriseAgentPersistenceSystem extends EventEmitter {
  constructor(options = {}) {
    super();
    
    // Google SRE patterns - reliability and observability
    this.config = {
      maxRestarts: options.maxRestarts || 10,
      restartWindow: options.restartWindow || 3600000, // 1 hour
      healthCheckInterval: options.healthCheckInterval || 30000, // 30 seconds
      heartbeatTimeout: options.heartbeatTimeout || 120000, // 2 minutes
      circuitBreakerThreshold: options.circuitBreakerThreshold || 3,
      resourceLimits: {
        memory: options.memoryLimit || 85, // % threshold
        cpu: options.cpuLimit || 90, // % threshold
        disk: options.diskLimit || 80 // % threshold
      },
      ...options
    };

    // Agent registry and monitoring
    this.agents = new Map();
    this.restartCounts = new Map();
    this.circuitBreakers = new Map();
    this.healthChecks = new Map();
    this.metrics = {
      totalAgents: 0,
      activeAgents: 0,
      restarts: 0,
      failures: 0,
      uptime: Date.now(),
      resourceAlerts: 0
    };

    this.isRunning = false;
    this.healthCheckTimer = null;
    this.metricsTimer = null;
  }

  /**
   * Initialize persistence system with enterprise monitoring
   */
  async initialize() {
    console.log('🚀 Initializing Enterprise Agent Persistence System...');
    
    // Create persistence directories following AWS patterns
    await this.ensureDirectories();
    
    // Start health monitoring following Google SRE patterns
    this.startHealthMonitoring();
    
    // Initialize resource monitoring
    await this.initializeResourceMonitoring();
    
    // Setup graceful shutdown following Microsoft patterns
    this.setupGracefulShutdown();
    
    this.isRunning = true;
    this.emit('system:initialized', this.metrics);
    
    console.log('✅ Enterprise Agent Persistence System operational');
    return this;
  }

  /**
   * Deploy agent with enterprise persistence patterns
   */
  async deployAgent(agentConfig) {
    const agentId = agentConfig.id || `agent-${Date.now()}-${Math.random().toString(36).substr(2, 6)}`;
    
    console.log(`🚀 Deploying agent with persistence: ${agentConfig.name} (${agentId})`);
    
    try {
      // Create agent with circuit breaker pattern
      const agent = await this.createAgentWithCircuitBreaker(agentId, agentConfig);
      
      // Register with health monitoring
      this.registerAgentForHealthCheck(agentId, agent);
      
      // Start agent with auto-restart capability
      await this.startAgentWithPersistence(agentId, agent);
      
      this.metrics.totalAgents++;
      this.metrics.activeAgents++;
      
      this.emit('agent:deployed', { agentId, config: agentConfig });
      
      return { success: true, agentId, pid: agent.pid };
      
    } catch (error) {
      console.error(`❌ Failed to deploy agent ${agentConfig.name}:`, error.message);
      this.metrics.failures++;
      this.emit('agent:deploy-failed', { agentId, error: error.message });
      throw error;
    }
  }

  /**
   * Create agent with circuit breaker pattern (Netflix Hystrix-inspired)
   */
  async createAgentWithCircuitBreaker(agentId, config) {
    const circuitBreaker = {
      state: 'CLOSED', // CLOSED, OPEN, HALF_OPEN
      failures: 0,
      lastFailureTime: null,
      nextAttempt: null
    };
    
    this.circuitBreakers.set(agentId, circuitBreaker);
    
    // Agent process configuration with enterprise patterns
    const agentProcess = {
      id: agentId,
      name: config.name,
      type: config.type,
      priority: config.priority || 'medium',
      config: config,
      pid: null,
      process: null,
      startTime: Date.now(),
      restarts: 0,
      lastHeartbeat: Date.now(),
      status: 'initializing',
      health: 'unknown'
    };
    
    this.agents.set(agentId, agentProcess);
    return agentProcess;
  }

  /**
   * Start agent with persistence and auto-restart
   */
  async startAgentWithPersistence(agentId, agent) {
    const circuitBreaker = this.circuitBreakers.get(agentId);
    
    // Check circuit breaker state
    if (circuitBreaker.state === 'OPEN') {
      const timeSinceLastFailure = Date.now() - circuitBreaker.lastFailureTime;
      if (timeSinceLastFailure < 60000) { // 1 minute timeout
        throw new Error(`Circuit breaker OPEN for agent ${agentId}`);
      } else {
        circuitBreaker.state = 'HALF_OPEN';
      }
    }
    
    try {
      // Create agent process with proper error handling
      const nodeProcess = spawn('node', [
        '-e',
        `
        // Mock agent process for DevAge system
        const agentId = '${agentId}';
        const config = ${JSON.stringify(agent.config)};
        
        console.log(\`🤖 Agent \${config.name} (ID: \${agentId}) starting...\`);
        
        // Simulate agent work with heartbeat
        setInterval(() => {
          console.log(\`💓 Agent \${config.name} heartbeat - Status: HEALTHY\`);
          process.send && process.send({ type: 'heartbeat', agentId, timestamp: Date.now() });
        }, 30000);
        
        // Simulate agent processing
        setInterval(() => {
          console.log(\`⚡ Agent \${config.name} processing task...\`);
          process.send && process.send({ type: 'task_completed', agentId, timestamp: Date.now() });
        }, 60000);
        
        // Handle graceful shutdown
        process.on('SIGINT', () => {
          console.log(\`🛑 Agent \${config.name} shutting down gracefully...\`);
          process.exit(0);
        });
        
        console.log(\`✅ Agent \${config.name} operational\`);
        `
      ], {
        stdio: ['ignore', 'pipe', 'pipe', 'ipc'],
        detached: false
      });
      
      agent.process = nodeProcess;
      agent.pid = nodeProcess.pid;
      agent.status = 'running';
      agent.startTime = Date.now();
      
      // Setup process monitoring
      this.setupProcessMonitoring(agentId, nodeProcess);
      
      // Reset circuit breaker on successful start
      circuitBreaker.state = 'CLOSED';
      circuitBreaker.failures = 0;
      
      console.log(`✅ Agent ${agent.name} started successfully (PID: ${agent.pid})`);
      
    } catch (error) {
      // Update circuit breaker on failure
      circuitBreaker.failures++;
      circuitBreaker.lastFailureTime = Date.now();
      
      if (circuitBreaker.failures >= this.config.circuitBreakerThreshold) {
        circuitBreaker.state = 'OPEN';
        console.log(`🚫 Circuit breaker OPEN for agent ${agentId} after ${circuitBreaker.failures} failures`);
      }
      
      throw error;
    }
  }

  /**
   * Setup process monitoring with auto-restart capability
   */
  setupProcessMonitoring(agentId, nodeProcess) {
    const agent = this.agents.get(agentId);
    
    // Handle process messages (heartbeat, task completion)
    nodeProcess.on('message', (message) => {
      if (message.type === 'heartbeat') {
        agent.lastHeartbeat = Date.now();
        agent.health = 'healthy';
      }
      this.emit('agent:message', { agentId, message });
    });
    
    // Handle process exit with auto-restart
    nodeProcess.on('exit', (code, signal) => {
      console.log(`🔄 Agent ${agent.name} exited (code: ${code}, signal: ${signal})`);
      
      agent.status = 'stopped';
      this.metrics.activeAgents--;
      
      // Implement auto-restart with exponential backoff
      if (code !== 0 && this.shouldRestartAgent(agentId)) {
        this.scheduleAgentRestart(agentId);
      }
      
      this.emit('agent:exit', { agentId, code, signal });
    });
    
    // Handle process errors
    nodeProcess.on('error', (error) => {
      console.error(`❌ Agent ${agent.name} error:`, error.message);
      agent.health = 'error';
      this.emit('agent:error', { agentId, error: error.message });
    });
  }

  /**
   * Check if agent should be restarted based on restart policy
   */
  shouldRestartAgent(agentId) {
    const restarts = this.restartCounts.get(agentId) || 0;
    const circuitBreaker = this.circuitBreakers.get(agentId);
    
    // Don't restart if circuit breaker is OPEN
    if (circuitBreaker && circuitBreaker.state === 'OPEN') {
      return false;
    }
    
    // Don't restart if max restarts exceeded
    if (restarts >= this.config.maxRestarts) {
      console.log(`🚫 Max restarts (${this.config.maxRestarts}) exceeded for agent ${agentId}`);
      return false;
    }
    
    return true;
  }

  /**
   * Schedule agent restart with exponential backoff
   */
  scheduleAgentRestart(agentId) {
    const restarts = this.restartCounts.get(agentId) || 0;
    const delay = Math.min(1000 * Math.pow(2, restarts), 30000); // Max 30 seconds
    
    this.restartCounts.set(agentId, restarts + 1);
    
    console.log(`🔄 Scheduling restart for agent ${agentId} in ${delay / 1000}s (attempt ${restarts + 1})`);
    
    setTimeout(async () => {
      try {
        const agent = this.agents.get(agentId);
        if (agent) {
          await this.startAgentWithPersistence(agentId, agent);
          this.metrics.restarts++;
          this.metrics.activeAgents++;
          console.log(`✅ Agent ${agent.name} restarted successfully`);
        }
      } catch (error) {
        console.error(`❌ Failed to restart agent ${agentId}:`, error.message);
      }
    }, delay);
  }

  /**
   * Register agent for health monitoring
   */
  registerAgentForHealthCheck(agentId, agent) {
    const healthCheck = {
      agentId,
      lastCheck: Date.now(),
      status: 'healthy',
      consecutiveFailures: 0
    };
    
    this.healthChecks.set(agentId, healthCheck);
  }

  /**
   * Start health monitoring system
   */
  startHealthMonitoring() {
    this.healthCheckTimer = setInterval(() => {
      this.performHealthChecks();
    }, this.config.healthCheckInterval);
    
    // Start metrics collection
    this.metricsTimer = setInterval(() => {
      this.collectMetrics();
    }, 60000); // Every minute
  }

  /**
   * Perform health checks on all agents
   */
  async performHealthChecks() {
    const now = Date.now();
    
    for (const [agentId, agent] of this.agents) {
      const healthCheck = this.healthChecks.get(agentId);
      if (!healthCheck) continue;
      
      // Check if agent is responding (heartbeat)
      const timeSinceHeartbeat = now - agent.lastHeartbeat;
      
      if (timeSinceHeartbeat > this.config.heartbeatTimeout) {
        healthCheck.consecutiveFailures++;
        agent.health = 'unhealthy';
        
        console.log(`⚠️ Agent ${agent.name} health check failed (${healthCheck.consecutiveFailures} consecutive failures)`);
        
        // Restart unhealthy agent after 3 consecutive failures
        if (healthCheck.consecutiveFailures >= 3) {
          console.log(`🔄 Restarting unhealthy agent ${agent.name}`);
          await this.restartAgent(agentId);
        }
      } else {
        healthCheck.consecutiveFailures = 0;
        agent.health = 'healthy';
      }
      
      healthCheck.lastCheck = now;
    }
  }

  /**
   * Restart specific agent
   */
  async restartAgent(agentId) {
    const agent = this.agents.get(agentId);
    if (!agent) return;
    
    // Stop current process
    if (agent.process && !agent.process.killed) {
      agent.process.kill('SIGINT');
      await new Promise(resolve => setTimeout(resolve, 2000));
    }
    
    // Start with persistence
    await this.startAgentWithPersistence(agentId, agent);
  }

  /**
   * Collect system metrics
   */
  async collectMetrics() {
    this.metrics.uptime = Date.now() - this.metrics.uptime;
    
    // Count active agents
    this.metrics.activeAgents = Array.from(this.agents.values())
      .filter(agent => agent.status === 'running').length;
    
    // Emit metrics for monitoring
    this.emit('metrics:collected', this.metrics);
    
    console.log(`📊 Agent Metrics - Active: ${this.metrics.activeAgents}/${this.metrics.totalAgents}, Restarts: ${this.metrics.restarts}, Failures: ${this.metrics.failures}`);
  }

  /**
   * Initialize resource monitoring
   */
  async initializeResourceMonitoring() {
    setInterval(async () => {
      try {
        const resources = await this.getSystemResources();
        
        if (resources.memory > this.config.resourceLimits.memory) {
          console.log(`⚠️ Memory usage high: ${resources.memory}%`);
          this.emit('resource:alert', { type: 'memory', value: resources.memory });
          this.metrics.resourceAlerts++;
        }
        
        if (resources.cpu > this.config.resourceLimits.cpu) {
          console.log(`⚠️ CPU usage high: ${resources.cpu}%`);
          this.emit('resource:alert', { type: 'cpu', value: resources.cpu });
          this.metrics.resourceAlerts++;
        }
        
      } catch (error) {
        console.error('Resource monitoring error:', error.message);
      }
    }, 60000); // Check every minute
  }

  /**
   * Get system resource usage
   */
  async getSystemResources() {
    return new Promise((resolve) => {
      exec('ps -A -o %mem,%cpu', (error, stdout) => {
        if (error) {
          resolve({ memory: 0, cpu: 0 });
          return;
        }
        
        const lines = stdout.trim().split('\n').slice(1);
        let totalMemory = 0;
        let totalCPU = 0;
        
        lines.forEach(line => {
          const [mem, cpu] = line.trim().split(/\s+/);
          totalMemory += parseFloat(mem) || 0;
          totalCPU += parseFloat(cpu) || 0;
        });
        
        resolve({
          memory: Math.min(totalMemory, 100),
          cpu: Math.min(totalCPU, 100)
        });
      });
    });
  }

  /**
   * Setup graceful shutdown
   */
  setupGracefulShutdown() {
    const shutdown = async (signal) => {
      console.log(`\n🛑 Received ${signal}, shutting down Enterprise Agent Persistence System...`);
      
      // Stop health monitoring
      if (this.healthCheckTimer) clearInterval(this.healthCheckTimer);
      if (this.metricsTimer) clearInterval(this.metricsTimer);
      
      // Gracefully stop all agents
      const shutdownPromises = Array.from(this.agents.values()).map(agent => {
        return new Promise((resolve) => {
          if (agent.process && !agent.process.killed) {
            agent.process.kill('SIGINT');
            agent.process.on('exit', resolve);
            setTimeout(resolve, 5000); // Force after 5 seconds
          } else {
            resolve();
          }
        });
      });
      
      await Promise.all(shutdownPromises);
      
      this.isRunning = false;
      this.emit('system:shutdown', this.metrics);
      
      console.log('✅ Enterprise Agent Persistence System shutdown complete');
      process.exit(0);
    };
    
    process.on('SIGINT', shutdown);
    process.on('SIGTERM', shutdown);
  }

  /**
   * Ensure required directories exist
   */
  async ensureDirectories() {
    const dirs = [
      path.join(__dirname, 'agents'),
      path.join(__dirname, 'logs'),
      path.join(__dirname, 'metrics')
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
   * Get agent status dashboard
   */
  getDashboard() {
    const agents = Array.from(this.agents.values()).map(agent => ({
      id: agent.id,
      name: agent.name,
      type: agent.type,
      status: agent.status,
      health: agent.health,
      pid: agent.pid,
      uptime: Date.now() - agent.startTime,
      restarts: agent.restarts
    }));
    
    const circuitBreakers = Array.from(this.circuitBreakers.entries()).map(([id, cb]) => ({
      agentId: id,
      state: cb.state,
      failures: cb.failures
    }));
    
    return {
      system: {
        isRunning: this.isRunning,
        uptime: Date.now() - this.metrics.uptime,
        metrics: this.metrics
      },
      agents,
      circuitBreakers,
      healthChecks: Array.from(this.healthChecks.values())
    };
  }

  /**
   * Shutdown persistence system
   */
  async shutdown() {
    await this.setupGracefulShutdown();
  }
}

// Create singleton instance
export const enterpriseAgentPersistence = new EnterpriseAgentPersistenceSystem();

// Auto-start if running directly
if (import.meta.url === `file://${process.argv[1]}`) {
  console.log('🚀 Starting Enterprise Agent Persistence System...');
  
  enterpriseAgentPersistence.initialize()
    .then(() => {
      console.log('✅ Enterprise Agent Persistence System standalone mode operational');
      
      // Demo agent deployment
      return enterpriseAgentPersistence.deployAgent({
        name: 'Demo Agent',
        type: 'test',
        priority: 'high'
      });
    })
    .then((result) => {
      console.log('Demo agent deployed:', result);
    })
    .catch(console.error);
}