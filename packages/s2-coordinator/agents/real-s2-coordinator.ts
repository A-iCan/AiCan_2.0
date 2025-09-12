import { S2Task, S2Agent, TaskResult, S2CoordinatorConfig, SystemMetrics } from '../core/types.js';
import { createClient, RedisClientType } from 'redis';
import { createHmac, randomUUID } from 'crypto';
import { execa } from 'execa';

export class RealS2Coordinator {
  private redis: RedisClientType;
  private agents = new Map<string, S2Agent>();
  private taskQueue = new Map<string, S2Task>();
  private completedTasks = new Map<string, TaskResult>();
  private systemMetrics: SystemMetrics;
  private isRunning = false;
  private startTime = Date.now();

  constructor(private config: S2CoordinatorConfig) {
    this.redis = createClient({ url: config.redis.url });
    this.initializeMetrics();
  }

  async initialize(): Promise<void> {
    await this.redis.connect();
    this.isRunning = true;
    
    // Start core coordination processes
    await Promise.all([
      this.startTaskListener(),
      this.startAgentHeartbeatListener(),
      this.startTaskDispatcher(),
      this.startHealthMonitoring(),
      this.startMetricsCollection()
    ]);
  }

  private async startTaskListener(): Promise<void> {
    // Real Redis-based task queue processing
    (async () => {
      while (this.isRunning) {
        try {
          const taskMessage = await this.redis.blPop({
            key: this.config.redis.taskChannel,
            timeout: 5
          });

          if (taskMessage) {
            await this.processIncomingTask(taskMessage.element);
          }
        } catch (error) {
          console.error('Task listener error:', error);
          await this.sleep(1000);
        }
      }
    })();
  }

  private async startAgentHeartbeatListener(): Promise<void> {
    // Real agent registration and heartbeat processing
    await this.redis.subscribe(this.config.redis.heartbeatChannel, (message) => {
      this.processAgentHeartbeat(message);
    });
  }

  private async startTaskDispatcher(): Promise<void> {
    // Real intelligent task routing and dispatch
    setInterval(async () => {
      if (!this.isRunning) return;

      const queuedTasks = Array.from(this.taskQueue.values())
        .filter(task => !task.routing.targetAgent)
        .sort((a, b) => this.getPriorityWeight(b.priority) - this.getPriorityWeight(a.priority));

      for (const task of queuedTasks.slice(0, 10)) { // Process up to 10 tasks per cycle
        const agent = await this.selectOptimalAgent(task);
        if (agent) {
          await this.dispatchTaskToAgent(task, agent);
        }
      }

    }, 1000); // Every second
  }

  private async processIncomingTask(taskMessage: string): Promise<void> {
    try {
      const parsed = JSON.parse(taskMessage);
      
      // Verify signature for security
      if (!this.verifyTaskSignature(parsed)) {
        console.warn('Invalid task signature, rejecting');
        return;
      }

      const task: S2Task = {
        id: parsed.payload.jti || randomUUID(),
        type: parsed.payload.type,
        priority: parsed.payload.priority || 'medium',
        payload: parsed.payload,
        metadata: {
          project: parsed.payload.project,
          group: parsed.payload.group,
          createdAt: new Date(parsed.payload.iat * 1000).toISOString(),
          timeout: parsed.payload.timeout || 300000,
          retries: 0,
          maxRetries: parsed.payload.maxRetries || 3
        },
        routing: {
          capabilities: parsed.payload.requiredCapabilities || [],
          region: parsed.payload.preferredRegion
        }
      };

      this.taskQueue.set(task.id, task);
      this.updateMetrics({ queuedTasks: this.taskQueue.size });

    } catch (error) {
      console.error('Failed to process incoming task:', error);
    }
  }

  private async processAgentHeartbeat(message: string): Promise<void> {
    try {
      const heartbeat = JSON.parse(message);
      
      const agent: S2Agent = {
        id: heartbeat.agentId,
        pid: heartbeat.pid,
        capabilities: heartbeat.capabilities || [],
        status: heartbeat.status || 'active',
        region: heartbeat.region || 'default',
        lastHeartbeat: new Date(),
        currentTasks: heartbeat.currentTasks || [],
        maxConcurrentTasks: heartbeat.maxConcurrentTasks || 5,
        performance: {
          tasksCompleted: heartbeat.performance?.tasksCompleted || 0,
          averageExecutionTime: heartbeat.performance?.averageExecutionTime || 0,
          successRate: heartbeat.performance?.successRate || 1.0,
          errorRate: heartbeat.performance?.errorRate || 0
        }
      };

      this.agents.set(agent.id, agent);
      this.updateMetrics({ 
        totalAgents: this.agents.size,
        activeAgents: Array.from(this.agents.values()).filter(a => a.status === 'active').length
      });

    } catch (error) {
      console.error('Failed to process agent heartbeat:', error);
    }
  }

  private async selectOptimalAgent(task: S2Task): Promise<S2Agent | null> {
    const availableAgents = Array.from(this.agents.values())
      .filter(agent => {
        // Agent must be active and have capacity
        if (agent.status !== 'active' || agent.currentTasks.length >= agent.maxConcurrentTasks) {
          return false;
        }

        // Check heartbeat freshness (within last 60 seconds)
        if (Date.now() - agent.lastHeartbeat.getTime() > 60000) {
          return false;
        }

        // Check capability requirements
        if (task.routing.capabilities && task.routing.capabilities.length > 0) {
          return task.routing.capabilities.every(cap => agent.capabilities.includes(cap));
        }

        return true;
      });

    if (availableAgents.length === 0) {
      return null;
    }

    // Apply routing strategy
    switch (this.config.routing.strategy) {
      case 'round-robin':
        return this.selectRoundRobin(availableAgents);
      
      case 'least-loaded':
        return this.selectLeastLoaded(availableAgents);
      
      case 'capability-based':
        return this.selectBestCapabilityMatch(availableAgents, task);
      
      case 'geographic':
        return this.selectByGeography(availableAgents, task);
      
      default:
        return availableAgents[0];
    }
  }

  private selectRoundRobin(agents: S2Agent[]): S2Agent {
    // Simple round-robin selection
    const sortedAgents = agents.sort((a, b) => a.id.localeCompare(b.id));
    const index = Date.now() % sortedAgents.length;
    return sortedAgents[index];
  }

  private selectLeastLoaded(agents: S2Agent[]): S2Agent {
    return agents.reduce((least, current) => 
      current.currentTasks.length < least.currentTasks.length ? current : least
    );
  }

  private selectBestCapabilityMatch(agents: S2Agent[], task: S2Task): S2Agent {
    if (!task.routing.capabilities) return agents[0];

    return agents.reduce((best, current) => {
      const currentMatches = task.routing.capabilities!.filter(cap => 
        current.capabilities.includes(cap)
      ).length;
      
      const bestMatches = task.routing.capabilities!.filter(cap => 
        best.capabilities.includes(cap)
      ).length;

      return currentMatches > bestMatches ? current : best;
    });
  }

  private selectByGeography(agents: S2Agent[], task: S2Task): S2Agent {
    if (!task.routing.region) return agents[0];

    const regionalAgents = agents.filter(agent => agent.region === task.routing.region);
    return regionalAgents.length > 0 ? regionalAgents[0] : agents[0];
  }

  private async dispatchTaskToAgent(task: S2Task, agent: S2Agent): Promise<void> {
    try {
      // Remove from queue and assign to agent
      this.taskQueue.delete(task.id);
      task.routing.targetAgent = agent.id;

      // Update agent's current tasks
      agent.currentTasks.push(task.id);
      agent.status = agent.currentTasks.length >= agent.maxConcurrentTasks ? 'busy' : 'active';
      this.agents.set(agent.id, agent);

      // Send task to agent via Redis
      const taskMessage = {
        task,
        timestamp: new Date().toISOString(),
        coordinatorId: process.pid
      };

      await this.redis.publish(`agent:${agent.id}:tasks`, JSON.stringify(taskMessage));

      // Set timeout for task completion
      setTimeout(() => {
        if (this.taskQueue.has(task.id) || !this.completedTasks.has(task.id)) {
          this.handleTaskTimeout(task);
        }
      }, task.metadata.timeout);

      console.log(`Dispatched task ${task.id} to agent ${agent.id}`);

    } catch (error) {
      console.error(`Failed to dispatch task ${task.id}:`, error);
      
      // Return task to queue on dispatch failure
      this.taskQueue.set(task.id, task);
      task.routing.targetAgent = undefined;
    }
  }

  private async handleTaskTimeout(task: S2Task): Promise<void> {
    console.warn(`Task ${task.id} timed out`);

    // Remove from agent's current tasks
    if (task.routing.targetAgent) {
      const agent = this.agents.get(task.routing.targetAgent);
      if (agent) {
        agent.currentTasks = agent.currentTasks.filter(id => id !== task.id);
        agent.status = 'active';
        this.agents.set(agent.id, agent);
      }
    }

    // Retry if within limits
    if (task.metadata.retries < task.metadata.maxRetries) {
      task.metadata.retries++;
      task.routing.targetAgent = undefined;
      this.taskQueue.set(task.id, task);
      console.log(`Retrying task ${task.id} (attempt ${task.metadata.retries})`);
    } else {
      // Mark as failed
      const failedResult: TaskResult = {
        taskId: task.id,
        agentId: task.routing.targetAgent || 'timeout',
        success: false,
        error: 'Task execution timeout',
        executionTime: task.metadata.timeout,
        timestamp: new Date().toISOString(),
        metrics: {
          memoryUsage: 0,
          cpuUsage: 0
        }
      };

      this.completedTasks.set(task.id, failedResult);
      this.updateMetrics({ failedTasks: this.systemMetrics.failedTasks + 1 });
    }
  }

  private async startHealthMonitoring(): Promise<void> {
    setInterval(async () => {
      if (!this.isRunning) return;

      // Check for stale agents
      const now = Date.now();
      for (const [agentId, agent] of this.agents.entries()) {
        const timeSinceHeartbeat = now - agent.lastHeartbeat.getTime();
        
        if (timeSinceHeartbeat > 120000) { // 2 minutes
          console.warn(`Agent ${agentId} appears to be offline (${timeSinceHeartbeat}ms since heartbeat)`);
          agent.status = 'offline';
          
          // Reassign tasks from offline agents
          for (const taskId of agent.currentTasks) {
            const task = this.findTaskById(taskId);
            if (task) {
              task.routing.targetAgent = undefined;
              this.taskQueue.set(taskId, task);
            }
          }
          agent.currentTasks = [];
          this.agents.set(agentId, agent);
        }
      }

      // Log system health
      const activeAgents = Array.from(this.agents.values()).filter(a => a.status === 'active').length;
      console.log(`S2 Coordinator Health: ${activeAgents}/${this.agents.size} agents active, ${this.taskQueue.size} tasks queued`);

    }, 30000); // Every 30 seconds
  }

  private async startMetricsCollection(): Promise<void> {
    setInterval(async () => {
      if (!this.isRunning) return;

      // Calculate real-time metrics
      const completedResults = Array.from(this.completedTasks.values());
      const totalTasks = completedResults.length;
      const successfulTasks = completedResults.filter(r => r.success).length;
      const failedTasks = completedResults.filter(r => !r.success).length;

      const avgExecutionTime = totalTasks > 0 
        ? completedResults.reduce((sum, r) => sum + r.executionTime, 0) / totalTasks
        : 0;

      const throughput = totalTasks / ((Date.now() - this.startTime) / 1000); // tasks per second

      this.systemMetrics = {
        ...this.systemMetrics,
        completedTasks: successfulTasks,
        failedTasks,
        averageExecutionTime: avgExecutionTime,
        systemThroughput: throughput,
        errorRate: totalTasks > 0 ? failedTasks / totalTasks : 0,
        uptime: Date.now() - this.startTime
      };

      // Store metrics in Redis for monitoring
      await this.redis.set(
        `${this.config.redis.keyPrefix}:metrics`,
        JSON.stringify(this.systemMetrics),
        { EX: this.config.monitoring.metricsRetention }
      );

    }, 10000); // Every 10 seconds
  }

  private verifyTaskSignature(parsed: any): boolean {
    if (!this.config.security.signingKey) return true; // Skip if no signing key configured

    const { payload, sig } = parsed;
    const expectedSig = createHmac('sha256', this.config.security.signingKey)
      .update(JSON.stringify(payload))
      .digest('hex');

    return sig === expectedSig;
  }

  private getPriorityWeight(priority: string): number {
    const weights = { critical: 4, high: 3, medium: 2, low: 1 };
    return weights[priority as keyof typeof weights] || 1;
  }

  private findTaskById(taskId: string): S2Task | undefined {
    return this.taskQueue.get(taskId) || 
           Array.from(this.completedTasks.values()).find(r => r.taskId === taskId)?.taskId 
           ? undefined : undefined;
  }

  private updateMetrics(updates: Partial<SystemMetrics>): void {
    this.systemMetrics = { ...this.systemMetrics, ...updates };
  }

  private initializeMetrics(): void {
    this.systemMetrics = {
      totalAgents: 0,
      activeAgents: 0,
      queuedTasks: 0,
      completedTasks: 0,
      failedTasks: 0,
      averageQueueTime: 0,
      averageExecutionTime: 0,
      systemThroughput: 0,
      errorRate: 0,
      uptime: 0
    };
  }

  private sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  // Public API methods

  async submitTask(task: Omit<S2Task, 'id'>): Promise<string> {
    const fullTask: S2Task = {
      ...task,
      id: randomUUID()
    };

    this.taskQueue.set(fullTask.id, fullTask);
    return fullTask.id;
  }

  async getTaskResult(taskId: string): Promise<TaskResult | null> {
    return this.completedTasks.get(taskId) || null;
  }

  async getSystemMetrics(): Promise<SystemMetrics> {
    return { ...this.systemMetrics };
  }

  async getActiveAgents(): Promise<S2Agent[]> {
    return Array.from(this.agents.values()).filter(agent => 
      agent.status === 'active' && 
      Date.now() - agent.lastHeartbeat.getTime() < 60000
    );
  }

  async shutdown(): Promise<void> {
    console.log('Shutting down S2 Coordinator...');
    this.isRunning = false;
    await this.redis.disconnect();
  }
}